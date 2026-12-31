"""O alvo de participação sobre a base sintética: grupos, contagem, descida, vazamento, medida e comando.

O mundo daqui tem duas votações por dia, para haver "última do dia", e deputados que não registram
Sim ou Não de todo jeito possível. `test_laboratorio.py` usa o mesmo mundo. Nada lê dado real.
"""
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from lab import canonico, ciclo, lacre, medidas, participacao, placar_das_regras, previsao, rodada, tempo, variaveis, vazamento
from lab.contrato_do_laboratorio import DESCIDA_DA_PARTICIPACAO, MEDIDAS_DA_PARTICIPACAO, REGRAS_DE_PARTICIPACAO_POR_HORIZONTE
from test_regras import historico, orientar
from test_variaveis import vale_para

CAPTURA = "2026-12-28"
RODADAS = (
    previsao.Rodada(1, ("2023-06-01", "2023-06-30"), ("2023-07-01", "2023-07-06")),
    previsao.Rodada(2, ("2023-06-01", "2023-07-06"), ("2023-07-07", "2023-07-12")),
    previsao.Rodada(3, ("2023-06-01", "2023-07-12"), ("2023-07-13", "2023-07-19")),
)
LINHA = ["id_votacao", "id_deputado"]
PARTIDO = {1: "PT", 2: "PSDB", 3: "PL"}
FORA = ("Abstenção", "Obstrução", "Artigo 17", None)  # None: sem linha de voto


# ---------------------------------------------------------------------------------------
# O mundo
# ---------------------------------------------------------------------------------------


def com_votacoes(tabelas: dict) -> dict:
    """Noventa e oito votações, duas por dia desde 01/06/2023. Cada deputado registra com uma frequência; o PL some quando obstrui."""
    g = np.random.default_rng(11)
    for i in range(98):
        id_votacao, quando = f"p-{i:03d}", pd.Timestamp("2023-06-01 10:00") + pd.Timedelta(days=i // 2, hours=4 * (i % 2))
        do_governo = ("Sim", "Não")[int(g.integers(2))]
        do_pl = ("Obstrução", "Não", "Liberado")[int(g.integers(3))]
        votos = []
        for d, chance in ((1, 0.95), (2, 0.6), (3, 0.05 if do_pl == "Obstrução" else 0.85)):
            voto = ("Sim", "Não")[int(g.integers(2))] if g.random() < chance else FORA[int(g.integers(4))]
            if voto is not None:
                votos.append((d, voto, PARTIDO[d]))
        historico(tabelas, id_votacao, str(quando), votos)
        orientar(tabelas, id_votacao, do_governo)
        vale_para(tabelas, id_votacao, "PT", do_governo)
        vale_para(tabelas, id_votacao, "PL", do_pl)
    return tabelas


_PRONTA: dict = {}


@pytest.fixture()
def pronta(tabelas, tmp_path_factory):
    """Montado uma vez: tabelas, variáveis, regras do voto e regras P, abaixo de uma pasta. Ninguém altera."""
    if not _PRONTA:
        com_votacoes(tabelas)
        raiz = tmp_path_factory.mktemp("participacao")
        canonico.gravar(tabelas, raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
        base = tempo.Base(placar_das_regras.tabelas_de_desenvolvimento(CAPTURA, raiz / "dados/canonico"))
        placar_das_regras.gravar(placar_das_regras.medir(base, CAPTURA, RODADAS, pasta_das_previsoes=raiz / "dados/previsoes"), raiz / previsao.ARQUIVO_DAS_MEDIDAS)
        das_variaveis = {h: variaveis.construir(base, h) for h in tempo.HORIZONTES}
        for tabela in das_variaveis.values():
            variaveis.gravar(tabela, CAPTURA, raiz / "dados/variaveis")
        medido = participacao.medir(CAPTURA, raiz, RODADAS)
        placar_das_regras.gravar(medido, raiz / MEDIDAS_DA_PARTICIPACAO)
        _PRONTA.update(raiz=raiz, tabelas=tabelas, base=base, variaveis=das_variaveis, medido=medido)
    return SimpleNamespace(**_PRONTA)


def do_voto(pronta, r, h) -> pd.DataFrame:
    return rodada.ler(CAPTURA, r.numero, h, "regra-1", pronta.raiz / "dados/previsoes")


def gravada(pronta, r, h, n) -> pd.DataFrame:
    return pd.read_parquet(pronta.raiz / f"dados/previsoes/{CAPTURA}/participacao/rodada-{r}/{h}/regra-p{n}.parquet")


def sem_registro_em(tabelas: dict, ids: set[str]) -> tempo.Base:
    """A mesma base em que, nas votações pedidas, quem registrou não registra, e quem estava na lista sem registrar registra."""
    votos = tabelas["votos"].copy()
    alvo = votos["id_votacao"].isin(ids)
    registrou = votos["voto"].isin(["Sim", "Não"])
    assert (alvo & registrou).any() and (alvo & ~registrou).any()
    for coluna in ("voto", "escolha"):
        votos.loc[alvo & registrou, coluna] = "Abstenção" if coluna == "voto" else None
        votos.loc[alvo & ~registrou, coluna] = "Sim"
    return tempo.Base({**tabelas, "votos": votos})


# ---------------------------------------------------------------------------------------
# Grupos
# ---------------------------------------------------------------------------------------


def linhas(historico_=0.5, ultima="Sim", orientacao="Sim") -> pd.DataFrame:
    """Uma linha por valor da lista; o que não é lista se repete."""
    quantas = max(len(v) for v in (historico_, ultima, orientacao) if isinstance(v, list))
    return pd.DataFrame({"dep_participacao": historico_, "dep_ultimo_voto_no_dia": ultima, "orientacao_do_partido": orientacao}, index=range(quantas))


def test_p1_e_um_grupo_so():
    assert set(participacao.grupos(linhas([0.0, 1.0, np.nan]), "H1")[1]) == {"todos"}


def test_p2_tem_dez_faixas_e_a_ultima_inclui_o_1():
    valores = [0.0, 0.0999, 0.1, 0.3, 0.6, 0.7, 0.8999, 0.9, 1.0, np.nan]
    esperado = ["0,0 a 0,1", "0,0 a 0,1", "0,1 a 0,2", "0,3 a 0,4", "0,6 a 0,7", "0,7 a 0,8", "0,8 a 0,9", "0,9 a 1,0", "0,9 a 1,0"]
    assert participacao.grupos(linhas(valores), "H1")[2].tolist() == [*(f"participação {f}" for f in esperado), None]
    # todo limite de faixa, escrito como fração de votações, cai na faixa de cima
    for n in range(10):
        for total in (20, 30, 70, 990, 2310):
            assert participacao.grupos(linhas([n * total // 10 / total]), "H1")[2].tolist() == [f"participação 0,{n} a {(n + 1) / 10:.1f}".replace(".", ",")]
    assert participacao.grupos(linhas(list(np.linspace(0, 1, 101))), "H1")[2].nunique() == 10


def test_p3_cruza_a_ultima_do_dia_com_cinco_faixas():
    ultima = ["Sim", "Não", "outro", "sem_voto", "nenhuma"]
    assert participacao.grupos(linhas(0.5, ultima), "H2")[3].tolist() == [*["registrou | participação 0,4 a 0,6"] * 2, *["nao_registrou | participação 0,4 a 0,6"] * 2, None]
    valores = [0.0, 0.1999, 0.2, 0.8, 1.0, np.nan]
    faixas = [g.split(" | ")[1] for g in participacao.grupos(linhas(valores), "H2")[3]]
    assert faixas == ["participação 0,0 a 0,2", "participação 0,0 a 0,2", "participação 0,2 a 0,4", "participação 0,8 a 1,0", "participação 0,8 a 1,0", "sem_historico"]
    todas = pd.concat([linhas([*np.linspace(0, 1, 21), np.nan], u) for u in ultima], ignore_index=True)
    assert participacao.grupos(todas, "H2")[3].nunique() == 12


def test_p4_cruza_a_orientacao_com_a_ultima_do_dia():
    orientacoes = {"Sim": "sim_ou_nao", "Não": "sim_ou_nao", "Obstrução": "obstrucao", "Liberado": "liberado", "nenhuma": "nenhuma"}
    assert participacao.grupos(linhas(np.nan, "nenhuma", list(orientacoes)), "H3")[4].tolist() == [f"{o} | primeira_do_dia" for o in orientacoes.values()]
    ultima = ["Sim", "Não", "outro", "sem_voto", "nenhuma"]
    assert participacao.grupos(linhas(0.5, ultima, "Obstrução"), "H3")[4].tolist() == [f"obstrucao | {u}" for u in ("registrou", "registrou", "nao_registrou", "nao_registrou", "primeira_do_dia")]
    todas = pd.concat([linhas(0.5, u, list(orientacoes)) for u in ultima], ignore_index=True)
    assert participacao.grupos(todas, "H3")[4].nunique() == 12 and participacao.grupos(todas, "H3")[4].notna().all()


def test_p5_cruza_os_tres_sinais():
    um = lambda *a: participacao.grupos(linhas(*a), "H3")[5].tolist()
    assert um([0.5, 0.2, 1.0, np.nan], "outro", "Obstrução") == [f"obstrucao | nao_registrou | {f}" for f in ("participação 0,4 a 0,6", "participação 0,2 a 0,4", "participação 0,8 a 1,0", "sem_historico")]
    assert um(0.5, ["Sim", "nenhuma"], "Não") == ["sim_ou_nao | registrou | participação 0,4 a 0,6", "sim_ou_nao | primeira_do_dia | participação 0,4 a 0,6"]
    todas = pd.concat([linhas([*np.linspace(0, 1, 21), np.nan], u, o) for u in participacao.ULTIMA_DO_DIA for o in participacao.ORIENTACAO], ignore_index=True)
    dos_grupos = participacao.grupos(todas, "H3")
    assert dos_grupos[5].nunique() == 4 * 3 * 6 == 72 and dos_grupos[5].notna().all()


def test_cada_horizonte_tem_as_suas_regras():
    for h, numeros in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE.items():
        assert tuple(participacao.grupos(linhas([0.5]), h).columns) == numeros


@pytest.mark.parametrize("tabela, erro", [(linhas([1.2]), "fora de 0 a 1"), (linhas([-0.1]), "fora de 0 a 1"), (linhas(0.5, ["Abstenção"]), "Abstenção"), (linhas(0.5, "Sim", ["ausente"]), "ausente")])
def test_valor_fora_do_contrato_e_erro(tabela, erro):
    with pytest.raises(ValueError, match=erro):
        participacao.grupos(tabela, "H3")


# ---------------------------------------------------------------------------------------
# Contagem e descida
# ---------------------------------------------------------------------------------------


def test_o_desfecho_e_registrar_sim_ou_nao():
    voto = pd.Series(["Sim", "Não", "Abstenção", "Obstrução", "Artigo 17", None, np.nan], dtype="str")
    assert participacao.registrou(voto).tolist() == [1, 1, 0, 0, 0, 0, 0]


def test_a_probabilidade_do_grupo_soma_um_e_um():
    dos_grupos = pd.DataFrame({1: ["todos"] * 6, 2: ["a", "a", "a", "b", None, None]}, dtype=object)
    contagem = participacao.contar(dos_grupos, np.array([1, 1, 0, 0, 1, 1]))
    assert contagem["p_sim"].to_dict() == {(1, "todos"): 5 / 8, (2, "a"): 3 / 5, (2, "b"): 1 / 3}
    assert contagem.loc[(2, "a"), ["sim", "nao"]].tolist() == [2, 1]


def mundo_de_mentira(monkeypatch, treino: pd.DataFrame, registrou: list[int], teste: pd.DataFrame, h="H3"):
    """`prever` com linhas escritas à mão no lugar das da base."""
    com_chave = lambda t, v: t.assign(id_votacao=v, id_deputado=range(len(t)))
    monkeypatch.setattr(participacao, "linhas_do_periodo", lambda base, tabela, periodo, h_: com_chave(treino, "a") if periodo == RODADAS[0].treino else com_chave(teste, "b"))
    pedidas = []
    monkeypatch.setattr(participacao, "votos_das_linhas", lambda base, t: pedidas.append(set(t["id_votacao"])) or pd.Series(["Sim" if x else None for x in registrou], dtype="str"))
    respostas = participacao.prever(None, None, RODADAS[0], h)[1]
    assert pedidas == [{"a"}]  # nenhum desfecho de teste é lido
    return {n: respostas[f"regra-p{n}"] for n in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[h]}


def test_a_descida_vai_de_regra_em_regra(monkeypatch):
    treino = linhas([0.5, 0.5, 0.95, np.nan], ["Sim", "sem_voto", "Sim", "nenhuma"], ["Sim", "Sim", "Sim", "Obstrução"])
    teste = linhas(
        [0.5, 0.45, np.nan, 0.5, 0.95, 0.95, np.nan],
        ["Sim", "Sim", "nenhuma", "Não", "outro", "nenhuma", "sem_voto"],
        ["Não", "Liberado", "Obstrução", "Liberado", "Liberado", "Liberado", "Liberado"],
    )
    p = mundo_de_mentira(monkeypatch, treino, [1, 0, 1, 1], teste)
    assert p[1]["p_registra"].tolist() == [4 / 6] * 7
    # sem histórico, e faixa que o treino não viu, valem a P1
    assert p[2]["regra_que_valeu"].tolist() == [2, 1, 1, 2, 2, 2, 1]
    # primeira do dia vale a P2; grupo que o treino não viu, também, e de lá até a P1 se for o caso
    assert p[3]["regra_que_valeu"].tolist() == [3, 3, 1, 3, 2, 2, 1]
    # a P4 sempre tem sinal: só desce por grupo que o treino não viu
    assert p[4]["regra_que_valeu"].tolist() == [4, 3, 4, 3, 2, 2, 1]
    assert p[4]["p_registra"].tolist() == [3 / 4, 2 / 3, 2 / 3, 2 / 3, 2 / 3, 2 / 3, 4 / 6]
    assert p[4]["grupo"].tolist() == ["sim_ou_nao | registrou", "registrou | participação 0,4 a 0,6", "obstrucao | primeira_do_dia", "registrou | participação 0,4 a 0,6", *["participação 0,9 a 1,0"] * 2, "todos"]
    # a P5 desce para a P4 onde o treino não viu os três sinais juntos, e daí em diante
    assert p[5]["regra_que_valeu"].tolist() == [5, 3, 5, 3, 2, 2, 1]
    assert DESCIDA_DA_PARTICIPACAO == {1: None, 2: 1, 3: 2, 4: 3, 5: 4}


def test_a_p5_desce_para_a_p4(monkeypatch):
    p = mundo_de_mentira(monkeypatch, linhas([0.5, 0.5]), [1, 0], linhas([0.5, 0.9]))
    assert p[5]["regra_que_valeu"].tolist() == [5, 4] and p[5]["p_registra"].tolist() == [0.5, 0.5]
    assert p[5]["grupo"].tolist() == ["sim_ou_nao | registrou | participação 0,4 a 0,6", "sim_ou_nao | registrou"]


def test_treino_e_teste_nao_se_misturam(pronta):
    # nem inteiros nem por um dia só em comum
    for periodo in (RODADAS[0].treino, ("2023-06-30", "2023-07-06")):
        with pytest.raises(ValueError, match="antes do primeiro dia"):
            participacao.prever(pronta.base, pronta.variaveis["H1"], previsao.Rodada(1, RODADAS[0].treino, periodo), "H1")


# ---------------------------------------------------------------------------------------
# Linhas, desfecho e vazamento
# ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("h", tempo.HORIZONTES)
def test_as_linhas_sao_as_do_voto_e_o_treino_conta_todo_mundo(pronta, h):
    for r in RODADAS:
        referencia = do_voto(pronta, r, h).sort_values(LINHA).reset_index(drop=True)
        assert set(referencia["voto"].fillna("vazio")) >= {"Sim", "Não", "vazio"}
        for n in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[h]:
            t = gravada(pronta, r.numero, h, n)
            assert list(t.columns) == ["p_registra" if c == "p_sim" else c for c in rodada.COLUNAS]
            iguais = [c for c in rodada.COLUNAS if c not in ("metodo", "p_sim", "grupo", "regra_que_valeu")]
            pd.testing.assert_frame_equal(t[iguais], referencia[iguais])
            assert set(t["metodo"]) == {f"regra-p{n}"}
        # a P1, contada aqui à mão: três deputados em cada votação de treino, com ou sem voto
        ids = rodada.votacoes_do_periodo(pronta.base, r.treino)
        votos = pronta.tabelas["votos"]
        registros = int((votos["id_votacao"].isin(ids) & votos["voto"].isin(["Sim", "Não"])).sum())
        assert set(gravada(pronta, r.numero, h, 1)["p_registra"]) == {(registros + 1) / (3 * len(ids) + 2)}


@pytest.mark.parametrize("numero", [4, 5])
def test_as_regras_p4_e_p5_refeitas_a_mao(pronta, numero):
    r, t = RODADAS[1], pronta.variaveis["H3"]
    votos = pronta.tabelas["votos"].set_index(LINHA)["voto"]
    chave = t.assign(o=t["orientacao_do_partido"].map(lambda v: "x" if v in ("Sim", "Não") else v), u=t["dep_ultimo_voto_no_dia"].map(lambda v: {"nenhuma": "p", "Sim": "r", "Não": "r"}.get(v, "n")))
    if numero == 5:
        chave["u"] += [" sem" if np.isnan(p) else f" {min(int(5 * p + 1e-9), 4)}" for p in t["dep_participacao"]]
    chave["y"] = [int(votos.get((v, d)) in ("Sim", "Não")) for v, d in zip(t["id_votacao"], t["id_deputado"])]
    treino = chave[chave["dia"].between(*map(pd.Timestamp, r.treino))]
    esperado = {g: (y.sum() + 1) / (len(y) + 2) for g, y in treino.groupby(["o", "u"])["y"]}
    dela, p4 = (gravada(pronta, 2, "H3", n).merge(chave[[*LINHA, "o", "u"]], on=LINHA) for n in (numero, 4))
    vistos = [g in esperado for g in zip(dela["o"], dela["u"])]
    assert dela["regra_que_valeu"].tolist() == [numero if v else 4 for v in vistos] and len(set(dela["p_registra"])) > 4
    assert dela["p_registra"].tolist() == [esperado.get(g, da_p4) for g, da_p4 in zip(zip(dela["o"], dela["u"]), p4["p_registra"])]


@pytest.mark.parametrize("h", tempo.HORIZONTES)
def test_o_voto_do_teste_nao_muda_previsao_nenhuma(pronta, h):
    r = RODADAS[0]
    ids = set(rodada.votacoes_do_periodo(pronta.base, r.teste))
    outra = sem_registro_em(pronta.tabelas, ids)
    antes, depois = (participacao.prever(b, pronta.variaveis[h], r, h)[1] for b in (pronta.base, outra))
    for nome in antes:
        pd.testing.assert_frame_equal(antes[nome], depois[nome], check_exact=True)
    # e o teste tem o que pegar: o voto do treino muda
    do_treino = sem_registro_em(pronta.tabelas, set(rodada.votacoes_do_periodo(pronta.base, r.treino)))
    assert not antes["regra-p1"].equals(participacao.prever(do_treino, pronta.variaveis[h], r, h)[1]["regra-p1"])


@pytest.mark.parametrize("h", tempo.HORIZONTES)
def test_os_grupos_nao_leem_o_futuro(pronta, h):
    dos_grupos = lambda visao: participacao.grupos(variaveis.variaveis_da_votacao(visao), h)
    for id_votacao in ("p-050", "p-051"):  # a primeira e a segunda do mesmo dia
        assert vazamento.conferir(pronta.tabelas, id_votacao, h, dos_grupos)
    # o passado, sim, muda os grupos
    assert not dos_grupos(pronta.base.visao("p-051", h)).equals(dos_grupos(sem_registro_em(pronta.tabelas, {f"p-{i:03d}" for i in range(51)}).visao("p-051", h)))


def test_linhas_diferentes_das_do_voto_sao_recusadas(pronta):
    r, t = RODADAS[0], pronta.variaveis["H1"]
    referencia = do_voto(pronta, r, "H1")
    rodar = lambda tabela=t, voto=referencia: participacao.rodar(pronta.base, tabela, r, "H1", voto)
    rodar()
    with pytest.raises(ValueError, match="não têm as mesmas linhas"):
        rodar(voto=referencia.iloc[1:])
    # a mesma quantidade, os mesmos votos e a mesma ordem, com um deputado trocado
    with pytest.raises(ValueError, match="não têm as mesmas linhas"):
        rodar(voto=referencia.assign(id_deputado=referencia["id_deputado"].replace(3, 9)))
    with pytest.raises(ValueError, match="não têm as mesmas linhas"):
        rodar(tabela=t[~((t["id_votacao"] == "p-061") & (t["id_deputado"] == 1))])
    with pytest.raises(ValueError, match="não é o da base"):
        rodar(voto=referencia.assign(voto="Sim"))
    for id_votacao in ("p-010", "p-061"):
        with pytest.raises(ValueError, match="1 votação.* sem variáveis"):
            rodar(tabela=t[t["id_votacao"] != id_votacao])


def test_voto_repetido_e_erro(pronta, monkeypatch):
    linhas_ = pronta.variaveis["H1"][LINHA].reset_index(drop=True)
    desfechos = rodada.desfechos
    monkeypatch.setattr(rodada, "desfechos", lambda base, ids: pd.concat([desfechos(base, ids)] * 2))
    with pytest.raises(pd.errors.MergeError, match="one-to-one"):
        participacao.votos_das_linhas(pronta.base, linhas_)


def test_regras_gravadas_com_linhas_ou_votos_diferentes_sao_recusadas(pronta, tmp_path):
    pasta = tmp_path / "previsoes"
    shutil.copytree(pronta.raiz / f"dados/previsoes/{CAPTURA}/participacao", pasta / CAPTURA / "participacao")
    ler = lambda: participacao.ler_regras(CAPTURA, RODADAS[0], "H1", pasta)
    assert set(ler()) == {"regra-p1", "regra-p2"}
    arquivo, t = participacao.caminho(CAPTURA, 1, "H1", "regra-p2", pasta), gravada(pronta, 1, "H1", 2)
    for trocada in (t.iloc[1:], t.assign(id_deputado=t["id_deputado"].replace(3, 9)), t.assign(voto=t["voto"].replace("Sim", "Não"))):
        trocada.to_parquet(arquivo, index=False)
        with pytest.raises(ValueError, match="regra-p2 não tem as mesmas linhas e votos de regra-p1"):
            ler()


def test_a_conferencia_com_as_variaveis_olha_as_linhas(pronta):
    r = RODADAS[0]
    gravadas = participacao.ler_regras(CAPTURA, r, "H1", pronta.raiz / "dados/previsoes")
    conferir = lambda g: participacao.conferir_com_as_variaveis(pronta.base, pronta.variaveis["H1"], r, "H1", g)
    conferir(gravadas)
    with pytest.raises(ValueError, match="regra-p1, refeita com as variáveis"):  # as probabilidades são as mesmas
        conferir({n: t.assign(id_deputado=t["id_deputado"].replace(3, 9)) for n, t in gravadas.items()})


# ---------------------------------------------------------------------------------------
# Medida
# ---------------------------------------------------------------------------------------


def test_a_forma_do_voto_da_a_mesma_conta(pronta):
    t = gravada(pronta, 1, "H3", 4)
    y = np.array([v in ("Sim", "Não") for v in t["voto"]])
    assert 0 < y.sum() < len(y) and {"Abstenção", "Obstrução", "Artigo 17"} & set(t["voto"].dropna())
    direta = -np.log(np.where(y, t["p_registra"], 1 - t["p_registra"])).mean()
    adaptada = participacao.na_forma_do_voto(t)
    assert adaptada["voto"].tolist() == ["Sim" if x else "Não" for x in y]
    medida = medidas.medir(adaptada)
    assert medida["log_loss"]["valor"] == pytest.approx(direta, abs=1e-6) and medida["votos"] == len(t)
    # e volta igual, com o voto da tabela de votos
    pd.testing.assert_frame_equal(participacao.na_forma_da_participacao(adaptada, t["voto"]), t)


def test_o_relatorio_e_o_das_previsoes_gravadas(pronta):
    assert {"alvo", "captura", "como_ler", "rodadas"} == set(pronta.medido) and pronta.medido["alvo"] == "participacao"
    for r in RODADAS:
        for h, numeros in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE.items():
            bloco = pronta.medido["rodadas"][f"rodada-{r.numero}"][h]
            tabelas = {f"regra-p{n}": gravada(pronta, r.numero, h, n) for n in numeros}
            assert set(bloco["regras"]) == set(tabelas)
            t = tabelas["regra-p1"]
            y = t["voto"].isin(["Sim", "Não"])
            assert (bloco["linhas_de_teste"], bloco["votacoes_de_teste"], bloco["taxa_de_registro"]) == (len(t), t["id_votacao"].nunique(), round(y.mean(), 6))
            perdas = {}
            for nome, t in tabelas.items():
                dela, p = bloco["regras"][nome], t["p_registra"]
                perdas[nome] = -np.log(np.where(y, p, 1 - p)).mean()
                assert dela["geral"]["log_loss"]["valor"] == round(perdas[nome], 6) and dela["geral"]["votos"] == dela["linhas"] == len(t)
                assert dela["geral"]["taxa_de_sim"] == bloco["taxa_de_registro"] and len(dela["curva_de_calibracao"]) == 10
                assert dela["quem_respondeu"] == {f"regra-p{n}": int(c) for n, c in t["regra_que_valeu"].value_counts().items()}
                assert set(dela["recortes"]) == {"ano", "partido", "tipo_proposicao", "origem_da_orientacao"}
                assert not {"divergencia", "placar", "votacoes_disputadas"} & set(dela)
                assert ("contra_a_melhor" in dela) == (nome != bloco["melhor_regra"])
                if h == "H3":
                    v = pronta.variaveis["H3"]
                    obstruem = t.merge(v.loc[v["orientacao_do_partido"] == "Obstrução", LINHA], on=LINHA)
                    a_parte = dela["partido_em_obstrucao"]
                    z = obstruem["voto"].isin(["Sim", "Não"])
                    assert a_parte["vale_para_o_ganho"] is False and a_parte["medidas"]["votos"] == len(obstruem) > 0
                    assert a_parte["medidas"]["log_loss"]["valor"] == pytest.approx(-np.log(np.where(z, obstruem["p_registra"], 1 - obstruem["p_registra"])).mean(), abs=1e-6)
                else:
                    assert "partido_em_obstrucao" not in dela
            assert bloco["melhor_regra"] == min(perdas, key=lambda n: (perdas[n], n))
    # em H3 a obstrução conta muito neste mundo: a P4 vence as três primeiras
    h3 = {n: d["geral"]["log_loss"]["valor"] for n, d in pronta.medido["rodadas"]["rodada-1"]["H3"]["regras"].items() if n != "regra-p5"}
    assert min(h3, key=h3.get) == "regra-p4"


def test_o_mesmo_dado_da_o_mesmo_arquivo(pronta, tmp_path):
    raiz = shutil.copytree(pronta.raiz, tmp_path / "copia")
    variaveis.gravar(pronta.variaveis["H1"].sample(frac=1, random_state=4), CAPTURA, raiz / "dados/variaveis")
    saida = participacao.medir(CAPTURA, raiz, RODADAS, ("H1",))
    um, outro = ({n: hs["H1"] for n, hs in s["rodadas"].items()} for s in (saida, pronta.medido))
    assert placar_das_regras.gravar(um, tmp_path / "a.json").read_bytes() == placar_das_regras.gravar(outro, tmp_path / "b.json").read_bytes()


def test_resumo_recusa_tabela_que_nao_esta_na_forma_do_voto(pronta):
    t = gravada(pronta, 1, "H1", 1).rename(columns={"p_registra": "p_sim"})
    with pytest.raises(ValueError, match="forma do voto"):
        participacao.resumo(t)


def test_previsao_fora_da_forma_nao_e_gravada(pronta, tmp_path):
    with pytest.raises(ValueError, match="fora do contrato"):
        participacao.gravar(do_voto(pronta, RODADAS[0], "H1"), CAPTURA, 1, tmp_path)


# ---------------------------------------------------------------------------------------
# Comando
# ---------------------------------------------------------------------------------------


def test_captura_de_2027_e_recusada(monkeypatch, tmp_path):
    from lab import __main__ as principal

    with pytest.raises(lacre.ProvaLacrada):
        participacao.medir("2027-01-05", tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["lab", "participacao", "--captura", "2027-01-05"])
    with pytest.raises(SystemExit, match="participacao recusado"):
        principal.main()


def test_comando_mostra_cada_regra_e_a_melhor(pronta, monkeypatch, tmp_path, capsys):
    from lab import __main__ as principal

    monkeypatch.chdir(tmp_path)
    pedidas = []
    monkeypatch.setattr(participacao, "medir", lambda captura: pedidas.append(captura) or pronta.medido)
    monkeypatch.setattr("sys.argv", ["lab", "participacao", "--captura", CAPTURA])
    principal.main()
    assert pedidas == [CAPTURA] and json.loads(Path(MEDIDAS_DA_PARTICIPACAO).read_text(encoding="utf-8")) == json.loads(json.dumps(pronta.medido))
    impressas = [linha.split() for linha in capsys.readouterr().out.splitlines()]
    h1 = pronta.medido["rodadas"]["rodada-1"]["H1"]
    perda = lambda n: f"{h1['regras'][n]['geral']['log_loss']['valor']:.6f}"
    assert impressas[1] == ["rodada-1", "H1", perda("regra-p1"), perda("regra-p2"), "-", "-", "-", h1["melhor_regra"], f"{h1['taxa_de_registro']:.4f}", str(h1["linhas_de_teste"])]
    assert len(impressas) == 1 + 9 + 1
