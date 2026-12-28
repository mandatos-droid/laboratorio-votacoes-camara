import numpy as np
import pandas as pd
import pytest

from lab import contratos, lacre, tempo, vazamento


def test_cortes_dos_horizontes(tabelas):
    base = tempo.Base(tabelas)
    assert base.visao("100-2", "H1").instante == pd.Timestamp("2024-03-05 00:00:00")
    assert base.visao("100-2", "H2").instante == pd.Timestamp("2024-03-05 11:00:00")
    assert base.visao("100-2", "H3").instante == pd.Timestamp("2024-03-05 11:00:00")
    with pytest.raises(tempo.ErroDeHorizonte):
        base.visao("100-2", "H4")


def test_vespera_nao_ve_nada_do_dia(tabelas):
    v = tempo.Base(tabelas).visao("100-2", "H1")
    assert v.tabela("votos").empty and v.tabela("resultados").empty and v.tabela("orientacoes").empty
    # a apresentação de janeiro já era pública; a abertura do dia, não
    assert list(v.tabela("registros_previos")["tipo"].unique()) == ["apresentacao"]


def test_abertura_ve_a_votacao_anterior_do_dia_e_nunca_a_propria(tabelas):
    v = tempo.Base(tabelas).visao("100-2", "H2")
    assert set(v.tabela("votos")["id_votacao"]) == {"100-1"}
    assert set(v.tabela("resultados")["id_votacao"]) == {"100-1"}
    assert set(v.tabela("orientacoes")["id_votacao"]) == {"100-1"}
    assert "abertura" in set(v.tabela("registros_previos")["tipo"])


def test_primeira_do_dia_nao_ve_nenhuma_votacao(tabelas):
    v = tempo.Base(tabelas).visao("100-1", "H2")
    assert v.tabela("votos").empty and v.tabela("resultados").empty


def test_corte_e_estrito(tabelas):
    base = tempo.Base(tabelas)
    encerramento = pd.Timestamp("2024-03-05 10:30:00")  # 100-1 encerra exatamente aqui
    assert base.ate("resultados", encerramento).empty
    assert len(base.ate("resultados", encerramento + pd.Timedelta(seconds=1))) == 1


def test_orientacao_da_propria_votacao_so_em_h3(tabelas):
    base = tempo.Base(tabelas)
    for horizonte in ("H1", "H2"):
        with pytest.raises(tempo.ErroDeHorizonte):
            base.visao("100-2", horizonte).orientacoes_da_votacao()
        with pytest.raises(tempo.ErroDeHorizonte):
            base.visao("100-2", horizonte).orientacao_por_partido_da_votacao()
    h3 = base.visao("100-2", "H3")
    assert set(h3.orientacoes_da_votacao()["id_votacao"]) == {"100-2"}
    assert set(h3.orientacao_por_partido_da_votacao()["id_votacao"]) == {"100-2"}
    # e nem em H3 a tabela comum entrega resultado ou voto da própria votação
    assert "100-2" not in set(h3.tabela("votos")["id_votacao"])


def test_alvo_so_traz_o_que_a_premissa_da(tabelas):
    alvo = tempo.Base(tabelas).visao("100-2", "H1").alvo
    permitidas = {c.nome for c in contratos.VOTACOES.colunas}
    assert set(alvo) == permitidas
    assert not {"aprovacao", "descricao", "n_sim", "publico_em"} & set(alvo)


def test_intervalos_de_exercicio(tabelas):
    iv = tempo.intervalos_de_exercicio(tabelas["eventos_de_mandato"])
    do3 = iv[iv["id_deputado"] == 3].sort_values("inicio")
    assert list(do3["inicio"]) == [pd.Timestamp("2023-02-01 12:00"), pd.Timestamp("2024-09-01")]
    assert do3["fim"].iloc[0] == pd.Timestamp("2024-06-01") and pd.isna(do3["fim"].iloc[1])
    em = lambda quando: set(tempo.em_exercicio_em(iv, pd.Timestamp(quando)).tolist())
    assert em("2024-03-05 10:00") == {1, 2, 3, 4}
    assert em("2024-07-01") == {1, 2}
    assert em("2024-10-01") == {1, 2, 3}


def test_exercicio_e_partido_so_com_eventos_ja_publicos(tabelas):
    base = tempo.Base(tabelas)
    # o deputado 4 entra em licença às 11h20; às 11h00 (abertura de 100-2) ainda está em exercício
    assert 4 in base.visao("100-2", "H2").em_exercicio()
    # o deputado 2 troca de partido às 10h40: a primeira votação do dia ainda o vê no PSDB
    partido = lambda v: tempo.partido_em(base.visao(v, "H2").tabela("eventos_de_mandato"))[2]
    assert partido("100-1") == "PSDB" and partido("100-2") == "MDB"


def _taxa_de_sim_por_deputado(visao: tempo.Visao) -> pd.Series:
    votos = visao.tabela("votos")
    return votos.assign(sim=votos["escolha"].eq("Sim")).groupby("id_deputado")["sim"].mean()


def _trapaca(visao: tempo.Visao) -> pd.Series:
    """Lê a tabela inteira por trás da visão. É o erro que o teste tem de pegar."""
    votos = visao._base._tabelas["votos"]
    return votos.assign(sim=votos["escolha"].eq("Sim")).groupby("id_deputado")["sim"].mean()


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_registro_futuro_adulterado_nao_muda_variavel_honesta(tabelas, horizonte):
    for id_votacao in tabelas["votacoes"]["id_votacao"]:
        assert vazamento.conferir(tabelas, id_votacao, horizonte, _taxa_de_sim_por_deputado)
        assert vazamento.conferir(tabelas, id_votacao, horizonte, lambda v: v.em_exercicio())
        assert vazamento.conferir(tabelas, id_votacao, horizonte, lambda v: v.tabela("resultados"))


def test_o_teste_de_vazamento_pega_quem_le_o_futuro(tabelas):
    assert not vazamento.conferir(tabelas, "100-1", "H2", _trapaca)


def test_h3_recebe_a_orientacao_verdadeira_da_propria_votacao(tabelas):
    assert vazamento.conferir(tabelas, "100-2", "H3", lambda v: v.orientacao_por_partido_da_votacao())
    limpa = tempo.Base(tabelas).visao("100-2", "H3")
    suja = tempo.Base(vazamento.envenenar(tabelas, limpa.instante, "100-2")).visao("100-2", "H3")
    assert suja.orientacoes_da_votacao()["orientacao"].equals(limpa.orientacoes_da_votacao()["orientacao"])


def test_prova_lacrada_sem_registro_de_abertura(tmp_path):
    with pytest.raises(lacre.ProvaLacrada):
        lacre.carregar_prova(tmp_path, registro=tmp_path / "nao-existe.md")
    registro = tmp_path / "abertura.md"
    registro.write_text("commit do método congelado: `" + "0" * 40 + "`", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada):
        lacre.carregar_prova(tmp_path, registro=registro)
