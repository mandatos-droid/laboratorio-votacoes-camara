"""Tabelas de exploração: cada votação conta uma vez, no espaço e na matéria certos, sem abrir a prova."""
from __future__ import annotations

import pandas as pd
import pytest

from conftest import JANEIRO_DE_2028, arquivos_do_ano, virar
from lab import canonico, exploracao, lacre


def _reescrever(caminho, mudar):
    tabela = pd.read_csv(caminho, sep=";", dtype=str, encoding="utf-8-sig")
    mudar(tabela).to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


@pytest.fixture()
def pasta(bruto):
    """A base sintética com o Plenário no cadastro de órgãos, a CCJC ligada ao seu id e uma decisão de secretaria."""
    def votacoes(t):
        t.loc[t["id"] == "200-1", "idOrgao"] = "1"
        despacho = t.iloc[[0]].assign(id="100-7", idOrgao="99", siglaOrgao="SECAP(SGM)", descricao="Realizar o encaminhamento do PL 1/2024 à CFT.", aprovacao=None)
        return pd.concat([t, despacho])

    _reescrever(bruto / "votacoes-2024.csv", votacoes)
    _reescrever(bruto / "orgaos.csv", lambda t: pd.concat([t, t.iloc[[0]].assign(uri="x/orgaos/180", sigla="PLEN", nome="Plenário", tipoOrgao="Plenário Virtual")]))
    objeto = {"idVotacao": "200-1", "proposicao_id": "200", "proposicao_siglaTipo": "REQ"}
    intruso = {"idVotacao": "100-3", "proposicao_id": "999", "proposicao_siglaTipo": "PEC"}  # objeto que não é o do prefixo: não vale
    _reescrever(bruto / "votacoesObjetos-2024.csv", lambda t: pd.concat([t, pd.DataFrame([objeto, intruso])]))
    return bruto


def test_cada_votacao_em_um_espaco_uma_materia_e_uma_natureza(pasta):
    t = exploracao.classificar(pasta).set_index("id_votacao")
    assert len(t) == 9 and t.index.is_unique
    assert t.loc["100-1", ["espaco", "tipo", "natureza", "desfecho"]].tolist() == ["Plenário", "PL", "nominal", "aprovada"]
    assert t.loc["100-2", "tipo"] == "PL"  # duas proposições: vale a do prefixo do id
    assert t.loc["200-1", ["espaco", "tipo", "natureza"]].tolist() == ["Comissões permanentes", "REQ", "nominal"]  # tipo pelo objeto
    assert t.loc["100-3", ["tipo", "natureza"]].tolist() == ["sem proposição", "sem voto individual"]
    assert t.loc["100-6", "natureza"] == "sem voto individual"  # placar no texto, mas nenhum voto na fonte
    assert t.loc["100-7", ["espaco", "natureza", "desfecho"]].tolist() == ["Outros órgãos", "registro administrativo", "sem informação"]
    assert t.loc["100-2", ["n_votos", "n_sim", "n_nao"]].tolist() == [4, 1, 2]


def test_agregado_soma_o_total_e_as_medias_saem_das_somas(pasta):
    t = exploracao.classificar(pasta)
    a = exploracao.agregar(t)
    assert a["n_votacoes"].sum() == len(t) and a["n_votos"].sum() == t["n_votos"].sum()
    assert not a.duplicated(exploracao.CHAVE).any()
    linha = a[(a["orgao"] == "PLEN") & (a["tipo"] == "PL") & (a["desfecho"] == "aprovada")].iloc[0]
    assert (linha["n_votacoes"], linha["n_proposicoes"], linha["media_sim"], linha["media_presentes"]) == (1, 1, 2.0, 3.0)
    assert a.loc[a["natureza"] != "nominal", "media_sim"].isna().all()


def test_nao_abre_arquivo_de_2027_em_diante(pasta, monkeypatch):
    for ano in (2027, 2028):
        arquivos_do_ano(pasta, ano)
    pasta = virar(pasta, JANEIRO_DE_2028)
    abertos, original = [], canonico.ler_csv
    monkeypatch.setattr(canonico, "ler_csv", lambda caminho, *a, **k: abertos.append(caminho.name) or original(caminho, *a, **k))
    t = exploracao.classificar(pasta)
    assert abertos and not [n for n in abertos if "2027" in n or "2028" in n]
    assert t["ano"].max() == 2025


def test_recusa_data_lacrada_dentro_de_arquivo_permitido(pasta):
    _reescrever(pasta / "votacoes-2024.csv", lambda t: t.assign(data="2027-01-01"))
    with pytest.raises(ValueError, match="lacrada"):
        exploracao.classificar(pasta)


def test_comando_recusa_captura_de_2027_antes_de_ler(pasta, tmp_path, monkeypatch):
    pasta = virar(pasta, JANEIRO_DE_2028)
    monkeypatch.setattr(exploracao, "classificar", lambda _: pytest.fail("leu a captura"))
    with pytest.raises(lacre.ProvaLacrada, match=f"captura {JANEIRO_DE_2028}"):
        exploracao.principal(str(pasta), str(tmp_path / "saida"))
    assert not (tmp_path / "saida").exists()


def test_partidos_medem_sim_e_acordo_so_no_que_se_compara(bruto):
    base = canonico.construir(bruto)
    r = base["resultados"]
    p = exploracao.partidos_no_plenario(base["votacoes"], base["votos"], base["orientacao_por_partido"], r.loc[r["elegivel"], "id_votacao"])
    assert set(p["ano"]) == {2024, 2025} and p["n_votacoes"].max() == 2  # 100-4 e 100-5 não são elegíveis
    pt = p[p["partido"] == "PT"].iloc[0]
    assert (pt["n_votos"], pt["pct_sim"], pt["n_com_orientacao"]) == (2, 100.0, 2)
    pl = p[p["partido"] == "PL"].iloc[0]
    assert (pl["pct_sim"], pl["n_com_orientacao"], pl["pct_de_acordo"]) == (0.0, 1, 100.0)
    patriota = p[p["partido"] == "PATRIOTA"].iloc[0]  # só obstrução: sem base para percentual
    assert patriota["n_votos"] == 1 and pd.isna(patriota["pct_sim"]) and pd.isna(patriota["pct_de_acordo"])


def test_partidos_recusam_voto_do_periodo_lacrado(bruto):
    base = canonico.construir(bruto)
    votos = base["votos"]
    votos.loc[votos["id_votacao"] == "100-9", "data"] = pd.Timestamp("2027-01-04")
    with pytest.raises(ValueError, match="lacrado"):
        exploracao.partidos_no_plenario(base["votacoes"], votos, base["orientacao_por_partido"], base["resultados"]["id_votacao"])
