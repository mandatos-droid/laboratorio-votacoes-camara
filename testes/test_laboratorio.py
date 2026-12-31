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

from lab import canonico, ciclo, medidas, modelos, placar_das_regras, previsao, rodada, tempo, variaveis
from lab import laboratorio as lab
from lab.contrato_do_laboratorio import CAMPEOES, CAMPOS_DO_FIM, CAMPOS_DO_INICIO, CONFERENCIA_DO_CAMPEAO, Candidato, Ciclo, Recorte
from lab.contrato_dos_modelos import VARIAVEIS_POR_HORIZONTE
from test_ciclo import com_votacoes, trocar_votos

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


# ---------------------------------------------------------------------------------------
# O mundo: tudo o que `executar` lê, abaixo de uma pasta
# ---------------------------------------------------------------------------------------


def git(raiz: Path, *argumentos: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *argumentos], cwd=raiz, check=True, capture_output=True, text=True).stdout


def em_commit(raiz: Path, mensagem: str = "x") -> str:
    git(raiz, "add", ".")
    git(raiz, "commit", "-q", "-m", mensagem)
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
        for r in RODADAS[1:]:
            horizontes = {}
            for h in HORIZONTES:
                nome = CAMPEOES["voto", h].nome
                horizontes[h] = {"modelo": {"metodo": nome, "log_loss": round(ciclo._log_loss(do_ciclo_1(base, r, h, raiz, das_variaveis[h])[nome]), 6)}}
            placar_das_regras.gravar({"horizontes": horizontes}, raiz / CONFERENCIA_DO_CAMPEAO[r.numero])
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
        numero=2, pergunta="O que muda?", o_que_se_espera="O candidato vence.", alvo="voto", horizontes=("H1", "H3"),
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


ARVORES, REGRAS = 'nome = "poucas-arvores"', 'nome = "regras-separadas"'
RECUSAS = {
    "numero diferente": ("numero = 2", "numero = 3", "traz numero = 3"),
    "numero em texto": ("numero = 2", 'numero = "2"', "traz numero"),
    "pergunta vazia": ('pergunta = "O que muda?"', 'pergunta = " "', "pergunta"),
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
    "parametro zero": ("c = 0.5", "c = 0", "positivo"),
    "parametro em texto": ("c = 0.5", 'c = "0.5"', "positivo"),
    "parametro infinito": ("c = 0.5", "c = inf", "positivo"),
    "parametro logico": ("c = 0.5", "c = true", "positivo"),
    "folhas com casa decimal": ("\nfolhas = 4", "\nfolhas = 4.5", "inteiro"),
    "uma folha": ("\nfolhas = 4", "\nfolhas = 1", "pelo menos 2"),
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
    "descricao de H3": ('["tipo_proposicao"]', '["orientacao_do_governo"]', "não existe em H1"),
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


@pytest.mark.parametrize("arquivo", ["lab/x.py", "lab/novo.py", "requirements.txt", "relatorios/regras.json", "ciclos/ciclo-3.toml"])
def test_codigo_fora_de_commit_e_recusado(repositorio, arquivo):
    (repositorio / arquivo).parent.mkdir(exist_ok=True)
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
    return lab.medir(e, registro, (com_probabilidade(e, "modelo-arvores", por_linha(campeao)), {}), {n: (com_probabilidade(e, f"ciclo-2-{n}", por_linha(p)), {}) for n, p in candidatos.items()}), e


SEM_RECORTE = Ciclo(2, "p", "e", "voto", ("H3",), ())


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
    assert saida["onde_e_medido"] == {"recorte": {"variavel": "partido", "valores": ["PT"]}, "votos": len(do_pt), "dias": 13, "votacoes": 13}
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
    assert set(saida) == {"ciclo", "captura", "execucao", "commit", "registro", "versoes", "usos_anteriores_da_rodada_3", "comparacoes_ate_aqui", "ln2", "conferencia_do_campeao", "rodadas", "ganho_do_ciclo"}
    assert saida["registro"]["conteudo"] == tomllib.loads(REGISTRO)
    assert (saida["usos_anteriores_da_rodada_3"], saida["comparacoes_ate_aqui"]) == (1, 4)
    assert {r: set(h) for r, h in saida["conferencia_do_campeao"].items()} == {"rodada-2": {"H1", "H3"}, "rodada-3": {"H1", "H3"}}

    pasta = mundo / "dados/previsoes" / CAPTURA / "ciclo-2"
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
    with pytest.raises(lab.CampeaoNaoReproduzido, match=f"{certo}.*{round(certo + 1e-6, 6)}"):
        lab.executar(2, CAPTURA, mundo, RODADAS)
    inicio, fim = livro(mundo)
    assert (fim["situacao"], fim["erro"]["tipo"], fim["resultado"], fim["sha256_do_resultado"]) == ("falhou", "CampeaoNaoReproduzido", None, None)
    assert str(certo) in fim["erro"]["mensagem"] and "Traceback" not in fim["erro"]["mensagem"]
    # nem resultado nem previsão: uma falha no meio não deixa nada à vista
    assert not (mundo / "relatorios/ciclo-2.json").exists() and not (mundo / "dados/previsoes" / CAPTURA / "ciclo-2").exists()


def test_metodo_publicado_que_nao_e_o_campeao_e_acusado(mundo):
    arquivo = mundo / CONFERENCIA_DO_CAMPEAO[2]
    dado = json.loads(arquivo.read_text(encoding="utf-8"))
    dado["horizontes"]["H1"]["modelo"]["metodo"] = "modelo-arvores"
    arquivo.write_text(json.dumps(dado), encoding="utf-8")
    with pytest.raises(lab.CampeaoNaoReproduzido, match="o campeão é modelo-regras"):
        lab.ler_publicados("voto", ["H1"], mundo)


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


def linha_do_livro(numero: int, evento: str, **mais) -> str:
    return json.dumps({"execucao": f"ciclo-{numero}-20270101T00000{len(mais)}Z", "evento": evento, "ciclo": numero, "quando": "2027-01-01T00:00:00+00:00", **mais}) + "\n"


def test_as_contagens_saem_do_livro_e_ele_so_cresce(mundo, monkeypatch):
    # antes deste: o 3 concluiu, com dois candidatos em um horizonte; o 4 só falhou
    registrar(mundo, REGISTRO.replace("numero = 2", "numero = 3").replace('["H1", "H3"]', '["H3"]'), 3)
    registrar(mundo, REGISTRO.replace("numero = 2", "numero = 4"), 4)
    em_commit(mundo)
    comeco = linha_do_livro(3, "inicio") + linha_do_livro(3, "fim", situacao="concluída") + linha_do_livro(4, "inicio") + linha_do_livro(4, "fim", situacao="falhou")
    (mundo / "relatorios/execucoes.jsonl").write_text(comeco, encoding="utf-8")
    monkeypatch.setattr(lab, "rodar", lambda *_: ({}, []))
    saida = lab.executar(2, CAPTURA, mundo, RODADAS)
    assert (saida["usos_anteriores_da_rodada_3"], saida["comparacoes_ate_aqui"]) == (1 + 1, 2 * 1 + 2 * 2)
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
    assert [(x["horizonte"], x["rodada"], x["igual"]) for x in linhas] == [(h, r, None if r == 1 else True) for h in HORIZONTES for r in (1, 2, 3)]
    medido = json.loads((mundo / "relatorios/regras.json").read_text(encoding="utf-8"))
    for x in linhas:
        do_horizonte = medido["rodadas"][f"rodada-{x['rodada']}"][x["horizonte"]]
        assert x["melhor_regra"]["metodo"] == do_horizonte["melhor_regra"]
    assert arquivos(mundo) == antes


@pytest.mark.parametrize("igual, codigo", [(True, 0), (False, 1), (None, 0)])
def test_comando_campeao_sai_com_1_se_diferir(monkeypatch, capsys, igual, codigo):
    from lab import __main__ as principal

    linha = {"rodada": 2, "horizonte": "H3", "metodo": "modelo-arvores", "obtido": 0.2, "publicado": 0.2, "igual": igual, "melhor_regra": {"metodo": "regra-8", "log_loss": 0.3}, "segundos": 1.0}
    pedidos = []
    monkeypatch.setattr(lab, "conferir_campeoes", lambda captura, horizontes: pedidos.append(horizontes) or [linha])
    monkeypatch.setattr("sys.argv", ["lab", "laboratorio", "--campeao", "--horizonte", "H3"])
    with pytest.raises(SystemExit) as saida:
        principal.main()
    assert saida.value.code == codigo and pedidos == [["H3"]]
    assert "0.200000" in capsys.readouterr().out


@pytest.mark.parametrize("argumentos, mensagem", [(["99"], "recusado: ciclos/ciclo-99.toml não existe"), ([], "uso"), (["2", "--campeao"], "uso"), (["2", "--horizonte", "H3"], "uso")])
def test_comando_laboratorio_recusa(monkeypatch, tmp_path, argumentos, mensagem):
    from lab import __main__ as principal

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["lab", "laboratorio", *argumentos])
    with pytest.raises(SystemExit, match=mensagem):
        principal.main()
