"""Conferências sobre a base real. Só rodam depois de `make base`."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab import contratos, qualidade, tempo, vazamento

from conftest import pasta_real


def test_tabelas_reais_seguem_o_contrato(real):
    for contrato in contratos.TABELAS:
        tabela = real[contrato.nome]
        assert list(tabela.columns) == contrato.nomes(), contrato.nome
        assert not tabela.duplicated(list(contrato.chave)).any(), contrato.nome
        if "publico_em" in tabela:
            assert tabela["publico_em"].notna().all(), contrato.nome


def test_desenvolvimento_nao_contem_nada_do_periodo_lacrado(real):
    limite = pd.Timestamp(contratos.LACRE_INICIO)
    for contrato in contratos.TABELAS:
        assert (real[contrato.nome][contrato.lado_do_lacre] < limite).all(), contrato.nome


def test_prova_fica_em_pasta_separada_e_comeca_no_lacre():
    pasta = pasta_real()
    if pasta is None:
        pytest.skip("base real ausente")
    datas = pd.read_parquet(pasta / "prova" / "votacoes.parquet", columns=["data"])["data"]
    assert datas.min() >= pd.Timestamp(contratos.LACRE_INICIO)


def test_nada_da_propria_votacao_e_publico_antes_da_abertura(real):
    abertura = real["votacoes"].set_index("id_votacao")["aberta_em"]
    for nome in ("resultados", "votos", "orientacoes", "orientacao_por_partido"):
        tabela = real[nome]
        assert (tabela["publico_em"] >= tabela["id_votacao"].map(abertura)).all(), nome


def test_corte_da_vespera_nunca_passa_da_abertura(real):
    v = real["votacoes"]
    assert (v["data"] <= v["aberta_em"]).all()
    assert (v["aberta_em"].dt.normalize() - v["data"]).dt.days.between(0, 1).all()


def test_todo_voto_pertence_a_uma_votacao_e_tem_valor_conhecido(real):
    assert real["votos"]["id_votacao"].isin(real["votacoes"]["id_votacao"]).all()
    assert set(real["votos"]["voto"]) <= {"Sim", "Não", "Abstenção", "Obstrução", "Artigo 17", "(vazio)"}
    assert set(real["orientacoes"]["orientacao"].dropna()) <= {"Sim", "Não", "Obstrução", "Liberado"}


def test_base_reconcilia_com_a_fonte(real):
    """Parada 1 do protocolo."""
    medidas = qualidade.estrutural(real, real["eventos_de_mandato"])
    assert not medidas["reconciliacao"]["parada"]
    assert medidas["universo"]["passa"]
    assert not medidas["orientacoes"]["bancadas_desconhecidas"]


def test_visao_real_nunca_entrega_linha_do_corte_em_diante(real):
    base = tempo.Base(real)
    amostra = real["votacoes"].sample(40, random_state=7)["id_votacao"]
    for id_votacao in amostra:
        for horizonte in tempo.HORIZONTES:
            visao = base.visao(id_votacao, horizonte)
            for nome in contratos.COM_DATA_PUBLICA:
                tabela = visao.tabela(nome)
                assert tabela.empty or tabela["publico_em"].max() < visao.instante, (id_votacao, horizonte, nome)
            assert id_votacao not in set(visao.tabela("votos")["id_votacao"].tail(2000))


def test_futuro_adulterado_nao_muda_variaveis_na_base_real(real):
    def taxa_de_sim(visao):
        votos = visao.tabela("votos")
        return votos.assign(sim=votos["escolha"].eq("Sim")).groupby("id_deputado")["sim"].mean()

    for id_votacao in real["votacoes"].sample(4, random_state=11)["id_votacao"]:
        for horizonte in tempo.HORIZONTES:
            assert vazamento.conferir(real, id_votacao, horizonte, taxa_de_sim)
            assert vazamento.conferir(real, id_votacao, horizonte, lambda v: v.em_exercicio())


def test_so_a_auditoria_estrutural_le_a_prova_antes_da_abertura():
    """Nenhum módulo fora da coleta, do canônico e da auditoria toca na pasta da prova."""
    permitidos = {"lacre.py", "__main__.py"}
    for arquivo in Path("lab").glob("*.py"):
        texto = arquivo.read_text(encoding="utf-8")
        if arquivo.name not in permitidos:
            assert "_prova_para_auditoria_estrutural" not in texto, arquivo
            assert not re.search(r"/\s*[\"']prova[\"']", texto), arquivo


def test_manifesto_bate_com_os_arquivos_baixados():
    pasta = pasta_real()
    if pasta is None:
        pytest.skip("base real ausente")
    from lab import coleta

    captura = pasta.name
    manifesto = Path("manifestos") / f"captura-{captura}.json"
    registrado = json.loads(manifesto.read_text(encoding="utf-8"))
    assert len(registrado["arquivos"]) == 59
    relatorio = json.loads(Path("relatorios/base.json").read_text(encoding="utf-8"))
    if not relatorio["arquivos_que_mudaram_na_fonte"]:
        assert coleta.comparar_com_manifesto(manifesto, Path("dados/bruto") / captura) == []
