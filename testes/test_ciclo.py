"""O ciclo de modelagem sobre a base sintética: o que entra no ajuste, a referência e o ganho.

As rodadas daqui são de 2023, dentro da base sintética. Nada toca o período lacrado.
"""
import json
import math
import shutil
import subprocess
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from lab import ciclo, contrato_dos_modelos, medidas, modelos, placar_das_regras, previsao, rodada, tempo
from lab.contrato_dos_modelos import VARIAVEIS, VARIAVEIS_POR_HORIZONTE
from test_regras import historico, orientar

CAPTURA = "2026-12-28"
RODADAS = (
    previsao.Rodada(1, ("2023-06-01", "2023-08-09"), ("2023-08-10", "2023-08-24")),
    previsao.Rodada(2, ("2023-06-01", "2023-08-24"), ("2023-08-25", "2023-09-08")),
)
PARTIDO = {1: "PT", 2: "PSDB", 3: "PL"}
TIPOS = {v.nome: v.tipo for v in VARIAVEIS}


@pytest.fixture(autouse=True)
def _um_nucleo():
    """Em dado pequeno os núcleos só se atrapalham, e muito, se a máquina estiver ocupada."""
    with threadpool_limits(1):
        yield


def com_votacoes(tabelas: dict) -> dict:
    """Cem votações, uma por dia desde 01/06/2023, em que o Governo orienta e os partidos têm lado."""
    g = np.random.default_rng(5)
    for i in range(100):
        quando = pd.Timestamp("2023-06-01 10:00") + pd.Timedelta(days=i)
        orientacao = ("Sim", "Não")[int(g.integers(2))]
        oposto = {"Sim": "Não", "Não": "Sim"}[orientacao]
        votos = [(d, orientacao if g.random() < chance else oposto, PARTIDO[d]) for d, chance in ((1, 0.9), (2, 0.6), (3, 0.2))]
        if i in (75, 90):  # uma votação de cada teste tem um deputado em exercício que não vota
            votos.pop()
        historico(tabelas, f"v-{i:03d}", str(quando), votos)
        orientar(tabelas, f"v-{i:03d}", orientacao)
    return tabelas


def variaveis_de(base: tempo.Base, horizonte: str) -> pd.DataFrame:
    """Tabela na forma do contrato, com valores sorteados: uma linha por deputado em exercício."""
    g = np.random.default_rng(6)
    partes = []
    for id_votacao in rodada.votacoes_do_periodo(base, ("2023-06-01", "2023-12-31")):
        visao = base.visao(id_votacao, horizonte)
        partes.append(pd.DataFrame({"id_votacao": id_votacao, "id_deputado": visao.em_exercicio(), "horizonte": horizonte, "dia": visao.alvo["data"]}))
    t = pd.concat(partes, ignore_index=True)
    for nome in VARIAVEIS_POR_HORIZONTE[horizonte]:
        t[nome] = g.random(len(t)) if TIPOS[nome] == "numero" else pd.Series(g.choice(["a", "b", "ausente"], len(t)), dtype="str")
    return t.sample(frac=1, random_state=0).reset_index(drop=True)  # a ordem de chegada não pode importar


@pytest.fixture()
def repositorio(tmp_path):
    raiz = tmp_path / "repositorio"
    (raiz / "docs/ciclos").mkdir(parents=True)
    (raiz / "docs/ciclos/ciclo-1.md").write_text("registro\n", encoding="utf-8")
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], cwd=raiz, check=True, capture_output=True, text=True).stdout
    git("init", "-q")
    git("add", ".")
    git("commit", "-q", "-m", "registro")
    return SimpleNamespace(raiz=raiz, git=git)


_PRONTO: dict = {}


@pytest.fixture()
def pronto(tabelas, tmp_path_factory):
    """A base com as votações, as regras medidas e as variáveis. Montada uma vez: leva meio minuto. Ninguém a altera."""
    if not _PRONTO:
        base = tempo.Base(com_votacoes(tabelas))
        origem = tmp_path_factory.mktemp("pronto")
        medido = placar_das_regras.medir(base, CAPTURA, rodadas=RODADAS, horizontes=["H1", "H3"], pasta_das_previsoes=origem)
        _PRONTO.update(base=base, tabelas=tabelas, medido=medido, origem=origem, variaveis={h: variaveis_de(base, h) for h in ("H1", "H3")})
    return SimpleNamespace(**_PRONTO)


@pytest.fixture()
def mundo(pronto, tmp_path, repositorio):
    """Base, regras medidas e gravadas, variáveis e registro: tudo o que `rodar` lê, em cópia própria do teste."""
    base, medido, variaveis = pronto.base, pronto.medido, pronto.variaveis
    pasta = shutil.copytree(pronto.origem, tmp_path / "previsoes")
    placar_das_regras.gravar(medido, tmp_path / "regras.json")

    def rodar(**mudancas):
        pedido = dict(rodadas=RODADAS, horizontes=["H1", "H3"], ler_variaveis=lambda captura, h: variaveis[h], pasta_das_previsoes=pasta, medidas_das_regras=tmp_path / "regras.json", raiz=repositorio.raiz)
        return ciclo.rodar(base, CAPTURA, 1, **{**pedido, **mudancas})

    return SimpleNamespace(base=base, tabelas=pronto.tabelas, pasta=pasta, medido=medido, variaveis=variaveis, rodar=rodar, tmp=tmp_path)


def trocar_votos(tabelas: dict, ids: set[str]) -> tempo.Base:
    """A mesma base com Sim e Não trocados nas votações pedidas."""
    votos = tabelas["votos"].copy()
    alvo = votos["id_votacao"].isin(ids)
    assert alvo.any()
    for coluna in ("voto", "escolha"):
        votos.loc[alvo, coluna] = votos.loc[alvo, coluna].replace({"Sim": "Não", "Não": "Sim"})
    return tempo.Base({**tabelas, "votos": votos})


# --- percurso inteiro --------------------------------------------------------------------


def test_percurso_inteiro(mundo):
    saida = mundo.rodar()
    assert set(saida["rodadas"]) == {"rodada-1", "rodada-2"}
    for r in RODADAS:
        for horizonte in ("H1", "H3"):
            bloco = saida["rodadas"][f"rodada-{r.numero}"][horizonte]
            assert bloco["referencia"]["metodo"] == mundo.medido["rodadas"][f"rodada-{r.numero}"][horizonte]["melhor_regra"]
            assert set(bloco["candidatos"]) == {"modelo-regras", "modelo-arvores"}
            regra = rodada.ler(CAPTURA, r.numero, horizonte, "regra-1", mundo.pasta)
            for nome, dele in bloco["candidatos"].items():
                gravada = rodada.ler(CAPTURA, r.numero, horizonte, nome, mundo.pasta)
                # mesmas linhas das regras, inclusive quem não votou Sim nem Não, com os mesmos recortes
                assert list(gravada.columns) == list(rodada.COLUNAS)
                iguais = [c for c in rodada.COLUNAS if c not in ("metodo", "p_sim", "grupo", "regra_que_valeu")]
                chave = ["id_votacao", "id_deputado"]
                pd.testing.assert_frame_equal(gravada[iguais].sort_values(chave).reset_index(drop=True), regra[iguais].sort_values(chave).reset_index(drop=True))
                assert gravada["voto"].isna().any()  # quem não votou também tem previsão
                assert set(gravada["metodo"]) == {nome} and set(gravada["grupo"]) == {""} and set(gravada["regra_que_valeu"]) == {0}
                assert gravada["p_sim"].between(0, 1, inclusive="neither").all()
                # os números do relatório são os das previsões gravadas
                assert dele["medidas"] == medidas.resumo(gravada)
                assert dele["comparacao"]["referencia"] == bloco["referencia"]["metodo"] and dele["veredito"] == dele["comparacao"]["veredito"]
                assert dele["log_loss"] == dele["medidas"]["geral"]["log_loss"]["valor"]
                assert dele["distancia_para_ln2"] == pytest.approx(math.log(2) - dele["log_loss"], abs=2e-6)
    assert set(saida["ganho_do_ciclo"]["por_horizonte"]) == {"H1", "H3"}


def test_o_mesmo_dado_da_o_mesmo_arquivo(mundo):
    a = ciclo.gravar(mundo.rodar(horizontes=["H1"]), mundo.tmp / "a.json").read_bytes()
    embaralhadas = {h: t.sample(frac=1, random_state=9) for h, t in mundo.variaveis.items()}
    b = ciclo.gravar(mundo.rodar(horizontes=["H1"], ler_variaveis=lambda c, h: embaralhadas[h]), mundo.tmp / "b.json").read_bytes()
    assert a == b
    assert a.decode("utf-8") == json.dumps(json.loads(a), ensure_ascii=False, indent=1, sort_keys=True) + "\n"


# --- o que entra no ajuste ---------------------------------------------------------------


def test_treino_e_partido_pelo_dia_do_meio(pronto):
    base = pronto.base
    # 70 dias (01/06 a 09/08): 35 e 35
    metades = ciclo.partir_treino(base, RODADAS[0])
    assert (metades.treino, metades.teste) == (("2023-06-01", "2023-07-05"), ("2023-07-06", "2023-08-09"))
    # 85 dias: o do meio, o 43º, fica na primeira metade
    metades = ciclo.partir_treino(base, RODADAS[1])
    assert (metades.treino, metades.teste) == (("2023-06-01", "2023-07-13"), ("2023-07-14", "2023-08-24"))
    with pytest.raises(ValueError, match="não pode ser partido"):
        ciclo.partir_treino(base, previsao.Rodada(1, ("2023-06-01", "2023-06-01"), RODADAS[0].teste))


def test_o_dia_do_meio_conta_dias_com_votacao_e_nao_divide_o_dia(tabelas):
    # Três dias de votação, com cinco votações no segundo: o calendário e a contagem de
    # votações dariam outro corte.
    for i, quando in enumerate(["2023-06-01 10:00", *[f"2023-06-02 {h}:00" for h in range(10, 15)], "2023-08-30 10:00"]):
        historico(tabelas, f"x-{i}", quando, [(1, "Sim", "PT")])
    metades = ciclo.partir_treino(tempo.Base(tabelas), previsao.Rodada(1, ("2023-01-01", "2023-08-31"), ("2023-09-01", "2023-12-31")))
    assert (metades.treino, metades.teste) == (("2023-01-01", "2023-06-02"), ("2023-08-30", "2023-08-31"))


def test_nenhuma_linha_do_ajuste_entrou_na_contagem_das_regras(mundo, monkeypatch):
    contadas, ajustadas = [], []
    contar, alargar = rodada.contar_grupos, ciclo._alargar
    monkeypatch.setattr(rodada, "contar_grupos", lambda base, ids, *resto: contadas.append(set(ids)) or contar(base, ids, *resto))
    monkeypatch.setattr(ciclo, "_alargar", lambda p: ajustadas.append(set(p["id_votacao"])) or alargar(p))
    ciclo.ajustar_regras(mundo.base, RODADAS[0], "H3")
    assert len(contadas) == len(ajustadas) == 1 and contadas[0] and ajustadas[0]
    assert not contadas[0] & ajustadas[0]
    treino = rodada.votacoes_do_periodo(mundo.base, RODADAS[0].treino)
    assert contadas[0] | ajustadas[0] == set(treino)
    dia = lambda ids: {treino.index(i) for i in ids}
    assert max(dia(contadas[0])) < min(dia(ajustadas[0]))


def entrada_do_ajuste(base, monkeypatch):
    recebido = {}

    class Espiao(modelos.ModeloRegras):
        def ajustar(self, x, y):
            recebido.update(x=x.copy(), y=np.array(y))
            super().ajustar(x, y)

    with monkeypatch.context() as m:
        m.setattr(modelos, "ModeloRegras", Espiao)
        ciclo.ajustar_regras(base, RODADAS[0], "H3")
    return recebido["x"], recebido["y"]


def test_o_proprio_voto_nao_muda_a_probabilidade_que_as_regras_lhe_dao(mundo, monkeypatch):
    x, y = entrada_do_ajuste(mundo.base, monkeypatch)
    # v-069 é a última votação do treino: nenhuma outra a tem no passado
    trocado_x, trocado_y = entrada_do_ajuste(trocar_votos(mundo.tabelas, {"v-069"}), monkeypatch)
    pd.testing.assert_frame_equal(x, trocado_x)
    assert (y != trocado_y).sum() == 3
    assert list(x.columns) == [f"regra-{n}" for n in range(1, 8)] and len(x) == 35 * 3


def test_o_desfecho_da_regressao_e_um_onde_o_voto_e_sim(mundo, monkeypatch):
    _, y = entrada_do_ajuste(mundo.base, monkeypatch)
    ids = rodada.votacoes_do_periodo(mundo.base, ciclo.partir_treino(mundo.base, RODADAS[0]).teste)
    votos = mundo.tabelas["votos"]
    da_metade = votos[votos["id_votacao"].isin(ids) & votos["voto"].isin(previsao.VOTOS_DO_ALVO)].sort_values(["id_votacao", "id_deputado"])
    assert list(y) == list((da_metade["voto"] == "Sim").astype(int))


def test_o_desfecho_do_teste_nao_entra_no_ajuste(mundo):
    r, h = RODADAS[0], "H3"
    outra = trocar_votos(mundo.tabelas, set(rodada.votacoes_do_periodo(mundo.base, r.teste)))
    x = mundo.variaveis[h][list(VARIAVEIS_POR_HORIZONTE[h])]
    antes, depois = (ciclo.ajustar_arvores(b, r, h, mundo.variaveis[h])[0].prever(x) for b in (mundo.base, outra))
    assert np.array_equal(antes, depois)
    antes, depois = (ciclo.ajustar_regras(b, r, h)[0].coeficientes() for b in (mundo.base, outra))
    assert antes == depois
    # e o do treino entra: a comparação acima não é vazia
    do_treino = trocar_votos(mundo.tabelas, set(rodada.votacoes_do_periodo(mundo.base, r.treino)))
    assert not np.array_equal(ciclo.ajustar_arvores(do_treino, r, h, mundo.variaveis[h])[0].prever(x), ciclo.ajustar_arvores(mundo.base, r, h, mundo.variaveis[h])[0].prever(x))
    assert ciclo.ajustar_regras(do_treino, r, h)[0].coeficientes() != antes


def test_arvores_ajustam_so_com_sim_e_nao_do_treino(mundo):
    votos = mundo.tabelas["votos"].copy()
    votos.loc[(votos["id_votacao"] == "v-010") & (votos["id_deputado"] == 1), ["voto", "escolha"]] = ["Obstrução", None]
    _, ajuste = ciclo.ajustar_arvores(tempo.Base({**mundo.tabelas, "votos": votos}), RODADAS[0], "H1", mundo.variaveis["H1"])
    assert (ajuste["votacoes"], ajuste["votos"]) == (70, 70 * 3 - 1)


def test_o_modelo_das_arvores_aprende_o_sim_como_sim(mundo):
    # uma variável entrega o voto: 1 onde é Sim, 0 no resto. A previsão do teste tem de ir
    # para o mesmo lado; com o desfecho invertido no ajuste, iria para o outro.
    t = mundo.variaveis["H1"]
    votos = mundo.tabelas["votos"]
    sim = set(votos.loc[votos["voto"] == "Sim", ["id_votacao", "id_deputado"]].itertuples(index=False, name=None))
    sinal = t.assign(dep_taxa_sim=[float(linha in sim) for linha in zip(t["id_votacao"], t["id_deputado"])])
    mundo.rodar(rodadas=RODADAS[:1], horizontes=["H1"], ler_variaveis=lambda captura, h: sinal)
    previsoes = rodada.ler(CAPTURA, 1, "H1", "modelo-arvores", mundo.pasta)
    p_sim, p_nao = (previsoes.loc[previsoes["voto"] == voto, "p_sim"] for voto in ("Sim", "Não"))
    assert len(p_sim) and len(p_nao)
    assert p_sim.min() > 0.9 and p_nao.max() < 0.1


def test_as_linhas_entram_no_ajuste_sempre_na_mesma_ordem(mundo, monkeypatch):
    # com mais de 200 mil linhas o scikit-learn sorteia parte delas para montar as faixas: a ordem importa
    recebidas = []
    monkeypatch.setattr(modelos.ModeloArvores, "ajustar", lambda self, x, y: recebidas.append((x.reset_index(drop=True), list(y))))
    t = mundo.variaveis["H1"]
    for tabela in (t, t.sample(frac=1, random_state=3)):
        ciclo.ajustar_arvores(mundo.base, RODADAS[0], "H1", tabela)
    pd.testing.assert_frame_equal(recebidas[0][0], recebidas[1][0])
    assert recebidas[0][1] == recebidas[1][1]


def test_o_desfecho_nunca_chega_a_prever(mundo, monkeypatch):
    vistas = {}
    for classe in (modelos.ModeloRegras, modelos.ModeloArvores):
        original = classe.prever
        monkeypatch.setattr(classe, "prever", lambda self, x, original=original: vistas.setdefault(self.nome, []).append(tuple(x.columns)) or original(self, x))
    mundo.rodar(rodadas=RODADAS[:1])
    assert vistas["modelo-arvores"] == [VARIAVEIS_POR_HORIZONTE["H1"], VARIAVEIS_POR_HORIZONTE["H3"]]
    # O modelo-regras combina só as regras do registro do ciclo 1: a regra 8 não é entrada dele.
    assert vistas["modelo-regras"] == [tuple(f"regra-{n}" for n in previsao.REGRAS_POR_HORIZONTE[h] if n in contrato_dos_modelos.REGRAS_DO_MODELO_REGRAS) for h in ("H1", "H3")]
    assert 8 in previsao.REGRAS_POR_HORIZONTE["H3"] and 8 not in contrato_dos_modelos.REGRAS_DO_MODELO_REGRAS


def test_no_teste_valem_as_regras_contadas_no_treino_inteiro(mundo, monkeypatch):
    vistas = []
    original = modelos.ModeloRegras.prever
    monkeypatch.setattr(modelos.ModeloRegras, "prever", lambda self, x: vistas.append(x.copy()) or original(self, x))
    mundo.rodar(rodadas=RODADAS[:1], horizontes=["H3"])
    chave = ["id_votacao", "id_deputado"]
    for regra in vistas[0]:
        gravada = rodada.ler(CAPTURA, 1, "H3", regra, mundo.pasta).sort_values(chave)
        assert np.array_equal(vistas[0][regra].to_numpy(), gravada["p_sim"].to_numpy())


# --- entradas recusadas ------------------------------------------------------------------


def test_variaveis_fora_do_contrato_sao_recusadas(mundo):
    t = mundo.variaveis["H1"]
    ruins = {
        "fora do contrato": t.assign(voto="Sim"),
        "outro horizonte": t.assign(horizonte="H3"),
        "repetida": pd.concat([t, t.iloc[:1]]),
        "sem variáveis": t[t["id_votacao"] != "v-000"],
        "não cobrem exatamente": t[~((t["id_votacao"] == "v-075") & (t["id_deputado"] == 1))],
    }
    for motivo, tabela in ruins.items():
        with pytest.raises(ValueError, match=motivo):
            mundo.rodar(horizontes=["H1"], ler_variaveis=lambda c, h, tabela=tabela: tabela)


def test_regras_com_linhas_diferentes_sao_recusadas(mundo):
    arquivo = rodada.caminho(CAPTURA, 1, "H1", "regra-3", mundo.pasta)
    pd.read_parquet(arquivo).iloc[1:].to_parquet(arquivo, index=False)
    with pytest.raises(ValueError, match="mesmas linhas"):
        mundo.rodar(horizontes=["H1"])


def test_regras_de_outras_votacoes_de_teste_sao_recusadas(mundo):
    # as previsões em disco vão até 24/08 e a rodada pedida, até 23/08: as regras concordam
    # entre si e com o relatório, e só a conferência das votações acusa
    curta = previsao.Rodada(1, RODADAS[0].treino, ("2023-08-10", "2023-08-23"))
    with pytest.raises(ValueError, match="não são das votações de teste"):
        mundo.rodar(rodadas=(curta,), horizontes=["H1"])


# --- referência --------------------------------------------------------------------------


def tabela_de_regra(nome: str, p_do_acerto: float) -> pd.DataFrame:
    voto = ["Sim", "Não"] * 4
    return pd.DataFrame({
        "id_votacao": [f"v{i // 2}" for i in range(8)], "id_deputado": [1, 2] * 4, "horizonte": "H1", "metodo": nome,
        "p_sim": [p_do_acerto if v == "Sim" else 1 - p_do_acerto for v in voto], "grupo": "g", "regra_que_valeu": 1, "voto": voto,
        "dia": pd.to_datetime([f"2023-06-0{1 + i // 2}" for i in range(8)]), "ano": 2023, "partido": "PT", "tipo_proposicao": "PL", "origem_da_orientacao": None, "orientacao": None,
    })  # fmt: skip


def test_a_referencia_e_a_regra_de_menor_log_loss():
    tabelas = {"regra-1": tabela_de_regra("regra-1", 0.6), "regra-2": tabela_de_regra("regra-2", 0.8), "regra-3": tabela_de_regra("regra-3", 0.7)}
    regras = {nome: {"geral": {"log_loss": {"valor": round(-math.log(p), 6)}}} for nome, p in (("regra-1", 0.6), ("regra-2", 0.8), ("regra-3", 0.7))}
    assert ciclo.referencia({"melhor_regra": "regra-2", "regras": regras}, tabelas) == "regra-2"
    for errada in ("regra-1", "regra-3"):
        with pytest.raises(ValueError, match="menor log loss é regra-2"):
            ciclo.referencia({"melhor_regra": errada, "regras": regras}, tabelas)


def test_previsoes_de_outra_execucao_sao_recusadas(mundo):
    arquivo = rodada.caminho(CAPTURA, 1, "H1", "regra-1", mundo.pasta)
    t = pd.read_parquet(arquivo)
    t.assign(p_sim=t["p_sim"] * 0.9).to_parquet(arquivo, index=False)
    with pytest.raises(ValueError, match="rode `make regras`"):
        mundo.rodar(horizontes=["H1"])


# --- ganho do ciclo ----------------------------------------------------------------------


def rodadas_com(vereditos: dict) -> dict:
    """{(rodada, horizonte): (veredito das regras, veredito das árvores)} na forma do relatório."""
    saida: dict = {}
    for (r, h), (a, b) in vereditos.items():
        saida.setdefault(f"rodada-{r}", {})[h] = {"candidatos": {"modelo-regras": {"veredito": a}, "modelo-arvores": {"veredito": b}}}
    return saida


COM, SEM, NAO = medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA, medidas.NAO_VENCE


@pytest.mark.parametrize(
    "vereditos, ganho",
    [
        # o mesmo candidato vence nas três rodadas de um horizonte, com ou sem relevância
        ({(1, "H1"): (NAO, NAO), (2, "H1"): (NAO, NAO), (3, "H1"): (NAO, NAO), (1, "H3"): (NAO, COM), (2, "H3"): (NAO, SEM), (3, "H3"): (NAO, SEM)}, True),
        ({(1, "H1"): (SEM, NAO), (2, "H1"): (SEM, NAO), (3, "H1"): (COM, NAO)}, True),
        # vence em uma rodada só
        ({(1, "H1"): (COM, COM), (2, "H1"): (NAO, NAO), (3, "H1"): (NAO, NAO)}, False),
        # vence nas duas primeiras e não na terceira: era ganho no ciclo 1 e não é mais (protocolo 2.0, seção 3)
        ({(1, "H1"): (COM, COM), (2, "H1"): (COM, COM), (3, "H1"): (NAO, NAO)}, False),
        # vence nas três, mas em horizontes diferentes
        ({(1, "H1"): (COM, NAO), (2, "H1"): (NAO, NAO), (3, "H1"): (COM, NAO), (1, "H2"): (NAO, NAO), (2, "H2"): (COM, NAO), (3, "H2"): (COM, NAO)}, False),
        # um candidato vence em cada rodada
        ({(1, "H1"): (COM, NAO), (2, "H1"): (NAO, COM), (3, "H1"): (COM, COM)}, False),
        # falta uma rodada
        ({(1, "H1"): (COM, COM), (2, "H1"): (COM, COM)}, False),
        ({(1, "H1"): (NAO, NAO), (2, "H1"): (NAO, NAO), (3, "H1"): (NAO, NAO)}, False),
    ],
)
def test_ganho_do_ciclo(vereditos, ganho):
    # docs/ciclos/ciclo-1.md, seção "O que conta como ganho"
    quadro = ciclo.ganho_do_ciclo(rodadas_com(vereditos))
    assert quadro["ganho"] is ganho
    assert any(h["ganho"] for h in quadro["por_horizonte"].values()) is ganho


def test_quadro_do_ganho_diz_quem_venceu():
    quadro = ciclo.ganho_do_ciclo(rodadas_com({(1, "H3"): (NAO, COM), (2, "H3"): (COM, SEM), (3, "H3"): (COM, COM)}))
    assert quadro["por_horizonte"]["H3"] == {
        "ganho": True,
        "vencem_em_todas_as_rodadas": ["modelo-arvores"],
        "vereditos": {"modelo-regras": {"rodada-1": NAO, "rodada-2": COM, "rodada-3": COM}, "modelo-arvores": {"rodada-1": COM, "rodada-2": SEM, "rodada-3": COM}},
    }


# --- registro ----------------------------------------------------------------------------


def test_sem_registro_versionado_o_ciclo_nao_roda(repositorio):
    raiz, git = repositorio.raiz, repositorio.git
    dado = ciclo.conferir_registro(1, raiz)
    assert dado["commit"] == git("rev-parse", "HEAD").strip() and dado["alteracoes_fora_do_commit"] == []
    with pytest.raises(ciclo.CicloRecusado, match="não existe"):
        ciclo.conferir_registro(2, raiz)
    (raiz / "docs/ciclos/ciclo-2.md").write_text("x", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="não está versionado"):
        ciclo.conferir_registro(2, raiz)
    git("add", ".")
    git("commit", "-q", "-m", "dois")
    with pytest.raises(ciclo.CicloRecusado, match="não tem candidatos"):
        ciclo.conferir_registro(2, raiz)
    (raiz / "docs/ciclos/ciclo-1.md").write_text("outro texto\n", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="alterado"):
        ciclo.conferir_registro(1, raiz)


def test_codigo_fora_do_commit_e_anotado(repositorio):
    (repositorio.raiz / "lab").mkdir()
    (repositorio.raiz / "lab/novo.py").write_text("x = 1\n", encoding="utf-8")
    assert ciclo.conferir_registro(1, repositorio.raiz)["alteracoes_fora_do_commit"] == ["lab/"]


def test_rodar_recusa_antes_de_ler_qualquer_coisa(repositorio):
    (repositorio.raiz / "docs/ciclos/ciclo-1.md").unlink()
    with pytest.raises(ciclo.CicloRecusado):
        ciclo.rodar(None, CAPTURA, 1, raiz=repositorio.raiz, medidas_das_regras="nao-existe.json")


def test_regras_de_outra_captura_sao_recusadas(mundo):
    (mundo.tmp / "outra.json").write_text(json.dumps({"captura": "2026-01-01", "rodadas": {}}), encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="captura"):
        mundo.rodar(medidas_das_regras=mundo.tmp / "outra.json")


@pytest.mark.parametrize("onde", ["no disco", "só no histórico", "em outro ramo"])
def test_ciclo_ja_medido_e_recusado_antes_de_ler_dado(repositorio, monkeypatch, onde):
    from lab import __main__ as principal

    raiz, git = repositorio.raiz, repositorio.git
    resultado = raiz / "relatorios/ciclo-1.json"
    resultado.parent.mkdir()
    if onde == "em outro ramo":
        git("checkout", "-q", "-b", "outro")
    resultado.write_text("{}\n", encoding="utf-8")
    if onde != "no disco":
        git("add", ".")
        git("commit", "-q", "-m", "medido")
        if onde == "em outro ramo":
            git("checkout", "-q", "-")
        else:
            git("rm", "-q", "relatorios/ciclo-1.json")
            git("commit", "-q", "-m", "apagado")
        assert not resultado.exists()

    def ler(*_, **__):
        raise AssertionError("leu dado")

    monkeypatch.chdir(raiz)
    monkeypatch.setattr(placar_das_regras, "tabelas_de_desenvolvimento", ler)
    monkeypatch.setattr("sys.argv", ["lab", "ciclo", "1"])
    with pytest.raises(SystemExit, match="o ciclo 1 já foi medido .*é do primeiro experimento e não se refaz"):
        principal.main()
    with pytest.raises(ciclo.CicloRecusado, match="já foi medido"):
        ciclo.rodar(None, CAPTURA, 1, raiz=raiz, medidas_das_regras="nao-existe.json")


def test_com_historico_incompleto_nao_da_para_saber_se_o_ciclo_foi_medido(repositorio, tmp_path):
    (repositorio.raiz / "outro.txt").write_text("x", encoding="utf-8")
    repositorio.git("add", ".")
    repositorio.git("commit", "-q", "-m", "outro")
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{repositorio.raiz}", str(tmp_path / "raso")], check=True, capture_output=True)
    with pytest.raises(ciclo.CicloRecusado, match="não dá para saber.*incompleto"):
        ciclo.conferir_registro(1, tmp_path / "raso")


def test_neste_repositorio_o_ciclo_1_nao_se_refaz():
    with pytest.raises(ciclo.CicloRecusado, match="já foi medido"):
        ciclo.conferir_registro(1)


def test_comando_ciclo_recusa_sem_registro(monkeypatch, tmp_path):
    from lab import __main__ as principal

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["lab", "ciclo", "99"])
    with pytest.raises(SystemExit, match="ciclo 99 recusado"):
        principal.main()
