"""O laboratório sobre a base sintética: registro, ajuste, medida, conferência do campeão e livro.

Três rodadas de 2023, com cem votações. Nada daqui lê dado real nem escreve no repositório.
"""
import dataclasses
import hashlib
import json
import os
import shutil
import signal
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from threadpoolctl import threadpool_limits

from lab import canonico, ciclo, medidas, modelos, participacao, placar_das_regras, previsao, rodada, tempo, variaveis
from lab import laboratorio as lab
from lab.contrato_do_laboratorio import CAMPEOES, CAMPOS_DO_FIM, CAMPOS_DO_INICIO, CODIGO_DO_LABORATORIO, CONFERENCIA_DO_CAMPEAO, MEDIDAS_DA_PARTICIPACAO, SEM_VEREDITO, Candidato, Ciclo, Recorte
from lab.contrato_dos_modelos import VARIAVEIS_POR_HORIZONTE
from test_ciclo import com_votacoes, trocar_votos
from test_participacao import RODADAS as RODADAS_P
from test_participacao import pronta, sem_registro_em  # noqa: F401 (`pronta` é fixture)

CAPTURA = "2026-12-28"
RODADAS = (
    previsao.Rodada(1, ("2023-06-01", "2023-07-30"), ("2023-07-31", "2023-08-12")),
    previsao.Rodada(2, ("2023-06-01", "2023-08-12"), ("2023-08-13", "2023-08-25")),
    previsao.Rodada(3, ("2023-06-01", "2023-08-25"), ("2023-08-26", "2023-09-08")),
)
HORIZONTES = ("H1", "H3")
CHAVE = ["id_votacao", "id_deputado"]
PEQUENAS = {"taxa_de_aprendizado": 0.1, "arvores": 5, "folhas": 4, "minimo_por_folha": 5}

REGISTRO = """
numero = 2
pergunta = "O que muda?"
o_que_se_espera = "O candidato vence."
ressalvas = "Dado de mentira."
alvo = "voto"
horizontes = ["H1", "H3"]
descricoes = ["tipo_proposicao"]

[recorte]
variavel = "partido"
valores = ["PT", "PL"]

[[candidatos]]
nome = "poucas-arvores"
familia = "arvores"
entradas = "todas"
sem = ["dep_votos"]
treino = "recorte"

[candidatos.parametros]
taxa_de_aprendizado = 0.1
arvores = 5
folhas = 4
minimo_por_folha = 5

[[candidatos]]
nome = "regras-separadas"
familia = "regras"
entradas = [1, 2, 3, 8]
separado_por = "partido"
minimo_por_grupo = 20

[candidatos.parametros]
c = 0.5
"""


@pytest.fixture(autouse=True)
def _um_nucleo():
    with threadpool_limits(1):
        yield


@pytest.fixture(autouse=True)
def _poucos_dias_bastam(monkeypatch):
    """As rodadas daqui têm 13 ou 14 dias. O mínimo de verdade é testado em `test_abaixo_do_minimo_de_dias_nao_ha_veredito`."""
    monkeypatch.setattr(lab, "MINIMO_DE_DIAS", 2)


# ---------------------------------------------------------------------------------------
# O mundo: tudo o que `executar` lê, abaixo de uma pasta
# ---------------------------------------------------------------------------------------


def git(raiz: Path, *argumentos: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *argumentos], cwd=raiz, check=True, capture_output=True, text=True).stdout


def em_commit(raiz: Path, mensagem: str = "x", publicar: bool = True) -> str:
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", mensagem)
    if publicar:  # como se o ramo já estivesse no repositório remoto
        git(raiz, "update-ref", "refs/remotes/origin/publico", "HEAD")
    return git(raiz, "rev-parse", "HEAD").strip()


def registrar(raiz: Path, texto: str = REGISTRO, numero: int = 2) -> Path:
    arquivo = raiz / f"ciclos/ciclo-{numero}.toml"
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(texto, encoding="utf-8")
    return arquivo


_PRONTO: dict = {}


@pytest.fixture()
def pronto(tabelas, tmp_path_factory):
    """Montado uma vez, com os programas do ciclo 1: tabelas, variáveis, regras e o campeão "publicado". Ninguém altera."""
    if not _PRONTO:
        com_votacoes(tabelas)
        # um tipo de proposição que só existe no teste da rodada 3, e outro com poucas votações
        numero = tabelas["votacoes"]["id_votacao"].str.extract(r"^v-(\d+)$")[0].astype(float)
        tabelas["votacoes"].loc[numero % 7 == 0, "tipo_proposicao"] = "PEC"
        tabelas["votacoes"].loc[numero >= 95, "tipo_proposicao"] = "MPV"
        raiz = tmp_path_factory.mktemp("pronto")
        canonico.gravar(tabelas, raiz / "dados/canonico" / CAPTURA / "desenvolvimento")
        base = tempo.Base(placar_das_regras.tabelas_de_desenvolvimento(CAPTURA, raiz / "dados/canonico"))
        medido = placar_das_regras.medir(base, CAPTURA, RODADAS, HORIZONTES, raiz / "dados/previsoes")
        placar_das_regras.gravar(medido, raiz / "relatorios/regras.json")
        das_variaveis = {h: variaveis.construir(base, h) for h in HORIZONTES}
        for tabela in das_variaveis.values():
            variaveis.gravar(tabela, CAPTURA, raiz / "dados/variaveis")
        perda = {(r.numero, h, nome): round(ciclo._log_loss(t), 6) for r in RODADAS for h in HORIZONTES for nome, t in do_ciclo_1(base, r, h, raiz, das_variaveis[h]).items()}
        por_rodada = {f"rodada-{r}": {h: {"candidatos": {nome: {"log_loss": perda[r, h, nome]} for nome in ("modelo-regras", "modelo-arvores")}} for h in HORIZONTES} for r in (1, 2)}
        placar_das_regras.gravar({"rodadas": por_rodada}, raiz / "relatorios/ciclo-1.json")
        for r in (2, 3):
            horizontes = {h: {"modelo": {"metodo": CAMPEOES["voto", h].nome, "log_loss": perda[r, h, CAMPEOES["voto", h].nome]}} for h in HORIZONTES}
            placar_das_regras.gravar({"horizontes": horizontes}, raiz / CONFERENCIA_DO_CAMPEAO[r])
        _PRONTO.update(raiz=raiz, tabelas=tabelas, base=base, variaveis=das_variaveis)
    return SimpleNamespace(**_PRONTO)


def do_ciclo_1(base, r, h, raiz, tabela) -> dict[str, pd.DataFrame]:
    """As previsões dos dois modelos como `lab/ciclo.py` as faz."""
    das_regras = ciclo.ler_regras(CAPTURA, r, h, raiz / "dados/previsoes")
    entrada = pd.DataFrame({n: t["p_sim"] for n, t in das_regras.items() if n in ciclo.ENTRADAS_DO_MODELO_REGRAS})
    return {
        "modelo-regras": ciclo.montar_previsoes("modelo-regras", ciclo.ajustar_regras(base, r, h)[0].prever(entrada), das_regras["regra-1"]),
        "modelo-arvores": ciclo.montar_previsoes("modelo-arvores", ciclo.ajustar_arvores(base, r, h, tabela)[0].prever(ciclo._linhas_do_teste(tabela, das_regras["regra-1"], h)), das_regras["regra-1"]),
    }


@pytest.fixture()
def mundo(pronto, tmp_path) -> Path:
    """Repositório próprio do teste, com os dados e um ciclo 2 registrado em commit."""
    raiz = tmp_path / "clone"
    shutil.copytree(pronto.raiz, raiz)
    (raiz / ".gitignore").write_text("/dados/\n", encoding="utf-8")
    registrar(raiz)
    git(raiz, "init", "-q")
    em_commit(raiz, "registro")
    return raiz


def etapa(pronto, r=RODADAS[0], h="H3", base=None, tabela=None, numeros=(1, 2, 3, 4, 5, 6, 7), das_regras=None) -> lab.Etapa:
    das_regras = das_regras or ciclo.ler_regras(CAPTURA, r, h, pronto.raiz / "dados/previsoes")
    return lab.Etapa(base or pronto.base, r, h, das_regras, pronto.variaveis[h] if tabela is None else tabela, numeros)


def candidato(familia="arvores", **mudancas) -> Candidato:
    padrao = {"arvores": dict(entradas="todas", parametros=PEQUENAS), "regras": dict(entradas=(1, 2, 3), parametros={"c": 1.0})}[familia]
    return Candidato(**{"nome": "c", "familia": familia, **padrao, **mudancas})


def livro(raiz: Path) -> list[dict]:
    arquivo = raiz / "relatorios/execucoes.jsonl"
    return [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines()] if arquivo.exists() else []


def arquivos(raiz: Path) -> dict[str, bytes]:
    return {str(a.relative_to(raiz)): a.read_bytes() for a in sorted(raiz.rglob("*")) if a.is_file() and ".git/" not in str(a)}


# ---------------------------------------------------------------------------------------
# Leitura do registro
# ---------------------------------------------------------------------------------------


def test_registro_valido_completo(tmp_path):
    registrar(tmp_path)
    assert lab.ler_registro(2, tmp_path) == Ciclo(
        numero=2, pergunta="O que muda?", o_que_se_espera="O candidato vence.", ressalvas="Dado de mentira.", alvo="voto", horizontes=("H1", "H3"),
        candidatos=(
            Candidato("poucas-arvores", "arvores", "todas", PEQUENAS, sem=("dep_votos",), treino="recorte"),
            Candidato("regras-separadas", "regras", (1, 2, 3, 8), {"c": 0.5}, separado_por="partido", minimo_por_grupo=20),
        ),
        recorte=Recorte("partido", ("PT", "PL")), descricoes=("tipo_proposicao",),
    )  # fmt: skip


def test_o_exemplo_do_leiame_e_valido(tmp_path):
    texto = (Path(__file__).parents[1] / "ciclos/LEIAME.md").read_text(encoding="utf-8")
    registrar(tmp_path, texto.split("```toml\n")[1].split("```")[0], 99)
    assert len(lab.ler_registro(99, tmp_path).candidatos) == 2
    registrar(tmp_path, texto.split("```toml\n")[2].split("```")[0], 98)
    do_placar = lab.ler_registro(98, tmp_path)
    assert do_placar.alvo == "placar" and [c.familia for c in do_placar.candidatos] == ["conforme", "conforme-escalado", "conforme-por-faixa"]


ARVORES, REGRAS = 'nome = "poucas-arvores"', 'nome = "regras-separadas"'
RECUSAS = {
    "numero diferente": ("numero = 2", "numero = 3", "traz numero = 3"),
    "numero em texto": ("numero = 2", 'numero = "2"', "traz numero"),
    "pergunta vazia": ('pergunta = "O que muda?"', 'pergunta = " "', "pergunta"),
    "sem ressalvas": ('ressalvas = "Dado de mentira."\n', "", "falta ressalvas"),
    "ressalvas vazias": ('"Dado de mentira."', '""', "ressalvas"),
    "falta campo": ('pergunta = "O que muda?"', "", "falta pergunta"),
    "alvo": ('alvo = "voto"', 'alvo = "placar"', "alvo"),
    "horizonte": ('["H1", "H3"]', '["H1", "H4"]', "horizontes"),
    "horizonte repetido": ('["H1", "H3"]', '["H1", "H1"]', "repetido"),
    "sem horizonte": ('["H1", "H3"]', "[]", "vazia"),
    "nome repetido": (REGRAS, ARVORES, "nome repetido"),
    "nome com maiuscula": (REGRAS, 'nome = "Regras"', "minúsculas"),
    "nome do campeao": (REGRAS, 'nome = "modelo-regras"', "nome do campeão"),
    "familia": ('familia = "regras"', 'familia = "redes"', "família"),
    "falta parametro": ("folhas = 4\n", "", "exatamente"),
    "parametro a mais": ("c = 0.5", "c = 0.5\nd = 1", "exatamente"),
    "parametro zero": ("c = 0.5", "c = 0", "número de 0.0001 a 10000"),
    "parametro em texto": ("c = 0.5", 'c = "0.5"', "número de 0.0001 a 10000"),
    "parametro infinito": ("c = 0.5", "c = inf", "número de 0.0001 a 10000"),
    "parametro logico": ("c = 0.5", "c = true", "número de 0.0001 a 10000"),
    "parametro nan": ("c = 0.5", "c = nan", "número de 0.0001 a 10000"),
    "parametro minusculo": ("c = 0.5", "c = 1e-320", "número de 0.0001 a 10000"),
    "taxa grande": ("taxa_de_aprendizado = 0.1", "taxa_de_aprendizado = 50", "número de 0.001 a 1"),
    "inteiro de 400 algarismos": ("c = 0.5", "c = " + "9" * 400, "número de 0.0001 a 10000"),
    "inteiro que o Python nao le": ("c = 0.5", "c = " + "9" * 5000, "TOML válido"),
    "folhas com casa decimal": ("\nfolhas = 4", "\nfolhas = 4.5", "inteiro"),
    "uma folha": ("\nfolhas = 4", "\nfolhas = 1", "número de 2 a 1024"),
    "entradas vazias": ("[1, 2, 3, 8]", "[]", "vazia"),
    "entradas em texto": ("[1, 2, 3, 8]", '"tudo"', "lista"),
    "regra que nao existe": ("[1, 2, 3, 8]", "[1, 9]", "horizonte nenhum: 9"),
    "variavel na familia regras": ("[1, 2, 3, 8]", '["partido"]', "horizonte nenhum"),
    "variavel que nao existe": ('entradas = "todas"', 'entradas = ["partidos"]', "horizonte nenhum: partidos"),
    "sem que nao existe": ('sem = ["dep_votos"]', 'sem = ["voto"]', "horizonte nenhum: voto"),
    "sem que nao tira nada": ("entradas = [1, 2, 3, 8]", "entradas = [1, 2]\nsem = [3]", "não está em entradas"),
    "nada sobra em um horizonte": ("[1, 2, 3, 8]", "[8]", "nenhuma em H1"),
    "treino": ('treino = "recorte"', 'treino = "metade"', "treino"),
    "separado por numerica": ('separado_por = "partido"', 'separado_por = "dep_votos"', "não é uma variável categórica"),
    "separado por de H3": ('separado_por = "partido"', 'separado_por = "origem_da_orientacao"', "não existe em H1"),
    "separado sem minimo": ("minimo_por_grupo = 20\n", "", "maior que zero"),
    "minimo sem separado": ('separado_por = "partido"\n', "", "sem separado_por"),
    "recorte numerico": ('variavel = "partido"', 'variavel = "dep_votos"', "recorte.variavel"),
    "recorte de H3": ('variavel = "partido"', 'variavel = "origem_da_orientacao"', "não existe em H1"),
    "recorte sem valores": ('["PT", "PL"]', "[]", "vazia"),
    "recorte com numero": ('["PT", "PL"]', "[1]", "só textos"),
    "descricao": ('["tipo_proposicao"]', '["dep_votos"]', "descricoes"),
    "descricao que nao existe no ciclo": ('horizontes = ["H1", "H3"]\ndescricoes = ["tipo_proposicao"]', 'horizontes = ["H1", "H2"]\ndescricoes = ["orientacao_do_governo"]', "não existe em H1, H2"),
    "chave desconhecida no alto": ('alvo = "voto"', 'alvo = "voto"\nmeta = 1', "desconhecida: meta"),
    "chave desconhecida no recorte": ('variavel = "partido"', 'variavel = "partido"\nvalor = "PT"', "desconhecida: valor"),
    "chave desconhecida no candidato": ("minimo_por_grupo = 20", "minimo_por_grupo = 20\nminimo = 3", "desconhecida: minimo"),
    "toml quebrado": ("numero = 2", "numero = ", "TOML válido"),
}


@pytest.mark.parametrize("motivo", RECUSAS)
def test_registro_recusado(tmp_path, motivo):
    antes, depois, mensagem = RECUSAS[motivo]
    assert REGISTRO.count(antes) == 1, "o trecho a trocar tem de ser um só"
    registrar(tmp_path, REGISTRO.replace(antes, depois))
    with pytest.raises(ciclo.CicloRecusado, match=mensagem):
        lab.ler_registro(2, tmp_path)


def test_outras_recusas_do_registro(tmp_path):
    with pytest.raises(ciclo.CicloRecusado, match="não existe"):
        lab.ler_registro(2, tmp_path)
    with pytest.raises(ciclo.CicloRecusado, match="começam no 2"):
        lab.ler_registro(1, tmp_path)
    inicio, _, segundo = REGISTRO.rpartition("[[candidatos]]")
    registrar(tmp_path, inicio + "".join("[[candidatos]]" + segundo.replace("regras-separadas", f"c-{i}") for i in range(4)))
    with pytest.raises(ciclo.CicloRecusado, match="de 1 a 4"):
        lab.ler_registro(2, tmp_path)
    registrar(tmp_path, REGISTRO.partition("[recorte]")[0] + "candidatos = []\n")
    with pytest.raises(ciclo.CicloRecusado, match="de 1 a 4"):
        lab.ler_registro(2, tmp_path)
    registrar(tmp_path, REGISTRO.replace('[recorte]\nvariavel = "partido"\nvalores = ["PT", "PL"]\n', ""))
    with pytest.raises(ciclo.CicloRecusado, match="não tem recorte"):
        lab.ler_registro(2, tmp_path)


def test_candidatos_iguais_com_nomes_diferentes_sao_recusados(tmp_path):
    copia = REGISTRO[REGISTRO.rindex("[[candidatos]]"):].replace("regras-separadas", "outro-nome")
    # a mesma lista em outra ordem, ou com uma regra que não existe nos horizontes do ciclo, é a mesma entrada
    for mesma in (copia, copia.replace("[1, 2, 3, 8]", "[8, 3, 2, 1]"), copia.replace("[1, 2, 3, 8]", '"todas"\nsem = [4, 5, 6, 7]')):
        registrar(tmp_path, REGISTRO + mesma)
        with pytest.raises(ciclo.CicloRecusado, match="regras-separadas e outro-nome são o mesmo candidato"):
            lab.ler_registro(2, tmp_path)
    registrar(tmp_path, REGISTRO + copia.replace("minimo_por_grupo = 20", "minimo_por_grupo = 21"))
    assert len(lab.ler_registro(2, tmp_path).candidatos) == 3


def test_entradas_por_horizonte():
    de = lambda c, h: lab.entradas_do_horizonte(c, h)
    assert de(candidato("regras", entradas=(8, 3, 1)), "H1") == (1, 3) and de(candidato("regras", entradas=(8, 3, 1)), "H3") == (1, 3, 8)
    assert de(candidato("regras", entradas="todas", sem=(7,)), "H2") == (1, 2, 3, 4)
    assert de(candidato(), "H2") == VARIAVEIS_POR_HORIZONTE["H2"]
    assert de(candidato(entradas=("partido", "afinidade")), "H1") == ("partido",)


# ---------------------------------------------------------------------------------------
# Registro no Git
# ---------------------------------------------------------------------------------------


@pytest.fixture()
def repositorio(tmp_path) -> Path:
    raiz = tmp_path / "repo"
    registrar(raiz)
    (raiz / "lab").mkdir()
    (raiz / "lab/x.py").write_text("x = 1\n", encoding="utf-8")
    git(raiz, "init", "-q")
    em_commit(raiz)
    return raiz


def test_registro_em_commit_e_aceito(repositorio):
    do_registro = git(repositorio, "rev-parse", "HEAD").strip()
    (repositorio / "outro.md").write_text("x", encoding="utf-8")
    atual = em_commit(repositorio)
    (repositorio / "solto.md").write_text("não decide número nenhum", encoding="utf-8")
    esperado = hashlib.sha256((repositorio / "ciclos/ciclo-2.toml").read_bytes()).hexdigest()
    assert lab.conferir_registro(2, repositorio) == {"commit": atual, "sha256": esperado, "commit_do_registro": do_registro}


def test_registro_fora_do_git_e_recusado(repositorio):
    with pytest.raises(ciclo.CicloRecusado, match="não existe"):
        lab.conferir_registro(3, repositorio)
    registrar(repositorio, numero=3)
    with pytest.raises(ciclo.CicloRecusado, match="não está versionado"):
        lab.conferir_registro(3, repositorio)
    registrar(repositorio, REGISTRO + "\n# mudou\n")
    with pytest.raises(ciclo.CicloRecusado, match="alteração fora de commit"):
        lab.conferir_registro(2, repositorio)
    em_commit(repositorio)
    with pytest.raises(ciclo.CicloRecusado, match="tocado por 2 commits"):
        lab.conferir_registro(2, repositorio)


def test_mudanca_desfeita_em_um_ramo_juntado_tambem_conta(repositorio):
    principal = git(repositorio, "branch", "--show-current").strip()
    git(repositorio, "checkout", "-q", "-b", "ramo")
    for texto in (REGISTRO + "# outro\n", REGISTRO):
        registrar(repositorio, texto)
        em_commit(repositorio)
    git(repositorio, "checkout", "-q", principal)
    (repositorio / "a.md").write_text("a", encoding="utf-8")
    em_commit(repositorio)
    git(repositorio, "merge", "-q", "--no-ff", "-m", "junta", "ramo")
    with pytest.raises(ciclo.CicloRecusado, match="tocado por 3 commits"):
        lab.conferir_registro(2, repositorio)


def test_clone_raso_e_recusado(repositorio, tmp_path):
    registrar(repositorio, REGISTRO + "# mudou\n")
    em_commit(repositorio)
    git(tmp_path, "clone", "-q", "--depth", "1", repositorio.as_uri(), "raso")
    with pytest.raises(ciclo.CicloRecusado, match="raso"):
        lab.conferir_registro(2, tmp_path / "raso")


def test_registro_que_nao_foi_publicado_e_recusado(repositorio):
    registrar(repositorio, REGISTRO.replace("numero = 2", "numero = 3"), 3)
    em_commit(repositorio, publicar=False)
    with pytest.raises(ciclo.CicloRecusado, match="não está em ramo remoto nenhum"):
        lab.conferir_registro(3, repositorio)
    lab.conferir_registro(2, repositorio)  # o do 2 está, ainda que o commit em uso não esteja


def test_registro_diferente_do_que_esta_em_head_e_recusado(repositorio):
    git(repositorio, "update-index", "--assume-unchanged", "ciclos/ciclo-2.toml")
    registrar(repositorio, REGISTRO.replace("c = 0.5", "c = 0.9"))
    assert git(repositorio, "status", "--porcelain") == ""
    with pytest.raises(ciclo.CicloRecusado, match="não é o que está no commit"):
        lab.conferir_registro(2, repositorio)


@pytest.mark.parametrize("arquivo", ["threadpoolctl.py", "threadpoolctl.so", "numpy/__init__.py", "lab/ignorado.py", "lab/pasta/ignorado.py", "lab/x.so"])
@pytest.mark.parametrize("ignorado", [True, False])
def test_codigo_nao_rastreado_e_recusado(repositorio, arquivo, ignorado):
    if ignorado:
        (repositorio / ".git/info/exclude").write_text(f"/{arquivo}\n", encoding="utf-8")
    (repositorio / arquivo).parent.mkdir(exist_ok=True)
    (repositorio / arquivo).write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match=arquivo if ignorado or not arquivo.startswith("lab") else "lab"):
        lab.conferir_registro(2, repositorio)


def test_o_que_o_python_deixa_nao_conta_como_codigo_solto(repositorio):
    (repositorio / ".git/info/exclude").write_text("__pycache__/\n", encoding="utf-8")
    for pasta in ("__pycache__", "lab/__pycache__"):
        (repositorio / pasta).mkdir()
        (repositorio / pasta / "x.cpython-313.pyc").write_bytes(b"")
    (repositorio / "dados").mkdir()
    (repositorio / "dados/conta.py").write_text("x = 1\n", encoding="utf-8")
    lab.conferir_registro(2, repositorio)


@pytest.mark.parametrize("arquivo", ["lab/x.py", "lab/novo.py", "ciclos/ciclo-3.toml", *(c for c in CODIGO_DO_LABORATORIO if "." in c)])
def test_codigo_fora_de_commit_e_recusado(repositorio, arquivo):
    (repositorio / arquivo).parent.mkdir(parents=True, exist_ok=True)
    (repositorio / arquivo).write_text("mudou", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="decide os números"):
        lab.conferir_registro(2, repositorio)


# ---------------------------------------------------------------------------------------
# Modelos com parâmetros
# ---------------------------------------------------------------------------------------


def test_sem_argumentos_os_modelos_sao_os_do_ciclo_1():
    regras, arvores = modelos.ModeloRegras(), modelos.ModeloArvores()
    assert regras.c == 1.0
    assert (arvores.taxa_de_aprendizado, arvores.arvores, arvores.folhas, arvores.minimo_por_folha) == (0.1, 200, 31, 50)
    for c in CAMPEOES.values():  # o campeão escrito como candidato é o modelo sem argumentos
        assert vars(lab._novo(c)) == vars(type(lab._novo(c))())


def test_os_parametros_chegam_ao_estimador(pronto):
    e = etapa(pronto)
    for c, esperado in ((candidato("regras", parametros={"c": 0.25}), {"alpha": 4.0}), (candidato(), {"learning_rate": 0.1, "max_iter": 5, "max_leaf_nodes": 4, "min_samples_leaf": 5})):
        recebidos = lab.ajustar(e, c)[0].geral._modelo.get_params()
        assert {nome: recebidos[nome] for nome in esperado} == esperado


# ---------------------------------------------------------------------------------------
# Ajuste
# ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("h", HORIZONTES)
def test_com_o_que_e_do_campeao_o_ajuste_e_o_do_ciclo_1(pronto, h):
    for r in RODADAS[:2]:
        antigas = do_ciclo_1(pronto.base, r, h, pronto.raiz, pronto.variaveis[h])
        e = etapa(pronto, r, h, numeros=(1, 2, 3, 4, 5, 6, 7, 8) if h == "H3" else (2, 7))  # contar regra a mais não muda as outras
        for c in set(map(lambda c: c.nome, CAMPEOES.values())):
            do_campeao = next(x for x in CAMPEOES.values() if x.nome == c)
            pd.testing.assert_frame_equal(lab.prever(e, do_campeao, c)[0], antigas[c], check_exact=True)


def test_regras_a_contar_inclui_as_da_descida():
    assert lab.regras_a_contar([8], "H3") == (1, 2, 3, 4, 5, 6, 8)
    assert lab.regras_a_contar([7], "H1") == (1, 2, 3, 7)
    assert lab.regras_a_contar([], "H1") == (1,)


def votos_trocados_em(pronto, periodo, deputados) -> tempo.Base:
    ids = rodada.votacoes_do_periodo(pronto.base, periodo)
    votos = pronto.tabelas["votos"].copy()
    alvo = votos["id_votacao"].isin(ids) & votos["id_deputado"].isin(deputados)
    assert alvo.any()
    for coluna in ("voto", "escolha"):
        votos.loc[alvo, coluna] = votos.loc[alvo, coluna].replace({"Sim": "Não", "Não": "Sim"})
    return tempo.Base({**pronto.tabelas, "votos": votos})


@pytest.mark.parametrize("familia", ["arvores", "regras"])
def test_treino_no_recorte_nao_ve_as_linhas_de_fora(pronto, familia):
    r, recorte = RODADAS[0], Recorte("partido", ("PT", "PL"))
    # nas regras só a segunda metade é filtrada: a contagem usa todos
    periodo = r.treino if familia == "arvores" else ciclo.partir_treino(pronto.base, r).teste
    de_fora, de_dentro = (votos_trocados_em(pronto, periodo, d) for d in ([2], [1]))
    entradas = ("partido", "dep_taxa_sim", "orientacao_do_governo") if familia == "arvores" else (1, 2)
    p = {}
    for treino in ("tudo", "recorte"):
        c = candidato(familia, treino=treino, entradas=entradas)
        for nome, base in (("igual", pronto.base), ("fora", de_fora), ("dentro", de_dentro)):
            previsto, usado = lab.prever(etapa(pronto, r, base=base, numeros=(1,)) if familia == "arvores" else com_as_mesmas_entradas(pronto, r, base), c, "m", recorte)
            p[treino, nome] = previsto["p_sim"].to_numpy()
        assert usado["votos"] == {"arvores": {"tudo": 180, "recorte": 120}, "regras": {"tudo": 90, "recorte": 60}}[familia][treino]
    assert np.array_equal(p["recorte", "igual"], p["recorte", "fora"])
    assert not np.array_equal(p["tudo", "igual"], p["tudo", "fora"])  # a comparação acima não é vazia
    assert not np.array_equal(p["recorte", "igual"], p["recorte", "dentro"])


def com_as_mesmas_entradas(pronto, r, base) -> lab.Etapa:
    """Etapa em que só o desfecho da regressão é o da outra base; o que as regras veem não muda."""
    original, trocada = etapa(pronto, r, numeros=(1, 2)), etapa(pronto, r, base=base, numeros=(1, 2))
    treino = dataclasses.replace(original._treino_das_regras, sim=trocada._treino_das_regras.sim)
    original.__dict__["_treino_das_regras"] = treino
    return original


@pytest.mark.parametrize("familia", ["arvores", "regras"])
def test_separado_por_usa_o_modelo_do_valor_ou_o_geral(pronto, familia):
    e = etapa(pronto)
    junto = candidato(familia)
    votos = 60 if familia == "arvores" else 30
    tudo = lab.prever(e, junto, "m")[0]["p_sim"].to_numpy()
    partido = e.categoria_no_teste("partido")

    separado, usado = lab.prever(e, dataclasses.replace(junto, separado_por="partido", minimo_por_grupo=votos), "m")
    assert usado["grupos"]["com_modelo_proprio"] == {"PL": votos, "PSDB": votos, "PT": votos} and usado["grupos"]["no_modelo_geral"] == {}
    for valor in ("PT", "PSDB", "PL"):
        so_dele = lab.prever(e, dataclasses.replace(junto, treino="recorte"), "m", Recorte("partido", (valor,)))[0]["p_sim"].to_numpy()
        assert np.array_equal(separado["p_sim"].to_numpy()[partido == valor], so_dele[partido == valor])
    assert not np.array_equal(separado["p_sim"].to_numpy(), tudo)

    ninguem, usado = lab.prever(e, dataclasses.replace(junto, separado_por="partido", minimo_por_grupo=votos + 1), "m")
    assert np.array_equal(ninguem["p_sim"].to_numpy(), tudo) and usado["grupos"]["com_modelo_proprio"] == {}


def test_valor_nunca_visto_ou_de_poucos_votos_fica_com_o_geral(pronto):
    e, junto = etapa(pronto, RODADAS[2]), candidato()
    tipo = e.categoria_no_teste("tipo_proposicao")
    assert {"MPV", "PL", "PEC"} == set(tipo) and "MPV" not in set(e.categoria_no_treino("arvores", "tipo_proposicao"))
    separado, usado = lab.prever(e, dataclasses.replace(junto, separado_por="tipo_proposicao", minimo_por_grupo=100), "m")
    assert set(usado["grupos"]["com_modelo_proprio"]) == {"PL"} and set(usado["grupos"]["no_modelo_geral"]) == {"PEC"}
    p, geral = separado["p_sim"].to_numpy(), lab.prever(e, junto, "m")[0]["p_sim"].to_numpy()
    assert np.array_equal(p[tipo != "PL"], geral[tipo != "PL"]) and not np.array_equal(p[tipo == "PL"], geral[tipo == "PL"])


def test_ausente_e_grupo_de_um_voto_so_ficam_com_o_geral(pronto):
    e = etapa(pronto, tabela=pronto.variaveis["H3"].assign(objeto=pronto.variaveis["H3"]["id_deputado"].map({1: "ausente", 2: "a", 3: "b"}).fillna("c").astype("str")))
    treino = e.treino("arvores")
    treino.sim[(treino.linhas["id_deputado"] == 2).to_numpy()] = 1
    _, usado = lab.ajustar(e, candidato(separado_por="objeto", minimo_por_grupo=10))
    assert set(usado["grupos"]["com_modelo_proprio"]) == {"b"}
    assert usado["grupos"]["no_modelo_geral"] == {"a": 60, "ausente": 60} and usado["grupos"]["no_geral_por_so_ter_um_dos_votos"] == ["a"]


def test_uma_representacao_so_do_que_falta():
    assert list(lab.rotulos(pd.Series(["PT", None, "", "ausente", np.nan]))) == ["PT", *["ausente"] * 4]


def test_o_desfecho_do_teste_nao_chega_a_modelo_nenhum(pronto):
    r = RODADAS[0]
    ids = set(rodada.votacoes_do_periodo(pronto.base, r.teste))
    das_regras = ciclo.ler_regras(CAPTURA, r, "H3", pronto.raiz / "dados/previsoes")
    trocadas = {n: t.assign(voto=t["voto"].replace({"Sim": "Não", "Não": "Sim"})) for n, t in das_regras.items()}
    antes, depois = etapa(pronto), etapa(pronto, base=trocar_votos(pronto.tabelas, ids), das_regras=trocadas)
    for c in (candidato(), candidato("regras"), candidato(separado_por="partido", minimo_por_grupo=10), candidato("regras", separado_por="partido", minimo_por_grupo=10)):
        a, b = (lab.prever(e, c, "m")[0] for e in (antes, depois))
        assert np.array_equal(a["p_sim"].to_numpy(), b["p_sim"].to_numpy())
        assert ciclo._log_loss(a) != ciclo._log_loss(b)
        assert "voto" not in antes.entradas_do_teste(c.familia)


# ---------------------------------------------------------------------------------------
# Medida
# ---------------------------------------------------------------------------------------


def com_probabilidade(e: lab.Etapa, nome: str, do_acerto) -> pd.DataFrame:
    """Previsões que dão `do_acerto` ao que aconteceu, um valor por linha ou para todas."""
    p = np.broadcast_to(np.asarray(do_acerto, dtype=float), len(e.regra_1))
    return ciclo.montar_previsoes(nome, np.where(e.regra_1["voto"] == "Sim", p, 1 - p), e.regra_1)


def medir_com(pronto, registro: Ciclo, campeao, **candidatos) -> tuple[dict, lab.Etapa]:
    e = etapa(pronto)
    # regras controladas: a 8 acerta com 0,7 e as outras com 0,6
    regras = {n: com_probabilidade(e, n, 0.7 if n == "regra-8" else 0.6).assign(regra_que_valeu=1) for n in e.das_regras}
    e = dataclasses.replace(e, das_regras=regras)
    por_linha = lambda p: p(e) if callable(p) else p
    return lab.medir(e, registro, lab.onde_e_medido(e, registro.recorte), (com_probabilidade(e, "modelo-arvores", por_linha(campeao)), {}), {n: (com_probabilidade(e, f"ciclo-2-{n}", por_linha(p)), {}) for n, p in candidatos.items()}), e


SEM_RECORTE = Ciclo(2, "p", "e", "r", "voto", ("H3",), ())


def test_a_referencia_e_a_de_menor_log_loss_regra_ou_campeao(pronto):
    saida, _ = medir_com(pronto, SEM_RECORTE, 0.65, bom=0.75, ruim=0.68)
    assert saida["referencia"] == {"metodo": "regra-8", "log_loss": round(-np.log(0.7), 6)}
    assert set(saida["concorrentes_a_referencia"]) == {*(f"regra-{n}" for n in range(1, 9)), "modelo-arvores"}
    assert saida["candidatos"]["bom"]["veredito"] == medidas.VENCE_COM_RELEVANCIA and saida["candidatos"]["ruim"]["veredito"] == medidas.NAO_VENCE
    assert saida["descricoes"] == {} and saida["onde_e_medido"]["recorte"] is None

    saida, _ = medir_com(pronto, SEM_RECORTE, 0.8, bom=0.75)
    bom = saida["candidatos"]["bom"]
    assert saida["referencia"]["metodo"] == "modelo-arvores" == bom["comparacao"]["referencia"] and bom["veredito"] == medidas.NAO_VENCE
    assert bom["contra_a_melhor_regra"]["referencia"] == "regra-8" and bom["contra_a_melhor_regra"]["veredito"] == medidas.VENCE_COM_RELEVANCIA
    assert bom["contra_o_campeao"]["referencia"] == "modelo-arvores"


def test_no_empate_vale_a_ordem_alfabetica():
    assert lab.melhor({"regra-2": 0.5, "modelo-arvores": 0.5, "regra-1": 0.6}) == "modelo-arvores"


def test_com_recorte_so_contam_as_linhas_dele(pronto):
    registro = dataclasses.replace(SEM_RECORTE, recorte=Recorte("partido", ("PT",)))
    no_pt = lambda dentro, fora: lambda e: np.where(e.regra_1["partido"] == "PT", dentro, fora)
    saida, e = medir_com(pronto, registro, no_pt(0.9, 0.51), c=no_pt(0.95, 0.51))
    do_pt = e.regra_1[(e.regra_1["partido"] == "PT") & e.regra_1["voto"].isin(["Sim", "Não"])]
    assert saida["onde_e_medido"] == {"recorte": {"variavel": "partido", "valores": ["PT"]}, "votos": len(do_pt), "dias": 13, "votacoes": 13, "minimo_de_dias": 2, "tem_veredito": True}
    c = saida["candidatos"]["c"]
    # no recorte o campeão é a referência e o candidato o vence; no teste inteiro, a regra 8 ganha dos dois
    assert saida["referencia"] == {"metodo": "modelo-arvores", "log_loss": round(-np.log(0.9), 6)}
    assert c["veredito"] == medidas.VENCE_COM_RELEVANCIA
    assert c["medidas"]["geral"]["votos"] == c["comparacao"]["votos"] == len(do_pt)
    assert c["medidas"]["geral"]["log_loss"]["valor"] == round(-np.log(0.95), 6)
    inteiro = c["no_teste_inteiro"]
    assert inteiro["referencia"]["metodo"] == "regra-8" and inteiro["comparacao"]["veredito"] == medidas.NAO_VENCE and inteiro["vale_para_o_ganho"] is False


def test_descricao_por_valor(pronto, monkeypatch):
    registro = dataclasses.replace(SEM_RECORTE, recorte=Recorte("partido", ("PT",)), descricoes=("tipo_proposicao", "partido"))
    no_pt = lambda e: np.where(e.regra_1["partido"] == "PT", 0.9, 0.7)
    monkeypatch.setattr(lab, "MINIMO_NA_DESCRICAO", 20)
    saida, e = medir_com(pronto, registro, no_pt, c=0.8)
    assert list(saida["descricoes"]) == ["partido", "tipo_proposicao"]
    partido, tipo = saida["descricoes"].values()
    # fora do PT o campeão empata com a regra: toda a diferença vem do PT
    assert {v: d["contribuicao_para_a_diferenca"] for v, d in partido["valores"].items() if d["votos"]} == pytest.approx({v: float(v == "PT") for v in partido["valores"]}, abs=1e-6)
    pt = partido["valores"]["PT"]
    assert (pt["votos"], pt["log_loss_do_campeao"], pt["log_loss_da_melhor_regra"], pt["log_loss_dos_candidatos"]) == (13, *(round(-np.log(p), 6) for p in (0.9, 0.7)), {"c": round(-np.log(0.8), 6)})
    assert sum(d["parcela_dos_votos"] for d in partido["valores"].values()) == pytest.approx(1, abs=1e-5)
    # o recorte nunca é agrupado, mesmo com 13 votos; na outra variável, o valor pequeno vai para (outros)
    assert partido["agrupados_em_outros"] == [] and "PEC" in tipo["agrupados_em_outros"] and set(tipo["valores"]) == {"PL", "(outros)"}
    assert (partido["melhor_regra"], partido["campeao"]) == ("regra-8", "modelo-arvores")
    assert (partido["onde"], partido["vale_para_o_ganho"]) == ("teste inteiro", False)
    # a contribuição absoluta é a soma das diferenças sobre todos os votos do teste, e as dos valores somam a diferença total
    votos = sum(d["votos"] for d in partido["valores"].values())
    assert pt["contribuicao_em_log_loss"] == pytest.approx(13 * (np.log(0.7) - np.log(0.9)) / votos, abs=1e-6)
    assert sum(d["contribuicao_em_log_loss"] for d in partido["valores"].values()) == pytest.approx(partido["diferenca_total_de_log_loss"], abs=3e-6)


def test_descricao_usa_a_melhor_regra_do_teste_inteiro(pronto):
    e = etapa(pronto)
    pt = (e.regra_1["partido"] == "PT").to_numpy()
    regras = {n: com_probabilidade(e, n, np.where(pt, 0.9, 0.5) if n == "regra-2" else 0.8 if n == "regra-8" else 0.55) for n in e.das_regras}
    e = dataclasses.replace(e, das_regras=regras)
    registro = dataclasses.replace(SEM_RECORTE, recorte=Recorte("partido", ("PT",)))
    saida = lab.medir(e, registro, lab.onde_e_medido(e, registro.recorte), (com_probabilidade(e, "modelo-arvores", 0.6), {}), {})
    assert saida["referencia"]["metodo"] == "regra-2" and saida["descricoes"]["partido"]["melhor_regra"] == "regra-8"


def test_abaixo_do_minimo_de_dias_nao_ha_veredito(pronto, monkeypatch):
    registro = dataclasses.replace(SEM_RECORTE, recorte=Recorte("partido", ("PT",)))
    for minimo, veredito in ((13, medidas.VENCE_COM_RELEVANCIA), (14, SEM_VEREDITO)):
        monkeypatch.setattr(lab, "MINIMO_DE_DIAS", minimo)
        saida, _ = medir_com(pronto, registro, 0.65, c=0.9)
        c = saida["candidatos"]["c"]
        assert saida["onde_e_medido"]["tem_veredito"] is (minimo == 13)
        assert {c["veredito"], *(c[x]["veredito"] for x in ("comparacao", "contra_o_campeao", "contra_a_melhor_regra")), c["no_teste_inteiro"]["comparacao"]["veredito"]} == {veredito}
        assert c["medidas"]["geral"]["votos"] == 13 and c["comparacao"]["diferenca_de_log_loss"]["valor"] < 0  # as medidas saem
        ganho = ciclo.ganho_do_ciclo({f"rodada-{i}": {"H3": saida} for i in (1, 2, 3)})
        assert ganho["ganho"] is (minimo == 13)


@pytest.mark.parametrize("dias", [0, 1])
def test_recorte_de_um_dia_ou_sem_voto_nao_derruba_a_medida(pronto, dias):
    t = pronto.variaveis["H3"]
    um_dia = t["id_votacao"].eq("v-065") if dias else t["id_votacao"].eq("v-000")  # v-000 é do treino
    e = etapa(pronto, tabela=t.assign(objeto=np.where(um_dia, "raro", "comum")))
    registro = dataclasses.replace(SEM_RECORTE, recorte=Recorte("objeto", ("raro",)))
    onde = lab.onde_e_medido(e, registro.recorte)
    assert onde.dias == dias
    saida = json.loads(json.dumps(lab.medir(e, registro, onde, (com_probabilidade(e, "modelo-arvores", 0.6), {}), {"c": (com_probabilidade(e, "ciclo-2-c", 0.9), {})})))
    c = saida["candidatos"]["c"]
    assert (c["veredito"], c["comparacao"]) == (SEM_VEREDITO, None) and (c["medidas"] is None) is (dias == 0) and (saida["referencia"] is None) is (dias == 0)
    assert c["no_teste_inteiro"]["comparacao"]["votos"] > 0


def test_discordancia_entre_variavel_e_previsoes_e_acusada(pronto):
    t = pronto.variaveis["H3"].copy()
    do_teste = t["id_votacao"].isin(rodada.votacoes_do_periodo(pronto.base, RODADAS[0].teste)) & (t["id_deputado"] == 1)
    t.loc[do_teste & (t["id_votacao"] != "v-065"), "partido"] = "MDB"
    with pytest.raises(ValueError, match="partido difere .* em 12 linha"):
        etapa(pronto, tabela=t).categoria_no_teste("partido")
    # vazio de um lado e "ausente" do outro são a mesma coisa
    vazias = {n: r.assign(partido=None) for n, r in etapa(pronto).das_regras.items()}
    assert set(etapa(pronto, tabela=pronto.variaveis["H3"].assign(partido="ausente"), das_regras=vazias).categoria_no_teste("partido")) == {"ausente"}


# ---------------------------------------------------------------------------------------
# Execução e livro
# ---------------------------------------------------------------------------------------


def test_execucao_inteira(mundo, pronto):
    antes = arquivos(mundo)
    lab.executar(2, CAPTURA, mundo, RODADAS)
    gravado = (mundo / "relatorios/ciclo-2.json").read_bytes()
    saida = json.loads(gravado)
    assert gravado.decode("utf-8") == json.dumps(saida, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    assert set(saida) == {"ciclo", "captura", "execucao", "commit", "registro", "versoes", "usos_anteriores_da_rodada_3", "comparacoes_ate_aqui", "comparacoes_do_ciclo_1_nessa_conta", "ln2", "conferencia_do_campeao", "conferencia_das_variaveis", "arquivos_lidos", "rodadas", "ganho_do_ciclo"}
    assert saida["registro"]["conteudo"] == tomllib.loads(REGISTRO)
    assert (saida["usos_anteriores_da_rodada_3"], saida["comparacoes_ate_aqui"]) == (1, 6 + 4)
    assert {r: set(h) for r, h in saida["conferencia_do_campeao"].items()} == {"rodada-1": {"H1", "H3"}, "rodada-2": {"H1", "H3"}, "rodada-3": {"H1", "H3"}}

    das_variaveis = saida["conferencia_das_variaveis"]
    assert {h: (d["pelo_campeao"], set(d["rodadas"]), d["limite"]) for h, d in das_variaveis.items()} == {"H1": (False, {"rodada-1", "rodada-2"}, lab.LIMITE_DA_RODADA_3), "H3": (True, {"rodada-1", "rodada-2", "rodada-3"}, None)}
    assert all(c["igual"] and c["metodo"] == "modelo-arvores" for d in das_variaveis.values() for c in d["rodadas"].values())
    lidos = saida["arquivos_lidos"]
    esperados = {f"dados/variaveis/{CAPTURA}/{h}.parquet" for h in HORIZONTES} | {f"dados/previsoes/{CAPTURA}/rodada-{r}/{h}/regra-{n}.parquet" for r in (1, 2, 3) for h in HORIZONTES for n in previsao.REGRAS_POR_HORIZONTE[h]}
    esperados |= {n for n in antes if n.startswith(f"dados/canonico/{CAPTURA}/desenvolvimento/")}
    assert set(lidos) == esperados and all(h == hashlib.sha256(antes[n]).hexdigest() for n, h in lidos.items())

    pasta = mundo / "dados/previsoes" / CAPTURA / "ciclo-2"
    marca = json.loads((pasta / "execucao.json").read_text(encoding="utf-8"))
    assert set(marca) == {"execucao", "ciclo", "commit", "sha256_do_registro", "quando", "clone"} and marca["execucao"] == saida["execucao"] and marca["clone"] == str(mundo.resolve())
    assert {a.name for a in pasta.iterdir()} == {"execucao.json", "rodada-1", "rodada-2", "rodada-3"}
    for r in RODADAS:
        for h in HORIZONTES:
            bloco = saida["rodadas"][f"rodada-{r.numero}"][h]
            assert {a.stem for a in (pasta / f"rodada-{r.numero}" / h).iterdir()} == {CAMPEOES["voto", h].nome, "ciclo-2-poucas-arvores", "ciclo-2-regras-separadas"}
            for nome, dele in bloco["candidatos"].items():
                p = pd.read_parquet(pasta / f"rodada-{r.numero}" / h / f"ciclo-2-{nome}.parquet")
                assert list(p.columns) == list(rodada.COLUNAS) and set(p["metodo"]) == {dele["metodo"]}
                assert dele["medidas"] == json.loads(json.dumps(medidas.resumo(p[p["partido"].isin(["PT", "PL"])])))
                assert set(dele) == {"metodo", "ajuste", "medidas", "comparacao", "veredito", "contra_o_campeao", "contra_a_melhor_regra", "no_teste_inteiro"}
            assert set(bloco["descricoes"]) == {"partido", "tipo_proposicao"}
    entradas = {h: saida["rodadas"]["rodada-1"][h]["candidatos"]["regras-separadas"]["ajuste"]["entradas"] for h in HORIZONTES}
    assert entradas == {"H1": ["regra-1", "regra-2", "regra-3"], "H3": ["regra-1", "regra-2", "regra-3", "regra-8"]}
    assert set(saida["ganho_do_ciclo"]["por_horizonte"]) == set(HORIZONTES)

    inicio, fim = livro(mundo)
    assert tuple(inicio) == CAMPOS_DO_INICIO and tuple(fim) == CAMPOS_DO_FIM
    assert (inicio["evento"], fim["evento"], fim["situacao"], fim["erro"]) == ("inicio", "fim", "concluída", None)
    assert inicio["execucao"] == fim["execucao"] == saida["execucao"] and inicio["commit"] == saida["commit"]
    assert fim["resultado"] == "relatorios/ciclo-2.json" and fim["sha256_do_resultado"] == lab.coleta.sha256_do_arquivo(mundo / "relatorios/ciclo-2.json")

    # nada do que já existia mudou
    agora = arquivos(mundo)
    assert {n: agora[n] for n in antes} == antes
    assert all(n.startswith(f"dados/previsoes/{CAPTURA}/ciclo-2/") or n in ("relatorios/ciclo-2.json", "relatorios/execucoes.jsonl") for n in set(agora) - set(antes))

    # o ciclo não se mede de novo, nem com o resultado apagado, e a recusa não vai ao livro
    with pytest.raises(ciclo.CicloRecusado, match="já foi medido.*existe"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    (mundo / "relatorios/ciclo-2.json").unlink()
    with pytest.raises(ciclo.CicloRecusado, match="execução concluída"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    assert len(livro(mundo)) == 2


def test_ganho_so_com_o_mesmo_candidato_nas_tres_rodadas():
    com, sem, nao = medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA, medidas.NAO_VENCE
    quadro = lambda *rodadas: {f"rodada-{i}": {"H3": {"candidatos": {"a": {"veredito": a}, "b": {"veredito": b}}}} for i, (a, b) in enumerate(rodadas, 1)}
    ganho = lambda *rodadas: lab.ciclo.ganho_do_ciclo(quadro(*rodadas))["ganho"]
    assert ganho((com, nao), (sem, nao), (com, nao))
    assert not ganho((com, nao), (nao, com), (com, com))
    assert not ganho((com, com), (com, com))  # falta uma rodada


def test_campeao_diferente_do_publicado_faz_falhar(mundo):
    arquivo = mundo / CONFERENCIA_DO_CAMPEAO[3]
    dado = json.loads(arquivo.read_text(encoding="utf-8"))
    certo = dado["horizontes"]["H3"]["modelo"]["log_loss"]
    dado["horizontes"]["H3"]["modelo"]["log_loss"] = round(certo + 1e-6, 6)
    arquivo.write_text(json.dumps(dado), encoding="utf-8")
    em_commit(mundo)
    with pytest.raises(lab.CampeaoNaoReproduzido, match=f"{certo}.*{round(certo + 1e-6, 6)}"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    inicio, fim = livro(mundo)
    assert (fim["situacao"], fim["erro"]["tipo"], fim["resultado"], fim["sha256_do_resultado"]) == ("falhou", "CampeaoNaoReproduzido", None, None)
    assert str(certo) in fim["erro"]["mensagem"] and "Traceback" not in fim["erro"]["mensagem"]
    # nem resultado nem previsão: uma falha no meio não deixa nada à vista
    assert not (mundo / "relatorios/ciclo-2.json").exists() and pastas(mundo) == [f"ciclo-2-falhou-{fim['execucao']}"]


def test_metodo_publicado_que_nao_e_o_campeao_e_acusado(mundo):
    arquivo = mundo / CONFERENCIA_DO_CAMPEAO[2]
    dado = json.loads(arquivo.read_text(encoding="utf-8"))
    dado["horizontes"]["H1"]["modelo"]["metodo"] = "modelo-arvores"
    arquivo.write_text(json.dumps(dado), encoding="utf-8")
    with pytest.raises(lab.CampeaoNaoReproduzido, match="o campeão é modelo-regras"):
        lab.publicados_do_campeao("voto", ["H1"], mundo)
    (mundo / "relatorios/ciclo-1.json").write_text(json.dumps({"rodadas": {"rodada-1": {"H1": {"candidatos": {}}}}}), encoding="utf-8")
    with pytest.raises(lab.CampeaoNaoReproduzido, match="não há modelo-regras"):
        lab.publicados_do_campeao("voto", ["H1"], mundo)


def test_a_rodada_1_do_campeao_tambem_e_conferida(mundo):
    trocar_no_json(mundo / "relatorios/ciclo-1.json", 0.123456, "rodadas", "rodada-1", "H1", "candidatos", "modelo-regras", "log_loss")
    with pytest.raises(lab.CampeaoNaoReproduzido, match="rodada 1, H1: o campeão não se repete.*0.123456"):
        lab.rodar(so_regras(mundo), lab.Fonte(CAPTURA, mundo), RODADAS)


def trocar_no_json(arquivo: Path, valor, *caminho) -> None:
    dado = json.loads(arquivo.read_text(encoding="utf-8"))
    dentro = dado
    for chave in caminho[:-1]:
        dentro = dentro[chave]
    dentro[caminho[-1]] = valor
    arquivo.write_text(json.dumps(dado), encoding="utf-8")


def so_regras(mundo: Path) -> Ciclo:
    """Só H1 e só a família das regras: o que há de mais rápido."""
    registro = lab.ler_registro(2, mundo)
    return dataclasses.replace(registro, horizontes=("H1",), candidatos=registro.candidatos[1:])


def test_variaveis_de_outra_execucao_em_h1_sao_acusadas(mundo, pronto):
    # é o caso da revisão: em H1 o campeão não lê variável nenhuma, e a troca passava
    t, g = pronto.variaveis["H1"].copy(), np.random.default_rng(1)
    for nome in ("dep_taxa_sim", "part_taxa_sim_no_tipo", "dep_votos"):
        t[nome] = g.random(len(t))
    variaveis.gravar(t, CAPTURA, mundo / "dados/variaveis")
    registro = dataclasses.replace(lab.ler_registro(2, mundo), horizontes=("H1",))
    with pytest.raises(lab.CampeaoNaoReproduzido, match="H1: as variáveis não são as do ciclo 1"):
        lab.rodar(registro, lab.Fonte(CAPTURA, mundo), RODADAS)
    # sem candidato de árvores não há o que conferir, e o resultado o diz
    saida, _ = lab.rodar(so_regras(mundo), lab.Fonte(CAPTURA, mundo), RODADAS)
    assert saida["conferencia_das_variaveis"] == {"H1": {"pelo_campeao": False, "limite": lab.SEM_ARVORES, "rodadas": {}}}


# --- as conferências que a revisão mostrou sem teste (achado 18) ---


def test_previsoes_das_regras_que_nao_sao_as_do_relatorio_sao_recusadas(mundo):
    arquivo = rodada.caminho(CAPTURA, 1, "H1", "regra-3", mundo / "dados/previsoes")
    t = pd.read_parquet(arquivo)
    t.assign(p_sim=t["p_sim"] * 0.9).to_parquet(arquivo, index=False)
    with pytest.raises(ValueError, match="rode `make regras`"):
        lab.rodar(so_regras(mundo), lab.Fonte(CAPTURA, mundo), RODADAS)


def test_previsoes_de_outras_votacoes_de_teste_sao_recusadas(mundo):
    curta = previsao.Rodada(1, RODADAS[0].treino, ("2023-07-31", "2023-08-11"))
    with pytest.raises(ValueError, match="não são das votações de teste"):
        lab.rodar(so_regras(mundo), lab.Fonte(CAPTURA, mundo), (curta,))


def test_regras_de_outra_captura_sao_recusadas(mundo):
    trocar_no_json(mundo / "relatorios/regras.json", "2026-01-01", "captura")
    with pytest.raises(ciclo.CicloRecusado, match="medidas na captura 2026-01-01"):
        lab.rodar(so_regras(mundo), lab.Fonte(CAPTURA, mundo), RODADAS)


def test_votacao_de_treino_sem_variaveis_e_recusada(pronto):
    t = pronto.variaveis["H3"]
    with pytest.raises(ValueError, match="1 votação.* de treino sem variáveis"):
        etapa(pronto, tabela=t[t["id_votacao"] != "v-010"]).treino("arvores")


def test_linha_de_treino_sem_variaveis_e_recusada_nas_regras(pronto):
    t = pronto.variaveis["H3"]
    segunda_metade = etapa(pronto, tabela=t[~((t["id_votacao"] == "v-050") & (t["id_deputado"] == 1))], numeros=(1,))
    with pytest.raises(ValueError, match="1 linha.* de treino sem variáveis"):
        segunda_metade.categoria_no_treino("regras", "partido")


def test_valor_do_recorte_que_nao_existe_para_a_execucao(mundo):
    registro = dataclasses.replace(so_regras(mundo), recorte=Recorte("partido", ("PT", "PTT")))
    with pytest.raises(ValueError, match="nunca tem o valor PTT"):
        lab.rodar(registro, lab.Fonte(CAPTURA, mundo), RODADAS)


def test_as_linhas_de_treino_das_arvores_vao_sempre_na_mesma_ordem(pronto):
    # com mais de 200 mil linhas o scikit-learn sorteia parte delas: a ordem decide o modelo
    t = pronto.variaveis["H3"]
    um, outro = (etapa(pronto, tabela=x).treino("arvores") for x in (t, t.sample(frac=1, random_state=3)))
    assert um.linhas.equals(um.linhas.sort_values(CHAVE).reset_index(drop=True))
    pd.testing.assert_frame_equal(um.linhas, outro.linhas)
    pd.testing.assert_frame_equal(um.entradas, outro.entradas)
    assert np.array_equal(um.sim, outro.sim)


def test_valor_do_recorte_que_nao_existe_e_erro(pronto):
    with pytest.raises(ValueError, match="nunca tem o valor PTT"):
        lab._conferir_valores(pronto.variaveis["H1"], Recorte("partido", ("PT", "PTT")), "H1")


@pytest.fixture()
def sinais_no_padrao():
    """Quem roda os testes pode ter ignorado os sinais (`nohup`)."""
    anteriores = {s: signal.signal(s, signal.SIG_DFL) for s in lab.SINAIS}
    yield
    for sinal, tratador in anteriores.items():
        signal.signal(sinal, tratador)


@pytest.mark.parametrize("como", ["erro", "ctrl-c", "SIGTERM", "SIGHUP"])
def test_a_falha_e_a_interrupcao_vao_ao_livro(mundo, monkeypatch, sinais_no_padrao, como):
    def trabalho(*_):
        assert [linha["evento"] for linha in livro(mundo)] == ["inicio"]  # antes de qualquer leitura
        if como == "erro":
            raise ValueError("quebrou aqui")
        if como == "ctrl-c":
            raise KeyboardInterrupt
        os.kill(os.getpid(), getattr(signal, como))
        raise AssertionError("o sinal não interrompeu")

    monkeypatch.setattr(lab, "rodar", trabalho)
    esperado = {"erro": ValueError, "ctrl-c": KeyboardInterrupt}.get(como, lab.Interrompida)
    with pytest.raises(esperado):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    assert [signal.getsignal(s) for s in lab.SINAIS] == [signal.SIG_DFL] * 2
    fim = livro(mundo)[-1]
    mensagem = {"erro": "quebrou aqui", "ctrl-c": ""}.get(como, como)
    assert (fim["evento"], fim["situacao"], fim["erro"]) == ("fim", "falhou", {"tipo": esperado.__name__, "mensagem": mensagem})


def test_interrompida_com_o_resultado_pronto_conta_como_concluida(mundo, monkeypatch):
    monkeypatch.setattr(lab, "rodar", lambda *_: ({}, []))
    gravar = lab._gravar_resultado

    def gravar_e_cair(*argumentos):
        gravar(*argumentos)
        raise KeyboardInterrupt

    monkeypatch.setattr(lab, "_gravar_resultado", gravar_e_cair)
    with pytest.raises(KeyboardInterrupt):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    assert livro(mundo)[-1]["situacao"] == "concluída" and livro(mundo)[-1]["erro"] is None


def pastas(raiz: Path) -> list[str]:
    return sorted(p.name for p in (raiz / "dados/previsoes" / CAPTURA).glob("ciclo-*"))


@pytest.fixture()
def rapido(mundo, monkeypatch) -> Path:
    """O mesmo repositório, com a medida trocada por uma que não calcula e devolve uma previsão de verdade."""
    regra_1 = rodada.ler(CAPTURA, 1, "H1", "regra-1", mundo / "dados/previsoes")
    monkeypatch.setattr(lab, "rodar", lambda *_: ({}, [(1, regra_1.assign(metodo="ciclo-2-x"))]))
    return mundo


def outro_clone(raiz: Path, nome: str) -> Path:
    """Clone do mesmo commit, ligado aos mesmos dados, como manda o LEIAME."""
    git(raiz.parent, "clone", "-q", str(raiz), nome)
    (raiz.parent / nome / "dados").symlink_to(raiz / "dados")
    return raiz.parent / nome


def test_o_segundo_clone_nao_mede_de_novo(rapido):
    segundo = outro_clone(rapido, "segundo")
    saida = lab.executar(2, CAPTURA, rapido, RODADAS)
    pasta = rapido / "dados/previsoes" / CAPTURA / "ciclo-2"
    antes = {a: a.read_bytes() for a in pasta.rglob("*") if a.is_file()}
    assert len(antes) == 2
    with pytest.raises(ciclo.CicloRecusado, match=f"clone: {rapido.resolve()}.*execucao: {saida['execucao']}"):
        lab.executar(2, CAPTURA, segundo, RODADAS)
    assert livro(segundo) == [] and not (segundo / "relatorios/ciclo-2.json").exists()
    assert {a: a.read_bytes() for a in pasta.rglob("*") if a.is_file()} == antes


def test_enquanto_um_mede_o_outro_e_recusado(rapido, monkeypatch):
    segundo, recusas = outro_clone(rapido, "segundo"), []

    def medir_e_tentar_de_novo(*_):
        um_segundo_depois(monkeypatch)
        for raiz in (rapido, segundo):
            with pytest.raises(ciclo.CicloRecusado, match="está sendo medido") as recusa:
                lab.executar(2, CAPTURA, raiz, RODADAS)
            recusas.append(recusa)
        return {}, []

    monkeypatch.setattr(lab, "rodar", medir_e_tentar_de_novo)
    lab.executar(2, CAPTURA, rapido, RODADAS)
    assert len(recusas) == 2 and [linha["evento"] for linha in livro(rapido)] == ["inicio", "fim"] and livro(segundo) == []


def test_a_trava_vem_antes_do_livro_e_do_dado(rapido, monkeypatch):
    vistas = []
    escrever = lab._escrever_no_livro
    monkeypatch.setattr(lab, "_escrever_no_livro", lambda linha, raiz: vistas.append((linha["evento"], pastas(rapido))) or escrever(linha, raiz))
    lab.executar(2, CAPTURA, rapido, RODADAS)
    assert vistas[0] == ("inicio", ["ciclo-2"])


def test_falha_apaga_as_previsoes_e_o_ciclo_pode_ser_repetido(rapido, monkeypatch):
    # disco cheio na hora do resultado: as previsões, que trazem o voto, já estavam gravadas
    vistas = []

    def disco_cheio(*_):
        vistas.extend(p.relative_to(rapido / "dados/previsoes" / CAPTURA).as_posix() for p in (rapido / "dados/previsoes" / CAPTURA / "ciclo-2").rglob("*.parquet"))
        raise OSError("disco cheio")

    with monkeypatch.context() as m:
        m.setattr(lab, "_gravar_resultado", disco_cheio)
        with pytest.raises(OSError, match="disco cheio"):
            lab.executar(2, CAPTURA, rapido, RODADAS)
    assert vistas == ["ciclo-2/provisoria/rodada-1/H1/ciclo-2-x.parquet"]  # nunca com o nome final antes do resultado
    fim = livro(rapido)[-1]
    falhou = rapido / "dados/previsoes" / CAPTURA / f"ciclo-2-falhou-{fim['execucao']}"
    assert pastas(rapido) == [falhou.name] and [a.name for a in falhou.rglob("*")] == ["execucao.json"]
    marca = json.loads((falhou / "execucao.json").read_text(encoding="utf-8"))
    assert marca["erro"] == fim["erro"] == {"tipo": "OSError", "mensagem": "disco cheio"} and marca["execucao"] == fim["execucao"]

    um_segundo_depois(monkeypatch)
    lab.executar(2, CAPTURA, rapido, RODADAS)
    assert [linha.get("situacao") for linha in livro(rapido)] == [None, "falhou", None, "concluída"] and set(pastas(rapido)) == {"ciclo-2", falhou.name}
    assert (rapido / "dados/previsoes" / CAPTURA / "ciclo-2/rodada-1/H1/ciclo-2-x.parquet").is_file()


def um_segundo_depois(monkeypatch) -> None:
    agora = lab._agora
    monkeypatch.setattr(lab, "_agora", lambda: agora() + pd.Timedelta(seconds=2).to_pytimedelta())


def falhar(raiz: Path, monkeypatch) -> dict:
    def quebrar(*_):
        raise ValueError("quebrou")

    with monkeypatch.context() as m:
        m.setattr(lab, "rodar", quebrar)
        with pytest.raises(ValueError, match="quebrou"):
            lab.executar(2, CAPTURA, raiz, RODADAS)
    return livro(raiz)[-1]


def test_registro_emendado_depois_de_falha_e_recusado(rapido, monkeypatch):
    segundo = outro_clone(rapido, "segundo")
    falhar(rapido, monkeypatch)
    um_segundo_depois(monkeypatch)
    for raiz, de_onde in ((rapido, "mudou desde a execução"), (segundo, "que falhou em")):  # pelo livro; pela marca em `dados`
        registrar(raiz, REGISTRO.replace("c = 0.5", "c = 0.9"))
        git(raiz, "add", "ciclos")
        git(raiz, "commit", "-q", "--amend", "-m", "emendado")
        git(raiz, "update-ref", "refs/remotes/origin/publico", "HEAD")
        with pytest.raises(ciclo.CicloRecusado, match=de_onde):
            lab.executar(2, CAPTURA, raiz, RODADAS)
    # com o mesmo registro, o outro clone pode repetir
    registrar(segundo)
    git(segundo, "commit", "-q", "--amend", "-m", "de volta", "ciclos")
    git(segundo, "update-ref", "refs/remotes/origin/publico", "HEAD")
    lab.executar(2, CAPTURA, segundo, RODADAS)


def test_registro_trocado_so_no_livro_e_recusado(rapido):
    # a pasta da falha pode ter sumido de `dados`: o livro basta
    (rapido / "relatorios/execucoes.jsonl").write_text(linha_do_livro(2, "inicio", sha256_do_registro="outro"), encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="mudou desde a execução"):
        lab.executar(2, CAPTURA, rapido, RODADAS)


def test_resultado_de_outra_execucao_nao_e_trocado_nem_vira_concluida(rapido, monkeypatch):
    alheio = json.dumps({"execucao": "ciclo-2-de-outro"})

    def outro_grava_antes(*_):
        (rapido / "relatorios/ciclo-2.json").write_text(alheio, encoding="utf-8")
        return {}, []

    monkeypatch.setattr(lab, "rodar", outro_grava_antes)
    with pytest.raises(FileExistsError):
        lab.executar(2, CAPTURA, rapido, RODADAS)
    assert (rapido / "relatorios/ciclo-2.json").read_text(encoding="utf-8") == alheio
    fim = livro(rapido)[-1]
    assert (fim["situacao"], fim["erro"]["tipo"], fim["resultado"]) == ("falhou", "FileExistsError", None)
    assert not list((rapido / "relatorios").glob("*.parcial"))


def test_livro_de_head_tem_de_ser_o_comeco_do_livro_em_disco(rapido):
    arquivo = rapido / "relatorios/execucoes.jsonl"
    em_head = linha_do_livro(4, "inicio") + linha_do_livro(4, "fim", situacao="falhou")
    arquivo.write_text(em_head, encoding="utf-8")
    em_commit(rapido)
    for texto in (None, "", linha_do_livro(4, "inicio"), linha_do_livro(5, "inicio") + em_head):
        arquivo.unlink(missing_ok=True) if texto is None else arquivo.write_text(texto, encoding="utf-8")
        with pytest.raises(ciclo.CicloRecusado, match="não começa pelo que está em commit"):
            lab.executar(2, CAPTURA, rapido, RODADAS)
    arquivo.write_text(em_head + linha_do_livro(5, "inicio"), encoding="utf-8")
    lab.executar(2, CAPTURA, rapido, RODADAS)


def test_resultado_em_commit_que_sumiu_do_disco_e_recusado(rapido):
    (rapido / "relatorios/ciclo-3.json").write_text("{}", encoding="utf-8")
    em_commit(rapido)
    (rapido / "relatorios/ciclo-3.json").unlink()
    with pytest.raises(ciclo.CicloRecusado, match="não está no disco: ciclo 3"):
        lab.executar(2, CAPTURA, rapido, RODADAS)


def test_livro_e_resultados_que_nao_batem_sao_recusados(rapido):
    resultado, arquivo = rapido / "relatorios/ciclo-3.json", rapido / "relatorios/execucoes.jsonl"
    resultado.write_text("{}", encoding="utf-8")  # resultado sem linha no livro
    with pytest.raises(ciclo.CicloRecusado, match="não batem: ciclo 3.*--fechar"):
        lab.executar(2, CAPTURA, rapido, RODADAS)
    resultado.unlink()
    arquivo.write_text(linha_do_livro(3, "fim", situacao="concluída"), encoding="utf-8")  # concluída sem resultado
    with pytest.raises(ciclo.CicloRecusado, match="não batem: ciclo 3"):
        lab.executar(2, CAPTURA, rapido, RODADAS)
    assert pastas(rapido) == []


def morrer_depois_de_gravar(raiz: Path, monkeypatch) -> dict:
    """O que fica de um SIGKILL entre o resultado e a linha do fim."""
    with monkeypatch.context() as m:
        m.setattr(lab, "_promover", lambda pasta: None)
        saida = lab.executar(2, CAPTURA, raiz, RODADAS)
    arquivo = raiz / "relatorios/execucoes.jsonl"
    arquivo.write_text(arquivo.read_text(encoding="utf-8").split("\n")[0] + "\n", encoding="utf-8")
    return saida


def test_fechar_escreve_a_linha_que_faltou_e_nao_mede(rapido, monkeypatch):
    saida = morrer_depois_de_gravar(rapido, monkeypatch)
    inicio = (rapido / "relatorios/execucoes.jsonl").read_text(encoding="utf-8")
    resultado = (rapido / "relatorios/ciclo-2.json").read_bytes()
    monkeypatch.setattr(lab, "rodar", lambda *_: pytest.fail("fechar não mede"))
    fim = lab.fechar(2, rapido)
    texto = (rapido / "relatorios/execucoes.jsonl").read_text(encoding="utf-8")
    assert texto.startswith(inicio) and livro(rapido)[1:] == [fim] and lab.ciclos_concluidos(lab.ler_livro_de_execucoes(rapido)) == [2]
    assert set(fim) == {*CAMPOS_DO_FIM, "fechada_depois"} and fim["fechada_depois"] is True and fim["duracao_em_segundos"] is None
    assert (fim["execucao"], fim["situacao"], fim["sha256_do_resultado"]) == (saida["execucao"], "concluída", hashlib.sha256(resultado).hexdigest())
    assert (rapido / "relatorios/ciclo-2.json").read_bytes() == resultado
    assert (rapido / "dados/previsoes" / CAPTURA / "ciclo-2/rodada-1/H1/ciclo-2-x.parquet").is_file()  # as previsões ganham o nome final
    with pytest.raises(ciclo.CicloRecusado, match="já tem execução concluída"):
        lab.fechar(2, rapido)


def test_fechar_so_a_execucao_que_gravou_o_resultado(rapido, monkeypatch):
    with pytest.raises(ciclo.CicloRecusado, match="não existe"):
        lab.fechar(2, rapido)
    morrer_depois_de_gravar(rapido, monkeypatch)
    trocar_no_json(rapido / "relatorios/ciclo-2.json", "ciclo-2-de-outro", "execucao")
    antes = livro(rapido)
    with pytest.raises(ciclo.CicloRecusado, match="não é de nenhuma execução"):
        lab.fechar(2, rapido)
    # a execução do resultado já tem fim, e ele diz que falhou
    linhas = linha_do_livro(2, "inicio", execucao="ciclo-2-de-outro") + linha_do_livro(2, "fim", execucao="ciclo-2-de-outro", situacao="falhou")
    with open(rapido / "relatorios/execucoes.jsonl", "a", encoding="utf-8") as arquivo:
        arquivo.write(linhas)
    with pytest.raises(ciclo.CicloRecusado, match="não é de nenhuma execução"):
        lab.fechar(2, rapido)
    assert len(livro(rapido)) == len(antes) + 2


def test_o_registro_e_lido_uma_vez_so(rapido, monkeypatch):
    def mudar_no_meio(*_):
        registrar(rapido, REGISTRO.replace("c = 0.5", "c = 0.9"))
        return {}, []

    monkeypatch.setattr(lab, "rodar", mudar_no_meio)
    registro = lab.executar(2, CAPTURA, rapido, RODADAS)["registro"]
    assert registro["conteudo"] == tomllib.loads(REGISTRO) and registro["sha256"] == hashlib.sha256(REGISTRO.encode()).hexdigest()


def test_separador_de_linha_dentro_da_mensagem_nao_quebra_o_livro(rapido, monkeypatch):
    def quebrar(*_):
        raise ValueError("a\u2028b\x85c\nd")

    with monkeypatch.context() as m:
        m.setattr(lab, "rodar", quebrar)
        with pytest.raises(ValueError):
            lab.executar(2, CAPTURA, rapido, RODADAS)
    assert lab.ler_livro_de_execucoes(rapido)[-1]["erro"]["mensagem"] == "a\u2028b\x85c\nd"
    um_segundo_depois(monkeypatch)
    lab.executar(2, CAPTURA, rapido, RODADAS)


@pytest.mark.parametrize("ruim", ["{}", "[]", "1", '{"evento": "inicio"}', "", "{", '{"evento": "fim", "ciclo": 2}'])
def test_linha_do_livro_fora_do_contrato_e_recusada(tmp_path, ruim):
    (tmp_path / "relatorios").mkdir()
    (tmp_path / "relatorios/execucoes.jsonl").write_text(linha_do_livro(3, "inicio") + ruim + "\n", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="linha 2"):
        lab.ler_livro_de_execucoes(tmp_path)


def linha_do_livro(numero: int, evento: str, **mais) -> str:
    campos = CAMPOS_DO_INICIO if evento == "inicio" else CAMPOS_DO_FIM
    linha = {**dict.fromkeys(campos), "execucao": f"ciclo-{numero}-20270101T000000Z", "evento": evento, "ciclo": numero, "quando": "2027-01-01T00:00:00+00:00", **mais}
    return json.dumps(linha, ensure_ascii=False) + "\n"


def test_as_contagens_saem_do_livro_e_ele_so_cresce(mundo, monkeypatch):
    # antes deste: o 3 concluiu, com dois candidatos em um horizonte; o 4 só falhou
    registrar(mundo, REGISTRO.replace("numero = 2", "numero = 3").replace('["H1", "H3"]', '["H3"]'), 3)
    registrar(mundo, REGISTRO.replace("numero = 2", "numero = 4"), 4)
    em_commit(mundo)
    comeco = linha_do_livro(3, "inicio") + linha_do_livro(3, "fim", situacao="concluída") + linha_do_livro(4, "inicio") + linha_do_livro(4, "fim", situacao="falhou")
    (mundo / "relatorios/execucoes.jsonl").write_text(comeco, encoding="utf-8")
    (mundo / "relatorios/ciclo-3.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(lab, "rodar", lambda *_: ({}, []))
    saida = lab.executar(2, CAPTURA, mundo, RODADAS)
    assert (saida["usos_anteriores_da_rodada_3"], saida["comparacoes_ate_aqui"]) == (1 + 1, 6 + 2 * 1 + 2 * 2)
    texto = (mundo / "relatorios/execucoes.jsonl").read_text(encoding="utf-8")
    assert texto.startswith(comeco) and len(texto.splitlines()) == 6


def test_livro_pela_metade_e_recusado(mundo):
    for texto in ('{"execucao": "ciclo-2', linha_do_livro(3, "inicio").rstrip("\n")):
        (mundo / "relatorios/execucoes.jsonl").write_text(texto, encoding="utf-8")
        with pytest.raises(ciclo.CicloRecusado, match="execucoes.jsonl"):
            lab.executar(2, CAPTURA, mundo, RODADAS)
        assert (mundo / "relatorios/execucoes.jsonl").read_text(encoding="utf-8") == texto


def test_recusa_antes_do_inicio_nao_vai_ao_livro(mundo):
    (mundo / "relatorios/regras.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ciclo.CicloRecusado, match="decide os números"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    assert livro(mundo) == []


# ---------------------------------------------------------------------------------------
# Só o campeão, e a linha de comando
# ---------------------------------------------------------------------------------------


def test_so_o_campeao_nao_escreve_nada(mundo):
    antes = arquivos(mundo)
    linhas = list(lab.conferir_campeoes(CAPTURA, HORIZONTES, mundo, RODADAS))
    assert [(x["horizonte"], x["rodada"], x["igual"]) for x in linhas] == [(h, r, True) for h in HORIZONTES for r in (1, 2, 3)]
    medido = json.loads((mundo / "relatorios/regras.json").read_text(encoding="utf-8"))
    for x in linhas:
        do_horizonte = medido["rodadas"][f"rodada-{x['rodada']}"][x["horizonte"]]
        assert x["melhor_regra"]["metodo"] == do_horizonte["melhor_regra"]
    com_variaveis = list(lab.conferir_campeoes(CAPTURA, HORIZONTES, mundo, RODADAS, com_variaveis=True))
    assert [(x["horizonte"], x["rodada"], x["metodo"]) for x in com_variaveis if x["horizonte"] == "H1"][3:] == [("H1", 1, "modelo-arvores"), ("H1", 2, "modelo-arvores")]
    assert len(com_variaveis) == 3 + 2 + 3 and all(x["igual"] for x in com_variaveis)  # em H3 o campeão já são elas
    assert arquivos(mundo) == antes


@pytest.mark.parametrize("igual, codigo", [(True, 0), (False, 1), (None, 0)])
def test_comando_campeao_sai_com_1_se_diferir(monkeypatch, capsys, igual, codigo):
    from lab import __main__ as principal

    linha = {"rodada": 2, "horizonte": "H3", "metodo": "modelo-arvores", "obtido": 0.2, "publicado": 0.2, "igual": igual, "melhor_regra": {"metodo": "regra-8", "log_loss": 0.3}, "segundos": 1.0}
    pedidos = []
    monkeypatch.setattr(lab, "conferir_campeoes", lambda captura, horizontes, com_variaveis: pedidos.append((horizontes, com_variaveis)) or [linha])
    monkeypatch.setattr("sys.argv", ["lab", "laboratorio", "--campeao", "--horizonte", "H3", "--variaveis"])
    with pytest.raises(SystemExit) as saida:
        principal.main()
    assert saida.value.code == codigo and pedidos == [(["H3"], True)]
    assert "0.200000" in capsys.readouterr().out


@pytest.mark.parametrize("argumentos, mensagem", [(["99"], "recusado: ciclos/ciclo-99.toml não existe"), ([], "uso"), (["2", "--campeao"], "uso"), (["2", "--horizonte", "H3"], "uso"), (["2", "--variaveis"], "uso"), (["2", "--fechar", "2"], "uso"), (["--fechar", "2"], "não existe")])
def test_comando_laboratorio_recusa(monkeypatch, tmp_path, argumentos, mensagem):
    from lab import __main__ as principal

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["lab", "laboratorio", *argumentos])
    with pytest.raises(SystemExit, match=mensagem):
        principal.main()


# ---------------------------------------------------------------------------------------
# O alvo de participação
# ---------------------------------------------------------------------------------------

REGISTRO_P = """
numero = 2
pergunta = "Quem registra?"
o_que_se_espera = "O candidato vence."
ressalvas = "Dado de mentira."
alvo = "participacao"
horizontes = ["H1", "H3"]
descricoes = ["tipo_proposicao"]

[recorte]
variavel = "partido"
valores = ["PT", "PL"]

[[candidatos]]
nome = "poucas-arvores"
familia = "arvores"
entradas = "todas"
sem = ["dep_votos"]
treino = "recorte"

[candidatos.parametros]
taxa_de_aprendizado = 0.1
arvores = 5
folhas = 4
minimo_por_folha = 5

[[candidatos]]
nome = "regras-separadas"
familia = "regras"
entradas = [1, 2, 4]
separado_por = "partido"
minimo_por_grupo = 20

[candidatos.parametros]
c = 0.5
"""
_ARVORES_P: dict = {}


@pytest.fixture()
def mundo_p(pronta, tmp_path) -> Path:
    """O mundo de `test_participacao.py` como repositório, com um ciclo de participação registrado. Não há arquivo de prova nenhum."""
    if not _ARVORES_P:
        for r in RODADAS_P[:2]:
            for h in HORIZONTES:
                regra_1 = ciclo.ler_regras(CAPTURA, r, h, pronta.raiz / "dados/previsoes")["regra-1"]
                p = ciclo.ajustar_arvores(pronta.base, r, h, pronta.variaveis[h])[0].prever(ciclo._linhas_do_teste(pronta.variaveis[h], regra_1, h))
                perda = round(ciclo._log_loss(ciclo.montar_previsoes("modelo-arvores", p, regra_1)), 6)
                _ARVORES_P.setdefault(f"rodada-{r.numero}", {})[h] = {"candidatos": {"modelo-arvores": {"log_loss": perda}}}
    raiz = tmp_path / "clone"
    shutil.copytree(pronta.raiz, raiz)
    placar_das_regras.gravar({"rodadas": _ARVORES_P}, raiz / "relatorios/ciclo-1.json")
    (raiz / ".gitignore").write_text("/dados/\n", encoding="utf-8")
    registrar(raiz, REGISTRO_P)
    git(raiz, "init", "-q")
    em_commit(raiz, "registro")
    return raiz


def etapa_p(pronta, r=RODADAS_P[0], h="H3", base=None, gravadas=None, **mudancas) -> lab.Etapa:
    gravadas = gravadas or participacao.ler_regras(CAPTURA, r, h, pronta.raiz / "dados/previsoes")
    das_regras = {n: participacao.na_forma_do_voto(t) for n, t in gravadas.items()}
    return dataclasses.replace(lab.Etapa(base or pronta.base, r, h, das_regras, pronta.variaveis[h], (), "participacao", gravadas["regra-p1"]["voto"]), **mudancas)


REGRAS_P = dict(entradas=(1, 2, 3, 4, 5), parametros={"c": 1.0})


def so_h1(mundo: Path) -> Ciclo:
    registro = lab.ler_registro(2, mundo)
    return dataclasses.replace(registro, horizontes=("H1",), candidatos=registro.candidatos[1:])


def test_registro_de_participacao(tmp_path):
    registrar(tmp_path, REGISTRO_P)
    registro = lab.ler_registro(2, tmp_path)
    assert registro.alvo == "participacao"
    arvores, regras = registro.candidatos
    assert lab.entradas_do_horizonte(regras, "H1", "participacao") == (1, 2) and lab.entradas_do_horizonte(regras, "H3", "participacao") == (1, 2, 4)
    assert lab._colunas(regras, "H3", "participacao") == ["regra-p1", "regra-p2", "regra-p4"]
    assert "dep_votos" not in lab._colunas(arvores, "H1", "participacao")
    for antes, depois, mensagem in (
        (REGRAS, 'nome = "regra-p1"', "nome de uma regra P"),
        (REGRAS, 'nome = "regra-p5"', "nome de uma regra P"),
        (REGRAS, 'nome = "modelo-regras"', "nome do campeão"),
        ("[1, 2, 4]", "[1, 6]", "horizonte nenhum: 6"),
        ("[1, 2, 4]", "[4]", "nenhuma em H1"),
    ):
        registrar(tmp_path, REGISTRO_P.replace(antes, depois))
        with pytest.raises(ciclo.CicloRecusado, match=mensagem):
            lab.ler_registro(2, tmp_path)
    # a regra 8 existe no voto e não aqui; e o voto continua a aceitar o nome
    registrar(tmp_path, REGISTRO.replace(REGRAS, 'nome = "regra-p1"'))
    assert lab.ler_registro(2, tmp_path).candidatos[1].entradas == (1, 2, 3, 8)
    igual = REGISTRO_P[REGISTRO_P.rindex("[[candidatos]]"):].replace("regras-separadas", "outro-nome").replace("[1, 2, 4]", '"todas"\nsem = [3, 5]')
    registrar(tmp_path, REGISTRO_P + igual)
    with pytest.raises(ciclo.CicloRecusado, match="mesmo candidato"):
        lab.ler_registro(2, tmp_path)


def test_a_regressao_da_participacao_so_recebe_regras_p():
    modelo = lab._novo(candidato("regras", parametros={"c": 0.25}), "participacao")
    assert isinstance(modelo, modelos.ModeloRegras) and modelo.c == 0.25
    for colunas in (["regra-1"], ["regra-p1", "voto"], ["regra-p6"], []):
        with pytest.raises(ValueError, match="só recebe probabilidades de regras P"):
            modelo.ajustar(pd.DataFrame({c: [0.5, 0.5] for c in colunas}), np.array([0, 1]))


def test_execucao_de_participacao(mundo_p, pronta):
    antes = arquivos(mundo_p)
    lab.executar(2, CAPTURA, mundo_p, RODADAS_P)
    saida = json.loads((mundo_p / "relatorios/ciclo-2.json").read_text(encoding="utf-8"))
    assert saida["conferencia_do_campeao"] == lab.SEM_CAMPEAO and "taxa de registro" in saida["como_ler"]
    das_variaveis = saida["conferencia_das_variaveis"]
    assert {h: (d["pelo_campeao"], set(d["rodadas"]), d["limite"]) for h, d in das_variaveis.items()} == {h: (False, {"rodada-1", "rodada-2"}, lab.LIMITE_NA_PARTICIPACAO) for h in HORIZONTES}
    assert all(c["igual"] and c["metodo"] == "modelo-arvores" for d in das_variaveis.values() for c in d["rodadas"].values())
    lidos = saida["arquivos_lidos"]
    assert {f"dados/previsoes/{CAPTURA}/participacao/rodada-{r}/{h}/regra-p{n}.parquet" for r in (1, 2, 3) for h, ns in (("H1", (1, 2)), ("H3", (1, 2, 3, 4, 5))) for n in ns} <= set(lidos)
    assert all(h == hashlib.sha256(antes[n]).hexdigest() for n, h in lidos.items())

    pasta = mundo_p / "dados/previsoes" / CAPTURA / "ciclo-2"
    for r in RODADAS_P:
        for h in HORIZONTES:
            bloco = saida["rodadas"][f"rodada-{r.numero}"][h]
            assert {a.stem for a in (pasta / f"rodada-{r.numero}" / h).iterdir()} == {"ciclo-2-poucas-arvores", "ciclo-2-regras-separadas"}
            gravadas = participacao.ler_regras(CAPTURA, r, h, pronta.raiz / "dados/previsoes")
            no_recorte = lambda t: t[t["partido"].isin(["PT", "PL"])]
            conta = lambda t: float(-np.log(np.where(t["voto"].isin(["Sim", "Não"]), t["p_registra"], 1 - t["p_registra"])).mean())
            # a referência é a melhor regra P nas linhas do recorte, com quem não votou dentro da conta
            perdas = {n: conta(no_recorte(t)) for n, t in gravadas.items()}
            assert bloco["concorrentes_a_referencia"] == pytest.approx({n: round(p, 6) for n, p in perdas.items()})
            assert bloco["referencia"]["metodo"] == min(perdas, key=perdas.get) and bloco["campeao"] is None
            quantas = len(no_recorte(gravadas["regra-p1"]))
            assert (bloco["onde_e_medido"]["votos"], bloco["onde_e_medido"]["dias"]) == (quantas, no_recorte(gravadas["regra-p1"])["dia"].nunique())
            for nome, dele in bloco["candidatos"].items():
                p = pd.read_parquet(pasta / f"rodada-{r.numero}" / h / f"ciclo-2-{nome}.parquet")
                assert list(p.columns) == list(participacao.COLUNAS) and set(p["metodo"]) == {dele["metodo"]} == {f"ciclo-2-{nome}"}
                iguais = [*CHAVE, "voto", "dia", "partido"]
                pd.testing.assert_frame_equal(p[iguais], gravadas["regra-p1"][iguais])  # o voto gravado é o da tabela de votos
                assert dele["medidas"] == json.loads(json.dumps(participacao.resumo(participacao.na_forma_do_voto(no_recorte(p)))))
                assert dele["medidas"]["geral"]["log_loss"]["valor"] == pytest.approx(conta(no_recorte(p)), abs=1e-6)
                assert dele["contra_o_campeao"] is None and dele["comparacao"]["referencia"] == dele["contra_a_melhor_regra"]["referencia"] == bloco["referencia"]["metodo"]
                assert not {"divergencia", "placar", "votacoes_disputadas"} & set(dele["medidas"])
            for d in bloco["descricoes"].values():
                assert d["campeao"] is None and d["diferenca_total_de_log_loss"] is None and sum(v["votos"] for v in d["valores"].values()) == len(gravadas["regra-p1"])
                assert all(v["log_loss_do_campeao"] is None and v["contribuicao_em_log_loss"] is None and v["log_loss_da_melhor_regra"] > 0 for v in d["valores"].values())
    ajuste = saida["rodadas"]["rodada-1"]["H3"]["candidatos"]["regras-separadas"]["ajuste"]
    assert ajuste["entradas"] == ["regra-p1", "regra-p2", "regra-p4"] and set(ajuste["coeficientes"]["geral"]) == {"regra-p1", "regra-p2", "regra-p4", "constante"}
    assert [linha.get("situacao") for linha in livro(mundo_p)] == [None, "concluída"]
    agora = arquivos(mundo_p)
    assert {n: agora[n] for n in antes} == antes
    with pytest.raises(ciclo.CicloRecusado, match="já foi medido"):
        lab.executar(2, CAPTURA, mundo_p, RODADAS_P)


def test_o_treino_da_participacao_tem_todas_as_linhas(pronta):
    r = RODADAS_P[0]
    votos = pronta.tabelas["votos"].set_index(CHAVE)["voto"]
    desfecho = lambda linhas: [int(votos.get(chave) in ("Sim", "Não")) for chave in zip(linhas["id_votacao"], linhas["id_deputado"])]
    treino = etapa_p(pronta).treino("arvores")
    assert len(treino.linhas) == 3 * len(rodada.votacoes_do_periodo(pronta.base, r.treino)) == treino.ajuste["linhas_do_periodo"]
    assert treino.sim.tolist() == desfecho(treino.linhas) and 0 < treino.sim.sum() < len(treino.sim)
    assert treino.linhas.equals(treino.linhas.sort_values(CHAVE).reset_index(drop=True))
    # nas regras: contadas na primeira metade, linhas só da segunda
    metades, das_regras = ciclo.partir_treino(pronta.base, r), etapa_p(pronta).treino("regras")
    assert set(das_regras.linhas["id_votacao"]) == set(rodada.votacoes_do_periodo(pronta.base, metades.teste))
    assert len(das_regras.linhas) == 3 * das_regras.linhas["id_votacao"].nunique() and das_regras.sim.tolist() == desfecho(das_regras.linhas)
    primeira = participacao.linhas_do_periodo(pronta.base, pronta.variaveis["H3"], metades.treino, "H3")
    assert set(das_regras.entradas["regra-p1"]) == {(sum(desfecho(primeira)) + 1) / (len(primeira) + 2)}
    assert (das_regras.ajuste["regras_contadas_em"], das_regras.ajuste["ajustado_em"]) == (list(metades.treino), list(metades.teste))


def test_o_desfecho_do_teste_nao_chega_a_candidato_de_participacao(pronta):
    r = RODADAS_P[0]
    gravadas = participacao.ler_regras(CAPTURA, r, "H3", pronta.raiz / "dados/previsoes")
    trocadas = {n: t.assign(voto=np.where(t["voto"].isin(["Sim", "Não"]), "Obstrução", "Sim")) for n, t in gravadas.items()}
    de = lambda periodo: sem_registro_em(pronta.tabelas, set(rodada.votacoes_do_periodo(pronta.base, periodo)))
    antes, depois, outro_treino = etapa_p(pronta), etapa_p(pronta, base=de(r.teste), gravadas=trocadas), etapa_p(pronta, base=de(r.treino))
    for c in (candidato(), candidato("regras", **REGRAS_P), candidato(separado_por="partido", minimo_por_grupo=10), candidato("regras", **REGRAS_P, separado_por="partido", minimo_por_grupo=10)):
        a, b, outra = (lab.prever(e, c, "m")[0] for e in (antes, depois, outro_treino))
        assert np.array_equal(a["p_sim"].to_numpy(), b["p_sim"].to_numpy()) and not np.array_equal(a["p_sim"].to_numpy(), outra["p_sim"].to_numpy())
        assert ciclo._log_loss(a) != ciclo._log_loss(b)
        assert "voto" not in antes.entradas_do_teste(c.familia)


def test_treino_no_recorte_na_participacao(pronta):
    recorte = Recorte("partido", ("PSDB",))
    for familia, mais in (("arvores", {}), ("regras", REGRAS_P)):
        e = etapa_p(pronta)
        _, tudo = lab.prever(e, candidato(familia, **mais), "m", recorte)
        _, so_dele = lab.prever(e, candidato(familia, treino="recorte", **mais), "m", recorte)
        assert so_dele["votos"] * 3 == tudo["votos"] == len(e.treino(familia).linhas)


def test_minimo_de_dias_na_participacao_conta_dias_com_linha(pronta, monkeypatch):
    # ninguém registra nada nas votações de teste, menos em uma: no alvo do voto haveria um dia só
    gravadas = participacao.ler_regras(CAPTURA, RODADAS_P[0], "H3", pronta.raiz / "dados/previsoes")
    uma = gravadas["regra-p1"]["id_votacao"].iloc[0]
    quase = {n: t.assign(voto=np.where(t["id_votacao"] == uma, "Sim", "Obstrução")) for n, t in gravadas.items()}
    e = etapa_p(pronta, gravadas=quase)
    registro = dataclasses.replace(SEM_RECORTE, alvo="participacao")
    onde = lab.onde_e_medido(e, None)
    assert (onde.dias, onde.votos) == (6, len(e.regra_1))
    bom = {"bom": (com_probabilidade(e, "ciclo-2-bom", 0.99), {})}
    for minimo, tem in ((6, True), (7, False)):
        monkeypatch.setattr(lab, "MINIMO_DE_DIAS", minimo)
        saida = lab.medir(e, registro, onde, None, bom)
        assert saida["onde_e_medido"]["tem_veredito"] is tem and (saida["candidatos"]["bom"]["veredito"] == SEM_VEREDITO) is not tem


def test_regras_p_que_nao_sao_as_do_relatorio_sao_recusadas(mundo_p):
    trocar_no_json(mundo_p / MEDIDAS_DA_PARTICIPACAO, 0.123456, "rodadas", "rodada-2", "H1", "regras", "regra-p2", "geral", "log_loss", "valor")
    with pytest.raises(ValueError, match="rodada 2, H1: regra-p2.*0.123456.*rode `make participacao`"):
        lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), RODADAS_P)


def test_regras_p_de_outra_captura_ou_nunca_medidas_sao_recusadas(mundo_p):
    trocar_no_json(mundo_p / MEDIDAS_DA_PARTICIPACAO, "2026-01-01", "captura")
    with pytest.raises(ciclo.CicloRecusado, match="regras P foram medidas na captura 2026-01-01"):
        lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), RODADAS_P)
    (mundo_p / MEDIDAS_DA_PARTICIPACAO).unlink()
    with pytest.raises(ciclo.CicloRecusado, match="rode `make participacao` antes"):
        lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), RODADAS_P)


def test_regras_p_de_outras_votacoes_de_teste_sao_recusadas(mundo_p):
    curta = previsao.Rodada(1, RODADAS_P[0].treino, ("2023-07-01", "2023-07-05"))
    with pytest.raises(ValueError, match="não são das votações de teste"):
        lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), (curta,))


def test_variaveis_trocadas_sao_acusadas_na_participacao(mundo_p, pronta):
    t = pronta.variaveis["H1"]
    # a variável das regras P, só na rodada 3, onde não há número publicado das árvores
    do_teste = t["id_votacao"].isin(rodada.votacoes_do_periodo(pronta.base, RODADAS_P[2].teste))
    variaveis.gravar(t.assign(dep_participacao=t["dep_participacao"].where(~do_teste, 0.05)), CAPTURA, mundo_p / "dados/variaveis")
    with pytest.raises(ValueError, match="rodada 3, H1: regra-p2, refeita com as variáveis"):
        lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), RODADAS_P)
    # outra variável qualquer: quem acusa são as árvores do ciclo 1, no alvo do voto
    g = np.random.default_rng(1)
    variaveis.gravar(t.assign(dep_taxa_sim=g.random(len(t)), part_taxa_sim_no_tipo=g.random(len(t)), dep_votos=g.random(len(t))), CAPTURA, mundo_p / "dados/variaveis")
    registro = dataclasses.replace(lab.ler_registro(2, mundo_p), horizontes=("H1",))
    with pytest.raises(lab.CampeaoNaoReproduzido, match="H1: as variáveis não são as do ciclo 1"):
        lab.rodar(registro, lab.Fonte(CAPTURA, mundo_p), RODADAS_P)
    # sem candidato de árvores, o resultado diz o que ficou sem conferir
    saida, _ = lab.rodar(so_h1(mundo_p), lab.Fonte(CAPTURA, mundo_p), RODADAS_P)
    assert saida["conferencia_das_variaveis"] == {"H1": {"pelo_campeao": False, "limite": lab.SEM_ARVORES_NA_PARTICIPACAO, "rodadas": {}}}


@pytest.mark.parametrize("alvo", ["voto", "participacao"])
def test_descricao_sai_so_nos_horizontes_em_que_a_variavel_existe(pronto, pronta, tmp_path, alvo):
    texto = {"voto": REGISTRO, "participacao": REGISTRO_P}[alvo].replace('["H1", "H3"]', '["H2", "H3"]').replace('["tipo_proposicao"]', '["tipo_proposicao", "orientacao_do_partido"]')
    registrar(tmp_path, texto)
    registro = lab.ler_registro(2, tmp_path)
    assert registro.descricoes == ("tipo_proposicao", "orientacao_do_partido")
    for h in ("H1", "H3") if alvo == "voto" else ("H2", "H3"):
        e = etapa(pronto, h=h) if alvo == "voto" else etapa_p(pronta, h=h)
        campeao = (com_probabilidade(e, CAMPEOES["voto", h].nome, 0.6), {}) if alvo == "voto" else None
        saida = lab.medir(e, registro, lab.onde_e_medido(e, registro.recorte), campeao, {"c": (com_probabilidade(e, "ciclo-2-c", 0.7), {})})
        assert set(saida["descricoes"]) == {"partido", "tipo_proposicao", *(["orientacao_do_partido"] if h == "H3" else [])}
    # o recorte e a separação continuam a pedir a variável em todos os horizontes
    for antes, depois in (('variavel = "partido"', 'variavel = "orientacao_do_partido"'), ('separado_por = "partido"', 'separado_por = "orientacao_do_partido"')):
        registrar(tmp_path, texto.replace(antes, depois))
        with pytest.raises(ciclo.CicloRecusado, match="não existe em H2"):
            lab.ler_registro(2, tmp_path)


# ---------------------------------------------------------------------------------------
# O alvo do placar: o registro. O percurso está em `test_placar.py`
# ---------------------------------------------------------------------------------------

REGISTRO_DO_PLACAR = """
numero = 2
pergunta = "Dá para cobrir 95%?"
o_que_se_espera = "Algum método cobre."
ressalvas = "Dado de mentira."
alvo = "placar"
horizontes = ["H1", "H3"]

[[candidatos]]
nome = "fixo"
familia = "conforme"
parametros = {}

[[candidatos]]
nome = "por-faixa"
familia = "conforme-por-faixa"
parametros = { minimo_por_faixa = 50 }
"""


def test_registro_do_placar(tmp_path):
    registrar(tmp_path, REGISTRO_DO_PLACAR)
    registro = lab.ler_registro(2, tmp_path)
    assert (registro.alvo, registro.recorte, registro.descricoes) == ("placar", None, ())
    assert registro.candidatos == (Candidato("fixo", "conforme", (), {}), Candidato("por-faixa", "conforme-por-faixa", (), {"minimo_por_faixa": 50}))
    for valor in (20, 10000):
        registrar(tmp_path, REGISTRO_DO_PLACAR.replace("= 50", f"= {valor}"))
        assert lab.ler_registro(2, tmp_path).candidatos[1].parametros == {"minimo_por_faixa": valor}


FIXO = 'nome = "fixo"\nfamilia = "conforme"\nparametros = {}'
RECUSAS_DO_PLACAR = {
    "entradas": (FIXO, FIXO + '\nentradas = "todas"', "desconhecida: entradas"),
    "sem": (FIXO, FIXO + "\nsem = []", "desconhecida: sem"),
    "treino": (FIXO, FIXO + '\ntreino = "tudo"', "desconhecida: treino"),
    "separado_por": (FIXO, FIXO + '\nseparado_por = ""', "desconhecida: separado_por"),
    "minimo_por_grupo": (FIXO, FIXO + "\nminimo_por_grupo = 0", "desconhecida: minimo_por_grupo"),
    "sem parametros": (FIXO, FIXO.replace("\nparametros = {}", ""), "falta parametros"),
    "familia do voto": ('"conforme"', '"arvores"', "família 'arvores' desconhecida no alvo do placar"),
    "familia que nao e texto": ('"conforme"', "[1]", "desconhecida no alvo do placar"),
    "parametro a mais": ("parametros = {}", "parametros = { minimo_por_faixa = 50 }", "exatamente nada"),
    "falta o minimo": ("{ minimo_por_faixa = 50 }", "{}", "exatamente minimo_por_faixa"),
    "parametros que nao sao tabela": ("parametros = {}", "parametros = []", "exatamente nada"),
    "minimo pequeno": ("= 50", "= 19", "inteiro de 20 a 10000"),
    "minimo grande": ("= 50", "= 10001", "inteiro de 20 a 10000"),
    "minimo com casa decimal": ("= 50", "= 50.0", "inteiro de 20 a 10000"),
    "minimo logico": ("= 50", "= true", "inteiro de 20 a 10000"),
    "nome da referencia": ('"fixo"', '"independente"', "nome de uma referência"),
    "nome da outra referencia": ('"fixo"', '"sem-modelo"', "nome de uma referência"),
    "nome do campeao": ('"fixo"', '"modelo-regras"', "nome do campeão"),
    "nome com maiuscula": ('"fixo"', '"Fixo"', "minúsculas"),
    "recorte": ('alvo = "placar"', 'alvo = "placar"\nrecorte = { variavel = "partido", valores = ["PT"] }', "recorte: não existe no alvo do placar"),
    "descricoes": ('alvo = "placar"', 'alvo = "placar"\ndescricoes = []', "descricoes: não existe no alvo do placar"),
}


@pytest.mark.parametrize("motivo", RECUSAS_DO_PLACAR)
def test_registro_do_placar_recusado(tmp_path, motivo):
    antes, depois, mensagem = RECUSAS_DO_PLACAR[motivo]
    assert REGISTRO_DO_PLACAR.count(antes) == 1
    registrar(tmp_path, REGISTRO_DO_PLACAR.replace(antes, depois))
    with pytest.raises(ciclo.CicloRecusado, match=mensagem):
        lab.ler_registro(2, tmp_path)


def test_candidatos_iguais_do_placar_e_familias_do_placar_nos_outros_alvos_sao_recusados(tmp_path):
    copia = REGISTRO_DO_PLACAR[REGISTRO_DO_PLACAR.rindex("[[candidatos]]"):].replace("por-faixa\"\nfamilia", "outro\"\nfamilia")
    registrar(tmp_path, REGISTRO_DO_PLACAR + copia)
    with pytest.raises(ciclo.CicloRecusado, match="por-faixa e outro são o mesmo candidato"):
        lab.ler_registro(2, tmp_path)
    registrar(tmp_path, REGISTRO_DO_PLACAR + copia.replace("= 50", "= 51"))
    assert len(lab.ler_registro(2, tmp_path).candidatos) == 3
    registrar(tmp_path, REGISTRO.replace('familia = "regras"', 'familia = "conforme"'))
    with pytest.raises(ciclo.CicloRecusado, match="família 'conforme' desconhecida"):
        lab.ler_registro(2, tmp_path)


def test_recusa_do_registro_do_placar_nao_chega_a_trava(mundo):
    registrar(mundo, REGISTRO_DO_PLACAR.replace(FIXO, FIXO + "\nsem = []").replace("numero = 2", "numero = 3"), 3)
    em_commit(mundo)
    with pytest.raises(ciclo.CicloRecusado, match="desconhecida: sem"):
        lab.executar(3, CAPTURA, mundo, RODADAS)
    assert livro(mundo) == [] and pastas(mundo) == []
