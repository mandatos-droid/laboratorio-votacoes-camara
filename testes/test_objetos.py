"""Testes da identificação do objeto de cada votação (lacuna 1).

A base sintética é própria e escrita no formato dos arquivos da Câmara. Ela
só usa do núcleo a função que monta votações, resultados e registros prévios,
para não depender das outras tabelas.
"""
from __future__ import annotations

import ast
import inspect
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab import canonico, contratos, fontes, objetos, tempo, vazamento

from conftest import pasta_real

DIA = "2024-03-05"
OUTRO_DIA = "2024-03-06"
DTQ_2 = "Votação do DTQ 2: PT: Emenda de Plenário nº 7 (art. 161, II)."
DTQ_3 = "Votação do DTQ 3: PL: Destaque para Votação em Separado do art. 4º (art. 161, I)."
DTQ_4 = "Votação do DTQ 4: PL: Emenda de Plenário nº 8 (art. 161, II)."
REQUERIMENTO = "Rejeitado o Requerimento. Sim: 1; não: 2; total: 3."


def _csv(caminho: Path, linhas: list[dict]) -> None:
    pd.DataFrame(linhas).to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


def _votacao(id_, abre, descricao, abertura=None, apresentacao=None, aprovacao="0"):
    """Uma votação nominal com três votos: o primeiro em `abre`, o registro do resultado 11 minutos depois."""
    abre = pd.Timestamp(abre)
    linha = {
        "id": id_, "uri": "", "data": str(abre.date()), "dataHoraRegistro": (abre + pd.Timedelta(minutes=11)).isoformat(), "idOrgao": "180", "uriOrgao": "", "siglaOrgao": "PLEN", "idEvento": "10", "uriEvento": "",
        "aprovacao": aprovacao, "votosSim": "1", "votosNao": "2", "votosOutros": "0", "descricao": descricao,
        "ultimaAberturaVotacao_dataHoraRegistro": abertura[0] if abertura else None, "ultimaAberturaVotacao_descricao": abertura[1] if abertura else None,
        "ultimaApresentacaoProposicao_dataHoraRegistro": apresentacao[0] if apresentacao else None, "ultimaApresentacaoProposicao_descricao": apresentacao[1] if apresentacao else None,
        "ultimaApresentacaoProposicao_idProposicao": "0", "ultimaApresentacaoProposicao_uriProposicao": "",
    }
    votos = [
        {"idVotacao": id_, "uriVotacao": "", "dataHoraVoto": (abre + pd.Timedelta(minutes=5 * i)).isoformat(), "voto": voto, "deputado_id": str(i + 1), "deputado_uri": "", "deputado_nome": f"Dep {i + 1}", "deputado_siglaPartido": "PT", "deputado_uriPartido": "", "deputado_siglaUf": "SP", "deputado_idLegislatura": "57", "deputado_urlFoto": ""}
        for i, voto in enumerate(("Sim", "Não", "Não"))
    ]
    return linha, votos


def _objeto(votacao, id_, sigla, numero, ano="2024", descricao="VENENO: Aprovado tudo."):
    # `descricao` é o texto do resultado da votação: o módulo não pode ler esta coluna
    return {"idVotacao": votacao, "uriVotacao": "", "data": "", "descricao": descricao, "proposicao_id": str(id_), "proposicao_uri": "", "proposicao_ementa": "", "proposicao_codTipo": "", "proposicao_siglaTipo": sigla, "proposicao_numero": str(numero), "proposicao_ano": ano, "proposicao_titulo": f"{sigla} {numero}"}


def _proposicao(id_, sigla, numero, especie, apresentacao, situacao="VENENO: Transformado em norma"):
    # `ultimoStatus_*` é a situação atual da proposição: o módulo não pode ler estas colunas
    return {"id": str(id_), "siglaTipo": sigla, "numero": str(numero), "ano": apresentacao[:4], "descricaoTipo": especie, "ementa": "", "dataApresentacao": apresentacao, "ultimoStatus_descricaoSituacao": situacao}


VOTACOES_2024 = [
    # a proposição afetada é o próprio requerimento de urgência, apresentado dias antes
    _votacao("700-5", f"{DIA}T09:00:00", "Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 2; não: 1; total: 3.", aprovacao="1"),
    # urgência registrada na tramitação do requerimento 800, mas a fonte dá como afetado o PL 600
    _votacao("800-7", f"{DIA}T09:20:00", "Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 2; não: 1; total: 3.", aprovacao="1"),
    # retirada de pauta: não ganha registro de abertura
    _votacao("500-10", f"{DIA}T10:00:00", REQUERIMENTO),
    # texto-base, dois minutos depois de aberta a fase de votação
    _votacao("500-20", f"{DIA}T10:30:00", "Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 5, de 2024, ressalvados os destaques. Sim: 2; não: 1; total: 3.", abertura=(f"{DIA}T10:28:00", "Votação em turno único."), aprovacao="1"),
    # emenda destacada, com emenda e destaque já apresentados
    _votacao("500-30", f"{DIA}T11:00:00", "Rejeitada a Emenda de Plenário nº 7. Sim: 1; não: 2; total: 3.", abertura=(f"{DIA}T10:58:00", DTQ_2)),
    # emenda destacada, mas a emenda 8 só foi apresentada um minuto depois do primeiro voto
    _votacao("500-35", f"{DIA}T11:14:00", "Aprovada a Emenda de Plenário nº 8. Sim: 2; não: 1; total: 3.", abertura=(f"{DIA}T11:13:00", DTQ_4), aprovacao="1"),
    # destaque de texto cujo registro de abertura foi lançado um minuto DEPOIS do primeiro voto
    _votacao("500-40", f"{DIA}T11:30:00", "Mantido o texto. Sim: 2; não: 1; total: 3.", abertura=(f"{DIA}T11:31:00", DTQ_3), aprovacao=None),
    # requerimento que herdou o registro de abertura da votação 500-35
    _votacao("500-50", f"{DIA}T12:00:00", REQUERIMENTO, abertura=(f"{DIA}T11:13:00", DTQ_4)),
    # dia seguinte: votação retomada, vota-se um requerimento
    _votacao("500-60", f"{OUTRO_DIA}T10:00:00", REQUERIMENTO, abertura=(f"{OUTRO_DIA}T09:58:00", "Continuação da votação em turno único.")),
    # fase aberta 40 minutos antes do primeiro voto
    _votacao("500-70", f"{OUTRO_DIA}T11:00:00", "Aprovado o Projeto de Lei nº 5, de 2024. Sim: 2; não: 1; total: 3.", abertura=(f"{OUTRO_DIA}T10:20:00", "Votação em turno único."), aprovacao="1"),
]
VOTACAO_2027 = _votacao("500-90", "2027-02-11T10:00:00", "Rejeitada a Emenda de Plenário nº 7. Sim: 1; não: 2; total: 3.", abertura=("2027-02-11T09:58:00", DTQ_2))

ESPERADO = {  # id -> (classe prévia, método, classe auditada)
    "700-5": ("requerimento_de_urgencia", "proposicao_afetada", "requerimento_de_urgencia"),
    "800-7": ("requerimento_de_urgencia", "sem_abertura_com_urgencia_recente", "requerimento_de_urgencia"),
    "500-10": ("requerimento_procedimental", "sem_abertura", "requerimento_procedimental"),
    "500-20": ("substitutivo", "abertura_de_fase_recente", "substitutivo"),
    "500-30": ("destaque_de_emenda", "abertura_do_item", "destaque_de_emenda"),
    "500-35": ("destaque_de_emenda", "abertura_do_item", "destaque_de_emenda"),
    "500-40": ("nao_identificado", "sem_abertura_em_fase_de_votacao", "destaque_de_texto"),
    "500-50": ("requerimento_procedimental", "abertura_ja_usada", "requerimento_procedimental"),
    "500-60": ("requerimento_procedimental", "abertura_continuacao", "requerimento_procedimental"),
    "500-70": ("substitutivo", "abertura_de_fase_antiga", "texto_principal"),
}


def _escrever(pasta: Path, descricao_nos_objetos: str = "VENENO: Aprovado tudo.", situacao: str = "VENENO: Transformado em norma") -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "segunda-fonte.jsonl").write_text("", encoding="utf-8")  # segunda fonte sem nada a corrigir
    _csv(pasta / "votacoes-2024.csv", [linha for linha, _ in VOTACOES_2024])
    _csv(pasta / "votacoesVotos-2024.csv", [voto for _, votos in VOTACOES_2024 for voto in votos])
    _csv(pasta / "votacoes-2027.csv", [VOTACAO_2027[0]])
    _csv(pasta / "votacoesVotos-2027.csv", VOTACAO_2027[1])
    afetada = lambda votacao, id_, sigla: {"idVotacao": votacao, "uriVotacao": "", "data": "", "descricao": "", "proposicao_id": str(id_), "proposicao_uri": "", "proposicao_titulo": "", "proposicao_ementa": "", "proposicao_codTipo": "", "proposicao_siglaTipo": sigla, "proposicao_numero": "5", "proposicao_ano": "2024"}
    _csv(pasta / "votacoesProposicoes-2024.csv", [afetada("700-5", 700, "REQ"), afetada("800-7", 600, "PL")] + [afetada(linha["id"], 500, "PL") for linha, _ in VOTACOES_2024 if linha["id"].startswith("500-")])
    _csv(pasta / "votacoesProposicoes-2027.csv", [afetada("500-90", 500, "PL")])
    do_pl_500 = [
        (501, "RPD", 1, "2024"), (502, "SSP", 1, "2024"), (507, "EMP", 7, "2024"), (508, "EMP", 8, "2024"), (512, "DTQ", 2, "2024"), (513, "DTQ", 3, "2024"),
        (520, "RDF", 1, "2024"),  # apresentada só com o dia
        (530, "DVT", 1, ""),  # fora do cadastro e sem ano: sem data nenhuma
        (90, "PEP", 3, "2018"),  # fora do cadastro, com ano
        (599, "REQ", 999, "2024"),  # apresentado semanas depois de tudo
    ]
    objetos_2024 = [_objeto("800-7", 800, "REQ", 80, descricao=descricao_nos_objetos)]
    for linha, _ in VOTACOES_2024:
        if linha["id"].startswith("500-"):
            objetos_2024 += [_objeto(linha["id"], id_, sigla, numero, ano, descricao_nos_objetos) for id_, sigla, numero, ano in do_pl_500]
    _csv(pasta / "votacoesObjetos-2024.csv", objetos_2024)
    _csv(pasta / "votacoesObjetos-2027.csv", [_objeto("500-90", 507, "EMP", 7), _objeto("500-90", 512, "DTQ", 2)])
    _csv(pasta / "proposicoes-2024.csv", [
        _proposicao(500, "PL", 5, "Projeto de Lei", "2024-02-01T10:00:00", situacao),
        _proposicao(600, "PL", 6, "Projeto de Lei", "2024-02-01T11:00:00", situacao),
        _proposicao(700, "REQ", 70, "Requerimento de Urgência (Art. 155 do RICD)", "2024-03-01T14:00:00", situacao),
        _proposicao(800, "REQ", 80, "Requerimento de Urgência (Art. 155 do RICD)", "2024-03-04T16:00:00", situacao),
        _proposicao(501, "RPD", 1, "Requerimento de Retirada de Pauta", f"{DIA}T09:40:00", situacao),
        _proposicao(502, "SSP", 1, "Subemenda Substitutiva de Plenário", f"{DIA}T09:45:00", situacao),
        _proposicao(507, "EMP", 7, "Emenda de Plenário", "2024-03-04T15:00:00", situacao),
        _proposicao(508, "EMP", 8, "Emenda de Plenário", f"{DIA}T11:15:00", situacao),
        _proposicao(512, "DTQ", 2, "Destaque de Emenda", f"{DIA}T09:30:00", situacao),
        _proposicao(513, "DTQ", 3, "Destaque para Votação em Separado", f"{DIA}T09:31:00", situacao),
        _proposicao(520, "RDF", 1, "Redação Final", f"{DIA}T00:00:00", situacao),
        _proposicao(599, "REQ", 999, "Requerimento", "2024-03-20T10:00:00", situacao),
    ])
    _csv(pasta / "proposicoes-2027.csv", [_proposicao(900, "PL", 9, "Projeto de Lei", "2027-01-15T10:00:00", situacao)])
    return pasta


def _base(pasta: Path, incluir_prova: bool = False) -> dict[str, pd.DataFrame]:
    tabelas = canonico.construir_votacoes_e_votos(pasta, incluir_prova=incluir_prova)
    return {nome: tabelas[nome] for nome in ("votacoes", "resultados", "registros_previos", "votos")}


@pytest.fixture(scope="module")
def pasta(tmp_path_factory) -> Path:
    return _escrever(tmp_path_factory.mktemp("objetos") / "2026-12-28")


@pytest.fixture(scope="module")
def base(pasta) -> dict[str, pd.DataFrame]:
    return _base(pasta)


@pytest.fixture(scope="module")
def novas(pasta, base) -> dict[str, pd.DataFrame]:
    return objetos.construir(pasta, base)


def _linha(tabela: pd.DataFrame, id_votacao: str) -> pd.Series:
    return tabela.set_index("id_votacao").loc[id_votacao]


# --------------------------------------------------------------------------
# Leitura de texto
# --------------------------------------------------------------------------


@pytest.mark.parametrize("texto, classe, subtipo", [
    ("Votação em turno único.", "texto_principal", ""),
    ("Votação, quanto ao mérito, em turno único.", "texto_principal", ""),
    ("Votação, em primeiro turno, da Proposta de Emenda à Constituição nº 45, de 2019.", "texto_principal", ""),
    ("Votação do Substitutivo do Senado Federal ao Projeto de Lei nº 1.269, de 2022.", "substitutivo", ""),
    ("Votação da EMA 1: Bloco PP: Emenda Aglutinativa Global nº 1.", "substitutivo", ""),
    ("Votação das Emendas de Plenário ao Substitutivo, com parecer pela rejeição, ressalvados os destaques.", "emenda", "plenario"),
    ("Votação da EMA 3: PSL: Emenda Aglutinativa nº 3.", "emenda", "aglutinativa"),
    ("Votação do DTQ 3: PT: Emenda de Plenário n. 2 (art. 161, II)", "destaque_de_emenda", "plenario"),
    ("Votação da Emenda nº 10, objeto do destaque para votação em separado da bancada do PP - DTQ 14.", "destaque_de_emenda", ""),
    ("Votação do DTQ 9: PDT: Destaque do inciso VIII do art. 343 do Substitutivo, com vistas à sua supressão. (art. 161, I).", "destaque_de_texto", ""),
    ("Votação do art. 7º do Projeto de Lei de Conversão apresentado à MPV 861/18, objeto do destaque para votação em separado da bancada do PT - DTQ 1.", "destaque_de_texto", ""),
    ("Votação do DTQ 5: NOVO: Destaque de preferência para o texto original. (art. 161, IV).", "destaque_de_preferencia", ""),
    ("Votação do Requerimento da bancada do PP, que solicita o encerramento da discussão.", "requerimento_procedimental", "encerramento_da_discussao"),
    ("Votação, em globo, da admissibilidade dos destaques simples.", "requerimento_procedimental", "admissibilidade_de_destaques"),
    ("Votação do Requerimento nº 394, de 2022, que solicita a dispensa do interstício de 5 sessões.", "requerimento_procedimental", "quebra_de_intersticio"),
    ("Votação do Recurso contra o indeferimento da admissibilidade dos Requerimentos de discussão por partes.", "recurso", ""),
    ("Votação da Redação Final.", "redacao_final", ""),
    ("Votação preliminar em turno único.", "parecer", "preliminar"),
    ("Votação, em turno único, do Parecer de admissibilidade da Proposta de Emenda à Constituição nº 186, de 2019.", "parecer", "admissibilidade"),
    (None, "nao_identificado", ""),
])
def test_leitura_da_abertura(texto, classe, subtipo):
    leitura = objetos.ler_abertura(texto)
    assert (leitura.classe, leitura.subtipo) == (classe, subtipo)


@pytest.mark.parametrize("texto, classe", [
    ("Rejeitado o Requerimento. Sim: 34; não: 248; total: 284.", "requerimento_nao_especificado"),
    ("Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim:303; não: 115; total: 420.", "requerimento_de_urgencia"),
    ("Aprovado o Requerimento nº 2.150/2023, dos Senhores Líderes, que solicita a quebra de interstício de 5 sessões.", "requerimento_procedimental"),
    ("Mantido o texto. Sim: 276; não: 105; total: 381.", "destaque_de_texto"),
    ("Suprimido o texto, objeto do DTQ 3. Sim: 4; não: 325; total: 331.", "destaque_de_texto"),
    ("Mantido o texto aprovado pela Câmara. Rejeitada a Emenda. Sim: 136; não: 174; total: 310.", "emenda"),
    ("Rejeitado o Destaque. Sim: 131; não 302; total: 435.", "destaque_nao_especificado"),
    ("Rejeitada a preferência. Sim: 71; não: 224; total: 295.", "destaque_de_preferencia"),
    ("Rejeitada a Emenda de Plenário nº 20. Sim: 115; não: 251.", "emenda"),
    ("Rejeitadas as Emendas de Plenário ao Substitutivo, ressalvados os destaques. Sim: 102; não: 346.", "emenda"),
    ("Aprovada, em segundo turno, a Proposta de Emenda à Constituição n° 18, de 2021. Sim: 400; não: 20.", "texto_principal"),
    ("Aprovado o Projeto de Lei nº 5.086, de 2023. Sim: 372; não: 26; total: 399.", "texto_principal"),
    ("Aprovada a Medida Provisória nº 1.091, de 2021, ressalvados destaques. Sim: 300; não: 100.", "texto_principal"),
    ("Aprovada a Subemenda Substitutiva Global ao Projeto de Lei nº 3, de 2024, adotada pela relatora. Sim: 378; não: 25.", "substitutivo"),
    ("Aprovada a Medida Provisória nº 1.187 de 2023, na forma do Projeto de Lei de Conversão, ressalvados os destaques. Sim: 229; não: 49.", "substitutivo"),
    ("Aprovado, em primeiro turno, o Substitutivo da Comissão Especial à Proposta de Emenda à Constituição nº 6, de 2019. Sim: 379; não: 131.", "substitutivo"),
    ("Aprovado, em apreciação preliminar, o Parecer da Comissão Mista, na parte em que manifesta opinião favorável quanto ao atendimento dos pressupostos constitucionais. Sim: 3; não: 2.", "parecer"),
    ("Rejeitado o Recurso. Em consequência, fica prejudicada a tramitação da Emenda de nº 3. Sim 123; não 309.", "recurso"),
    ("Aprovada a Redação Final assinada pelo Relator, Dep. Fulano (PT-MA).", "redacao_final"),
    ("Rejeitada.", "nao_identificado"),
])
def test_leitura_da_descricao(texto, classe):
    assert objetos.ler_descricao(texto).classe == classe


def test_leitura_extrai_os_numeros():
    leitura = objetos.ler_abertura("Votação do DTQ 13: PSOL: Emenda de Plenário nº 87 (art. 161, II)")
    assert (leitura.numero_destaque, leitura.numero_emenda) == (13, 87)
    assert objetos.ler_descricao("Rejeitada a Emenda de Plenário nº 02. Sim: 159; não: 189.").numero_emenda == 2
    # várias emendas, ou número que é do projeto e não da emenda: sem número
    assert objetos.ler_descricao("Rejeitadas as Emendas de Plenário de nºs 4, 9 e 10. Sim: 1; não: 2.").numero_emenda is None
    assert objetos.ler_abertura("Votação da Emenda do Senado Federal ao Projeto de Lei nº 4.416, de 2023, com parecer pela rejeição.").numero_emenda is None
    assert objetos.ler_abertura("Votação do Requerimento nº 394, de 2022, que solicita a dispensa do interstício.").requerimento == (394, 2022)


@pytest.mark.parametrize("aprovado, rejeitado", [
    ("Aprovada a Emenda de Plenário nº 2. Sim: 300; não: 100.", "Rejeitada a Emenda de Plenário nº 2. Sim: 100; não: 300."),
    ("Aprovado o Requerimento. Sim: 300; não: 100.", "Rejeitado o Requerimento. Sim: 100; não: 300."),
    ("Aprovado o Destaque. Sim: 300; não: 100.", "Rejeitado o Destaque. Sim: 100; não: 300."),
])
def test_palavra_do_desfecho_sozinha_nao_muda_a_classe(aprovado, rejeitado):
    assert objetos.ler_descricao(aprovado) == objetos.ler_descricao(rejeitado)


def test_vocabulario_e_fechado():
    assert set(objetos.GRUPO_DA_CLASSE.values()) == set(objetos.GRUPOS)
    assert set(objetos.CONFIANCA_DO_METODO.values()) <= set(objetos.CONFIANCAS)
    assert set(objetos.NAO_ESPECIFICADAS) <= set(objetos.CLASSES)


# --------------------------------------------------------------------------
# Contrato e regras, na base sintética
# --------------------------------------------------------------------------


def _conferir_contrato(novas: dict[str, pd.DataFrame], votacoes: pd.DataFrame, resultados: pd.DataFrame) -> None:
    assert set(novas) == {t.nome for t in objetos.TABELAS}
    for contrato in objetos.TABELAS:
        tabela = novas[contrato.nome]
        assert list(tabela.columns) == contrato.nomes(), contrato.nome
        assert not tabela.duplicated(list(contrato.chave)).any(), contrato.nome
        assert tabela["publico_em"].notna().all(), contrato.nome
        assert tabela["id_votacao"].isin(votacoes["id_votacao"]).all(), contrato.nome
        assert {c.uso for c in contrato.colunas} <= set(contratos.USOS)
        # publico_em é o encerramento da votação
        encerrada = tabela["id_votacao"].map(resultados.set_index("id_votacao")["publico_em"])
        assert (tabela["publico_em"] == encerrada).all(), contrato.nome
    previo, auditado = novas["objeto_previo"], novas["objeto_auditado"]
    for tabela in (previo, auditado):
        assert set(tabela["id_votacao"]) == set(votacoes["id_votacao"])
        assert set(tabela["classe_do_objeto"]) <= set(objetos.CLASSES)
        assert (tabela["grupo_do_objeto"] == tabela["classe_do_objeto"].map(objetos.GRUPO_DA_CLASSE)).all()
        assert set(tabela["confianca"]) <= set(objetos.CONFIANCAS)
    assert set(previo["metodo"]) <= set(objetos.CONFIANCA_DO_METODO)
    assert (previo["confianca"] == previo["metodo"].map(objetos.CONFIANCA_DO_METODO)).all()
    # nada do que a tabela de entrada carrega tem data posterior à data pública da linha
    assert (novas["objetos_possiveis"]["conhecido_em"] <= novas["objetos_possiveis"]["publico_em"]).all()
    assert (previo["evidencia_em"] < previo["publico_em"]).all()
    # o objeto prévio é entrada; o auditado é resultado e nunca entrada
    assert "entrada" in {c.uso for c in objetos.OBJETO_PREVIO.colunas}
    assert not {c.uso for c in objetos.OBJETO_AUDITADO.colunas} & {"entrada", "premissa", "abertura"}


def test_tabelas_seguem_o_contrato(novas, base):
    _conferir_contrato(novas, base["votacoes"], base["resultados"])


def test_cada_regra_decide_o_que_deve(novas):
    previo, auditado = novas["objeto_previo"].set_index("id_votacao"), novas["objeto_auditado"].set_index("id_votacao")
    achado = {id_: (previo.loc[id_, "classe_do_objeto"], previo.loc[id_, "metodo"], auditado.loc[id_, "classe_do_objeto"]) for id_ in ESPERADO}
    assert achado == ESPERADO


def test_ligacao_com_o_objeto_so_usa_o_que_ja_foi_apresentado(novas):
    previo, auditado = novas["objeto_previo"], novas["objeto_auditado"]
    emenda_7 = _linha(previo, "500-30")
    assert (emenda_7["id_objeto"], emenda_7["tipo_objeto"], emenda_7["numero_objeto"], emenda_7["id_destaque"], emenda_7["numero_destaque"]) == (507, "EMP", 7, 512, 2)
    # a emenda 8 foi apresentada um minuto depois do primeiro voto: o prévio cita o número, mas não liga
    emenda_8 = _linha(previo, "500-35")
    assert emenda_8["numero_objeto"] == 8 and pd.isna(emenda_8["id_objeto"]) and emenda_8["n_candidatos"] == 0
    assert _linha(auditado, "500-35")["id_objeto"] == 508
    assert _linha(auditado, "500-40")["id_objeto"] == 513  # destaque de texto: o objeto é o próprio destaque
    assert _linha(previo, "700-5")["id_objeto"] == 700 and _linha(previo, "800-7")["id_objeto"] == 800


def test_registro_lancado_depois_do_primeiro_voto_nao_e_usado(novas, base):
    # a abertura de 500-40 foi lançada um minuto depois do primeiro voto e diz exatamente o que se vota
    registro = base["registros_previos"].query("id_votacao == '500-40' and tipo == 'abertura'").iloc[0]
    assert registro["registrado_em"] > _linha(base["votacoes"], "500-40")["aberta_em"]
    previo = _linha(novas["objeto_previo"], "500-40")
    assert previo["classe_do_objeto"] == "nao_identificado" and pd.isna(previo["texto_da_evidencia"])
    assert _linha(novas["objeto_auditado"], "500-40")["classe_do_objeto"] == "destaque_de_texto"


def test_evidencia_e_sempre_anterior_a_abertura(novas, base):
    v = novas["objeto_previo"].merge(base["votacoes"][["id_votacao", "aberta_em"]], on="id_votacao")
    assert (v["evidencia_em"] < v["aberta_em"]).all()
    registro = base["registros_previos"]
    registro = registro[registro["tipo"] == "abertura"].set_index("id_votacao")["registrado_em"]
    usou_abertura = v[v["metodo"].str.startswith("abertura")]
    assert not usou_abertura.empty
    assert (usou_abertura["id_votacao"].map(registro) < usou_abertura["aberta_em"]).all()
    assert (usou_abertura["id_votacao"].map(registro) <= usou_abertura["evidencia_em"]).all()


def test_so_a_proposicao_afetada_e_conhecida_na_vespera(novas, base):
    previo, votacoes = novas["objeto_previo"], base["votacoes"]
    assert _linha(previo, "700-5")["evidencia_em"] == pd.Timestamp("2024-03-01 14:00:00")
    visiveis = {}
    for linha in votacoes.itertuples():
        for horizonte in ("H1", "H2"):
            corte = tempo.instante_de_corte(linha.data, linha.aberta_em, horizonte)
            visiveis[(linha.id_votacao, horizonte)] = len(objetos.previo_visivel(previo, linha.id_votacao, corte))
    assert all(visiveis[(id_, "H2")] == 1 for id_ in ESPERADO)
    assert {id_ for id_ in ESPERADO if visiveis[(id_, "H1")]} == {"700-5"}
    # os objetos possíveis seguem a mesma regra: na véspera, só o que já tinha sido apresentado
    possiveis = novas["objetos_possiveis"]
    na_vespera = objetos.possiveis_visiveis(possiveis, "500-30", pd.Timestamp(DIA))
    assert set(na_vespera["id_objeto"]) == {507, 90}
    na_abertura = objetos.possiveis_visiveis(possiveis, "500-30", pd.Timestamp(f"{DIA} 11:00:00"))
    assert set(na_abertura["id_objeto"]) == {507, 90, 501, 502, 512, 513}


def test_datas_dos_objetos_possiveis(novas, base):
    possiveis = novas["objetos_possiveis"]
    de = possiveis[possiveis["id_votacao"] == "500-30"].set_index("id_objeto")
    encerrada = _linha(base["resultados"], "500-30")["publico_em"]
    assert (de.loc[507, "origem_da_data"], de.loc[507, "conhecido_em"]) == ("hora", pd.Timestamp("2024-03-04 15:00:00"))
    # só com o dia, no dia da sessão: a convenção daria a 0h do dia seguinte; fica no encerramento
    assert (de.loc[520, "origem_da_data"], de.loc[520, "conhecido_em"]) == ("dia", encerrada)
    assert (de.loc[90, "origem_da_data"], de.loc[90, "conhecido_em"]) == ("ano", pd.Timestamp("2019-01-01"))
    assert (de.loc[530, "origem_da_data"], de.loc[530, "conhecido_em"]) == ("sem data", encerrada)
    # apresentado depois de a votação encerrar: não é objeto possível dela
    assert 599 not in de.index
    assert 508 not in de.index and 508 in set(possiveis.loc[possiveis["id_votacao"] == "500-35", "id_objeto"])


def test_por_padrao_o_periodo_lacrado_nem_e_lido(pasta, novas):
    for tabela in novas.values():
        assert (tabela["data"] < pd.Timestamp(contratos.LACRE_INICIO)).all()
    fontes.definir_captura("2027-03-01")
    completas = objetos.construir(pasta, _base(pasta, incluir_prova=True), incluir_prova=True)
    assert "500-90" in set(completas["objeto_previo"]["id_votacao"])
    # e o que já existia não muda por causa do período a mais
    antes = completas["objeto_previo"][completas["objeto_previo"]["data"] < pd.Timestamp(contratos.LACRE_INICIO)].reset_index(drop=True)
    pd.testing.assert_frame_equal(antes, novas["objeto_previo"])


def test_regra_do_prefixo_do_id_so_entra_quando_ligada(pasta, base, novas):
    assert "proposicao_do_registro" not in set(novas["objeto_previo"]["metodo"])
    com_prefixo = objetos.construir(pasta, base, usar_prefixo_do_id=True)["objeto_previo"]
    linha = _linha(com_prefixo, "800-7")
    assert (linha["classe_do_objeto"], linha["metodo"], linha["id_objeto"], linha["evidencia_em"]) == ("requerimento_de_urgencia", "proposicao_do_registro", 800, pd.Timestamp("2024-03-04 16:00:00"))


# --------------------------------------------------------------------------
# Vazamento
# --------------------------------------------------------------------------

_FUNCOES_DO_PREVIO = (objetos.montar_objeto_previo, objetos._contexto_previo, objetos._decidir_previo, objetos.ler_abertura, objetos.ler_frase, objetos.natureza_da_abertura, objetos.ligar)
_PROIBIDO_NO_PREVIO = {"resultados", "descricao", "aprovacao", "votos", "ler_descricao", "montar_objeto_auditado", "_conciliar", "orientacoes", "classe_pela_descricao", "sim_oficial", "nao_oficial", "n_sim", "n_nao"}


def test_funcao_do_objeto_previo_nao_recebe_nem_cita_resultado():
    assert list(inspect.signature(objetos.montar_objeto_previo).parameters) == ["votacoes", "registros_previos", "objetos_possiveis", "proposicoes", "usar_prefixo_do_id"]
    for funcao in _FUNCOES_DO_PREVIO:
        arvore = ast.parse(inspect.getsource(funcao))
        nomes = {n.id for n in ast.walk(arvore) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(arvore) if isinstance(n, ast.Attribute)}
        textos = {n.value for n in ast.walk(arvore) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value != ast.get_docstring(arvore.body[0], clean=False)}
        assert not _PROIBIDO_NO_PREVIO & (nomes | textos), (funcao.__name__, _PROIBIDO_NO_PREVIO & (nomes | textos))


def test_colunas_de_resultado_dos_arquivos_brutos_nao_sao_lidas(tmp_path, novas):
    assert "descricao" not in objetos._COLUNAS_DE_OBJETOS
    assert not [c for c in objetos._COLUNAS_DE_PROPOSICOES if c.startswith("ultimoStatus") or c.startswith("ementa")]
    # os mesmos arquivos, com outro texto de resultado e outra situação atual: nada muda
    outra = _escrever(tmp_path / "2026-12-28", descricao_nos_objetos="Rejeitado o Requerimento de Urgência.", situacao="Arquivada")
    refeitas = objetos.construir(outra, _base(outra))
    for nome in novas:
        pd.testing.assert_frame_equal(refeitas[nome], novas[nome])


def _adulterar_resultados(base: dict[str, pd.DataFrame], semente: int = 3) -> dict[str, pd.DataFrame]:
    """Embaralha as descrições entre as votações, inverte a aprovação e troca os placares. O encerramento fica."""
    resultados = base["resultados"].copy()
    ordem = np.random.RandomState(semente).permutation(len(resultados))
    resultados["descricao"] = resultados["descricao"].to_numpy()[ordem]
    for coluna in resultados.columns:
        if coluna.startswith(("sim_", "nao_", "n_", "total_", "outros_")):
            resultados[coluna] = resultados[coluna] + 7919
    resultados["aprovacao"] = 1 - resultados["aprovacao"]
    if "classe_pela_descricao" in resultados:
        resultados["classe_pela_descricao"] = "VENENO"
    return {**base, "resultados": resultados}


def test_objeto_previo_identico_com_todas_as_descricoes_adulteradas(pasta, base, novas):
    adulteradas = objetos.construir(pasta, _adulterar_resultados(base))
    pd.testing.assert_frame_equal(adulteradas["objeto_previo"], novas["objeto_previo"])
    pd.testing.assert_frame_equal(adulteradas["objetos_possiveis"], novas["objetos_possiveis"])
    # o teste tem dentes: o auditado, que lê a descrição, muda
    assert not adulteradas["objeto_auditado"]["classe_do_objeto"].equals(novas["objeto_auditado"]["classe_do_objeto"])
    # e sem nenhuma descrição o prévio também é o mesmo
    sem_texto = {**base, "resultados": base["resultados"].assign(descricao=pd.NA)}
    pd.testing.assert_frame_equal(objetos.construir(pasta, sem_texto)["objeto_previo"], novas["objeto_previo"])


def _envenenar_para(id_votacao: str, votacoes: pd.DataFrame, registros: pd.DataFrame, possiveis: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Adultera tudo que não era público quando `id_votacao` abriu, como faz `lab.vazamento.envenenar`.

    - catálogo: as votações que abrem do corte em diante (menos a própria) mudam de proposição;
    - registros: toda linha que só fica pública do corte em diante ganha outro texto e outro
      horário, e uma em cada duas some. Ficam os registros da própria votação lançados antes do corte;
    - objetos possíveis: o mesmo, ficando os da própria votação já apresentados antes do corte.
    """
    corte = votacoes.set_index("id_votacao").loc[id_votacao, "aberta_em"]
    v = votacoes.copy()
    futuro = np.array((v["aberta_em"] >= corte) & (v["id_votacao"] != id_votacao), dtype=bool)
    v.loc[futuro, "id_proposicao"] = v.loc[futuro, "id_proposicao"] + 7919
    v.loc[futuro, "tipo_proposicao"] = "REQ"
    r = registros.copy()
    futuro = np.array((r["publico_em"] >= corte) & ~((r["id_votacao"] == id_votacao) & (r["registrado_em"] < corte)), dtype=bool)
    r.loc[futuro, "texto"] = "Votação do DTQ 2: PT: Emenda de Plenário nº 7 (art. 161, II)."
    r.loc[futuro & (r["id_votacao"] != id_votacao), "registrado_em"] = corte - pd.Timedelta(minutes=1)
    r = r[~(futuro & (np.cumsum(futuro) % 2 == 0) & np.array(r["id_votacao"] != id_votacao))]
    o = possiveis.copy()
    futuro = np.array((o["publico_em"] >= corte) & ~((o["id_votacao"] == id_votacao) & (o["conhecido_em"] < corte)), dtype=bool)
    o.loc[futuro, "tipo_objeto"] = "REQ"
    o.loc[futuro, "especie"] = "Requerimento de Urgência (Art. 155 do RICD)"
    o.loc[futuro, "numero"] = 7
    o.loc[futuro & np.array(o["id_votacao"] != id_votacao), "conhecido_em"] = pd.Timestamp("2000-01-01")
    return v, r, o


def _conferir_futuro(id_votacao: str, votacoes, registros, possiveis, proposicoes, original: pd.DataFrame) -> None:
    v, r, o = _envenenar_para(id_votacao, votacoes, registros, possiveis)
    refeito = objetos.montar_objeto_previo(v, r, o, proposicoes)
    pd.testing.assert_series_equal(_linha(refeito, id_votacao), _linha(original, id_votacao), check_names=False)


def test_futuro_adulterado_nao_muda_o_objeto_previo(pasta, base, novas):
    proposicoes = objetos.ler_proposicoes(pasta)
    original = objetos.montar_objeto_previo(base["votacoes"], base["registros_previos"], novas["objetos_possiveis"], proposicoes)
    for id_votacao in base["votacoes"]["id_votacao"]:
        _conferir_futuro(id_votacao, base["votacoes"], base["registros_previos"], novas["objetos_possiveis"], proposicoes, original)


def test_o_envenenamento_pega_regra_que_le_registro_tardio(pasta, base, novas, monkeypatch):
    """Uma versão trapaceira, que aceita o registro de abertura lançado depois do primeiro voto, tem de ser acusada."""
    proposicoes = objetos.ler_proposicoes(pasta)
    honesto = objetos._contexto_previo

    def trapaceiro(votacoes, registros_previos, objetos_possiveis, proposicoes, usar_prefixo_do_id=False):
        # finge que todo registro foi lançado dois minutos antes: o de 500-40 passa a anteceder o primeiro voto
        adiantados = registros_previos.assign(registrado_em=registros_previos["registrado_em"] - pd.Timedelta(minutes=2))
        return honesto(votacoes, adiantados, objetos_possiveis, proposicoes, usar_prefixo_do_id)

    monkeypatch.setattr(objetos, "_contexto_previo", trapaceiro)
    original = objetos.montar_objeto_previo(base["votacoes"], base["registros_previos"], novas["objetos_possiveis"], proposicoes)
    assert _linha(original, "500-40")["classe_do_objeto"] == "destaque_de_texto"  # a trapaça "acerta"
    with pytest.raises(AssertionError):
        _conferir_futuro("500-40", base["votacoes"], base["registros_previos"], novas["objetos_possiveis"], proposicoes, original)


def test_votacao_posterior_nao_muda_a_anterior(pasta, base, novas):
    """Cortar a base em qualquer instante não muda o objeto prévio das votações que já tinham aberto."""
    proposicoes = objetos.ler_proposicoes(pasta)
    votacoes, registros, possiveis = base["votacoes"], base["registros_previos"], novas["objetos_possiveis"]
    original = objetos.montar_objeto_previo(votacoes, registros, possiveis, proposicoes).set_index("id_votacao")
    for corte in sorted(votacoes["aberta_em"])[1:]:
        antes = votacoes[votacoes["aberta_em"] < corte]
        cortado = objetos.montar_objeto_previo(antes, registros[registros["id_votacao"].isin(antes["id_votacao"])], possiveis[possiveis["id_votacao"].isin(antes["id_votacao"])], proposicoes).set_index("id_votacao")
        pd.testing.assert_frame_equal(cortado, original.loc[cortado.index])


def test_medida_que_olha_resultado_recusa_o_periodo_lacrado(pasta, base, novas):
    medidas = objetos.medidas(base, novas)
    assert medidas["geral"]["votacoes"] == len(ESPERADO)
    assert medidas["estrutura"]["identificadas_na_vespera"] == 1
    fontes.definir_captura("2027-03-01")
    completa = _base(pasta, incluir_prova=True)
    completas = objetos.construir(pasta, completa, incluir_prova=True)
    with pytest.raises(ValueError):
        objetos.medidas(completa, completas)
    with pytest.raises(ValueError):
        objetos.amostra_para_curadoria(completa, completas)
    # a contagem estrutural não olha resultado e pode rodar
    assert objetos.estrutura(completas["objeto_previo"], completa["votacoes"])["votacoes"] == len(ESPERADO) + 1


def test_amostra_de_curadoria_sai_sem_gabarito(base, novas):
    amostra = objetos.amostra_para_curadoria(base, novas, tamanho=6)
    assert list(amostra.columns) == list(objetos.COLUNAS_DA_AMOSTRA) and len(amostra) == 6
    assert (amostra[["conferido_por", "objeto_correto", "observacao"]] == "").all().all()
    assert amostra["id_votacao"].is_unique
    pd.testing.assert_frame_equal(amostra, objetos.amostra_para_curadoria(base, novas, tamanho=6))


# --------------------------------------------------------------------------
# As tabelas novas dentro da visão "até o corte" (lab.tempo e lab.vazamento)
# --------------------------------------------------------------------------


@pytest.fixture()
def contratos_com_objetos():
    """Registra os três contratos como o coordenador fará em `lab/__init__.py`, e desfaz ao sair."""
    antes = (contratos.TABELAS, contratos.POR_NOME, contratos.COM_DATA_PUBLICA)
    contratos.registrar(objetos.TABELAS)
    yield
    contratos.TABELAS, contratos.POR_NOME, contratos.COM_DATA_PUBLICA = antes


def _novas_para(tabelas: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """As três tabelas montadas para a base sintética do núcleo, com objetos e cadastro feitos em memória."""
    votacoes, resultados = tabelas["votacoes"], tabelas["resultados"]
    encerrada_em = resultados.set_index("id_votacao")["publico_em"]
    brutos = pd.DataFrame([{"idVotacao": id_, "proposicao_id": "9001", "proposicao_siglaTipo": "EMP", "proposicao_numero": "1", "proposicao_ano": "2024", "proposicao_titulo": "EMP 1"} for id_ in votacoes["id_votacao"]])
    cadastro = pd.DataFrame({"id_proposicao": pd.array([9001], dtype="Int64"), "sigla": ["EMP"], "especie": ["Emenda de Plenário"], "numero": pd.array([1], dtype="Int64"), "ano": pd.array([2024], dtype="Int64"), "apresentado_em": [pd.Timestamp("2024-01-05 10:00:00")], "conhecido_em": [pd.Timestamp("2024-01-05 10:00:00")], "origem_da_data": ["hora"]})
    possiveis = objetos.montar_objetos_possiveis(votacoes, encerrada_em, brutos, cadastro)
    previo = objetos.montar_objeto_previo(votacoes, tabelas["registros_previos"], possiveis, cadastro)
    previo.insert(2, "publico_em", previo["id_votacao"].map(encerrada_em).astype("datetime64[s]"))
    auditado = objetos.montar_objeto_auditado(votacoes, tabelas["registros_previos"], possiveis, cadastro, resultados)
    return {"objetos_possiveis": possiveis, "objeto_previo": previo[objetos.OBJETO_PREVIO.nomes()], "objeto_auditado": auditado}


def test_vazamento_conferir_aceita_as_tabelas_novas(tabelas, contratos_com_objetos):
    todas = {**tabelas, **_novas_para(tabelas)}
    assert vazamento.datas_adiantadas(todas) == []
    for id_votacao in todas["votacoes"]["id_votacao"]:
        for horizonte in tempo.HORIZONTES:
            visao = tempo.Base(todas).visao(id_votacao, horizonte)
            for contrato in objetos.TABELAS:
                if contrato.nome in contratos.SO_REGUA:  # a régua não é entregue pela visão
                    continue
                tabela = visao.tabela(contrato.nome)
                # a visão comum só entrega histórico: nada da própria votação, nada do corte em diante, nada de auditoria
                assert id_votacao not in set(tabela["id_votacao"])
                assert tabela.empty or tabela["publico_em"].max() < visao.instante
                assert not {c.nome for c in contrato.colunas if c.uso == "auditoria"} & set(tabela.columns)
                assert vazamento.conferir(todas, id_votacao, horizonte, lambda v, nome=contrato.nome: v.tabela(nome))
    # quem lê a tabela inteira por trás da visão é pego, nas três
    # a régua (`objeto_auditado`) nem chega à base da visão
    assert "objeto_auditado" not in tempo.Base(todas)._tabelas
    for nome, coluna in (("objeto_previo", "classe_do_objeto"), ("objetos_possiveis", "tipo_objeto")):
        assert not vazamento.conferir(todas, "100-1", "H2", lambda v, nome=nome, coluna=coluna: v._base._tabelas[nome][coluna].value_counts())


def test_visao_entrega_a_linha_da_propria_votacao_quando_a_evidencia_e_anterior_ao_corte(tabelas, contratos_com_objetos):
    todas = {**tabelas, **_novas_para(tabelas)}
    base = tempo.Base(todas)
    h2 = base.visao("100-2", "H2")
    assert len(h2.objeto_previo_da_votacao()) == 1 and (h2.objeto_previo_da_votacao()["evidencia_em"] < h2.instante).all()
    assert base.visao("100-2", "H1").objeto_previo_da_votacao().empty
    # a tabela comum não liga objeto nenhum a votação que ainda não encerrou
    assert "100-2" not in set(h2.tabela("objeto_previo")["id_votacao"])
    for horizonte in tempo.HORIZONTES:
        assert vazamento.conferir(todas, "100-2", horizonte, lambda v: v.objeto_previo_da_votacao())
        assert vazamento.conferir(todas, "100-2", horizonte, lambda v: v.objetos_possiveis_da_votacao())


# --------------------------------------------------------------------------
# Base real (só o período de desenvolvimento)
# --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def real_objetos():
    canonica = pasta_real()
    bruta = None if canonica is None else Path("dados/bruto") / canonica.name
    if canonica is None or not (bruta / "votacoesObjetos-2019.csv").exists() or not (bruta / "proposicoes-2019.csv").exists():
        pytest.skip("base real ausente: rode `make base` antes")
    base = objetos.base_de_desenvolvimento(canonica)
    return bruta, base, objetos.construir(bruta, base)


def test_real_segue_o_contrato_e_nao_tem_nada_do_periodo_lacrado(real_objetos):
    _, base, novas = real_objetos
    _conferir_contrato(novas, base["votacoes"], base["resultados"])
    for tabela in novas.values():
        assert (tabela["data"] < pd.Timestamp(contratos.LACRE_INICIO)).all()
    assert len(novas["objeto_previo"]) == len(base["votacoes"]) == len(novas["objeto_auditado"])


def test_real_evidencia_anterior_a_abertura_e_abertura_usada_ja_lancada(real_objetos):
    _, base, novas = real_objetos
    v = novas["objeto_previo"].merge(base["votacoes"][["id_votacao", "aberta_em"]], on="id_votacao")
    assert (v["evidencia_em"] < v["aberta_em"]).all()
    registro = base["registros_previos"]
    registro = registro[registro["tipo"] == "abertura"].set_index("id_votacao")
    usou = v[v["metodo"].str.startswith("abertura")]
    assert (usou["id_votacao"].map(registro["registrado_em"]) < usou["aberta_em"]).all()
    assert (usou["texto_da_evidencia"] == usou["id_votacao"].map(registro["texto"])).all()
    # quem não tinha registro lançado antes do primeiro voto não cita texto nenhum
    assert v.loc[~v["metodo"].str.startswith("abertura"), "texto_da_evidencia"].isna().all()
    # todo objeto ligado já tinha sido apresentado
    conhecido = novas["objetos_possiveis"].set_index(["id_votacao", "id_objeto"])["conhecido_em"]
    ligados = v[v["id_objeto"].notna() & v["metodo"].isin(["abertura_do_item", "sem_abertura_com_urgencia_recente", "sem_abertura_com_urgencia_antiga"]) & (v["classe_do_objeto"] != "texto_principal")]
    assert not ligados.empty
    assert (pd.Series(conhecido.reindex(list(zip(ligados["id_votacao"], ligados["id_objeto"]))).to_numpy(), index=ligados.index) < ligados["aberta_em"]).all()


def test_real_objeto_previo_identico_com_as_descricoes_adulteradas(real_objetos):
    bruta, base, novas = real_objetos
    adulteradas = objetos.construir(bruta, _adulterar_resultados(base))
    pd.testing.assert_frame_equal(adulteradas["objeto_previo"], novas["objeto_previo"])
    pd.testing.assert_frame_equal(adulteradas["objetos_possiveis"], novas["objetos_possiveis"])
    assert (adulteradas["objeto_auditado"]["classe_do_objeto"] != novas["objeto_auditado"]["classe_do_objeto"]).mean() > 0.3


def test_real_futuro_adulterado_e_base_cortada_nao_mudam_o_objeto_previo(real_objetos):
    bruta, base, novas = real_objetos
    proposicoes = objetos.ler_proposicoes(bruta)
    votacoes, registros, possiveis = base["votacoes"], base["registros_previos"], novas["objetos_possiveis"]
    original = objetos.montar_objeto_previo(votacoes, registros, possiveis, proposicoes)
    for id_votacao in votacoes.sample(6, random_state=17)["id_votacao"]:
        _conferir_futuro(id_votacao, votacoes, registros, possiveis, proposicoes, original)
    por_id = original.set_index("id_votacao")
    for corte in ("2020-07-01", "2022-03-16 19:30:00", "2024-06-12 21:00:00"):
        antes = votacoes[votacoes["aberta_em"] < pd.Timestamp(corte)]
        cortado = objetos.montar_objeto_previo(antes, registros[registros["id_votacao"].isin(antes["id_votacao"])], possiveis[possiveis["id_votacao"].isin(antes["id_votacao"])], proposicoes).set_index("id_votacao")
        pd.testing.assert_frame_equal(cortado, por_id.loc[cortado.index])


def test_real_medidas_da_nota(real_objetos):
    """Os números da nota `docs/notas/lacuna-1-objetos.md`, com folga: se a base mudar muito, o teste avisa."""
    bruta, base, novas = real_objetos
    medidas = objetos.medidas(base, novas)
    assert medidas["estrutura"]["cobertura_na_abertura"] > 0.95
    assert medidas["estrutura"]["cobertura_na_vespera"] < 0.10  # na véspera quase nada se sabe
    assert medidas["geral"]["acerto_de_grupo"] > 0.90
    assert medidas["por_confianca"]["alta"]["acerto_de_grupo"] > 0.98
    assert medidas["por_confianca"]["alta"]["acerto_de_grupo"] > medidas["por_confianca"]["media"]["acerto_de_grupo"] > medidas["por_confianca"]["baixa"]["acerto_de_grupo"]
    assert medidas["ligacao_com_objeto"]["mesmo_objeto"] / medidas["ligacao_com_objeto"]["os_dois_com_objeto"] > 0.98


def test_real_amostra_de_curadoria_e_a_que_o_codigo_gera(real_objetos):
    _, base, novas = real_objetos
    arquivo = Path("docs/curadoria/objetos-amostra.csv")
    if not arquivo.exists():
        pytest.skip("amostra de curadoria ainda não gerada")
    gravada = pd.read_csv(arquivo, dtype=str, keep_default_na=False)
    assert len(gravada) == 150 and list(gravada.columns) == list(objetos.COLUNAS_DA_AMOSTRA)
    assert gravada["id_votacao"].is_unique and set(gravada["ano"]) == {"2019", "2020", "2021", "2022", "2023", "2024"}
    # a amostra foi sorteada quando o desenvolvimento ia até 2024, e quem a confere não pode vê-la mudar
    ate_2024 = lambda tabelas: {nome: t[t["data"] < pd.Timestamp(contratos.PRIMEIRA_PROVA[0])].reset_index(drop=True) for nome, t in tabelas.items()}
    gerada = objetos.amostra_para_curadoria(ate_2024(base), ate_2024(novas))
    # as colunas do gabarito são de quem confere; o resto tem de bater com o código
    do_codigo = [c for c in objetos.COLUNAS_DA_AMOSTRA if c not in ("conferido_por", "objeto_correto", "observacao")]
    pd.testing.assert_frame_equal(gravada[do_codigo], gerada[do_codigo].astype(str).reset_index(drop=True))
