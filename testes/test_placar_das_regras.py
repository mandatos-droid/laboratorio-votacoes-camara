import json

import numpy as np
import pandas as pd
import pytest

from lab import medidas, placar_das_regras, previsao, tempo
from test_regras import concordar

RODADA = previsao.Rodada(9, ("2023-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31"))


def test_mede_cada_regra_do_horizonte_e_aponta_a_melhor(tabelas, tmp_path):
    saida = placar_das_regras.medir(tempo.Base(tabelas), "2026-12-28", rodadas=[RODADA], horizontes=["H1", "H3"], pasta_das_previsoes=tmp_path / "previsoes")
    h1, h3 = saida["rodadas"]["rodada-9"]["H1"], saida["rodadas"]["rodada-9"]["H3"]
    assert set(h1["regras"]) == {"regra-1", "regra-2", "regra-3", "regra-7"}
    assert set(h3["regras"]) == {f"regra-{n}" for n in range(1, 9)}
    for horizonte in (h1, h3):
        melhor = horizonte["melhor_regra"]
        assert melhor in horizonte["regras"] and "contra_a_melhor" not in horizonte["regras"][melhor]
        assert all("contra_a_melhor" in medidas for metodo, medidas in horizonte["regras"].items() if metodo != melhor)
        assert all(sum(medidas["quem_respondeu"].values()) > 0 for medidas in horizonte["regras"].values())
    assert sorted(p.name for p in (tmp_path / "previsoes" / "2026-12-28" / "rodada-9" / "H3").iterdir()) == [f"regra-{n}.parquet" for n in range(1, 9)]
    destino = placar_das_regras.gravar(saida, tmp_path / "regras.json")
    assert json.loads(destino.read_text(encoding="utf-8")) == json.loads(json.dumps(saida))


def test_a_melhor_regra_e_a_de_menor_log_loss(tabelas, tmp_path):
    # sem afinidade a regra 8 seria a 6 repetida, e haveria empate: aqui ela responde pelo deputado 1
    concordar(tabelas, "a", "PL", 25, 25, deputado=1)
    t = tabelas["orientacoes"]
    t.loc[t["id_votacao"] == "100-9", "orientacao"] = "Sim"
    saida = placar_das_regras.medir(tempo.Base(tabelas), "2026-12-28", rodadas=[RODADA], horizontes=["H3"], pasta_das_previsoes=tmp_path)
    # o log loss refeito aqui, a partir das previsões gravadas
    perdas = {}
    for arquivo in (tmp_path / "2026-12-28" / "rodada-9" / "H3").iterdir():
        t = pd.read_parquet(arquivo)
        t = t[t["voto"].isin(["Sim", "Não"])]
        perdas[arquivo.stem] = float(-np.log(np.where(t["voto"] == "Sim", t["p_sim"], 1 - t["p_sim"])).mean())
    ordem = sorted(perdas, key=perdas.get)
    assert perdas[ordem[0]] < perdas[ordem[1]]  # há uma melhor, sem empate
    assert saida["rodadas"]["rodada-9"]["H3"]["melhor_regra"] == ordem[0]


def test_os_dias_sao_reamostrados_com_a_semente_fixada():
    dias = 60
    valores = np.sqrt(np.arange(1.0, dias + 1))  # um voto por dia, todos diferentes
    sorteio = np.random.default_rng(20261228).multinomial(dias, np.full(dias, 1 / dias), size=2000)
    esperado = np.percentile(sorteio @ valores / dias, [2.5, 97.5])
    obtido = medidas.intervalos_por_dia({"v": valores}, np.arange(dias))["v"]
    assert obtido == pytest.approx(tuple(esperado), rel=0, abs=1e-10)


def test_o_mesmo_dado_da_o_mesmo_arquivo(tabelas, tmp_path):
    def uma(nome):
        saida = placar_das_regras.medir(tempo.Base(tabelas), "2026-12-28", rodadas=[RODADA], horizontes=["H3"], pasta_das_previsoes=None)
        return placar_das_regras.gravar(saida, tmp_path / nome).read_bytes()

    assert uma("a.json") == uma("b.json")
