"""Medidas das previsões: valores conferidos à mão e uma prova para cada regra importante."""
import json
import math

import numpy as np
import pandas as pd
import pytest

from lab import medidas as m


def tabela(linhas, metodo="regra-1", horizonte="H3", **extras):
    """Linhas: (votação, deputado, dia, p_sim, voto)."""
    t = pd.DataFrame(linhas, columns=["id_votacao", "id_deputado", "dia", "p_sim", "voto"])
    padrao = {"horizonte": horizonte, "metodo": metodo, "grupo": "g", "regra_que_valeu": 1, "ano": 2021,
              "partido": "PT", "tipo_proposicao": "PL", "origem_da_orientacao": "partido"}  # fmt: skip
    return t.assign(**(padrao | extras))


def sinteticas(dias=30, por_dia=3, deputados=40, semente=1, **extras):
    """Votações em que a probabilidade é a verdadeira, com um efeito comum por votação."""
    s = np.random.default_rng(semente)
    v = np.repeat(np.arange(dias * por_dia), deputados)
    p = np.clip(s.uniform(0.1, 0.9, dias * por_dia)[v] + s.normal(0, 0.05, len(v)), 0.02, 0.98)
    t = pd.DataFrame({"id_votacao": [f"v{i:04d}" for i in v], "id_deputado": np.tile(np.arange(deputados), dias * por_dia),
                      "dia": pd.Timestamp("2021-02-01") + pd.to_timedelta(v // por_dia, unit="D"), "p_sim": p,
                      "voto": np.where(s.uniform(size=len(v)) < p, "Sim", "Não")})  # fmt: skip
    return tabela(t.to_numpy().tolist(), **extras).astype({"p_sim": "float64"})


# --- medidas por voto -------------------------------------------------------------------


def test_valores_conferidos_a_mao():
    p, y = [0.8, 0.4, 0.5], [1, 1, 0]
    assert m.log_loss(p, y) == pytest.approx(-(math.log(0.8) + math.log(0.4) + math.log(0.5)) / 3)
    assert m.brier(p, y) == pytest.approx((0.04 + 0.36 + 0.25) / 3)
    assert m.acuracia(p, y) == pytest.approx(1 / 3)  # 0,5 conta como Sim, e o voto foi Não


def test_previsao_quase_perfeita_constante_e_invertida():
    y = np.array([1, 0] * 50)
    certa = np.where(y == 1, 1 - 1e-9, 1e-9)
    assert m.log_loss(certa, y) < 1e-8 and m.brier(certa, y) < 1e-8
    assert m.acuracia(certa, y) == 1 and m.erro_de_calibracao(certa, y) < 1e-8
    meio = np.full(100, 0.5)
    assert m.log_loss(meio, y) == pytest.approx(math.log(2)) and m.brier(meio, y) == 0.25
    assert m.erro_de_calibracao(meio, y) == pytest.approx(0)
    assert m.acuracia(1 - certa, y) == 0 and m.erro_de_calibracao(1 - certa, y) == pytest.approx(1)
    assert m.log_loss(1 - certa, y) > 20


@pytest.mark.parametrize("ruim", [0.0, 1.0, -0.1, 1.2, float("nan")])
def test_probabilidade_fora_do_intervalo_aberto_e_erro(ruim):
    for medida in (m.log_loss, m.brier, m.acuracia, m.erro_de_calibracao):
        with pytest.raises(m.ErroDeMedida, match="estritamente entre 0 e 1"):
            medida([0.5, ruim], [1, 0])
    # vale também para a linha que sai do alvo
    with pytest.raises(m.ErroDeMedida, match="estritamente entre 0 e 1"):
        m.medir(tabela([("a", 1, "2021-02-01", 0.5, "Sim"), ("a", 2, "2021-02-01", ruim, "Obstrução")]))


def test_so_sim_e_nao_entram_no_alvo():
    votos = ["Sim", "Não", "Abstenção", "Obstrução", "Artigo 17", "", None]
    t = tabela([("a", i, "2021-02-01", 0.8, v) for i, v in enumerate(votos)])
    alvo = m.alvo_voto(t)
    assert alvo["voto"].tolist() == ["Sim", "Não"] and alvo["sim"].tolist() == [1, 0]
    r = m.resumo(t)
    assert (r["linhas"], r["linhas_fora_do_alvo"], r["geral"]["votos"]) == (7, 5, 2)
    assert r["geral"]["log_loss"]["valor"] == pytest.approx(-(math.log(0.8) + math.log(0.2)) / 2, abs=1e-6)
    assert r["placar"]["votos_por_votacao"] == 2
    with pytest.raises(m.ErroDeMedida, match="nenhum voto"):
        m.medir(t[t["voto"] == "Obstrução"])


# --- calibração -------------------------------------------------------------------------


def test_calibracao_sem_empate_a_mao():
    # 20 votos, faixas de 2: p de 0,02 a 0,40; só os dois últimos são Sim
    p = np.arange(1, 21) / 50
    y = np.array([0] * 18 + [1, 1])
    curva = m.curva_de_calibracao(p, y)
    assert [f["n"] for f in curva] == [2] * 10
    assert curva[0] == {"faixa": 1, "n": 2, "p_media": 0.03, "frequencia": 0}
    assert curva[9] == {"faixa": 10, "n": 2, "p_media": 0.39, "frequencia": 1}
    medias = [0.03 + 0.04 * i for i in range(9)]
    assert m.erro_de_calibracao(p, y) == pytest.approx((sum(medias) + 0.61) / 10)


def test_empate_e_repartido_entre_faixas_e_nao_depende_da_ordem():
    # 5 votos em 0,2 (1 Sim) e 15 em 0,6 (12 Sim): 2,5 faixas do primeiro bloco e 7,5 do segundo
    p = np.array([0.2] * 5 + [0.6] * 15)
    y = np.array([1, 0, 0, 0, 0] + [1] * 12 + [0] * 3)
    curva = m.curva_de_calibracao(p, y)
    assert [f["n"] for f in curva] == [2] * 10
    assert [f["p_media"] for f in curva] == [0.2, 0.2, 0.4] + [0.6] * 7
    assert [f["frequencia"] for f in curva] == [0.2, 0.2, 0.5] + [0.8] * 7
    # faixas 1 e 2 sem erro, a mista com 0,1 e as outras sete com 0,2
    assert m.erro_de_calibracao(p, y) == pytest.approx((0.1 + 7 * 0.2) / 10)
    for semente in range(5):
        ordem = np.random.default_rng(semente).permutation(20)
        assert m.erro_de_calibracao(p[ordem], y[ordem]) == pytest.approx(0.15)


def test_faixas_tem_o_mesmo_tamanho_quando_o_total_nao_e_multiplo_de_dez():
    curva = m.curva_de_calibracao([0.3] * 7, [1, 0, 0, 1, 0, 0, 0])
    assert [f["n"] for f in curva] == [0.7] * 10
    assert m.erro_de_calibracao([0.3] * 7, [1, 0, 0, 1, 0, 0, 0]) == pytest.approx(0.3 - 2 / 7)


# --- reamostragem -----------------------------------------------------------------------


def test_reamostragem_repete_com_a_mesma_semente_e_nao_depende_da_ordem():
    t = sinteticas()
    primeiro = m.resumo(t)
    m._sorteios.cache_clear()
    assert m.resumo(t.sample(frac=1, random_state=3)) == primeiro
    for medida in ("log_loss", "brier", "acuracia"):
        baixo, alto = primeiro["geral"][medida]["intervalo"]
        assert baixo < primeiro["geral"][medida]["valor"] < alto


def test_a_unidade_da_reamostragem_e_o_dia():
    # todos os votos de um dia têm o mesmo valor: por dia o intervalo é largo, por linha seria estreito
    valor = np.repeat([0.0, 1.0] * 5, 1000)
    dia = np.repeat(np.arange(10), 1000)
    baixo, alto = m.intervalos_por_dia({"x": valor}, dia)["x"]
    assert (baixo, alto) == (pytest.approx(0.2), pytest.approx(0.8))  # binomial(10, 1/2) / 10
    assert np.diff(m.intervalos_por_dia({"x": valor}, np.arange(10_000) % 5000)["x"])[0] < 0.05


def test_dias_de_tamanhos_diferentes_entram_como_razao_de_somas():
    valor, dia = np.array([1.0, 0, 0, 0]), ["a", "b", "b", "b"]
    # só três médias possíveis: 1 (a,a), 1/4 (a,b) e 0 (b,b)
    assert m.intervalos_por_dia({"x": valor}, dia)["x"] == (0, 1)
    sorteio = m._sorteios(2)
    assert (sorteio.sum(axis=1) == 2).all() and len(sorteio) == m.REAMOSTRAGENS


def test_um_dia_so_nao_tem_intervalo():
    r = m.medir(tabela([("a", 1, "2021-02-01", 0.7, "Sim"), ("a", 2, "2021-02-01", 0.7, "Não")]))
    assert r["log_loss"]["intervalo"] is None and r["erro_de_calibracao"]["intervalo"] is None


def test_intervalo_da_calibracao_igual_ao_calculo_direto(monkeypatch):
    t = m.alvo_voto(sinteticas(dias=12, deputados=20))
    empatadas = t["p_sim"].round(1).clip(0.05, 0.95).to_numpy()
    y, dia = t["sim"].to_numpy(), t["dia"].to_numpy()
    linhas = [np.flatnonzero(dia == d) for d in np.unique(dia)]

    def direto(p):
        erros = []
        for vezes in m._sorteios(12):
            quais = np.concatenate([np.repeat(i, int(k)) for i, k in zip(linhas, vezes)])
            erros.append(m.erro_de_calibracao(p[quais], y[quais]))
        return tuple(np.percentile(erros, [2.5, 97.5]))

    assert m.intervalo_do_erro_de_calibracao(empatadas, y, dia) == pytest.approx(direto(empatadas))
    # com mais probabilidades distintas que células a conta é aproximada, e perto da exata
    p = t["p_sim"].to_numpy()
    monkeypatch.setattr(m, "CELULAS_DE_CALIBRACAO", 100)
    assert len(np.unique(p)) > 500
    assert m.intervalo_do_erro_de_calibracao(p, y, dia) == pytest.approx(direto(p), abs=0.001)


# --- comparação e veredito --------------------------------------------------------------


def test_comparacao_a_mao():
    linhas = [(f"v{d}", i, f"2021-02-{d + 1:02d}", 0.5, "Sim") for d in range(4) for i in range(10)]
    ref = tabela(linhas)
    novo = ref.assign(metodo="modelo", p_sim=0.8)
    r = m.comparar(novo, ref.sample(frac=1, random_state=0))
    esperado = math.log(0.5) - math.log(0.8)
    assert r["diferenca_de_log_loss"]["valor"] == pytest.approx(esperado, abs=1e-6)
    assert r["diferenca_de_log_loss"]["intervalo"] == pytest.approx([esperado] * 2, abs=1e-6)
    assert r["reducao_percentual"] == pytest.approx(100 * (1 - math.log(0.8) / math.log(0.5)), abs=1e-4)
    assert r["diferenca_do_erro_de_calibracao"] == pytest.approx(-0.3)
    assert (r["metodo"], r["referencia"], r["veredito"]) == ("modelo", "regra-1", m.VENCE_COM_RELEVANCIA)
    assert m.comparar(ref, novo)["veredito"] == m.NAO_VENCE
    assert m.comparar(ref, ref)["veredito"] == m.NAO_VENCE


def test_intervalo_da_diferenca_e_pareado():
    # os dias diferem muito entre si, mas o ganho é quase o mesmo em todos
    ref = sinteticas(deputados=60)
    acerto = np.where(ref["voto"] == "Sim", 1, -1)
    novo = ref.assign(p_sim=np.clip(ref["p_sim"] + 0.01 * acerto, 0.01, 0.99))
    largura = np.diff(m.comparar(novo, ref)["diferenca_de_log_loss"]["intervalo"])[0]
    assert 0 < largura < 0.2 * np.diff(m.medir(ref)["log_loss"]["intervalo"])[0]


@pytest.mark.parametrize(
    "intervalo, reducao, piora, esperado",
    [
        ((-0.05, -0.01), 0.05, 0.01, m.VENCE_COM_RELEVANCIA),  # os dois limiares valem no extremo
        ((-0.05, -0.01), 0.20, 0.04 - 0.03, m.VENCE_COM_RELEVANCIA),  # 0,010000000000000002
        ((-0.05, -0.01), 0.3 - 0.25, 0.0, m.VENCE_COM_RELEVANCIA),  # 0,04999999999999999
        ((-0.05, -0.01), 0.049, 0.0, m.VENCE_SEM_RELEVANCIA),
        ((-0.05, -0.01), 0.20, 0.011, m.VENCE_SEM_RELEVANCIA),
        ((-0.05, 0.0), 0.20, 0.0, m.NAO_VENCE),
        ((-0.05, 0.01), 0.20, 0.0, m.NAO_VENCE),
        ((0.01, 0.05), -0.1, 0.0, m.NAO_VENCE),
    ],
)
def test_veredito(intervalo, reducao, piora, esperado):
    assert m.veredito(intervalo, reducao, piora) == esperado


def test_ganho_com_calibracao_pior_nao_e_relevante():
    # o método separa Sim de Não com perfeição, mas com probabilidades tímidas demais
    votos = ["Sim", "Não"] * 10
    ref = tabela([(f"v{d}", i, f"2021-02-{d + 1:02d}", 0.5, v) for d in range(4) for i, v in enumerate(votos)])
    r = m.comparar(ref.assign(p_sim=np.where(ref["voto"] == "Sim", 0.7, 0.3)), ref)
    assert r["reducao_percentual"] > 5 and r["diferenca_do_erro_de_calibracao"] == pytest.approx(0.3)
    assert r["veredito"] == m.VENCE_SEM_RELEVANCIA


def test_comparacao_exige_as_mesmas_linhas():
    a = tabela([(f"v{d}", i, f"2021-02-{d + 1:02d}", 0.6, "Sim") for d in range(3) for i in range(3)])
    with pytest.raises(m.ErroDeMedida, match="não cobrem as mesmas linhas: 0 só em regra-1 e 1 só em outro"):
        m.comparar(a.iloc[1:], a.assign(metodo="outro"))
    # mesma quantidade, linhas diferentes
    with pytest.raises(m.ErroDeMedida, match="1 só em regra-1 e 1 só em regra-1"):
        m.comparar(a.iloc[1:], a.iloc[:-1])
    # a linha que falta está fora do alvo: ainda é erro
    b = a.assign(voto=["Obstrução"] + ["Sim"] * 8)
    with pytest.raises(m.ErroDeMedida, match="não cobrem"):
        m.comparar(b.iloc[1:], b)
    with pytest.raises(m.ErroDeMedida, match="discordam em `voto`"):
        m.comparar(b, a)
    with pytest.raises(m.ErroDeMedida, match="discordam em `dia`"):
        m.comparar(a.assign(dia="2021-02-01"), a)
    with pytest.raises(m.ErroDeMedida, match="horizontes diferentes"):
        m.comparar(a.assign(horizonte="H1"), a)
    with pytest.raises(m.ErroDeMedida, match="dois dias"):
        m.comparar(a.iloc[:3], a.iloc[:3])


def test_tabela_malformada_e_erro():
    t = tabela([("a", 1, "2021-02-01", 0.6, "Sim"), ("a", 2, "2021-02-01", 0.6, "Não")])
    with pytest.raises(m.ErroDeMedida, match="repetem"):
        m.medir(pd.concat([t, t]))
    with pytest.raises(m.ErroDeMedida, match="mistura valores de `metodo`"):
        m.medir(t.assign(metodo=["a", "b"]))
    with pytest.raises(m.ErroDeMedida, match="faltam colunas.*partido"):
        m.medir(t.drop(columns="partido"))
    with pytest.raises(m.ErroDeMedida, match="sem `dia`"):
        m.medir(t.assign(dia=["2021-02-01", None]))
    # a origem da orientação só pode faltar fora de H3
    sem_origem = t.drop(columns="origem_da_orientacao")
    with pytest.raises(m.ErroDeMedida, match="origem_da_orientacao"):
        m.recortes(sem_origem)
    assert m.recortes(sem_origem.assign(horizonte="H1"))["origem_da_orientacao"] is None


# --- recortes ---------------------------------------------------------------------------


def test_recortes_medem_so_as_suas_linhas():
    t = sinteticas()
    t["partido"] = np.where(t["id_deputado"] % 2 == 0, "PT", "PL")
    t.loc[t["id_deputado"] == 1, "partido"] = None
    t["ano"] = np.where(t["dia"] < "2021-02-10", 2021.0, 2022.0)
    r = m.recortes(t)
    assert set(r) == {"ano", "partido", "tipo_proposicao", "origem_da_orientacao"}
    assert set(r["ano"]) == {"2021", "2022"} and set(r["partido"]) == {"PT", "PL", "(vazio)"}
    assert r["partido"]["PT"] == m.medir(t[t["partido"] == "PT"])
    assert sum(g["votos"] for g in r["partido"].values()) == len(t)


def test_disputadas_vao_de_40_a_60_com_os_extremos_e_sao_descritivas():
    linhas = []
    for d, n_sim in enumerate([3, 4, 6, 7]):  # de 10 votos
        linhas += [(f"v{n_sim}", i, f"2021-02-{d + 1:02d}", 0.6, "Sim" if i < n_sim else "Não") for i in range(10)]
        linhas.append((f"v{n_sim}", 99, f"2021-02-{d + 1:02d}", 0.6, "Abstenção"))  # não conta no denominador
    t = tabela(linhas)
    r = m.disputadas(t)
    assert r["descritivo"] is True and r["entra_no_veredito"] is False
    assert r["medidas"] == m.medir(t[t["id_votacao"].isin(["v4", "v6"])])
    assert m.disputadas(t[t["id_votacao"] == "v3"])["medidas"] is None


# --- divergência ------------------------------------------------------------------------


def test_divergencia_a_mao():
    t = tabela([("a", 1, "2021-02-01", 0.9, "Sim"), ("a", 2, "2021-02-01", 0.7, "Não"), ("b", 1, "2021-02-02", 0.2, "Sim"),
                ("b", 2, "2021-02-02", 0.4, "Não"), ("b", 3, "2021-02-02", 0.4, "Obstrução")])  # fmt: skip
    assert m.divergencia(t) is None and m.resumo(t)["divergencia"] is None
    assert m.divergencia(t.assign(orientacao="Liberado")) is None
    r = m.divergencia(t.assign(orientacao=["Sim", "Sim", "Não", None, "Não"]))
    # p de divergir: 0,1 (seguiu), 0,3 (divergiu) e 0,2 (divergiu)
    assert r["votos"] == 3 and r["taxa_de_divergencia"] == pytest.approx(2 / 3, abs=1e-6)
    assert r["probabilidade_media_de_divergir"] == pytest.approx(0.2)
    assert r["log_loss"]["valor"] == pytest.approx(-(math.log(0.9) + math.log(0.3) + math.log(0.2)) / 3, abs=1e-6)
    assert r["brier"]["valor"] == pytest.approx((0.01 + 0.49 + 0.64) / 3, abs=1e-6)


def test_ordenacao_da_divergencia_a_mao():
    # todos orientados Sim: p de divergir é 0,9 (divergiu), 0,5 (divergiu), 0,5 (seguiu) e 0,1 (seguiu)
    t = tabela([("a", 1, "2021-02-01", 0.1, "Não"), ("a", 2, "2021-02-01", 0.5, "Não"), ("b", 1, "2021-02-02", 0.5, "Sim"),
                ("b", 2, "2021-02-02", 0.9, "Sim")]).assign(orientacao="Sim")  # fmt: skip
    o = m.divergencia(t)["ordenacao"]
    assert o["descritivo"] is True and o["entra_no_veredito"] is False and o["divergencias"] == 2
    # os 2 primeiros: o de 0,9 inteiro e metade do bloco empatado em 0,5, que divergiu em metade
    assert o["proporcao_nos_n_primeiros"] == pytest.approx((1 + 0.5) / 2)
    # 1% e 10% de 4 votos são 0,04 e 0,4 voto: só um pedaço do primeiro, que divergiu
    assert o["proporcao_no_topo_de_1_pct"] == pytest.approx(1.0) and o["proporcao_no_topo_de_10_pct"] == pytest.approx(1.0)
    # a ordem das linhas não muda nada
    assert m.divergencia(t.iloc[::-1].reset_index(drop=True))["ordenacao"] == o
    # ordem invertida: quem o método diz que diverge é quem segue
    pior = m.divergencia(t.assign(p_sim=1 - t["p_sim"]))["ordenacao"]
    assert pior["proporcao_nos_n_primeiros"] == pytest.approx((0 + 0.5) / 2) and pior["proporcao_no_topo_de_10_pct"] == 0.0
    # ordem perfeita, sem empate
    assert m.divergencia(t.assign(p_sim=[0.1, 0.2, 0.8, 0.9]))["ordenacao"]["proporcao_nos_n_primeiros"] == 1.0


def test_ordenacao_trata_como_empate_o_que_so_difere_no_arredondamento():
    # orientação Sim com p_sim 0,9 e orientação Não com p_sim 0,1: as duas dão 0,1 de divergir, mas 1 - 0,9 != 0,1 na máquina
    assert 1 - 0.9 != 0.1
    t = tabela([("a", n, "2021-02-01", 0.9, "Sim") for n in range(1, 10)] + [("a", 10, "2021-02-01", 0.1, "Sim")]).assign(orientacao=["Sim"] * 9 + ["Não"])
    o = m.divergencia(t)["ordenacao"]
    # um só bloco de dez votos empatados, com uma divergência: todo corte devolve 1/10
    assert o["divergencias"] == 1 and o["proporcao_nos_n_primeiros"] == pytest.approx(0.1) and o["proporcao_no_topo_de_10_pct"] == pytest.approx(0.1)


def test_cortes_da_ordenacao_sao_os_do_protocolo():
    assert m.TOPO_DA_DIVERGENCIA == {"1_pct": 0.01, "10_pct": 0.10}
    # 200 votos orientados Sim, do mais ao menos provável de divergir; divergem os 3 primeiros e o 20º
    linhas = [("a", n, "2021-02-01", n / 1000, "Não" if n in (1, 2, 3, 20) else "Sim") for n in range(1, 201)]
    o = m.divergencia(tabela(linhas).assign(orientacao="Sim"))["ordenacao"]
    assert o["proporcao_no_topo_de_1_pct"] == pytest.approx(2 / 2)  # os 2 primeiros
    assert o["proporcao_no_topo_de_10_pct"] == pytest.approx(4 / 20)  # os 20 primeiros
    assert o["proporcao_nos_n_primeiros"] == pytest.approx(3 / 4)  # os 4 primeiros


def test_ordenacao_sem_divergencia_ou_sem_informacao():
    t = tabela([("a", 1, "2021-02-01", 0.9, "Sim"), ("a", 2, "2021-02-02", 0.7, "Sim")]).assign(orientacao="Sim")
    o = m.divergencia(t)["ordenacao"]
    assert o["divergencias"] == 0 and o["proporcao_nos_n_primeiros"] is None and o["proporcao_no_topo_de_10_pct"] == 0.0
    # probabilidade igual para todos: qualquer corte devolve a taxa geral
    t = tabela([("a", 1, "2021-02-01", 0.5, "Sim"), ("a", 2, "2021-02-01", 0.5, "Não"), ("b", 1, "2021-02-02", 0.5, "Sim"),
                ("b", 2, "2021-02-02", 0.5, "Sim")]).assign(orientacao="Sim")  # fmt: skip
    o = m.divergencia(t)["ordenacao"]
    assert o["proporcao_nos_n_primeiros"] == o["proporcao_no_topo_de_1_pct"] == o["proporcao_no_topo_de_10_pct"] == pytest.approx(0.25)


# --- placar -----------------------------------------------------------------------------


def test_placar_a_mao():
    # v1: 100 votos a 0,5 -> espera 50, desvio 5, margem 9,8 + 0,5; v2 e v3 no limite do intervalo
    linhas = [(v, i, f"2021-02-0{d}", 0.5, "Sim" if i < n else "Não")
              for d, (v, n) in enumerate([("v1", 50), ("v2", 60), ("v3", 61)], start=1) for i in range(100)]  # fmt: skip
    t = m.placar_por_votacao(tabela(linhas))
    assert t["sim_esperado"].tolist() == [50] * 3 and t["erro_absoluto"].tolist() == [0, 10, 11]
    assert t["minimo"].iloc[0] == pytest.approx(50 - 10.2998, abs=1e-3)
    assert t["coberto"].tolist() == [True, True, False]
    r = m.placar(tabela(linhas))
    assert r["erro_absoluto_medio"]["valor"] == 7 and r["cobertura_do_intervalo_de_95"]["valor"] == pytest.approx(2 / 3, abs=1e-6)


def test_cobertura_perto_de_95_com_votos_independentes_e_menor_com_votos_em_bloco():
    t = sinteticas(dias=300, por_dia=2, deputados=50)
    assert 0.93 < m.placar(t)["cobertura_do_intervalo_de_95"]["valor"] < 0.98
    sorte = np.random.default_rng(5).uniform(size=600)[t["id_votacao"].str[1:].astype(int)]
    em_bloco = t.assign(voto=np.where(sorte < t["p_sim"], "Sim", "Não"))
    assert m.placar(em_bloco)["cobertura_do_intervalo_de_95"]["valor"] < 0.3


# --- resumo -----------------------------------------------------------------------------


def test_resumo_vai_e_volta_do_json():
    t = sinteticas()
    t["orientacao"] = np.where(t["id_deputado"] < 20, "Sim", "Não")
    r = m.resumo(t)
    assert json.loads(json.dumps(r, allow_nan=False, ensure_ascii=False)) == r
    assert len(r["curva_de_calibracao"]) == 10
    assert r["geral"]["log_loss"]["valor"] == round(r["geral"]["log_loss"]["valor"], 6)
    # toda linha tem orientação: divergir é o mesmo evento visto do outro lado
    assert r["divergencia"]["log_loss"] == r["geral"]["log_loss"]
    json.dumps(m.comparar(t.assign(metodo="b"), t), allow_nan=False)
