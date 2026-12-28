import pandas as pd
import pytest

from lab import canonico, contratos


def test_so_entram_votacoes_nominais_do_plenario(tabelas):
    assert sorted(tabelas["votacoes"]["id_votacao"]) == ["100-1", "100-2", "100-9"]
    assert set(tabelas["votos"]["id_votacao"]) == {"100-1", "100-2", "100-9"}


def test_tabelas_seguem_o_contrato(tabelas):
    for contrato in contratos.TABELAS:
        assert list(tabelas[contrato.nome].columns) == contrato.nomes()
        assert not tabelas[contrato.nome].duplicated(list(contrato.chave)).any()
        assert all(c.uso in contratos.USOS for c in contrato.colunas)


def test_abertura_e_o_primeiro_voto_e_encerramento_e_o_maior_horario(tabelas):
    v = tabelas["votacoes"].set_index("id_votacao")
    r = tabelas["resultados"].set_index("id_votacao")
    assert v.loc["100-2", "aberta_em"] == pd.Timestamp("2024-03-05 11:00:00")
    # um voto chegou depois do registro oficial: o encerramento é o último voto
    assert r.loc["100-2", "publico_em"] == pd.Timestamp("2024-03-05 11:35:00")
    assert v.loc["100-2", "ordem_no_dia"] == 2


def test_voto_e_publico_so_no_encerramento_da_votacao(tabelas):
    votos = tabelas["votos"].merge(tabelas["resultados"][["id_votacao", "publico_em"]], on="id_votacao", suffixes=("", "_resultado"))
    assert (votos["publico_em"] == votos["publico_em_resultado"]).all()
    assert (votos["publico_em"] >= votos["votado_em"]).all()


def test_voto_bruto_preservado_e_escolha_so_sim_ou_nao(tabelas):
    votos = tabelas["votos"]
    obstrucao = votos[votos["voto_bruto"] == "Obstrução"].iloc[0]
    assert obstrucao["voto"] == "Obstrução" and pd.isna(obstrucao["escolha"])
    assert set(votos["escolha"].dropna()) == {"Sim", "Não"}
    assert obstrucao["partido_bruto"] == "PATRI" and obstrucao["partido"] == "PATRIOTA"


def test_proposicao_escolhida_coincide_com_o_prefixo_do_id(tabelas):
    v = tabelas["votacoes"].set_index("id_votacao")
    assert v.loc["100-2", "id_proposicao"] == 100 and v.loc["100-2", "tipo_proposicao"] == "PL"
    assert v.loc["100-2", "n_proposicoes"] == 2


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("Rejeitado o Requerimento. Sim: 147; Não: 278; Total: 421.", (147, 278, 421)),
        ("Mantido o texto. Sim: 254 ; não: 113; total: 367.", (254, 113, 367)),
        ("Rejeitada a preferência. Sim:14; não 291; total: 305.", (14, 291, 305)),
        ("Rejeitada a Emenda nº 21. Sim: 86; não: 291: total: 377.", (86, 291, 377)),
        ("Aprovado o Requerimento de Urgência.", (pd.NA, pd.NA, pd.NA)),
    ],
)
def test_placar_lido_do_texto(texto, esperado):
    lido = canonico.placar_na_descricao(texto)
    assert all((pd.isna(a) and pd.isna(b)) or a == b for a, b in zip(lido, esperado))


PARES = [
    ("Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim: 1; não: 2.", "Rejeitado o Requerimento de Urgência (Art. 155 do RICD). Sim: 1; não: 2."),
    ("Mantido o texto. Sim: 1; não: 2.", "Suprimido o texto. Sim: 1; não: 2."),
    ("Aprovada a Emenda de Plenário nº 20. Sim: 1; não: 2.", "Rejeitada a Emenda de Plenário nº 20. Sim: 1; não: 2."),
    ("Aprovado o Projeto de Lei nº 1, de 2021.", "Rejeitado o Projeto de Lei nº 1, de 2021."),
    ("Aprovada a Subemenda Substitutiva Global.", "Rejeitada a Subemenda Substitutiva Global."),
    ("Aprovado o Destaque.", "Rejeitado o destaque."),
]


@pytest.mark.parametrize("aprovado, rejeitado", PARES)
def test_classe_nao_muda_quando_so_muda_a_palavra_do_desfecho(aprovado, rejeitado):
    assert canonico.classe_pela_descricao(aprovado) == canonico.classe_pela_descricao(rejeitado)


def test_classes_esperadas():
    assert [canonico.classe_pela_descricao(a) for a, _ in PARES] == ["requerimento", "destaque", "emenda", "texto principal", "texto principal", "destaque"]


def test_reconciliacao_e_elegibilidade(tabelas):
    r = tabelas["resultados"].set_index("id_votacao")
    assert r.loc["100-1", "reconciliacao"] == "confere" and r.loc["100-1", "elegivel"]
    linha = lambda sim, nao, ts, tn: type("L", (), {"n_sim": sim, "n_nao": nao, "sim_na_descricao": ts, "nao_na_descricao": tn})()
    assert canonico.situacao_da_reconciliacao(linha(0, 0, 322, 18)) == "sem voto aberto"
    assert canonico.situacao_da_reconciliacao(linha(330, 25, 331, 25)) == "diferença pequena"
    assert canonico.situacao_da_reconciliacao(linha(118, 295, 188, 295)) == "diferença grande"
    assert canonico.situacao_da_reconciliacao(linha(10, 5, pd.NA, pd.NA)) == "sem placar no texto"


def test_orientacao_precedencia_partido_federacao_bloco(tabelas):
    o = tabelas["orientacao_por_partido"].set_index(["id_votacao", "partido"])
    # 100-1: PT só tem federação; PSDB só tem o bloco de nome truncado; PL tem linha própria
    assert tuple(o.loc[("100-1", "PT"), ["orientacao", "via"]]) == ("Sim", "federacao")
    assert tuple(o.loc[("100-1", "PSDB"), ["orientacao", "via"]]) == ("Não", "bloco_por_documento")
    assert tuple(o.loc[("100-1", "PL"), ["orientacao", "via"]]) == ("Não", "direta")
    # 100-2: PT tem linha própria (Sim) e federação (Não): vale a própria
    assert tuple(o.loc[("100-2", "PT"), ["orientacao", "via"]]) == ("Sim", "direta")
    # PSDB tem linha própria vazia: vale a primeira linha com valor, a do bloco
    assert tuple(o.loc[("100-2", "PSDB"), ["orientacao", "via"]]) == ("Não", "bloco_por_documento")
    # PL não orientou em 100-2
    assert o.loc[("100-2", "PL"), "via"] == "nenhuma" and pd.isna(o.loc[("100-2", "PL"), "orientacao"])


def test_bancada_desconhecida_fica_marcada_e_nao_cobre_ninguem(tabelas):
    o = tabelas["orientacoes"]
    assert o.loc[o["bancada_bruta"] == "Bloco Novo...", "tipo_bancada"].item() == "desconhecida"
    assert o.loc[o["bancada_bruta"] == "Governo", "tipo_bancada"].item() == "governo"


def test_lacre_separa_por_dia_de_sessao(tabelas):
    desenvolvimento, prova = canonico.separar(tabelas)
    limite = pd.Timestamp(contratos.LACRE_INICIO)
    assert list(prova["votacoes"]["id_votacao"]) == ["100-9"]
    for nome in ("votacoes", "resultados", "votos", "orientacoes", "orientacao_por_partido", "registros_previos"):
        assert (desenvolvimento[nome]["data"] < limite).all() and (prova[nome]["data"] >= limite).all()
        assert len(desenvolvimento[nome]) + len(prova[nome]) == len(tabelas[nome])


def test_referencia_de_bancadas_e_coerente():
    ref = canonico.ler_referencia_de_bancadas()
    assert not ref["bancada"].duplicated().any()
    assert set(ref["tipo"]) <= {"governo", "maioria", "minoria", "oposicao", "federacao", "bloco"}
    assert set(ref["origem"]) <= {"nome", "nome parcial", "documento", "sem fonte"}
    com_documento = ref[ref["origem"] == "documento"]
    assert com_documento["fonte"].str.startswith("https://").all() and com_documento["partidos"].map(len).gt(0).all()
    padronizadas = {p for lista in ref["partidos"] for p in lista}
    assert all(canonico.sigla_de_partido(p) == p for p in padronizadas)
