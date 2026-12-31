"""Tabelas para explorar as votações por matéria legislativa e por espaço de votação.

    python -m lab.exploracao dados/bruto/2026-12-28 relatorios/exploracao

Só lê o desenvolvimento, até 31/12/2026, e recusa captura de 2027 em diante. De 2027 em
diante é prova lacrada: os arquivos desses anos não são abertos, porque a leitura passa por
`canonico.ler_anual` sem pedir a prova.
As tabelas de `relatorios/exploracao` são de antes da troca dos períodos (D-086) e
cobrem 2019–2024.

É descrição do passado, não entrada de previsão: usa o desfecho, o texto do
resultado e a lista de objetos como está hoje. Nada daqui alimenta regra ou modelo.

Regras adotadas
- Unidade: um registro do arquivo `votacoes`. A Câmara grava uma linha por
  proposição decidida; uma decisão em bloco aparece como várias linhas.
- Proposição de cada votação, sempre uma só, para nenhuma votação contar duas
  vezes: (1) entre as afetadas (`votacoesProposicoes`), a que coincide com o
  prefixo do id da votação ou, na falta, a de menor id (a regra de `canonico`);
  (2) sem afetada, a do prefixo do id, se estiver em `votacoesObjetos`: é onde
  aparece a maioria dos requerimentos de comissão; (3) senão, "sem proposição".
- Tipo é o da matéria ligada à votação, não o do que se decidiu naquele momento.
  O requerimento de urgência de um PL pode aparecer como PL.
  `n_cita_requerimento` conta os resultados cujo texto cita requerimento.
- Natureza: "nominal" quando há voto individual (nas do Plenário, com as mesmas
  correções da segunda fonte que a base usa); "registro administrativo" quando o
  texto diz que é despacho, encaminhamento, decisão da Mesa ou mudança automática
  de regime; "sem voto individual" nas demais, quase todas simbólicas.
- Desfecho: a coluna `aprovacao` da fonte (1, 0 ou vazia).
- Médias por votação nominal. "Presentes" são os deputados com registro na lista
  de votação, inclusive obstrução, abstenção e Artigo 17.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from . import canonico, contratos, fontes, lacre, segunda_fonte

PLENARIO, PERMANENTES = "Plenário", "Comissões permanentes"
TEMPORARIAS, OUTROS = "Comissões especiais e temporárias", "Outros órgãos"
# Tipo do órgão na fonte -> espaço de votação. O que não estiver aqui é "Outros órgãos":
# Mesa Diretora, secretarias, Conselho de Ética, comissões mistas e o Congresso.
ESPACOS = {
    "Plenário Virtual": PLENARIO,  # é como a fonte classifica o próprio Plenário (id 180)
    "Comissão Permanente": PERMANENTES,
    "Subcomissão": PERMANENTES,  # funcionam dentro das permanentes
    "Comissão Especial": TEMPORARIAS,
    "Comissão Parlamentar de Inquérito": TEMPORARIAS,
    "Comissão Externa": TEMPORARIAS,
    "Grupo de Trabalho": TEMPORARIAS,
}
SEM_PROPOSICAO = "sem proposição"
NOMINAL, SEM_VOTO, ADMINISTRATIVO = "nominal", "sem voto individual", "registro administrativo"
DESFECHOS = {"1": "aprovada", "0": "rejeitada"}
SEM_INFORMACAO = "sem informação"
_ADMINISTRATIVO = r"^\s*(?:realizar o encaminhamento|alteração do regime de tramitação|decisão da mesa|despacho)"

NOMES_DE_TIPO = {
    "PL": "Projeto de lei", "PLP": "Projeto de lei complementar", "PEC": "Proposta de emenda à Constituição", "MPV": "Medida provisória",
    "PDL": "Projeto de decreto legislativo", "PDC": "Projeto de decreto legislativo (sigla antiga)", "PRC": "Projeto de resolução", "PLN": "Projeto de lei do Congresso (orçamento)",
    "REQ": "Requerimento", "RIC": "Requerimento de informação", "RCP": "Requerimento de criação de CPI", "TVR": "Concessão de rádio e TV", "MSC": "Mensagem",
    "PFC": "Proposta de fiscalização e controle", "SUG": "Sugestão legislativa", "SOR": "Sugestão de emenda ao Orçamento", "SLD": "Sugestão de emenda à LDO", "SPP": "Sugestão de emenda ao PPA",
    "EMO": "Emenda ao Orçamento", "EML": "Emenda à LDO", "EPP": "Emenda ao PPA", "REL": "Relatório", "RRL": "Relatório do relator (orçamento)", "REC": "Recurso", "INC": "Indicação",
    "AVN": "Aviso do Congresso", "MCN": "Mensagem do Congresso", "SIT": "Solicitação de informação ao TCU", "RAT": "Relatório setorial", "REP": "Representação", "OBJ": "Objeto de deliberação",
}  # fmt: skip

CHAVE = ["ano", "espaco", "tipo_orgao", "orgao", "nome_orgao", "tipo", "nome_tipo", "natureza", "desfecho"]


def _proposicao_principal(pasta: Path, ids: pd.Series) -> pd.DataFrame:
    """Uma linha por votação com proposição: id e sigla do tipo, pela regra do cabeçalho do módulo."""
    colunas = ["idVotacao", "proposicao_id", "proposicao_siglaTipo"]
    partes = []
    for ordem, conjunto in enumerate(("votacoesProposicoes", "votacoesObjetos")):
        p = canonico.ler_anual(pasta, conjunto, colunas)
        p = p[p["idVotacao"].isin(ids) & p["proposicao_id"].notna()].drop_duplicates()
        p["coincide"] = p["proposicao_id"] == p["idVotacao"].str.split("-").str[0]
        partes.append((p if ordem == 0 else p[p["coincide"]]).assign(ordem=ordem))
    todas = pd.concat(partes, ignore_index=True)
    todas["numero"] = pd.to_numeric(todas["proposicao_id"])
    escolhida = todas.sort_values(["idVotacao", "ordem", "coincide", "numero"], ascending=[True, True, False, True]).drop_duplicates("idVotacao")
    return escolhida.rename(columns={"idVotacao": "id", "proposicao_id": "id_proposicao", "proposicao_siglaTipo": "tipo"})[["id", "id_proposicao", "tipo"]]


def _votos_por_votacao(pasta: Path, votacoes: pd.DataFrame) -> pd.DataFrame:
    """Votos individuais por votação, com as correções da segunda fonte no Plenário, como na base canônica."""
    votos = canonico.ler_anual(pasta, "votacoesVotos", ["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_nome", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"])
    votos = segunda_fonte.aplicar_votos(votos, segunda_fonte.construir(pasta, votacoes, votos))
    return votos.groupby("idVotacao").agg(n_votos=("voto", "size"), n_sim=("voto", lambda s: (s == "Sim").sum()), n_nao=("voto", lambda s: (s == "Não").sum()))


def classificar(pasta: Path) -> pd.DataFrame:
    """Uma linha por votação do desenvolvimento, com espaço, matéria, natureza, desfecho e votos."""
    v = canonico.ler_anual(pasta, "votacoes")
    if (canonico.lado_de(v["data"]) != "desenvolvimento").any():
        raise ValueError(f"há votação a partir de {contratos.LACRE_INICIO} nos arquivos do desenvolvimento: a prova é lacrada")
    if v["id"].duplicated().any():
        raise ValueError("id de votação repetido na fonte")
    orgaos = canonico.ler_csv(Path(pasta) / "orgaos.csv")
    orgaos = pd.DataFrame({"idOrgao": orgaos["uri"].str.split("/").str[-1], "nome_orgao": orgaos["apelido"].fillna(orgaos["nome"]) if "apelido" in orgaos else orgaos["nome"], "tipo_orgao": orgaos["tipoOrgao"]})
    t = v.merge(orgaos, on="idOrgao", how="left", validate="many_to_one")
    t = t.merge(_proposicao_principal(pasta, v["id"]), on="id", how="left", validate="one_to_one")
    t = t.merge(_votos_por_votacao(pasta, v), left_on="id", right_index=True, how="left", validate="one_to_one")

    texto = t["descricao"].fillna("").str.lower()
    natureza = pd.Series(SEM_VOTO, index=t.index).mask(texto.str.contains(_ADMINISTRATIVO), ADMINISTRATIVO).mask(t["n_votos"].notna(), NOMINAL)
    tipo = t["tipo"].fillna(SEM_PROPOSICAO)
    congresso = t["siglaOrgao"] == "CN"  # não está no cadastro de órgãos
    return pd.DataFrame(
        {
            "id_votacao": t["id"],
            "ano": t["data"].str[:4].astype(int),
            "espaco": t["tipo_orgao"].map(ESPACOS).fillna(OUTROS),
            "tipo_orgao": t["tipo_orgao"].replace("Plenário Virtual", "Plenário").fillna("fora do cadastro"),
            "orgao": t["siglaOrgao"],
            "nome_orgao": t["nome_orgao"].mask(congresso, "Congresso Nacional").fillna(t["siglaOrgao"]).str.strip().str.slice(0, 80),
            "id_proposicao": t["id_proposicao"],
            "tipo": tipo,
            "nome_tipo": tipo.map(NOMES_DE_TIPO).fillna(tipo),
            "natureza": natureza,
            "desfecho": t["aprovacao"].map(DESFECHOS).fillna(SEM_INFORMACAO),
            "cita_requerimento": texto.str.contains("requerimento") & (natureza != ADMINISTRATIVO),
            **{c: t[c].fillna(0).astype(int) for c in ("n_votos", "n_sim", "n_nao")},
        }
    )


def agregar(votacoes: pd.DataFrame) -> pd.DataFrame:
    """Tabela principal. Some `n_votacoes`, `n_votos`, `n_sim` e `n_nao`; `n_proposicoes` não se soma entre linhas."""
    a = votacoes.groupby(CHAVE, as_index=False).agg(
        n_votacoes=("id_votacao", "size"), n_proposicoes=("id_proposicao", "nunique"), n_cita_requerimento=("cita_requerimento", "sum"),
        n_votos=("n_votos", "sum"), n_sim=("n_sim", "sum"), n_nao=("n_nao", "sum"),
    )  # fmt: skip
    nominal = a["natureza"] == NOMINAL
    for media, soma in (("media_sim", "n_sim"), ("media_nao", "n_nao"), ("media_presentes", "n_votos")):
        a[media] = (a[soma] / a["n_votacoes"]).where(nominal).round(1)
    return a


def partidos_no_plenario(votacoes: pd.DataFrame, votos: pd.DataFrame, orientacoes: pd.DataFrame, elegiveis: pd.Series) -> pd.DataFrame:
    """Plenário nominal, por ano, tipo e partido, a partir das tabelas canônicas de desenvolvimento.

    - `pct_sim`: Sim entre os votos Sim ou Não.
    - `pct_de_acordo`: votos iguais à orientação do partido, entre os votos Sim
      ou Não de partido orientado a votar Sim ou Não (a medida de `qualidade`).
    Votação não elegível (votos repetidos, sem voto aberto ou longe do placar oficial) fica fora.
    """
    v = votos[votos["id_votacao"].isin(elegiveis)]
    if (v["data"] >= pd.Timestamp(contratos.LACRE_INICIO)).any():
        raise ValueError("voto do período lacrado na tabela de partidos")
    v = v.merge(votacoes[["id_votacao", "ano", "tipo_proposicao"]], on="id_votacao", validate="many_to_one")
    v = v.merge(orientacoes[["id_votacao", "partido", "orientacao"]], on=["id_votacao", "partido"], how="left", validate="many_to_one")
    v["tipo"] = v["tipo_proposicao"].fillna(SEM_PROPOSICAO)
    v["partido"] = v["partido"].fillna("sem partido informado")
    v["sim"] = (v["escolha"] == "Sim").astype(int)
    v["valido"] = v["escolha"].notna().astype(int)
    v["orientado"] = (v["escolha"].notna() & v["orientacao"].isin(["Sim", "Não"])).astype(int)
    v["de_acordo"] = ((v["orientado"] == 1) & (v["escolha"] == v["orientacao"])).astype(int)
    a = v.groupby(["ano", "tipo", "partido"], as_index=False).agg(
        n_votacoes=("id_votacao", "nunique"), n_votos=("id_votacao", "size"), n_sim_ou_nao=("valido", "sum"), n_sim=("sim", "sum"), n_com_orientacao=("orientado", "sum"), n_de_acordo=("de_acordo", "sum")
    )
    a.insert(2, "nome_tipo", a["tipo"].map(NOMES_DE_TIPO).fillna(a["tipo"]))
    a["pct_sim"] = (100 * a["n_sim"] / a["n_sim_ou_nao"].where(a["n_sim_ou_nao"] > 0)).round(1)
    a["pct_de_acordo"] = (100 * a["n_de_acordo"] / a["n_com_orientacao"].where(a["n_com_orientacao"] > 0)).round(1)
    return a


def partidos_da_base(canonico_dev: Path, classificadas: pd.DataFrame) -> pd.DataFrame:
    """`partidos_no_plenario` a partir da pasta `desenvolvimento/`, com o tipo de proposição da tabela principal.

    Recusa, como todo carregador do desenvolvimento, captura e linha de 2027 em diante.
    """
    pasta = Path(canonico_dev).resolve()
    lacre.exigir_captura_de_desenvolvimento(pasta.parent.name)
    tabelas = lacre.exigir_desenvolvimento({nome: pd.read_parquet(pasta / f"{nome}.parquet") for nome in ("resultados", "votacoes", "votos", "orientacao_por_partido")})
    resultados, votacoes = tabelas["resultados"], tabelas["votacoes"]
    votacoes["tipo_proposicao"] = votacoes["id_votacao"].map(classificadas.set_index("id_votacao")["tipo"])
    return partidos_no_plenario(votacoes, tabelas["votos"], tabelas["orientacao_por_partido"], resultados.loc[resultados["elegivel"].astype(bool), "id_votacao"])


def principal(pasta_bruta: str, pasta_de_saida: str) -> None:
    bruto, saida = Path(pasta_bruta), Path(pasta_de_saida)
    fontes.definir_captura(lacre.exigir_captura_de_desenvolvimento(bruto.resolve().name))
    votacoes = classificar(bruto)
    materias = agregar(votacoes)
    partidos = partidos_da_base(bruto.parent.parent / "canonico" / bruto.name / "desenvolvimento", votacoes)
    if materias["n_votacoes"].sum() != len(votacoes):
        raise RuntimeError("a tabela agregada perdeu ou repetiu votação")
    saida.mkdir(parents=True, exist_ok=True)
    materias.to_csv(saida / "materia-e-espaco.csv", index=False)
    partidos.to_csv(saida / "partidos-no-plenario.csv", index=False)
    print(f"{len(votacoes)} registros em {len(materias)} linhas; {len(partidos)} linhas de partidos, em {saida}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("uso: python -m lab.exploracao <pasta-do-bruto> <pasta-de-saida>")
    principal(*sys.argv[1:])
