"""As variáveis dos modelos, conferidas à mão sobre a base sintética.

A base mínima e os auxiliares são os de `test_regras`. Na 100-1 estão em exercício
1 PT, 2 PSDB, 3 PL e 4 PATRIOTA; o 2 passa ao MDB às 10h40, antes de a 100-2 abrir.
"""

import numpy as np
import pandas as pd
import pytest

from lab import contratos, lacre, regras, tempo, vazamento
from lab import variaveis as var
from lab.contrato_dos_modelos import CHAVE, VARIAVEIS, VARIAVEIS_POR_HORIZONTE
from test_regras import H, _autoria, _FimDosTempos, _posicao_no_dia, alinhar, com_passado, historico, muitas, orientar  # noqa: F401 (com_passado é fixture)

AUSENTE = "AUSENTE"  # NaN não é igual a si mesmo: nas comparações vira este texto


def coluna(tabelas, nome: str, id_votacao: str = "100-1", horizonte: str = "H1") -> dict:
    saida = var.variaveis_da_votacao(tempo.Base(tabelas).visao(id_votacao, horizonte)).set_index("id_deputado")[nome]
    return {d: AUSENTE if pd.isna(v) else v for d, v in saida.items()}


def _acrescentar(tabelas, nome: str, linhas: list[dict]) -> None:
    """Linhas novas a partir da primeira linha da tabela, com a data pública da votação."""
    resultados = tabelas["resultados"].set_index("id_votacao")
    t = tabelas[nome]
    novas = [t.iloc[[0]].assign(data=resultados.at[i["id_votacao"], "data"], publico_em=resultados.at[i["id_votacao"], "publico_em"], **i) for i in linhas]
    tabelas[nome] = pd.concat([t, *novas], ignore_index=True).astype(t.dtypes.to_dict())


def bancada(tabelas, id_votacao: str, nome: str, valor: str | None, tipo: str = "partido") -> None:
    _acrescentar(tabelas, "orientacoes", [{"id_votacao": id_votacao, "bancada_bruta": nome, "tipo_bancada": tipo, "orientacao": valor, "orientacao_bruta": valor}])


def vale_para(tabelas, id_votacao: str, partido: str, valor: str | None) -> None:
    _acrescentar(tabelas, "orientacao_por_partido", [{"id_votacao": id_votacao, "partido": partido, "orientacao": valor, "via": "direta", "bancada_bruta": partido}])


def objeto(tabelas, id_votacao: str, grupo: str) -> None:
    t = tabelas["objeto_previo"]
    if (t["id_votacao"] == id_votacao).any():
        t.loc[t["id_votacao"] == id_votacao, "grupo_do_objeto"] = grupo
    else:
        _acrescentar(tabelas, "objeto_previo", [{"id_votacao": id_votacao, "grupo_do_objeto": grupo}])


def mudar_partido(tabelas, deputado: int, partido: str | None) -> None:
    t = tabelas["eventos_de_mandato"]
    t.loc[t["id_deputado"] == deputado, "partido"] = partido


# --- contrato ---------------------------------------------------------------------------


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_colunas_ordem_e_tipos_do_contrato(tabelas, horizonte):
    visao = tempo.Base(tabelas).visao("100-2", horizonte)
    saida = var.variaveis_da_votacao(visao)
    assert list(saida.columns) == [*CHAVE, "dia", *VARIAVEIS_POR_HORIZONTE[horizonte]]
    assert saida["id_deputado"].tolist() == visao.em_exercicio().tolist()
    assert set(saida["id_votacao"]) == {"100-2"} and set(saida["horizonte"]) == {horizonte} and set(saida["dia"]) == {H("2024-03-05")}
    for v in VARIAVEIS:
        if v.nome in saida:
            assert (saida[v.nome].dtype == float) == (v.tipo == "numero"), v.nome
            assert v.tipo == "numero" or saida[v.nome].notna().all(), v.nome


def test_nenhuma_coluna_de_desfecho():
    desfecho = {c.nome for t in contratos.TABELAS for c in t.colunas if c.uso in ("alvo", "resultado")}
    for nomes in VARIAVEIS_POR_HORIZONTE.values():
        assert not desfecho & {*CHAVE, "dia", *nomes}


# --- H1: a votação ----------------------------------------------------------------------


def test_tipo_e_ano_do_mandato(tabelas):
    historico(tabelas, "v-2022", "2022-12-31 10:00", [(1, "Sim", "PT")], tipo="PEC")
    historico(tabelas, "v-2023", "2023-03-01 10:00", [(1, "Sim", "PT")])
    assert set(coluna(tabelas, "ano_do_mandato").values()) == {2.0}
    assert set(coluna(tabelas, "ano_do_mandato", "v-2023").values()) == {1.0}
    assert set(coluna(tabelas, "tipo_proposicao").values()) == {"PL"}
    # em 31/12/2022 ninguém da base sintética tinha assumido: a posse do 1 é adiantada
    t = tabelas["eventos_de_mandato"]
    t.loc[t["id_deputado"] == 1, ["quando", "publico_em"]] = H("2022-02-01")
    assert coluna(tabelas, "ano_do_mandato", "v-2022") == {1: 4.0}
    assert coluna(tabelas, "tipo_proposicao", "v-2022") == {1: "PEC"}


def test_votacao_sem_tipo(tabelas):
    muitas(tabelas, "a", 20, 0)
    tabelas["votacoes"].loc[tabelas["votacoes"]["id_votacao"] == "100-1", "tipo_proposicao"] = None
    assert set(coluna(tabelas, "tipo_proposicao").values()) == {"ausente"}
    for nome in ("dep_taxa_sim_no_tipo", "part_taxa_sim_no_tipo"):
        assert set(coluna(tabelas, nome).values()) == {AUSENTE}


# --- H1: o deputado ---------------------------------------------------------------------


def test_votos_e_taxa_do_deputado(tabelas):
    muitas(tabelas, "a", 15, 5, deputado=1)
    muitas(tabelas, "b", 3, 16, deputado=3, partido="PL")
    historico(tabelas, "obstrucao", "2023-09-01 10:00", [(3, "Obstrução", "PL")])
    assert coluna(tabelas, "dep_votos") == {1: 20, 2: 0, 3: 19, 4: 0}
    assert coluna(tabelas, "dep_taxa_sim") == {1: 0.75, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}
    historico(tabelas, "vigesimo", "2023-09-02 10:00", [(3, "Sim", "PL")])
    assert coluna(tabelas, "dep_taxa_sim")[3] == 4 / 20


def test_taxa_no_tipo_do_deputado_e_do_partido(tabelas):
    muitas(tabelas, "a", 15, 5, deputado=1, tipo="PL")
    muitas(tabelas, "b", 0, 30, deputado=1, tipo="PEC")
    muitas(tabelas, "c", 5, 0, deputado=77, partido="PT", tipo="PL")
    assert coluna(tabelas, "dep_taxa_sim_no_tipo")[1] == 0.75
    assert coluna(tabelas, "dep_taxa_sim")[1] == 15 / 50
    # o do partido junta o voto de quem já não está em exercício
    assert coluna(tabelas, "part_taxa_sim_no_tipo") == {1: 20 / 25, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}


def test_alinhamento_ao_governo_do_deputado_e_do_partido(tabelas):
    alinhar(tabelas, "a", 15, 5, deputado=1, partido="PT")
    alinhar(tabelas, "b", 0, 20, deputado=77, partido="PT")
    alinhar(tabelas, "c", 19, 0, deputado=3, partido="PL")
    assert coluna(tabelas, "dep_alinhamento_ao_governo") == {1: 0.75, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}
    assert coluna(tabelas, "part_alinhamento_ao_governo") == {1: 15 / 40, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}


def test_troca_de_mandato_zera_so_o_que_e_do_mandato(tabelas):
    alinhar(tabelas, "velho", 0, 30, deputado=1, inicio="2022-12-02 10:00")  # até 31/12/2022
    for nome in ("dep_alinhamento_ao_governo", "part_alinhamento_ao_governo", "part_coesao", "autor_alinhamento_ao_governo"):
        assert coluna(tabelas, nome)[1] == AUSENTE, nome
    assert coluna(tabelas, "dep_votos")[1] == 30 and coluna(tabelas, "dep_taxa_sim")[1] == 0.5
    alinhar(tabelas, "novo", 20, 0, deputado=1, inicio="2023-01-01 10:00")
    for nome in ("dep_alinhamento_ao_governo", "part_alinhamento_ao_governo", "part_coesao", "autor_alinhamento_ao_governo"):
        assert coluna(tabelas, nome)[1] == 1.0, nome


def test_fidelidade_segue_o_partido_que_ele_tinha_em_cada_voto(tabelas):
    muitas(tabelas, "a", 14, 5, deputado=2, partido="PSDB")
    for i in range(19):
        vale_para(tabelas, f"a-{i}", "PSDB", "Sim")
        vale_para(tabelas, f"a-{i}", "MDB", "Não")
    for i, valor in enumerate(("Liberado", None)):  # orientação que não é Sim nem Não não conta
        historico(tabelas, f"l-{i}", f"2023-08-0{i + 1} 10:00", [(2, "Sim", "PSDB")])
        vale_para(tabelas, f"l-{i}", "PSDB", valor)
    historico(tabelas, "sem-linha", "2023-08-05 10:00", [(2, "Sim", "PSDB")])
    assert coluna(tabelas, "dep_fidelidade", "100-1")[2] == AUSENTE  # 19
    # em 100-1 a federação do PSDB orientou Sim e ele votou Sim: em H2 da 100-2, já no MDB, são 15 de 20
    assert coluna(tabelas, "dep_fidelidade", "100-2", "H2")[2] == 15 / 20
    assert coluna(tabelas, "dep_divergencia", "100-2", "H3")[2] == 1 - 15 / 20


def test_participacao_conta_desde_o_primeiro_voto(tabelas):
    # 10 votações antes do primeiro voto do deputado 1 (em uma delas ele obstruiu), 25 depois
    for i in range(35):
        votos = [(3, "Sim", "PL")]
        if i == 5:
            votos.append((1, "Obstrução", "PT"))
        if i >= 10 and i % 5 == 0:
            votos.append((1, "Não", "PT"))
        historico(tabelas, f"p-{i}", str(H("2023-06-01 10:00") + pd.Timedelta(days=i)), votos)
    assert coluna(tabelas, "dep_participacao") == {1: 5 / 25, 2: AUSENTE, 3: 1.0, 4: AUSENTE}


def test_participacao_exige_vinte_votacoes(tabelas):
    muitas(tabelas, "a", 19, 0)
    assert coluna(tabelas, "dep_participacao")[1] == AUSENTE
    historico(tabelas, "outra", "2023-08-01 10:00", [(3, "Sim", "PL")])
    assert coluna(tabelas, "dep_participacao")[1] == 19 / 20


def test_voto_anterior_na_mesma_proposicao(tabelas):
    v = tabelas["votacoes"].set_index("id_votacao")["id_proposicao"]
    assert v["100-1"] == v["100-2"] == 100
    assert set(coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H1").values()) == {"nenhuma"}
    assert coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H2") == {1: "Sim", 2: "Sim", 3: "Não", 4: "sem_voto"}
    historico(tabelas, "antiga", "2024-02-01 10:00", [(1, "Obstrução", "PT"), (3, "Sim", "PL")])  # também da proposição 100
    assert coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H1") == {1: "outro", 2: "sem_voto", 3: "Sim", 4: "sem_voto"}
    assert coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H2")[1] == "Sim"  # a mais recente
    t = tabelas["votacoes"]
    t.loc[t["id_votacao"] == "antiga", "id_proposicao"] = 999
    assert set(coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H1").values()) == {"nenhuma"}
    t["id_proposicao"] = t["id_proposicao"].mask(t["id_votacao"].isin(["antiga", "100-2"]))
    assert set(coluna(tabelas, "dep_voto_anterior_na_proposicao", "100-2", "H2").values()) == {"nenhuma"}


# --- H1: o partido e o autor ------------------------------------------------------------


def test_partido_no_corte(tabelas):
    assert coluna(tabelas, "partido", "100-2", "H1") == {1: "PT", 2: "PSDB", 3: "PL", 4: "PATRIOTA"}
    assert coluna(tabelas, "partido", "100-2", "H2")[2] == "MDB"
    mudar_partido(tabelas, 4, None)
    assert coluna(tabelas, "partido")[4] == "ausente"


def test_tamanho_do_partido_e_deputado_sem_partido(tabelas):
    mudar_partido(tabelas, 4, "PT")
    mudar_partido(tabelas, 3, "S.PART.")
    alinhar(tabelas, "a", 20, 0, partido="S.PART.")
    assert coluna(tabelas, "part_deputados") == {1: 2, 2: 1, 3: AUSENTE, 4: 2}
    assert coluna(tabelas, "partido")[3] == "S.PART."
    for nome in ("part_taxa_sim_no_tipo", "part_alinhamento_ao_governo", "part_coesao", "autor_do_mesmo_partido"):
        assert coluna(tabelas, nome)[3] == AUSENTE, nome


def test_coesao_e_a_media_das_votacoes(tabelas):
    pt = lambda *votos: [(70 + i, v, "PT") for i, v in enumerate(votos)]
    historico(tabelas, "c-1", "2023-06-01 10:00", pt(*["Sim"] * 12, *["Não"] * 4))  # 0,75
    historico(tabelas, "c-2", "2023-06-02 10:00", pt("Sim", "Não"))  # empate: 0,5
    historico(tabelas, "c-3", "2023-06-03 10:00", pt("Obstrução", "Abstenção"))  # fora da média
    assert coluna(tabelas, "part_coesao")[1] == AUSENTE  # 18 votos
    historico(tabelas, "c-4", "2023-06-04 10:00", pt("Não", "Não", "Obstrução"))  # 1
    assert coluna(tabelas, "part_coesao") == {1: (0.75 + 0.5 + 1) / 3, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}


def test_autor_deputado(tabelas):
    alinhar(tabelas, "a", 15, 5, partido="PT")
    # a proposição 100 é do deputado 1, do PT
    assert coluna(tabelas, "autor_do_mesmo_partido") == {1: 1, 2: 0, 3: 0, 4: 0}
    assert set(coluna(tabelas, "autor_alinhamento_ao_governo").values()) == {0.75}
    assert set(coluna(tabelas, "origem").values()) == {"deputado_alinhado"}
    _autoria(tabelas, partido="PL")  # partido sem votos no mandato
    assert coluna(tabelas, "autor_do_mesmo_partido") == {1: 0, 2: 0, 3: 1, 4: 0}
    assert set(coluna(tabelas, "autor_alinhamento_ao_governo").values()) == {AUSENTE}
    assert set(coluna(tabelas, "origem").values()) == {"outra"}


@pytest.mark.parametrize("iguais, diferentes, esperada", [(10, 10, "deputado_alinhado"), (9, 11, "deputado_nao_alinhado"), (19, 0, "outra")])
def test_origem_em_deputado(tabelas, iguais, diferentes, esperada):
    alinhar(tabelas, "a", iguais, diferentes, partido="PT")
    assert set(coluna(tabelas, "origem").values()) == {esperada}


@pytest.mark.parametrize(
    "mudanca, esperada",
    [
        ({"tipo_autor": "Órgão do Poder Executivo", "id_deputado": None, "partido": None}, "executivo"),
        ({"tipo_autor": "Senador(a)", "id_deputado": None}, "outra"),
        ({"partido": None}, "outra"),
        ({"partido": "S.PART."}, "outra"),
        ({"publico_em": H("2024-03-05 00:00")}, "outra"),  # no instante do corte ainda não é pública
    ],
)
def test_autor_que_nao_e_deputado_ou_e_desconhecido(tabelas, mudanca, esperada):
    alinhar(tabelas, "a", 20, 0, partido="PT")
    alinhar(tabelas, "b", 20, 0, partido="S.PART.")
    _autoria(tabelas, **mudanca)
    assert set(coluna(tabelas, "origem").values()) == {esperada}
    for nome in ("autor_do_mesmo_partido", "autor_alinhamento_ao_governo"):
        assert set(coluna(tabelas, nome).values()) == {AUSENTE}, nome


def test_votacao_sem_proposicao_nao_tem_autor(tabelas):
    alinhar(tabelas, "a", 20, 0, partido="PT")
    tabelas["votacoes"]["id_proposicao"] = tabelas["votacoes"]["id_proposicao"].mask(tabelas["votacoes"]["id_votacao"] == "100-1")
    assert set(coluna(tabelas, "origem").values()) == {"outra"}


# --- H2 ---------------------------------------------------------------------------------


def test_o_dia_ate_a_abertura(tabelas):
    H2 = lambda nome, i="100-2": coluna(tabelas, nome, i, "H2")
    assert set(H2("ordem_no_dia").values()) == {2}
    assert set(H2("dia_votacoes_encerradas").values()) == {1}
    assert set(H2("dia_taxa_sim").values()) == {AUSENTE}  # 3 votos: aqui vale o mínimo
    assert H2("dep_dia_votos") == {1: 1, 2: 1, 3: 1, 4: 0}
    assert H2("dep_dia_taxa_sim") == {1: 1, 2: 1, 3: 0, 4: AUSENTE}  # aqui não
    assert H2("dep_dia_alinhamento_ao_governo") == {1: 1, 2: 1, 3: 0, 4: AUSENTE}  # o Governo orientou Sim
    assert H2("dep_ultimo_voto_no_dia") == {1: "Sim", 2: "Sim", 3: "Não", 4: "sem_voto"}
    assert set(H2("dep_ultimo_voto_no_dia", "100-1").values()) == {"nenhuma"}
    assert set(H2("dia_votacoes_encerradas", "100-1").values()) == {0}


def test_o_dia_so_tem_as_ja_encerradas_do_proprio_dia(tabelas):
    historico(tabelas, "vespera", "2024-03-04 10:00", [(1, "Não", "PT")])
    historico(tabelas, "x-1", "2024-03-05 10:32", [(1, "Não", "PT"), (4, "Artigo 17", "PATRIOTA"), *((d, "Não", "PL") for d in range(50, 66))], encerrada="2024-03-05 10:58")
    historico(tabelas, "x-2", "2024-03-05 10:35", [(1, "Sim", "PT")], encerrada="2024-03-05 10:40")  # abriu depois e encerrou antes de x-1
    historico(tabelas, "x-3", "2024-03-05 10:50", [(1, "Não", "PT"), (3, "Não", "PL")], encerrada="2024-03-05 11:05")  # ainda aberta às 11h
    orientar(tabelas, "x-1", "Sim")
    _posicao_no_dia(tabelas, x_1=2, x_2=3, x_3=4)
    H2 = lambda nome: coluna(tabelas, nome, "100-2", "H2")
    assert set(H2("dia_votacoes_encerradas").values()) == {3}
    # 100-1: 2 Sim e 1 Não; x-1: 17 Não; x-2: 1 Sim
    assert set(H2("dia_taxa_sim").values()) == {3 / 21}
    assert H2("dep_dia_votos") == {1: 3, 2: 1, 3: 1, 4: 0}
    assert H2("dep_dia_taxa_sim")[1] == 2 / 3
    assert H2("dep_dia_alinhamento_ao_governo")[1] == 1 / 2  # sem Governo em x-2
    assert H2("dep_ultimo_voto_no_dia") == {1: "Não", 2: "sem_voto", 3: "sem_voto", 4: "outro"}


def test_objeto_e_as_taxas_no_mesmo_objeto(tabelas):
    objeto(tabelas, "100-1", "emenda")
    muitas(tabelas, "a", 15, 5, deputado=1)
    alinhar(tabelas, "velho", 0, 20, deputado=1, inicio="2022-12-01 10:00")  # 10 Sim e 10 Não no mandato anterior
    for i in range(20):
        objeto(tabelas, f"a-{i}", "emenda")
        objeto(tabelas, f"velho-{i}", "emenda")
    muitas(tabelas, "b", 0, 30, deputado=1)  # sem objeto identificado
    H2 = lambda nome: coluna(tabelas, nome, "100-1", "H2")
    assert set(H2("objeto").values()) == {"emenda"}
    assert H2("dep_taxa_sim_no_objeto") == {1: 25 / 40, 2: AUSENTE, 3: AUSENTE, 4: AUSENTE}  # todo o histórico
    assert H2("part_taxa_sim_no_objeto")[1] == 15 / 20  # só o mandato
    t = tabelas["objeto_previo"]
    t.loc[t["id_votacao"] == "100-1", "evidencia_em"] = H("2024-03-05 10:00")  # evidência só no instante do corte
    assert set(H2("objeto").values()) == {"nao_identificado"}
    assert H2("dep_taxa_sim_no_objeto")[1] == 0.0  # as 30 da série b


# --- H3 ---------------------------------------------------------------------------------


def test_orientacao_da_propria_votacao(tabelas):
    H3 = lambda nome, i="100-1": coluna(tabelas, nome, i, "H3")
    assert H3("orientacao_do_partido") == {1: "Sim", 2: "Sim", 3: "Não", 4: "Não"}
    assert H3("origem_da_orientacao") == {1: "federação", 2: "federação", 3: "partido", 4: "bloco"}
    assert set(H3("orientacao_do_governo").values()) == {"Sim"}
    assert set(H3("peso_sim").values()) == {0.5} and set(H3("peso_nao").values()) == {0.5}
    assert H3("orientacao_do_partido", "100-2")[3] == "nenhuma" and H3("origem_da_orientacao", "100-2")[3] == "nenhuma"
    assert set(H3("orientacao_do_governo", "100-2").values()) == {"nenhuma"}


@pytest.mark.parametrize("valor, esperada, via, peso_sim", [("Liberado", "Liberado", "partido", 0.5), ("Obstrução", "Obstrução", "partido", 0.5), (None, "nenhuma", "nenhuma", 0.5), ("Sim", "Sim", "partido", 0.75)])
def test_orientacao_que_nao_e_sim_nem_nao(tabelas, valor, esperada, via, peso_sim):
    t = tabelas["orientacao_por_partido"]
    t.loc[(t["id_votacao"] == "100-1") & (t["partido"] == "PL"), "orientacao"] = valor
    assert coluna(tabelas, "orientacao_do_partido", horizonte="H3")[3] == esperada
    assert coluna(tabelas, "origem_da_orientacao", horizonte="H3")[3] == via
    # o PL (deputado 3) sai do Não; só entra no Sim quando orienta Sim
    assert set(coluna(tabelas, "peso_sim", horizonte="H3").values()) == {peso_sim}
    assert set(coluna(tabelas, "peso_nao", horizonte="H3").values()) == {0.25}


def test_oposicao_e_na_falta_dela_minoria(tabelas):
    oposicao = lambda: set(coluna(tabelas, "orientacao_da_oposicao", horizonte="H3").values())
    assert oposicao() == {"nenhuma"}
    bancada(tabelas, "100-1", "Minoria", "Obstrução", "minoria")
    assert oposicao() == {"Obstrução"}
    bancada(tabelas, "100-1", "Oposição", None, "oposicao")  # aparece sem orientar
    assert oposicao() == {"Obstrução"}
    t = tabelas["orientacoes"]
    t.loc[(t["tipo_bancada"] == "oposicao"), "orientacao"] = "Não"
    assert oposicao() == {"Não"}


def _concordar(tabelas, prefixo: str, nome: str, tipo: str, iguais: int, total: int, deputado: int = 1) -> None:
    """`total` votações em que a bancada orientou Sim, com `iguais` votos Sim do deputado."""
    muitas(tabelas, prefixo, iguais, total - iguais, deputado=deputado)
    for i in range(total):
        bancada(tabelas, f"{prefixo}-{i}", nome, "Sim", tipo)


def test_afinidade_conferida_a_mao(tabelas):
    # na 100-1 o Governo orientou Sim e o PL, Não
    afinidade = lambda d=1: coluna(tabelas, "afinidade", horizonte="H3")[d]
    assert afinidade() == AUSENTE
    _concordar(tabelas, "g", "GOV.", "governo", 15, 20)  # outra grafia, mesma bancada: peso 0,25
    assert afinidade() == 1.0
    _concordar(tabelas, "p", "PL", "partido", 11, 19)  # 19 em comum: não entra
    assert afinidade() == 1.0
    historico(tabelas, "p-19", "2023-09-01 10:00", [(1, "Sim", "PT")])
    bancada(tabelas, "p-19", "PL", "Sim")  # 12 de 20: peso 0,1
    assert afinidade() == pytest.approx((0.25 - 0.1) / 0.35)
    _concordar(tabelas, "m", "Minoria", "minoria", 0, 20)  # peso -0,5, mas a Minoria não orientou a 100-1
    assert afinidade() == pytest.approx((0.25 - 0.1) / 0.35)
    bancada(tabelas, "100-1", "Minoria", "Sim", "minoria")  # de quem sempre discorda: puxa para Não
    assert afinidade() == pytest.approx((0.25 - 0.1 - 0.5) / 0.85)
    assert afinidade(3) == AUSENTE


def test_afinidade_junta_as_grafias_do_mesmo_partido(tabelas):
    _concordar(tabelas, "p", "PODE", "partido", 20, 20)
    bancada(tabelas, "100-1", "Podemos", "Não")
    assert coluna(tabelas, "afinidade", horizonte="H3")[1] == -1.0


def test_bancada_com_duas_linhas_em_conflito_nao_orientou(tabelas):
    _concordar(tabelas, "g", "Governo", "governo", 20, 20)
    bancada(tabelas, "100-1", "GOV.", "Sim", "governo")  # repetida, mas igual: vale uma vez
    assert coluna(tabelas, "afinidade", horizonte="H3")[1] == 1.0
    bancada(tabelas, "100-1", "Gov", "Não", "governo")
    assert coluna(tabelas, "afinidade", horizonte="H3")[1] == AUSENTE
    assert set(coluna(tabelas, "orientacao_do_governo", horizonte="H3").values()) == {"nenhuma"}


def test_afinidade_zera_na_troca_de_mandato(tabelas):
    afinidade = lambda: coluna(tabelas, "afinidade", horizonte="H3")[1]
    alinhar(tabelas, "velho", 0, 30, deputado=1, inicio="2022-12-02 10:00")  # até 31/12/2022, sempre contra o Governo
    for i in range(30):
        bancada(tabelas, f"velho-{i}", "PL", "Sim")
    assert afinidade() == AUSENTE
    alinhar(tabelas, "novo", 19, 0, deputado=1, inicio="2023-01-01 10:00")
    assert afinidade() == AUSENTE
    alinhar(tabelas, "vigesimo", 1, 0, deputado=1, inicio="2023-02-01 10:00")
    assert afinidade() == 1.0  # só o Governo novo; com o mandato velho seriam 20 de 50 e sairia -1


def test_afinidade_com_peso_zero_em_tudo_fica_ausente(tabelas):
    _concordar(tabelas, "g", "Governo", "governo", 10, 20)
    assert coluna(tabelas, "afinidade", horizonte="H3")[1] == AUSENTE


# --- as variáveis e as regras dizem o mesmo ---------------------------------------------

_ORIGEM_NA_REGRA_7 = {"executivo": "Executivo", "deputado_alinhado": "deputado de partido alinhado", "deputado_nao_alinhado": "deputado de partido não alinhado", "outra": "outro ou desconhecido"}
_REGISTRO_NA_REGRA_4 = {"outro": "outro registro", "sem_voto": "sem voto", "nenhuma": None}


def _faixa(taxa: float) -> str | None:
    if np.isnan(taxa):
        return None
    numero = min(int(np.floor(10 * taxa + 1e-9)), 9)
    return f"{10 * numero}-{10 * numero + 10}%"


def conferir_com_as_regras(visao, saida) -> None:
    por_numero = {r.numero: r for r in regras.REGRAS}
    assert [_faixa(v) for v in saida["dep_taxa_sim"]] == por_numero[2].grupos(visao).tolist()
    assert [_faixa(v) for v in saida["part_taxa_sim_no_tipo"]] == por_numero[3].grupos(visao).tolist()
    esperado = []
    for linha in saida.to_dict("records"):
        faixa = _faixa(linha["part_alinhamento_ao_governo"])
        objeto_ = f" | objeto: {linha['objeto']}" if "objeto" in linha else ""
        esperado.append(faixa and f"alinhamento {faixa} | autor: {_ORIGEM_NA_REGRA_7[linha['origem']]}{objeto_}")
    assert esperado == por_numero[7].grupos(visao).tolist()
    if visao.horizonte != "H1":
        assert [_REGISTRO_NA_REGRA_4.get(v, v) for v in saida["dep_ultimo_voto_no_dia"]] == por_numero[4].grupos(visao).tolist()
    if visao.horizonte == "H3":
        for numero, nome in ((5, "orientacao_do_governo"), (6, "orientacao_do_partido")):
            assert [v if v in ("Sim", "Não") else None for v in saida[nome]] == por_numero[numero].grupos(visao).tolist()


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_mesmos_valores_que_as_regras(com_passado, horizonte):
    base = tempo.Base(com_passado)
    for id_votacao in com_passado["votacoes"]["id_votacao"]:
        visao = base.visao(id_votacao, horizonte)
        conferir_com_as_regras(visao, var.variaveis_da_votacao(visao))


# --- vazamento --------------------------------------------------------------------------


_PRONTA: dict[str, pd.DataFrame] = {}


@pytest.fixture()
def movimentada(request):
    """Montada uma vez, porque demora segundos; cada teste recebe a sua cópia."""
    if not _PRONTA:
        _PRONTA.update(_movimentar(request.getfixturevalue("com_passado")))
    return {nome: t.copy() for nome, t in _PRONTA.items()}


def _movimentar(t) -> dict[str, pd.DataFrame]:
    """A base com passado e futuro, mais orientação de bancadas, objeto e um dia com encerramentos fora de ordem."""
    ids = t["votacoes"]["id_votacao"].tolist()
    for n, id_votacao in enumerate(i for i in ids if i[:2] in ("a-", "b-", "f-")):
        bancada(t, id_votacao, "PL", "Sim" if n % 3 else "Não")
        vale_para(t, id_votacao, "PT", "Sim" if n % 2 else "Não")
        vale_para(t, id_votacao, "PL", "Não")
        objeto(t, id_votacao, "emenda" if id_votacao[0] == "a" else "destaque")
    objeto(t, "100-2", "emenda")
    bancada(t, "100-2", "PL", "Sim")
    muitos = [(d, "Sim" if d % 3 else "Não", "MDB") for d in range(100, 125)]
    # abrem em ordem 1, 2, 3 e encerram 3, 1 (as duas antes das 11h da 100-2) e 2 (depois)
    historico(t, "o-1", "2024-03-05 10:31", [(1, "Não", "PT"), (3, "Sim", "PL"), *muitos], encerrada="2024-03-05 10:55")
    historico(t, "o-2", "2024-03-05 10:33", [(1, "Não", "PT"), (2, "Não", "MDB")], encerrada="2024-03-05 11:20")
    historico(t, "o-3", "2024-03-05 10:35", [(1, "Sim", "PT"), (2, "Abstenção", "PSDB")], encerrada="2024-03-05 10:45")
    # encerram no mesmo segundo
    historico(t, "o-4", "2024-03-05 10:36", [(1, "Sim", "PT")], encerrada="2024-03-05 10:55")
    historico(t, "o-5", "2023-01-05 10:00", [(1, "Sim", None)])
    alinhar(t, "velho", 12, 10, deputado=1, inicio="2022-12-05 10:00")
    for id_votacao in ("o-1", "o-2", "o-3"):
        orientar(t, id_votacao, "Não")
    _posicao_no_dia(t, o_1=2, o_2=3, o_3=4, o_4=5)
    return t


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
@pytest.mark.parametrize("id_votacao", ["100-1", "100-2", "o-3", "100-9"])
def test_variaveis_nao_leem_o_futuro(movimentada, horizonte, id_votacao):
    assert vazamento.conferir(movimentada, id_votacao, horizonte, var.variaveis_da_votacao)
    assert vazamento.conferir(movimentada, id_votacao, horizonte, lambda v: var.construir(v._base, horizonte, [id_votacao]))


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_o_teste_de_vazamento_tem_o_que_pegar(movimentada, horizonte):
    # as variáveis têm valor na 100-2: o teste acima não passa por estar tudo vazio
    saida = var.variaveis_da_votacao(tempo.Base(movimentada).visao("100-2", horizonte)).set_index("id_deputado")
    assert not [c for c in VARIAVEIS_POR_HORIZONTE[horizonte] if pd.isna(saida.loc[1, c])]

    def trapaca(visao):
        try:
            return var.variaveis_da_votacao(_FimDosTempos(visao))
        except ValueError:  # o veneno apaga votações futuras de umas tabelas e não de outras
            return pd.DataFrame()

    assert not trapaca(tempo.Base(movimentada).visao("100-2", horizonte)).empty
    assert not vazamento.conferir(movimentada, "100-2", horizonte, trapaca)


def _adulterar_a_propria(tabelas, id_votacao: str, com_orientacao: bool) -> dict:
    mudadas = {n: t.copy() for n, t in tabelas.items()}
    troca = {"Sim": "Não", "Não": "Sim"}
    for nome, colunas in {"votos": ("voto", "escolha"), **({"orientacoes": ("orientacao",), "orientacao_por_partido": ("orientacao",)} if com_orientacao else {})}.items():
        t = mudadas[nome]
        proprias = t["id_votacao"] == id_votacao
        assert proprias.any()
        for c in colunas:
            t.loc[proprias, c] = t.loc[proprias, c].map(lambda v: troca.get(v, v))
    r = mudadas["resultados"]
    propria = r["id_votacao"] == id_votacao
    r.loc[propria, "aprovacao"] = 1 - r.loc[propria, "aprovacao"]
    for c in ("descricao", "classe_pela_descricao"):
        r.loc[propria, c] = "VENENO"
    for c in ("sim_oficial", "nao_oficial", "n_sim", "n_nao"):
        r.loc[propria, c] = 999
    return mudadas


@pytest.mark.parametrize("id_votacao", ["100-1", "100-2"])
def test_o_desfecho_da_propria_votacao_nao_muda_nada(movimentada, id_votacao):
    for horizonte in tempo.HORIZONTES:
        original = var.variaveis_da_votacao(tempo.Base(movimentada).visao(id_votacao, horizonte))
        mudadas = _adulterar_a_propria(movimentada, id_votacao, com_orientacao=horizonte != "H3")
        pd.testing.assert_frame_equal(var.variaveis_da_votacao(tempo.Base(mudadas).visao(id_votacao, horizonte)), original, check_exact=True)
    # em H3 a orientação da própria votação é entrada, e muda
    mudadas = _adulterar_a_propria(movimentada, id_votacao, com_orientacao=True)
    assert not var.variaveis_da_votacao(tempo.Base(mudadas).visao(id_votacao, "H3")).equals(original)


# --- o caminho rápido -------------------------------------------------------------------


def _pura(base, ids, horizonte) -> pd.DataFrame:
    return pd.concat([var.variaveis_da_votacao(base.visao(i, horizonte)) for i in ids], ignore_index=True)


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_construir_e_igual_a_funcao_pura(movimentada, horizonte):
    base = tempo.Base(movimentada)
    ids = var.votacoes_do_periodo(base, var._SEMPRE)
    assert len(ids) == len(base.ate("votacoes", H("2200-01-01")))
    pd.testing.assert_frame_equal(var.construir(base, horizonte), _pura(base, ids, horizonte), check_exact=True)
    # só algumas, e fora da ordem do tempo: a saída segue a ordem pedida
    algumas = ["100-9", "o-2", "a-3", "100-2", "o-3"]
    pd.testing.assert_frame_equal(var.construir(base, horizonte, algumas), _pura(base, algumas, horizonte), check_exact=True)


def test_o_estado_nao_anda_para_tras_nem_aceita_linha_atrasada(movimentada):
    base = tempo.Base(movimentada)
    passado = var._PassadoAcumulado()
    passado.avancar(base.visao("100-2", "H2"))
    with pytest.raises(ValueError, match="ordem"):
        passado.avancar(base.visao("100-1", "H2"))
    t = movimentada["orientacoes"]
    t.loc[t["id_votacao"] == "a-3", "publico_em"] = H("2024-03-04")
    with pytest.raises(ValueError, match="não encerrou agora"):
        var.construir(tempo.Base(movimentada), "H2")


# --- disco ------------------------------------------------------------------------------


def test_gravar_e_ler(tabelas, tmp_path):
    saida = var.construir(tempo.Base(tabelas), "H2")
    destino = var.gravar(saida, "2026-12-28", tmp_path)
    assert destino == tmp_path / "2026-12-28" / "H2.parquet"
    lida = var.ler("2026-12-28", "H2", tmp_path)
    var.gravar(saida, "2027-01-05", tmp_path)
    with pytest.raises(lacre.ProvaLacrada, match="captura 2027-01-05"):
        var.ler("2027-01-05", "H2", tmp_path)
    pd.testing.assert_frame_equal(lida, saida, check_exact=True)
    with pytest.raises(ValueError, match="contrato"):
        var.gravar(saida.assign(voto="Sim"), "2026-12-28", tmp_path)
    with pytest.raises(ValueError, match="horizonte"):
        var.gravar(pd.concat([saida, saida.assign(horizonte="H1")]), "2026-12-28", tmp_path)


def test_cobertura(tabelas):
    saida = var.cobertura(var.construir(tempo.Base(tabelas), "H1"))
    assert saida.loc["dep_taxa_sim"].tolist() == [1.0, 1.0, 1.0] and list(saida.columns) == [2024, 2025, "todos"]
    assert saida.loc["partido", "todos"] == 0


def test_o_comando_recusa_votacao_do_periodo_lacrado(tabelas, tmp_path, monkeypatch):
    tabelas["votacoes"].loc[tabelas["votacoes"]["id_votacao"] == "100-9", "data"] = pd.Timestamp("2027-01-01")
    pasta = tmp_path / "dados/canonico/2026-12-28/desenvolvimento"
    pasta.mkdir(parents=True)
    for nome, t in tabelas.items():
        t.to_parquet(pasta / f"{nome}.parquet")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(lacre.ProvaLacrada, match="fora do desenvolvimento.*votacoes"):
        var.main("2026-12-28")
    with pytest.raises(lacre.ProvaLacrada, match="captura 2027-01-05"):  # antes de procurar a pasta
        var.main("2027-01-05")


# --- base real --------------------------------------------------------------------------


@pytest.fixture(scope="module")
def amostra_real(real):
    """Dias inteiros, sorteados em cada ano, até passar de 10 votações por ano: o meio do dia é onde o estado pode errar."""
    base = tempo.Base(real)
    catalogo = base.ate("votacoes", H("2025-01-01"))
    ids = []
    for _, do_ano in catalogo.groupby(catalogo["data"].dt.year):
        dias = do_ano.groupby("data")["id_votacao"].agg(list).sample(frac=1, random_state=20261229)
        do_ano_ids: list[str] = []
        for lista in dias:
            if len(do_ano_ids) >= 10:
                break
            do_ano_ids += lista[:6]
        ids += do_ano_ids
    assert len(ids) >= 60
    return base, ids


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_construir_e_igual_a_funcao_pura_na_base_real(amostra_real, horizonte):
    base, ids = amostra_real
    pd.testing.assert_frame_equal(var.construir(base, horizonte, ids), _pura(base, ids, horizonte), check_exact=True)


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_mesmos_valores_que_as_regras_na_base_real(amostra_real, horizonte):
    base, ids = amostra_real
    saida = var.construir(base, horizonte, ids[::7])
    for id_votacao, da_votacao in saida.groupby("id_votacao", sort=False):
        conferir_com_as_regras(base.visao(id_votacao, horizonte), da_votacao)
