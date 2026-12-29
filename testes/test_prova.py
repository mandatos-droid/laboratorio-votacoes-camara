"""O programa que abre a prova, sobre a base sintética e em repositório temporário.

A abertura de verdade é simulada como em `test_tempo.py`: um repositório Git mínimo, com o
método em um commit e o registro de abertura em outro. Nada aqui toca a base real.
"""

import hashlib
import json
import math
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from conftest import _votacao, _voto
from lab import canonico, contratos, lacre, medidas, modelos, previsao, prova, regras, rodada, tempo
from test_tempo import _registrar, _repositorio

CAPTURA = "2026-12-28"
PARTIDO = {1: "PT", 2: "MDB", 3: "PL"}
ENSAIO_SINTETICO = previsao.Rodada(2, ("2024-01-01", "2024-04-07"), ("2024-04-08", "2024-12-31"))


@pytest.fixture(autouse=True)
def _um_nucleo():
    with threadpool_limits(1):
        yield


# --- a base sintética, com votações bastantes nos dois lados do lacre --------------------


def _acrescentar(arquivo: Path, linhas: list[dict]) -> None:
    antigas = pd.read_csv(arquivo, sep=";", encoding="utf-8-sig", dtype=str)
    pd.concat([antigas, pd.DataFrame(linhas).astype("str")], ignore_index=True).to_csv(arquivo, sep=";", index=False, encoding="utf-8-sig")


def ampliar(bruto: Path) -> None:
    """Uma votação por dia, 40 desde 11/03/2024 e 15 desde 12/02/2025, em que o Governo orienta."""
    g = np.random.default_rng(5)
    for ano, inicio, quantas in ((2024, "2024-03-11", 40), (2025, "2025-02-12", 15)):
        votacoes, votos, orientacoes = [], [], []
        for i in range(quantas):
            dia, id_votacao = str((pd.Timestamp(inicio) + pd.Timedelta(days=i)).date()), f"100-{ano}{i:02d}"
            orientacao = ("Sim", "Não")[int(g.integers(2))]
            oposto = {"Sim": "Não", "Não": "Sim"}[orientacao]
            dados = {d: orientacao if g.random() < chance else oposto for d, chance in ((1, 0.9), (2, 0.6), (3, 0.2))}
            sim = list(dados.values()).count("Sim")
            votacoes.append(_votacao(id_votacao, dia, f"{dia}T10:30:00", descricao=f"Votado o Projeto. Sim: {sim}; não: {3 - sim}; total: 3.", sim=str(sim), nao=str(3 - sim)))
            votos += [_voto(id_votacao, f"{dia}T10:0{d}:00", v, d, PARTIDO[d]) for d, v in dados.items()]
            orientacoes += [{"idVotacao": id_votacao, "siglaOrgao": "PLEN", "siglaBancada": b, "orientacao": o} for b, o in (("Governo", orientacao), ("PT", orientacao), ("PL", oposto))]
        _acrescentar(bruto / f"votacoes-{ano}.csv", votacoes)
        _acrescentar(bruto / f"votacoesVotos-{ano}.csv", votos)
        _acrescentar(bruto / f"votacoesOrientacoes-{ano}.csv", orientacoes)


def montar(bruto: Path, raiz: Path) -> SimpleNamespace:
    """Repositório com o método em commit, os arquivos brutos e o desenvolvimento gravado. Sem registro de abertura."""
    raiz.mkdir()
    (raiz / ".gitignore").write_text("/dados/\n", encoding="utf-8")
    git = _repositorio(raiz)
    pasta = shutil.copytree(bruto, raiz / "dados/bruto" / CAPTURA)
    ampliar(pasta)
    canonico.gravar(canonico.construir(pasta), raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
    return SimpleNamespace(raiz=raiz, git=git, bruto=pasta, congelado=git("rev-parse", "HEAD"))


@pytest.fixture()
def projeto(bruto, tmp_path):
    return montar(bruto, tmp_path / "projeto")


@pytest.fixture()
def registrado(projeto):
    _registrar(projeto.raiz, projeto.git, projeto.congelado)
    return projeto


_PRONTO: dict = {}


@pytest.fixture()
def aberta(bruto, tmp_path_factory):
    """A prova sintética aberta de ponta a ponta. Montada uma vez; ninguém a altera."""
    if not _PRONTO:
        p = montar(bruto, tmp_path_factory.mktemp("aberta") / "projeto")
        _registrar(p.raiz, p.git, p.congelado)
        destino = prova.abrir(CAPTURA, p.raiz)
        _PRONTO.update(**vars(p), destino=destino, saida=json.loads(destino.read_text(encoding="utf-8")))
    return SimpleNamespace(**_PRONTO)


class Parou(Exception):
    pass


def parar(*_, **__):
    raise Parou


# --- o que está fixado -------------------------------------------------------------------


def test_a_rodada_da_prova_tem_as_datas_do_protocolo():
    assert prova.RODADA_DA_PROVA.treino == ("2019-01-01", "2024-12-31")
    assert prova.RODADA_DA_PROVA.teste == ("2025-01-01", "2026-12-31")
    assert (prova.RODADA_DO_ENSAIO.treino, prova.RODADA_DO_ENSAIO.teste) == (("2019-01-01", "2022-12-31"), ("2023-01-01", "2024-12-31"))


def test_os_modelos_sao_os_da_decisao_072():
    assert prova.MODELO_POR_HORIZONTE == {"H1": "modelo-regras", "H2": "modelo-regras", "H3": "modelo-arvores"}


# --- recusas -----------------------------------------------------------------------------


def nada_aconteceu(p) -> bool:
    return not (p.raiz / prova.ABERTURA).exists() and not (p.raiz / prova.RESULTADO).exists() and not (p.raiz / "dados/previsoes").exists()


def test_sem_registro_de_abertura_nao_abre(projeto, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    with pytest.raises(lacre.ProvaLacrada, match="não existe docs/abertura-da-prova.md"):
        prova.abrir(CAPTURA, projeto.raiz)
    assert nada_aconteceu(projeto)


def test_metodo_mudado_depois_de_congelado_nao_abre(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    (registrado.raiz / "lab/metodo.py").write_text("PARAMETRO = 2\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="não foi para um commit"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)


def test_com_resultado_gravado_nao_reabre(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    resultado = registrado.raiz / prova.RESULTADO
    resultado.parent.mkdir()
    resultado.write_text("{}\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert resultado.read_text(encoding="utf-8") == "{}\n" and not (registrado.raiz / prova.ABERTURA).exists()


def test_apagar_o_resultado_versionado_nao_reabre(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    resultado = registrado.raiz / prova.RESULTADO
    resultado.parent.mkdir()
    resultado.write_text("{}\n", encoding="utf-8")
    registrado.git("add", "-A")
    registrado.git("commit", "-q", "-m", "resultado")
    resultado.unlink()
    with pytest.raises(lacre.ProvaLacrada, match="histórico"):
        prova.abrir(CAPTURA, registrado.raiz)


def test_falta_de_arquivo_nao_gasta_a_abertura(registrado):
    for pasta in ("dados/canonico", "dados/bruto"):
        (registrado.raiz / pasta).rename(registrado.raiz / "dados/guardado")
        with pytest.raises(FileNotFoundError):
            prova.abrir(CAPTURA, registrado.raiz)
        assert nada_aconteceu(registrado)
        (registrado.raiz / "dados/guardado").rename(registrado.raiz / pasta)


def test_linha_de_comando_recusa_sem_registro(projeto, monkeypatch):
    from lab import __main__ as principal

    monkeypatch.chdir(projeto.raiz)
    monkeypatch.setattr("sys.argv", ["lab", "prova"])
    with pytest.raises(SystemExit, match="prova recusada"):
        principal.main()
    assert nada_aconteceu(projeto)


# --- a abertura fica anotada antes de tudo -----------------------------------------------


@pytest.mark.parametrize("onde", [(lacre, "abrir_prova"), (prova, "rodar_horizonte")])
def test_a_abertura_e_gravada_antes_de_ler_e_antes_de_medir(registrado, monkeypatch, onde):
    monkeypatch.setattr(*onde, parar)
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    anotado = json.loads((registrado.raiz / prova.ABERTURA).read_text(encoding="utf-8"))
    assert anotado["commit_congelado"] == registrado.congelado and len(anotado["tentativas"]) == 1
    assert pd.Timestamp(anotado["tentativas"][0]).tzinfo is not None
    assert not (registrado.raiz / prova.RESULTADO).exists()


def test_repetir_depois_de_falha_guarda_a_primeira_abertura(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    arquivo = registrado.raiz / prova.ABERTURA
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    primeira = json.loads(arquivo.read_text(encoding="utf-8"))
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    segunda = json.loads(arquivo.read_text(encoding="utf-8"))
    assert segunda["tentativas"][0] == primeira["tentativas"][0] and len(segunda["tentativas"]) == 2
    # aberta com outro método: não há segunda chance
    arquivo.write_text(json.dumps({**segunda, "commit_congelado": "0" * 40}), encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="outro método"):
        prova.abrir(CAPTURA, registrado.raiz)


# --- a prova de ponta a ponta ------------------------------------------------------------


def test_percurso_inteiro_da_prova(aberta):
    saida = aberta.saida
    assert saida["modo"] == "prova" and saida["captura"] == CAPTURA and saida["alteracoes_fora_do_commit"] == []
    assert saida["commit"] == aberta.git("rev-parse", "HEAD")
    abertura = json.loads((aberta.raiz / prova.ABERTURA).read_text(encoding="utf-8"))
    assert saida["abertura"] == abertura and abertura["commit_congelado"] == aberta.congelado
    assert abertura["sha256_do_registro"] == hashlib.sha256((aberta.raiz / lacre.REGISTRO_DE_ABERTURA).read_bytes()).hexdigest()
    assert saida["versoes"]["dependencias"]["pandas"] == pd.__version__ and saida["execucao"]["segundos"] > 0
    assert set(saida["horizontes"]) == set(saida["vereditos"]) == set(tempo.HORIZONTES)
    texto = aberta.destino.read_text(encoding="utf-8")
    assert texto == json.dumps(saida, ensure_ascii=False, indent=1, sort_keys=True) + "\n"

    for horizonte, bloco in saida["horizontes"].items():
        esperadas = {f"regra-{r.numero}" for r in regras.REGRAS if r.numero in previsao.REGRAS_POR_HORIZONTE[horizonte]}
        nome = prova.MODELO_POR_HORIZONTE[horizonte]
        assert (bloco["treino"], bloco["teste"]) == (["2019-01-01", "2024-12-31"], ["2025-01-01", "2026-12-31"])
        assert bloco["votacoes_de_teste"] == 16  # as 15 acrescentadas e a 100-9
        assert set(bloco["regras"]) == set(bloco["contra_cada_regra"]) == esperadas
        assert set(bloco["log_loss_absoluto"]) == {*esperadas, nome} and bloco["modelo"]["metodo"] == nome
        pasta = aberta.raiz / "dados/previsoes" / CAPTURA / "prova" / horizonte
        assert {a.stem for a in pasta.iterdir()} == {*esperadas, nome}
        previsoes = {a.stem: pd.read_parquet(a) for a in pasta.iterdir()}
        for metodo, tabela in previsoes.items():
            assert list(tabela.columns) == list(rodada.COLUNAS) and set(tabela["metodo"]) == {metodo}
            assert tabela["dia"].between("2025-01-01", "2026-12-31").all()
            alvo = medidas.alvo_voto(tabela)
            perda = medidas.log_loss(alvo["p_sim"], alvo["sim"])
            assert bloco["log_loss_absoluto"][metodo] == {"log_loss": round(perda, 6), "distancia_para_ln2": round(math.log(2) - perda, 6)}
        # a referência é a de menor log loss na própria prova, e o veredito é contra ela
        perdas = {r: bloco["regras"][r]["geral"]["log_loss"]["valor"] for r in esperadas}
        referencia = bloco["referencia"]["metodo"]
        assert perdas[referencia] == min(perdas.values())
        assert bloco["comparacao"] == bloco["contra_cada_regra"][referencia] == medidas.comparar(previsoes[nome], previsoes[referencia])
        assert bloco["veredito"] == bloco["comparacao"]["veredito"] == saida["vereditos"][horizonte]
        assert bloco["modelo"]["medidas"] == medidas.resumo(previsoes[nome])
        assert set(bloco["modelo"]["medidas"]["recortes"]) == set(medidas.RECORTES)


def test_a_prova_nao_grava_tabela_canonica(aberta):
    assert [p.name for p in (aberta.raiz / "dados/canonico" / CAPTURA).iterdir()] == ["desenvolvimento"]
    assert not list((aberta.raiz / "dados").glob("variaveis*"))


def test_a_referencia_e_a_regra_de_menor_log_loss_do_teste(aberta, monkeypatch):
    # o placar que aponta outra regra é recusado: a conta é refeita sobre as previsões
    original = prova.placar_das_regras.medir_horizonte

    def aponta_a_pior(base, r, horizonte):
        medido, previsoes = original(base, r, horizonte)
        perdas = {nome: dele["geral"]["log_loss"]["valor"] for nome, dele in medido["regras"].items()}
        return {**medido, "melhor_regra": max(perdas, key=perdas.get)}, previsoes

    monkeypatch.setattr(prova.placar_das_regras, "medir_horizonte", aponta_a_pior)
    base = tempo.Base(canonico.construir(aberta.bruto, incluir_prova=True))
    with pytest.raises(ValueError, match="menor log loss"):
        prova.rodar_horizonte(base, prova.RODADA_DA_PROVA, "H1")


# --- o teste não entra no ajuste ---------------------------------------------------------


def _ajustados(tabelas: dict, monkeypatch) -> dict:
    """Roda os três horizontes e devolve o que cada modelo recebeu para se ajustar e o que saiu do ajuste."""
    vistos: dict = {}
    base = tempo.Base(tabelas)
    with monkeypatch.context() as m:
        for classe in (modelos.ModeloRegras, modelos.ModeloArvores):

            def ajustar(self, x, y, original=classe.ajustar):
                original(self, x, y)
                vistos.setdefault("entradas", []).append((x.reset_index(drop=True), list(y)))
                vistos.setdefault("respostas", []).append(self.prever(x))

            m.setattr(classe, "ajustar", ajustar)
        for horizonte in tempo.HORIZONTES:
            prova.rodar_horizonte(base, prova.RODADA_DA_PROVA, horizonte)
    return vistos


def _trocar(tabelas: dict, ano: int) -> dict:
    votos = tabelas["votos"].copy()
    alvo = votos["data"].dt.year == ano
    assert alvo.any()
    for coluna in ("voto", "escolha"):
        votos.loc[alvo, coluna] = votos.loc[alvo, coluna].replace({"Sim": "Não", "Não": "Sim"})
    return {**tabelas, "votos": votos}


def test_os_votos_de_2025_nao_mudam_nenhum_modelo_ajustado(aberta, monkeypatch):
    tabelas = canonico.construir(aberta.bruto, incluir_prova=True)
    antes, depois = _ajustados(tabelas, monkeypatch), _ajustados(_trocar(tabelas, 2025), monkeypatch)
    assert len(antes["entradas"]) == 3
    for (x, y), (x2, y2), p, p2 in zip(antes["entradas"], depois["entradas"], antes["respostas"], depois["respostas"]):
        pd.testing.assert_frame_equal(x, x2)
        assert y == y2 and np.array_equal(p, p2)
    # e os de 2024 mudam: a comparação acima não é vazia
    do_treino = _ajustados(_trocar(tabelas, 2024), monkeypatch)
    assert all(a[1] != b[1] for a, b in zip(antes["entradas"], do_treino["entradas"]))


# --- conferência com o desenvolvimento gravado -------------------------------------------


def test_conferencia_conta_as_unidades_que_diferem(aberta):
    gravadas = lacre.carregar_desenvolvimento(aberta.raiz / "dados/canonico" / CAPTURA)
    em_uso = canonico.construir(aberta.bruto, incluir_prova=True)
    igual = prova.conferir_desenvolvimento(gravadas, gravadas)
    assert igual["unidades_que_diferem"] == 0 and set(igual["por_tabela"]) == {t.nome for t in contratos.TABELAS}
    assert igual["por_tabela"]["votos"]["unidades"] > 0
    antes = prova.conferir_desenvolvimento(em_uso, gravadas)
    assert antes == aberta.saida["conferencia_do_desenvolvimento"] and antes["por_tabela"]["votos"]["diferem"] == 0

    votos = gravadas["votos"].copy()
    votos.loc[votos["id_votacao"] == "100-1", "voto"] = "Abstenção"  # muda
    votos = votos[votos["id_votacao"] != "100-2"]  # some
    a_mais = votos[votos["id_votacao"] == "100-4"].assign(id_votacao="100-x")
    adulteradas = {**gravadas, "votos": pd.concat([votos, a_mais], ignore_index=True)}
    dos_votos = prova.conferir_desenvolvimento(em_uso, adulteradas)["por_tabela"]["votos"]
    assert (dos_votos["com_conteudo_diferente"], dos_votos["so_na_base_em_uso"], dos_votos["so_no_desenvolvimento_gravado"], dos_votos["diferem"]) == (1, 1, 1, 3)


# --- ensaio ------------------------------------------------------------------------------


def test_o_ensaio_percorre_o_mesmo_codigo_sem_abrir_nada(aberta, projeto, monkeypatch):
    monkeypatch.setattr(prova, "RODADA_DO_ENSAIO", ENSAIO_SINTETICO)
    for nome in ("abrir_prova", "commit_congelado"):
        monkeypatch.setattr(lacre, nome, parar)
    monkeypatch.setattr(canonico, "construir", parar)
    shutil.rmtree(projeto.bruto)  # nem os arquivos brutos fazem falta
    destino = prova.ensaiar(CAPTURA, projeto.raiz)
    saida = json.loads(destino.read_text(encoding="utf-8"))
    assert destino == projeto.raiz / "relatorios/prova-ensaio.json"
    assert not (projeto.raiz / prova.ABERTURA).exists() and not (projeto.raiz / prova.RESULTADO).exists()
    assert saida["modo"] == "ensaio" and saida["abertura"] is None
    assert saida["conferencia_do_desenvolvimento"]["unidades_que_diferem"] == 0
    assert sorted(p.name for p in (projeto.raiz / "dados/previsoes" / CAPTURA).iterdir()) == ["prova-ensaio"]
    # a mesma forma do resultado da prova
    assert set(saida) == set(aberta.saida)
    for horizonte, bloco in saida["horizontes"].items():
        assert set(bloco) == set(aberta.saida["horizontes"][horizonte])
    # e pode ser repetido
    monkeypatch.setattr(prova, "executar", lambda *_: {"vez": "segunda"})
    assert json.loads(prova.ensaiar(CAPTURA, projeto.raiz).read_text(encoding="utf-8"))["vez"] == "segunda"


def test_prova_e_ensaio_passam_pela_mesma_funcao(registrado, monkeypatch):
    chamadas = []
    monkeypatch.setattr(prova, "executar", lambda r, origem, *resto: chamadas.append((r, origem)) or {})
    monkeypatch.setattr(lacre, "abrir_prova", lambda pasta, raiz: "tabelas da prova")
    prova.ensaiar(CAPTURA, registrado.raiz)
    prova.abrir(CAPTURA, registrado.raiz)
    assert [r for r, _ in chamadas] == [prova.RODADA_DO_ENSAIO, prova.RODADA_DA_PROVA]
    assert set(chamadas[0][1]()) == {t.nome for t in contratos.TABELAS} and chamadas[1][1]() == "tabelas da prova"


def test_o_ensaio_recusa_tabela_com_votacao_da_prova(projeto):
    completas = canonico.construir(projeto.bruto, incluir_prova=True)
    canonico.gravar(completas, projeto.raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
    with pytest.raises(lacre.ProvaLacrada, match="fora do desenvolvimento"):
        prova.ensaiar(CAPTURA, projeto.raiz)


def test_o_comando_de_ensaio_nao_abre(monkeypatch, tmp_path, capsys):
    from lab import __main__ as principal

    (tmp_path / "ensaio.json").write_text(json.dumps({"vereditos": {"H3": "não vence"}}), encoding="utf-8")
    monkeypatch.setattr(prova, "abrir", parar)
    monkeypatch.setattr(prova, "ensaiar", lambda captura: tmp_path / "ensaio.json")
    monkeypatch.setattr("sys.argv", ["lab", "prova", "--ensaio"])
    principal.main()
    assert "H3: modelo-arvores não vence" in capsys.readouterr().out


def test_ensaio_real_bate_com_o_ciclo_1_e_com_o_placar_das_regras():
    """Os números do ensaio gravado são os da rodada 2 já publicada, até a sexta casa."""
    arquivos = [Path("relatorios") / nome for nome in ("prova-ensaio.json", "ciclo-1.json", "regras.json")]
    if not arquivos[0].exists():
        pytest.skip("rode `python -m lab prova --ensaio` antes")
    ensaio, do_ciclo, das_regras = (json.loads(a.read_text(encoding="utf-8")) for a in arquivos)
    for horizonte, bloco in ensaio["horizontes"].items():
        nome = bloco["modelo"]["metodo"]
        assert bloco["modelo"]["medidas"] == do_ciclo["rodadas"]["rodada-2"][horizonte]["candidatos"][nome]["medidas"]
        publicadas = das_regras["rodadas"]["rodada-2"][horizonte]["regras"]
        comuns = set(publicadas) & set(bloco["regras"])
        assert {f"regra-{n}" for n in (1, 2, 3, 7)} <= comuns
        for regra in comuns:
            assert bloco["regras"][regra]["geral"] == publicadas[regra]["geral"], (horizonte, regra)
