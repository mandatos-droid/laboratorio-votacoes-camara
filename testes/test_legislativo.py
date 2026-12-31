"""Tabelas legislativas: contrato, chaves e, sobretudo, datas públicas que não vazam."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lab import contratos, fontes, legislativo

T = pd.Timestamp
API = "https://dadosabertos.camara.leg.br/api/v2"
CAPTURA = "2027-06-30"
FIM_DA_CAPTURA = T("2027-06-30 23:59:59")


def _csv(caminho: Path, linhas: list[dict]) -> None:
    pd.DataFrame(linhas).to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


def _prop(id_, apresentada, tipo="PL", ementa="Altera a lei.", ano="2023", principal=None, descricao="Projeto de Lei", status="2026-11-30T10:00:00"):
    return {
        "id": str(id_), "siglaTipo": tipo, "numero": "1", "ano": ano, "descricaoTipo": descricao, "ementa": ementa, "keywords": "indexação", "dataApresentacao": apresentada,
        "uriPropPrincipal": f"{API}/proposicoes/{principal}" if principal else None, "urlInteiroTeor": "", "ultimoStatus_dataHora": status, "ultimoStatus_regime": "Urgência",
        "ultimoStatus_descricaoSituacao": "Transformado em Norma Jurídica", "ultimoStatus_despacho": "Aprovado",
    }


def _autor(prop, ordem, deputado, partido="PT", tipo="Deputado(a)", proponente="1"):
    return {"idProposicao": str(prop), "idDeputadoAutor": deputado and str(deputado), "tipoAutor": tipo, "nomeAutor": f"Autor {deputado}", "siglaPartidoAutor": partido, "siglaUFAutor": "SP", "ordemAssinatura": str(ordem), "proponente": proponente}


def _tema(prop, cod, relevancia="0"):
    return {"uriProposicao": f"{API}/proposicoes/{prop}", "codTema": str(cod), "tema": f"Tema {cod}", "relevancia": relevancia}


def _orgao(id_, sigla, inicio=None, instalacao=None, fim=None):
    return {"uri": f"{API}/orgaos/{id_}", "sigla": sigla, "nome": f"Comissão {sigla}", "tipoOrgao": "Comissão Permanente", "casa": "Câmara dos Deputados", "dataInicio": inicio, "dataInstalacao": instalacao, "dataFim": fim, "descricaoSituacao": "Instalada"}


def _membro(orgao, sigla, deputado, inicio, fim=None, cargo="Titular"):
    return {"uriOrgao": f"{API}/orgaos/{orgao}", "siglaOrgao": sigla, "nomeOrgao": f"Comissão {sigla}", "uriDeputado": f"{API}/deputados/{deputado}", "siglaPartido": "PATRI", "cargo": cargo, "dataInicio": inicio, "dataFim": fim}


@pytest.fixture()
def bruto(tmp_path: Path) -> Path:
    pasta = tmp_path / CAPTURA
    pasta.mkdir()
    fontes.definir_captura(CAPTURA)
    # Vizinhas regulares, uma por dia antes e depois das proposições de interesse, para dar escala à ordem dos ids.
    regular = lambda id_, dia: _prop(id_, f"{dia:%Y-%m-%d}T10:00:00", tipo="REQ", ementa="Requer audiência.")
    vizinhas = [regular(3960 + i, T("2023-01-01") + pd.Timedelta(days=i)) for i in range(40)] + [regular(5000 + i, T("2023-03-01") + pd.Timedelta(days=i)) for i in range(60)]
    _csv(pasta / "proposicoes-2010.csv", [
        _prop(100, "2010-05-05T09:00:00", ano="2010"),  # antiga e votada
        _prop(101, "2010-05-05T09:00:00", ano="2010"),  # antiga e nunca votada: fica fora
    ])
    _csv(pasta / "proposicoes-2023.csv", [
        *vizinhas,
        _prop(4000, "2023-02-10T15:30:00", ementa="Institui o programa.\r\n\r\nNOVA EMENTA DA REDAÇÃO FINAL: Institui o programa aprovado."),
        _prop(4001, "2023-02-11T00:00:00", tipo="MPV"),  # sem hora
        _prop(4002, "2012-02-11T10:00:00"),  # antiga, renumerada em 2023
        _prop(4003, "2023-02-12T10:00:00"),  # com pedido de coautoria
        _prop(4004, "2023-02-13T10:00:00", tipo="REQ", descricao="Requerimento de Inclusão ou Retirada de Assinatura em Proposição de Iniciativa Individual", ementa="Requer.", principal=4003, status="2023-06-20T18:00:00"),
        _prop(5060, "2022-11-07T18:00:00"),  # cadastrada meses depois da data que declara
    ])
    _csv(pasta / "proposicoes-2027.csv", [_prop(9000, "2027-03-01T10:00:00", ano="2027")])
    _csv(pasta / "proposicoesAutores-2010.csv", [_autor(100, 1, None, None, "Órgão do Poder Executivo")])
    _csv(pasta / "proposicoesAutores-2023.csv", [
        _autor(4000, 1, 1), _autor(4000, 2, 2, "PATRI", proponente="0"), _autor(4000, 3, 3),
        _autor(4003, 1, 1), _autor(4003, 2, 2), _autor(4002, 1, 3), _autor(7777, 1, 1),
    ])
    _csv(pasta / "proposicoesAutores-2027.csv", [_autor(9000, 1, 1)])
    _csv(pasta / "proposicoesTemas-2010.csv", [_tema(100, 40)])
    _csv(pasta / "proposicoesTemas-2023.csv", [_tema(4000, 40), _tema(4000, 40, "1"), _tema(4000, 56)])
    _csv(pasta / "proposicoesTemas-2027.csv", [_tema(9000, 40)])
    _csv(pasta / "votacoesObjetos-2023.csv", [{"idVotacao": "4000-1", "proposicao_id": "100"}, {"idVotacao": "4000-1", "proposicao_id": "4000"}, {"idVotacao": "999-1", "proposicao_id": "101"}])
    _csv(pasta / "votacoesObjetos-2027.csv", [{"idVotacao": "9000-1", "proposicao_id": "9000"}])
    _csv(pasta / "orgaos.csv", [_orgao(1, "CCJC", "2011-03-02T00:00:00", "2026-02-10T00:00:00"), _orgao(2, "MESA"), _orgao(3, "MPV1"), _orgao(4, "NOVA", "2027-05-05T00:00:00")])
    _csv(pasta / "orgaosDeputados-L56.csv", [_membro(2, "MESA", 1, "2021-02-03", "2023-01-31", "Presidente")])
    _csv(pasta / "orgaosDeputados-L57.csv", [
        _membro(1, "CCJC", 1, "2023-03-10", "2024-02-04"), _membro(1, "CCJC", 1, "2024-03-05"), _membro(1, "CCJC", 2, "2023-03-10", "2027-04-01"),
        _membro(5, "GT", 2, "2023-08-23"), _membro(5, "GT", 2, "2023-08-23", "2024-11-19"),  # a mesma entrada, repetida
        _membro(5, "GT", 3, "2023-09-01", "2019-05-16"),  # fim anterior ao início
    ])
    frente = lambda id_, criada, leg, historico: {"id": str(id_), "titulo": f"Frente {id_}", "dataCriacao": criada, "idLegislatura": str(leg), "situacao": historico, "coordenador_id": "1"}
    _csv(pasta / "frentes.csv", [
        frente(10, "2023-03-28", 57, "24/02/2023 - Recebidos REQ 255/2023 e adesões.\r\n5/8/2024 - Confirmada adesão do Dep. Publique-se."),
        frente(11, "2023-05-02", 57, "20/04/2023 - Recebidos REQ e adesões."), frente(12, "2015-05-02", 55, ""), frente(13, "2027-05-02", 57, ""),
    ])
    integrante = lambda f, d, t="Membro": {"id": str(f), "deputado_.id": d and str(d), "deputado_.titulo": t}
    _csv(pasta / "frentesDeputados.csv", [integrante(10, 1), integrante(10, 1, "Coordenador"), integrante(10, None, "Coordenador"), integrante(11, 1), integrante(11, 3), integrante(12, 1), integrante(13, 1)])
    exercicio = lambda quando: [{"dataHora": quando, "idLegislatura": 57, "situacao": "Exercício", "condicaoEleitoral": "Titular", "siglaPartido": "PT", "siglaUf": "SP", "descricaoStatus": ""}]
    with open(pasta / "deputados-historico.jsonl", "w", encoding="utf-8") as f:
        for id_, quando in {1: "2023-02-01T12:00", 2: "2023-02-01T12:00", 3: "2024-08-28T14:09"}.items():
            f.write(json.dumps({"id": id_, "historico": exercicio(quando)}, ensure_ascii=False) + "\n")
    return pasta


def _base(prova: bool = False) -> dict[str, pd.DataFrame]:
    ids, props, fins = ["4000-1"], [4000], [T("2023-09-01 18:00:00")]
    if prova:
        ids, props, fins = [*ids, "9000-1"], [*props, 9000], [*fins, T("2027-09-01 18:00:00")]
    return {
        "votacoes": pd.DataFrame({"id_votacao": ids, "id_proposicao": pd.array(props, dtype="Int64")}),
        "resultados": pd.DataFrame({"id_votacao": ids, "publico_em": pd.Series(fins, dtype="datetime64[s]")}),
        "registros_previos": pd.DataFrame({"id_votacao": ids[:1], "id_proposicao": pd.array(props[:1], dtype="Int64")}),
    }


@pytest.fixture()
def tabelas(bruto):
    return legislativo.construir(bruto, _base())


def _conferir_contrato(tabelas: dict[str, pd.DataFrame]) -> None:
    assert set(tabelas) == {t.nome for t in legislativo.TABELAS}
    for contrato in legislativo.TABELAS:
        tabela = tabelas[contrato.nome]
        assert list(tabela.columns) == contrato.nomes(), contrato.nome
        assert not tabela.duplicated(list(contrato.chave)).any(), contrato.nome
        assert tabela[list(contrato.chave)].notna().all().all(), contrato.nome
        assert tabela["publico_em"].notna().all() and tabela["publico_em"].dtype == "datetime64[s]", contrato.nome
        assert contrato.lado_do_lacre in contrato.nomes()
        assert all(c.uso in contratos.USOS for c in contrato.colunas)


# ---------------------------------------------------------------- contrato


def test_contrato_e_chaves(tabelas):
    _conferir_contrato(tabelas)
    assert all(len(t) for t in tabelas.values())


def test_retrato_da_captura_e_sempre_auditoria():
    """A visão entrega coluna de resultado; o que só se sabe na captura tem de ser auditoria."""
    retratos = {"ementa", "numero", "ano", "palavras_chave", "id_principal", "ultimo_despacho", "ultimo_andamento_em", "url_inteiro_teor", "extinto_em", "instalado_em", "historico", "universo"}
    for contrato in legislativo.TABELAS:
        for coluna in contrato.colunas:
            assert coluna.uso != "resultado"
            if coluna.nome in retratos or coluna.nome.endswith("_na_captura"):
                assert coluna.uso == "auditoria", f"{contrato.nome}.{coluna.nome}"


def test_arquivos_tem_nome_e_url_unicos():
    nomes = [n for n, _ in legislativo.arquivos()]
    assert len(nomes) == len(set(nomes)) and all(u.endswith("/" + n) for n, u in legislativo.arquivos())


def test_sem_a_prova_nada_de_2027_em_diante(bruto, tabelas):
    limite = T(contratos.LACRE_INICIO)
    for contrato in legislativo.TABELAS:
        assert (tabelas[contrato.nome][contrato.lado_do_lacre] < limite).all(), contrato.nome
    tudo = legislativo.construir(bruto, _base(prova=True), incluir_prova=True)
    _conferir_contrato(tudo)
    assert 9000 in set(tudo["proposicoes"]["id_proposicao"]) and 9000 not in set(tabelas["proposicoes"]["id_proposicao"])


def test_sem_a_prova_os_arquivos_anuais_de_2027_nem_sao_abertos(bruto):
    for arquivo in bruto.glob("*-2027.csv"):
        arquivo.write_text("lixo")
    legislativo.construir(bruto, _base())


def test_e_deterministico(bruto, tabelas):
    outra = legislativo.construir(bruto, _base())
    for nome, tabela in tabelas.items():
        pd.testing.assert_frame_equal(tabela, outra[nome])


def test_pasta_sem_data_de_captura_e_recusada(tmp_path):
    with pytest.raises(ValueError):
        legislativo.data_da_captura(tmp_path / "bruto")


# ---------------------------------------------------------------- proposições


def test_proposicao_data_publica(tabelas):
    p = tabelas["proposicoes"].set_index("id_proposicao")["publico_em"]
    assert p[4000] == T("2023-02-10 15:30:00")
    assert p[4001] == T("2023-02-11 23:59:59")  # sem hora: fim do dia, não meia-noite


def test_proposicao_antiga_so_fica_publica_com_o_fato_que_a_trouxe(tabelas):
    p = tabelas["proposicoes"].set_index("id_proposicao")
    assert p.loc[100, "publico_em"] == T("2023-09-01 18:00:00") and p.loc[100, "universo"] == "referenciada"
    assert p.loc[4002, "publico_em"] == T("2023-12-31 23:59:59") and p.loc[4002, "universo"] == "renumerada"
    assert 101 not in p.index  # só aparece em votação que não está na base


def test_cadastro_tardio_adia_a_data(tabelas):
    p = tabelas["proposicoes"].set_index("id_proposicao")
    assert p.loc[5060, "apresentada_em"] == T("2022-11-07 18:00:00")
    assert p.loc[5060, "publico_em"] > T("2023-04-01")
    assert p.loc[5030, "publico_em"] == p.loc[5030, "apresentada_em"]  # vizinha regular não muda


@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("Cria o fundo.", "Cria o fundo."),
        ("Cria o fundo.\r\n\r\nNOVA EMENTA: Extingue o fundo.", "Cria o fundo."),
        ("Cria o fundo. _NOVA EMENTA DA REDAÇÃO FINAL: Extingue.", "Cria o fundo."),
        ("Extingue o fundo.(NOVA EMENTA)", pd.NA),
        (None, pd.NA),
    ],
)
def test_ementa_inicial_nao_traz_a_ementa_nova(texto, esperado):
    lida = legislativo.ementa_inicial(texto)
    assert (pd.isna(lida) and pd.isna(esperado)) or lida == esperado


# ---------------------------------------------------------------- autores e temas


def test_autor_data_publica(tabelas):
    a = tabelas["autores_de_proposicao"].set_index(["id_proposicao", "ordem_assinatura"])
    assert a.loc[(4000, 2), "publico_em"] == T("2023-02-10 15:30:00")
    assert a.loc[(4000, 3), "publico_em"] == T("2024-08-28 23:59:59")  # só assumiu em 2024: assinatura tardia
    assert a.loc[(4003, 1), "publico_em"] == T("2023-02-12 10:00:00")  # quem encabeça não é adiado
    assert a.loc[(4003, 2), "publico_em"] == T("2023-06-20 23:59:59")  # coautor: despacho do pedido
    assert a.loc[(4002, 1), "publico_em"] == T("2023-12-31 23:59:59")  # herda a data da proposição


def test_autor_primeiro_signatario_e_partido(tabelas):
    a = tabelas["autores_de_proposicao"].set_index(["id_proposicao", "ordem_assinatura"])
    assert a.loc[(4000, 1), "primeiro_signatario"] and not a.loc[(4000, 2), "primeiro_signatario"]
    assert not a.loc[(4000, 2), "proponente"]
    assert a.loc[(4000, 2), "partido_bruto"] == "PATRI" and a.loc[(4000, 2), "partido"] == "PATRIOTA"
    assert pd.isna(a.loc[(100, 1), "id_deputado"])
    assert 7777 not in a.index.get_level_values(0)


def test_tema_so_e_publico_na_captura(tabelas):
    t = tabelas["temas_de_proposicao"]
    assert (t["publico_em"] == FIM_DA_CAPTURA).all()
    assert t.loc[(t["id_proposicao"] == 4000) & (t["cod_tema"] == 40), "relevancia"].tolist() == [1]


# ---------------------------------------------------------------- órgãos


def test_orgao_data_publica(tabelas, bruto):
    o = tabelas["orgaos"].set_index("id_orgao")
    assert o.loc[1, "publico_em"] == T("2011-03-02 23:59:59")
    assert o.loc[2, "publico_em"] == T("2021-02-03 23:59:59")  # sem criação: primeiro membro
    assert o.loc[5, "publico_em"] == T("2023-08-23 23:59:59") and not o.loc[5, "no_cadastro"]
    assert 3 not in o.index  # sem sinal nenhum: só na captura
    tudo = legislativo.construir(bruto, _base(), incluir_prova=True)["orgaos"].set_index("id_orgao")
    assert tudo.loc[3, "publico_em"] == FIM_DA_CAPTURA


def test_membro_de_orgao_nao_revela_saida_futura(tabelas):
    m = tabelas["membros_de_orgao"]
    dia = lambda d: legislativo.membros_em(m[m["publico_em"] < T(d)]).query("id_orgao == 1")["id_deputado"].tolist()
    assert dia("2023-03-10") == []  # sem hora: não vale no próprio dia
    assert sorted(dia("2023-03-11")) == [1, 2]
    assert sorted(dia("2024-02-04 12:00")) == [1, 2]
    assert dia("2024-02-05") == [2]
    assert sorted(dia("2024-03-06")) == [1, 2]
    antes = m[m["publico_em"] < T("2024-02-04")]
    assert "fim" not in m.columns and not ((antes["evento"] == "saida") & (antes["id_orgao"] == 1)).any()


def test_membro_repetido_ou_com_datas_invertidas(tabelas):
    m = tabelas["membros_de_orgao"].query("id_orgao == 5")
    repetido = m[m["id_deputado"] == 2]
    assert repetido["evento"].tolist() == ["entrada"] and repetido["linhas_na_fonte"].item() == 2
    invertido = m[m["id_deputado"] == 3]
    assert invertido["datas_invertidas"].all() and (invertido["publico_em"] == T("2023-09-01 23:59:59")).all()
    assert 3 not in legislativo.membros_em(m)["id_deputado"].tolist()


# ---------------------------------------------------------------- frentes


def test_frente_data_publica(tabelas):
    f = tabelas["frentes"].set_index("id_frente")
    assert f.loc[10, "publico_em"] == T("2023-03-28 23:59:59")
    assert set(f.index) == {10, 11}  # legislatura 55 fora do recorte; 2027 é prova


def test_membro_de_frente_data_publica(tabelas):
    m = tabelas["membros_de_frente"].set_index(["id_frente", "id_deputado"])
    assert m.loc[(10, 1), "publico_em"] == T("2024-08-05 23:59:59")  # houve adesão depois da criação
    assert m.loc[(10, 1), "titulo_na_captura"] == "Coordenador"
    assert m.loc[(11, 1), "publico_em"] == T("2023-05-02 23:59:59")
    assert m.loc[(11, 3), "publico_em"] == T("2024-08-28 23:59:59")  # assumiu depois


@pytest.mark.parametrize("texto, esperado", [("05/06/07 - Apresentação", "2007-06-05"), ("1.2.2023 e 31/02/2024", "2023-02-01"), ("01/01/2099", None), (None, None), ("REQ 255/2023", None)])
def test_ultima_data_no_texto(texto, esperado):
    lida = legislativo.ultima_data_no_texto(texto, FIM_DA_CAPTURA)
    assert pd.isna(lida) if esperado is None else lida == T(esperado)


# ---------------------------------------------------------------- base real


@pytest.fixture(scope="module")
def real():
    pastas = sorted(Path("dados/bruto").glob("????-??-??"))
    if not pastas:
        pytest.skip("arquivos brutos ausentes")
    fontes.definir_captura(pastas[-1].name)
    if not all((pastas[-1] / nome).exists() or fontes.pode_faltar(nome) for nome, _ in legislativo.arquivos()):
        pytest.skip("arquivos brutos ausentes")
    canonica = Path("dados/canonico") / pastas[-1].name / "desenvolvimento"
    nomes = ("votacoes", "resultados", "registros_previos")
    if not all((canonica / f"{n}.parquet").exists() for n in nomes):
        pytest.skip("base real ausente: rode `make base` antes")
    base = {n: pd.read_parquet(canonica / f"{n}.parquet") for n in nomes}
    return base, legislativo.construir(pastas[-1], base), legislativo.data_da_captura(pastas[-1])


@pytest.mark.filterwarnings("ignore:.*não estão nos arquivos")
def test_real_contrato_e_lacre(real):
    _, tabelas, _ = real
    _conferir_contrato(tabelas)
    for contrato in legislativo.TABELAS:
        assert (tabelas[contrato.nome][contrato.lado_do_lacre] < T(contratos.LACRE_INICIO)).all(), contrato.nome


def test_real_data_publica_nunca_antes_do_evento(real):
    base, t, captura = real
    p = t["proposicoes"]
    assert (p["publico_em"] >= p["apresentada_em"]).all()
    sem_hora = p[p["apresentada_em"] == p["apresentada_em"].dt.normalize()]
    assert (sem_hora["publico_em"] >= sem_hora["apresentada_em"] + pd.Timedelta(hours=23)).all()
    antigas = p[p["apresentada_em"] < legislativo.INICIO_DO_UNIVERSO]
    primeira = base["votacoes"].merge(base["resultados"][["id_votacao", "publico_em"]], on="id_votacao").groupby("id_proposicao")["publico_em"].min()
    votadas = antigas[(antigas["universo"] == "referenciada") & antigas["id_proposicao"].isin(primeira.index)]
    assert len(votadas) and (votadas["publico_em"] >= base["resultados"]["publico_em"].min()).all()
    assert (antigas["publico_em"] >= legislativo.INICIO_DO_UNIVERSO).all()

    a = t["autores_de_proposicao"].merge(p[["id_proposicao", "publico_em"]], on="id_proposicao", suffixes=("", "_da_proposicao"))
    assert len(a) == len(t["autores_de_proposicao"]) and (a["publico_em"] >= a["publico_em_da_proposicao"]).all()
    assert (t["temas_de_proposicao"]["publico_em"] == captura).all()

    o = t["orgaos"]
    assert (o["publico_em"] > o["criado_em"].fillna(T("1900-01-01"))).all()
    m = t["membros_de_orgao"]
    assert (m["publico_em"] >= m["inicio"] + pd.Timedelta(hours=23)).all()
    entradas = m[m["evento"] == "entrada"].set_index(["id_orgao", "id_deputado", "cargo", "inicio"])["publico_em"]
    saidas = m[m["evento"] == "saida"].set_index(["id_orgao", "id_deputado", "cargo", "inicio"])["publico_em"]
    assert saidas.index.isin(entradas.index).all() and (saidas >= entradas.reindex(saidas.index)).all()

    f = t["frentes"].set_index("id_frente")
    assert (f["publico_em"] > f["criada_em"]).all()
    mf = t["membros_de_frente"]
    assert (mf["publico_em"] >= mf["id_frente"].map(f["publico_em"])).all()
    assert (mf["publico_em"] >= mf["id_frente"].map(f["ultimo_andamento_em"])).all()


def test_real_cobertura_das_proposicoes_afetadas(real):
    base, t, _ = real
    afetadas = set(base["votacoes"]["id_proposicao"].dropna())
    assert afetadas <= set(t["proposicoes"]["id_proposicao"])
    a = t["autores_de_proposicao"]
    assert afetadas <= set(a.loc[a["primeiro_signatario"], "id_proposicao"])


def test_real_o_estimador_de_cadastro_nao_contradiz_as_votacoes(real):
    """Nenhuma proposição recente pode ter data pública posterior à abertura de uma votação sobre ela."""
    base, t, _ = real
    p = t["proposicoes"].query("universo == 'completo'").set_index("id_proposicao")["publico_em"]
    v = base["votacoes"].dropna(subset=["id_proposicao"])
    publica = v["id_proposicao"].map(p)
    assert (publica.dropna() < v.loc[publica.notna(), "aberta_em"]).all()
