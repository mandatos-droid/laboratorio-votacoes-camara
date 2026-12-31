"""Conferências sobre a base real. Só rodam depois de `make base`."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pandas as pd
import pytest

from lab import contratos, fontes, lacre, qualidade, tempo, vazamento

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


def test_o_desenvolvimento_vai_ate_2026(real):
    assert set(real["votacoes"]["ano"]) == set(range(2019, 2027))


def test_carregador_recusa_linha_de_fora_do_desenvolvimento_em_qualquer_tabela(tabelas):
    assert lacre.exigir_desenvolvimento(tabelas) is tabelas
    for contrato in contratos.TABELAS:
        suja = tabelas[contrato.nome].copy()
        suja.loc[suja.index[-1], contrato.lado_do_lacre] = pd.Timestamp("2027-01-01")
        with pytest.raises(lacre.ProvaLacrada, match=rf"fora do desenvolvimento.* em: {contrato.nome}$"):
            lacre.exigir_desenvolvimento({**tabelas, contrato.nome: suja})


def _carregadores(raiz: Path) -> dict:
    """Todo caminho que lê do disco as tabelas de desenvolvimento, pelo nome da captura."""
    from lab import exploracao, objetos, placar_das_regras

    tipos = pd.DataFrame({"id_votacao": ["100-1"], "tipo": ["PL"]})
    return {
        "regras, modelos e variáveis": lambda captura: placar_das_regras.tabelas_de_desenvolvimento(captura, raiz),
        "contrato inteiro": lambda captura: lacre.carregar_desenvolvimento(raiz / captura),
        "objetos": lambda captura: objetos.base_de_desenvolvimento(raiz / captura),
        "exploração": lambda captura: exploracao.partidos_da_base(raiz / captura / "desenvolvimento", tipos),
    }


CARREGADORES = pytest.mark.parametrize("carregar", list(_carregadores(Path("."))))


@CARREGADORES
def test_todo_carregador_do_desenvolvimento_tem_a_trava(tabelas, tmp_path, carregar):
    from lab import canonico

    captura = "2026-12-28"
    ler, pasta = _carregadores(tmp_path)[carregar], tmp_path / captura / "desenvolvimento"
    canonico.gravar(tabelas, pasta)
    assert len(ler(captura))
    v = tabelas["votacoes"]
    v.loc[v["id_votacao"] == "100-9", "data"] = pd.Timestamp("2027-01-04")
    canonico.gravar(tabelas, pasta)
    with pytest.raises(lacre.ProvaLacrada, match="fora do desenvolvimento.* em: votacoes"):
        ler(captura)


@CARREGADORES
def test_todo_carregador_recusa_captura_de_2027(tabelas, tmp_path, carregar):
    """As tabelas são boas e com datas até 2025: o que se recusa é o dia em que foram tiradas da fonte."""
    from lab import canonico

    ler = _carregadores(tmp_path)[carregar]
    for captura in ("2026-12-31", "2027-01-01", "2027-03-10b", "sem-data"):
        canonico.gravar(tabelas, tmp_path / captura / "desenvolvimento")
    assert len(ler("2026-12-31"))
    for captura in ("2027-01-01", "2027-03-10b"):
        with pytest.raises(lacre.ProvaLacrada, match=f"captura {captura} é de 2027-01-01 em diante"):
            ler(captura)
    with pytest.raises(lacre.ProvaLacrada, match="começar pela data"):
        ler("sem-data")


def test_medida_de_comportamento_recusa_linha_de_2027(tabelas):
    assert qualidade.comportamento(tabelas)["votos_sim_ou_nao"] > 0
    votos = tabelas["votos"]
    votos.loc[votos["id_votacao"] == "100-9", "data"] = pd.Timestamp("2027-01-04")
    with pytest.raises(lacre.ProvaLacrada, match="fora do desenvolvimento.* em: votos"):
        qualidade.comportamento(tabelas)


def test_o_relatorio_da_base_e_o_que_sai_das_medidas():
    """`docs/base.md` sai de `relatorios/base.json`, e a porcentagem da parada 1 arredonda uma vez só."""
    from lab import relatorio

    medidas = json.loads(Path("relatorios/base.json").read_text(encoding="utf-8"))
    assert Path("docs/base.md").read_text(encoding="utf-8") == relatorio.relatorio_da_base(medidas)
    rec = medidas["desenvolvimento"]["reconciliacao"]
    for leitura, campo in (("só a base", "pct_que_diverge"), ("perdidas", "pct_que_diverge_contando_perdidas"), ("todas", "pct_que_diverge_contando_todas")):
        assert round(relatorio._pct_que_difere(rec, leitura), 3) == rec[campo], leitura
    fixas = {"votacoes_que_divergem": 19, "com_placar_no_arquivo": 3168, "sem_voto_individual": {"perdidas": 1}, "so_na_segunda_fonte": {"fora_com_quorum": 3, "fora_sem_quorum": 10}}
    assert relatorio._n(relatorio._pct_que_difere(fixas, "perdidas"), 2) == "0,73"  # 23 em 3.172


def test_os_arquivos_do_primeiro_experimento_estao_congelados():
    """O relatório do experimento sai destes arquivos: os que os comandos regravam ficam em `experimento-1/`."""
    import hashlib

    esperado = {
        "experimento-1/base.json": "da494dfcc757ad113c466eabbe689de05da506ad2d0347f8d76b1487c9d62903",
        "experimento-1/regras.json": "afe79aba1bda06320234ad80371fa62f346f05dd90013ead3aae83898a9cf28a",
        "experimento-1/prova-ensaio.json": "d98879938ca75ca2ddad82c0cd65b933f407993481e9bb3336628b807d896b1b",
        "ciclo-1.json": "d0efc0adf819ce2bf1b1f1c270dd18a4db55693aa56a8f602323e8b06c855548",
        "prova.json": "9c0471fc9f2a0f8fed3139762291f71e54483b7f3b1449293473b7599104d88b",
        "prova-aberta.json": "2a5b5a267808cd24ab68637671bffac931b42c7105594da2f2db020c9ac5ed64",
    }
    assert {a: hashlib.sha256((Path("relatorios") / a).read_bytes()).hexdigest() for a in esperado} == esperado


def test_as_rodadas_das_regras_sao_as_publicadas():
    """Trocar o papel dos períodos não muda número: rodadas 1 e 2 do primeiro experimento, e a 3 igual à primeira prova.

    `regras.json` do primeiro experimento é de antes da medida descritiva de ordenação da
    divergência (D-077). É a única coisa a mais que a execução de hoje traz, e na rodada 2 ela
    é conferida contra o ensaio, que já a tinha.
    """
    from lab.prova import _folhas

    ler = lambda arquivo: json.loads((Path("relatorios") / arquivo).read_text(encoding="utf-8"))
    agora, antes, prova = ler("regras.json"), ler("experimento-1/regras.json"), ler("prova.json")
    if "rodada-3" not in agora["rodadas"]:
        pytest.skip("rode `make regras` antes")
    assert set(agora["rodadas"]) == {"rodada-1", "rodada-2", "rodada-3"} and agora["captura"] == antes["captura"] == prova["captura"]
    publicados = dict(_folhas(antes["rodadas"]))
    medidos = dict(_folhas({r: agora["rodadas"][r] for r in ("rodada-1", "rodada-2")}))
    assert len(publicados) > 20000 and [c for c in publicados if medidos.get(c) != publicados[c]] == []
    a_mais = set(medidos) - set(publicados)
    assert {c.split("/")[1] for c in a_mais} <= {"H3"} and all("/divergencia/ordenacao/" in c for c in a_mais)
    ensaio = ler("experimento-1/prova-ensaio.json")
    for horizonte in tempo.HORIZONTES:
        assert agora["rodadas"]["rodada-2"][horizonte]["regras"] == ensaio["horizontes"][horizonte]["regras"], horizonte
    assert set(agora["rodadas"]["rodada-3"]) == set(prova["horizontes"]) == set(tempo.HORIZONTES)
    for horizonte, medido in agora["rodadas"]["rodada-3"].items():
        publicado = prova["horizontes"][horizonte]
        assert medido["regras"] == publicado["regras"] and medido["melhor_regra"] == publicado["referencia"]["metodo"], horizonte
        assert all(medido[campo] == publicado[campo] for campo in ("treino", "teste", "votacoes_de_teste")), horizonte


def test_o_livro_de_capturas_reconhece_a_base_com_os_lados_novos(real):
    """A primeira captura foi escrita com 2025–2026 como prova. Só pode diferir o que a construção muda por ler esses anos (D-083)."""
    from lab import registro

    livro = registro.estado(registro.ler_livro(Path("registro")), "2026-12-28")
    assert livro["unidade"].str.endswith("@prova").sum() > 1000
    mudancas = registro._mudancas(livro, registro._impressoes_no_livro(real))
    assert mudancas.groupby("tabela").size().to_dict() == {"autores_de_proposicao": 38, "proposicoes": 4}
    assert not mudancas["unidade"].str.contains("@").any() and "nova" not in set(mudancas["situacao"])


def test_a_prova_nao_fica_em_disco():
    pasta = pasta_real()
    if pasta is None:
        pytest.skip("base real ausente")
    assert sorted(p.name for p in pasta.iterdir()) == ["desenvolvimento"]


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


def test_medidas_estruturais_da_base(real):
    medidas = qualidade.estrutural(real, real["eventos_de_mandato"])
    assert medidas["universo"]["passa"]
    assert not medidas["orientacoes"]["bancadas_desconhecidas"]
    assert sum(medidas["chaves_duplicadas"].values()) == 0
    assert medidas["horarios"]["abertura_depois_do_encerramento"] == 0
    # a parada 1 é decidida por `python -m lab base`, que conta também as votações sem voto individual
    assert {"pct_que_diverge", "pct_que_diverge_contando_perdidas", "parada"} <= set(medidas["reconciliacao"])


def test_nenhuma_votacao_elegivel_repete_os_votos_de_outra(real):
    elegiveis = set(real["resultados"].loc[real["resultados"]["elegivel"], "id_votacao"])
    votos = real["votos"][real["votos"]["id_votacao"].isin(elegiveis)]
    linha = votos["id_deputado"].astype(str) + "|" + votos["votado_em"].astype(str).fillna("") + "|" + votos["voto"].astype(str)
    assinatura = votos.assign(l=linha).sort_values(["id_votacao", "l"]).groupby("id_votacao")["l"].agg("\n".join)
    assert not assinatura.duplicated().any()


def test_data_entregue_pela_visao_nunca_passa_da_data_publica_na_base_real(real):
    assert vazamento.datas_adiantadas(real) == []


def test_visao_real_nunca_entrega_linha_do_corte_em_diante(real):
    base = tempo.Base(real)
    fora = set(real["resultados"].loc[~real["resultados"]["elegivel"], "id_votacao"])
    for id_votacao in real["votacoes"].sample(40, random_state=7)["id_votacao"]:
        for horizonte in tempo.HORIZONTES:
            visao = base.visao(id_votacao, horizonte)
            for nome in tempo.tabelas_da_visao():
                tabela = visao.tabela(nome)
                assert tabela.empty or tabela["publico_em"].max() < visao.instante, (id_votacao, horizonte, nome)
            assert id_votacao not in set(visao.tabela("votos")["id_votacao"].tail(2000))
    assert not fora & set(base.ate("votos", pd.Timestamp("2100-01-01"))["id_votacao"])


def test_futuro_adulterado_nao_muda_variaveis_na_base_real(real):
    def taxa_de_sim(visao):
        votos = visao.tabela("votos")
        return votos.assign(sim=votos["escolha"].eq("Sim")).groupby("id_deputado")["sim"].mean()

    def participacao(visao):
        return visao.tabela("votos").groupby("id_deputado").size()

    for id_votacao in real["votacoes"].sample(3, random_state=11)["id_votacao"]:
        for horizonte in tempo.HORIZONTES:
            assert vazamento.conferir(real, id_votacao, horizonte, taxa_de_sim)
            assert vazamento.conferir(real, id_votacao, horizonte, participacao)
            assert vazamento.conferir(real, id_votacao, horizonte, lambda v: v.em_exercicio())


PROIBIDOS_FORA_DA_BASE = {
    # arquivo bruto e período lacrado
    "incluir_prova", "incluir_posterior", "abrir_prova", "tabelas_para_auditoria_estrutural", "ler_anual", "ler_csv", "sem_voto_individual", "read_csv", "anos_de_leitura",
    "legislaturas_de_leitura", "construir_eventos_de_mandato",
    # livro de capturas, que guarda o conteúdo de 2027
    "recuperar_versao", "ler_livro", "modo_estrito",
}  # fmt: skip
# Quem carrega tabela, previsão ou variável. `registro.py` lê o conteúdo do livro, e é módulo da base.
LEEM_PARQUET = {"lacre.py", "objetos.py", "placar_das_regras.py", "exploracao.py", "rodada.py", "variaveis.py", "registro.py"}
_MONTAM_CAMINHO = {"Path", "PurePath", "joinpath", "join", "open", "glob", "rglob", "read_parquet", "read_text", "read_bytes"}


def _texto(no: ast.AST) -> str | None:
    """O texto que a expressão monta, se for só de pedaços escritos no código: soma, `"".join([...])` ou f-string."""
    if isinstance(no, ast.Constant):
        return no.value if isinstance(no.value, str) else None
    if isinstance(no, ast.BinOp) and isinstance(no.op, ast.Add):
        pedacos = [_texto(no.left), _texto(no.right)]
    elif isinstance(no, ast.JoinedStr):
        pedacos = [_texto(v.value if isinstance(v, ast.FormattedValue) else v) for v in no.values]
    elif isinstance(no, ast.Call) and isinstance(no.func, ast.Attribute) and no.func.attr == "join" and len(no.args) == 1 and isinstance(no.args[0], (ast.List, ast.Tuple)):
        ligacao = _texto(no.func.value)
        pedacos = [_texto(e) for e in no.args[0].elts]
        return None if ligacao is None or None in pedacos else ligacao.join(pedacos)
    else:
        return None
    return None if None in pedacos else "".join(pedacos)


def acusacoes(codigo: str, nome: str) -> set[str]:
    """O que um módulo de `lab/` usa e não podia. Os da construção da base só respondem por `read_parquet`.

    Fora deles, acusa: os nomes de `PROIBIDOS_FORA_DA_BASE` usados, importados ou escritos em texto (como
    em `getattr`); a importação de `lab.registro`; caminho de arquivo bruto; e caminho que passa por
    `registro/` ou `conteudo/`, inteiro ou montado por partes. Texto montado por soma, `join` ou f-string
    de pedaços escritos no código é lido como inteiro.

    É alarme contra descuido, não cofre. Não pega nome guardado em variável, lido de arquivo, montado
    letra a letra ou obtido por `importlib`, nem outro leitor de parquet que não `read_parquet`.
    """
    arvore = ast.parse(codigo)
    nos = list(ast.walk(arvore))
    atributos = {n.attr for n in nos if isinstance(n, ast.Attribute)}
    importados = {a.name for n in nos if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    achados = set()
    if "read_parquet" in atributos | importados and nome not in LEEM_PARQUET:
        achados.add("read_parquet")
    if nome in lacre.MODULOS_DA_BASE:
        return achados
    documentacao = {id(n.body[0].value) for n in nos if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    textos = {t for n in nos if id(n) not in documentacao and (t := _texto(n)) is not None}
    # função do próprio módulo com o mesmo nome não é a da base (o livro de execuções do laboratório é lido por `laboratorio.ler_livro_de_execucoes`, de nome diferente de propósito)
    proprias = {n.name for n in nos if isinstance(n, ast.FunctionDef)}
    soltos = {n.id for n in nos if isinstance(n, ast.Name)} - proprias
    argumentos = {k.arg for n in nos if isinstance(n, ast.Call) for k in n.keywords}
    # `sem_voto_individual` é também um campo de `base.json`: como texto, não acusa
    achados |= PROIBIDOS_FORA_DA_BASE & (atributos | importados | soltos | argumentos | (textos - {"sem_voto_individual"}))
    if "registro" in importados or "lab.registro" in importados or any(isinstance(n, ast.ImportFrom) and (n.module or "").split(".")[-1] == "registro" for n in nos):
        achados.add("importa lab.registro")
    # "conteudo" sozinho é nome de campo nos resultados dos ciclos, e "aberta/registro", um campo da marca
    # de abertura. Só contam como parte de caminho: "conteudo" junto de barra, "registro" antes de uma.
    partes = {parte for t in textos if "/" in t for parte in t.split("/") if parte != "registro"} | {"registro" for t in textos if "registro" in t.split("/")[:-1]}
    for n in nos:
        em_caminho = [n.left, n.right] if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Div) else n.args if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", None)) in _MONTAM_CAMINHO else []
        partes |= {parte for e in em_caminho if (t := _texto(e)) is not None for parte in t.split("/")}
    achados |= {f"caminho com {parte}/" for parte in {"registro", "conteudo"} & partes}
    if any("bruto" in t.split("/") or t.endswith(".csv") for t in textos):
        achados.add("caminho de arquivo bruto")
    return achados


def test_so_os_modulos_da_base_leem_arquivo_bruto_ou_a_prova():
    """Regra, modelo e avaliação só recebem tabelas de desenvolvimento: percorre todo o código Python, fora os testes."""
    vistos = {}
    for arquivo in sorted(Path(".").rglob("*.py")):
        if {".venv", "testes", "dados"} & set(arquivo.parts):
            continue
        nome = arquivo.name if arquivo.parts[0] == "lab" else str(arquivo)
        vistos[str(arquivo)] = acusacoes(arquivo.read_text(encoding="utf-8"), nome)
    assert {"lab/laboratorio.py", "lab/painel.py", "lab/regras.py"} <= set(vistos)
    assert {a: v for a, v in vistos.items() if v} == {}


@pytest.mark.parametrize("codigo, achado", [
    ('pd.read_parquet(Path("registro") / "conteudo" / captura / "posterior" / "votos.parquet")', {"read_parquet", "caminho com registro/", "caminho com conteudo/"}),
    ('ler(f"registro/conteudo/{captura}/posterior/votos.parquet")', {"caminho com registro/", "caminho com conteudo/"}),
    ('raiz.joinpath("conteudo", captura)', {"caminho com conteudo/"}),
    ('ler(raiz / ("conte" + "udo"))', {"caminho com conteudo/"}),
    ('from . import registro\nregistro.recuperar_versao("votos", i, captura, pasta)', {"importa lab.registro", "recuperar_versao"}),
    ("from .registro import ler_livro as abrir\nabrir(pasta)", {"importa lab.registro", "ler_livro"}),
    ("r.ler_livro(pasta)", {"ler_livro"}),
    ("r.modo_estrito(tabelas, livro)", {"modo_estrito"}),
    ("canonico.construir(pasta, incluir_posterior=True)", {"incluir_posterior"}),
    ("canonico.legislaturas_de_leitura()", {"legislaturas_de_leitura"}),
    ('canonico.construir_eventos_de_mandato(c, **{"incluir_" + "prova": True})', {"construir_eventos_de_mandato", "incluir_prova"}),
    ('canonico.construir(c, **{"".join(["incluir_", "prova"]): True})', {"incluir_prova"}),
    ('canonico.construir(c, **{f"incluir_{\'prova\'}": True})', {"incluir_prova"}),
    ('getattr(canonico, "ler_" + "anual")(pasta, "votos")', {"ler_anual"}),
    ('ler("dados/bruto/votos.csv")', {"caminho de arquivo bruto"}),
])  # fmt: skip
def test_o_alarme_acusa_quem_le_2027(codigo, achado):
    assert acusacoes(codigo, "espiao.py") == achado


def test_o_alarme_nao_acusa_o_que_so_parece():
    """`conteudo` e `registro` como nome de campo, o livro de execuções do laboratório e a documentação."""
    codigo = '"""Não lê registro/conteudo."""\ndef ler_livro(raiz):\n    return ciclo["registro"]["conteudo"]\nler_livro(".")'
    assert acusacoes(codigo, "laboratorio.py") == set()
    # a permissão de ler parquet é por módulo, e vale também na base
    assert acusacoes("pd.read_parquet(a)", "rodada.py") == set() and acusacoes("pd.read_parquet(a)", "canonico.py") == {"read_parquet"}


def test_manifesto_bate_com_os_arquivos_baixados():
    pasta = pasta_real()
    if pasta is None:
        pytest.skip("base real ausente")
    from lab import coleta

    captura = pasta.name
    manifesto = Path("manifestos") / f"captura-{captura}.json"
    registrado = json.loads(manifesto.read_text(encoding="utf-8"))["arquivos"]
    from lab import fontes
    from lab.__main__ import todos_os_arquivos

    fontes.definir_captura(captura)
    ausentes = json.loads(manifesto.read_text(encoding="utf-8")).get("ausentes_na_fonte", {})
    assert set(registrado) | set(ausentes) == {nome for nome, _ in todos_os_arquivos()} | {"deputados-historico.jsonl", "segunda-fonte.jsonl"}
    assert all(meta.get("capturado_em") for meta in registrado.values())
    assert coleta.comparar_com_manifesto(manifesto, Path("dados/bruto") / captura) == []
    usados = json.loads(Path("relatorios/base.json").read_text(encoding="utf-8"))["arquivos"]
    assert {n: m["sha256"] for n, m in usados.items()} == {n: m["sha256"] for n, m in registrado.items()}


# --- o lacre contra mescla e contra leitura sem anotação (repositório temporário) -----------


def _dois_ramos(tmp_path):
    """Repositório com o método em commit no ramo `principal` e um ramo `antigo`, com registro de abertura."""
    from test_tempo import _registrar, _repositorio

    git = _repositorio(tmp_path)
    git("branch", "-M", "principal")
    congelado = git("rev-parse", "HEAD")
    git("checkout", "-q", "-b", "antigo")
    _registrar(tmp_path, git, congelado)
    git("checkout", "-q", "principal")
    return git, congelado


def test_mescla_nao_esconde_registro_reescrito(tmp_path):
    from test_tempo import _registrar

    git, _ = _dois_ramos(tmp_path)
    (tmp_path / "lab" / "metodo.py").write_text("PARAMETRO = 2\n", encoding="utf-8")
    git("commit", "-q", "-am", "outro método")
    (tmp_path / "docs").mkdir(exist_ok=True)  # o Git não guarda pasta vazia
    _registrar(tmp_path, git, git("rev-parse", "HEAD"))
    git("merge", "-q", "-s", "ours", "-m", "mescla", "antigo")
    assert len(git("log", "--format=%H", "--", lacre.REGISTRO_DE_ABERTURA).split()) == 1  # a busca simples não vê
    with pytest.raises(lacre.ProvaLacrada, match="só abre uma vez"):
        lacre.commit_congelado(tmp_path)


def test_mescla_que_so_traz_o_registro_e_aceita(tmp_path):
    git, congelado = _dois_ramos(tmp_path)
    git("merge", "-q", "--no-ff", "-m", "mescla", "antigo")
    assert lacre.commit_congelado(tmp_path) == congelado


def test_mescla_que_altera_o_registro_e_recusada(tmp_path):
    git, congelado = _dois_ramos(tmp_path)
    git("merge", "-q", "--no-ff", "--no-commit", "antigo")
    (tmp_path / lacre.REGISTRO_DE_ABERTURA).write_text(f"outro texto\ncommit do método congelado: `{congelado}`\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "mescla que edita")
    with pytest.raises(lacre.ProvaLacrada, match="só abre uma vez"):
        lacre.commit_congelado(tmp_path)


def test_a_leitura_exige_a_marca_em_commit(tmp_path):
    git, congelado = _dois_ramos(tmp_path)
    git("checkout", "-q", "antigo")
    marca = tmp_path / lacre.MARCA_DE_ABERTURA
    marca.parent.mkdir()
    for commit, em_commit in ((congelado, False), ("0" * 40, True)):  # só no disco; de outro método
        marca.write_text(json.dumps({"commit_congelado": commit}), encoding="utf-8")
        if em_commit:
            git("add", "-A")
            git("commit", "-q", "-m", "marca")
        with pytest.raises(lacre.ProvaLacrada, match="não está anotada em commit"):
            lacre.conferir_marca(tmp_path)
    marca.write_text(json.dumps({"commit_congelado": congelado}), encoding="utf-8")
    git("commit", "-q", "-am", "marca certa")
    lacre.conferir_marca(tmp_path)  # agora aceita
