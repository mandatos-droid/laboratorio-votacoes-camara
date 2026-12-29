"""Os dois candidatos do ciclo 1, em dados sintéticos."""
import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from lab import modelos
from lab.contrato_dos_modelos import VARIAVEIS, VARIAVEIS_POR_HORIZONTE

TIPOS = {v.nome: v.tipo for v in VARIAVEIS}


@pytest.fixture(autouse=True)
def _um_nucleo():
    """Em dado pequeno os núcleos só se atrapalham, e muito, se a máquina estiver ocupada."""
    with threadpool_limits(1):
        yield


def variaveis(n: int = 3000, horizonte: str = "H3", semente: int = 1) -> pd.DataFrame:
    """Variáveis sintéticas com todas as colunas do horizonte e uma parte de cada uma ausente."""
    g = np.random.default_rng(semente)
    colunas = {}
    for nome in VARIAVEIS_POR_HORIZONTE[horizonte]:
        vazia = g.random(n) < 0.1
        if TIPOS[nome] == "numero":
            colunas[nome] = np.where(vazia, np.nan, g.random(n))
        else:
            colunas[nome] = pd.Series(np.where(vazia, "ausente", g.choice(["a", "b", "c", "d"], n)), dtype="str")
    return pd.DataFrame(colunas)


def desfecho(x: pd.DataFrame, semente: int = 2) -> np.ndarray:
    """Depende de uma numérica e de uma categórica cuja ordem alfabética não ajuda."""
    sinal = 2 * (x["dep_taxa_sim"].fillna(0.5) - 0.5) + x["partido"].isin(["a", "c"]) * 2 - 1
    return (np.random.default_rng(semente).random(len(x)) < 1 / (1 + np.exp(-2 * sinal))).astype(int).to_numpy()


def das_regras(n: int = 2000, semente: int = 3) -> tuple[pd.DataFrame, np.ndarray]:
    g = np.random.default_rng(semente)
    boa = g.uniform(0.05, 0.95, n)
    return pd.DataFrame({"regra-1": 0.5, "regra-2": g.uniform(0.3, 0.7, n), "regra-6": boa}), (g.random(n) < boa).astype(int)


def test_parametros_sao_os_do_registro():
    # docs/ciclos/ciclo-1.md, tabela da seção "Candidatos"; a semente e o corte são do contrato
    assert modelos.C_DA_REGRESSAO == 1
    assert (modelos.TAXA_DE_APRENDIZADO, modelos.ARVORES, modelos.FOLHAS, modelos.MINIMO_POR_FOLHA, modelos.PARADA_ANTECIPADA) == (0.1, 200, 31, 50, False)
    assert [c.nome for c in modelos.CANDIDATOS[1]] == ["modelo-regras", "modelo-arvores"]


def test_o_que_chega_ao_scikit_learn_e_o_do_registro():
    x = variaveis(12000)
    arvores = modelos.ModeloArvores()
    arvores.ajustar(x, desfecho(x))
    p = arvores._modelo.get_params()
    assert (p["learning_rate"], p["max_iter"], p["max_leaf_nodes"], p["min_samples_leaf"], p["early_stopping"], p["random_state"]) == (0.1, 200, 31, 50, False, 20261229)
    assert arvores._modelo.n_iter_ == 200  # com mais de 10 mil linhas a parada antecipada seria o padrão
    assert dict(zip(arvores.colunas, p["categorical_features"])) == {c: TIPOS[c] == "categoria" for c in x}

    t, y = das_regras()
    regressao = modelos.ModeloRegras()
    regressao.ajustar(t, y)
    p = regressao._modelo.get_params()
    assert (p["alpha"], p["l1_ratio"], p["fit_intercept"], p["class_weight"]) == (1.0, 0.0, True, None)  # alpha = 1/C


def test_regressao_e_a_do_logit_com_l2_e_c_igual_a_1():
    # No mínimo de soma(perda) + |w|²/2 o gradiente é zero: a conta é refeita aqui, sem o scikit-learn
    t, y = das_regras()
    m = modelos.ModeloRegras()
    m.ajustar(t, y)
    w = m.coeficientes()
    logitos = np.log(t / (1 - t))
    p = 1 / (1 + np.exp(-(logitos @ pd.Series({c: w[c] for c in t}) + w["constante"])))
    for regra in t:
        assert ((p - y) * logitos[regra]).sum() + w[regra] == pytest.approx(0, abs=0.5)
    assert (p - y).sum() == pytest.approx(0, abs=0.5)
    assert np.allclose(m.prever(t), p)
    assert w["regra-6"] == pytest.approx(1, abs=0.2)


@pytest.mark.parametrize("qual", ["regras", "arvores"])
def test_duas_execucoes_dao_as_mesmas_probabilidades(qual):
    def uma(embaralhar_colunas=False):
        x, y = das_regras() if qual == "regras" else (variaveis(), desfecho(variaveis()))
        if embaralhar_colunas:
            x = x[list(x.columns)[::-1]]
        m = modelos.ModeloRegras() if qual == "regras" else modelos.ModeloArvores()
        m.ajustar(x, y)
        return m.prever(x)

    primeira = uma()
    assert np.array_equal(primeira, uma())
    assert np.array_equal(primeira, uma(embaralhar_colunas=True))
    with threadpool_limits(2):
        assert np.array_equal(primeira, uma())  # não depende de quantos núcleos a máquina tem


def test_previsoes_sao_cortadas_nos_limites():
    # voto determinado pela variável: sem o corte a árvore passaria de 1 - 1e-4
    x = variaveis(4000)
    y = (x["partido"] == "a").astype(int).to_numpy()
    m = modelos.ModeloArvores()
    m.ajustar(x, y)
    p = m.prever(x)
    assert p.min() == 1e-4 and p.max() == 1 - 1e-4

    t = pd.DataFrame({"regra-1": np.tile([1e-9, 1 - 1e-9], 500)})
    r = modelos.ModeloRegras()
    r.ajustar(t, np.tile([0, 1], 500))
    assert set(r.prever(t)) == {1e-4, 1 - 1e-4}


def test_categoria_nova_vale_como_ausente():
    x = variaveis()
    m = modelos.ModeloArvores()
    m.ajustar(x, desfecho(x))
    ausente, nova = x.assign(partido="ausente"), x.assign(partido="partido fundado depois")
    assert np.array_equal(m.prever(ausente), m.prever(nova))
    assert not np.array_equal(m.prever(ausente), m.prever(x.assign(partido="a")))


def test_codigo_da_categoria_vem_do_treino_e_nao_do_teste():
    x = variaveis()
    m = modelos.ModeloArvores()
    m.ajustar(x, desfecho(x))
    # no teste só existe "c": se o código fosse refeito, "c" viraria o código de "a"
    so_c = x.assign(partido="c")
    juntas = pd.concat([so_c, x], ignore_index=True)
    assert np.array_equal(m.prever(so_c), m.prever(juntas)[: len(x)])
    assert list(m.categorias["partido"]) == ["a", "b", "c", "d"]


def test_numerica_ausente_e_coluna_toda_ausente_sao_aceitas():
    x = variaveis().assign(autor_alinhamento_ao_governo=np.nan, objeto="ausente")
    m = modelos.ModeloArvores()
    m.ajustar(x, desfecho(x))
    assert np.isfinite(m.prever(x.assign(dep_taxa_sim=np.nan))).all()


def test_coluna_estranha_e_recusada():
    x = variaveis(200)
    y = desfecho(x)
    for coluna in ("voto", "sim", "id_votacao", "dia"):
        with pytest.raises(ValueError, match="só recebe"):
            modelos.ModeloArvores().ajustar(x.assign(**{coluna: 1}), y)
        with pytest.raises(ValueError, match="só recebe"):
            modelos.ModeloRegras().ajustar(das_regras(200)[0].assign(**{coluna: 0.5}), y)
    m = modelos.ModeloArvores()
    with pytest.raises(RuntimeError):
        m.prever(x)
    m.ajustar(x, y)
    for errada in (x.assign(voto=1), x.drop(columns="partido")):
        with pytest.raises(ValueError, match="colunas diferentes"):
            m.prever(errada)


def test_probabilidade_de_regra_fora_do_intervalo_e_recusada():
    t, y = das_regras()
    for ruim in (0.0, 1.0, np.nan):
        with pytest.raises(ValueError, match="entre 0 e 1"):
            modelos.ModeloRegras().ajustar(t.assign(**{"regra-2": ruim}), y)


def test_regressao_que_nao_converge_para_o_programa(monkeypatch):
    monkeypatch.setattr(modelos, "MAXIMO_DE_PASSOS", 1)
    with pytest.raises(RuntimeError, match="não convergiu"):
        modelos.ModeloRegras().ajustar(*das_regras())
