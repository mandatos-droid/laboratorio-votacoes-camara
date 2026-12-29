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
    # na véspera a visão não entrega nada sobre a própria votação além da premissa
    assert v.registros_previos_da_votacao().empty and v.objeto_previo_da_votacao().empty and v.objetos_possiveis_da_votacao().empty
    assert v.tabela("votacoes").empty  # nenhuma votação tinha encerrado antes do dia
    # e a tabela comum não liga registro nenhum a votação que ainda não aconteceu
    assert v.tabela("registros_previos").empty


def test_abertura_ve_a_votacao_anterior_do_dia_e_nunca_a_propria(tabelas):
    v = tempo.Base(tabelas).visao("100-2", "H2")
    assert set(v.tabela("votos")["id_votacao"]) == {"100-1"}
    assert set(v.tabela("resultados")["id_votacao"]) == {"100-1"}
    assert set(v.tabela("orientacoes")["id_votacao"]) == {"100-1"}
    assert set(v.registros_previos_da_votacao()["tipo"]) == {"abertura", "apresentacao"}
    assert set(v.tabela("registros_previos")["id_votacao"]) == {"100-1"}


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


def test_alvo_por_horizonte(tabelas):
    """Em H1 a visão só diz o que a premissa dá; horário, sessão e posição no dia entram em H2."""
    base = tempo.Base(tabelas)
    premissa = {"id_votacao", "data", "ano", "id_proposicao", "tipo_proposicao"}
    assert set(base.visao("100-2", "H1").alvo) == premissa
    for horizonte in ("H2", "H3"):
        assert set(base.visao("100-2", horizonte).alvo) == premissa | {"id_evento", "aberta_em", "ordem_no_dia"}
    for horizonte in tempo.HORIZONTES:
        assert not {"n_proposicoes", "aprovacao", "descricao", "n_sim", "publico_em", "elegivel"} & set(base.visao("100-2", horizonte).alvo)


def test_visao_nao_entrega_coluna_de_auditoria(tabelas):
    visao = tempo.Base(tabelas).visao("100-9", "H2")
    for nome in tempo.tabelas_da_visao():
        auditoria = {c.nome for c in contratos.POR_NOME[nome].colunas if c.uso == "auditoria"}
        assert not auditoria & set(visao.tabela(nome).columns), nome
    assert "fim" not in visao.tabela("sessoes").columns  # o fim da sessão é futuro para quem está nela


def test_votacao_nao_elegivel_some_do_historico(tabelas):
    visao = tempo.Base(tabelas).visao("100-9", "H2")
    for nome in ("votos", "resultados", "orientacoes", "orientacao_por_partido", "registros_previos"):
        assert not {"100-4", "100-5"} & set(visao.tabela(nome)["id_votacao"]), nome
    assert set(visao.tabela("votos")["id_votacao"]) == {"100-1", "100-2"}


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


HONESTAS = {
    "taxa de sim": _taxa_de_sim_por_deputado,
    "em exercício": lambda v: v.em_exercicio(),
    "resultados": lambda v: v.tabela("resultados"),
    "quantas vezes cada um votou": lambda v: v.tabela("votos").groupby("id_deputado").size(),
    "presenças": lambda v: v.tabela("presencas").groupby("id_deputado").size(),
    "alvo": lambda v: v.alvo,
    "catálogo das votações já encerradas": lambda v: v.tabela("votacoes"),
    "registros da própria votação": lambda v: v.registros_previos_da_votacao(),
}

# Cada trapaça lê a tabela inteira por trás da visão. O teste tem de pegar todas.
_tudo = lambda visao, nome: visao._base._tabelas[nome]
TRAPACAS = {
    "sentido do voto": lambda v: _tudo(v, "votos").assign(sim=_tudo(v, "votos")["escolha"].eq("Sim")).groupby("id_deputado")["sim"].mean(),
    "quantas vezes cada um votará (participação)": lambda v: _tudo(v, "votos").groupby("id_deputado").size(),
    "quem obstruiu": lambda v: _tudo(v, "votos")["voto"].eq("Obstrução").sum(),
    "partido no voto": lambda v: _tudo(v, "votos")["partido"].value_counts(),
    "uf no voto": lambda v: _tudo(v, "votos")["uf"].value_counts(),
    "aprovação": lambda v: _tudo(v, "resultados")["aprovacao"].sum(),
    "placar oficial": lambda v: _tudo(v, "resultados")["sim_oficial"].sum(),
    "placar contado": lambda v: _tudo(v, "resultados")["n_obstrucao"].sum() + _tudo(v, "resultados")["n_nao"].sum(),
    "quantas votações haverá": lambda v: len(_tudo(v, "resultados")),
    "orientação": lambda v: _tudo(v, "orientacoes")["orientacao"].value_counts(),
    "tipo de bancada": lambda v: _tudo(v, "orientacoes")["tipo_bancada"].value_counts(),
    "orientação por partido": lambda v: _tudo(v, "orientacao_por_partido")["orientacao"].value_counts(),
    "via da orientação": lambda v: _tudo(v, "orientacao_por_partido")["via"].value_counts(),
    "situação de mandato": lambda v: _tudo(v, "eventos_de_mandato")["situacao"].value_counts(),
    "condição de mandato": lambda v: _tudo(v, "eventos_de_mandato")["condicao"].value_counts(),
    "quantas presenças haverá": lambda v: len(_tudo(v, "presencas")),
    "texto de registro prévio": lambda v: _tudo(v, "registros_previos")["texto"].str.len().sum(),
    "tipo de sessão": lambda v: _tudo(v, "sessoes")["tipo"].value_counts(),
    "catálogo: tipo das próximas votações": lambda v: v._base._catalogo["tipo_proposicao"].value_counts(),
    "catálogo: proposição das próximas votações": lambda v: v._base._catalogo["id_proposicao"].sum(),
    "catálogo: quantas nominais haverá no dia": lambda v: int((v._base._catalogo["data"] == v.alvo["data"]).sum()),
    "catálogo: em quantos dias haverá votação": lambda v: v._base._catalogo["data"].nunique(),
    "catálogo: hora de abertura das próximas": lambda v: v._base._catalogo["aberta_em"].max(),
}


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
@pytest.mark.parametrize("nome", sorted(HONESTAS))
def test_registro_futuro_adulterado_nao_muda_variavel_honesta(tabelas, horizonte, nome):
    for id_votacao in tabelas["votacoes"]["id_votacao"]:
        assert vazamento.conferir(tabelas, id_votacao, horizonte, HONESTAS[nome]), id_votacao


@pytest.mark.parametrize("nome", sorted(TRAPACAS))
def test_o_teste_de_vazamento_pega_quem_le_o_futuro(tabelas, nome):
    # prevendo a primeira votação: tudo o mais é futuro
    assert not vazamento.conferir(tabelas, "100-1", "H2", TRAPACAS[nome])


def test_entrega_da_propria_votacao_nao_traz_a_data_do_encerramento(tabelas):
    """Para a votação que se prevê, `publico_em` é o encerramento dela: futuro."""
    base = tempo.Base(tabelas)
    h3 = base.visao("100-2", "H3")
    for entrega in (h3.orientacoes_da_votacao(), h3.orientacao_por_partido_da_votacao(), h3.registros_previos_da_votacao(), h3.objeto_previo_da_votacao(), h3.objetos_possiveis_da_votacao()):
        assert "publico_em" not in entrega.columns
    # e quem for buscar a coluna por trás da visão é pego
    for nome in tempo.PROPRIAS:
        trapaca = lambda v, nome=nome: v._base.da_votacao(nome, v.alvo["id_votacao"])["publico_em"]
        assert not vazamento.conferir(tabelas, "100-2", "H3", trapaca), nome


def test_catalogo_de_votacoes_passadas_vem_pela_visao(tabelas):
    """A regra "histórico do partido por tipo de proposição" tem de caber na visão."""
    h2 = tempo.Base(tabelas).visao("100-9", "H2")
    catalogo = h2.tabela("votacoes")
    assert set(catalogo["id_votacao"]) == {"100-1", "100-2"}  # as elegíveis já encerradas
    assert {"data", "id_proposicao", "tipo_proposicao", "aberta_em", "ordem_no_dia"} <= set(catalogo.columns)
    assert "n_proposicoes" not in catalogo.columns  # auditoria
    assert (catalogo["publico_em"] < h2.instante).all()
    com_tipo = h2.tabela("votos").merge(catalogo[["id_votacao", "tipo_proposicao"]], on="id_votacao")
    assert len(com_tipo) == len(h2.tabela("votos"))


def test_na_vespera_o_teste_pega_quem_le_a_hora_de_abertura_da_propria_votacao(tabelas):
    hora_do_alvo = lambda v: v._base._por_id.loc[v.alvo["id_votacao"], "aberta_em"]
    ordem_do_alvo = lambda v: v._base._por_id.loc[v.alvo["id_votacao"], "ordem_no_dia"]
    assert not vazamento.conferir(tabelas, "100-2", "H1", hora_do_alvo)
    assert not vazamento.conferir(tabelas, "100-2", "H1", ordem_do_alvo)
    assert vazamento.conferir(tabelas, "100-2", "H2", hora_do_alvo)  # em H2 a abertura é o próprio corte


def test_regua_nao_e_entregue_pela_visao(tabelas):
    base = tempo.Base(tabelas)
    with pytest.raises(KeyError):
        base.visao("100-9", "H2").tabela("objeto_auditado")


def test_data_entregue_pela_visao_nunca_passa_da_data_publica(tabelas):
    assert vazamento.datas_adiantadas(tabelas) == []
    # uma coluna visível com data posterior à data pública tem de ser acusada
    errada = dict(tabelas)
    errada["sessoes"] = tabelas["sessoes"].assign(inicio=tabelas["sessoes"]["inicio"] + pd.Timedelta(hours=3))
    assert vazamento.datas_adiantadas(errada) == [("sessoes", "inicio", len(tabelas["sessoes"]))]


def test_comparacao_tolera_vazio_e_distingue_valores():
    assert vazamento._iguais(np.array([np.nan, 1.0]), np.array([np.nan, 1.0]))
    assert not vazamento._iguais(np.array([np.nan, 1.0]), np.array([np.nan, 2.0]))
    assert vazamento._iguais({"a": pd.NaT, "b": 1}, {"a": pd.NaT, "b": 1})
    assert not vazamento._iguais({"a": 1}, {"a": 2})


def test_h3_recebe_a_orientacao_verdadeira_da_propria_votacao(tabelas):
    assert vazamento.conferir(tabelas, "100-2", "H3", lambda v: v.orientacao_por_partido_da_votacao())
    limpa = tempo.Base(tabelas).visao("100-2", "H3")
    suja = tempo.Base(vazamento.envenenar(tabelas, limpa.instante, "100-2")).visao("100-2", "H3")
    assert suja.orientacoes_da_votacao()["orientacao"].equals(limpa.orientacoes_da_votacao()["orientacao"])


def _repositorio(tmp_path):
    """Repositório Git mínimo, com um arquivo de método em lab/."""
    import subprocess

    git = lambda *a: subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "teste@exemplo.invalid")
    git("config", "user.name", "teste")
    (tmp_path / "lab").mkdir()
    (tmp_path / "lab" / "metodo.py").write_text("PARAMETRO = 1\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    git("add", "-A")
    git("commit", "-q", "-m", "método")
    return git


def _registrar(tmp_path, git, commit):
    (tmp_path / lacre.REGISTRO_DE_ABERTURA).write_text(f"commit do método congelado: `{commit}`\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "abertura")


def test_prova_lacrada_sem_registro(tmp_path):
    _repositorio(tmp_path)
    with pytest.raises(lacre.ProvaLacrada, match="não existe"):
        lacre.commit_congelado(tmp_path)
    with pytest.raises(lacre.ProvaLacrada):
        lacre.abrir_prova(tmp_path / "bruto", tmp_path)


def test_registro_fora_do_git_nao_abre(tmp_path):
    git = _repositorio(tmp_path)
    (tmp_path / lacre.REGISTRO_DE_ABERTURA).write_text(f"commit do método congelado: `{git('rev-parse', 'HEAD')}`\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="versionado"):
        lacre.commit_congelado(tmp_path)


def test_registro_com_commit_inexistente_nao_abre(tmp_path):
    git = _repositorio(tmp_path)
    _registrar(tmp_path, git, "0" * 40)
    with pytest.raises(lacre.ProvaLacrada, match="histórico"):
        lacre.commit_congelado(tmp_path)


def test_metodo_alterado_depois_do_congelamento_nao_abre(tmp_path):
    git = _repositorio(tmp_path)
    congelado = git("rev-parse", "HEAD")
    (tmp_path / "lab" / "metodo.py").write_text("PARAMETRO = 2\n", encoding="utf-8")
    git("commit", "-q", "-am", "ajuste depois de congelar")
    _registrar(tmp_path, git, congelado)
    with pytest.raises(lacre.ProvaLacrada, match="mudou depois"):
        lacre.commit_congelado(tmp_path)


def test_metodo_com_alteracao_sem_commit_nao_abre(tmp_path):
    git = _repositorio(tmp_path)
    _registrar(tmp_path, git, git("rev-parse", "HEAD"))
    (tmp_path / "lab" / "metodo.py").write_text("PARAMETRO = 3\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="não foi para um commit"):
        lacre.commit_congelado(tmp_path)


def test_registro_valido_abre(tmp_path):
    git = _repositorio(tmp_path)
    congelado = git("rev-parse", "HEAD")
    _registrar(tmp_path, git, congelado)
    assert lacre.commit_congelado(tmp_path) == congelado


def test_registro_reescrito_nao_reabre_a_prova(tmp_path):
    git = _repositorio(tmp_path)
    congelado = git("rev-parse", "HEAD")
    _registrar(tmp_path, git, congelado)
    assert lacre.commit_congelado(tmp_path) == congelado
    (tmp_path / lacre.REGISTRO_DE_ABERTURA).write_text(f"segunda abertura\ncommit do método congelado: `{congelado}`\n", encoding="utf-8")
    git("commit", "-q", "-am", "reabre")
    with pytest.raises(lacre.ProvaLacrada, match="só abre uma vez"):
        lacre.commit_congelado(tmp_path)


def test_metodo_fora_de_lab_tambem_conta(tmp_path):
    git = _repositorio(tmp_path)
    congelado = git("rev-parse", "HEAD")
    (tmp_path / "modelos").mkdir()
    (tmp_path / "modelos" / "ajuste.py").write_text("X = 1\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "modelo depois de congelar")
    _registrar(tmp_path, git, congelado)
    with pytest.raises(lacre.ProvaLacrada, match="mudou depois"):
        lacre.commit_congelado(tmp_path)


def test_arquivo_ignorado_dentro_de_lab_nao_passa(tmp_path):
    git = _repositorio(tmp_path)
    (tmp_path / ".gitignore").write_text("dados/\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "gitignore")
    _registrar(tmp_path, git, git("rev-parse", "HEAD"))
    (tmp_path / "lab" / "dados").mkdir()
    (tmp_path / "lab" / "dados" / "atalho.py").write_text("X = 1\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="ignorado"):
        lacre.commit_congelado(tmp_path)


@pytest.mark.parametrize("documento", ["docs/protocolo.md", "docs/ciclos/ciclo-1.md"])
def test_protocolo_e_registro_de_ciclo_sao_metodo(tmp_path, documento):
    git = _repositorio(tmp_path)
    (tmp_path / "docs" / "ciclos").mkdir()
    (tmp_path / documento).write_text("regra\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "documento do método")
    congelado = git("rev-parse", "HEAD")
    _registrar(tmp_path, git, congelado)
    assert lacre.commit_congelado(tmp_path) == congelado
    (tmp_path / documento).write_text("outra regra\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="não foi para um commit"):
        lacre.commit_congelado(tmp_path)
    git("commit", "-q", "-am", "muda a regra depois de congelar")
    with pytest.raises(lacre.ProvaLacrada, match="mudou depois"):
        lacre.commit_congelado(tmp_path)


def test_arquivo_novo_nao_passa_com_o_git_mandado_esconder(tmp_path):
    git = _repositorio(tmp_path)
    _registrar(tmp_path, git, git("rev-parse", "HEAD"))
    git("config", "status.showUntrackedFiles", "no")
    (tmp_path / "lab" / "atalho.py").write_text("X = 1\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="não foi para um commit"):
        lacre.commit_congelado(tmp_path)


@pytest.mark.parametrize("marca", ["--assume-unchanged", "--skip-worktree"])
def test_alteracao_que_o_git_foi_mandado_nao_olhar_nao_passa(tmp_path, marca):
    git = _repositorio(tmp_path)
    _registrar(tmp_path, git, git("rev-parse", "HEAD"))
    git("update-index", marca, "lab/metodo.py")
    (tmp_path / "lab" / "metodo.py").write_text("PARAMETRO = 4\n", encoding="utf-8")
    with pytest.raises(lacre.ProvaLacrada, match="não olhar"):
        lacre.commit_congelado(tmp_path)


def test_relatorio_e_documentos_podem_mudar_depois_do_congelamento(tmp_path):
    git = _repositorio(tmp_path)
    congelado = git("rev-parse", "HEAD")
    (tmp_path / "docs" / "nota.md").write_text("texto\n", encoding="utf-8")
    git("add", "-A")
    git("commit", "-q", "-m", "documento")
    _registrar(tmp_path, git, congelado)
    assert lacre.commit_congelado(tmp_path) == congelado

