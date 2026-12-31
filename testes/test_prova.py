"""O programa que abriu a primeira prova, sobre a base sintética e em repositório temporário.

`lacre.abrir_prova` recusa sempre desde que a primeira prova foi aberta. Para que os mecanismos
do registro, da marca e da correção continuem conferidos, estes testes repõem no lugar dela a
leitura de então (`_ler_como_na_primeira`) e, no lugar de `prova.abrir`, que também recusa sempre,
o programa de então (`prova.abrir_como_na_primeira`). `test_abrir_continua_recusando` usa os de verdade.

A abertura de verdade é simulada como em `test_tempo.py`: um repositório Git mínimo, com o
método e o manifesto em commit e o registro de abertura em outro. Nada aqui toca a base real.
"""

import hashlib
import json
import math
import os
import shutil
import signal
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from conftest import _votacao, _voto
from lab import canonico, coleta, contratos, lacre, medidas, modelos, previsao, prova, regras, rodada, tempo
from test_tempo import RELATORIO, _em_commit, _registrar, _registro_da_correcao, _repositorio

CAPTURA = "2026-12-28"
MANIFESTO = f"manifestos/captura-{CAPTURA}.json"
PARTIDO = {1: "PT", 2: "MDB", 3: "PL"}
ENSAIO_SINTETICO = previsao.Rodada(2, ("2024-01-01", "2024-04-07"), ("2024-04-08", "2024-12-31"))


@pytest.fixture(autouse=True)
def _um_nucleo():
    with threadpool_limits(1):
        yield


ABRIR_PROVA, ABRIR = lacre.abrir_prova, prova.abrir  # os de verdade


def _ler_como_na_primeira(pasta, raiz):
    """O que `lacre.abrir_prova` fazia em 30/12/2026: conferir a marca e montar 2019 a 2026."""
    lacre.conferir_marca(raiz)
    return canonico.construir(pasta)


@pytest.fixture(autouse=True)
def _a_leitura_de_entao(monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", _ler_como_na_primeira)
    monkeypatch.setattr(prova, "abrir", prova.abrir_como_na_primeira)


# --- a base sintética, com votações bastantes no treino e no teste da primeira prova ------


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
    """Repositório com o método e o manifesto em commit, os arquivos brutos e o desenvolvimento gravado. Sem registro de abertura."""
    raiz.mkdir()
    (raiz / ".gitignore").write_text("/dados/\n", encoding="utf-8")
    git = _repositorio(raiz)
    pasta = shutil.copytree(bruto, raiz / "dados/bruto" / CAPTURA)
    ampliar(pasta)
    arquivos = {a.name: {"sha256": coleta.sha256_do_arquivo(a)} for a in pasta.iterdir()}
    coleta.gravar_manifesto(raiz / MANIFESTO, CAPTURA, arquivos)
    git("add", "-A")
    git("commit", "-q", "-m", "manifesto")
    canonico.gravar(canonico.construir(pasta), raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
    return SimpleNamespace(raiz=raiz, git=git, bruto=pasta, congelado=git("rev-parse", "HEAD"))


@pytest.fixture()
def projeto(bruto, tmp_path):
    return montar(bruto, tmp_path / "projeto")


def _congelar(p):
    """Congela o método com um ensaio de mentira, mas que diz ter saído dele, e registra a abertura."""
    ensaio = {"modo": "ensaio", "commit": p.git("rev-parse", "HEAD"), "alteracoes_fora_do_commit": [], "horizontes": {}, "vereditos": {}, "ln2": 0.693147}
    p.congelado = _em_commit(p.raiz, p.git, {prova.RESULTADO_DO_ENSAIO: ensaio}, "ensaio")
    _registrar(p.raiz, p.git, p.congelado)
    return p


@pytest.fixture()
def registrado(projeto):
    return _congelar(projeto)


_PRONTO: dict = {}


@pytest.fixture()
def aberta(bruto, tmp_path_factory):
    """A prova sintética aberta de ponta a ponta. Montada uma vez; ninguém a altera."""
    if not _PRONTO:
        p = _congelar(montar(bruto, tmp_path_factory.mktemp("aberta") / "projeto"))
        destino = prova.abrir(CAPTURA, p.raiz)
        _PRONTO.update(**vars(p), destino=destino, saida=json.loads(destino.read_text(encoding="utf-8")))
    return SimpleNamespace(**_PRONTO)


class Parou(Exception):
    pass


def parar(*_, **__):
    raise Parou


# --- o que está fixado -------------------------------------------------------------------


def test_a_rodada_da_prova_tem_as_datas_do_protocolo():
    # o ensaio sai igual mesmo que isto mude
    assert prova.RODADA_DA_PROVA == previsao.RODADAS[2]
    assert prova.RODADA_DA_PROVA == previsao.Rodada(3, ("2019-01-01", "2024-12-31"), ("2025-01-01", "2026-12-31"))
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
    resultado.write_text("{}\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert resultado.read_text(encoding="utf-8") == "{}\n" and not (registrado.raiz / prova.ABERTURA).exists()


def test_apagar_o_resultado_versionado_nao_reabre(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    resultado = registrado.raiz / prova.RESULTADO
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


def test_abrir_continua_recusando(registrado, monkeypatch):
    """Nem um registro válido e sem resultado leva à leitura, nem deixa marca ou commit."""
    from lab import __main__ as principal

    monkeypatch.setattr(prova, "abrir", ABRIR)
    monkeypatch.setattr(lacre, "abrir_prova", ABRIR_PROVA)
    monkeypatch.setattr(canonico, "construir", parar)
    retrato = lambda: (registrado.git("rev-parse", "HEAD"), registrado.git("status", "--porcelain"), sorted(str(c) for c in registrado.raiz.rglob("*") if ".git" not in c.parts))
    antes = retrato()
    for _ in range(2):
        with pytest.raises(lacre.ProvaLacrada, match="já foi aberta.*ainda não tem programa de abertura"):
            prova.abrir(CAPTURA, registrado.raiz)
    monkeypatch.chdir(registrado.raiz)
    monkeypatch.setattr("sys.argv", ["lab", "prova"])
    with pytest.raises(SystemExit, match="prova recusada"):
        principal.main()
    assert retrato() == antes and nada_aconteceu(registrado)
    # o programa da primeira, chamado por dentro, também não lê: para na `abrir_prova` de verdade
    with pytest.raises(lacre.ProvaLacrada, match="ainda não tem programa de abertura"):
        prova.abrir_como_na_primeira(CAPTURA, registrado.raiz)
    assert not (registrado.raiz / prova.RESULTADO).exists()
    # e com o resultado da primeira, que é o caso deste repositório, recusa antes de anotar qualquer coisa
    monkeypatch.setattr(prova, "_anotar_abertura", parar)
    (registrado.raiz / prova.RESULTADO).write_text("{}\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta"):
        prova.abrir_como_na_primeira(CAPTURA, registrado.raiz)


# --- a abertura fica anotada antes de tudo -----------------------------------------------


@pytest.mark.parametrize("onde", [(lacre, "abrir_prova"), (prova, "rodar_horizonte")])
def test_a_abertura_e_gravada_antes_de_ler_e_antes_de_medir(registrado, monkeypatch, onde):
    monkeypatch.setattr(*onde, parar)
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    anotado = json.loads((registrado.raiz / prova.ABERTURA).read_text(encoding="utf-8"))
    assert anotado["commit_congelado"] == registrado.congelado and len(anotado["tentativas"]) == 1
    assert pd.Timestamp(anotado["tentativas"][0]["inicio"]).tzinfo is not None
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


# --- os dados e as versões são os do congelamento ----------------------------------------


def _adulterar(p) -> Path:
    arquivo = p.bruto / "votacoesVotos-2025.csv"
    arquivo.write_bytes(arquivo.read_bytes().replace("Não".encode(), b"Sim"))
    return arquivo


def test_arquivo_bruto_diferente_do_manifesto_nao_gasta_a_abertura(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    original = _adulterar(registrado)
    with pytest.raises(lacre.ProvaLacrada, match="votacoesVotos-2025.csv"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)
    original.unlink()  # a falta de um arquivo também conta
    with pytest.raises(lacre.ProvaLacrada, match="votacoesVotos-2025.csv"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)


def test_arquivo_bruto_a_mais_nao_gasta_a_abertura(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    (registrado.bruto / "votacoes-2027.csv").write_text("id\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="votacoes-2027.csv"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)


def test_manifesto_refeito_depois_de_congelar_nao_abre(registrado, monkeypatch):
    # manifesto novo em commit, coerente com o bruto trocado: ainda assim não é o que foi congelado
    monkeypatch.setattr(canonico, "construir", parar)
    trocado = _adulterar(registrado)
    manifesto = registrado.raiz / MANIFESTO
    conteudo = json.loads(manifesto.read_text(encoding="utf-8"))
    conteudo["arquivos"][trocado.name]["sha256"] = coleta.sha256_do_arquivo(trocado)
    manifesto.write_text(json.dumps(conteudo), encoding="utf-8")
    registrado.git("commit", "-q", "-am", "outro manifesto")
    with pytest.raises(lacre.ProvaLacrada, match="não é o do commit congelado"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)


def test_biblioteca_de_outra_versao_nao_gasta_a_abertura(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    original = prova.metadata.version
    monkeypatch.setattr(prova.metadata, "version", lambda nome: "0.0.1" if nome == "scikit-learn" else original(nome))
    with pytest.raises(lacre.ProvaLacrada, match="scikit-learn 0.0.1 em vez de"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado)


def test_a_marca_guarda_o_manifesto_e_as_versoes_e_a_repeticao_exige_os_mesmos(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    marca = json.loads((registrado.raiz / prova.ABERTURA).read_text(encoding="utf-8"))
    assert marca["sha256_do_manifesto"] == hashlib.sha256((registrado.raiz / MANIFESTO).read_bytes()).hexdigest()
    assert marca["versoes"] == prova.versoes()
    with monkeypatch.context() as m:  # o Python não está em requirements.txt, mas não pode mudar entre tentativas
        m.setattr(prova.platform, "python_version", lambda: "3.99.0")
        with pytest.raises(lacre.ProvaLacrada, match="difere em: versoes"):
            prova.abrir(CAPTURA, registrado.raiz)
    with monkeypatch.context() as m:
        m.setattr(prova, "_conferir_dados", lambda *_: "0" * 64)
        with pytest.raises(lacre.ProvaLacrada, match="difere em: sha256_do_manifesto"):
            prova.abrir(CAPTURA, registrado.raiz)
    assert len(json.loads((registrado.raiz / prova.ABERTURA).read_text(encoding="utf-8"))["tentativas"]) == 1


# --- gravação atômica --------------------------------------------------------------------


class _DiscoCheio:
    """Arquivo que aceita metade do que se escreve e falha, como um disco que enche."""

    def __init__(self, arquivo):
        self._arquivo = arquivo

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._arquivo.close()

    def write(self, texto):
        self._arquivo.write(texto[: len(texto) // 2])
        raise OSError(28, "disco cheio")


def _encher_o_disco(monkeypatch, nome: str) -> None:
    """Falha a escrita de qualquer arquivo cujo nome comece por `nome`, por `open` ou por `Path.write_text`."""
    import io

    original = io.open

    def abrir(arquivo, modo="r", *resto, **opcoes):
        aberto = original(arquivo, modo, *resto, **opcoes)
        return _DiscoCheio(aberto) if "w" in modo and Path(str(arquivo)).name.startswith(nome) else aberto

    monkeypatch.setattr("builtins.open", abrir)
    monkeypatch.setattr(io, "open", abrir)


def test_disco_cheio_ao_gravar_o_resultado_nao_tranca_a_prova(registrado, monkeypatch):
    monkeypatch.setattr(prova, "executar", lambda *_: {"vereditos": {}})
    with monkeypatch.context() as m:
        _encher_o_disco(m, "prova.json")
        with pytest.raises(OSError, match="disco cheio"):
            prova.abrir(CAPTURA, registrado.raiz)
    assert sorted(a.name for a in (registrado.raiz / "relatorios").iterdir()) == ["prova-aberta.json", "prova-ensaio.json"]
    saida = json.loads(prova.abrir(CAPTURA, registrado.raiz).read_text(encoding="utf-8"))
    assert saida["vereditos"] == {} and [t.get("falha", {}).get("erro") for t in saida["abertura"]["tentativas"]] == ["OSError", None]


def test_disco_cheio_ao_gravar_a_marca_nao_gasta_a_abertura(registrado, monkeypatch):
    monkeypatch.setattr(lacre, "abrir_prova", parar)
    with monkeypatch.context() as m:
        _encher_o_disco(m, "prova-aberta.json")
        with pytest.raises(OSError, match="disco cheio"):
            prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado) and [a.name for a in (registrado.raiz / "relatorios").iterdir()] == ["prova-ensaio.json"]
    with pytest.raises(Parou):  # e nada impede a primeira tentativa de verdade
        prova.abrir(CAPTURA, registrado.raiz)


# --- a marca de abertura fica no Git -----------------------------------------------------


def _falhar(p, monkeypatch) -> dict:
    """Abre com a leitura do período lacrado interrompida e devolve a marca que ficou."""
    with monkeypatch.context() as m:
        m.setattr(canonico, "construir", parar)
        with pytest.raises(Parou):
            prova.abrir(CAPTURA, p.raiz)
    return json.loads((p.raiz / prova.ABERTURA).read_text(encoding="utf-8"))


def test_a_marca_esta_em_commit_proprio_antes_da_leitura(registrado, monkeypatch):
    visto = {}

    def ler(*_, **__):
        visto["marca"] = json.loads(registrado.git("show", f"HEAD:{prova.ABERTURA}"))
        visto["arquivos"] = registrado.git("show", "--name-only", "--format=", "HEAD")
        raise Parou

    # outro arquivo preparado para commit não vai junto
    (registrado.raiz / "docs/nota.md").write_text("rascunho\n", encoding="utf-8")
    registrado.git("add", "docs/nota.md")
    monkeypatch.setattr(canonico, "construir", ler)
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    assert visto["arquivos"] == prova.ABERTURA and len(visto["marca"]["tentativas"]) == 1
    assert registrado.git("diff", "--cached", "--name-only") == "docs/nota.md"


def test_apagar_a_marca_nao_apaga_a_tentativa(registrado, monkeypatch):
    _falhar(registrado, monkeypatch)
    (registrado.raiz / prova.ABERTURA).unlink()
    marca = _falhar(registrado, monkeypatch)
    assert len(marca["tentativas"]) == 2 and marca["tentativas"][0]["falha"]["erro"] == "Parou"


@pytest.mark.parametrize("guardada_em", ["ramo", "remoto", "reflog"])
def test_trocar_de_ramo_com_outro_metodo_nao_reabre(registrado, monkeypatch, guardada_em):
    git = registrado.git
    aberto = git("rev-parse", "--abbrev-ref", "HEAD")
    _falhar(registrado, monkeypatch)
    com_marca = git("rev-parse", "HEAD")
    git("checkout", "-q", "-b", "outro", registrado.congelado)
    assert not (registrado.raiz / prova.ABERTURA).exists()
    if guardada_em != "ramo":
        git("branch", "-q", "-D", aberto)
    if guardada_em == "remoto":
        git("update-ref", "refs/remotes/origin/aberto", com_marca)
        git("reflog", "expire", "--expire=now", "--all")
    (registrado.raiz / "lab/metodo.py").write_text("PARAMETRO = 2\n", encoding="utf-8")
    git("commit", "-q", "-am", "outro método")
    (registrado.raiz / "docs").mkdir(exist_ok=True)  # o Git não guarda pasta vazia
    _congelar(registrado)
    monkeypatch.setattr(canonico, "construir", parar)
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta.*difere em: commit_congelado"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert not (registrado.raiz / prova.ABERTURA).exists()


def test_sem_poder_fazer_commit_a_prova_nao_abre_nem_se_gasta(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    gancho = registrado.raiz / ".git/hooks/pre-commit"
    gancho.parent.mkdir(exist_ok=True)
    gancho.write_text("#!/bin/sh\necho recusado >&2\nexit 1\n", encoding="utf-8")
    gancho.chmod(0o755)
    with pytest.raises(lacre.ProvaLacrada, match="em commit: recusado"):
        prova.abrir(CAPTURA, registrado.raiz)
    assert nada_aconteceu(registrado) and registrado.git("status", "--porcelain") == ""


def test_historico_incompleto_nao_abre(registrado, monkeypatch, tmp_path):
    monkeypatch.setattr(canonico, "construir", parar)
    _falhar(registrado, monkeypatch)
    raso = tmp_path / "raso"
    registrado.git("clone", "-q", "--depth", "1", f"file://{registrado.raiz}", str(raso))
    with pytest.raises(lacre.ProvaLacrada, match="unshallow"):
        prova.abrir(CAPTURA, raso)


def test_marca_ilegivel_nao_abre(registrado, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    (registrado.raiz / prova.ABERTURA).write_text('{"captura": "20', encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="ilegível"):
        prova.abrir(CAPTURA, registrado.raiz)


# --- o que uma falha deixa no disco ------------------------------------------------------


def _previsoes(p) -> list[str]:
    pasta = p.raiz / "dados/previsoes" / CAPTURA / "prova"
    return sorted(a.relative_to(pasta).as_posix() for a in pasta.rglob("*.parquet"))


def test_falha_em_h3_nao_deixa_previsao_no_disco(registrado, monkeypatch):
    original = prova.rodar_horizonte
    monkeypatch.setattr(prova, "rodar_horizonte", lambda base, r, h: parar() if h == "H3" else original(base, r, h))
    with pytest.raises(Parou):
        prova.abrir(CAPTURA, registrado.raiz)
    assert _previsoes(registrado) == []
    marca = json.loads(registrado.git("show", f"HEAD:{prova.ABERTURA}"))
    assert marca["tentativas"][0]["falha"] == {"erro": "Parou", "previsoes_no_disco": {}}


def test_previsoes_deixadas_por_uma_falha_ficam_na_marca_e_no_relatorio(registrado, monkeypatch):
    previsao_minima = pd.DataFrame({coluna: ["x"] for coluna in rodada.COLUNAS})
    monkeypatch.setattr(prova, "rodar_horizonte", lambda base, r, h: ({"veredito": "não vence"}, {"regra-1": previsao_minima}))
    with monkeypatch.context() as m:
        _encher_o_disco(m, "prova.json")
        with pytest.raises(OSError):
            prova.abrir(CAPTURA, registrado.raiz)
    assert _previsoes(registrado) == [f"{h}/regra-1.parquet" for h in tempo.HORIZONTES]
    marca = json.loads(registrado.git("show", f"HEAD:{prova.ABERTURA}"))
    deixadas = marca["tentativas"][0]["falha"]["previsoes_no_disco"]
    assert {h: list(arquivos) for h, arquivos in deixadas.items()} == {h: ["regra-1.parquet"] for h in tempo.HORIZONTES}
    # processo morto não anota a falha: a tentativa seguinte olha o disco do mesmo jeito
    saida = json.loads(prova.abrir(CAPTURA, registrado.raiz).read_text(encoding="utf-8"))
    assert saida["abertura"]["tentativas"][0] == marca["tentativas"][0]
    assert saida["abertura"]["tentativas"][1]["previsoes_que_ja_existiam"] == deixadas


# --- correção de um defeito depois de aberta a prova (protocolo, seção 8.1, caso B) -------


DEFEITO, CORRIGIDO = "PARAMETRO = 1\n", "PARAMETRO = 1  # sem o defeito\n"
REVISAO = "a correção é mínima\n"


def _plantar_defeito(p, monkeypatch) -> None:
    """Na prova, e só nela, H3 falha enquanto o método em disco for o defeituoso. O ensaio não o mostra."""
    original = prova.rodar_horizonte

    def rodar(base, r, horizonte):
        if r == prova.RODADA_DA_PROVA and horizonte == "H3" and (p.raiz / "lab/metodo.py").read_text(encoding="utf-8") == DEFEITO:
            raise KeyError("coluna que só falta na prova")
        return original(base, r, horizonte)

    monkeypatch.setattr(prova, "rodar_horizonte", rodar)


def _ensaio_em_commit(p) -> None:
    prova.ensaiar(CAPTURA, p.raiz)
    _em_commit(p.raiz, p.git, {}, "ensaio")


def _congelar_com_ensaio(p):
    """Ensaio em commit, método congelado e registro de abertura."""
    _ensaio_em_commit(p)
    p.congelado = p.git("rev-parse", "HEAD")
    _registrar(p.raiz, p.git, p.congelado)
    return p


def _corrigir(p) -> str:
    """Correção, ensaio do commit corrigido e segundo registro com o relatório do revisor, cada um em seu commit."""
    corrigido = _em_commit(p.raiz, p.git, {"lab/metodo.py": CORRIGIDO}, "corrige o defeito")
    _ensaio_em_commit(p)
    _registrar_correcao(p, corrigido)
    return corrigido


def _registrar_correcao(p, corrigido: str) -> str:
    texto = _registro_da_correcao(p.congelado, corrigido)
    _em_commit(p.raiz, p.git, {lacre.REGISTRO_DA_CORRECAO: texto, RELATORIO: REVISAO}, "registro da correção")
    return texto


def _marca(p) -> dict:
    return json.loads(p.git("show", f"HEAD:{prova.ABERTURA}"))


def test_a_prova_termina_depois_de_uma_correcao(aberta, projeto, monkeypatch):
    monkeypatch.setattr(prova, "RODADA_DO_ENSAIO", ENSAIO_SINTETICO)
    _plantar_defeito(projeto, monkeypatch)
    p = _congelar_com_ensaio(projeto)
    with pytest.raises(KeyError):
        prova.abrir(CAPTURA, p.raiz)
    primeira = _marca(p)
    assert primeira["correcao"] is None and primeira["tentativas"][0]["falha"]["erro"] == "KeyError" and _previsoes(p) == []

    # o código corrigido, sozinho, continua recusado
    corrigido = _em_commit(p.raiz, p.git, {"lab/metodo.py": CORRIGIDO}, "corrige o defeito")
    with pytest.raises(lacre.ProvaLacrada, match="mudou depois do commit congelado"):
        prova.abrir(CAPTURA, p.raiz)
    _ensaio_em_commit(p)
    texto = _registrar_correcao(p, corrigido)

    saida = json.loads(prova.abrir(CAPTURA, p.raiz).read_text(encoding="utf-8"))
    correcao = {
        "registro": lacre.REGISTRO_DA_CORRECAO,
        "sha256_do_registro": hashlib.sha256(texto.encode()).hexdigest(),
        "commit_corrigido": corrigido,
        "arquivos_corrigidos": ["lab/metodo.py"],
        "relatorio_do_revisor": RELATORIO,
        "sha256_do_relatorio_do_revisor": hashlib.sha256(REVISAO.encode()).hexdigest(),
    }
    assert saida["modo"] == "prova" and saida["abertura_em_duas_etapas"] is True
    marca = _marca(p)
    fim = marca["tentativas"][1].pop("fim")
    assert fim == {"sha256_do_resultado": coleta.sha256_do_arquivo(p.raiz / prova.RESULTADO), "previsoes": saida["previsoes"]}
    assert saida["abertura"] == marca and saida["abertura"]["correcao"] == correcao
    assert {campo: valor for campo, valor in saida["abertura"].items() if campo not in ("correcao", "tentativas")} == {
        campo: valor for campo, valor in primeira.items() if campo not in ("correcao", "tentativas")
    }
    tentativas = saida["abertura"]["tentativas"]
    assert tentativas[:1] == primeira["tentativas"] and len(tentativas) == 2 and "falha" not in tentativas[1]
    assert [t["metodo"] for t in tentativas] == [p.congelado, corrigido]
    # as medidas são as de uma prova sem defeito
    for campo in ("horizontes", "vereditos", "ln2", "conferencia_do_desenvolvimento", "previsoes"):
        assert saida[campo] == aberta.saida[campo], campo
    # e com o resultado gravado acabou
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta"):
        prova.abrir(CAPTURA, p.raiz)


@pytest.fixture()
def falhou_uma_vez(projeto, monkeypatch):
    """Prova aberta e interrompida, com medidas de mentira no ensaio, que aqui não importam."""
    monkeypatch.setattr(prova, "executar", lambda *_: {"horizontes": {}, "vereditos": {}, "ln2": 0.693147})
    p = _congelar_com_ensaio(projeto)
    _abrir_e_parar(p, monkeypatch)
    return p


def _abrir_e_parar(p, monkeypatch) -> None:
    with monkeypatch.context() as m:
        m.setattr(prova, "executar", parar)
        with pytest.raises(Parou):
            prova.abrir(CAPTURA, p.raiz)


def test_correcao_recusada_nao_gasta_tentativa(falhou_uma_vez):
    p = falhou_uma_vez
    corrigido = _em_commit(p.raiz, p.git, {"lab/metodo.py": CORRIGIDO}, "corrige o defeito")
    _registrar_correcao(p, corrigido)  # sem ensaio novo
    antes = p.git("rev-parse", "HEAD")
    with pytest.raises(lacre.ProvaLacrada, match="não saiu do commit corrigido"):
        prova.abrir(CAPTURA, p.raiz)
    assert p.git("rev-parse", "HEAD") == antes and len(_marca(p)["tentativas"]) == 1


def test_ensaio_do_corrigido_gerado_com_arvore_suja_e_recusado(falhou_uma_vez):
    p = falhou_uma_vez
    corrigido = _em_commit(p.raiz, p.git, {"lab/metodo.py": CORRIGIDO}, "corrige o defeito")
    (p.raiz / "lab/metodo.py").write_text("PARAMETRO = 9\n", encoding="utf-8")
    prova.ensaiar(CAPTURA, p.raiz)
    p.git("checkout", "-q", "--", "lab/metodo.py")
    _registrar_correcao(p, corrigido)
    with pytest.raises(lacre.ProvaLacrada, match="alteração fora do commit"):
        prova.abrir(CAPTURA, p.raiz)


def test_falha_de_ambiente_depois_da_correcao_repete_com_a_mesma_correcao(falhou_uma_vez, monkeypatch):
    p = falhou_uma_vez
    corrigido = _corrigir(p)
    _abrir_e_parar(p, monkeypatch)
    # processo morto: a tentativa corrigida ficou sem a falha anotada
    marca = _marca(p)
    del marca["tentativas"][1]["falha"]
    _em_commit(p.raiz, p.git, {prova.ABERTURA: marca}, "como se tivesse morrido")
    saida = json.loads(prova.abrir(CAPTURA, p.raiz).read_text(encoding="utf-8"))
    assert [t["metodo"] for t in saida["abertura"]["tentativas"]] == [p.congelado, corrigido, corrigido]
    assert saida["abertura_em_duas_etapas"] is True


def test_marca_de_antes_do_campo_correcao_aceita_a_correcao(falhou_uma_vez):
    p = falhou_uma_vez
    marca = _marca(p)
    del marca["correcao"], marca["tentativas"][0]["metodo"]
    _em_commit(p.raiz, p.git, {prova.ABERTURA: marca}, "marca no formato antigo")
    corrigido = _corrigir(p)
    saida = json.loads(prova.abrir(CAPTURA, p.raiz).read_text(encoding="utf-8"))
    assert saida["abertura"]["correcao"]["commit_corrigido"] == corrigido and len(saida["abertura"]["tentativas"]) == 2


def test_a_correcao_anotada_nao_muda_para_outra(falhou_uma_vez, monkeypatch):
    p = falhou_uma_vez
    antes = p.git("rev-parse", "HEAD")
    _corrigir(p)
    _abrir_e_parar(p, monkeypatch)
    # em outro ramo, a partir da falha, uma correção diferente e válida em si
    p.git("checkout", "-q", "-b", "outro", antes)
    outra = _em_commit(p.raiz, p.git, {"lab/metodo.py": "PARAMETRO = 1  # outra correção\n"}, "corrige de outro jeito")
    _ensaio_em_commit(p)
    _registrar_correcao(p, outra)
    assert lacre.correcao(p.raiz)["commit_corrigido"] == outra
    with pytest.raises(lacre.ProvaLacrada, match=r"já foi aberta.*difere em: correcao \("):
        prova.abrir(CAPTURA, p.raiz)


def test_depois_de_corrigida_a_prova_nao_volta_ao_metodo_sem_correcao(falhou_uma_vez, monkeypatch):
    p = falhou_uma_vez
    antes = p.git("rev-parse", "HEAD")
    _corrigir(p)
    _abrir_e_parar(p, monkeypatch)
    p.git("checkout", "-q", "-b", "outro", antes)
    assert lacre.commit_congelado(p.raiz) == p.congelado and lacre.correcao(p.raiz) is None
    with pytest.raises(lacre.ProvaLacrada, match=r"já foi aberta.*difere em: correcao \("):
        prova.abrir(CAPTURA, p.raiz)


def test_a_correcao_nao_libera_mudanca_nos_outros_campos(falhou_uma_vez, monkeypatch):
    p = falhou_uma_vez
    _corrigir(p)
    monkeypatch.setattr(prova, "_conferir_dados", lambda *_: "0" * 64)
    monkeypatch.setattr(prova.platform, "python_version", lambda: "3.99.0")
    with pytest.raises(lacre.ProvaLacrada, match=r"difere em: sha256_do_manifesto, versoes \("):
        prova.abrir(CAPTURA, p.raiz)
    assert len(_marca(p)["tentativas"]) == 1


# --- o ensaio do commit congelado, os sinais e o fim da prova -----------------------------


MEDIDAS_DE_MENTIRA = {"horizontes": {}, "vereditos": {}, "ln2": 0.693147}


@pytest.fixture()
def de_mentira(monkeypatch):
    monkeypatch.setattr(prova, "executar", lambda *_: dict(MEDIDAS_DE_MENTIRA))


def test_sem_ensaio_no_commit_congelado_nao_abre(projeto, monkeypatch):
    monkeypatch.setattr(canonico, "construir", parar)
    _registrar(projeto.raiz, projeto.git, projeto.congelado)
    with pytest.raises(lacre.ProvaLacrada, match="não existe relatorios/prova-ensaio.json no commit"):
        prova.abrir(CAPTURA, projeto.raiz)
    assert nada_aconteceu(projeto)


def test_com_ensaio_de_outro_metodo_no_commit_congelado_nao_abre(projeto, de_mentira, monkeypatch):
    p = projeto
    _ensaio_em_commit(p)
    p.congelado = _em_commit(p.raiz, p.git, {"lab/metodo.py": "PARAMETRO = 1  # medida nova\n"}, "medida nova, ensaio velho")
    _registrar(p.raiz, p.git, p.congelado)
    with pytest.raises(lacre.ProvaLacrada, match="de outro método: lab/metodo.py"):
        prova.abrir(CAPTURA, p.raiz)
    assert nada_aconteceu(p)


@pytest.fixture()
def sinais_no_padrao():
    """Os testes podem rodar sob `nohup`, que já entrega o SIGHUP ignorado."""
    antes = {s: signal.signal(s, signal.SIG_DFL) for s in (signal.SIGTERM, signal.SIGHUP)}
    yield
    for s, tratador in antes.items():
        signal.signal(s, tratador)


@pytest.mark.parametrize("sinal", ["SIGTERM", "SIGHUP"])
def test_sinal_para_terminar_deixa_a_falha_anotada(registrado, monkeypatch, sinais_no_padrao, sinal):
    original = lacre._git

    def git(*argumentos):
        if anotando and argumentos[1] == "commit":
            os.kill(os.getpid(), signal.SIGTERM)  # o segundo sinal não interrompe a anotação
        return original(*argumentos)

    anotando = []

    def morrer(*_):
        anotando.append(True)
        os.kill(os.getpid(), getattr(signal, sinal))
        raise AssertionError("o sinal não interrompeu")

    monkeypatch.setattr(prova, "executar", morrer)
    monkeypatch.setattr(lacre, "_git", git)
    with pytest.raises(prova.Interrompida, match=sinal):
        prova.abrir(CAPTURA, registrado.raiz)
    assert _marca(registrado)["tentativas"][0]["falha"] == {"erro": "Interrompida", "previsoes_no_disco": {}}
    assert [signal.getsignal(s) for s in prova.SINAIS] == [signal.SIG_DFL, signal.SIG_DFL]


def test_sinal_ignorado_continua_ignorado(registrado, monkeypatch):
    # é o que o `nohup` faz com o SIGHUP
    monkeypatch.setattr(prova, "executar", lambda *_: os.kill(os.getpid(), signal.SIGHUP) or dict(MEDIDAS_DE_MENTIRA))
    antes = signal.signal(signal.SIGHUP, signal.SIG_IGN)
    try:
        assert prova.abrir(CAPTURA, registrado.raiz).exists()
        assert signal.getsignal(signal.SIGHUP) == signal.SIG_IGN
    finally:
        signal.signal(signal.SIGHUP, antes)


def test_falha_e_anotada_mesmo_sem_a_lista_das_previsoes(registrado, monkeypatch):
    original, vezes = prova._previsoes_no_disco, []

    def listar(pasta):
        vezes.append(pasta)
        if len(vezes) == 2:
            raise OSError("erro de leitura")
        return original(pasta)

    monkeypatch.setattr(prova, "_previsoes_no_disco", listar)
    monkeypatch.setattr(prova, "executar", parar)
    with pytest.raises(Parou) as erro:
        prova.abrir(CAPTURA, registrado.raiz)
    assert "erro de leitura" in erro.value.__notes__[0]
    assert _marca(registrado)["tentativas"][0]["falha"] == {"erro": "Parou", "previsoes_no_disco": None}


def test_o_commit_do_resultado_nao_leva_outro_arquivo(registrado, de_mentira):
    (registrado.raiz / "docs/nota.md").write_text("rascunho\n", encoding="utf-8")
    registrado.git("add", "docs/nota.md")
    prova.abrir(CAPTURA, registrado.raiz)
    assert registrado.git("show", "--name-only", "--format=", "HEAD").split() == [prova.ABERTURA, prova.RESULTADO]
    assert registrado.git("diff", "--cached", "--name-only") == "docs/nota.md"


def _recusar_o_commit_do_resultado(p) -> Path:
    gancho = p.raiz / ".git/hooks/commit-msg"
    gancho.parent.mkdir(exist_ok=True)
    gancho.write_text('#!/bin/sh\nif grep -q resultado "$1"; then echo recusado >&2; exit 1; fi\n', encoding="utf-8")
    gancho.chmod(0o755)
    return gancho


def test_resultado_que_nao_vai_para_commit_continua_sendo_o_resultado(registrado, de_mentira):
    p = registrado
    gancho = _recusar_o_commit_do_resultado(p)
    with pytest.raises(prova.ResultadoForaDoGit, match="git commit --only.*recusado"):
        prova.abrir(CAPTURA, p.raiz)
    assert json.loads((p.raiz / prova.RESULTADO).read_text(encoding="utf-8"))["ln2"] == 0.693147
    no_disco = json.loads((p.raiz / prova.ABERTURA).read_text(encoding="utf-8"))["tentativas"]
    assert "fim" in no_disco[0] and "falha" not in no_disco[0]
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta"):
        prova.abrir(CAPTURA, p.raiz)
    # a instrução da mensagem resolve
    gancho.unlink()
    p.git("add", "--", prova.ABERTURA, prova.RESULTADO)
    p.git("commit", "-q", "--only", "-m", "Prova lacrada: resultado", "--", prova.ABERTURA, prova.RESULTADO)
    assert "fim" in _marca(p)["tentativas"][0] and p.git("status", "--porcelain") == ""


def test_o_comando_avisa_quando_o_resultado_ficou_fora_do_git(registrado, de_mentira, monkeypatch, capsys):
    from lab import __main__ as principal

    gancho = _recusar_o_commit_do_resultado(registrado)
    abrir = prova.abrir
    monkeypatch.setattr(prova, "abrir", lambda captura: abrir(CAPTURA, registrado.raiz))
    monkeypatch.setattr("sys.argv", ["lab", "prova"])
    with pytest.raises(SystemExit, match="atenção: a prova terminou"):
        principal.main()
    gancho.unlink()
    monkeypatch.setattr(prova, "abrir", lambda captura: registrado.raiz / prova.RESULTADO)
    principal.main()
    assert "faça `git push`" in capsys.readouterr().out


def test_interrupcao_depois_de_gravar_o_resultado_nao_vira_falha(registrado, de_mentira, monkeypatch):
    original = prova._gravar

    def gravar(saida, destino):
        original(saida, destino)
        if destino.name == "prova.json":
            raise KeyboardInterrupt
        return destino

    monkeypatch.setattr(prova, "_gravar", gravar)
    with pytest.raises(KeyboardInterrupt) as erro:
        prova.abrir(CAPTURA, registrado.raiz)
    assert "a prova terminou" in erro.value.__notes__[0] and "falha" not in _marca(registrado)["tentativas"][0]


def test_com_o_resultado_visto_e_apagado_nao_ha_correcao(registrado, de_mentira, monkeypatch):
    p = registrado
    prova.abrir(CAPTURA, p.raiz)
    (p.raiz / prova.RESULTADO).unlink()
    _corrigir(p)
    with pytest.raises(lacre.ProvaLacrada, match="já foi aberta.*histórico"):
        prova.abrir(CAPTURA, p.raiz)
    with pytest.raises(lacre.ProvaLacrada, match="prova.json existe"):
        lacre.correcao(p.raiz)
    # mesmo que o histórico não mostre o resultado, a marca mostra o fim
    monkeypatch.setattr(lacre, "commits_com", lambda *_: [])
    with pytest.raises(lacre.ProvaLacrada, match="chegou ao fim"):
        lacre.correcao(p.raiz)


def test_o_fim_que_ficou_so_no_disco_nao_se_perde_na_repeticao(registrado, de_mentira, monkeypatch):
    p = registrado
    gancho = _recusar_o_commit_do_resultado(p)
    with pytest.raises(prova.ResultadoForaDoGit):
        prova.abrir(CAPTURA, p.raiz)
    gancho.unlink()
    p.git("reset", "-q")
    (p.raiz / prova.RESULTADO).unlink()  # visto e apagado antes de ir para um commit
    _abrir_e_parar(p, monkeypatch)
    assert [sorted({"fim", "falha"} & set(t)) for t in _marca(p)["tentativas"]] == [["fim"], ["falha"]]
    _corrigir(p)
    with pytest.raises(lacre.ProvaLacrada, match="chegou ao fim"):
        prova.abrir(CAPTURA, p.raiz)


def test_o_fim_que_so_o_historico_mostra_nao_se_perde_na_repeticao(registrado, de_mentira, monkeypatch):
    p = registrado
    _abrir_e_parar(p, monkeypatch)
    marca = _marca(p)
    del marca["tentativas"][0]["falha"]
    com_fim = {**marca, "tentativas": [{**marca["tentativas"][0], "fim": {}}]}
    for versao in (com_fim, marca):
        _em_commit(p.raiz, p.git, {prova.ABERTURA: versao}, "marca")
    _abrir_e_parar(p, monkeypatch)
    assert "fim" in _marca(p)["tentativas"][0]


def test_processo_morto_sem_anotar_a_falha_aceita_a_correcao(registrado, de_mentira, monkeypatch):
    p = registrado
    _abrir_e_parar(p, monkeypatch)
    with monkeypatch.context() as m:  # a repetição morre sem anotar nada
        m.setattr(prova, "_anotar_falha", lambda *_: None)
        _abrir_e_parar(p, monkeypatch)
    corrigido = _corrigir(p)
    saida = json.loads(prova.abrir(CAPTURA, p.raiz).read_text(encoding="utf-8"))
    assert [("falha" in t, t["metodo"]) for t in saida["abertura"]["tentativas"]] == [(True, p.congelado), (False, p.congelado), (False, corrigido)]


# --- a prova de ponta a ponta ------------------------------------------------------------


def test_percurso_inteiro_da_prova(aberta):
    saida = aberta.saida
    assert saida["modo"] == "prova" and saida["captura"] == CAPTURA and saida["alteracoes_fora_do_commit"] == []
    assert saida["commit"] == aberta.git("rev-parse", "HEAD~")  # o da marca; o HEAD é o do resultado
    marca = json.loads((aberta.raiz / prova.ABERTURA).read_text(encoding="utf-8"))
    abertura = {**marca, "tentativas": [{campo: valor for campo, valor in t.items() if campo != "fim"} for t in marca["tentativas"]]}
    assert saida["abertura"] == abertura and abertura["commit_congelado"] == aberta.congelado
    assert abertura["sha256_do_registro"] == hashlib.sha256((aberta.raiz / lacre.REGISTRO_DE_ABERTURA).read_bytes()).hexdigest()
    assert saida["versoes"]["dependencias"]["pandas"] == pd.__version__ and saida["execucao"]["segundos"] > 0
    assert abertura["tentativas"] == [{"inicio": saida["execucao"]["inicio"], "metodo": aberta.congelado, "previsoes_que_ja_existiam": {}}]
    assert saida["abertura_em_duas_etapas"] is False and abertura["correcao"] is None
    assert json.loads(aberta.git("show", f"{saida['commit']}:{prova.ABERTURA}")) == abertura
    # o fim fica na marca, com os hashes, no mesmo commit do resultado
    pasta = aberta.raiz / "dados/previsoes" / CAPTURA / "prova"
    hashes = {h: {a.name: coleta.sha256_do_arquivo(a) for a in (pasta / h).iterdir()} for h in tempo.HORIZONTES}
    assert saida["previsoes"] == hashes and all(hashes.values())
    assert marca["tentativas"][0]["fim"] == {"sha256_do_resultado": coleta.sha256_do_arquivo(aberta.destino), "previsoes": hashes}
    assert aberta.git("show", "--name-only", "--format=%s", "HEAD").split("\n") == ["Prova lacrada: resultado", "", prova.ABERTURA, prova.RESULTADO]
    assert aberta.git("status", "--porcelain") == ""
    assert saida["conferencia_do_desenvolvimento"]["erro"] is None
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
    base = tempo.Base(canonico.construir(aberta.bruto))
    with pytest.raises(ValueError, match="menor log loss"):
        prova.rodar_horizonte(base, prova.RODADA_DA_PROVA, "H1")


def test_o_veredito_e_contra_a_regra_de_menor_log_loss(aberta, monkeypatch):
    # Na base sintética todas as comparações dão o mesmo veredito, e um veredito contra a regra
    # errada passaria. Aqui o veredito é o nome da regra comparada.
    monkeypatch.setattr(prova.medidas, "comparar", lambda modelo, regra: {"veredito": regra["metodo"].iloc[0]})
    base = tempo.Base(canonico.construir(aberta.bruto))
    melhores = set()
    for horizonte in tempo.HORIZONTES:
        bloco, previsoes = prova.rodar_horizonte(base, prova.RODADA_DA_PROVA, horizonte)
        alvos = {nome: medidas.alvo_voto(t) for nome, t in previsoes.items() if nome.startswith("regra-")}
        perdas = {nome: medidas.log_loss(a["p_sim"], a["sim"]) for nome, a in alvos.items()}
        melhor = min(perdas, key=perdas.get)
        assert bloco["veredito"] == bloco["comparacao"]["veredito"] == melhor, horizonte
        melhores.add(melhor)
    assert len(melhores) > 1  # nenhuma regra fixa acertaria as três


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
    tabelas = canonico.construir(aberta.bruto)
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
    em_uso = canonico.construir(aberta.bruto)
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


def test_conferencia_diz_se_a_diferenca_atinge_o_que_o_metodo_le(aberta):
    gravadas = lacre.carregar_desenvolvimento(aberta.raiz / "dados/canonico" / CAPTURA)

    def conferir(nome: str, linhas, coluna: str, valor) -> tuple[int, int, bool]:
        outra = gravadas[nome].copy()
        assert linhas(outra).any()
        outra.loc[linhas(outra), coluna] = valor
        saida = prova.conferir_desenvolvimento({**gravadas, nome: outra}, gravadas)
        lidas = saida["no_que_o_metodo_le"]
        assert lidas["unidades_que_diferem"] == sum(t["diferem"] for t in lidas["por_tabela"].values())
        return saida["unidades_que_diferem"], lidas["unidades_que_diferem"], saida["atinge_o_que_o_metodo_le"]

    da_100 = lambda t: t["id_proposicao"] == 100
    assert conferir("proposicoes", da_100, "ementa_inicial", "outra") == (1, 0, False)  # tabela que ninguém lê
    assert conferir("votos", lambda t: t["id_votacao"] == "100-1", "uf", "ZZ") == (1, 0, False)  # coluna que ninguém lê
    assert conferir("autores_de_proposicao", lambda t: da_100(t) & ~t["primeiro_signatario"].astype(bool), "partido", "ZZ") == (1, 0, False)  # coautor
    assert conferir("autores_de_proposicao", lambda t: da_100(t) & t["primeiro_signatario"].astype(bool), "partido", "ZZ") == (1, 1, True)
    assert conferir("votos", lambda t: t["id_votacao"] == "100-1", "escolha", "ZZ") == (1, 1, True)


def _texto(valor) -> str:
    return "" if pd.isna(valor) else str(valor)


def test_o_metodo_nao_le_nada_fora_do_declarado(aberta):
    """Adultera tudo que `LIDO_PELO_METODO` não declara: nenhuma previsão pode mudar."""
    tabelas = canonico.construir(aberta.bruto)
    votadas = set(tabelas["votacoes"]["id_proposicao"].dropna())
    estrutura = {"publico_em", *{c for t in contratos.TABELAS for c in t.chave}}  # sem data e chave a `Base` nem se monta
    adulteradas, mudadas = {}, set()
    for nome, tabela in tabelas.items():
        nova, lidas = tabela.copy(), prova.LIDO_PELO_METODO.get(nome, ())
        for coluna in set(tabela.columns) - set(lidas) - estrutura:
            embaralhada = tabela[coluna].iloc[::-1].to_numpy(dtype=object)
            nova[coluna] = pd.Series([f"adulterado {i} {_texto(v)}" for i, v in enumerate(embaralhada)], index=tabela.index, dtype=object)
            mudadas.add((nome, coluna))
        adulteradas[nome] = nova if nome in prova.LIDO_PELO_METODO else nova.iloc[: len(nova) // 2]
    autores = adulteradas["autores_de_proposicao"]
    fora = ~(autores["primeiro_signatario"].astype(bool) & autores["id_proposicao"].isin(votadas))
    assert fora.any() and ("votos", "uf") in mudadas
    adulteradas["autores_de_proposicao"] = autores[~fora]
    limpa, suja = tempo.Base(tabelas), tempo.Base(adulteradas)
    for horizonte in tempo.HORIZONTES:
        antes, depois = (prova.rodar_horizonte(base, prova.RODADA_DA_PROVA, horizonte)[1] for base in (limpa, suja))
        for metodo, tabela in antes.items():
            pd.testing.assert_frame_equal(tabela, depois[metodo])


def test_erro_na_conferencia_nao_derruba_a_prova(registrado, monkeypatch):
    def falhar(*_):
        raise KeyError("coluna")

    monkeypatch.setattr(prova.registro, "impressoes", falhar)
    monkeypatch.setattr(prova, "rodar_horizonte", lambda base, r, h: ({"veredito": "não vence"}, {}))
    saida = json.loads(prova.abrir(CAPTURA, registrado.raiz).read_text(encoding="utf-8"))
    assert saida["conferencia_do_desenvolvimento"] == {"atinge_o_que_o_metodo_le": None, "erro": "KeyError: 'coluna'"}
    assert set(saida["vereditos"]) == set(tempo.HORIZONTES)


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
    assert saida["modo"] == "ensaio" and saida["abertura"] is None and saida["abertura_em_duas_etapas"] is False
    assert saida["conferencia_do_desenvolvimento"]["unidades_que_diferem"] == 0
    pasta = projeto.raiz / "dados/previsoes" / CAPTURA / "prova-ensaio"
    assert saida["previsoes"] == {h: {a.name: coleta.sha256_do_arquivo(a) for a in (pasta / h).iterdir()} for h in tempo.HORIZONTES}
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


def test_ensaio_e_conferencia_recusam_tabela_com_votacao_da_prova(aberta, projeto):
    tabelas = canonico.construir(projeto.bruto)
    tabelas["votacoes"].loc[tabelas["votacoes"].index[-1], "data"] = pd.Timestamp("2027-01-04")
    canonico.gravar(tabelas, projeto.raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
    _publicar(aberta, projeto)
    for comando in (prova.ensaiar, prova.conferir):
        with pytest.raises(lacre.ProvaLacrada, match="fora do desenvolvimento"):
            comando(CAPTURA, projeto.raiz)


# --- a primeira prova refeita como rodada 3 ----------------------------------------------


def _publicar(aberta, p) -> Path:
    destino = p.raiz / prova.RESULTADO
    destino.parent.mkdir(exist_ok=True)
    shutil.copy(aberta.destino, destino)
    return destino


def test_a_conferencia_repete_a_prova_sem_abrir_nada(aberta, projeto, monkeypatch):
    publicada = _publicar(aberta, projeto)
    antes = publicada.read_bytes()
    for nome in ("abrir_prova", "commit_congelado"):
        monkeypatch.setattr(lacre, nome, parar)
    monkeypatch.setattr(canonico, "construir", parar)
    shutil.rmtree(projeto.bruto)  # nem os arquivos brutos fazem falta
    destino = prova.conferir(CAPTURA, projeto.raiz)
    saida = json.loads(destino.read_text(encoding="utf-8"))
    assert destino == projeto.raiz / "relatorios/prova-conferencia.json" and publicada.read_bytes() == antes
    assert saida["iguais"] is True and set(saida["por_horizonte"]) == set(tempo.HORIZONTES) and saida["ln2"]["iguais"]
    assert all(h["iguais"] and h["valores_comparados"] > 100 and h["diferencas"] == [] for h in saida["por_horizonte"].values())
    assert saida["captura"] == CAPTURA and saida["commit"] == projeto.git("rev-parse", "HEAD") and saida["alteracoes_fora_do_commit"] == []
    assert saida["execucao"]["segundos"] > 0 and saida["sha256_da_prova"] == hashlib.sha256(antes).hexdigest()
    pasta = Path("dados/previsoes") / CAPTURA
    for horizonte, arquivos in saida["previsoes"].items():  # e as previsões também, valor a valor
        assert set(arquivos) == set(aberta.saida["previsoes"][horizonte])
        for arquivo in arquivos:
            ler = lambda raiz, modo: pd.read_parquet(raiz / pasta / modo / horizonte / arquivo)
            pd.testing.assert_frame_equal(ler(projeto.raiz, "prova-conferencia"), ler(aberta.raiz, "prova"), check_dtype=False)
    assert [a.name for a in (projeto.raiz / "dados/previsoes" / CAPTURA).iterdir()] == ["prova-conferencia"]
    assert not (projeto.raiz / prova.ABERTURA).exists()


def test_a_conferencia_mostra_cada_valor_que_difere():
    bloco = lambda valor, veredito="vence": {"horizontes": {"H1": {"a/b": {"x": [1, valor]}, "nulo": None}, "H3": {"y": 2.0}}, "vereditos": {"H1": veredito, "H3": "vence"}, "ln2": 0.69}
    igual = prova.comparar_com_a_prova(bloco(0.5), bloco(0.5))
    assert igual["iguais"] and igual["por_horizonte"]["H1"]["valores_comparados"] == 4
    difere = prova.comparar_com_a_prova(bloco(0.5), bloco(0.500001, "não vence"))
    assert not difere["iguais"] and difere["por_horizonte"]["H3"]["iguais"]
    assert difere["por_horizonte"]["H1"]["diferencas"] == [
        {"caminho": "medidas/a~1b/x/1", "na_prova": 0.5, "na_conferencia": 0.500001},
        {"caminho": "veredito", "na_prova": "vence", "na_conferencia": "não vence"},
    ]
    # o que só existe em um dos lados também é diferença, em qualquer dos dois
    menor = bloco(0.5)
    del menor["horizontes"]["H3"]["y"]
    for par in ((bloco(0.5), menor), (menor, bloco(0.5))):
        assert not prova.comparar_com_a_prova(*par)["por_horizonte"]["H3"]["iguais"]
    assert not prova.comparar_com_a_prova(bloco(0.5), {**bloco(0.5), "ln2": 0.7})["iguais"]
    # horizonte que só um dos lados tem, inclusive o que só a prova publicada tem
    so_h1 = {**bloco(0.5), "horizontes": {"H1": bloco(0.5)["horizontes"]["H1"]}, "vereditos": {"H1": "vence"}}
    for par in ((bloco(0.5), so_h1), (so_h1, bloco(0.5))):
        falta = prova.comparar_com_a_prova(*par)
        assert not falta["iguais"] and falta["por_horizonte"]["H1"]["iguais"] and not falta["por_horizonte"]["H3"]["iguais"]
    # lista ou objeto vazio também é valor: sumir, ou deixar de ser vazio, é diferença
    com = lambda **campos: {"horizontes": {"H1": {"y": 2.0, **campos}}, "vereditos": {"H1": "vence"}, "ln2": 0.69}
    assert prova.comparar_com_a_prova(com(v=[], o={}), com(v=[], o={}))["por_horizonte"]["H1"]["valores_comparados"] == 4
    for outro in (com(o={}), com(v={}, o={}), com(v=[1], o={})):
        assert not prova.comparar_com_a_prova(com(v=[], o={}), outro)["iguais"]
    muitos = lambda n: {"horizontes": {"H1": {"v": [n] * 80}}, "vereditos": {"H1": "vence"}, "ln2": 0.69}
    h1 = prova.comparar_com_a_prova(muitos(1), muitos(2))["por_horizonte"]["H1"]
    assert h1["valores_que_diferem"] == 80 and len(h1["diferencas"]) == 50


@pytest.mark.parametrize("iguais, codigo", [(True, 0), (False, 1)])
def test_o_comando_de_conferencia_nao_abre(monkeypatch, tmp_path, capsys, iguais, codigo):
    from lab import __main__ as principal

    saida = {"iguais": iguais, "por_horizonte": {"H3": {"valores_que_diferem": 0 if iguais else 2, "valores_comparados": 9}}}
    (tmp_path / "conferencia.json").write_text(json.dumps(saida), encoding="utf-8")
    for nome in ("abrir", "ensaiar"):
        monkeypatch.setattr(prova, nome, parar)
    monkeypatch.setattr(prova, "conferir", lambda captura: tmp_path / "conferencia.json")
    monkeypatch.setattr("sys.argv", ["lab", "prova", "--conferir"])
    with pytest.raises(SystemExit) as fim:
        principal.main()
    assert fim.value.code == codigo and ("igual à prova" in capsys.readouterr().out) is iguais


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
    arquivos = [Path("relatorios") / nome for nome in ("experimento-1/prova-ensaio.json", "ciclo-1.json", "experimento-1/regras.json")]
    if not arquivos[0].exists():
        pytest.skip("rode `python -m lab prova --ensaio` antes")
    ensaio, do_ciclo, das_regras = (json.loads(a.read_text(encoding="utf-8")) for a in arquivos)
    for horizonte, bloco in ensaio["horizontes"].items():
        nome = bloco["modelo"]["metodo"]
        no_ciclo = do_ciclo["rodadas"]["rodada-2"][horizonte]["candidatos"][nome]["medidas"]
        if horizonte == "H3" and "ordenacao" not in no_ciclo["divergencia"]:  # medida criada depois do ciclo 1, que não se refaz
            bloco["modelo"]["medidas"]["divergencia"].pop("ordenacao", None)
        assert bloco["modelo"]["medidas"] == no_ciclo
        publicadas = das_regras["rodadas"]["rodada-2"][horizonte]["regras"]
        comuns = set(publicadas) & set(bloco["regras"])
        assert {f"regra-{n}" for n in (1, 2, 3, 7)} <= comuns
        for regra in comuns:
            assert bloco["regras"][regra]["geral"] == publicadas[regra]["geral"], (horizonte, regra)
