"""Constrói as tabelas canônicas a partir dos arquivos brutos.

Toda função aqui é determinística: mesma captura, mesmas tabelas. Nenhuma
linha é descartada em silêncio; o que fica de fora é contado em `qualidade`.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from . import contratos, fontes

REFERENCIA = Path(__file__).parent / "referencia" / "bancadas.csv"

# --------------------------------------------------------------------------
# Leitura
# --------------------------------------------------------------------------


def ler_csv(caminho: Path, colunas: list[str] | None = None) -> pd.DataFrame:
    """Lê um CSV da Câmara como texto puro, sem inferir tipos."""
    return pd.read_csv(caminho, sep=";", encoding="utf-8-sig", dtype=str, usecols=colunas, keep_default_na=True, na_values=[""])


def lados_incluidos(*, incluir_prova: bool, incluir_posterior: bool) -> list[str]:
    """Lados que uma leitura abre. O desenvolvimento entra sempre."""
    return ["desenvolvimento", *["prova"] * incluir_prova, *["posterior"] * incluir_posterior]


def anos_de_leitura(incluir_prova: bool, *, incluir_posterior: bool = False) -> list[int]:
    """Anos lidos dos arquivos brutos. Sem os parâmetros, nada de 2027 em diante é aberto."""
    lados = lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    return [ano for ano in fontes.anos() if contratos.lado(f"{ano}-01-01") in lados]


def legislaturas_de_leitura(*, incluir_prova: bool = False, incluir_posterior: bool = False) -> list[int]:
    """Legislaturas cujas linhas são lidas: as que começam em um dos lados pedidos. A 58ª é do lado da prova.

    É a regra de `anos_de_leitura` para as fontes que não são divididas por ano:
    histórico de mandato, membros de órgão e frentes. Quem monta o
    desenvolvimento nem lê o que a legislatura nova trouxe, e por isso o que
    ela trouxe não tem como alterar uma linha dele, qualquer que seja a data
    escrita na fonte.
    """
    lados = lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    return [leg for leg in fontes.LEGISLATURAS if contratos.lado(fontes.inicio_da_legislatura(leg)) in lados]


def lado_de(datas: pd.Series) -> pd.Series:
    """Lado do lacre de cada linha, pela data (texto ISO ou data e hora). Sem data, conta como prova."""
    lados = np.select([datas < contratos.LACRE_INICIO, datas >= contratos.LACRE_FIM], ["desenvolvimento", "posterior"], default="prova")
    return pd.Series(lados, index=datas.index, dtype=object)


def ler_anual(pasta: Path, conjunto: str, colunas: list[str] | None = None, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    caminhos = [pasta / f"{conjunto}-{ano}.csv" for ano in anos_de_leitura(incluir_prova, incluir_posterior=incluir_posterior)]
    partes = [ler_csv(caminho, colunas) for caminho in caminhos if caminho.exists()]
    if not partes:  # nenhum arquivo do conjunto no período pedido
        return pd.DataFrame({c: pd.Series(dtype=str) for c in (colunas or [])})
    return pd.concat(partes, ignore_index=True)


def _instante(serie: pd.Series) -> pd.Series:
    """Converte texto ISO em data e hora. A fonte usa horário de Brasília, sem fuso."""
    return pd.to_datetime(serie, errors="coerce", format="ISO8601").astype("datetime64[s]")


def _inteiro(serie: pd.Series) -> pd.Series:
    return pd.to_numeric(serie, errors="coerce").astype("Int64")


# --------------------------------------------------------------------------
# Regras de padronização
# --------------------------------------------------------------------------

_APELIDOS_DE_PARTIDO = {
    "SOLIDARIED": "SOLIDARIEDADE",
    "SOLIDARI": "SOLIDARIEDADE",
    "SD": "SOLIDARIEDADE",
    "REPUBLICAN": "REPUBLICANOS",
    "REPUBLIC": "REPUBLICANOS",
    "PODEMOS": "PODE",
    "PATRI": "PATRIOTA",
}


def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def sigla_de_partido(texto: object) -> object:
    """Padroniza uma sigla: sem acento, maiúscula, apelidos resolvidos.

    Não funde partidos que mudaram de nome (PRB e REPUBLICANOS continuam
    distintos): a sigla vale para a data em que foi registrada.
    """
    if not isinstance(texto, str):
        return pd.NA
    sigla = sem_acento(texto).upper().strip()
    return _APELIDOS_DE_PARTIDO.get(sigla, sigla)


VOTOS_VALIDOS = ("Sim", "Não", "Abstenção", "Obstrução", "Artigo 17")
ORIENTACOES_VALIDAS = ("Sim", "Não", "Obstrução", "Liberado")

_PLACAR = re.compile(r"sim\s*:?\s*(\d+)\s*[;:,.]?\s*n[ãa]o\s*:?\s*(\d+)", re.IGNORECASE)
_TOTAL = re.compile(r"total\s*:?\s*(\d+)", re.IGNORECASE)


def placar_na_descricao(descricao: object) -> tuple[object, object, object]:
    """Extrai (sim, não, total) do texto oficial do resultado, quando ele traz o placar."""
    if not isinstance(descricao, str):
        return (pd.NA, pd.NA, pd.NA)
    placar = _PLACAR.search(descricao)
    total = _TOTAL.search(descricao)
    if not placar:
        return (pd.NA, pd.NA, pd.NA)
    return (int(placar.group(1)), int(placar.group(2)), int(total.group(1)) if total else pd.NA)


# Diferença, em votos, a partir da qual a votação sai da avaliação: o texto
# oficial e os votos individuais contam histórias diferentes.
DIFERENCA_GRANDE = 5
INELEGIVEIS = ("sem voto aberto", "diferença grande", "votos repetidos")


def situacao_da_reconciliacao(linha) -> str:
    """Compara os votos individuais com o placar escrito no texto oficial do resultado."""
    if linha.n_sim + linha.n_nao == 0:
        return "sem voto aberto"
    if pd.isna(linha.sim_na_descricao):
        return "sem placar no texto"
    diferenca = abs(int(linha.sim_na_descricao) - int(linha.n_sim)) + abs(int(linha.nao_na_descricao) - int(linha.n_nao))
    if diferenca == 0:
        return "confere"
    return "diferença pequena" if diferenca <= DIFERENCA_GRANDE else "diferença grande"


_RESULTADO = re.compile(r"\b(aprovad[oa]s?|rejeitad[oa]s?|mantid[oa]s?|suprimid[oa]s?)\b", re.IGNORECASE)


def classe_pela_descricao(descricao: object) -> str:
    """Classe grossa do objeto, lida do texto do resultado.

    As palavras de desfecho são retiradas antes da classificação, de modo que
    trocar "Aprovado" por "Rejeitado" não muda a classe. Mesmo assim a coluna
    é tratada como resultado: a redação do texto varia com o desfecho.
    """
    if not isinstance(descricao, str):
        return "sem descrição"
    frase = _PLACAR.split(descricao)[0]
    frase = sem_acento(_RESULTADO.sub(" ", frase)).lower()
    if "requerimento" in frase:
        return "requerimento"
    if re.search(r"\b(o texto|destaque|dtq|preferencia|dispositivo|artigos?|expressao)\b", frase):
        return "destaque"
    if re.search(r"\bemendas?\b", frase) and "subemenda substitutiva" not in frase and "submenda substitutiva" not in frase:
        return "emenda"
    if re.search(r"\b(recurso|admissibilidade|parecer)\b", frase):
        return "parecer ou recurso"
    return "texto principal"


# --------------------------------------------------------------------------
# Votações, resultados e votos
# --------------------------------------------------------------------------


def _assinatura_dos_votos(votos: pd.DataFrame) -> pd.Series:
    """Uma assinatura por votação: quem votou, quando e como. Votações com a mesma assinatura têm votos idênticos."""
    linha = votos["deputado_id"].fillna("").astype(str) + "|" + votos["dataHoraVoto"].fillna("").astype(str) + "|" + votos["voto"].fillna("(vazio)").astype(str)
    ordenado = votos.assign(_linha=linha).sort_values(["idVotacao", "_linha"])
    return ordenado.groupby("idVotacao")["_linha"].agg(lambda s: hashlib.sha256("\n".join(s).encode()).hexdigest())


def sem_voto_individual(pasta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    """Votações do Plenário cujo texto oficial traz placar, mas que não têm voto individual na fonte.

    Ficam fora da base, porque não há o que prever nem conferir. São contadas na
    reconciliação para que a perda seja visível. `tem_gemea` marca as que têm,
    no mesmo dia, uma votação da base com o mesmo placar no texto (registro
    duplicado na fonte); `eleicao` marca eleições para conselhos, de voto secreto.
    """
    v = ler_anual(pasta, "votacoes", ["id", "data", "siglaOrgao", "descricao"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    com_voto = set(ler_anual(pasta, "votacoesVotos", ["idVotacao"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)["idVotacao"])
    plenario = v[v["siglaOrgao"] == "PLEN"]
    placar = plenario["descricao"].map(placar_na_descricao)
    plenario = plenario.assign(sim=[p[0] for p in placar], nao=[p[1] for p in placar])
    nominais_no_texto = plenario[plenario["sim"].notna()]
    faltam = nominais_no_texto[~nominais_no_texto["id"].isin(com_voto)].copy()
    na_base = nominais_no_texto[nominais_no_texto["id"].isin(com_voto)]
    chaves = set(zip(na_base["data"], na_base["sim"], na_base["nao"]))
    faltam["tem_gemea"] = [(d, s_, n) in chaves for d, s_, n in zip(faltam["data"], faltam["sim"], faltam["nao"])]
    faltam["eleicao"] = faltam["descricao"].str.contains("Eleit", na=False)
    return faltam[["id", "data", "tem_gemea", "eleicao"]].rename(columns={"id": "id_votacao"}).reset_index(drop=True)


def _so_dos_lados(votacoes: pd.DataFrame, votos: pd.DataFrame, lados: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tira das leituras as votações de lado não pedido e os votos delas.

    Arquivo anual pode trazer linha de outro ano. Ela sai aqui, antes de qualquer conta: senão a sigla
    de um voto de 2027 diria que uma bancada de 2024 é partido, e uma votação de 2027 poderia marcar
    como repetida uma de 2026. Voto sem a votação nos arquivos lidos é julgado pela data dele.
    """
    pedida = lado_de(votacoes["data"]).isin(lados)
    sem_votacao = ~votos["idVotacao"].isin(votacoes["id"])
    de_fora = votos["idVotacao"].isin(votacoes.loc[~pedida, "id"]) | (sem_votacao & votos["dataHoraVoto"].notna() & ~lado_de(votos["dataHoraVoto"]).isin(lados))
    return votacoes[pedida].reset_index(drop=True), votos[~de_fora].reset_index(drop=True)


def construir_votacoes_e_votos(pasta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    v = ler_anual(pasta, "votacoes", None, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    votos = ler_anual(pasta, "votacoesVotos", ["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_nome", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    v, votos = _so_dos_lados(v, votos, lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))
    from . import segunda_fonte  # importação tardia: o módulo usa este

    correcoes = segunda_fonte.construir(pasta, v, votos, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    votos = segunda_fonte.aplicar_votos(votos, correcoes)

    plenario = v[v["siglaOrgao"] == "PLEN"]
    nominais = plenario[plenario["id"].isin(votos["idVotacao"])].copy()
    votos = votos[votos["idVotacao"].isin(nominais["id"])].copy()
    assinatura = _assinatura_dos_votos(votos)

    votos["votado_em"] = _instante(votos["dataHoraVoto"])
    por_votacao = votos.groupby("idVotacao")["votado_em"].agg(aberta_em="min", ultimo_voto_em="max")
    por_votacao = segunda_fonte.aplicar_horarios(por_votacao, correcoes)
    nominais = nominais.merge(por_votacao, left_on="id", right_index=True, how="left")
    nominais["registrada_em"] = _instante(nominais["dataHoraRegistro"])
    nominais["encerrada_em"] = nominais[["registrada_em", "ultimo_voto_em"]].max(axis=1)
    nominais["data"] = pd.to_datetime(nominais["data"]).astype("datetime64[s]")
    nominais = nominais.sort_values(["data", "aberta_em", "id"]).reset_index(drop=True)
    nominais["ordem_no_dia"] = nominais.groupby("data").cumcount() + 1

    # Proposição afetada: a que coincide com o prefixo do id; senão, a de menor id.
    prop = ler_anual(pasta, "votacoesProposicoes", ["idVotacao", "proposicao_id", "proposicao_siglaTipo"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    prop = prop[prop["idVotacao"].isin(nominais["id"])].drop_duplicates()
    prop["coincide"] = prop["proposicao_id"] == prop["idVotacao"].str.split("-").str[0]
    prop["proposicao_id"] = _inteiro(prop["proposicao_id"])
    escolhida = prop.sort_values(["idVotacao", "coincide", "proposicao_id"], ascending=[True, False, True]).drop_duplicates("idVotacao")
    quantas = prop.groupby("idVotacao").size().rename("n_proposicoes")
    nominais = nominais.merge(escolhida[["idVotacao", "proposicao_id", "proposicao_siglaTipo"]], left_on="id", right_on="idVotacao", how="left").drop(columns="idVotacao")
    nominais = nominais.merge(quantas, left_on="id", right_index=True, how="left")

    votacoes = pd.DataFrame(
        {
            "id_votacao": nominais["id"],
            "data": nominais["data"],
            "ano": nominais["data"].dt.year.astype("Int64"),
            "id_evento": _inteiro(nominais["idEvento"]),
            "aberta_em": nominais["aberta_em"],
            "ordem_no_dia": nominais["ordem_no_dia"].astype("Int64"),
            "id_proposicao": nominais["proposicao_id"],
            "tipo_proposicao": nominais["proposicao_siglaTipo"],
            "n_proposicoes": nominais["n_proposicoes"].fillna(0).astype("Int64"),
        }
    )

    # Votos individuais.
    votos = votos.merge(nominais[["id", "data", "encerrada_em"]], left_on="idVotacao", right_on="id", how="left")
    voto = votos["voto"].where(votos["voto"].isin(VOTOS_VALIDOS), "(vazio)")
    tabela_votos = pd.DataFrame(
        {
            "id_votacao": votos["idVotacao"],
            "id_deputado": _inteiro(votos["deputado_id"]),
            "data": votos["data"],
            "publico_em": votos["encerrada_em"],
            "votado_em": votos["votado_em"],
            "voto_bruto": votos["voto"],
            "voto": voto,
            "escolha": voto.where(voto.isin(["Sim", "Não"])),
            "partido_bruto": votos["deputado_siglaPartido"],
            "partido": votos["deputado_siglaPartido"].map(sigla_de_partido),
            "uf": votos["deputado_siglaUf"],
            "legislatura": _inteiro(votos["deputado_idLegislatura"]),
            "fonte": votos["fonte"],
        }
    )

    # Resultados.
    contagem = tabela_votos.groupby(["id_votacao", "voto"]).size().unstack(fill_value=0)
    for valor in (*VOTOS_VALIDOS, "(vazio)"):
        if valor not in contagem:
            contagem[valor] = 0
    placar = nominais["descricao"].map(placar_na_descricao)
    resultados = pd.DataFrame(
        {
            "id_votacao": nominais["id"],
            "data": nominais["data"],
            "publico_em": nominais["encerrada_em"],
            "registrada_em": nominais["registrada_em"],
            "ultimo_voto_em": nominais["ultimo_voto_em"],
            "aprovacao": _inteiro(nominais["aprovacao"]),
            "descricao": nominais["descricao"],
            "classe_pela_descricao": nominais["descricao"].map(classe_pela_descricao),
            "sim_oficial": _inteiro(nominais["votosSim"]),
            "nao_oficial": _inteiro(nominais["votosNao"]),
            "outros_oficial": _inteiro(nominais["votosOutros"]),
            "sim_na_descricao": pd.array([p[0] for p in placar], dtype="Int64"),
            "nao_na_descricao": pd.array([p[1] for p in placar], dtype="Int64"),
            "total_na_descricao": pd.array([p[2] for p in placar], dtype="Int64"),
        }
    )
    resultados = resultados.merge(contagem, left_on="id_votacao", right_index=True, how="left")
    resultados = resultados.rename(columns={"Sim": "n_sim", "Não": "n_nao", "Abstenção": "n_abstencao", "Obstrução": "n_obstrucao", "Artigo 17": "n_artigo17", "(vazio)": "n_sem_valor"})
    for coluna in ("n_sim", "n_nao", "n_abstencao", "n_obstrucao", "n_artigo17", "n_sem_valor"):
        resultados[coluna] = resultados[coluna].fillna(0).astype("Int64")

    resultados["reconciliacao"] = [situacao_da_reconciliacao(l) for l in resultados.itertuples()]
    # Votos idênticos em mais de uma votação: fica a que confere com o texto oficial
    # (no empate, a de menor id); as demais saem da avaliação e do histórico.
    resultados["_assinatura"] = resultados["id_votacao"].map(assinatura)
    resultados["_pior"] = resultados["reconciliacao"].isin(INELEGIVEIS).astype(int) * 2 + (resultados["reconciliacao"] != "confere").astype(int)
    ordem = resultados.sort_values(["_assinatura", "_pior", "id_votacao"])
    casamento = correcoes["casamento"]
    repetidas = set(ordem[ordem.duplicated("_assinatura", keep="first")]["id_votacao"]) | set(casamento.loc[casamento["duplicada_de"].notna(), "id_votacao"])
    resultados.loc[resultados["id_votacao"].isin(repetidas) & (resultados["reconciliacao"] != "sem voto aberto"), "reconciliacao"] = "votos repetidos"
    resultados = resultados.drop(columns=["_assinatura", "_pior"])
    resultados["elegivel"] = ~resultados["reconciliacao"].isin(INELEGIVEIS)

    # Registros oficiais anteriores à votação, cada um com o seu horário.
    abertura = pd.DataFrame(
        {
            "id_votacao": nominais["id"],
            "data": nominais["data"],
            "tipo": "abertura",
            "publico_em": nominais["encerrada_em"],
            "registrado_em": _instante(nominais["ultimaAberturaVotacao_dataHoraRegistro"]),
            "texto": nominais["ultimaAberturaVotacao_descricao"],
            "id_proposicao": pd.array([pd.NA] * len(nominais), dtype="Int64"),
        }
    )
    apresentacao = pd.DataFrame(
        {
            "id_votacao": nominais["id"],
            "data": nominais["data"],
            "tipo": "apresentacao",
            "publico_em": nominais["encerrada_em"],
            "registrado_em": _instante(nominais["ultimaApresentacaoProposicao_dataHoraRegistro"]),
            "texto": nominais["ultimaApresentacaoProposicao_descricao"],
            "id_proposicao": _inteiro(nominais["ultimaApresentacaoProposicao_idProposicao"]).replace(0, pd.NA),
        }
    )
    previos = pd.concat([abertura, apresentacao], ignore_index=True)
    # Um registro lançado depois de a votação encerrar não é "prévio": sai.
    previos = previos[previos["registrado_em"].notna() & previos["texto"].notna() & (previos["registrado_em"] <= previos["publico_em"])]

    return {"votacoes": votacoes, "resultados": resultados, "votos": tabela_votos, "registros_previos": previos, "correcoes": correcoes}


# --------------------------------------------------------------------------
# Orientações
# --------------------------------------------------------------------------


def ler_referencia_de_bancadas(caminho: Path = REFERENCIA) -> pd.DataFrame:
    ref = pd.read_csv(caminho, sep=";", dtype=str, keep_default_na=False)
    ref["partidos"] = ref["partidos"].map(lambda t: [p for p in t.split("|") if p])
    return ref


MANDATOS_PRESIDENCIAIS = REFERENCIA.parent / "mandatos_presidenciais.csv"


def ler_mandatos_presidenciais(caminho: Path = MANDATOS_PRESIDENCIAIS) -> pd.DataFrame:
    """Início e fim de cada mandato presidencial. É referência fixa, não dado da captura."""
    return pd.read_csv(caminho, parse_dates=["inicio", "fim"])


def construir_orientacoes(pasta: Path, votacoes: pd.DataFrame, resultados: pd.DataFrame, partidos_conhecidos: set[str], correcoes: dict[str, pd.DataFrame], referencia: pd.DataFrame | None = None, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    """Linhas de orientação e a orientação que vale para cada partido.

    `partidos_conhecidos`: todas as siglas que existem nos lados pedidos
    (histórico de mandato e votos de qualquer votação). Serve só para reconhecer
    que uma linha é de partido; nada aqui depende de quem votou em cada votação.
    """
    referencia = ler_referencia_de_bancadas() if referencia is None else referencia
    bruto = ler_anual(pasta, "votacoesOrientacoes", ["idVotacao", "siglaBancada", "orientacao"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    from . import segunda_fonte

    bruto = segunda_fonte.aplicar_orientacoes(bruto, correcoes)
    bruto = bruto[bruto["idVotacao"].isin(votacoes["id_votacao"])].copy()
    bruto = bruto.merge(resultados[["id_votacao", "data", "publico_em"]], left_on="idVotacao", right_on="id_votacao", how="left")

    tipo_de = dict(zip(referencia["bancada"], referencia["tipo"]))
    sigla = bruto["siglaBancada"].map(sigla_de_partido)
    tipo = bruto["siglaBancada"].map(tipo_de)
    tipo = tipo.where(tipo.notna(), sigla.isin(partidos_conhecidos).map({True: "partido", False: "desconhecida"}))

    orientacoes = pd.DataFrame(
        {
            "id_votacao": bruto["idVotacao"],
            "bancada_bruta": bruto["siglaBancada"],
            "data": bruto["data"],
            "publico_em": bruto["publico_em"],
            "tipo_bancada": tipo,
            "orientacao_bruta": bruto["orientacao"],
            "orientacao": bruto["orientacao"].where(bruto["orientacao"].isin(ORIENTACOES_VALIDAS)),
        }
    ).reset_index(drop=True)

    # Quem cada linha cobre, com a precedência: partido, federação, bloco.
    linhas = []
    diretas = orientacoes[orientacoes["tipo_bancada"] == "partido"]
    linhas.append(diretas.assign(partido=diretas["bancada_bruta"].map(sigla_de_partido), precedencia=1, via="direta"))
    for _, r in referencia.iterrows():
        if r["tipo"] not in ("federacao", "bloco") or not r["partidos"]:
            continue
        via = "federacao" if r["tipo"] == "federacao" else ("bloco_pelo_nome" if r["origem"].startswith("nome") else "bloco_por_documento")
        da_bancada = orientacoes[orientacoes["bancada_bruta"] == r["bancada"]]
        for partido in r["partidos"]:
            linhas.append(da_bancada.assign(partido=partido, precedencia=2 if r["tipo"] == "federacao" else 3, via=via))
    cobertura = pd.concat(linhas, ignore_index=True)
    # Uma linha por (votação, partido): a de maior precedência. Se o partido tem
    # linha própria, é ela que vale, mesmo vazia: quem tem bancada própria e não
    # orientou não herda a orientação do bloco (decisão D-015).
    cobertura = cobertura.sort_values(["id_votacao", "partido", "precedencia", "bancada_bruta"]).drop_duplicates(["id_votacao", "partido"])
    # A tabela sai só das linhas de orientação. Não depende de quem votou, para
    # que a presença de um partido na tabela não revele participação.
    por_partido = cobertura[["id_votacao", "partido", "data", "publico_em", "orientacao", "via", "bancada_bruta"]].reset_index(drop=True)

    return {"orientacoes": orientacoes, "orientacao_por_partido": por_partido}


# --------------------------------------------------------------------------
# Histórico dos deputados, sessões e presenças
# --------------------------------------------------------------------------


def _de_legislatura_nova_com_data_antiga(eventos: pd.DataFrame) -> pd.Series:
    """Eventos da 58ª legislatura em diante com data que não pode ser a deles.

    Na captura de 28/12/2026 a fonte já trazia, para 325 deputados, "Partido no
    início da legislatura" da 58ª com data de 01/02/2023 e o partido de agora.
    Com essa data, a base de 2023 passaria a saber quem seria reeleito e por
    qual partido. Saem o registro "no início da legislatura" datado de antes do
    início e qualquer evento datado de antes do ano em que ela começa. Evento de
    janeiro (suplência, troca de partido) é legítimo e fica. As legislaturas 56 e
    57 continuam lidas como na captura de referência.
    """
    novas = [leg for leg in fontes.LEGISLATURAS if fontes.legislatura_nova(leg)]
    inicio = pd.to_datetime(eventos["legislatura"].map({leg: fontes.inicio_da_legislatura(leg) for leg in novas}))
    do_inicio = eventos["descricao"].str.contains("início da legislatura", na=False)
    ano = pd.to_datetime(eventos["legislatura"].map({leg: fontes.inicio_da_legislatura(leg)[:4] + "-01-01" for leg in novas}))
    return (eventos["quando"] < ano) | (do_inicio & (eventos["quando"] < inicio))


def construir_eventos_de_mandato(caminho_jsonl: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    """Histórico de mandato, só dos lados pedidos.

    O arquivo é um só. O evento conta pela data e pela legislatura: nada de 2027
    em diante, nem da 58ª, chega a quem monta o desenvolvimento.
    """
    linhas = []
    with open(caminho_jsonl, encoding="utf-8") as f:
        for linha in f:
            registro = json.loads(linha)
            for posicao, evento in enumerate(registro["historico"]):
                linhas.append(
                    {
                        "id_deputado": registro["id"],
                        "posicao_na_fonte": posicao,
                        "quando": evento.get("dataHora"),
                        "legislatura": evento.get("idLegislatura"),
                        "situacao": evento.get("situacao"),
                        "condicao": evento.get("condicaoEleitoral"),
                        "partido": sigla_de_partido(evento.get("siglaPartido")),
                        "uf": evento.get("siglaUf"),
                        "descricao": evento.get("descricaoStatus"),
                    }
                )
    eventos = pd.DataFrame(linhas)
    eventos["quando"] = _instante(eventos["quando"])
    eventos["legislatura"] = _inteiro(eventos["legislatura"])
    eventos = eventos[eventos["legislatura"].isin(legislaturas_de_leitura(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)) & eventos["quando"].notna()]
    eventos = eventos[lado_de(eventos["quando"]).isin(lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))]
    adiantado = _de_legislatura_nova_com_data_antiga(eventos)
    if adiantado.any():
        warnings.warn(f"{int(adiantado.sum())} evento(s) de legislatura nova com data que não pode ser a deles ficaram fora de eventos_de_mandato", stacklevel=2)
    eventos = eventos[~adiantado]
    eventos = eventos.sort_values(["id_deputado", "quando", "posicao_na_fonte"]).reset_index(drop=True)
    eventos["sequencia"] = eventos.groupby("id_deputado").cumcount() + 1
    eventos["publico_em"] = eventos["quando"]
    for coluna in ("situacao", "condicao", "partido", "uf", "descricao"):
        eventos[coluna] = eventos[coluna].astype("string")
    return eventos[["id_deputado", "sequencia", "quando", "publico_em", "legislatura", "situacao", "condicao", "partido", "uf", "descricao"]]


def construir_sessoes_e_presencas(pasta: Path, votacoes: pd.DataFrame, resultados: pd.DataFrame, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    ids = set(votacoes["id_evento"].dropna().astype(int))
    eventos = ler_anual(pasta, "eventos", ["id", "dataHoraInicio", "dataHoraFim", "descricaoTipo"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    eventos["id"] = _inteiro(eventos["id"])
    eventos = eventos[eventos["id"].isin(ids)].drop_duplicates("id")
    sessoes = pd.DataFrame(
        {
            "id_evento": eventos["id"],
            "inicio": _instante(eventos["dataHoraInicio"]),
            "publico_em": _instante(eventos["dataHoraInicio"]),
            "fim": _instante(eventos["dataHoraFim"]),
            "tipo": eventos["descricaoTipo"],
        }
    ).reset_index(drop=True)

    ultima = votacoes[["id_votacao", "id_evento"]].merge(resultados[["id_votacao", "publico_em"]], on="id_votacao").groupby("id_evento")["publico_em"].max().rename("ultima_votacao")
    fim = sessoes.set_index("id_evento")["fim"].to_frame().join(ultima, how="outer")
    fim["publico_em"] = fim[["fim", "ultima_votacao"]].max(axis=1)

    presenca = ler_anual(pasta, "eventosPresencaDeputados", ["idEvento", "idDeputado"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    presenca["idEvento"] = _inteiro(presenca["idEvento"])
    presenca = presenca[presenca["idEvento"].isin(ids)].drop_duplicates()
    presencas = pd.DataFrame({"id_evento": presenca["idEvento"], "id_deputado": _inteiro(presenca["idDeputado"])})
    presencas = presencas.merge(fim[["publico_em"]], left_on="id_evento", right_index=True, how="left").reset_index(drop=True)
    return {"sessoes": sessoes, "presencas": presencas}


# --------------------------------------------------------------------------
# Tudo junto, com a separação da prova lacrada
# --------------------------------------------------------------------------


def construir(pasta_bruta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    """Monta as tabelas canônicas.

    Por padrão só lê e devolve o período de desenvolvimento, até 31/12/2026.
    `incluir_prova` acrescenta 2027 e é só para coleta e medida estrutural (`lab.lacre`).
    `incluir_posterior` acrescenta 2028 em diante; sozinho, não abre os arquivos
    anuais de 2027. Exige `fontes.definir_captura` com a captura da pasta.
    """
    fontes.conferir_captura(Path(pasta_bruta).name)
    lados = lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    tabelas = construir_votacoes_e_votos(pasta_bruta, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    # O histórico de mandato já vem cortado: sigla que só aparece em lado não pedido
    # não pode decidir se uma bancada de 2024 é partido.
    tabelas["eventos_de_mandato"] = construir_eventos_de_mandato(pasta_bruta / "deputados-historico.jsonl", incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    partidos = set(tabelas["eventos_de_mandato"]["partido"].dropna()) | set(tabelas["votos"]["partido"].dropna())
    tabelas.update(construir_orientacoes(pasta_bruta, tabelas["votacoes"], tabelas["resultados"], partidos, tabelas.pop("correcoes"), incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))
    tabelas.update(construir_sessoes_e_presencas(pasta_bruta, tabelas["votacoes"], tabelas["resultados"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))
    saida = {}
    for nome in contratos.NUCLEO:
        contrato = contratos.POR_NOME[nome]
        tabela = tabelas[contrato.nome][contrato.nomes()].copy()
        for coluna in tabela.columns:
            if tabela[coluna].dtype == object:
                tabela[coluna] = tabela[coluna].astype("string")
        ordem = [c for c in ("publico_em", *contrato.chave) if c in tabela.columns]
        saida[contrato.nome] = tabela.sort_values(ordem, kind="stable").reset_index(drop=True)
    # As votações de outro lado já saíram na leitura (`_so_dos_lados`). O que resta é linha de votação
    # pedida com data própria de fora, como presença ou registro prévio regravados depois.
    saida = {nome: t[lado_de(t[contratos.POR_NOME[nome].lado_do_lacre]).isin(lados)].reset_index(drop=True) for nome, t in saida.items()}
    # Tabelas legislativas (proposições, autores, temas, órgãos, frentes): módulo próprio,
    # que recebe as tabelas do núcleo já prontas.
    from . import legislativo

    saida.update(legislativo.construir(pasta_bruta, saida, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))
    # Objeto da votação: os possíveis, o identificado só com registros anteriores ao voto
    # (entrada) e o identificado com a descrição do resultado (auditoria).
    from . import objetos

    saida.update(objetos.construir(pasta_bruta, saida, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))
    return saida


def separar(tabelas: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Divide cada tabela em (desenvolvimento, prova, posterior), pela data de referência do contrato."""
    partes: dict[str, dict[str, pd.DataFrame]] = {lado: {} for lado in contratos.LADOS}
    for contrato in contratos.TABELAS:
        if contrato.nome not in tabelas:
            continue
        tabela = tabelas[contrato.nome]
        da_linha = lado_de(tabela[contrato.lado_do_lacre])
        for lado in contratos.LADOS:
            partes[lado][contrato.nome] = tabela[da_linha == lado].reset_index(drop=True)
    return partes["desenvolvimento"], partes["prova"], partes["posterior"]


def juntar(*lados: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Une as tabelas de lados diferentes (por exemplo, desenvolvimento e posterior)."""
    return {nome: pd.concat([lado[nome] for lado in lados], ignore_index=True) for nome in lados[0]}


def gravar(tabelas: dict[str, pd.DataFrame], pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for nome, tabela in tabelas.items():
        tabela.to_parquet(pasta / f"{nome}.parquet", index=False)
