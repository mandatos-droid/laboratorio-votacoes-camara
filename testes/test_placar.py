"""O alvo do placar sobre a base sintética: ponto, métodos de intervalo, medida, veredito, vazamento e ciclo inteiro.

O mundo é o de `test_participacao.py`, com três deputados e duas votações por dia. Nada lê dado real.
"""
import dataclasses
import hashlib
import json
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from lab import ciclo, medidas, participacao, placar, placar_das_regras, rodada, tempo
from lab import laboratorio as lab
from lab.contrato_do_laboratorio import CAMPEOES, CONFERENCIA_DO_CAMPEAO, FAIXAS_DO_PLACAR, MEDIDAS_DA_PARTICIPACAO, METODO_INDEPENDENTE, METODO_SEM_MODELO, NAO_VENCE_O_PLACAR, REGRA_P_DO_PLACAR, SEM_VEREDITO, VENCE_O_PLACAR, Candidato, Ciclo
from test_ciclo import trocar_votos
from test_laboratorio import arquivos, do_ciclo_1, em_commit, git, livro, registrar, trocar_no_json
from test_participacao import CAPTURA, LINHA, RODADAS, pronta, sem_registro_em  # noqa: F401 (`pronta` é fixture)

HORIZONTES = tempo.HORIZONTES
CONFORME = Candidato("fixo", "conforme", (), {})
ESCALADO = Candidato("escalado", "conforme-escalado", (), {})
POR_FAIXA = Candidato("faixas", "conforme-por-faixa", (), {"minimo_por_faixa": 3})
REGISTRO = """
numero = 2
pergunta = "Dá para cobrir 95%?"
o_que_se_espera = "Algum método cobre."
ressalvas = "Dado de mentira."
alvo = "placar"
horizontes = ["H1", "H2", "H3"]

[[candidatos]]
nome = "fixo"
familia = "conforme"
parametros = {}

[[candidatos]]
nome = "escalado"
familia = "conforme-escalado"
parametros = {}

[[candidatos]]
nome = "faixas"
familia = "conforme-por-faixa"
parametros = { minimo_por_faixa = 20 }
"""


@pytest.fixture(autouse=True)
def _um_nucleo():
    with threadpool_limits(1):
        yield


# ---------------------------------------------------------------------------------------
# Ponto, variância e placar real
# ---------------------------------------------------------------------------------------


def pares(votacoes: dict[str, dict[int, float]], coluna: str) -> pd.DataFrame:
    linhas = [(v, d, x) for v, deputados in votacoes.items() for d, x in deputados.items()]
    tabela = pd.DataFrame(linhas, columns=[*LINHA, coluna])
    return tabela.assign(dia=pd.Timestamp("2023-06-01")) if coluna == "p_sim" else tabela


P = {"b": {1: 0.9, 2: 0.2}, "a": {1: 0.5, 2: 0.6, 3: 0.7}}
R = {"a": {3: 0.3, 2: 0.4, 1: 0.8}, "b": {2: 0.25, 1: 0.5}}


def test_ponto_variancia_e_soma_de_r_por_conta_direta():
    t = placar.por_votacao(pares(P, "p_sim"), pares(R, "p_registra")).set_index("id_votacao")
    assert t.index.tolist() == ["a", "b"]
    q = {v: [P[v][d] * R[v][d] for d in P[v]] for v in P}
    for v in P:
        assert t.loc[v, "ponto"] == pytest.approx(sum(q[v])) and t.loc[v, "variancia"] == pytest.approx(sum(x * (1 - x) for x in q[v]))
        assert t.loc[v, "registram"] == pytest.approx(sum(R[v].values()))
    assert t.loc["a", "ponto"] == pytest.approx(0.4 + 0.24 + 0.21) and t.loc["b", "variancia"] == pytest.approx(0.45 * 0.55 + 0.05 * 0.95)


@pytest.mark.parametrize("p, r", [
    (P, {"a": R["a"]}),
    ({"a": P["a"]}, R),
    (P, {**R, "b": {1: 0.5}}),
    (P, {**R, "b": {1: 0.5, 3: 0.5}}),
])  # fmt: skip
def test_pares_que_nao_coincidem_sao_recusados(p, r):
    with pytest.raises(ValueError, match="mesmos pares"):
        placar.por_votacao(pares(p, "p_sim"), pares(r, "p_registra"))


def test_pares_repetidos_probabilidade_de_fora_e_dois_dias_sao_recusados():
    p, r = pares(P, "p_sim"), pares(R, "p_registra")
    for a, b in ((pd.concat([p, p[:1]]), r), (p, pd.concat([r, r[:1]]))):
        with pytest.raises(ValueError):
            placar.por_votacao(a, b)
    for ruim in (0.0, 1.0, np.nan):
        with pytest.raises(ValueError, match="p_sim tem de estar"):
            placar.por_votacao(p.assign(p_sim=ruim), r)
        with pytest.raises(ValueError, match="p_registra tem de estar"):
            placar.por_votacao(p, r.assign(p_registra=ruim))
    with pytest.raises(ValueError, match="mais de um dia"):
        placar.por_votacao(p.assign(dia=pd.date_range("2023-06-01", periods=len(p))), r)


def com_votos(monkeypatch, votos: list[tuple]) -> None:
    monkeypatch.setattr(rodada, "desfechos", lambda base, ids: (t := pd.DataFrame(votos, columns=[*LINHA, "voto"]))[t["id_votacao"].isin(ids)])


def test_placar_real_so_conta_sim_e_inclui_quem_esta_fora_das_linhas(monkeypatch):
    com_votos(monkeypatch, [("a", 1, "Sim"), ("a", 2, "Não"), ("a", 3, "Abstenção"), ("a", 9, "Sim"), ("a", 8, "Não"), ("b", 1, "Obstrução"), ("b", 2, "Artigo 17"), ("c", 1, "Sim")])
    linhas = pares(P, "p_sim")
    sim, fora = placar.placar_real(None, linhas)
    assert sim.to_dict() == {"a": 2, "b": 0} and fora == 1
    previstas = placar.por_votacao(linhas, pares(R, "p_registra"))[::-1]  # a ordem das linhas não importa
    juntas, contagem = placar.juntar_placar(None, previstas, linhas)
    assert dict(zip(juntas["id_votacao"], juntas["sim"])) == {"a": 2, "b": 0} and contagem == {"votos_sim": 2, "fora_das_linhas": 1}


def test_placar_real_recusa_votacao_sem_voto_e_voto_repetido(monkeypatch):
    com_votos(monkeypatch, [("a", 1, "Sim")])
    with pytest.raises(ValueError, match="sem nenhuma linha de voto"):
        placar.placar_real(None, pares(P, "p_sim"))
    com_votos(monkeypatch, [("a", 1, "Sim"), ("a", 1, "Não"), ("b", 1, "Sim")])
    with pytest.raises(ValueError, match="repete"):
        placar.placar_real(None, pares(P, "p_sim"))


# ---------------------------------------------------------------------------------------
# Quantil e métodos
# ---------------------------------------------------------------------------------------


def test_quantil_conforme_nas_bordas():
    ate = lambda n: np.arange(1, n + 1)[::-1]
    # (n + 1) * 0,95 passa de n até n = 18; em 19 é 19; em 20, 19,95 sobe para 20; em 39, 38; em 40, 38,95 sobe para 39
    for n, ordem in ((1, 1), (2, 2), (18, 18), (19, 19), (20, 20), (38, 38), (39, 38), (40, 39), (99, 95), (100, 96), (199, 190)):
        assert placar.quantil_conforme(ate(n)) == ordem, n
    # em toda ordem inteira, o arredondamento da conta em ponto flutuante não sobe uma
    assert all(placar.quantil_conforme(ate(20 * k - 1)) == 19 * k for k in range(1, 200))
    assert placar.quantil_conforme([2.0] * 38 + [5.0]) == 2.0 and placar.quantil_conforme([2.0] * 37 + [5.0] * 2) == 5.0  # empates contam um a um
    for ruim in ([], [1.0, np.nan], [np.inf]):
        with pytest.raises(ValueError):
            placar.quantil_conforme(ruim)


def votacoes(ponto, registram=100.0, variancia=4.0, sim=None, dias=None) -> pd.DataFrame:
    n = len(ponto)
    t = pd.DataFrame({"id_votacao": [f"v{i:03d}" for i in range(n)], "dia": pd.date_range("2023-01-01", periods=n) if dias is None else dias, "ponto": np.asarray(ponto, dtype=float), "variancia": variancia, "registram": registram})
    return t if sim is None else t.assign(sim=sim)


def limites(metodo: placar.Metodo, tabela: pd.DataFrame) -> list[tuple[float, float]]:
    t = metodo.intervalos(tabela)
    assert t["ponto"].tolist() == tabela["ponto"].tolist()
    return [(round(a, 9), round(b, 9)) for a, b in zip(t["baixo"], t["cima"])]


def test_limites_de_faixa():
    t = votacoes([0.0, 33.0, 100 / 3, 34.0, 66.0, 200 / 3, 67.0, 100.0])
    assert placar.faixa(t).tolist() == [0, 0, 1, 1, 1, 2, 2, 2]
    # um terço e dois terços exatos, vindos de somas de verdade, caem na faixa de cima
    por_baixo = 0
    for parcela, esperada in zip(FAIXAS_DO_PLACAR, (1, 2)):
        for semente in range(20):
            r = {"a": dict(enumerate(np.random.default_rng(semente).random(50)))}
            soma = placar.por_votacao(pares({"a": dict.fromkeys(range(50), parcela)}, "p_sim"), pares(r, "p_registra"))
            por_baixo += (soma["ponto"] / soma["registram"])[0] < parcela
            assert placar.faixa(soma).tolist() == [esperada]
    assert por_baixo  # em algumas a soma dá um pouco menos: é para elas o arredondamento


def test_a_referencia_independente():
    # sem corte em zero nem no número de deputados, e sem arredondar
    assert limites(placar.INDEPENDENTE, votacoes([0.5, 99.5], variancia=[4.0, 6.25])) == [(0.5 - 3.92, 0.5 + 3.92), (99.5 - 4.9, 99.5 + 4.9)]


def test_conforme_e_conforme_escalado_em_caso_feito_a_mao():
    # erros 2, 6 e 3, nos dois sentidos, com raízes 1, 3 e 2: escores escalados 2, 2 e 1,5
    calibracao = votacoes([10.0, 50.0, 80.0], variancia=[1.0, 9.0, 4.0], sim=[12, 44, 83])
    teste = votacoes([20.0, 90.0], variancia=[4.0, 0.25])
    assert limites(placar.calibrar(CONFORME, calibracao), teste) == [(14.0, 26.0), (84.0, 96.0)]
    assert limites(placar.calibrar(ESCALADO, calibracao), teste) == [(16.0, 24.0), (89.0, 91.0)]


def test_conforme_por_faixa_com_faixa_abaixo_do_minimo_no_quantil_geral():
    # três votações na primeira faixa, duas na do meio e três na última; o mínimo é três
    calibracao = votacoes([10, 20, 30, 40, 50, 70, 80, 90], sim=[11, 22, 27, 49, 45, 74, 85, 84])
    metodo = placar.calibrar(POR_FAIXA, calibracao)
    assert metodo.quantis == (3.0, 9.0, 6.0) and metodo.proprios == (True, False, True)
    assert limites(metodo, votacoes([10, 50, 100 / 3, 90])) == [(7.0, 13.0), (41.0, 59.0), (round(100 / 3 - 9, 9), round(100 / 3 + 9, 9)), (84.0, 96.0)]
    com_duas = dataclasses.replace(POR_FAIXA, parametros={"minimo_por_faixa": 2})
    calibracao.loc[1, "sim"] = 60  # o maior erro agora é da primeira faixa, e a do meio, com duas, já usa o dela
    assert placar.calibrar(com_duas, calibracao).quantis == (40.0, 9.0, 6.0) and placar.calibrar(POR_FAIXA, calibracao).quantis == (40.0, 40.0, 6.0)
    descrito = placar._quantis(placar.calibrar(POR_FAIXA, calibracao), calibracao)
    assert descrito["geral"] == 40.0 and descrito["por_faixa"]["de 1/3 a 2/3"] == {"votacoes_de_calibracao": 2, "quantil": 40.0, "proprio": False}


def test_a_cobertura_da_calibracao_inclui_quem_deu_o_quantil():
    g = np.random.default_rng(3)
    calibracao = votacoes(g.random(39) * 100, variancia=g.random(39) + 1, sim=g.integers(0, 100, 39))
    for c in (CONFORME, ESCALADO):  # a de ordem 38 está dentro, na conta exata: 38 de 39
        assert placar.calibrar(c, calibracao).cobertura_na_calibracao(calibracao) == 38 / 39


# ---------------------------------------------------------------------------------------
# Medidas e veredito
# ---------------------------------------------------------------------------------------


def previsao(baixo, cima, sim, dias=None, ponto=50.0) -> pd.DataFrame:
    n = len(sim)
    return pd.DataFrame({"id_votacao": [f"v{i:03d}" for i in range(n)], "dia": pd.date_range("2023-01-01", periods=n) if dias is None else dias, "ponto": ponto, "baixo": np.asarray(baixo, float), "cima": np.asarray(cima, float), "sim": sim})


def test_escore_cobertura_e_largura_por_conta_direta():
    # dentro, abaixo por 3, acima por 2,5, e nas duas pontas
    t = previsao([40, 40, 40.5, 40, 40], [60, 60, 59.5, 60, 60], [50, 37, 62, 40, 60])
    valores = placar.valores_por_votacao(t)
    assert valores["escore"].tolist() == [20, 20 + 40 * 3, 19 + 40 * 2.5, 20, 20]
    assert valores["cobertura"].tolist() == [1, 0, 0, 1, 1] and valores["largura"].tolist() == [20, 20, 19, 20, 20]
    assert valores["erro_do_ponto"].tolist() == [0, 13, 12, 10, 10]
    medido = placar.medir(t)
    assert {n: medido[n]["valor"] for n in medido} == {"cobertura": 0.6, "largura": 19.8, "escore": pytest.approx((20 * 3 + 140 + 119) / 5), "erro_do_ponto": 9.0}


def test_o_intervalo_da_medida_reamostra_dias_e_cada_votacao_pesa_igual():
    # dois dias, com uma e três votações: a média de uma reamostragem é a das votações que saíram
    dias = pd.to_datetime(["2023-01-01"] + ["2023-01-02"] * 3)
    t = previsao([0, 0, 0, 0], [10, 30, 30, 30], [5, 5, 5, 5], dias)
    sorteio = np.random.default_rng(medidas.SEMENTE).multinomial(2, [0.5, 0.5], size=medidas.REAMOSTRAGENS)
    medias = [(a * 10 + b * 90) / (a + 3 * b) for a, b in sorteio]
    largura = placar.medir(t)["largura"]
    assert largura["valor"] == 25.0 and largura["intervalo"] == pytest.approx(list(np.percentile(medias, [2.5, 97.5])))
    assert placar.medir(t[:1])["largura"]["intervalo"] is None


LIMITES = tuple[float, float]


def tabelas_de(sim, dias=None, **metodos: LIMITES) -> dict[str, pd.DataFrame]:
    """Cada método com o mesmo intervalo em toda votação. Os nomes das referências são os do contrato."""
    nome = lambda m: {"independente": METODO_INDEPENDENTE, "sem_modelo": METODO_SEM_MODELO}.get(m, m)
    return {nome(m): previsao([b] * len(sim), [c] * len(sim), sim, dias).assign(metodo=nome(m)) for m, (b, c) in metodos.items()}


def julgado(sim, candidato: LIMITES, independente: LIMITES = (25, 75), sem_modelo: LIMITES = (20, 80), dias=None) -> dict:
    t = tabelas_de(sim, dias, candidato=candidato, independente=independente, sem_modelo=sem_modelo)
    return placar.julgar(t.pop("candidato"), t)


def com_erros(quantos: int, n: int = 100) -> list[int]:
    """O placar é 50, menos nas primeiras `quantos` votações, em que é 56: pouco fora de um intervalo que vai até 55,9."""
    return [56] * quantos + [50] * (n - quantos)


BOM = (44.1, 55.9)


def test_a_referencia_a_vencer_e_a_de_menor_escore():
    sim = com_erros(5)
    escolha = lambda i, s: placar.a_vencer(tabelas_de(sim, independente=i, sem_modelo=s))
    assert escolha((40, 60), (30, 70)) == METODO_INDEPENDENTE and escolha((30, 70), (40, 60)) == METODO_SEM_MODELO
    assert escolha((40, 60), (40, 60)) == escolha((38, 58), (42, 62)) == METODO_SEM_MODELO  # empate
    # não é a de menor largura: a estreita que erra tem escore maior
    assert escolha((49.9, 50.1), (40, 60)) == METODO_INDEPENDENTE and escolha((52, 53), (40, 60)) == METODO_SEM_MODELO
    for i, s, qual, outra in (((40, 60), (30, 70), METODO_INDEPENDENTE, METODO_SEM_MODELO), ((30, 70), (40, 60), METODO_SEM_MODELO, METODO_INDEPENDENTE)):
        j = julgado(sim, BOM, i, s)
        assert (j["comparacao"]["referencia"], j["comparacao"]["vale_para_o_veredito"]) == (qual, True)
        (informativa,) = j["comparacoes_informativas"]
        assert (informativa["referencia"], informativa["vale_para_o_veredito"]) == (outra, False) and "veredito" not in informativa
        assert j["comparacao"]["escore"] == {"metodo": pytest.approx(11.8 + 0.05 * 0.1 * 40), "referencia": 20.0} and informativa["escore"]["referencia"] == 40.0


def test_quem_vence_a_independente_e_perde_para_a_sem_modelo_nao_vence():
    # o placar oscila entre 46 e 54, com cinco em 56: a sem modelo cobre tudo com dez votos de largura
    sim = [56] * 5 + [46, 54] * 47 + [46]
    j = julgado(sim, BOM, independente=(49, 51), sem_modelo=(46, 56))
    (informativa,) = j["comparacoes_informativas"]
    assert informativa["referencia"] == METODO_INDEPENDENTE and informativa["vence_no_escore"] is True
    assert (j["comparacao"]["referencia"], j["comparacao"]["vence_no_escore"], j["veredito"], j["motivos"]) == (METODO_SEM_MODELO, False, NAO_VENCE_O_PLACAR, ["escore"])
    # e o contrário: vencer só a sem modelo também não basta
    ao_contrario = julgado(sim, BOM, independente=(46, 56), sem_modelo=(20, 80))
    assert ao_contrario["comparacoes_informativas"][0]["vence_no_escore"] is True and (ao_contrario["veredito"], ao_contrario["motivos"]) == (NAO_VENCE_O_PLACAR, ["escore"])


CONDICOES = ("escore_menor_que_o_da_referencia", "cobertura_na_faixa_aceita", "intervalo_da_cobertura_contem_95")
MENOR, IGUAL = (-3.0, -0.001), (-3.0, 0.0)
ESCORE, ESTREITO, LARGO, INCOMPATIVEL = "escore", "estreito demais", "largo demais", "cobertura incompatível com 95%"


@pytest.mark.parametrize("diferenca, cobertura, da_cobertura, condicoes, motivos", [
    (MENOR, 0.95, (0.93, 0.97), (True, True, True), []),
    # cada condição falhando sozinha
    (IGUAL, 0.95, (0.93, 0.97), (False, True, True), [ESCORE]),
    (MENOR, 0.8999, (0.8, 0.96), (True, False, True), [ESTREITO]),
    (MENOR, 0.9901, (0.94, 1.0), (True, False, True), [LARGO]),
    (MENOR, 0.92, (0.90, 0.94), (True, True, False), [INCOMPATIVEL]),
    (MENOR, 0.98, (0.96, 0.99), (True, True, False), [INCOMPATIVEL]),
    # as combinações
    (IGUAL, 0.8, (0.7, 0.96), (False, False, True), [ESCORE, ESTREITO]),
    (IGUAL, 1.0, (0.95, 1.0), (False, False, True), [ESCORE, LARGO]),
    (IGUAL, 0.92, (0.90, 0.94), (False, True, False), [ESCORE, INCOMPATIVEL]),
    (MENOR, 0.8, (0.7, 0.9), (True, False, False), [ESTREITO, INCOMPATIVEL]),
    (MENOR, 1.0, (1.0, 1.0), (True, False, False), [LARGO, INCOMPATIVEL]),
    (IGUAL, 0.8, (0.7, 0.9), (False, False, False), [ESCORE, ESTREITO, INCOMPATIVEL]),
    (IGUAL, 1.0, (1.0, 1.0), (False, False, False), [ESCORE, LARGO, INCOMPATIVEL]),
    # as pontas valem: 90% e 99% de cobertura, e 95% em qualquer das pontas do intervalo dela
    (MENOR, 0.9, (0.84, 0.95), (True, True, True), []),
    (MENOR, 0.99, (0.95, 1.0), (True, True, True), []),
    (MENOR, 0.9, (0.84, 0.9499), (True, True, False), [INCOMPATIVEL]),
    (MENOR, 0.99, (0.9501, 1.0), (True, True, False), [INCOMPATIVEL]),
])  # fmt: skip
def test_as_tres_condicoes_e_todos_os_motivos(diferenca, cobertura, da_cobertura, condicoes, motivos):
    esperado = {"condicoes": dict(zip(CONDICOES, condicoes)), "motivos": motivos}
    assert placar.veredito(diferenca, cobertura, da_cobertura, 30) == {"veredito": NAO_VENCE_O_PLACAR if motivos else VENCE_O_PLACAR, **esperado}
    assert placar.veredito(diferenca, cobertura, da_cobertura, 29) == {"veredito": SEM_VEREDITO, **esperado, "motivos": []}


def test_o_veredito_sai_das_medidas():
    vence = julgado(com_erros(5), BOM)
    assert (vence["veredito"], vence["motivos"], set(vence["condicoes"].values())) == (VENCE_O_PLACAR, [], {True})
    # 92% em mil votações: na faixa aceita, com o intervalo da cobertura todo abaixo de 95%
    curto = julgado(com_erros(80, 1000), BOM)
    assert (curto["veredito"], curto["motivos"]) == (NAO_VENCE_O_PLACAR, [INCOMPATIVEL])
    assert julgado(com_erros(30), BOM)["motivos"] == [ESTREITO, INCOMPATIVEL] and julgado(com_erros(0), BOM)["motivos"] == [LARGO, INCOMPATIVEL]
    igual = julgado(com_erros(5), BOM, independente=BOM)
    assert igual["motivos"] == [ESCORE] and igual["comparacao"]["diferenca_de_escore"] == {"valor": 0.0, "intervalo": [0.0, 0.0]}


def test_o_intervalo_da_cobertura_reamostra_dias_e_nao_votacoes():
    # quarenta dias de 25 votações; em três deles tudo erra: 92,5%. Por dia, o intervalo é largo e contém 95%; por votação, não
    dias = np.repeat(pd.date_range("2023-01-01", periods=40), 25)
    sim = com_erros(75, 1000)
    assert julgado(sim, BOM, dias=dias)["condicoes"][CONDICOES[2]] is True and julgado(sim, BOM)["condicoes"][CONDICOES[2]] is False


def test_o_minimo_conta_dias_e_nao_votacoes():
    # 60 votações em 29 dias não têm veredito; as mesmas em 30 dias têm
    em = lambda dias: pd.date_range("2023-01-01", periods=dias)[np.arange(60) % dias]
    poucos, bastam = (julgado(com_erros(3, 60), BOM, dias=em(d)) for d in (29, 30))
    assert (poucos["veredito"], poucos["motivos"], poucos["comparacao"]["dias"]) == (SEM_VEREDITO, [], 29)
    assert poucos["comparacao"]["diferenca_de_escore"]["intervalo"][1] < 0 and poucos["condicoes"][CONDICOES[0]] is True  # a medida sai
    assert (bastam["veredito"], bastam["comparacao"]["dias"]) == (VENCE_O_PLACAR, 30)
    um = julgado(com_erros(0, 5), BOM, dias=em(1)[:5])
    assert um["veredito"] == SEM_VEREDITO and um["comparacao"]["diferenca_de_escore"]["intervalo"] is None and um["comparacao"]["vence_no_escore"] is None
    assert um["condicoes"] == dict(zip(CONDICOES, (None, False, None)))


def test_a_referencia_sem_modelo_por_conta_direta():
    # onze placares de 0 a 100: as ordens são 10 * 0,025 = 0,25 e 9,75, com interpolação linear entre vizinhos
    metodo = placar.SemModelo.do_treino(pd.Series([100, 0, 90, 10, 80, 20, 70, 30, 60, 40, 50]))
    assert (metodo.baixo, metodo.cima, metodo.mediana, metodo.votacoes) == (pytest.approx(2.5), pytest.approx(97.5), 50.0, 11)
    t = metodo.intervalos(votacoes([5.0, 95.0], variancia=[1.0, 9.0]))  # não depende do ponto nem da variância
    assert t[["ponto", "baixo", "cima"]].drop_duplicates().values.tolist() == [[50.0, pytest.approx(2.5), pytest.approx(97.5)]]
    assert placar.SemModelo.do_treino(pd.Series([3, 10, 4, 20])).mediana == 7.0
    with pytest.raises(ValueError, match="votações de treino"):
        placar.SemModelo.do_treino(pd.Series([], dtype="int64"))


def test_a_diferenca_e_pareada_nas_mesmas_votacoes():
    g = np.random.default_rng(5)
    a = previsao(40 - g.random(60), 60 + g.random(60), g.integers(30, 70, 60), np.repeat(pd.date_range("2023-01-01", periods=30), 2))
    b = a.assign(baixo=a["baixo"] - 2, cima=a["cima"] + 1)
    a, b = a.assign(metodo="a"), b.assign(metodo="b")
    d, sem_arredondar = placar.comparar(a, b)[0]["diferenca_de_escore"], placar.comparar(a, b)[1]
    assert d["intervalo"] == [round(v, 6) for v in sem_arredondar]
    por_dia = pd.Series(placar.valores_por_votacao(a)["escore"] - placar.valores_por_votacao(b)["escore"]).groupby(a["dia"]).sum().to_numpy()
    sorteio = np.random.default_rng(medidas.SEMENTE).multinomial(30, np.full(30, 1 / 30), size=medidas.REAMOSTRAGENS)
    assert d["intervalo"] == pytest.approx(list(np.percentile(sorteio @ por_dia / 60, [2.5, 97.5])), abs=1e-6) and d["valor"] == pytest.approx(por_dia.sum() / 60, abs=1e-6)
    for outra in (b[:-1], b[::-1], b.assign(sim=b["sim"] + 1), b.assign(dia=b["dia"] + pd.Timedelta(days=1))):
        with pytest.raises(ValueError, match="mesmas votações"):
            placar.comparar(a, outra)


def test_ganho_so_com_o_mesmo_candidato_nas_tres_rodadas():
    sim, nao = VENCE_O_PLACAR, NAO_VENCE_O_PLACAR
    quadro = lambda *rodadas: {f"rodada-{i}": {"H3": {"candidatos": {"a": {"veredito": a}, "b": {"veredito": b}}}} for i, (a, b) in enumerate(rodadas, 1)}
    ganho = placar.ganho_do_ciclo(quadro((sim, nao), (sim, sim), (sim, nao)))
    assert ganho["ganho"] and ganho["por_horizonte"]["H3"]["vencem_em_todas_as_rodadas"] == ["a"]
    assert not placar.ganho_do_ciclo(quadro((sim, nao), (nao, sim), (sim, sim)))["ganho"]
    assert not placar.ganho_do_ciclo(quadro((sim, sim), (sim, sim)))["ganho"]  # falta uma rodada
    assert not placar.ganho_do_ciclo(quadro((sim, sim), (SEM_VEREDITO, SEM_VEREDITO), (sim, sim)))["ganho"]
    # vencer em horizontes diferentes não soma
    partido = quadro((sim, nao), (sim, nao), (nao, nao))
    partido["rodada-3"]["H1"] = {"candidatos": {"a": {"veredito": sim}}}
    assert not placar.ganho_do_ciclo(partido)["ganho"]


# ---------------------------------------------------------------------------------------
# O percurso
# ---------------------------------------------------------------------------------------

_PUBLICADO: dict = {}


@pytest.fixture()
def mundo(pronta, tmp_path, monkeypatch) -> Path:
    """O mundo da participação como repositório, com o campeão do voto "publicado" e um ciclo do placar registrado."""
    monkeypatch.setattr(placar, "MINIMO_DE_DIAS", 2)  # cada rodada daqui tem seis ou sete dias
    if not _PUBLICADO:
        for r in RODADAS:
            for h in HORIZONTES:
                for nome, t in do_ciclo_1(pronta.base, r, h, pronta.raiz, pronta.variaveis[h]).items():
                    _PUBLICADO[r.numero, h, nome] = round(ciclo._log_loss(t), 6)
    raiz = tmp_path / "clone"
    shutil.copytree(pronta.raiz, raiz)
    por_rodada = {f"rodada-{r}": {h: {"candidatos": {n: {"log_loss": _PUBLICADO[r, h, n]} for n in ("modelo-regras", "modelo-arvores")}} for h in HORIZONTES} for r in (1, 2)}
    placar_das_regras.gravar({"rodadas": por_rodada}, raiz / "relatorios/ciclo-1.json")
    for r in (2, 3):
        do_campeao = {h: {"modelo": {"metodo": CAMPEOES["voto", h].nome, "log_loss": _PUBLICADO[r, h, CAMPEOES["voto", h].nome]}} for h in HORIZONTES}
        placar_das_regras.gravar({"horizontes": do_campeao}, raiz / CONFERENCIA_DO_CAMPEAO[r])
    (raiz / ".gitignore").write_text("/dados/\n", encoding="utf-8")
    registrar(raiz, REGISTRO)
    git(raiz, "init", "-q")
    em_commit(raiz, "registro")
    return raiz


def registro_de(mundo: Path, *horizontes: str) -> Ciclo:
    return dataclasses.replace(lab.ler_registro(2, mundo), horizontes=horizontes)


def fonte(mundo: Path, base: tempo.Base | None = None) -> lab.Fonte:
    pronta_ = lab.Fonte(CAPTURA, mundo)
    if base is not None:
        pronta_.__dict__["base"] = base
    return pronta_


def etapa_do_voto(pronta, h: str, base: tempo.Base | None = None, r=RODADAS[0]) -> lab.Etapa:
    base, campeao = base or pronta.base, CAMPEOES["voto", h]
    numeros = tuple(n for n in campeao.entradas if n in lab.REGRAS_POR_HORIZONTE[h]) if campeao.familia == "regras" else ()
    nas_metades = lab.prever_regras(base, ciclo.partir_treino(base, r), h, numeros) if numeros else None
    return lab.Etapa(base, r, h, ciclo.ler_regras(CAPTURA, r, h, pronta.raiz / "dados/previsoes"), pronta.variaveis[h], numeros, regras_nas_metades=nas_metades)


def ids_de(pronta, periodo) -> list[str]:
    return rodada.votacoes_do_periodo(pronta.base, periodo)


@pytest.mark.parametrize("h", HORIZONTES)
def test_adulterar_o_teste_nao_muda_ponto_nem_intervalo(mundo, pronta, h):
    r = RODADAS[0]
    outras = [trocar_votos(pronta.tabelas, set(ids_de(pronta, r.teste))), sem_registro_em(pronta.tabelas, set(ids_de(pronta, r.teste)))]
    antes, *depois = (placar.rodar(registro_de(mundo, h), fonte(mundo, base), (r,)) for base in (None, *outras))
    for outro in depois:
        assert len(antes[1]) == len(outro[1]) == 5
        for (_, a), (_, b) in zip(antes[1], outro[1]):
            previstas = [c for c in placar.COLUNAS if c != "sim"]
            pd.testing.assert_frame_equal(a[previstas], b[previstas], check_exact=True)
            assert not np.array_equal(a["sim"], b["sim"])
        x, y = (dado["rodadas"]["rodada-1"][h] for dado, _ in (antes, outro))
        sem_x, sem_y = (b["referencias"][METODO_SEM_MODELO] for b in (x, y))
        assert sem_x["no_treino_inteiro"] == sem_y["no_treino_inteiro"] and sem_x["medidas"] != sem_y["medidas"]
        for m in (*x["candidatos"], None):
            dele, dela = (b["candidatos"][m] if m else b["referencias"][METODO_INDEPENDENTE] for b in (x, y))
            assert dele["quantil"] == dela["quantil"] and dele["cobertura_na_calibracao"] == dela["cobertura_na_calibracao"] and dele["medidas"] != dela["medidas"]


@pytest.mark.parametrize("h", HORIZONTES)
def test_a_calibracao_nao_usa_a_segunda_metade_para_preve_la(pronta, h):
    r, campeao = RODADAS[0], CAMPEOES["voto", h]
    metades = ciclo.partir_treino(pronta.base, r)
    primeira, segunda = (ids_de(pronta, p) for p in (metades.treino, metades.teste))
    previstas = lambda base: placar.prever_calibracao(etapa_do_voto(pronta, h, base), campeao)
    antes, como = previstas(None)
    assert como["ajustado_so_em"] == list(metades.treino) and como["votacoes_de"] == list(metades.teste) and set(antes.votacoes["id_votacao"]) == set(segunda)
    for trocar in (trocar_votos, sem_registro_em):
        base = trocar(pronta.tabelas, set(segunda))
        depois, como_depois = previstas(base)
        assert como_depois == como  # coeficientes e quantos votos entraram no ajuste
        assert antes.votacoes["registram"].equals(depois.votacoes["registram"])
        if h == "H3":  # as variáveis são as mesmas: tudo tem de ser igual
            pd.testing.assert_frame_equal(antes.votacoes, depois.votacoes, check_exact=True)
        a, b = placar.juntar_placar(pronta.base, antes.votacoes, antes.linhas)[0], placar.juntar_placar(base, depois.votacoes, depois.linhas)[0]
        assert not np.array_equal(a["sim"], b["sim"])  # só os escores mudam
    # em H1 e H2 as regras leem o passado de cada votação: a última não muda a previsão de nenhuma, nem a dela
    depois, _ = previstas(trocar_votos(pronta.tabelas, {segunda[-1]}))
    pd.testing.assert_frame_equal(antes.votacoes, depois.votacoes, check_exact=True, check_dtype=False)  # o dia lido do disco tem outra precisão
    # e a primeira metade muda, ou o teste não provaria nada
    assert not antes.votacoes["ponto"].equals(previstas(trocar_votos(pronta.tabelas, set(primeira)))[0].votacoes["ponto"])
    assert not antes.votacoes["registram"].equals(previstas(sem_registro_em(pronta.tabelas, set(primeira[::2])))[0].votacoes["registram"])  # metade delas: com todas não sobraria Não para ajustar


@pytest.mark.parametrize("h", HORIZONTES)
def test_a_calibracao_e_a_do_programa_do_ciclo_1_e_a_da_regra_p(pronta, h):
    """Campeão e regra P ajustados na primeira metade por `ciclo.ajustar_*` e contados à mão."""
    r = RODADAS[1]
    metades = ciclo.partir_treino(pronta.base, r)
    calibracao, _ = placar.prever_calibracao(etapa_do_voto(pronta, h, r=r), CAMPEOES["voto", h])
    tabela = pronta.variaveis[h]
    linhas = tabela[tabela["id_votacao"].isin(ids_de(pronta, metades.teste))].sort_values(LINHA).reset_index(drop=True)
    if h == "H3":
        p = ciclo.ajustar_arvores(pronta.base, metades, h, tabela)[0].prever(linhas[list(lab.VARIAVEIS_POR_HORIZONTE[h])])
    else:
        das_regras = rodada.prever(pronta.base, metades, h, [x for x in lab.regras.REGRAS if x.numero in lab.REGRAS_POR_HORIZONTE[h]])
        larga = ciclo._alargar(das_regras)
        assert [*larga.index] == [*zip(linhas["id_votacao"], linhas["id_deputado"])]
        p = ciclo.ajustar_regras(pronta.base, metades, h)[0].prever(larga.reset_index(drop=True))
    registram = participacao.prever(pronta.base, tabela, metades, h)[1][f"regra-p{REGRA_P_DO_PLACAR[h]}"]["p_registra"].to_numpy()
    q = pd.Series(p * registram).groupby(linhas["id_votacao"]).sum()
    assert calibracao.votacoes.set_index("id_votacao")["ponto"].to_dict() == pytest.approx(q.to_dict(), abs=1e-12)


def test_campeao_que_separa_nao_tem_calibracao(pronta):
    for mudanca in (dict(separado_por="partido", minimo_por_grupo=5), dict(treino="recorte")):
        with pytest.raises(ValueError, match="ainda não tem calibração"):
            placar.prever_calibracao(etapa_do_voto(pronta, "H3"), dataclasses.replace(CAMPEOES["voto", "H3"], **mudanca))


def test_as_regras_prontas_nas_metades_dao_o_mesmo_treino(pronta):
    pronto = etapa_do_voto(pronta, "H2")
    a, b = pronto.treino("regras"), dataclasses.replace(pronto, regras_nas_metades=None).treino("regras")
    pd.testing.assert_frame_equal(a.entradas, b.entradas, check_exact=True)
    assert a.linhas.equals(b.linhas) and np.array_equal(a.sim, b.sim) and a.ajuste == b.ajuste


def test_o_desfecho_do_teste_so_e_lido_com_os_intervalos_prontos(monkeypatch):
    calibracao, teste = votacoes(np.linspace(5, 95, 40), sim=np.arange(40)), votacoes(np.linspace(5, 95, 30))
    ordem = []
    for classe in (placar.Metodo, placar.SemModelo):
        monkeypatch.setattr(classe, "intervalos", lambda self, t, original=classe.intervalos: ordem.append(self.familia) or original(self, t))
    registro = Ciclo(2, "p", "e", "r", "placar", ("H3",), (CONFORME, ESCALADO, POR_FAIXA))
    medido, tabelas = placar.medir_metodos(registro, "H3", calibracao, pd.Series(np.arange(80)), teste, lambda: ordem.append("desfecho") or np.arange(30))
    assert ordem == ["independente", "sem-modelo", "conforme", "conforme-escalado", "conforme-por-faixa", "desfecho"]
    referencias, candidatos = medido["referencias"], medido["candidatos"]
    assert set(tabelas) == {"independente", "sem-modelo", "fixo", "escalado", "faixas"} and set(candidatos) == {"fixo", "escalado", "faixas"} and set(referencias) == {"independente", "sem-modelo"}
    assert medido["referencia_a_vencer"] == min(referencias, key=lambda n: referencias[n]["medidas"]["escore"]["valor"])
    for nome, bloco in (*candidatos.items(), *referencias.items()):
        faixas = bloco["por_faixa"]["faixas"]
        assert sum(f["votacoes"] for f in faixas.values()) == 30 and bloco["por_faixa"]["vale_para_o_ganho"] is False
        assert sum(f["votacoes"] * f["cobertura"] for f in faixas.values()) / 30 == pytest.approx(bloco["medidas"]["cobertura"]["valor"], abs=1e-5)


def test_ciclo_do_placar_inteiro(mundo, pronta):
    antes = arquivos(mundo)
    lab.executar(2, CAPTURA, mundo, RODADAS)
    saida = json.loads((mundo / "relatorios/ciclo-2.json").read_text(encoding="utf-8"))
    assert (saida["usos_anteriores_da_rodada_3"], saida["comparacoes_ate_aqui"], saida["como_ler"]) == (1, 6 + 3 * 3, placar.COMO_LER)
    assert {(r, h): c["igual"] for r, hs in saida["conferencia_do_campeao"].items() for h, c in hs.items()} == {(f"rodada-{r}", h): True for r in (1, 2, 3) for h in HORIZONTES}
    assert {h: (d["pelo_campeao"], len(d["rodadas"]), d["limite"]) for h, d in saida["conferencia_das_variaveis"].items()} == {"H1": (False, 0, lab.SEM_ARVORES_NA_PARTICIPACAO), "H2": (False, 0, lab.SEM_ARVORES_NA_PARTICIPACAO), "H3": (True, 3, None)}
    lidos = saida["arquivos_lidos"]
    assert {f"dados/previsoes/{CAPTURA}/participacao/rodada-3/H3/regra-p5.parquet", f"dados/previsoes/{CAPTURA}/rodada-1/H1/regra-7.parquet", f"dados/variaveis/{CAPTURA}/H2.parquet"} <= set(lidos)
    assert all(s == hashlib.sha256(antes[n]).hexdigest() for n, s in lidos.items())

    pasta = mundo / "dados/previsoes" / CAPTURA / "ciclo-2"
    assert {a.name for a in pasta.iterdir()} == {"execucao.json", "rodada-1", "rodada-2", "rodada-3"}
    votos = pronta.tabelas["votos"]
    for r in RODADAS:
        ids = set(ids_de(pronta, r.teste))
        sim = votos[votos["id_votacao"].isin(ids) & (votos["voto"] == "Sim")].groupby("id_votacao").size().reindex(sorted(ids), fill_value=0)
        for h in HORIZONTES:
            bloco = saida["rodadas"][f"rodada-{r.numero}"][h]
            da_pasta = {a.stem: pd.read_parquet(a) for a in (pasta / f"rodada-{r.numero}" / h).iterdir()}
            assert set(da_pasta) == {"independente", "sem-modelo", "ciclo-2-fixo", "ciclo-2-escalado", "ciclo-2-faixas"}
            # o ponto, refeito com as previsões do campeão pelo programa do ciclo 1 e com as da regra P gravadas
            campeao = do_ciclo_1(pronta.base, r, h, pronta.raiz, pronta.variaveis[h])[CAMPEOES["voto", h].nome]
            regra = participacao.ler_regras(CAPTURA, r, h, pronta.raiz / "dados/previsoes")[f"regra-p{REGRA_P_DO_PLACAR[h]}"]
            q = campeao["p_sim"] * regra["p_registra"]
            ponto, raiz = q.groupby(campeao["id_votacao"]).sum(), np.sqrt((q * (1 - q)).groupby(campeao["id_votacao"]).sum())
            for nome, t in da_pasta.items():
                assert list(t.columns) == list(placar.COLUNAS) and set(t["metodo"]) == {nome} and set(t["horizonte"]) == {h}
                assert t["id_votacao"].tolist() == sorted(ids) and t["sim"].tolist() == sim.tolist()
                if nome != "sem-modelo":
                    assert t["ponto"].to_numpy() == pytest.approx(ponto.to_numpy(), abs=1e-12)
            # a sem modelo, refeita da tabela de votos: todas as votações do treino inteiro, e só elas
            do_treino = ids_de(pronta, r.treino)
            placares = [int(((votos["id_votacao"] == v) & (votos["voto"] == "Sim")).sum()) for v in do_treino]
            limites_, sem_modelo = np.quantile(placares, [0.025, 0.975]), da_pasta["sem-modelo"]
            assert sem_modelo[["ponto", "baixo", "cima"]].drop_duplicates().values.tolist() == [[np.median(placares), *limites_]]
            assert bloco["referencias"]["sem-modelo"]["no_treino_inteiro"]["votacoes"] == len(do_treino)
            assert (da_pasta["independente"]["cima"] - ponto.to_numpy()).to_numpy() == pytest.approx(1.96 * raiz.to_numpy())
            assert da_pasta["ciclo-2-fixo"]["cima"].to_numpy() - ponto.to_numpy() == pytest.approx(bloco["candidatos"]["fixo"]["quantil"]["geral"], abs=1e-6)
            metades = ciclo.partir_treino(pronta.base, r)
            assert bloco["calibracao"]["votacoes"] == len(ids_de(pronta, metades.teste)) and bloco["calibracao"]["ajustado_so_em"] == list(metades.treino)
            assert bloco["votacoes_de_teste"] == len(ids) and bloco["votos_sim"]["teste"] == {"votos_sim": int(sim.sum()), "fora_das_linhas": 0}
            assert bloco["ponto"]["regra_de_participacao"] == f"regra-p{REGRA_P_DO_PLACAR[h]}" and bloco["ponto"]["campeao_do_voto"] == CAMPEOES["voto", h].nome
            for nome, dele in bloco["candidatos"].items():
                t = da_pasta[f"ciclo-2-{nome}"]
                assert dele["medidas"]["cobertura"]["valor"] == pytest.approx(((t["baixo"] <= t["sim"]) & (t["sim"] <= t["cima"])).mean(), abs=1e-6)
                das_referencias = {n: m["medidas"]["escore"]["valor"] for n, m in bloco["referencias"].items()}
                assert dele["comparacao"]["referencia"] == bloco["referencia_a_vencer"] == min(das_referencias, key=lambda n: (das_referencias[n], n != "sem-modelo"))
                assert {c["referencia"]: c["escore"]["referencia"] for c in (dele["comparacao"], *dele["comparacoes_informativas"])} == das_referencias
                assert (dele["veredito"] == VENCE_O_PLACAR) == all(dele["condicoes"].values()) == (not dele["motivos"]) and dele["veredito"] != SEM_VEREDITO
                assert dele["medidas"]["erro_do_ponto"] == bloco["referencias"]["independente"]["medidas"]["erro_do_ponto"]
    assert set(saida["ganho_do_ciclo"]["por_horizonte"]) == set(HORIZONTES)
    assert [linha.get("situacao") for linha in livro(mundo)] == [None, "concluída"]
    agora = arquivos(mundo)
    assert {n: agora[n] for n in antes} == antes
    with pytest.raises(ciclo.CicloRecusado, match="já foi medido"):
        lab.executar(2, CAPTURA, mundo, RODADAS)


def test_campeao_ou_regra_p_fora_do_publicado_derrubam_o_ciclo(mundo):
    certo = (mundo / MEDIDAS_DA_PARTICIPACAO).read_bytes()
    trocar_no_json(mundo / MEDIDAS_DA_PARTICIPACAO, 0.123456, "rodadas", "rodada-1", "H3", "regras", "regra-p5", "geral", "log_loss", "valor")
    with pytest.raises(ValueError, match="regra-p5.*rode `make participacao`"):
        placar.rodar(registro_de(mundo, "H3"), fonte(mundo), RODADAS)
    (mundo / MEDIDAS_DA_PARTICIPACAO).write_bytes(certo)
    trocar_no_json(mundo / CONFERENCIA_DO_CAMPEAO[3], 0.123456, "horizontes", "H1", "modelo", "log_loss")
    em_commit(mundo)
    with pytest.raises(lab.CampeaoNaoReproduzido, match="rodada 3, H1: o campeão não se repete"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    assert livro(mundo)[-1]["situacao"] == "falhou" and not (mundo / "relatorios/ciclo-2.json").exists()


def test_quem_vota_sim_sem_estar_nas_linhas_entra_no_placar_do_resultado(mundo, pronta):
    r, h = RODADAS[0], "H3"
    primeira = min(ids_de(pronta, r.teste))
    votos = pronta.tabelas["votos"]
    de_fora = votos[votos["id_votacao"] == primeira].iloc[[0]].assign(id_deputado=999, voto="Sim")
    base = tempo.Base({**pronta.tabelas, "votos": pd.concat([votos, de_fora], ignore_index=True)})
    (com, tabelas), (sem, das_outras) = (placar.rodar(registro_de(mundo, h), fonte(mundo, b), (r,)) for b in (base, None))
    assert com["rodadas"]["rodada-1"][h]["votos_sim"]["teste"]["fora_das_linhas"] == 1 and sem["rodadas"]["rodada-1"][h]["votos_sim"]["teste"]["fora_das_linhas"] == 0
    for (_, a), (_, b) in zip(tabelas, das_outras):
        assert (a["sim"] - b["sim"]).tolist() == [1] + [0] * (len(a) - 1) and a["ponto"].equals(b["ponto"])


def test_a_referencia_sem_modelo_nao_le_o_teste(mundo, pronta):
    """Quarenta votos Sim a mais, de gente de fora, em cada votação: no teste não mudam a referência; no treino, mudam."""
    r, votos = RODADAS[0], pronta.tabelas["votos"]

    def com_mais_sim(periodo) -> tempo.Base:
        a_mais = pd.concat([votos.iloc[[0]].assign(id_votacao=v, id_deputado=900 + i, voto="Sim") for v in ids_de(pronta, periodo) for i in range(40)])
        return tempo.Base({**pronta.tabelas, "votos": pd.concat([votos, a_mais], ignore_index=True)})

    do_treino = lambda base: placar.SemModelo.do_treino(placar.contar_sim(base, ids_de(pronta, r.treino))[0])
    de_verdade = do_treino(pronta.base)
    medido, tabelas = placar.rodar(registro_de(mundo, "H3"), fonte(mundo, com_mais_sim(r.teste)), (r,))
    descrito = medido["rodadas"]["rodada-1"]["H3"]["referencias"][METODO_SEM_MODELO]["no_treino_inteiro"]
    tabela = next(t for _, t in tabelas if t["metodo"].iloc[0] == METODO_SEM_MODELO)
    assert tabela["sim"].min() >= 40
    assert (descrito["baixo"], descrito["cima"], descrito["mediana"]) == pytest.approx((de_verdade.baixo, de_verdade.cima, de_verdade.mediana), abs=1e-6)
    assert set(tabela["baixo"]) == {de_verdade.baixo} and set(tabela["cima"]) == {de_verdade.cima} and de_verdade.cima < 40
    assert do_treino(com_mais_sim(r.treino)).baixo >= 40  # no treino, o limite de baixo sobe: o teste não passa à toa


def test_gravar_recusa_colunas_de_fora(tmp_path):
    with pytest.raises(ValueError, match="fora do contrato"):
        placar.gravar(previsao([1], [2], [1]), "c", 1, tmp_path)


def test_a_pena_e_quarenta():
    assert placar.PENA == 40 and math.ceil(20 * placar.NIVEL) == 19
