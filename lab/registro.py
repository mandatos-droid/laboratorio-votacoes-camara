"""Registro bitemporal: quando o sistema conheceu cada versão de cada dado.

A base já diz quando um fato ficou público no mundo (`publico_em`). Este módulo
guarda o segundo relógio: em que captura cada versão apareceu (`visto_de`) e em
que captura deixou de valer (`visto_ate`). Com os dois, o modo estrito responde
"o que o sistema já tinha em mãos antes do corte?".

Tudo cabe no Git, em `registro/`, e só cresce por acréscimo:

    livro/<captura>.csv.gz             unidades novas, alteradas ou removidas
    livro/<captura>.json               ficha: instante, contagens e hash do livro
    conteudo/<captura>/<período>/<tabela>.parquet  linhas das unidades novas ou alteradas

A ficha é gravada por último: captura sem ficha não existe para a leitura, e
uma gravação interrompida é refeita por inteiro.

O conteúdo da primeira captura não é guardado: só as suas impressões digitais.

Impressão digital (versão 1), que não depende de pandas nem de pyarrow:

1. cada célula vira texto: inteiro em decimal; número inteiro guardado como
   real, igual ao inteiro; outro real pelo `repr` do Python; data e hora em
   ISO com segundos (e microssegundos, se houver); booleano como `true` ou
   `false`; texto sem alteração;
2. célula nula é omitida. Por isso criar uma coluna vazia não muda nada, e
   nulo é diferente de texto vazio;
3. célula preenchida vira `nome=tamanho:valor;`, com o tamanho em caracteres,
   o que impede que dois conteúdos diferentes deem o mesmo texto;
4. as células da linha são unidas em ordem alfabética do nome da coluna;
5. as linhas da unidade são ordenadas, unidas por quebra de linha, codificadas
   em UTF-8 e resumidas em SHA-256. Linha repetida conta.

O livro não conhece os lados do lacre, que mudam de lugar quando uma prova é
aberta (D-086). Ele divide o tempo em períodos fixos, `PERIODOS`, com os nomes
que as primeiras capturas gravaram: `@prova` é e será sempre 2025–2026, a
primeira prova, e `@posterior` é 2027, a segunda. Assim a troca dos lados não
muda o nome de nenhuma unidade.

O conteúdo de algumas muda, e quem mudou foi o código, não a fonte: o desenvolvimento
passou a ser montado lendo também 2025–2026, e parte das linhas anteriores a 2025 difere
da que só lia até 2024 (D-053). Na primeira captura com o código novo, 42 unidades mudam
por isso: 36 aparecem como alteradas e 6 como removidas, em `autores_de_proposicao` (38)
e `proposicoes` (4). Alternar código antigo e novo muda as unidades de novo a cada troca.
Por isso o código da captura diária se troca uma vez só. O campo `codigo_mudou` da ficha avisa.

O conteúdo do que muda é gravado nos três lados, inclusive o da prova (protocolo
2.0, seção 7): é o que permitirá, na segunda prova, usar só o que o sistema já
tinha visto. Nenhuma regra, variável ou modelo lê este registro. As capturas de
antes dessa mudança não guardaram o conteúdo de 2025–2026, só a impressão (D-047).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from . import canonico, contratos

# Colunas que formam a unidade de versão de cada tabela. Tabela nova entra na
# base declarando aqui a sua unidade e, em `contratos`, a sua data de lacre.
#
# Em `eventos_de_mandato` a unidade é o deputado em um instante, e não o
# deputado inteiro. Se fosse o deputado, cada evento novo faria todo o histórico
# dele contar como visto só agora, e no modo estrito ele sumiria do exercício.
UNIDADES: dict[str, tuple[str, ...]] = {
    "votacoes": ("id_votacao",),
    "resultados": ("id_votacao",),
    "registros_previos": ("id_votacao",),
    "votos": ("id_votacao",),
    "orientacoes": ("id_votacao",),
    "orientacao_por_partido": ("id_votacao",),
    "eventos_de_mandato": ("id_deputado", "quando"),
    "sessoes": ("id_evento",),
    "presencas": ("id_evento",),
    "objetos_possiveis": ("id_votacao",),
    "objeto_previo": ("id_votacao",),
    "objeto_auditado": ("id_votacao",),
    # Tabelas legislativas. As de proposição têm centenas de milhares de linhas: a unidade
    # é o bloco de 100 ids vizinhos (ids crescem com o tempo, então um bloco se completa
    # em menos de um dia de apresentações). Custo: uma proposição nova adia em até uma
    # captura o `visto_de` das vizinhas de bloco. Adia, nunca adianta.
    "proposicoes": ("id_proposicao//100",),
    "autores_de_proposicao": ("id_proposicao//100",),
    "temas_de_proposicao": ("id_proposicao//100",),
    "orgaos": ("id_orgao",),
    "membros_de_orgao": ("id_orgao",),
    "frentes": ("id_frente",),
    "membros_de_frente": ("id_frente",),
}

# Colunas que são retrato do dia da captura (situação, último andamento, relator...).
# Mudam o tempo todo sem que a informação de entrada mude; ficam fora da impressão
# digital, senão uma proposição em tramitação nunca teria `visto_de` estável.
def _fora_da_impressao(nome: str) -> set[str]:
    from . import legislativo

    if nome == "eventos_de_mandato":
        return {"sequencia"}  # posição no histórico: muda quando a fonte insere um evento antigo
    if nome not in {t.nome for t in legislativo.TABELAS}:
        return set()
    fora = {c.nome for c in contratos.POR_NOME[nome].colunas if c.uso == "auditoria"}
    if nome in _DATADAS_PELA_CAPTURA:
        fora.add("publico_em")
    return fora


def _so_retrato(nome: str) -> set[str]:
    """Colunas que não entram na impressão digital por serem retrato do dia da captura.

    Não são gravadas no conteúdo do livro: não fazem falta para conferir a versão e
    podem trazer, em linha de antes do lacre, o que aconteceu dentro dele (D-060).
    """
    return _fora_da_impressao(nome) - {"publico_em", "sequencia"}


# Os períodos do livro: primeiro dia, sufixo da unidade e pasta do conteúdo. São fixos: os
# nomes vêm de quando 2025-2026 era a prova e 2027 em diante era o lado posterior, e mudar
# um deles faria milhares de unidades parecerem novas. Prova nova pede período novo no fim da
# lista, e todo limite entre lados do lacre tem de ser limite de período.
PERIODOS = (
    ("0001-01-01", "", ""),
    ("2025-01-01", "@prova", "2025-2026"),
    ("2027-01-01", "@posterior", "posterior"),
    ("2028-01-01", "@2028", "2028"),
)
PASTA_DO_SUFIXO = {sufixo: pasta for _, sufixo, pasta in PERIODOS}

# Tabelas cuja unidade de versão pode ter linhas de mais de um período (um bloco de
# proposições de dezembro de 2024 e janeiro de 2025; um órgão com membros de antes e de
# depois). No livro, a parte de cada período leva o sufixo dele no nome da unidade.
_CRUZAM_PERIODOS = ("proposicoes", "autores_de_proposicao", "temas_de_proposicao", "orgaos", "membros_de_orgao", "frentes", "membros_de_frente")

# Tabelas em que a fonte não data a informação e a data pública é a da própria captura
# (tema de proposição; órgão ou frente sem data de criação). Se a data pública entrasse
# na impressão digital, todas as linhas "mudariam" a cada captura.
_DATADAS_PELA_CAPTURA = ("temas_de_proposicao", "orgaos", "frentes")

FUSO = ZoneInfo("America/Sao_Paulo")
# Colunas que dizem desde quando uma linha pode ser usada. `registrado_em` libera
# os registros da própria votação (`Visao.registros_previos_da_votacao`).
RELOGIOS = ("publico_em", "registrado_em", "evidencia_em", "conhecido_em")
COLUNAS_DO_LIVRO = ["tabela", "unidade", "impressao", "linhas", "situacao"]
SITUACOES = ("nova", "alterada", "removida")
_NOME_DE_CAPTURA = re.compile(r"\d{4}-\d{2}-\d{2}[0-9A-Za-z-]*")

# O que define as tabelas canônicas. Se algo aqui muda entre duas capturas, a
# impressão de uma unidade pode mudar sem que a fonte tenha mudado.
_CODIGO_DA_BASE = ("canonico.py", "contratos.py", "fontes.py", "legislativo.py", "objetos.py", "segunda_fonte.py", "referencia/bancadas.csv")


class ErroDeRegistro(Exception):
    """O livro e o que se pede dele não combinam."""


def versao_do_codigo() -> str:
    """Resumo SHA-256 dos arquivos que transformam o bruto em tabela."""
    h = hashlib.sha256()
    for nome in _CODIGO_DA_BASE:
        h.update((Path(__file__).parent / nome).read_bytes())
    return h.hexdigest()


# --------------------------------------------------------------------------
# Instante da captura
# --------------------------------------------------------------------------


def hora_de_brasilia(instante_utc: str) -> pd.Timestamp:
    """Converte o `capturado_em` do manifesto (UTC) para hora de Brasília, sem fuso."""
    instante = datetime.fromisoformat(instante_utc.replace("Z", "+00:00"))
    if instante.tzinfo is None:
        raise ErroDeRegistro(f"instante sem fuso: {instante_utc}")
    return pd.Timestamp(instante.astimezone(FUSO).replace(tzinfo=None)).floor("s")


def instante_da_captura(manifesto: dict) -> tuple[str, str]:
    """Instante, em UTC, a partir do qual a captura conta como vista, e a sua origem.

    É o maior `capturado_em` entre os arquivos baixados. Os reaproveitados são
    de captura anterior e não contam. Se algum baixado não tiver o campo, vale o
    fim do dia da captura em Brasília: o instante verdadeiro se perdeu e
    adiantá-lo seria vazamento.
    """
    instantes = [meta.get("capturado_em") for meta in manifesto["arquivos"].values() if meta.get("origem") != "reaproveitado"]
    if instantes and all(instantes):
        return max(instantes), "manifesto"
    fim_do_dia = datetime.fromisoformat(manifesto["captura"][:10]).replace(hour=23, minute=59, second=59, tzinfo=FUSO)
    return fim_do_dia.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "fim do dia da captura"


# --------------------------------------------------------------------------
# Impressão digital
# --------------------------------------------------------------------------


def _valor_em_texto(valor: object) -> str:
    if isinstance(valor, str):
        return valor
    if isinstance(valor, (bool, np.bool_)):
        return "true" if valor else "false"
    if isinstance(valor, (int, np.integer)):
        return str(int(valor))
    if isinstance(valor, (float, np.floating)):
        return str(int(valor)) if float(valor).is_integer() else repr(float(valor))
    if isinstance(valor, (pd.Timestamp, datetime, np.datetime64)):
        instante = pd.Timestamp(valor)
        if instante.tzinfo is not None:
            raise ErroDeRegistro("data com fuso: a base usa hora de Brasília sem fuso")
        if instante.nanosecond:
            raise ErroDeRegistro("data com precisão maior que microssegundo")
        return instante.isoformat(timespec="microseconds" if instante.microsecond else "seconds")
    raise ErroDeRegistro(f"tipo sem serialização definida: {type(valor).__name__}")


def _linhas_em_texto(tabela: pd.DataFrame) -> np.ndarray:
    """Uma linha de texto por linha da tabela (passos 1 a 4 da impressão digital)."""
    saida = np.full(len(tabela), "", dtype=object)
    for nome in sorted(tabela.columns):
        codigos, distintos = pd.factorize(tabela[nome], use_na_sentinel=True)
        textos = [_valor_em_texto(v) for v in distintos]
        celulas = np.array([f"{nome}={len(t)}:{t};" for t in textos] + [""], dtype=object)
        saida = saida + celulas[codigos]  # código -1 (nulo) cai na última posição, vazia
    return saida


def chaves_de_unidade(nome: str, tabela: pd.DataFrame) -> pd.Series:
    """Texto que identifica a unidade de versão de cada linha."""
    if nome not in UNIDADES:
        raise ErroDeRegistro(f"tabela sem unidade declarada em UNIDADES: {nome}")
    partes = []
    for coluna in UNIDADES[nome]:
        coluna, _, bloco = coluna.partition("//")
        if tabela[coluna].isna().any():
            raise ErroDeRegistro(f"{nome}: há linha sem {coluna}, que faz parte da unidade")
        valores = tabela[coluna].astype("int64") // int(bloco) if bloco else tabela[coluna]
        codigos, distintos = pd.factorize(valores)
        partes.append(np.array([_valor_em_texto(v) for v in distintos], dtype=object)[codigos] if len(tabela) else np.array([], dtype=object))
    chave = partes[0]
    for parte in partes[1:]:
        chave = chave + "|" + parte
    return pd.Series(chave, index=tabela.index, dtype=object)


def impressoes(tabelas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Impressão digital e nº de linhas de cada (tabela, unidade)."""
    partes = []
    for nome in sorted(tabelas):
        tabela = tabelas[nome]
        chaves = chaves_de_unidade(nome, tabela).to_numpy(dtype=object)
        textos = _linhas_em_texto(tabela.drop(columns=[c for c in _fora_da_impressao(nome) if c in tabela.columns]))
        # A ordem é a do Python (código do caractere), igual em qualquer máquina.
        grupos: dict[str, list[str]] = {}
        for chave, texto in zip(chaves, textos):
            grupos.setdefault(chave, []).append(texto)
        unidades = sorted(grupos)
        partes.append(
            pd.DataFrame(
                {
                    "tabela": [nome] * len(unidades),
                    "unidade": unidades,
                    "impressao": [hashlib.sha256("\n".join(sorted(grupos[u])).encode("utf-8")).hexdigest() for u in unidades],
                    "linhas": [len(grupos[u]) for u in unidades],
                }
            )
        )
    if not partes:
        return pd.DataFrame({c: pd.Series(dtype="int64" if c == "linhas" else object) for c in COLUNAS_DO_LIVRO[:4]})
    return pd.concat(partes, ignore_index=True).astype({"tabela": object, "unidade": object, "impressao": object, "linhas": "int64"})


# --------------------------------------------------------------------------
# Livro de capturas
# --------------------------------------------------------------------------


def _fichas(pasta: Path) -> list[dict]:
    fichas = [json.loads(c.read_text(encoding="utf-8")) for c in sorted((Path(pasta) / "livro").glob("*.json"), key=lambda c: c.stem)]
    instantes = [f["capturado_em"] for f in fichas]
    if any(b <= a for a, b in zip(instantes, instantes[1:])):
        raise ErroDeRegistro("as capturas do livro não estão em ordem de tempo")
    return fichas


def ler_livro(pasta: Path) -> pd.DataFrame:
    """Todas as mudanças de todas as capturas, em ordem. `visto_em` é hora de Brasília.

    `attrs["capturas"]` lista todas as capturas, inclusive as que não trouxeram mudança.
    """
    partes, capturas = [], []
    for ficha in _fichas(pasta):
        conteudo = gzip.decompress((Path(pasta) / "livro" / f"{ficha['captura']}.csv.gz").read_bytes())
        if hashlib.sha256(conteudo).hexdigest() != ficha["sha256_do_livro"]:
            raise ErroDeRegistro(f"o livro da captura {ficha['captura']} não confere com a ficha")
        linhas = [linha.split(";") for linha in conteudo.decode("utf-8").splitlines()[1:]]
        parte = pd.DataFrame(linhas, columns=COLUNAS_DO_LIVRO, dtype=object).astype({"linhas": "int64"})
        parte.insert(0, "captura", ficha["captura"])
        parte.insert(1, "visto_em", hora_de_brasilia(ficha["capturado_em"]))
        partes.append(parte)
        capturas.append(ficha["captura"])
    colunas = ["captura", "visto_em", *COLUNAS_DO_LIVRO]
    livro = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=colunas, dtype=object)
    livro["visto_em"] = livro["visto_em"].astype("datetime64[s]")
    livro["linhas"] = livro["linhas"].astype("int64")
    livro.attrs["capturas"] = capturas
    return livro


def versoes(livro: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por versão de cada unidade, com `visto_de` e `visto_ate` (vazio se ainda vale).

    Uma versão que sai e volta igual abre um período novo: no meio tempo o
    sistema não a via.
    """
    v = livro.reset_index(drop=True)
    por_unidade = v.groupby(["tabela", "unidade"], sort=False)
    v["visto_de"] = v["visto_em"]
    v["visto_ate"] = por_unidade["visto_em"].shift(-1)
    v["captura_final"] = por_unidade["captura"].shift(-1)
    v = v[v["situacao"] != "removida"]
    return v[["tabela", "unidade", "impressao", "linhas", "captura", "visto_de", "captura_final", "visto_ate"]].reset_index(drop=True)


def estado(livro: pd.DataFrame, ate_captura: str | None = None) -> pd.DataFrame:
    """Versão vigente de cada unidade logo depois da captura dada (padrão: a última)."""
    if ate_captura is not None:
        if ate_captura not in livro.attrs.get("capturas", list(livro["captura"].unique())):
            raise ErroDeRegistro(f"captura fora do livro: {ate_captura}")
        livro = livro[livro["captura"] <= ate_captura]
    ultima = livro.drop_duplicates(["tabela", "unidade"], keep="last")
    vigente = ultima[ultima["situacao"] != "removida"].rename(columns={"visto_em": "visto_de"})
    return vigente[["tabela", "unidade", "impressao", "linhas", "captura", "visto_de"]].sort_values(["tabela", "unidade"]).reset_index(drop=True)


def _mudancas(anterior: pd.DataFrame, atual: pd.DataFrame) -> pd.DataFrame:
    junto = anterior[["tabela", "unidade", "impressao", "linhas"]].merge(atual, on=["tabela", "unidade"], how="outer", suffixes=("_antes", ""))
    situacao = np.select(
        [junto["impressao_antes"].isna(), junto["impressao"].isna(), junto["impressao_antes"] != junto["impressao"]],
        ["nova", "removida", "alterada"],
        default="igual",
    )
    junto["situacao"] = situacao
    junto = junto[junto["situacao"] != "igual"]
    # Na remoção ficam a impressão e a contagem da versão que saiu.
    junto["impressao"] = junto["impressao"].fillna(junto["impressao_antes"])
    junto["linhas"] = junto["linhas"].fillna(junto["linhas_antes"]).astype("int64")
    return junto[COLUNAS_DO_LIVRO].sort_values(["tabela", "unidade"]).reset_index(drop=True)


# --------------------------------------------------------------------------
# Gravação
# --------------------------------------------------------------------------


def _conferir_lado(nome: str, tabela: pd.DataFrame, lado: str) -> None:
    """Impede que linha de um lado seja gravada como de outro."""
    if not (canonico.lado_de(tabela[contratos.POR_NOME[nome].lado_do_lacre]) == lado).all():
        raise ErroDeRegistro(f"{nome}: há linha do outro lado do lacre entre as de {lado}")


def _gravar_atomico(destino: Path, conteudo: bytes) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    parcial.write_bytes(conteudo)
    os.replace(parcial, destino)


def _sufixo_do_periodo(nome: str, tabela: pd.DataFrame) -> pd.Series:
    """Sufixo do período de cada linha, pela mesma data que decide o lado do lacre."""
    datas = pd.to_datetime(tabela[contratos.POR_NOME[nome].lado_do_lacre])
    if datas.isna().any():
        raise ErroDeRegistro(f"{nome}: há linha sem a data que diz o período")
    inicios = np.array([inicio for inicio, _, _ in PERIODOS], dtype="datetime64[s]")
    posicao = np.searchsorted(inicios, datas.to_numpy(dtype="datetime64[s]"), side="right") - 1
    return pd.Series(np.array([sufixo for _, sufixo, _ in PERIODOS], dtype=object)[posicao], index=tabela.index, dtype=object)


def _por_periodo(nome: str, tabela: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """As linhas de cada período que aparece na tabela, pelo sufixo."""
    sufixos = _sufixo_do_periodo(nome, tabela)
    return {sufixo: tabela[sufixos == sufixo] for sufixo in PASTA_DO_SUFIXO if (sufixos == sufixo).any()}


def _unidades(nome: str, tabela: pd.DataFrame, sufixo: str) -> pd.Series:
    """Nome, no livro, da unidade de cada linha: a chave, mais o sufixo do período nas tabelas que os cruzam."""
    chaves = chaves_de_unidade(nome, tabela)
    return chaves + sufixo if nome in _CRUZAM_PERIODOS and len(chaves) else chaves


def _impressoes_no_livro(tabelas: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """`impressoes`, com as unidades como o livro as nomeia: uma por período nas tabelas que os cruzam."""
    partes = [impressoes({nome: t for nome, t in tabelas.items() if nome not in _CRUZAM_PERIODOS})]
    for nome in (n for n in tabelas if n in _CRUZAM_PERIODOS):
        for sufixo, linhas in _por_periodo(nome, tabelas[nome]).items():
            do_periodo = impressoes({nome: linhas})
            partes.append(do_periodo.assign(unidade=do_periodo["unidade"] + sufixo))
    return pd.concat(partes, ignore_index=True)


def registrar(captura: str, capturado_em: str, tabelas_dev: dict[str, pd.DataFrame], tabelas_prova: dict[str, pd.DataFrame], tabelas_posteriores: dict[str, pd.DataFrame], pasta_registro: Path) -> dict:
    """Compara a captura com o estado anterior e acrescenta as mudanças ao registro.

    `capturado_em` é o instante em UTC dado por `instante_da_captura`. Registrar
    de novo a mesma captura não grava nada; o resumo traz `ja_registrada` e
    quantas unidades diferem do que está no livro.

    Do que mudou é gravado o conteúdo, nos três lados. A ficha mantém o campo
    `so_impressao_digital`, que nas capturas antigas trazia a prova: hoje, vazio.

    `codigo_mudou` avisa que o código da base não é o da captura anterior: parte
    das alterações pode ser nossa, e não da fonte.
    """
    pasta = Path(pasta_registro)
    if not _NOME_DE_CAPTURA.fullmatch(captura):
        raise ErroDeRegistro(f"nome de captura inválido: {captura}")
    if not set(tabelas_dev) == set(tabelas_prova) == set(tabelas_posteriores):
        raise ErroDeRegistro("os três lados do lacre precisam ter as mesmas tabelas")
    lados = {"desenvolvimento": tabelas_dev, "prova": tabelas_prova, "posterior": tabelas_posteriores}
    for lado, tabelas in lados.items():
        for nome, tabela in tabelas.items():
            _conferir_lado(nome, tabela, lado)

    atual = pd.concat([_impressoes_no_livro(tabelas) for tabelas in lados.values()], ignore_index=True)
    if atual.duplicated(["tabela", "unidade"]).any():
        raise ErroDeRegistro("há unidade dividida entre lados do lacre")

    livro = ler_livro(pasta)
    capturas = livro.attrs["capturas"]
    if captura in capturas:
        ficha = json.loads((pasta / "livro" / f"{captura}.json").read_text(encoding="utf-8"))
        return {**ficha, "ja_registrada": True, "unidades_que_diferem_do_livro": len(_mudancas(estado(livro, captura), atual))}
    if capturas:
        ultima = _fichas(pasta)[-1]
        if captura <= ultima["captura"] or hora_de_brasilia(capturado_em) <= hora_de_brasilia(ultima["capturado_em"]):
            raise ErroDeRegistro(f"a captura {captura} não é posterior à última registrada ({ultima['captura']}, {ultima['capturado_em']})")
    faltam = set(livro["tabela"]) - set(tabelas_dev)
    if faltam:
        raise ErroDeRegistro(f"tabelas que já estão no livro não vieram nesta captura: {', '.join(sorted(faltam))}")

    mudancas = _mudancas(estado(livro), atual)
    texto = ";".join(COLUNAS_DO_LIVRO) + "\n" + "".join(";".join(map(str, linha)) + "\n" for linha in mudancas.itertuples(index=False))
    if mudancas["unidade"].str.contains(r"[;\n\r]", regex=True).any():
        raise ErroDeRegistro("identificador de unidade com separador")

    # Sobra de uma gravação interrompida: não há ficha, então não vale nada.
    destino = pasta / "conteudo" / captura
    if destino.exists():
        shutil.rmtree(destino)
    linhas_guardadas = {lado: 0 for lado in lados}
    if capturas:
        com_conteudo = mudancas[mudancas["situacao"] != "removida"].groupby("tabela")["unidade"].agg(set)
        for lado, tabelas in lados.items():
            for nome, unidades in com_conteudo.items():
                for sufixo, tabela in _por_periodo(nome, tabelas[nome]).items():
                    linhas = tabela[_unidades(nome, tabela, sufixo).isin(unidades)]
                    # Retrato do dia (último despacho, situação, relator) fica fora: uma proposição de
                    # 2023 que mude levaria ao repositório o andamento dela no período lacrado.
                    linhas = linhas.drop(columns=[c for c in _so_retrato(nome) if c in linhas.columns])
                    if len(linhas):
                        arquivo = destino / PASTA_DO_SUFIXO[sufixo] / f"{nome}.parquet"
                        arquivo.parent.mkdir(parents=True, exist_ok=True)
                        linhas.to_parquet(arquivo, index=False, compression="zstd")
                        linhas_guardadas[lado] += len(linhas)

    contagem = mudancas.groupby(["tabela", "situacao"]).size()
    codigo = versao_do_codigo()
    ficha = {
        "captura": captura,
        "capturado_em": capturado_em,
        "visto_de": hora_de_brasilia(capturado_em).isoformat(),
        "primeira": not capturas,
        "codigo_da_base": codigo,
        "codigo_mudou": bool(capturas) and ultima["codigo_da_base"] != codigo,
        "unidades": len(atual),
        "mudancas": {s: int((mudancas["situacao"] == s).sum()) for s in SITUACOES},
        "mudancas_por_tabela": {t: {s: int(contagem.get((t, s), 0)) for s in SITUACOES} for t in sorted(set(mudancas["tabela"]))},
        "linhas_guardadas": linhas_guardadas,
        "so_impressao_digital": [],
        "sha256_do_livro": hashlib.sha256(texto.encode("utf-8")).hexdigest(),
    }
    _gravar_atomico(pasta / "livro" / f"{captura}.csv.gz", gzip.compress(texto.encode("utf-8"), compresslevel=9, mtime=0))
    _gravar_atomico(pasta / "livro" / f"{captura}.json", (json.dumps(ficha, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    return {**ficha, "ja_registrada": False, "unidades_que_diferem_do_livro": 0}


# --------------------------------------------------------------------------
# Leitura no tempo
# --------------------------------------------------------------------------


def recuperar_versao(tabela: str, unidade: str, captura: str, pasta_registro: Path) -> pd.DataFrame:
    """Linhas de uma unidade como vigoravam logo depois da captura dada.

    Unidade é a do livro, com o sufixo do período onde houver. Versão da primeira
    captura não tem conteúdo guardado, nem a de 2025–2026 anterior à D-086.
    """
    vigente = estado(ler_livro(pasta_registro), captura)
    achada = vigente[(vigente["tabela"] == tabela) & (vigente["unidade"] == unidade)]
    if achada.empty:
        raise ErroDeRegistro(f"{tabela} {unidade} não existia na captura {captura}")
    versao = achada.iloc[0]
    linhas = pd.DataFrame()
    for sufixo, subpasta in PASTA_DO_SUFIXO.items():
        arquivo = Path(pasta_registro) / "conteudo" / versao["captura"] / subpasta / f"{tabela}.parquet"
        if linhas.empty and arquivo.exists():
            guardadas = pd.read_parquet(arquivo)
            linhas = guardadas[_unidades(tabela, guardadas, sufixo) == unidade].reset_index(drop=True)
    if linhas.empty:
        raise ErroDeRegistro(f"sem conteúdo guardado para {tabela} {unidade}: a versão é da primeira captura, ou de 2025–2026 quando era período lacrado")
    if impressoes({tabela: linhas})["impressao"].iloc[0] != versao["impressao"]:
        raise ErroDeRegistro(f"o conteúdo guardado de {tabela} {unidade} não confere com o livro")
    return linhas


def modo_estrito(tabelas: dict[str, pd.DataFrame], livro: pd.DataFrame, ate_captura: str | None = None) -> dict[str, pd.DataFrame]:
    """Cópias das tabelas em que nada é público antes de o sistema ter capturado.

    `publico_em`, e `registrado_em` onde existe, passa a ser o maior entre o
    original e o `visto_de` da versão vigente. As tabelas têm de ser as da última captura do livro, ou as de
    `ate_captura`: a impressão de cada unidade é conferida, porque aplicar o
    `visto_de` de uma versão ao conteúdo de outra seria vazamento.

    Serve para qualquer combinação de lados. As tabelas de cada lado têm de ser as
    de `lacre.tabelas_para_auditoria_estrutural`, unidas por `canonico.juntar`.

    Não cobre `votacoes` (é a premissa) nem a orientação da própria votação em
    H3, que `lab.tempo` entrega sem olhar `publico_em`.
    """
    vigente = estado(livro, ate_captura).set_index(["tabela", "unidade"])
    saida = {}
    for nome, tabela in tabelas.items():
        saida[nome] = tabela.copy()
        if "publico_em" not in tabela.columns or tabela.empty:
            continue
        minhas = _impressoes_no_livro({nome: tabela})
        chaves = chaves_de_unidade(nome, tabela)
        if nome in _CRUZAM_PERIODOS:  # o livro guarda à parte a porção de cada unidade que fica em cada período
            chaves = chaves + _sufixo_do_periodo(nome, tabela)
        minhas = minhas.set_index(["tabela", "unidade"])
        registradas = vigente.reindex(minhas.index)
        diferem = registradas["impressao"].isna() | (registradas["impressao"] != minhas["impressao"])
        if diferem.any():
            exemplos = ", ".join(u for _, u in minhas.index[diferem][:3])
            raise ErroDeRegistro(f"{nome}: {int(diferem.sum())} unidade(s) não conferem com o livro ({exemplos}); registre a captura antes")
        visto_de = chaves.map(registradas["visto_de"].droplevel("tabela")).astype("datetime64[s]")
        for relogio in (r for r in RELOGIOS if r in tabela.columns):
            if tabela[relogio].isna().any():
                raise ErroDeRegistro(f"{nome}: há linha sem {relogio}")
            saida[nome][relogio] = tabela[relogio].where(tabela[relogio] >= visto_de, visto_de).astype("datetime64[s]")
    return saida
