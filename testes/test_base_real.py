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


PROIBIDOS_FORA_DA_BASE = {"incluir_prova", "abrir_prova", "tabelas_para_auditoria_estrutural", "ler_anual", "ler_csv", "sem_voto_individual", "read_csv", "anos_de_leitura"}


def test_so_os_modulos_da_base_leem_arquivo_bruto_ou_a_prova():
    """Regra, modelo e avaliação só recebem tabelas de desenvolvimento.

    O teste percorre todo o código Python do projeto, fora os testes, e acusa
    qualquer módulo que não seja de construção da base e use um dos nomes que
    dão acesso a arquivo bruto ou ao período lacrado.
    """
    for arquivo in sorted(Path(".").rglob("*.py")):
        if {".venv", "testes", "dados"} & set(arquivo.parts) or (arquivo.parts[0] == "lab" and arquivo.name in lacre.MODULOS_DA_BASE):
            continue
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        usados = {n.attr for n in ast.walk(arvore) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(arvore) if isinstance(n, ast.Name)} | {k.arg for n in ast.walk(arvore) if isinstance(n, ast.Call) for k in n.keywords}
        textos = {n.value for n in ast.walk(arvore) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        assert not PROIBIDOS_FORA_DA_BASE & usados, (arquivo, PROIBIDOS_FORA_DA_BASE & usados)
        assert not any("bruto" in t.split("/") or t.endswith(".csv") for t in textos), arquivo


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


def test_abrir_prova_exige_a_marca_em_commit(tmp_path, monkeypatch):
    git, congelado = _dois_ramos(tmp_path)
    git("checkout", "-q", "antigo")
    monkeypatch.setattr(lacre.canonico, "construir", lambda *_, **__: "tabelas")
    marca = tmp_path / lacre.MARCA_DE_ABERTURA
    marca.parent.mkdir()
    for commit, em_commit in ((congelado, False), ("0" * 40, True)):  # só no disco; de outro método
        marca.write_text(json.dumps({"commit_congelado": commit}), encoding="utf-8")
        if em_commit:
            git("add", "-A")
            git("commit", "-q", "-m", "marca")
        with pytest.raises(lacre.ProvaLacrada, match="não está anotada em commit"):
            lacre.abrir_prova(tmp_path / "bruto", tmp_path)
    marca.write_text(json.dumps({"commit_congelado": congelado}), encoding="utf-8")
    git("commit", "-q", "-am", "marca certa")
    assert lacre.abrir_prova(tmp_path / "bruto", tmp_path) == "tabelas"
