import json

from lab import placar_das_regras, previsao, tempo

RODADA = previsao.Rodada(9, ("2023-01-01", "2024-12-31"), ("2025-01-01", "2025-12-31"))


def test_mede_cada_regra_do_horizonte_e_aponta_a_melhor(tabelas, tmp_path):
    saida = placar_das_regras.medir(tempo.Base(tabelas), "2026-12-28", rodadas=[RODADA], horizontes=["H1", "H3"], pasta_das_previsoes=tmp_path / "previsoes")
    h1, h3 = saida["rodadas"]["rodada-9"]["H1"], saida["rodadas"]["rodada-9"]["H3"]
    assert set(h1["regras"]) == {"regra-1", "regra-2", "regra-3"}
    assert set(h3["regras"]) == {f"regra-{n}" for n in range(1, 7)}
    for horizonte in (h1, h3):
        melhor = horizonte["melhor_regra"]
        assert melhor in horizonte["regras"] and "contra_a_melhor" not in horizonte["regras"][melhor]
        assert all("contra_a_melhor" in medidas for metodo, medidas in horizonte["regras"].items() if metodo != melhor)
        assert all(sum(medidas["quem_respondeu"].values()) > 0 for medidas in horizonte["regras"].values())
    assert sorted(p.name for p in (tmp_path / "previsoes" / "2026-12-28" / "rodada-9" / "H3").iterdir()) == [f"regra-{n}.parquet" for n in range(1, 7)]
    destino = placar_das_regras.gravar(saida, tmp_path / "regras.json")
    assert json.loads(destino.read_text(encoding="utf-8")) == json.loads(json.dumps(saida))


def test_o_mesmo_dado_da_o_mesmo_arquivo(tabelas, tmp_path):
    def uma(nome):
        saida = placar_das_regras.medir(tempo.Base(tabelas), "2026-12-28", rodadas=[RODADA], horizontes=["H3"], pasta_das_previsoes=None)
        return placar_das_regras.gravar(saida, tmp_path / nome).read_bytes()

    assert uma("a.json") == uma("b.json")
