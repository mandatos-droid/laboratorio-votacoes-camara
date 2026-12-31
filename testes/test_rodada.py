"""O percurso da rodada: contagem no treino, descida, separação do desfecho e forma da saída."""
import numpy as np
import pandas as pd
import pytest

from lab import contratos, previsao, regras, rodada, tempo
from test_regras import alinhar, concordar, historico, muitas

# Na base mínima, o treino é o dia 05/03/2024 (100-1 e 100-2) e o teste é 100-9, de 2025.
# São datas da base sintética: nada aqui toca o período lacrado.
RODADA = previsao.Rodada(9, ("2023-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31"))


def regras_de(horizonte):
    return [r for r in regras.REGRAS if r.numero in previsao.REGRAS_POR_HORIZONTE[horizonte]]


def rodar(tabelas, horizonte="H3", r=RODADA):
    return rodada.rodar(tempo.Base(tabelas), r, horizonte, regras_de(horizonte))


def linha(saida, numero, deputado, id_votacao="100-9"):
    achada = saida[(saida["metodo"] == f"regra-{numero}") & (saida["id_deputado"] == deputado) & (saida["id_votacao"] == id_votacao)]
    assert len(achada) == 1
    return achada.iloc[0]


# --- listas e contagem ------------------------------------------------------------------


def test_lista_so_as_elegiveis_pelo_dia_da_sessao(tabelas):
    base = tempo.Base(tabelas)
    assert rodada.votacoes_do_periodo(base, RODADA.treino) == ["100-1", "100-2"]  # 100-4 e 100-5 não são elegíveis
    assert rodada.votacoes_do_periodo(base, RODADA.teste) == ["100-9"]
    assert rodada.votacoes_do_periodo(base, ("2024-03-05", "2024-03-05")) == ["100-1", "100-2"]  # pontas inclusive
    assert rodada.votacoes_do_periodo(base, ("2024-03-06", "2025-02-10")) == []


def test_contagem_do_treino_conferida_a_mao(tabelas):
    contagem = rodada.contar_grupos(tempo.Base(tabelas), ["100-1", "100-2"], "H3", regras_de("H3"))
    conta = lambda numero, grupo: tuple(contagem.loc[(numero, grupo), ["sim", "nao"]].astype(int))
    # 100-1: 2 Sim e 1 Não; 100-2: 1 Sim, 2 Não e uma obstrução, que não conta
    assert conta(1, "todos") == (3, 3)
    # só 100-2 tem votação anterior no dia: 1 repetiu Sim, 2 trocou para Não, 3 repetiu Não
    assert conta(4, "Sim") == (1, 1) and conta(4, "Não") == (0, 1)
    # o deputado 4 não tinha votado e depois obstruiu: grupo sem nenhum Sim ou Não não aparece
    assert (4, "sem voto") not in contagem.index
    # Governo só orientou em 100-1
    assert conta(5, "Sim") == (2, 1) and (5, "Não") not in contagem.index
    assert conta(6, "Não")[1] >= 1
    assert contagem.loc[(4, "Não"), "p_sim"] == pytest.approx((0 + 1) / (0 + 1 + 2))
    assert contagem.loc[(5, "Sim"), "p_sim"] == pytest.approx((2 + 1) / (2 + 1 + 2))


def test_datas_das_rodadas_sao_as_do_protocolo():
    # protocolo 2.0, seção 2: mudar uma ponta muda todo número publicado
    assert [(r.numero, r.treino, r.teste) for r in previsao.RODADAS] == [
        (1, ("2019-01-01", "2020-12-31"), ("2021-01-01", "2022-12-31")),
        (2, ("2019-01-01", "2022-12-31"), ("2023-01-01", "2024-12-31")),
        (3, ("2019-01-01", "2024-12-31"), ("2025-01-01", "2026-12-31")),
    ]


def test_nenhuma_rodada_chega_ao_periodo_lacrado():
    for r in previsao.RODADAS:
        assert r.treino[0] <= r.treino[1] < r.teste[0] <= r.teste[1] < contratos.LACRE_INICIO, r.numero


@pytest.mark.parametrize("horizonte, com_sinal", [("H1", False), ("H2", True)])
def test_treino_e_contado_com_a_visao_do_proprio_horizonte(tabelas, horizonte, com_sinal):
    # Com 19 votos antes do dia, o deputado 1 só chega aos 20 em 100-2 se a votação
    # anterior do mesmo dia (100-1) já contar, o que acontece em H2 e não em H1.
    muitas(tabelas, "a", 19, 0, deputado=1)
    contagem = rodada.contar_grupos(tempo.Base(tabelas), ["100-1", "100-2"], horizonte, regras_de(horizonte))
    assert ((2, "90-100%") in contagem.index) is com_sinal
    # no percurso inteiro: em 100-9 ele já tem 21 votos, mas o grupo só vale se o treino o viu
    um = linha(rodar(tabelas, horizonte), 2, 1)
    assert um["regra_que_valeu"] == (2 if com_sinal else 1)


# --- descida ----------------------------------------------------------------------------


def test_descida_passa_de_regra_em_regra():
    grupos = pd.DataFrame({1: ["todos"] * 3, 2: ["a", "a", None], 3: ["x", None, None], 4: ["novo", None, "z"]}, index=[10, 20, 30], dtype=object)
    indice = pd.MultiIndex.from_tuples([(1, "todos"), (2, "a"), (3, "x"), (4, "z")], names=["regra", "grupo"])
    saida = rodada.descer(grupos, pd.DataFrame({"p_sim": [0.5, 0.6, 0.7, 0.8]}, index=indice), rodada.descida_em("H2"))
    assert saida[2]["regra_que_valeu"].tolist() == [2, 2, 1]
    assert saida[3]["regra_que_valeu"].tolist() == [3, 2, 1]
    # 10 está em grupo que o treino não viu; 20 não tem sinal em 4 nem em 3
    assert saida[4]["regra_que_valeu"].tolist() == [3, 2, 4]
    assert saida[4]["p_sim"].tolist() == [0.7, 0.6, 0.8]
    assert saida[4]["grupo"].tolist() == ["x", "a", "z"]


def test_cada_regra_sabe_para_qual_desce():
    assert rodada.descida_em("H1") == {1: None, 2: 1, 3: 2, 7: 3}
    assert rodada.descida_em("H2") == {1: None, 2: 1, 3: 2, 4: 3, 7: 4}
    assert rodada.descida_em("H3") == {1: None, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5, 7: 4, 8: 6}


@pytest.mark.parametrize("horizonte, degrau", [("H1", 3), ("H2", 4), ("H3", 4)])
def test_descida_da_regra_7(horizonte, degrau):
    numeros = previsao.REGRAS_POR_HORIZONTE[horizonte]
    # 10: tudo responde; 20: a 7 não tem sinal; 30: grupo da 7 que o treino não viu e degrau sem sinal
    grupos = pd.DataFrame({n: [f"g{n}"] * 3 for n in numeros}, index=[10, 20, 30], dtype=object)
    grupos[7] = ["g7", None, "novo"]
    grupos.loc[30, degrau] = None
    indice = pd.MultiIndex.from_tuples([(n, f"g{n}") for n in numeros], names=["regra", "grupo"])
    contagem = pd.DataFrame({"p_sim": [n / 10 for n in numeros]}, index=indice)
    saida = rodada.descer(grupos, contagem, rodada.descida_em(horizonte))[7]
    assert saida["regra_que_valeu"].tolist() == [7, degrau, degrau - 1]
    assert saida["p_sim"].tolist() == [0.7, degrau / 10, (degrau - 1) / 10]
    assert saida["grupo"].tolist() == ["g7", f"g{degrau}", f"g{degrau - 1}"]


def test_descida_da_regra_8():
    numeros = previsao.REGRAS_POR_HORIZONTE["H3"]
    # 10: tudo responde; 20: a 8 não tem sinal; 30: grupo da 8 que o treino não viu;
    # 40: nem a 8 nem a 6 respondem, e a escada segue para a 5
    grupos = pd.DataFrame({n: [f"g{n}"] * 4 for n in numeros}, index=[10, 20, 30, 40], dtype=object)
    grupos[8] = ["g8", None, "novo", None]
    grupos.loc[40, 6] = None
    indice = pd.MultiIndex.from_tuples([(n, f"g{n}") for n in numeros], names=["regra", "grupo"])
    saida = rodada.descer(grupos, pd.DataFrame({"p_sim": [n / 10 for n in numeros]}, index=indice), rodada.descida_em("H3"))
    assert saida[8]["regra_que_valeu"].tolist() == [8, 6, 6, 5]
    assert saida[8]["p_sim"].tolist() == [0.8, 0.6, 0.6, 0.5]
    assert saida[8]["grupo"].tolist() == ["g8", "g6", "g6", "g5"]


def test_as_regras_5_e_6_nao_descem_para_a_7():
    numeros = previsao.REGRAS_POR_HORIZONTE["H3"]
    grupos = pd.DataFrame({n: [f"g{n}"] for n in numeros}, index=[10], dtype=object)
    grupos[[5, 6]] = None
    indice = pd.MultiIndex.from_tuples([(n, f"g{n}") for n in numeros], names=["regra", "grupo"])
    saida = rodada.descer(grupos, pd.DataFrame({"p_sim": [n / 10 for n in numeros]}, index=indice), rodada.descida_em("H3"))
    assert [saida[n]["regra_que_valeu"].iloc[0] for n in (5, 6, 7)] == [4, 4, 7]


def test_nenhuma_regra_desce_para_as_de_fora_da_escada():
    for horizonte in tempo.HORIZONTES:
        assert not {7, 8} & set(rodada.descida_em(horizonte).values())


def _com_sinal_na_regra_8(tabelas):
    """Em 2023 o PL orienta Sim em 25 votações e o deputado 1, do PT, diz Sim em todas; na 100-9 o PL orienta Sim."""
    concordar(tabelas, "a", "PL", 25, 25, deputado=1)
    t = tabelas["orientacoes"]
    t.loc[t["id_votacao"] == "100-9", "orientacao"] = "Sim"


def test_a_regra_8_nao_muda_as_outras(tabelas):
    _com_sinal_na_regra_8(tabelas)
    com = rodar(tabelas)
    sem = rodada.rodar(tempo.Base(tabelas), RODADA, "H3", [r for r in regras_de("H3") if r.numero != 8])
    assert (com["regra_que_valeu"] == 8).any()
    pd.testing.assert_frame_equal(com[com["metodo"] != "regra-8"].reset_index(drop=True), sem)


def test_regra_8_no_percurso_conferida_a_mao(tabelas):
    _com_sinal_na_regra_8(tabelas)
    saida = rodar(tabelas)
    # as cinco últimas de 2023 já têm 20 em comum: afinidade 1, e nenhuma linha vale para o PT
    um = linha(saida, 8, 1)
    assert (um["regra_que_valeu"], um["grupo"]) == (8, "orientação: sem direção | afinidade: 0,8 a 1,0")
    assert um["p_sim"] == pytest.approx((5 + 1) / (5 + 0 + 2))
    # o 3, do PL, não tem 20 votos em comum com ninguém: vale a regra 6
    tres = linha(saida, 8, 3)
    assert (tres["regra_que_valeu"], tres["grupo"]) == (6, "Não") and tres["p_sim"] == linha(saida, 6, 3)["p_sim"]
    # se o PL orienta Não na 100-9, a afinidade é -1, que o treino só viu junto de orientação Sim
    # (na 100-1): grupo novo, e a descida passa pela 6 e segue até a 2, a primeira que responde
    t = tabelas["orientacoes"]
    t.loc[t["id_votacao"] == "100-9", "orientacao"] = "Não"
    saida = rodar(tabelas)
    um = linha(saida, 8, 1)
    assert (um["regra_que_valeu"], um["grupo"]) == (2, "90-100%") and um["p_sim"] == linha(saida, 6, 1)["p_sim"]


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_a_regra_7_nao_muda_as_outras(tabelas, horizonte):
    alinhar(tabelas, "a", 20, 0, deputado=1)
    com = rodar(tabelas, horizonte)
    sem = rodada.rodar(tempo.Base(tabelas), RODADA, horizonte, [r for r in regras_de(horizonte) if r.numero != 7])
    assert (com["regra_que_valeu"] == 7).any()
    pd.testing.assert_frame_equal(com[com["metodo"] != "regra-7"].reset_index(drop=True), sem)


def test_regra_7_no_percurso_conferida_a_mao(tabelas):
    alinhar(tabelas, "a", 20, 0, deputado=1)  # em 2023, sempre com o Governo
    saida = rodar(tabelas, "H1")
    # só 100-1 e 100-2 têm o PT com 20 votos na véspera; neles o deputado 1 disse Sim duas vezes
    um = linha(saida, 7, 1)
    assert (um["regra_que_valeu"], um["grupo"]) == (7, "alinhamento 90-100% | autor: deputado de partido alinhado")
    assert um["p_sim"] == pytest.approx((2 + 1) / (2 + 0 + 2))
    # o 3, do PL, não tem histórico no mandato e desce até a regra 1
    assert linha(saida, 7, 3)["regra_que_valeu"] == 1


def test_descida_no_percurso_inteiro(tabelas):
    saida = rodar(tabelas)
    # em 100-9 só o PL orientou: a regra 6 vale para o 3 e os outros descem até a 1
    assert linha(saida, 6, 3)["regra_que_valeu"] == 6 and linha(saida, 6, 3)["grupo"] == "Não"
    assert linha(saida, 6, 1)["regra_que_valeu"] == 1 and linha(saida, 6, 1)["grupo"] == "todos"
    assert linha(saida, 6, 1)["p_sim"] == pytest.approx(4 / 8)
    # sem votação anterior no dia e sem 20 votos, as regras 2 a 5 inteiras respondem pela 1
    assert set(saida.loc[saida["metodo"].isin([f"regra-{n}" for n in (2, 3, 4, 5)]), "regra_que_valeu"]) == {1}


def test_probabilidade_do_grupo_vem_so_do_treino(tabelas):
    muitas(tabelas, "a", 20, 0, deputado=1)  # em 2023: dá ao deputado 1 o histórico que a regra 2 pede
    saida = rodar(tabelas, "H1")
    # treino da regra 2: só os votos dados quando já havia 20 anteriores, que são os de 100-1 e 100-2 (dois Sim)
    um = linha(saida, 2, 1)
    assert (um["grupo"], um["regra_que_valeu"]) == ("90-100%", 2)
    assert um["p_sim"] == pytest.approx((2 + 1) / (2 + 0 + 2))
    assert linha(saida, 1, 1)["p_sim"] == pytest.approx((23 + 1) / (23 + 3 + 2))


def test_probabilidade_fica_fixa_durante_o_teste_e_o_grupo_nao(tabelas):
    historico(tabelas, "t-2", "2025-02-11 11:00", [(1, "Não", "PT"), (3, "Sim", "PL")])
    saida = rodar(tabelas, "H2")
    assert saida.loc[saida["metodo"] == "regra-1", "p_sim"].nunique() == 1
    # o grupo segue o passado de cada votação: em t-2 o deputado 1 já tinha dito Sim em 100-9
    assert linha(saida, 4, 1, "t-2")["regra_que_valeu"] == 4 and linha(saida, 4, 1, "t-2")["grupo"] == "Sim"
    assert linha(saida, 4, 1, "t-2")["p_sim"] == pytest.approx((1 + 1) / (1 + 1 + 2))
    assert linha(saida, 4, 1)["regra_que_valeu"] == 1


# --- o desfecho não passa pela regra -----------------------------------------------------


def _inverter(tabelas, id_votacao):
    trocadas = {k: v.copy() for k, v in tabelas.items()}
    votos = trocadas["votos"]
    da_votacao = votos["id_votacao"] == id_votacao
    assert da_votacao.any()
    for coluna in ("voto", "escolha"):
        votos.loc[da_votacao, coluna] = votos.loc[da_votacao, coluna].map({"Sim": "Não", "Não": "Sim"})
    return trocadas


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_desfecho_da_propria_votacao_nao_muda_a_previsao(tabelas, horizonte):
    alinhar(tabelas, "a", 20, 0, deputado=1)  # para a regra 7 responder por si
    antes, depois = rodar(tabelas, horizonte), rodar(_inverter(tabelas, "100-9"), horizonte)
    assert horizonte != "H1" or (antes["regra_que_valeu"] == 7).any()
    pd.testing.assert_frame_equal(antes.drop(columns="voto"), depois.drop(columns="voto"))
    assert not antes["voto"].equals(depois["voto"])  # o desfecho mudou de fato


def test_desfecho_do_treino_muda_a_previsao(tabelas):
    # contraprova: o teste acima não passa por a previsão ser constante
    antes, depois = rodar(tabelas), rodar(_inverter(tabelas, "100-1"))
    assert not antes["p_sim"].equals(depois["p_sim"])


def test_prever_nao_le_desfecho_de_votacao_de_teste(tabelas, monkeypatch):
    pedidos = []
    original = rodada.desfechos
    monkeypatch.setattr(rodada, "desfechos", lambda base, ids: pedidos.append(set(ids)) or original(base, ids))
    previsoes = rodada.prever(tempo.Base(tabelas), RODADA, "H3", regras_de("H3"))
    assert "voto" not in previsoes.columns
    assert pedidos == [{"100-1", "100-2"}]


# --- forma da saída ---------------------------------------------------------------------


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_uma_linha_por_deputado_em_exercicio_e_por_regra(tabelas, horizonte):
    # o deputado 4 estava em licença em 2025 e mesmo assim tem voto registrado: não entra
    novo = tabelas["votos"][tabelas["votos"]["id_votacao"] == "100-9"].iloc[[0]].assign(id_deputado=4)
    tabelas["votos"] = pd.concat([tabelas["votos"], novo], ignore_index=True)
    # e o 2, em exercício, não registrou nada: entra, sem voto
    tabelas["votos"] = tabelas["votos"][~((tabelas["votos"]["id_votacao"] == "100-9") & (tabelas["votos"]["id_deputado"] == 2))]
    saida = rodar(tabelas, horizonte)
    assert list(saida.columns) == list(rodada.COLUNAS)
    assert set(saida["metodo"]) == {f"regra-{n}" for n in previsao.REGRAS_POR_HORIZONTE[horizonte]}
    esperados = tempo.Base(tabelas).visao("100-9", horizonte).em_exercicio().tolist()
    assert esperados == [1, 2, 3]
    for _, parte in saida.groupby("metodo"):
        assert parte["id_deputado"].tolist() == esperados
    assert linha(saida, 1, 1)["voto"] == "Sim" and pd.isna(linha(saida, 1, 2)["voto"])


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_p_sim_estritamente_entre_0_e_1(tabelas, horizonte):
    # treino em que todos votam Sim: sem a soma de 1 e 1 a probabilidade seria 1
    votos = tabelas["votos"]
    treino = votos["id_votacao"].isin(["100-1", "100-2"])
    votos.loc[treino, ["voto", "escolha"]] = "Sim"
    saida = rodar(tabelas, horizonte)
    assert ((saida["p_sim"] > 0) & (saida["p_sim"] < 1)).all()
    assert linha(saida, 1, 1)["p_sim"] == pytest.approx(8 / 9)


def test_recortes_e_orientacao(tabelas):
    h3 = rodar(tabelas, "H3")
    tres, um = linha(h3, 1, 3), linha(h3, 1, 1)
    assert (tres["dia"], tres["ano"], tres["partido"], tres["tipo_proposicao"]) == (pd.Timestamp("2025-02-11"), 2025, "PL", "MPV")
    assert (tres["origem_da_orientacao"], tres["orientacao"]) == ("partido", "Não")
    assert um["origem_da_orientacao"] == "nenhuma" and pd.isna(um["orientacao"])
    for horizonte in ("H1", "H2"):
        saida = rodar(tabelas, horizonte)
        assert saida["origem_da_orientacao"].isna().all() and saida["orientacao"].isna().all()


def test_origem_federacao_bloco_e_orientacao_sem_direcao(tabelas):
    base = tempo.Base(tabelas)
    recortes = rodada._recortes(base.visao("100-1", "H3"))
    assert recortes["origem_da_orientacao"][:3].tolist() == ["federação", "federação", "partido"]
    # linha própria vazia é "não orientou": em 100-2 o PSDB aparece sem orientação
    eventos = tabelas["eventos_de_mandato"]
    eventos.loc[eventos["id_deputado"] == 2, "partido"] = "PSDB"
    assert rodada._recortes(tempo.Base(tabelas).visao("100-2", "H3"))["origem_da_orientacao"][1] == "nenhuma"
    t = tabelas["orientacao_por_partido"]
    t.loc[(t["id_votacao"] == "100-9") & (t["partido"] == "PL"), ["orientacao", "via"]] = ["Liberado", "bloco_pelo_nome"]
    tres = linha(rodar(tabelas), 1, 3)
    assert tres["origem_da_orientacao"] == "bloco" and pd.isna(tres["orientacao"])


def test_exercicio_calculado_uma_vez_por_votacao_e_igual_ao_da_visao(tabelas, monkeypatch):
    base = tempo.Base(tabelas)
    unica = rodada._visao(base, "100-2", "H3")
    original, chamadas = tempo.em_exercicio_em, []
    monkeypatch.setattr(tempo, "em_exercicio_em", lambda *a: chamadas.append(1) or original(*a))
    grupos = {r.numero: r.grupos(unica) for r in regras.REGRAS}
    assert len(chamadas) == 1
    with pytest.raises(ValueError):
        unica.em_exercicio()[0] = 0
    for regra in regras.REGRAS:
        assert regra.grupos(base.visao("100-2", "H3")).equals(grupos[regra.numero])


# --- pedidos recusados ------------------------------------------------------------------


def test_recusa_pedido_sem_a_escada_inteira_ou_fora_do_horizonte(tabelas):
    base = tempo.Base(tabelas)
    with pytest.raises(ValueError, match="descida"):
        rodada.rodar(base, RODADA, "H3", [r for r in regras.REGRAS if r.numero in (1, 5, 6)])
    for horizonte, numeros in (("H1", (1, 2, 7)), ("H2", (1, 2, 3, 7)), ("H3", (1, 2, 3, 5, 7)), ("H3", (1, 2, 3, 4, 5, 8)), ("H3", (1, 1, 2)), ("H3", (2, 3)), ("H3", ())):
        with pytest.raises(ValueError, match="descida"):
            rodada.rodar(base, RODADA, horizonte, [regras.REGRAS[n - 1] for n in numeros])
    assert not rodada.rodar(base, RODADA, "H3", [regras.REGRAS[n - 1] for n in (1, 2, 3, 4, 7)]).empty  # a 7 não precisa da 5 e da 6
    assert not rodada.rodar(base, RODADA, "H3", [regras.REGRAS[n - 1] for n in (1, 2, 3, 4, 5, 6, 8)]).empty  # nem a 8 precisa da 7
    with pytest.raises(ValueError, match=r"não existe em H2: \[8\]"):
        rodada.rodar(base, RODADA, "H2", [regras.REGRAS[n - 1] for n in (1, 2, 3, 4, 8)])
    with pytest.raises(ValueError, match="não existe em H1"):
        rodada.rodar(base, RODADA, "H1", regras.REGRAS)
    with pytest.raises(ValueError, match="treino"):
        rodada.rodar(base, previsao.Rodada(9, ("2024-01-01", "2025-02-11"), ("2025-02-11", "2025-12-31")), "H1", regras_de("H1"))


def test_recusa_regra_que_nao_responde_por_todos(tabelas):
    class Capenga:
        numero, horizonte, nome = 1, "H1", "esquece um deputado"

        def grupos(self, visao):
            return regras.REGRAS[0].grupos(visao).iloc[1:]

    with pytest.raises(ValueError, match="em exercício"):
        rodada.rodar(tempo.Base(tabelas), RODADA, "H1", [Capenga()])


# --- disco ------------------------------------------------------------------------------


def test_grava_e_le_no_caminho_do_contrato(tabelas, tmp_path):
    saida = rodar(tabelas, "H2")
    gravados = rodada.gravar(saida, "2026-12-28", 9, pasta=tmp_path)
    assert [str(g.relative_to(tmp_path)) for g in gravados] == [f"2026-12-28/rodada-9/H2/regra-{n}.parquet" for n in (1, 2, 3, 4, 7)]
    lida = rodada.ler("2026-12-28", 9, "H2", "regra-4", pasta=tmp_path)
    esperada = saida[saida["metodo"] == "regra-4"].reset_index(drop=True)
    pd.testing.assert_frame_equal(lida, esperada, check_dtype=False)
    assert np.array_equal(lida["p_sim"], esperada["p_sim"])
    with pytest.raises(ValueError, match="contrato"):
        rodada.gravar(saida.drop(columns="voto"), "2026-12-28", 9, pasta=tmp_path)
