"""Segunda fonte oficial de votos individuais do Plenário.

Os arquivos de Dados Abertos têm votações sem nenhum voto individual, votações
com os votos de outra e obstruções que faltam. A própria Câmara publica os
mesmos votos em páginas do seu site:

1. portal    `presenca-comissoes/votacao-portal?reuniao={evento}`: lista as
             votações de uma sessão. Nas sessões virtuais (de março de 2020 a
             março de 2021) traz também início, fim, placar e votos.
2. painel    `internet/votacao/mostraVotacao.asp?ideVotacao={n}`: a "Lista de
             Votantes" da Secretaria-Geral da Mesa, uma votação por página, com
             início, fim, placar, partido no dia e o voto de cada deputado.
3. sitcamara `SitCamaraWS/Proposicoes.asmx/ObterVotacaoProposicaoPorID`: todas as
             votações de uma proposição, com o id do deputado. Só para
             conferência; não entra na base.

`coletar` baixa as páginas e grava um arquivo normalizado, `segunda-fonte.jsonl`.
`construir` lê só esse arquivo e diz, por regra igual nos dois lados do lacre, o
que trocar na fonte primária. Nenhuma votação é escolhida à mão e nenhum voto é
estimado: nome que não casa com um único id deixa a votação fora da troca.
"""
from __future__ import annotations

import html
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

import pandas as pd

from . import canonico, coleta, contratos, fontes

SITE = "https://www.camara.leg.br"
SUBPASTA = "segunda-fonte"  # cache das páginas
ARQUIVO = "segunda-fonte.jsonl"
PARALELOS = 4

VALOR_DO_VOTO = {
    "Sim": "Sim",
    "Não": "Não",
    "Abstenção": "Abstenção",
    "Obstrução": "Obstrução",
    "Art. 17": "Artigo 17",
    "Artigo 17": "Artigo 17",
    "Presidente": "Artigo 17",
    "Art. 51": "Artigo 17",  # quem preside sessão do Congresso (Regimento Comum); não aparece em votação da Câmara
    "": "(vazio)",  # votação secreta: a lista traz quem votou, sem o voto
    "Eleição": "(vazio)",
}



def url_portal(id_evento: int | str, item: int | str | None = None) -> str:
    return f"{SITE}/presenca-comissoes/votacao-portal?reuniao={id_evento}" + (f"&itemVotacao={item}" if item else "")


def url_painel(item: int | str) -> str:
    return f"{SITE}/internet/votacao/mostraVotacao.asp?ideVotacao={item}"


def url_sitcamara(id_proposicao: int | str) -> str:
    return f"{SITE}/SitCamaraWS/Proposicoes.asmx/ObterVotacaoProposicaoPorID?idProposicao={id_proposicao}"


# --------------------------------------------------------------------------
# Leitura do que a fonte devolve
# --------------------------------------------------------------------------


def _limpo(texto: str) -> str:
    """Tira marcas de HTML e espaços repetidos."""
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", texto)).replace("\xa0", " ").split())


def _instante(texto: str) -> pd.Timestamp:
    formato = "%d/%m/%Y %H:%M:%S" if texto.count(":") == 2 else "%d/%m/%Y %H:%M"
    return pd.to_datetime(texto, format=formato)


def _permitido(instante: pd.Timestamp, *, incluir_prova: bool, incluir_posterior: bool) -> bool:
    return contratos.lado(instante.isoformat()) in canonico.lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)


def _voto(texto: str) -> str:
    """Traduz o rótulo da fonte. Rótulo novo é erro, nunca palpite."""
    if texto not in VALOR_DO_VOTO:
        raise ValueError(f"valor de voto desconhecido na segunda fonte: {texto!r}")
    return VALOR_DO_VOTO[texto]


def proposicao_do_titulo(titulo: str) -> tuple[str, int, int] | None:
    """(sigla, número, ano) no começo do título: 'PL Nº 2788/2019 - ...' ou 'PL 5977/19 - ...'."""
    achado = re.match(r"([A-Z]+)\s*(?:N[ºo°.]*\s*)?([\d.]+)/(\d{2,4})\b", titulo)
    if not achado:
        return None
    ano = int(achado.group(3))
    if ano < 100:
        ano += 2000 if ano < 50 else 1900
    return achado.group(1), int(achado.group(2).replace(".", "")), ano


def natureza_do_titulo(titulo: str) -> str:
    """De quem é a votação: "câmara", "congresso" (veto, PLN e PRN só existem lá) ou "eleição" (voto secreto)."""
    if re.search(r"\b(VETOS?|PLN|PRN|CN)\b", titulo, re.I):
        return "congresso"
    return "eleição" if re.search(r"\belei[çc][ãa]o\b", titulo, re.I) else "câmara"


def data_da_sessao(pagina: str) -> str | None:
    """Dia da sessão, em ISO, como o portal informa."""
    achado = re.search(r"Data/Local:\s*</label>\s*(\d\d)/(\d\d)/(\d{4})", pagina)
    return f"{achado.group(3)}-{achado.group(2)}-{achado.group(1)}" if achado else None


def itens_do_evento(pagina: str) -> list[dict]:
    """Votações nominais listadas na página de uma sessão."""
    lista = re.search(r'id="dropDownReunioes".*?</select>', pagina, re.S)
    if not lista:
        return []
    saida, vistos = [], set()
    for item, texto in re.findall(r'<option value="(\d+)"[^>]*>(.*?)</option>', lista.group(0), re.S):
        titulo = _limpo(texto)
        if item in vistos or not re.search(r"\(nominal\)$", titulo, re.I):
            continue
        vistos.add(item)  # o portal às vezes lista a mesma votação duas vezes
        # O rótulo do sistema do painel é "(Nominal)"; o das sessões virtuais, "(nominal)".
        sistema = "painel" if titulo.endswith("(Nominal)") else "portal"
        saida.append({"item": item, "sistema": sistema, "titulo": re.sub(r"\s*\(nominal\)$", "", titulo, flags=re.I)})
    return saida


def _orientacoes(pagina: str) -> list[dict]:
    """Orientação de cada bancada, na ordem da página. Bancada sem orientação vem com texto vazio."""
    tabela = re.search(r"<strong>Orientação</strong>\s*<table.*?</table>", pagina, re.S)
    if tabela:  # painel
        pares = re.findall(r"<th[^>]*>([^<]*)</th>\s*<td>([^<]*)</td>", tabela.group(0))
    else:  # portal
        blocos = re.split(r'<span class="lideranca">', pagina)[1:]
        pares = []
        for bloco in blocos:
            bloco = bloco.split("</li>")[0]
            valor = re.search(r'<span class="voto[^"]*">([^<]*)<', bloco)
            pares.append((bloco.split("<")[0], valor.group(1) if valor else ""))
    return [{"bancada": _limpo(b).rstrip(":").strip(), "orientacao": _limpo(o)} for b, o in pares]


def nome_da_bancada(texto: str) -> str:
    """Nome como em `votacoesOrientacoes`: sem o prefixo 'Repr.' e sem o partido do líder, '(UNIÃO)'."""
    return re.sub(r"\s*\([^)]*\)$", "", re.sub(r"^Repr\.\s*", "", texto))


def interpretar_portal(pagina: str, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict | None:
    """Votação mostrada em uma página do portal, com um registro por deputado que votou."""
    quando = re.search(r"Votação iniciada em:\s*([\d/]+ [\d:]+).*?Votação encerrada em:\s*([\d/]+ [\d:]+)", pagina, re.S)
    if not quando:
        return None
    inicio, fim = (_instante(t) for t in quando.groups())
    if not _permitido(inicio, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior):
        return None
    quantos = dict(re.findall(r'<li class="(\w+)"><span class="label"[^>]*>[^<]*</span>\s*<span\s*class="qtd">(\d+)', pagina))
    votos = []
    for bloco in re.split(r'<span class="nome"', pagina)[1:]:
        voto = re.search(r'class="votou">-votou<span class="voto[^"]*">([^<]*)<', bloco)
        if not voto:
            continue
        nome = _limpo(re.match(r"[^>]*>([^<]*)<", bloco).group(1))
        partido, uf = re.search(r'class="nomePartido"[^>]*>\(([^)]*)-([A-Z]{2})\)', bloco).groups()
        votos.append({"nome": nome, "partido_bruto": partido.strip(), "uf": uf, "voto_bruto": _limpo(voto.group(1))})
    return {"inicio": inicio, "fim": fim, "sim": int(quantos.get("sim", 0)), "nao": int(quantos.get("nao", 0)), "votos": votos, "orientacoes": _orientacoes(pagina)}


def interpretar_painel(pagina: str, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict | None:
    """Votação de uma página 'Lista de Votantes'. Página sem votação devolve None."""
    texto = _limpo(re.sub(r"<script.*?</script>", " ", pagina, flags=re.S))
    quando = re.search(r"Início da votação:\s*([\d/]+ [\d:]+)\s*Encerramento da votação:\s*([\d/]+ [\d:]+)", texto)
    if not quando:
        return None
    inicio, fim = (_instante(t) for t in quando.groups())
    if not _permitido(inicio, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior):
        return None
    sim = re.search(r"Resultado da votação.*?\bSim:\s*(\d+)", texto)
    nao = re.search(r"Resultado da votação.*?\bNão:\s*(\d+)", texto)
    votos, partido = [], None
    tabela = pagina[pagina.find('id="listagem"'):]
    for linha in re.findall(r"<tr[^>]*>(.*?)</tr>", tabela, re.S):
        cabecalho = re.search(r'<th colspan="3">(.*?)</th>', linha, re.S)
        if cabecalho:
            partido = _limpo(cabecalho.group(1))
            continue
        celulas = [_limpo(c) for c in re.findall(r"<td>(.*?)</td>", linha, re.S)]
        if len(celulas) == 3:
            votos.append({"nome": celulas[0], "partido_bruto": partido, "uf": celulas[1], "voto_bruto": celulas[2]})
    return {"inicio": inicio, "fim": fim, "sim": int(sim.group(1)) if sim else 0, "nao": int(nao.group(1)) if nao else 0, "votos": votos, "orientacoes": _orientacoes(pagina)}


def interpretar_sitcamara(conteudo: str | bytes) -> list[dict]:
    """Votações de uma proposição. O período lacrado é descartado antes de ler qualquer voto."""
    saida = []
    for votacao in ET.fromstring(conteudo).iter("Votacao"):
        inicio = _instante(f"{votacao.get('Data')} {votacao.get('Hora')}")
        if not _permitido(inicio, incluir_prova=False, incluir_posterior=False):
            continue
        votos = [
            {
                "nome": d.get("Nome").strip(),
                "id_deputado": int(d.get("ideCadastro")),
                "partido_bruto": d.get("Partido").strip(),
                "uf": d.get("UF").strip(),
                "voto_bruto": d.get("Voto").strip(),
            }
            for d in votacao.iter("Deputado")
            if d.get("Voto").strip() not in ("-", "")
        ]
        saida.append({"inicio": inicio, "titulo": votacao.get("ObjVotacao"), "proposicao": votacao.get("nomeProposicao"), "votos": votos})
    return saida


# --------------------------------------------------------------------------
# Do nome ao id do deputado
# --------------------------------------------------------------------------


def chave_do_nome(nome: str) -> str:
    """Nome sem acento, espaço nem pontuação: o painel escreve 'EdmilsonRodrigues'."""
    return re.sub(r"[^A-Z]", "", canonico.sem_acento(nome).upper())


# Grafias do painel e do portal que não são as de `votacoesVotos` (nome cortado,
# abreviado ou parlamentar que mudou de nome). Cada id veio do SitCamaraWS, que
# traz nome e id juntos, ou de eliminação: em cada votação que casa com certeza, o
# id da mesma UF que votou e não tem outro nome correspondente. O sentido do voto
# não foi usado. Todas foram lidas uma a uma contra o nome do cadastro.
GRAFIAS = {
    ("AGRIPINOMAGALHAES", "CE"): 213854,  # Dr. Agripino Magalhães
    ("ALENCARSANTANABRAGA", "SP"): 204501,  # Alencar Santana
    ("ALENCARSBRAGA", "SP"): 204501,  # Alencar Santana
    ("ARTHUROMAIA", "BA"): 160600,  # Arthur Oliveira Maia
    ("AUGUSTOPUPIO", "AP"): 220577,  # Augusto Puppio
    ("CABOJUNIOAMARAL", "MG"): 204520,  # Junio Amaral
    ("CAPALBERTONETO", "AM"): 204572,  # Capitão Alberto Neto
    ("CAPFABIOABREU", "PI"): 178924,  # Capitão Fábio Abreu
    ("CARLOSGAGUIM", "TO"): 178993,  # Carlos Henrique Gaguim
    ("CEZINHAMADUREIRA", "SP"): 204504,  # Cezinha de Madureira
    ("CHARLLESEVANGELIS", "MG"): 204490,  # Charlles Evangelista
    ("CHRISTIANEYARED", "PR"): 178928,  # Christiane de Souza Yared
    ("CORONELCHRISOSTOM", "RO"): 204378,  # Coronel Chrisóstomo
    ("DALUADOROTA", "AP"): 217330,  # Pedro Dalua
    ("DANIELAWAGUINHO", "RJ"): 204459,  # Daniela do Waguinho
    ("DANIELSORANZ", "RJ"): 220614,  # Dr. Daniel Soranz
    ("DANRLEI", "RS"): 160552,  # Danrlei de Deus Hinterholz
    ("DAYANYDOCAPITAO", "CE"): 220659,  # Dayany Bittencourt
    ("DELANTONIOFURTADO", "RJ"): 204451,  # Delegado Antônio Furtado
    ("DELEGADOMARCELO", "MG"): 204512,  # Delegado Marcelo Freitas
    ("DELEGEDERMAURO", "PA"): 178908,  # Delegado Éder Mauro
    ("DRALLANGARCES", "MA"): 226708,  # Allan Garcês
    ("DRLUIZANTONIOJR", "RJ"): 204450,  # Doutor Luizinho
    ("DRLUIZANTONIOTEIXEIRAJR", "RJ"): 204450,  # Doutor Luizinho
    ("DRSINVAL", "SP"): 178830,  # Dr. Sinval Malheiros
    ("DUARTE", "MA"): 220686,  # Duarte Jr.
    ("EMANUELPINHEIRON", "MT"): 198783,  # Emanuel Pinheiro Neto
    ("EVAIRDEMELO", "ES"): 178871,  # Evair Vieira de Melo
    ("EVANDROROMAN", "PR"): 178930,  # Roman
    ("FABIANOGALLETTITOLENTINO", "MG"): 211866,  # Fabiano Tolentino
    ("FAUSTOSANTOSJR", "AM"): 220712,  # Fausto Jr.
    ("FELIXMENDONCAJR", "BA"): 160666,  # Félix Mendonça Júnior
    ("FERNANDOCOELHO", "PE"): 141431,  # Fernando Coelho Filho
    ("FREIANASTACIO", "PB"): 204393,  # Frei Anastacio Ribeiro
    ("GILBERTONASCIMENT", "SP"): 74270,  # Gilberto Nascimento
    ("GILDENEMYR", "MA"): 204570,  # Pastor Gil
    ("GLAUSTINFOKUS", "GO"): 204419,  # Glaustin da Fokus
    ("HERCILIODINIZ", "MG"): 204539,  # Hercílio Coelho Diniz
    ("ISMAELALEXANDRINO", "GO"): 220570,  # Dr. Ismael Alexandrino
    ("ISRAELBATISTA", "DF"): 204383,  # Professor Israel Batista
    ("JOAOCBACELAR", "BA"): 141458,  # João Carlos Bacelar
    ("JOAOMARCELOS", "MA"): 112437,  # João Marcelo Souza
    ("JOSEAIRTON", "CE"): 141464,  # José Airton Félix Cirilo
    ("JOSEAIRTONCIRILO", "CE"): 141464,  # José Airton Félix Cirilo
    ("JOSEMARIOSCHREIN", "GO"): 204386,  # Jose Mario Schreiner
    ("JOSIMARMARANHAOZI", "MA"): 204563,  # Josimar Maranhãozinho
    ("JULIOCESARRIBEIR", "DF"): 204372,  # Julio Cesar Ribeiro
    ("JUNIORBOZZELLA", "SP"): 204502,  # Bozzella
    ("LAFAYETTEANDRADA", "MG"): 98057,  # Lafayette de Andrada
    ("LEURLOMANTOJR", "BA"): 92102,  # Leur Lomanto Júnior
    ("LUIZPOBRAGANCA", "SP"): 204526,  # Luiz Philippe de Orleans e Bragança
    ("MARCELOALVARO", "MG"): 179000,  # Marcelo Álvaro Antônio
    ("MARCOSASAMPAIO", "PI"): 204431,  # Marcos Aurélio Sampaio
    ("MAURICIODZIEDRICK", "RS"): 75431,  # Maurício Dziedricki
    ("MAUROBENEVIDESFO", "CE"): 204486,  # Mauro Benevides Filho
    ("NILSONSTAINSACK", "SC"): 214445,  # Nilson F. Stainsack
    ("NIVALDOALBUQUERQ", "AL"): 194260,  # Nivaldo Albuquerque
    ("OTACINASCIMENTO", "RR"): 204475,  # Ottaci Nascimento
    ("OTTOALENCAR", "BA"): 204573,  # Otto Alencar Filho
    ("PASTORGILDENEMYR", "MA"): 204570,  # Pastor Gil
    ("PASTORISIDORIO", "BA"): 204553,  # Pastor Sargento Isidório
    ("PAULOMARTINS", "PR"): 193726,  # Paulo Eduardo Martins
    ("PAULOPEREIRA", "SP"): 141518,  # Paulinho da Força
    ("PAULOPEREIRADASILVA", "SP"): 141518,  # Paulinho da Força
    ("PEDROABEZERRA", "CE"): 90201,  # Pedro Augusto Bezerra
    ("PEDROAUGUSTO", "RJ"): 215045,  # Pedro Augusto Palareti
    ("PEDROLUCASFERNAN", "MA"): 122974,  # Pedro Lucas Fernandes
    ("POLICIALSASTRE", "SP"): 204529,  # Policial Katia Sastre
    ("PROFADORINHA", "TO"): 160639,  # Professora Dorinha Seabra Rezende
    ("PROFAROSANEIDE", "MT"): 204467,  # Professora Rosa Neide
    ("PROFESSORADAYANE", "BA"): 204565,  # Professora Dayane Pimentel
    ("PROFESSORLUIZAOGOULART", "PR"): 204418,  # Luizão Goulart
    ("PROFMARCIVANIA", "AP"): 160641,  # Professora Marcivania
    ("RENATOQUEIROZ", "RR"): 214477,  # Rrenato Queiroz
    ("ROBERTOMONTEIRO", "RJ"): 220613,  # Roberto Monteiro Pai
    ("ROGERIOPENINHA", "SC"): 160651,  # Rogério Peninha Mendonça
    ("RUBENSPEREIRAJR", "MA"): 178887,  # Rubens Pereira Júnior
    ("STEPHANESJUNIOR", "PR"): 205865,  # Reinhold Stephanes Junior
    ("TENENTECORONELZUCCO", "RS"): 220552,  # Zucco
    ("UBIRATANSANDERSON", "RS"): 204416,  # Sanderson
    ("VITORHUGO", "GO"): 179587,  # Major Vitor Hugo
    ("WELLINGTON", "PB"): 74043,  # Wellington Roberto
    ("YURYDOPAREDAO", "CE"): 220660,  # Yury Bruno
}


def legislatura_do_dia(data) -> int:
    """56ª até 31/01/2023; 57ª até 31/01/2027; 58ª depois."""
    return fontes.legislatura_do_dia(pd.Timestamp(data).date().isoformat())


def cadastro_de_nomes(votos_brutos: pd.DataFrame) -> dict[tuple[str, str, int], int]:
    """(nome, UF, legislatura) para id, a partir dos nomes usados em `votacoesVotos`.

    A legislatura separa homônimos (há dois Átila Lira do Piauí). Nome que ainda
    assim serve a dois deputados fica de fora e vira pendência. A legislatura 0
    guarda os nomes que têm um id só em todas elas, para quem a fonte marca com
    a legislatura anterior (caso de Paulo Foletto em 2023).
    """
    pares = votos_brutos[["deputado_nome", "deputado_siglaUf", "deputado_idLegislatura", "deputado_id"]].dropna().drop_duplicates()
    chaves = pd.DataFrame(
        {
            "nome": pares["deputado_nome"].map(chave_do_nome),
            "uf": pares["deputado_siglaUf"],
            "legislatura": pares["deputado_idLegislatura"].astype(int),
            "id": pares["deputado_id"].astype(int),
        }
    ).drop_duplicates()
    chaves = pd.concat([chaves, chaves.assign(legislatura=0).drop_duplicates()])
    unicos = chaves[~chaves.duplicated(["nome", "uf", "legislatura"], keep=False)]
    return {(n, u, l): i for n, u, l, i in unicos.itertuples(index=False)}


def id_do_nome(nome: str, uf: str, legislatura: int, nomes: dict[tuple[str, str, int], int]) -> int | None:
    chave = chave_do_nome(nome)
    for achado in (nomes.get((chave, uf, legislatura)), nomes.get((chave, uf, 0)), GRAFIAS.get((chave, uf))):
        if achado is not None:
            return achado
    return None


def completar_nomes(nomes: dict, pares: list[tuple[int, list[tuple[str, str]], dict[int, str]]]) -> dict:
    """Descobre por eliminação o id de grafias que o cadastro não tem.

    `pares`: votações que casam com certeza, cada uma com a legislatura, os
    (nome, UF) da segunda fonte e os {id: UF} da base. Uma grafia ganha id quando,
    em todas as votações em que aparece (duas ou mais), sobra sempre o mesmo id
    da mesma UF sem outro nome. O sentido do voto não é usado.
    """
    nomes = dict(nomes)
    while True:
        possiveis: dict[tuple, set] = {}
        vezes: dict[tuple, int] = {}
        for legislatura, da_fonte, da_base in pares:
            achados = {par: id_do_nome(*par, legislatura, nomes) for par in da_fonte}
            livres = set(da_base) - set(achados.values())
            for (nome, uf), achado in achados.items():
                if achado is None:
                    chave = (chave_do_nome(nome), uf, legislatura)
                    ids = {i for i in livres if da_base[i] == uf}
                    possiveis[chave] = possiveis.get(chave, ids) & ids
                    vezes[chave] = vezes.get(chave, 0) + 1
        novos = {c: next(iter(ids)) for c, ids in possiveis.items() if len(ids) == 1 and vezes[c] >= 2}
        if not novos:
            return nomes
        nomes.update(novos)


# --------------------------------------------------------------------------
# Coleta
# --------------------------------------------------------------------------


def _baixar_uma_vez(url: str, destino: Path) -> None:
    """Baixa se ainda não houver cópia. O bruto nunca é regravado.

    A conexão às vezes cai no meio da página (`IncompleteRead`), erro que
    `coleta.baixar` pode não repetir.
    """
    if destino.exists():
        return
    for tentativa in range(coleta.TENTATIVAS):
        try:
            coleta.baixar(url, destino)
            return
        except HTTPException as erro:
            ultimo = erro
            time.sleep(min(2**tentativa, 30))
    raise RuntimeError(f"falha ao baixar {url}: {ultimo!r}")


def _registro(data: str, evento: int, item: dict, lida: dict | None, erro: str | None) -> dict:
    """Uma linha do arquivo normalizado. `data` vem primeiro: é por ela que o lacre filtra sem abrir o resto."""
    linha = {"data": data, "evento": evento, "item": item["item"], "sistema": item["sistema"], "titulo": item["titulo"]}
    if erro is not None:
        return {**linha, "erro": erro}
    return {
        **linha,
        "inicio": lida["inicio"].isoformat(),
        "fim": lida["fim"].isoformat(),
        "sim": lida["sim"],
        "nao": lida["nao"],
        "votos": sorted([v["nome"], v["partido_bruto"], v["uf"], v["voto_bruto"]] for v in lida["votos"]),
        "orientacoes": [[nome_da_bancada(o["bancada"]), o["orientacao"]] for o in lida["orientacoes"]],
    }


def _metadados(arquivo: Path) -> dict:
    total = com_erro = 0
    with open(arquivo, encoding="utf-8") as f:
        for linha in f:
            total += 1
            com_erro += '"erro": ' in linha[:2000]
    return {
        "url": url_portal("{evento}") + " ; " + url_painel("{item}"),
        "capturado_em": coleta._gravado_em(arquivo),
        "bytes": arquivo.stat().st_size,
        "sha256": coleta.sha256_do_arquivo(arquivo),
        "votacoes": total,
        "paginas_com_erro": com_erro,
    }


PLENARIO = "Plenário da Câmara dos Deputados"


def eventos_a_coletar(pasta_bruta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> list[int]:
    """Todo evento em que o Plenário pode ter votado, com ou sem votação conhecida.

    Entram as sessões de qualquer tipo, todo evento realizado no Plenário e, por
    segurança, a sessão de qualquer votação do Plenário. Não parte das votações:
    sessão cujas votações os arquivos omitem também é varrida. Os eventos fora
    das sessões deliberativas são quase todos sem votação; os que têm são de
    eleição da Mesa ou do Congresso Nacional, e `so_na_segunda_fonte` diz qual.
    Só usa tipo, local, data e id, nunca o resultado.
    """
    pasta = Path(pasta_bruta)
    e = canonico.ler_anual(pasta, "eventos", ["id", "dataHoraInicio", "descricaoTipo", "localCamara.nome"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    v = canonico.ler_anual(pasta, "votacoes", ["data", "siglaOrgao", "idEvento"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    lados = canonico.lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    e, v = e[canonico.lado_de(e["dataHoraInicio"]).isin(lados)], v[canonico.lado_de(v["data"]).isin(lados)]
    sessoes = e.loc[e["descricaoTipo"].fillna("").str.startswith("Sessão") | (e["localCamara.nome"] == PLENARIO), "id"]
    com_votacao = v.loc[(v["siglaOrgao"] == "PLEN") & v["idEvento"].notna() & (v["idEvento"] != "0"), "idEvento"]
    return sorted(set(sessoes.astype(int)) | set(com_votacao.astype(int)))


def coletar(pasta_bruta: Path, eventos: list[int], paralelos: int = PARALELOS, *, nome: str = ARQUIVO) -> dict:
    """Baixa as páginas de cada sessão e grava `segunda-fonte.jsonl`.

    Uma linha por votação nominal da segunda fonte, em ordem de data, sessão e
    número. O arquivo só depende do conteúdo extraído, não do HTML. Se já existe,
    não é refeito. Pode ser interrompido: as páginas ficam em cache. Página que
    o interpretador não entende vira linha com `erro` e o tipo da falha, sem
    mostrar conteúdo. Recebe sessões de qualquer lado do lacre e não olha os votos.
    `nome` permite gravar uma versão nova ao lado da registrada no manifesto.
    """
    arquivo = Path(pasta_bruta) / nome
    if arquivo.exists():
        return _metadados(arquivo)
    cache = Path(pasta_bruta) / SUBPASTA

    def sessao(evento: int) -> tuple[int, str, list[dict]]:
        copia = cache / "sessoes" / f"{evento}.html"
        _baixar_uma_vez(url_portal(evento), copia)
        pagina = copia.read_text(encoding="utf-8", errors="replace")
        itens = itens_do_evento(pagina)
        data = data_da_sessao(pagina)
        if itens and data is None:
            raise ValueError(f"sessão {evento} sem data: não dá para saber de que lado do lacre está")
        return evento, data, itens

    def votacao(tarefa: tuple[int, str, dict]) -> str:
        evento, data, item = tarefa
        do_painel = item["sistema"] == "painel"
        copia = cache / item["sistema"] / f"{item['item']}.html"
        _baixar_uma_vez(url_painel(item["item"]) if do_painel else url_portal(evento, item["item"]), copia)
        lida, erro = None, None
        try:
            lida = (interpretar_painel if do_painel else interpretar_portal)(copia.read_text(encoding="utf-8", errors="replace"), incluir_prova=True, incluir_posterior=True)
            if lida is None:
                erro = "página sem votação"
            else:
                for v in lida["votos"]:
                    _voto(v["voto_bruto"])
        except Exception as falha:  # a página pode ser do período lacrado: só o tipo do erro sai daqui
            erro = type(falha).__name__
        return json.dumps(_registro(data, evento, item, lida, erro), ensure_ascii=False)

    with ThreadPoolExecutor(paralelos) as fila:
        listas = sorted(fila.map(sessao, sorted(set(int(e) for e in eventos))), key=lambda s: (s[1] or "", s[0]))
        tarefas = [(e, d, i) for e, d, itens in listas for i in sorted(itens, key=lambda i: int(i["item"]))]
        linhas = list(fila.map(votacao, tarefas))
    parcial = arquivo.with_name(arquivo.name + ".parcial")
    parcial.write_text("".join(linha + "\n" for linha in linhas), encoding="utf-8")
    os.replace(parcial, arquivo)
    os.chmod(arquivo, 0o444)
    return _metadados(arquivo)


# --------------------------------------------------------------------------
# Casamento com a votação da base
# --------------------------------------------------------------------------

# Quanto o registro oficial do resultado pode distar do fim da votação. O painel
# só dá o minuto, por isso a folga de um minuto antes.
ANTES_DO_FIM = pd.Timedelta(minutes=-1)
DEPOIS_DO_FIM = pd.Timedelta(minutes=15)

GRAUS = ("certo", "provável", "sem par")


def casar(registrada_em: pd.Timestamp, placar: tuple[int, int] | None, abertos: frozenset | None, candidatas: list[dict]) -> tuple[dict | None, str, str]:
    """Acha, entre as votações da segunda fonte no mesmo dia, a que corresponde a uma votação da base.

    Três sinais: o placar do texto oficial, a hora do registro (logo depois do
    fim) e os votos Sim e Não de cada deputado. Cada candidata traz `fim`,
    `placar` e `abertos`. Devolve (candidata, grau, critério):

    - certo      uma única candidata reúne dois sinais. Placar e hora têm precedência:
                 é o que revela a votação que está com os votos de outra;
    - provável   uma única candidata tem um sinal só, o placar ou os votos;
    - sem par    nenhuma, ou mais de uma.
    """
    na_hora = [ANTES_DO_FIM <= registrada_em - c["fim"] <= DEPOIS_DO_FIM for c in candidatas]
    no_placar = [placar is not None and c["placar"] == placar for c in candidatas]
    nos_votos = [bool(abertos) and c["abertos"] == abertos for c in candidatas]
    regras = (
        ("certo", "placar e hora", [a and b for a, b in zip(no_placar, na_hora)]),
        ("certo", "votos e hora", [a and b for a, b in zip(nos_votos, na_hora)]),
        ("certo", "placar e votos", [a and b for a, b in zip(no_placar, nos_votos)]),
        ("provável", "só o placar", no_placar),
        ("provável", "só os votos", nos_votos),
    )
    for grau, criterio, serve in regras:
        achadas = [c for c, s in zip(candidatas, serve) if s]
        if len(achadas) == 1:
            return achadas[0], grau, criterio
        if achadas:
            return None, "sem par", f"mais de uma candidata: {criterio}"
    return None, "sem par", "nenhuma candidata com o placar nem com os votos"


# Quanto a abertura registrada nos arquivos pode distar do início na segunda fonte.
FOLGA_DA_ABERTURA = pd.Timedelta(minutes=2)


def registro_mudo(sobra: dict, mudos: list[dict]) -> list[dict]:
    """Registros dos arquivos, sem voto e sem placar, que podem ser a votação `sobra`.

    Exige três sinais: a abertura registrada coincide com o início, o resultado foi
    registrado logo depois do fim e a proposição do título é uma das do registro.
    """
    proposicao = proposicao_do_titulo(sobra["titulo"])
    return [
        m
        for m in mudos
        if pd.notna(m["abertura"])
        and abs(m["abertura"] - sobra["inicio_em"]) <= FOLGA_DA_ABERTURA
        and ANTES_DO_FIM <= m["registro"] - sobra["fim"] <= DEPOIS_DO_FIM
        and proposicao in m["proposicoes"]
    ]


# --------------------------------------------------------------------------
# O que trocar na fonte primária
# --------------------------------------------------------------------------

# Maioria absoluta dos 513 deputados. Contam Sim, Não, abstenção e quem preside; a
# obstrução não conta. Nenhuma votação da base de 2019-2024 fica abaixo disso.
QUORUM = 257

COLUNAS_DE_VOTOS = ("idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura")
COLUNAS_DE_ORIENTACOES = ("idVotacao", "siglaBancada", "orientacao")
COLUNAS_DO_CASAMENTO = ("id_votacao", "data", "item", "sistema", "url", "grau", "criterio", "duplicada_de", "acao", "motivo", "nomes_sem_id")
COLUNAS_SO_NA_SEGUNDA = ("data", "evento", "item", "sistema", "titulo", "url", "natureza", "sim", "nao", "total", "tem_quorum", "id_registro", "criterio", "na_base", "erro")


def ler_jsonl(arquivo: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> list[dict]:
    """Votações do arquivo normalizado. Linha de lado não pedido é descartada pela data, sem ser interpretada."""
    lados = canonico.lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    saida = []
    with open(arquivo, encoding="utf-8") as f:
        for linha in f:
            data = re.match(r'\{"data": "(\d{4}-\d\d-\d\d)"', linha).group(1)
            if contratos.lado(data) in lados:
                saida.append(json.loads(linha))
    return saida


def _tabela(linhas: list, colunas: tuple[str, ...]) -> pd.DataFrame:
    # "str" é o tipo que `canonico.ler_csv` devolve; misturar com "string" mudaria o vazio de NaN para NA.
    return pd.DataFrame(linhas, columns=list(colunas), dtype=object).astype("str")


def construir(pasta_bruta: Path, votacoes_brutas: pd.DataFrame, votos_brutos: pd.DataFrame, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    """Diz, por regra, o que a segunda fonte corrige na primária. Não usa rede.

    Recebe `votacoes` e `votacoesVotos` como lidos dos CSV; o segundo precisa da
    coluna `deputado_nome`. Lê `votacoesOrientacoes` da pasta bruta. Devolve:

    - casamento              uma linha por votação nominal do Plenário, com voto ou só com placar no texto;
    - horarios               início e fim, para as que casam com grau certo;
    - votos_a_trocar         votos das votações cuja `acao` é "trocar";
    - votos_a_acrescentar    obstruções que faltam nas demais;
    - orientacoes_a_trocar   orientações das trocadas e das que estão com a de outra votação;
    - so_na_segunda_fonte    votações nominais que não casam com nenhuma da base, com voto ou placar.

    Uma votação é trocada quando casa com grau certo, a contagem recuperada é
    igual ao placar do texto oficial e a fonte primária (a) não tem voto nenhum
    ou (b) difere do placar do texto em mais de `canonico.DIFERENCA_GRANDE`
    votos. Registro duplicado de votação que já está na base não é trocado: a
    coluna `duplicada_de` diz qual é a que vale. A orientação de uma votação não
    trocada só é substituída quando diverge em mais de `DIFERENCA_GRANDE` bancadas
    e é idêntica à de outra votação do mesmo dia.

    Votação que só a segunda fonte tem entra na troca se os arquivos guardam o
    registro dela sem voto e sem placar (`registro_mudo`), um para um; se tem
    quórum; se todos os nomes têm id; e se a contagem da lista é igual ao placar
    da própria página, já que o texto não traz nenhum. Sem registro nos arquivos,
    fica só em `so_na_segunda_fonte`: a base não inventa id.
    """
    v = votacoes_brutas[votacoes_brutas["siglaOrgao"] == "PLEN"].drop_duplicates("id")
    lados = canonico.lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    v = v[canonico.lado_de(v["data"]).isin(lados)]
    nao_pedidas = set(votacoes_brutas.loc[~canonico.lado_de(votacoes_brutas["data"]).isin(lados), "id"])
    votos_brutos = votos_brutos[~votos_brutos["idVotacao"].isin(nao_pedidas)]
    lidas = list({(c["sistema"], c["item"]): c for c in ler_jsonl(Path(pasta_bruta) / ARQUIVO, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)}.values())
    fonte = [c for c in lidas if "erro" not in c]

    votos = votos_brutos[votos_brutos["idVotacao"].isin(v["id"])]
    da_base: dict[str, dict[int, tuple[str, str]]] = {i: {} for i in v["id"]}
    for i, dep, uf, voto in zip(votos["idVotacao"], votos["deputado_id"].astype(int), votos["deputado_siglaUf"], votos["voto"].fillna("(vazio)")):
        da_base[i][dep] = (uf, VALOR_DO_VOTO.get(voto, voto))
    placares = {i: canonico.placar_na_descricao(d) for i, d in zip(v["id"], v["descricao"])}
    placares = {i: (int(s), int(n)) if pd.notna(s) else None for i, (s, n, _) in placares.items()}
    v = v.sort_values(["data", "id"])
    dia_do_evento = {int(e): d for e, d in zip(v["idEvento"], v["data"]) if pd.notna(e) and e != "0"}
    nominal = pd.Series([bool(da_base[i]) or placares[i] is not None for i in v["id"]], index=v.index, dtype=bool)
    sem_nada, v = v[~nominal], v[nominal]

    # Candidatas: as votações das sessões daquele dia. Parte do dia porque há votação sem idEvento.
    por_dia: dict[str, list[dict]] = {}
    for c in fonte:
        dia = dia_do_evento.get(c["evento"], c["data"])
        c["inicio_em"], c["fim"] = pd.Timestamp(c["inicio"]), pd.Timestamp(c["fim"])
        c["placar"], c["abertos"], c["dia"] = (c["sim"], c["nao"]), None, dia
        c["legislatura"] = legislatura_do_dia(dia)
        por_dia.setdefault(dia, []).append(c)

    # Primeira passada, só por placar e hora, para completar os nomes por eliminação.
    nomes = cadastro_de_nomes(votos_brutos)
    registro = {i: pd.Timestamp(r) for i, r in zip(v["id"], v["dataHoraRegistro"])}
    pares = []
    for i, dia in zip(v["id"], v["data"]):
        c, grau, _ = casar(registro[i], placares[i], None, por_dia.get(dia, []))
        if grau == "certo" and _contagem(da_base[i]) == placares[i]:
            pares.append((c["legislatura"], [(n, uf) for n, _, uf, _ in c["votos"]], {d: uf for d, (uf, _) in da_base[i].items()}))
    nomes = completar_nomes(nomes, pares)
    for c in fonte:
        ids = [id_do_nome(n, uf, c["legislatura"], nomes) for n, _, uf, _ in c["votos"]]
        c["sem_id"] = sum(d is None for d in ids)
        c["por_id"] = {d: (uf, _voto(voto), partido) for d, (_, partido, uf, voto) in zip(ids, c["votos"]) if d is not None}
        if len(c["por_id"]) + c["sem_id"] != len(ids):
            c["sem_id"] = len(ids)  # dois nomes no mesmo id: não dá para confiar em nenhum
        c["abertos"] = _abertos(c["por_id"])

    casadas = {i: casar(registro[i], placares[i], _abertos(da_base[i]), por_dia.get(dia, [])) for i, dia in zip(v["id"], v["data"])}

    # Votação oficial única com mais de um id: vale o id com votos que conferem; no empate, o menor.
    donos: dict[tuple, list[str]] = {}
    for i, (c, grau, _) in casadas.items():
        if grau == "certo":
            donos.setdefault((c["sistema"], c["item"]), []).append(i)
    duplicada_de = {}
    for ids in donos.values():
        ordem = sorted(ids, key=lambda i: (_contagem(da_base[i]) != placares[i], not da_base[i], i))
        duplicada_de.update({i: ordem[0] for i in ordem[1:]})

    # O que sobrou na segunda fonte e o registro mudo que pode ser a mesma votação.
    usadas = {(c["sistema"], c["item"]) for c, _, _ in casadas.values() if c is not None}
    sobras = [c for c in lidas if (c["sistema"], c["item"]) not in usadas]
    mudos = _registros_mudos(Path(pasta_bruta), sem_nada, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    possiveis = {(c["sistema"], c["item"]): registro_mudo(c, mudos.get(c["dia"], [])) for c in sobras if "erro" not in c}
    vezes = pd.Series([m["id"] for ms in possiveis.values() for m in ms], dtype=object).value_counts()
    recuperadas, so_na_segunda = {}, []
    for c in sobras:
        legivel = "erro" not in c
        ms = possiveis.get((c["sistema"], c["item"]), [])
        achado = ms[0]["id"] if len(ms) == 1 and vezes[ms[0]["id"]] == 1 else None
        total = sum(voto != "Obstrução" for *_, voto in c["votos"]) if legivel else None
        natureza = natureza_do_titulo(c["titulo"])
        entra = achado is not None and natureza == "câmara" and total >= QUORUM and not c["sem_id"] and _contagem(c["por_id"]) == c["placar"]
        if entra:
            recuperadas[achado] = c
        sim, nao = c["placar"] if legivel and natureza != "eleição" else (None, None)
        criterio = "abertura, registro e proposição" if achado else ("mais de um registro possível" if ms else None)
        so_na_segunda.append((c.get("dia", c["data"]), c["evento"], c["item"], c["sistema"], c["titulo"], _url(c), natureza, sim, nao, total, legivel and total >= QUORUM, achado, criterio, entra, c.get("erro")))

    orientacoes_brutas = canonico.ler_anual(Path(pasta_bruta), "votacoesOrientacoes", list(COLUNAS_DE_ORIENTACOES), incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    orient = orientacoes_brutas[orientacoes_brutas["idVotacao"].isin(v["id"]) & orientacoes_brutas["orientacao"].notna()]
    da_primaria: dict[str, dict[str, str]] = {}
    for i, b, o in zip(orient["idVotacao"], orient["siglaBancada"], orient["orientacao"]):
        da_primaria.setdefault(i, {})[b] = o

    casamento, horarios, trocar, acrescentar, orientacoes = [], [], [], [], []
    v = pd.concat([v, sem_nada[sem_nada["id"].isin(recuperadas)]]).sort_values(["data", "id"])
    for i, dia in zip(v["id"], v["data"]):
        c, grau, criterio = casadas[i] if i in casadas else (recuperadas[i], "certo", "abertura, registro e proposição")
        base, placar = da_base[i], placares[i]
        contagem = _contagem(base)
        acao, motivo = "manter", ""
        errada = not base or (placar is not None and abs(contagem[0] - placar[0]) + abs(contagem[1] - placar[1]) > canonico.DIFERENCA_GRANDE)
        if errada:
            problema = "sem voto na fonte primária" if not base else "votos da fonte primária não batem com o texto"
            if i in recuperadas:
                acao, motivo = "trocar", "sem voto e sem placar na fonte primária"
            elif grau != "certo":
                motivo = f"{problema}; casamento não é certo"
            elif i in duplicada_de:
                motivo = f"{problema}; registro duplicado"
            elif c["sem_id"]:
                motivo = f"{problema}; há nome sem id"
            elif _contagem(c["por_id"]) != placar:
                motivo = f"{problema}; a segunda fonte também não bate com o texto"
            else:
                acao, motivo = "trocar", problema
        if grau == "certo":
            horarios.append((i, pd.Timestamp(c["inicio"]), c["fim"]))
            if acao == "trocar":
                trocar += [(i, None, voto if voto != "(vazio)" else None, d, partido, uf, c["legislatura"]) for d, (uf, voto, partido) in sorted(c["por_id"].items())]
            elif base and not c["sem_id"] and all(d in c["por_id"] and c["por_id"][d][1] == voto for d, (_, voto) in base.items()):
                faltam = [(d, x) for d, x in sorted(c["por_id"].items()) if d not in base and x[1] == "Obstrução"]
                acrescentar += [(i, None, voto, d, partido, uf, c["legislatura"]) for d, (uf, voto, partido) in faltam]
            certas = {b: o for b, o in c["orientacoes"] if o}
            atual = da_primaria.get(i, {})
            divergem = sum(atual.get(b) != certas.get(b) for b in {*atual, *certas})
            de_outra = bool(certas) and divergem > canonico.DIFERENCA_GRANDE and any(atual == {b: o for b, o in d["orientacoes"] if o} for d in por_dia[dia] if d is not c)
            if acao == "trocar" or de_outra:
                orientacoes += [(i, b, o or None) for b, o in c["orientacoes"]]
        casamento.append((i, dia, c and c["item"], c and c["sistema"], c and _url(c), grau, criterio, duplicada_de.get(i), acao, motivo, c and c["sem_id"]))

    tabela_casamento = _tabela(casamento, COLUNAS_DO_CASAMENTO)
    tabela_casamento["nomes_sem_id"] = pd.to_numeric(tabela_casamento["nomes_sem_id"]).astype("Int64")
    tabela_horarios = pd.DataFrame(horarios, columns=["id_votacao", "inicio", "fim"]).astype({"id_votacao": "str", "inicio": "datetime64[s]", "fim": "datetime64[s]"})
    return {
        "casamento": tabela_casamento,
        "horarios": tabela_horarios,
        "votos_a_trocar": _tabela(trocar, COLUNAS_DE_VOTOS),
        "votos_a_acrescentar": _tabela(acrescentar, COLUNAS_DE_VOTOS),
        "orientacoes_a_trocar": _tabela(orientacoes, COLUNAS_DE_ORIENTACOES),
        "so_na_segunda_fonte": _tabela_das_sobras(so_na_segunda),
    }


def _url(c: dict) -> str:
    return url_painel(c["item"]) if c["sistema"] == "painel" else url_portal(c["evento"], c["item"])


def _registros_mudos(pasta: Path, sem_nada: pd.DataFrame, *, incluir_prova: bool, incluir_posterior: bool) -> dict[str, list[dict]]:
    """Por dia, os registros do Plenário sem voto e sem placar, com horários e proposições."""
    prop = canonico.ler_anual(pasta, "votacoesProposicoes", ["idVotacao", "proposicao_siglaTipo", "proposicao_numero", "proposicao_ano"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    prop = prop[prop["idVotacao"].isin(sem_nada["id"])].dropna()
    das_votacoes: dict[str, set] = {}
    for i, sigla, numero, ano in prop.itertuples(index=False):
        das_votacoes.setdefault(i, set()).add((sigla, int(numero), int(ano)))
    saida: dict[str, list[dict]] = {}
    for i, dia, registro, abertura in zip(sem_nada["id"], sem_nada["data"], sem_nada["dataHoraRegistro"], sem_nada["ultimaAberturaVotacao_dataHoraRegistro"]):
        saida.setdefault(dia, []).append({"id": i, "registro": pd.Timestamp(registro), "abertura": pd.Timestamp(abertura), "proposicoes": das_votacoes.get(i, set())})
    return saida


def _tabela_das_sobras(linhas: list[tuple]) -> pd.DataFrame:
    tabela = pd.DataFrame(sorted(linhas, key=lambda l: (l[0], l[1], l[3], int(l[2]))), columns=list(COLUNAS_SO_NA_SEGUNDA), dtype=object)
    for coluna in ("evento", "sim", "nao", "total"):
        tabela[coluna] = pd.to_numeric(tabela[coluna]).astype("Int64")
    for coluna in ("tem_quorum", "na_base"):
        tabela[coluna] = tabela[coluna].astype(bool)
    return tabela.astype({c: "str" for c in ("data", "item", "sistema", "titulo", "url", "natureza", "id_registro", "criterio", "erro")})


def sobras(pasta_bruta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    """A tabela `so_na_segunda_fonte`, a partir da pasta bruta. Para a medida da parada 1."""
    votacoes = canonico.ler_anual(Path(pasta_bruta), "votacoes", incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    votos = canonico.ler_anual(Path(pasta_bruta), "votacoesVotos", [*COLUNAS_DE_VOTOS, "deputado_nome"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    return construir(pasta_bruta, votacoes, votos, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)["so_na_segunda_fonte"]


def contagem_das_sobras(sobras: pd.DataFrame) -> dict[str, int]:
    """O que a parada 1 precisa somar: votações da Câmara, com voto aberto, que ficaram fora da base."""
    da_camara = sobras[sobras["natureza"] == "câmara"]
    fora = da_camara[~da_camara["na_base"]]
    return {
        "da_camara": len(da_camara),
        "recuperadas": int(da_camara["na_base"].sum()),
        "fora_com_quorum": int(fora["tem_quorum"].sum()),
        "fora_sem_quorum": int((~fora["tem_quorum"]).sum()),
        "fora_com_registro": int(fora["id_registro"].notna().sum()),
        "do_congresso": int((sobras["natureza"] == "congresso").sum()),
        "eleicoes": int((sobras["natureza"] == "eleição").sum()),
    }


def aplicar_votos(votos_brutos: pd.DataFrame, correcoes: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Votos brutos já corrigidos, com a coluna `fonte` ("dados abertos" ou "segunda fonte")."""
    trocar, acrescentar = correcoes["votos_a_trocar"], correcoes["votos_a_acrescentar"]
    mantidos = votos_brutos[~votos_brutos["idVotacao"].isin(trocar["idVotacao"])]
    novos = pd.concat([trocar, acrescentar]).assign(fonte="segunda fonte")
    return pd.concat([mantidos.assign(fonte="dados abertos"), novos], ignore_index=True)


def aplicar_orientacoes(orientacoes_brutas: pd.DataFrame, correcoes: dict[str, pd.DataFrame]) -> pd.DataFrame:
    trocar = correcoes["orientacoes_a_trocar"]
    return pd.concat([orientacoes_brutas[~orientacoes_brutas["idVotacao"].isin(trocar["idVotacao"])], trocar], ignore_index=True)


def aplicar_horarios(por_votacao: pd.DataFrame, correcoes: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Corrige `aberta_em` e `ultimo_voto_em` onde os votos não trazem hora própria.

    `por_votacao` tem o id no índice. Hora própria falta quando não há hora
    nenhuma ou quando todos os votos têm a mesma: nesse caso a fonte repetiu a
    hora do registro do resultado. Nas demais, vale a hora dos votos.
    """
    horarios = correcoes["horarios"].set_index("id_votacao").reindex(por_votacao.index)
    sem_hora = por_votacao["aberta_em"].isna() | (por_votacao["aberta_em"] == por_votacao["ultimo_voto_em"])
    trocar = sem_hora & horarios["inicio"].notna()
    saida = por_votacao.copy()
    saida["aberta_em"] = saida["aberta_em"].mask(trocar, horarios["inicio"])
    saida["ultimo_voto_em"] = saida["ultimo_voto_em"].mask(trocar, horarios["fim"])
    return saida


def _contagem(por_id: dict[int, tuple]) -> tuple[int, int]:
    """(Sim, Não) contados nos votos individuais."""
    return sum(x[1] == "Sim" for x in por_id.values()), sum(x[1] == "Não" for x in por_id.values())


def _abertos(por_id: dict[int, tuple]) -> frozenset:
    """Quem votou Sim ou Não, e como."""
    return frozenset((d, x[1]) for d, x in por_id.items() if x[1] in ("Sim", "Não"))
