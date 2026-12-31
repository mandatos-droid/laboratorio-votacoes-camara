"""Registro bitemporal: impressão digital, livro, conteúdo das mudanças e modo estrito."""
import gzip
import hashlib
import json
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from lab import canonico, contratos, registro, tempo

# Instantes em UTC; em Brasília são três horas a menos.
C1, T1 = "2026-12-28", "2026-12-28T13:00:00Z"
C2, T2 = "2026-12-29", "2026-12-29T13:00:00Z"
C3, T3 = "2026-12-30", "2026-12-30T13:00:00Z"


@pytest.fixture()
def tabelas(bruto):
    """Base sintética de 2024 e 2025, só com as três votações que estes testes usam."""
    usadas = {"100-1", "100-2", "100-9"}
    completas = canonico.construir(bruto)
    return {nome: (t[t["id_votacao"].isin(usadas)].reset_index(drop=True) if "id_votacao" in t else t) for nome, t in completas.items()}


def ts(texto):
    return pd.Timestamp(texto)


def registrar(captura, instante, tabelas, pasta):
    return registro.registrar(captura, instante, *canonico.separar(tabelas), pasta)


def copiar(tabelas):
    return {nome: tabela.copy() for nome, tabela in tabelas.items()}


def sem_votacao(tabelas, id_votacao):
    return {nome: (t[t["id_votacao"] != id_votacao].reset_index(drop=True) if "id_votacao" in t else t.copy()) for nome, t in tabelas.items()}


def com_retificacao(tabelas, id_votacao="100-1", partido="PSB"):
    """O partido do deputado 1 em uma votação é corrigido na fonte."""
    novas = copiar(tabelas)
    v = novas["votos"]
    v.loc[(v["id_votacao"] == id_votacao) & (v["id_deputado"] == 1), "partido"] = partido
    return novas


def com_a_prova(tabelas):
    """As mesmas tabelas com a votação de 2025 levada para 2027, dentro do lacre."""
    novas = copiar(tabelas)
    for t in novas.values():
        if "id_votacao" in t:
            for coluna in {"data", "publico_em"} & set(t.columns):
                t[coluna] = t[coluna].where(t["id_votacao"] != "100-9", t[coluna] + pd.DateOffset(years=2)).astype("datetime64[s]")
    return novas


def arquivos(pasta):
    return {str(c.relative_to(pasta)): c.read_bytes() for c in sorted(pasta.rglob("*")) if c.is_file()}


# --- impressão digital ------------------------------------------------------


def test_toda_tabela_do_contrato_tem_unidade_declarada():
    for contrato in contratos.TABELAS:
        assert {c.partition("//")[0] for c in registro.UNIDADES[contrato.nome]} <= set(contrato.nomes())


def test_impressao_nao_muda_com_a_ordem_de_linhas_e_colunas(tabelas):
    embaralhadas = {n: t.sample(frac=1, random_state=7)[list(reversed(t.columns))] for n, t in tabelas.items()}
    pd.testing.assert_frame_equal(registro.impressoes(tabelas), registro.impressoes(embaralhadas))


def test_impressao_nao_depende_do_tipo_de_armazenamento(tabelas):
    outras = {}
    for nome, t in tabelas.items():
        t = t.copy()
        for c in t.columns:
            if isinstance(t[c].dtype, pd.StringDtype):
                t[c] = t[c].astype(object).where(t[c].notna(), None)
            elif t[c].dtype == "Int64":
                t[c] = t[c].astype("Float64").astype(float)
            elif str(t[c].dtype).startswith("datetime64"):
                t[c] = t[c].astype("datetime64[ns]")
        outras[nome] = t
    pd.testing.assert_frame_equal(registro.impressoes(tabelas), registro.impressoes(outras))


def test_impressao_sobrevive_ao_parquet(tabelas, tmp_path):
    canonico.gravar(tabelas, tmp_path)
    relidas = {n: pd.read_parquet(tmp_path / f"{n}.parquet") for n in tabelas}
    pd.testing.assert_frame_equal(registro.impressoes(tabelas), registro.impressoes(relidas))


def test_impressao_tem_valor_fixo():
    """Calculada à mão pela regra escrita no módulo. Se mudar, todo o livro perde a continuidade."""
    t = pd.DataFrame({"id_evento": pd.array([7, 7], dtype="Int64"), "inicio": pd.to_datetime(["2024-03-05 09:55:00", None]), "tipo": ["Sessão", None]})
    esperado = hashlib.sha256("id_evento=1:7;\nid_evento=1:7;inicio=19:2024-03-05T09:55:00;tipo=6:Sessão;".encode()).hexdigest()
    achado = registro.impressoes({"sessoes": t})
    assert achado.to_dict("records") == [{"tabela": "sessoes", "unidade": "7", "impressao": esperado, "linhas": 2}]


def test_impressao_distingue_o_que_e_diferente():
    def digital(**colunas):
        return registro.impressoes({"sessoes": pd.DataFrame({"id_evento": [1], **colunas})})["impressao"][0]

    diferentes = [digital(a=["x"]), digital(a=["y"]), digital(b=["x"]), digital(a=[""]), digital(a=[None]), digital(a=["x"], b=["x"]), digital(a=["x;b=1:x"]), digital(a=[1]), digital(a=[1.5])]
    assert len(set(diferentes)) == len(diferentes)
    assert digital(a=["x"]) == digital(a=["x"], coluna_nova=[None])  # coluna vazia não conta


def test_linha_repetida_conta():
    uma = registro.impressoes({"sessoes": pd.DataFrame({"id_evento": [1]})})
    duas = registro.impressoes({"sessoes": pd.DataFrame({"id_evento": [1, 1]})})
    assert uma["impressao"][0] != duas["impressao"][0]


def test_tabela_sem_unidade_e_tipo_desconhecido_sao_recusados():
    with pytest.raises(registro.ErroDeRegistro, match="UNIDADES"):
        registro.impressoes({"inventada": pd.DataFrame({"x": [1]})})
    with pytest.raises(registro.ErroDeRegistro, match="serialização"):
        registro.impressoes({"sessoes": pd.DataFrame({"id_evento": [1], "x": [(1, 2)]})})


# --- instante ---------------------------------------------------------------


def test_instante_da_captura_e_o_maior_dos_baixados_em_hora_de_brasilia():
    m = {"captura": C2, "arquivos": {"a": {"capturado_em": "2026-12-29T12:00:00Z"}, "b": {"capturado_em": T2}, "c": {"origem": "reaproveitado"}}}
    assert registro.instante_da_captura(m) == (T2, "manifesto")
    assert registro.hora_de_brasilia(T2) == ts("2026-12-29 10:00:00")


def test_sem_horario_no_manifesto_vale_o_fim_do_dia():
    instante, origem = registro.instante_da_captura({"captura": C1, "arquivos": {"a": {"capturado_em": T1}, "b": {}}})
    assert registro.hora_de_brasilia(instante) == ts("2026-12-28 23:59:59")
    assert origem == "fim do dia da captura"


# --- livro ------------------------------------------------------------------


def test_tres_capturas_com_unidade_nova_alterada_e_removida(tabelas, tmp_path):
    r1 = registrar(C1, T1, sem_votacao(tabelas, "100-2"), tmp_path)
    r2 = registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    r3 = registrar(C3, T3, sem_votacao(com_retificacao(tabelas), "100-2"), tmp_path)
    assert r1["primeira"] and r1["mudancas"] == {"nova": r1["unidades"], "alterada": 0, "removida": 0}
    assert r2["mudancas_por_tabela"]["votos"] == {"nova": 1, "alterada": 1, "removida": 0}
    assert r3["mudancas_por_tabela"]["votos"] == {"nova": 0, "alterada": 0, "removida": 1}

    livro = registro.ler_livro(tmp_path)
    v = registro.versoes(livro)
    v = v[v["tabela"] == "votos"].sort_values(["unidade", "visto_de"])
    b = registro.hora_de_brasilia
    obtido = [(u, d, None if pd.isna(a) else a) for u, d, a in zip(v["unidade"], v["visto_de"], v["visto_ate"])]
    assert obtido == [("100-1", b(T1), b(T2)), ("100-1", b(T2), None), ("100-2", b(T2), b(T3)), ("100-9", b(T1), None)]

    def votos_em(captura):
        e = registro.estado(livro, captura)
        return e[e["tabela"] == "votos"].set_index("unidade")["visto_de"].to_dict()

    assert votos_em(C1) == {"100-1": b(T1), "100-9": b(T1)}
    assert votos_em(C2) == {"100-1": b(T2), "100-2": b(T2), "100-9": b(T1)}
    assert votos_em(C3) == {"100-1": b(T2), "100-9": b(T1)}


def test_versao_que_volta_igual_abre_periodo_novo(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    registrar(C3, T3, tabelas, tmp_path)
    e = registro.estado(registro.ler_livro(tmp_path)).set_index(["tabela", "unidade"])
    assert e.loc[("votos", "100-1"), "visto_de"] == registro.hora_de_brasilia(T3)


def test_captura_sem_mudanca_fica_no_livro_e_nao_guarda_conteudo(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    r = registrar(C2, T2, tabelas, tmp_path)
    assert r["mudancas"] == {"nova": 0, "alterada": 0, "removida": 0}
    livro = registro.ler_livro(tmp_path)
    assert livro.attrs["capturas"] == [C1, C2] and set(livro["captura"]) == {C1}
    assert not (tmp_path / "conteudo").exists()
    assert len(registro.estado(livro, C2)) == r["unidades"]


def test_registrar_de_novo_nao_altera_nada(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    antes = arquivos(tmp_path)
    repetida = registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    assert repetida["ja_registrada"] and repetida["unidades_que_diferem_do_livro"] == 0
    assert registrar(C1, T1, com_retificacao(tabelas), tmp_path)["unidades_que_diferem_do_livro"] == 1
    assert arquivos(tmp_path) == antes


def test_mudanca_no_codigo_da_base_e_avisada(tabelas, tmp_path, monkeypatch):
    registrar(C1, T1, tabelas, tmp_path)
    assert not registrar(C2, T2, tabelas, tmp_path)["codigo_mudou"]
    monkeypatch.setattr(registro, "versao_do_codigo", lambda: "outra")
    assert registrar(C3, T3, com_retificacao(tabelas), tmp_path)["codigo_mudou"]


def test_gravacao_e_deterministica(tabelas, tmp_path):
    for pasta in ("a", "b"):
        registrar(C1, T1, tabelas, tmp_path / pasta)
        registrar(C2, T2, com_retificacao(tabelas), tmp_path / pasta)
    assert arquivos(tmp_path / "a") == arquivos(tmp_path / "b")


def test_gravacao_interrompida_e_refeita(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    completa = arquivos(tmp_path)
    (tmp_path / "livro" / f"{C2}.json").unlink()  # a ficha é o último arquivo gravado
    (tmp_path / "conteudo" / C2 / "sobra.parquet").write_bytes(b"x")
    assert registro.ler_livro(tmp_path).attrs["capturas"] == [C1]
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    assert arquivos(tmp_path) == completa


def test_livro_adulterado_e_recusado(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    ficha = tmp_path / "livro" / f"{C1}.json"
    ficha.write_text(json.dumps({**json.loads(ficha.read_text()), "sha256_do_livro": "0" * 64}))
    with pytest.raises(registro.ErroDeRegistro, match="não confere"):
        registro.ler_livro(tmp_path)


def test_captura_fora_de_ordem_ou_tabela_que_some_sao_recusadas(tabelas, tmp_path):
    registrar(C2, T2, tabelas, tmp_path)
    for captura, instante in ((C1, T1), (C3, T1)):
        with pytest.raises(registro.ErroDeRegistro, match="não é posterior"):
            registrar(captura, instante, tabelas, tmp_path)
    dev, prova, posterior = canonico.separar(tabelas)
    with pytest.raises(registro.ErroDeRegistro, match="não vieram"):
        registro.registrar(C3, T3, {"votos": dev["votos"]}, {"votos": prova["votos"]}, {"votos": posterior["votos"]}, tmp_path)


def test_tabela_nova_entra_na_captura_seguinte(tabelas, tmp_path):
    dev, prova, posterior = canonico.separar(tabelas)
    sem = lambda t: {n: v for n, v in t.items() if n != "sessoes"}
    registro.registrar(C1, T1, sem(dev), sem(prova), sem(posterior), tmp_path)
    r = registro.registrar(C2, T2, dev, prova, posterior, tmp_path)
    assert r["mudancas"] == {"nova": len(tabelas["sessoes"]), "alterada": 0, "removida": 0}


# --- conteúdo e lacre -------------------------------------------------------


def test_versao_antiga_e_recuperavel_depois_de_retificacao(tabelas, tmp_path):
    registrar(C1, T1, sem_votacao(tabelas, "100-1"), tmp_path)
    registrar(C2, T2, tabelas, tmp_path)
    registrar(C3, T3, com_retificacao(tabelas), tmp_path)
    partido = lambda captura: registro.recuperar_versao("votos", "100-1", captura, tmp_path).set_index("id_deputado")["partido"][1]
    assert partido(C2) == "PT"
    assert partido(C3) == "PSB"


def test_conteudo_da_primeira_captura_nao_e_guardado(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    with pytest.raises(registro.ErroDeRegistro, match="sem conteúdo"):
        registro.recuperar_versao("votos", "100-1", C1, tmp_path)


@pytest.mark.parametrize("preparar, lado, periodo, ano", [(copiar, "desenvolvimento", "2025-2026/", 2025), (com_a_prova, "prova", "posterior/", 2027)], ids=["2025", "2027"])
def test_o_conteudo_e_gravado_nos_lados_todos_e_separado_por_periodo(tabelas, tmp_path, preparar, lado, periodo, ano):
    tabelas = preparar(tabelas)
    registrar(C1, T1, tabelas, tmp_path)
    r = registrar(C2, T2, com_retificacao(com_retificacao(tabelas, "100-9"), "100-1"), tmp_path)
    assert r["mudancas"]["alterada"] == 2 and r["so_impressao_digital"] == []
    assert r["linhas_guardadas"] == {"desenvolvimento": 0, "prova": 0, "posterior": 0} | {"desenvolvimento": 3} | {lado: 6 if lado == "desenvolvimento" else 3}
    guardados = {n for n in arquivos(tmp_path) if n.startswith("conteudo")}
    assert guardados == {f"conteudo/{C2}/votos.parquet", f"conteudo/{C2}/{periodo}votos.parquet"}
    anos = lambda pasta: set(pd.read_parquet(tmp_path / "conteudo" / C2 / f"{pasta}votos.parquet")["data"].dt.year)
    assert anos("") == {2024} and anos(periodo) == {ano}
    assert "PSB" in set(registro.recuperar_versao("votos", "100-9", C2, tmp_path)["partido"])


def test_todo_limite_de_lado_e_limite_de_periodo():
    inicios = [inicio for inicio, _, _ in registro.PERIODOS]
    assert {contratos.LACRE_INICIO, contratos.LACRE_FIM} <= set(inicios) and inicios == sorted(inicios)
    # os três primeiros estão gravados nas capturas de 2026 e não mudam nunca
    assert registro.PERIODOS[:3] == (("0001-01-01", "", ""), ("2025-01-01", "@prova", "2025-2026"), ("2027-01-01", "@posterior", "posterior"))


def test_o_primeiro_instante_de_um_periodo_e_dele_e_o_ultimo_do_anterior_nao():
    instantes = {"2024-12-31 23:59:59": "", "2025-01-01 00:00:00": "@prova", "2026-12-31 23:59:59": "@prova", "2027-01-01 00:00:00": "@posterior", "2027-12-31 23:59:59": "@posterior", "2028-01-01 00:00:00": "@2028"}
    tabela = pd.DataFrame({contratos.POR_NOME["votos"].lado_do_lacre: pd.to_datetime(list(instantes))})
    assert list(registro._sufixo_do_periodo("votos", tabela)) == list(instantes.values())


# --- livro escrito quando 2025-2026 era a prova -----------------------------


def registrar_como_antes(captura, instante, tabelas, pasta, conteudo=()):
    """Primeira captura do livro como o código de 28/12/2026 a escrevia: a prova era 2025-2026.

    Não usa nada de `registro` além de `impressoes`, que é a regra congelada. `conteudo` lista
    (subpasta, tabela, linhas) que a captura tenha guardado.
    """
    def lado(datas):
        return np.select([datas < "2025-01-01", datas >= "2027-01-01"], ["", "@posterior"], "@prova")

    linhas = []
    for nome, tabela in tabelas.items():
        sufixos = lado(tabela[contratos.POR_NOME[nome].lado_do_lacre])
        for sufixo in ("", "@prova", "@posterior"):
            parte = registro.impressoes({nome: tabela[sufixos == sufixo]})
            cruza = nome in ("proposicoes", "autores_de_proposicao", "temas_de_proposicao", "orgaos", "membros_de_orgao", "frentes", "membros_de_frente")
            linhas += [(nome, u + sufixo * cruza, i, n, "nova") for u, i, n in zip(parte["unidade"], parte["impressao"], parte["linhas"])]
    texto = "tabela;unidade;impressao;linhas;situacao\n" + "".join(";".join(map(str, linha)) + "\n" for linha in sorted(linhas))
    (pasta / "livro").mkdir(parents=True, exist_ok=True)
    (pasta / f"livro/{captura}.csv.gz").write_bytes(gzip.compress(texto.encode("utf-8"), mtime=0))
    ficha = {"captura": captura, "capturado_em": instante, "codigo_da_base": "antigo", "linhas_guardadas": {"desenvolvimento": 0, "posterior": 0}, "so_impressao_digital": ["prova"], "sha256_do_livro": hashlib.sha256(texto.encode("utf-8")).hexdigest()}
    (pasta / f"livro/{captura}.json").write_text(json.dumps(ficha), encoding="utf-8")
    for subpasta, nome, parte in conteudo:
        destino = pasta / "conteudo" / captura / subpasta
        destino.mkdir(parents=True, exist_ok=True)
        parte.to_parquet(destino / f"{nome}.parquet", index=False)


@pytest.mark.parametrize("preparar", [copiar, com_a_prova], ids=["2025", "2027"])
def test_livro_dos_lados_antigos_continua_e_nada_parece_novo(tabelas, tmp_path, preparar):
    tabelas = preparar(tabelas)
    registrar_como_antes(C1, T1, tabelas, tmp_path)
    antigo = arquivos(tmp_path)
    unidades = registro.estado(registro.ler_livro(tmp_path))["unidade"]
    assert unidades.str.endswith("@prova").sum() >= 3  # proposições, autores e temas de 2025
    r = registrar(C2, T2, tabelas, tmp_path)
    assert r["mudancas"] == {"nova": 0, "alterada": 0, "removida": 0} and r["codigo_mudou"]
    assert {n: c for n, c in arquivos(tmp_path).items() if n in antigo} == antigo  # o que estava escrito não muda
    # o modo estrito aceita as tabelas de hoje e guarda o instante em que cada uma foi vista
    estritas = registro.modo_estrito(tabelas, registro.ler_livro(tmp_path))
    assert all((estritas[nome]["publico_em"] >= registro.hora_de_brasilia(T1)).all() for nome in contratos.COM_DATA_PUBLICA)


def test_mudanca_em_2025_sobre_o_livro_antigo_conta_uma_vez_e_ganha_conteudo(tabelas, tmp_path):
    registrar_como_antes(C1, T1, tabelas, tmp_path)
    novas = com_retificacao(tabelas, "100-9")
    p = novas["proposicoes"]
    p.loc[p["id_proposicao"] == 200, "tipo"] = "XYZ"
    r = registrar(C2, T2, novas, tmp_path)
    livro = registro.ler_livro(tmp_path)
    da_captura = livro[livro["captura"] == C2]
    assert sorted(zip(da_captura["tabela"], da_captura["unidade"], da_captura["situacao"])) == [("proposicoes", "2@prova", "alterada"), ("votos", "100-9", "alterada")]
    assert r["linhas_guardadas"] == {"desenvolvimento": 4, "prova": 0, "posterior": 0}
    assert registro.recuperar_versao("proposicoes", "2@prova", C2, tmp_path)["tipo"].item() == "XYZ"
    with pytest.raises(registro.ErroDeRegistro, match="era período lacrado"):
        registro.recuperar_versao("votos", "100-9", C1, tmp_path)


def test_conteudo_de_2027_guardado_pelo_codigo_antigo_e_recuperado(tabelas, tmp_path):
    """O branch das capturas pode virar o ano com o código antigo: 2027 fica em `posterior/`, e é lá que se procura."""
    tabelas = com_a_prova(tabelas)
    votos = tabelas["votos"]
    p = tabelas["proposicoes"]
    p.loc[p["id_proposicao"] == 300, "publico_em"] = ts("2027-01-02 10:00:00")
    temas = tabelas["temas_de_proposicao"].assign(proposicao_publica_em=ts("2027-01-02 10:00:00"))
    tabelas["temas_de_proposicao"] = temas
    guardado = [("posterior", "votos", votos[votos["id_votacao"] == "100-9"]), ("posterior", "proposicoes", p[p["id_proposicao"] == 300]), ("posterior", "temas_de_proposicao", temas.drop(columns="proposicao_publica_em"))]
    registrar_como_antes(C1, T1, tabelas, tmp_path, guardado)
    assert registrar(C2, T2, tabelas, tmp_path)["mudancas"] == {"nova": 0, "alterada": 0, "removida": 0}
    assert len(registro.recuperar_versao("votos", "100-9", C2, tmp_path)) == 3
    assert registro.recuperar_versao("proposicoes", "3@posterior", C2, tmp_path)["id_proposicao"].item() == 300
    assert len(registro.recuperar_versao("temas_de_proposicao", "1@posterior", C2, tmp_path))  # a data que diz o período não é gravada: vale a pasta


def test_linha_lacrada_entre_as_de_desenvolvimento_e_recusada(tabelas, tmp_path):
    tabelas = com_a_prova(tabelas)
    dev, prova, posterior = canonico.separar(tabelas)
    with pytest.raises(registro.ErroDeRegistro, match="outro lado do lacre"):
        registro.registrar(C1, T1, tabelas, prova, posterior, tmp_path)
    with pytest.raises(registro.ErroDeRegistro, match="outro lado do lacre"):
        registro.registrar(C1, T1, dev, tabelas, posterior, tmp_path)
    with pytest.raises(registro.ErroDeRegistro, match="outro lado do lacre"):
        registro.registrar(C1, T1, dev, prova, prova, tmp_path)


# --- modo estrito -----------------------------------------------------------


def test_captura_unica_torna_todo_o_passado_invisivel(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    base = tempo.Base(registro.modo_estrito(tabelas, registro.ler_livro(tmp_path)))
    comum = tempo.Base(tabelas)
    visto = registro.hora_de_brasilia(T1)
    for nome in tempo.tabelas_da_visao():
        assert base.ate(nome, visto).empty, nome  # corte estrito: no próprio instante ainda não vale
        depois = visto + pd.Timedelta(seconds=1)
        assert len(base.ate(nome, depois)) == len(comum.ate(nome, depois)), nome
        if nome in contratos.NUCLEO:  # as tabelas datadas pela captura só ficam públicas no fim do dia dela
            assert len(base.ate(nome, depois)) > 0, nome
    for id_votacao in tabelas["votacoes"]["id_votacao"]:
        assert base.visao(id_votacao, "H2").tabela("votos").empty
        assert base.visao(id_votacao, "H2").em_exercicio().size == 0
        assert base.visao(id_votacao, "H2").registros_previos_da_votacao().empty
    assert not comum.visao("100-2", "H2").registros_previos_da_votacao().empty  # no modo comum existe


def test_modo_estrito_mostra_o_que_ja_tinha_e_esconde_o_que_nao_tinha(tabelas, tmp_path):
    registrar(C1, T1, sem_votacao(tabelas, "100-2"), tmp_path)
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    base = tempo.Base(registro.modo_estrito(com_retificacao(tabelas), registro.ler_livro(tmp_path)))
    votos_em = lambda instante: set(base.ate("votos", ts(instante))["id_votacao"])
    assert votos_em("2026-12-28 10:00:00") == set()
    # entre as capturas: 100-2 não tinha chegado, e a versão vigente de 100-1 também não
    assert votos_em("2026-12-29 00:00:00") == {"100-9"}
    assert votos_em("2026-12-29 10:00:01") == {"100-1", "100-2", "100-9"}


def test_modo_estrito_nunca_adianta_nem_altera_outra_coluna(tabelas, tmp_path):
    futuras = copiar(tabelas)
    e = futuras["eventos_de_mandato"]
    futuro = ts("2027-02-01 12:00:00")
    e.loc[e.index[-1], ["quando", "publico_em"]] = futuro  # evento com data posterior à captura
    originais = copiar(futuras)
    registrar(C1, T1, futuras, tmp_path)
    estritas = registro.modo_estrito(futuras, registro.ler_livro(tmp_path))
    for nome, antes in futuras.items():
        pd.testing.assert_frame_equal(antes, originais[nome])  # a entrada não é tocada
        if "publico_em" in antes:
            assert (estritas[nome]["publico_em"] >= antes["publico_em"]).all()
        relogios = list(registro.RELOGIOS)
        pd.testing.assert_frame_equal(estritas[nome].drop(columns=relogios, errors="ignore"), antes.drop(columns=relogios, errors="ignore"))
    assert estritas["eventos_de_mandato"]["publico_em"].iloc[-1] == futuro


def test_evento_novo_de_um_deputado_nao_esconde_os_antigos(tabelas, tmp_path):
    e = tabelas["eventos_de_mandato"]
    registrar(C1, T1, {**tabelas, "eventos_de_mandato": e[e["quando"] < ts("2024-09-01")]}, tmp_path)
    registrar(C2, T2, tabelas, tmp_path)
    estritas = registro.modo_estrito(tabelas, registro.ler_livro(tmp_path))["eventos_de_mandato"]
    do3 = estritas[estritas["id_deputado"] == 3].sort_values("quando")["publico_em"]
    b = registro.hora_de_brasilia
    assert list(do3) == [b(T1), b(T1), b(T2)]


def test_modo_estrito_recusa_tabela_que_nao_e_a_do_livro(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    registrar(C2, T2, com_retificacao(tabelas), tmp_path)
    livro = registro.ler_livro(tmp_path)
    with pytest.raises(registro.ErroDeRegistro, match="não conferem"):
        registro.modo_estrito(tabelas, livro)
    antiga = registro.modo_estrito(tabelas, livro, ate_captura=C1)
    assert (antiga["votos"]["publico_em"] == registro.hora_de_brasilia(T1)).all()


def test_modo_estrito_aceita_so_o_lado_de_desenvolvimento(tabelas, tmp_path):
    registrar(C1, T1, tabelas, tmp_path)
    dev, _, _ = canonico.separar(tabelas)
    assert not tempo.Base(registro.modo_estrito(dev, registro.ler_livro(tmp_path)))._tabelas["votos"].empty


def test_impressao_e_igual_em_outro_processo(tabelas, tmp_path):
    canonico.gravar(tabelas, tmp_path)
    codigo = "import sys, pandas as pd; from lab import registro as r; print(''.join(r.impressoes({n: pd.read_parquet(f'{sys.argv[1]}/{n}.parquet') for n in r.UNIDADES})['impressao']))"
    saida = subprocess.run([sys.executable, "-c", codigo, str(tmp_path)], capture_output=True, text=True, check=True, env={"PYTHONHASHSEED": "123", "PYTHONPATH": "."})
    assert saida.stdout.strip() == "".join(registro.impressoes(tabelas)["impressao"])


def test_livro_vazio(tmp_path):
    livro = registro.ler_livro(tmp_path)
    assert livro.empty and livro.attrs["capturas"] == [] and registro.estado(livro).empty
    assert registro.impressoes({}).empty and livro["linhas"].dtype == np.int64


def test_retrato_do_dia_nao_vai_para_o_conteudo_gravado(tabelas, tmp_path):
    """Uma proposição antiga que muda não leva ao repositório o andamento de hoje."""
    registrar(C1, T1, tabelas, tmp_path)
    contrato = contratos.POR_NOME["proposicoes"]
    retrato = [c.nome for c in contrato.colunas if c.uso == "auditoria"]
    assert {"ultimo_despacho", "situacao_na_captura", "ementa"} <= set(retrato)
    mudadas = dict(tabelas)
    prop = tabelas["proposicoes"].copy()
    antiga = prop.index[prop["publico_em"] < ts(contratos.LACRE_INICIO)][0]
    prop.loc[antiga, "tipo"] = "XYZ"
    for coluna in ("ultimo_despacho", "situacao_na_captura", "ementa"):
        prop[coluna] = prop[coluna].astype(object)
        prop.loc[antiga, coluna] = "ANDAMENTO DE 2026"
    mudadas["proposicoes"] = prop
    registrar(C2, T2, mudadas, tmp_path)
    guardado = pd.read_parquet(tmp_path / "conteudo" / C2 / "proposicoes.parquet")
    assert len(guardado) and not set(retrato) & set(guardado.columns)
    assert not guardado.astype(str).apply(lambda c: c.str.contains("ANDAMENTO DE 2026")).any().any()
    unidade = str(int(prop.loc[antiga, "id_proposicao"]) // 100)
    assert len(registro.recuperar_versao("proposicoes", unidade, C2, tmp_path))
