import json

import pandas as pd
import pytest

from conftest import _votacao, _voto
from lab import canonico, contratos, fontes


def test_so_entram_votacoes_nominais_do_plenario(tabelas):
    assert sorted(tabelas["votacoes"]["id_votacao"]) == ["100-1", "100-2", "100-4", "100-5", "100-9"]
    assert set(tabelas["votos"]["id_votacao"]) == {"100-1", "100-2", "100-4", "100-5", "100-9"}


def test_por_padrao_o_periodo_lacrado_nem_e_lido(bruto_2028):
    so_desenvolvimento = canonico.construir(bruto_2028)
    limite = pd.Timestamp("2027-01-01")
    assert {"100-1", "100-9"} <= set(so_desenvolvimento["votacoes"]["id_votacao"]) and "200-7" not in set(so_desenvolvimento["votacoes"]["id_votacao"])
    for contrato in contratos.TABELAS:
        assert (so_desenvolvimento[contrato.nome][contrato.lado_do_lacre] < limite).all(), contrato.nome
    assert canonico.anos_de_leitura(False)[-1] == 2026 and canonico.anos_de_leitura(True)[-1] == 2027


def test_linha_de_2027_dentro_de_arquivo_de_2026_nao_entra_no_desenvolvimento(bruto):
    """O arquivo é permitido, a linha não: a sessão que a fonte guardou no ano errado fica fora de todas as tabelas."""
    antes = canonico.construir(bruto)
    for conjunto, linhas in {
        "votacoes": [_votacao("200-7", "2027-01-04", "2027-01-04T10:30:00", evento="20")],
        "votacoesVotos": [_voto("200-7", "2027-01-04T10:00:00", "Sim", 1, "PT"), _voto("200-7", "2027-01-04T10:05:00", "Não", 3, "PL")],
        "votacoesOrientacoes": [{"idVotacao": "200-7", "siglaBancada": "PL", "orientacao": "Não"}],
        "votacoesProposicoes": [{"idVotacao": "200-7", "proposicao_id": "200", "proposicao_siglaTipo": "MPV"}],
        "votacoesObjetos": [{"idVotacao": "200-7", "proposicao_id": "200", "proposicao_siglaTipo": "MPV", "proposicao_numero": "1", "proposicao_ano": "2025"}],
        "eventos": [{"id": "20", "dataHoraInicio": "2027-01-04T09:55:00", "dataHoraFim": "2027-01-04T13:00:00", "descricaoTipo": "Sessão Deliberativa"}],
        "eventosPresencaDeputados": [{"idEvento": "20", "idDeputado": "1"}],
    }.items():
        arquivo = bruto / f"{conjunto}-2025.csv"
        pd.concat([pd.read_csv(arquivo, sep=";", dtype=str, encoding="utf-8-sig"), pd.DataFrame(linhas)]).to_csv(arquivo, sep=";", index=False, encoding="utf-8-sig")
    depois = canonico.construir(bruto)
    for nome, tabela in antes.items():
        pd.testing.assert_frame_equal(tabela, depois[nome], obj=nome)


def test_legislatura_e_lida_so_por_quem_pede_o_lado_em_que_ela_comeca():
    fontes.definir_captura("2031-02-01")
    pedir = lambda p, q: canonico.legislaturas_de_leitura(incluir_prova=p, incluir_posterior=q)
    assert canonico.legislaturas_de_leitura() == pedir(False, False) == [56, 57]
    assert pedir(True, False) == [56, 57, 58] and pedir(False, True) == [56, 57, 59] and pedir(True, True) == [56, 57, 58, 59]


def test_nominal_sem_voto_individual_e_contada(bruto):
    faltam = canonico.sem_voto_individual(bruto).set_index("id_votacao")
    assert sorted(faltam.index) == ["100-3", "100-6"]
    # 100-3 tem o mesmo placar de 100-1 no mesmo dia: registro duplicado, não é perda
    assert faltam.loc["100-3", "tem_gemea"] and not faltam.loc["100-6", "tem_gemea"]
    assert not faltam["eleicao"].any()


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
    # sem coincidência com o prefixo, vale a de menor id
    assert v.loc["100-9", "id_proposicao"] == 200 and v.loc["100-9", "tipo_proposicao"] == "MPV"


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
    assert r.loc["100-4", "reconciliacao"] == "diferença grande" and not r.loc["100-4", "elegivel"]
    # 100-5 repete os votos de 100-1: fica a de menor id, a outra sai
    assert r.loc["100-5", "reconciliacao"] == "votos repetidos" and not r.loc["100-5", "elegivel"]
    linha = lambda sim, nao, ts, tn: type("L", (), {"n_sim": sim, "n_nao": nao, "sim_na_descricao": ts, "nao_na_descricao": tn})()
    assert canonico.situacao_da_reconciliacao(linha(0, 0, 322, 18)) == "sem voto aberto"
    assert canonico.situacao_da_reconciliacao(linha(330, 25, 331, 25)) == "diferença pequena"
    assert canonico.situacao_da_reconciliacao(linha(118, 295, 188, 295)) == "diferença grande"
    assert canonico.situacao_da_reconciliacao(linha(10, 5, pd.NA, pd.NA)) == "sem placar no texto"


def test_orientacao_precedencia_partido_federacao_bloco(tabelas):
    o = tabelas["orientacao_por_partido"].set_index(["id_votacao", "partido"])
    # 100-1: PT só tem federação; PL tem linha própria; PP só tem o bloco de nome truncado
    assert tuple(o.loc[("100-1", "PT"), ["orientacao", "via"]]) == ("Sim", "federacao")
    assert tuple(o.loc[("100-1", "PL"), ["orientacao", "via"]]) == ("Não", "direta")
    assert tuple(o.loc[("100-1", "PP"), ["orientacao", "via"]]) == ("Não", "bloco_por_documento")
    # PSDB está na federação (Sim) e no bloco (Não): a federação vem antes
    assert tuple(o.loc[("100-1", "PSDB"), ["orientacao", "via"]]) == ("Sim", "federacao")
    # 100-2: PT tem linha própria (Sim) e federação (Não): vale a própria
    assert tuple(o.loc[("100-2", "PT"), ["orientacao", "via"]]) == ("Sim", "direta")
    # PSDB tem linha própria vazia: vale como "não orientou" e não herda do bloco
    assert o.loc[("100-2", "PSDB"), "via"] == "direta" and pd.isna(o.loc[("100-2", "PSDB"), "orientacao"])
    # PL não tem linha nenhuma em 100-2: não aparece
    assert ("100-2", "PL") not in o.index


def test_orientacao_por_partido_nao_depende_de_quem_votou(tabelas):
    """A presença de um partido na tabela não pode revelar participação."""
    o = tabelas["orientacao_por_partido"]
    chaves = set(zip(o["id_votacao"], o["partido"]))
    # UNIAO não tem nenhum voto na base sintética, mas é coberto pelo bloco: aparece
    assert "UNIAO" not in set(tabelas["votos"]["partido"]) and ("100-1", "UNIAO") in chaves
    # PATRIOTA votou em 100-2 e é coberto pelo bloco; aparece em 100-1 também, onde não votou
    assert ("100-1", "PATRIOTA") in chaves and ("100-2", "PATRIOTA") in chaves
    import inspect

    assert "votos" not in inspect.signature(canonico.construir_orientacoes).parameters


def test_datas_publicas_de_cada_tabela(tabelas):
    """Cada tabela fica pública no instante que o contrato declara, nem antes nem depois."""
    r = tabelas["resultados"].set_index("id_votacao")
    previos = tabelas["registros_previos"].set_index(["id_votacao", "tipo"])
    assert previos.loc[("100-2", "abertura"), "registrado_em"] == pd.Timestamp("2024-03-05 09:59:00")
    assert previos.loc[("100-2", "apresentacao"), "registrado_em"] == pd.Timestamp("2024-01-10 10:00:00")
    # a ligação entre o registro e a votação só fica pública quando a votação encerra
    assert (previos["publico_em"] == previos.index.get_level_values("id_votacao").map(r["publico_em"])).all()
    sessoes = tabelas["sessoes"].set_index("id_evento")
    assert sessoes.loc[10, "publico_em"] == sessoes.loc[10, "inicio"] == pd.Timestamp("2024-03-05 09:55:00")
    presencas = tabelas["presencas"].groupby("id_evento")["publico_em"].first()
    assert presencas[10] == pd.Timestamp("2024-03-05 13:00:00")  # fim da sessão
    assert presencas[11] == r.loc["100-9", "publico_em"]  # sem fim registrado: última votação
    for nome in ("votos", "orientacoes", "orientacao_por_partido"):
        t = tabelas[nome]
        assert (t["publico_em"] == t["id_votacao"].map(r["publico_em"])).all(), nome
    eventos = tabelas["eventos_de_mandato"]
    assert (eventos["publico_em"] == eventos["quando"]).all()


def test_bancada_desconhecida_fica_marcada_e_nao_cobre_ninguem(tabelas):
    o = tabelas["orientacoes"]
    assert o.loc[o["bancada_bruta"] == "Bloco Novo...", "tipo_bancada"].item() == "desconhecida"
    assert o.loc[o["bancada_bruta"] == "Governo", "tipo_bancada"].item() == "governo"


def test_sigla_so_vista_no_periodo_lacrado_nao_classifica_bancada_de_2024(bruto):
    evento = {"dataHora": "2027-01-03T00:00", "idLegislatura": 57, "situacao": "Exercício", "siglaPartido": "Bloco Novo...", "siglaUf": "SP"}
    with open(bruto / "deputados-historico.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": 7, "historico": [evento]}) + "\n")
    o = canonico.construir(bruto)["orientacoes"]
    assert o.loc[o["bancada_bruta"] == "Bloco Novo...", "tipo_bancada"].item() == "desconhecida"


def test_lacre_separa_por_dia_de_sessao(bruto_2028):
    tabelas = canonico.construir(bruto_2028, incluir_prova=True, incluir_posterior=True)
    lados = canonico.separar(tabelas)
    assert [sorted(t["votacoes"]["id_votacao"]) for t in lados] == [["100-1", "100-2", "100-4", "100-5", "100-9"], ["200-7"], ["200-8"]]
    for nome in ("votacoes", "resultados", "votos", "orientacoes", "orientacao_por_partido", "registros_previos"):
        assert [set(t[nome]["data"].dt.year) for t in lados[1:]] == [{2027}, {2028}] and (lados[0][nome]["data"] < pd.Timestamp("2027-01-01")).all()
        assert sum(len(t[nome]) for t in lados) == len(tabelas[nome])


def test_referencia_de_bancadas_e_coerente():
    ref = canonico.ler_referencia_de_bancadas()
    assert not ref["bancada"].duplicated().any()
    assert set(ref["tipo"]) <= {"governo", "maioria", "minoria", "oposicao", "federacao", "bloco"}
    assert set(ref["origem"]) <= {"nome", "nome parcial", "documento", "sem fonte"}
    com_documento = ref[ref["origem"] == "documento"]
    assert com_documento["fonte"].str.startswith("https://").all() and com_documento["partidos"].map(len).gt(0).all()
    padronizadas = {p for lista in ref["partidos"] for p in lista}
    assert all(canonico.sigla_de_partido(p) == p for p in padronizadas)
