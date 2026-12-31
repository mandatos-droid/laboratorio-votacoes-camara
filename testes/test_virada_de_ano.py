"""Virada de ano: anos e legislaturas da captura, prova (2027), lado posterior (2028), arquivo que ainda não existe.

Tem também os venenos da revisão da troca dos períodos: captura de 2027 em que linhas de anos anteriores
já sabem o que houve em 2027. O que era defeito do código não muda mais nada; o que é retrato da fonte
muda, e por isso o laboratório recusa a captura.

Tudo sem rede: a base sintética do projeto é servida como se fosse a Câmara e
cada captura simulada acontece no dia do seu nome.
"""
import json

import pandas as pd
import pytest
import test_legislativo as tl
from conftest import FEVEREIRO, JANEIRO, JANEIRO_DE_2028, _votacao, _voto, arquivos_do_ano, virar
from test_incremental import CADASTRO, LEGISLATURAS, _segunda_fonte_vazia
from test_segunda_fonte import SESSAO_VAZIA, pagina_do_painel, pagina_do_portal

from lab import __main__ as principal
from lab import canonico, coleta, contratos, fontes, incremental, lacre, legislativo, placar_das_regras, registro, tempo
from lab import relatorio as documentos
from lab import segunda_fonte as sf

REFERENCIA, FEVEREIRO_DE_2031 = "2026-12-28", "2031-02-03"
RELATORIO_DA_BASE = documentos.relatorio_da_base  # a fixture `projeto` troca o do módulo


# --- anos e legislaturas ----------------------------------------------------


def test_captura_de_referencia_nao_muda_nada():
    antes = (fontes.ANO_FINAL, fontes.LEGISLATURAS, principal.todos_os_arquivos())
    fontes.definir_captura(REFERENCIA)
    assert (fontes.ANO_FINAL, fontes.LEGISLATURAS, principal.todos_os_arquivos()) == antes
    assert antes[:2] == (2026, (56, 57))
    assert not any(fontes.pode_faltar(nome) for nome, _ in antes[2])


@pytest.mark.parametrize("captura, ano, legislaturas", [
    ("2026-12-31", 2026, (56, 57)), ("2027-01-01", 2027, (56, 57)), ("2027-01-31", 2027, (56, 57)),
    ("2027-02-01", 2027, (56, 57, 58)), ("2027-03-01", 2027, (56, 57, 58)), ("2031-02-01b", 2031, (56, 57, 58, 59)),
])  # fmt: skip
def test_ano_final_e_legislaturas_saem_da_captura(captura, ano, legislaturas):
    fontes.definir_captura(captura)
    assert (fontes.ANO_FINAL, fontes.LEGISLATURAS) == (ano, legislaturas)
    nomes = {nome for nome, _ in principal.todos_os_arquivos()}
    assert f"votacoes-{ano}.csv" in nomes and f"proposicoes-{ano}.csv" in nomes and f"votacoes-{ano + 1}.csv" not in nomes
    assert {n for n in nomes if n.startswith("orgaosDeputados")} == {f"orgaosDeputados-L{leg}.csv" for leg in legislaturas}


def test_legislatura_do_dia():
    esperado = {"2019-01-15": 56, "2023-01-31": 56, "2023-02-01": 57, "2027-01-31": 57, "2027-02-01": 58, "2031-01-31": 58}
    assert {d: fontes.legislatura_do_dia(d) for d in esperado} == esperado
    assert {d: sf.legislatura_do_dia(d) for d in esperado} == esperado
    assert [fontes.inicio_da_legislatura(leg) for leg in (56, 57, 58)] == ["2019-02-01", "2023-02-01", "2027-02-01"]


def test_so_o_ano_e_a_legislatura_novos_podem_faltar():
    fontes.definir_captura(FEVEREIRO)
    assert fontes.pode_faltar("votacoes-2027.csv") and fontes.pode_faltar("orgaosDeputados-L58.csv")
    for nome in ("votacoes-2026.csv", "orgaosDeputados-L57.csv", "deputados.csv"):
        assert not fontes.pode_faltar(nome), nome
    fontes.definir_captura("2028-01-02")
    assert not fontes.pode_faltar("votacoes-2027.csv")


def _sem_rede(*_, **__):
    raise AssertionError("tentou a rede")


def test_estado_de_outra_captura_e_recusado(tmp_path, monkeypatch):
    with pytest.raises(RuntimeError, match="definir_captura"):
        lacre.tabelas_para_auditoria_estrutural(tmp_path / JANEIRO)
    # sem a conferência, a captura seguiria para o download: aqui ele falha na hora, em vez de esperar a rede
    monkeypatch.setattr(coleta, "baixar", _sem_rede)
    with pytest.raises(RuntimeError, match="definir_captura"):
        incremental.capturar(JANEIRO, lambda _: [], tmp_path, tmp_path, tmp_path, segunda=_sem_rede, tamanho=_sem_rede, baixar=_sem_rede, catalogo=[("deputados.csv", "https://exemplo/deputados.csv")])


def test_construcao_recusa_o_estado_de_outra_captura(bruto_2027):
    base = canonico.construir(bruto_2027)
    entradas = (lambda: canonico.construir(bruto_2027, incluir_posterior=True), lambda: canonico.construir(bruto_2027, incluir_prova=True), lambda: legislativo.construir(bruto_2027, base))
    fontes.definir_captura(REFERENCIA)  # sem a conferência, as votações de 2027 sumiriam em silêncio
    for entrada in entradas:
        with pytest.raises(RuntimeError, match="definir_captura"):
            entrada()
    with pytest.raises(ValueError, match="AAAA-MM-DD"):
        canonico.construir(bruto_2027.parent)


def test_download_distingue_arquivo_que_nao_existe(tmp_path, monkeypatch):
    def nao_existe(url, aceitar=None):
        raise coleta.urllib.error.HTTPError(url, 404, "Not Found", None, None)

    monkeypatch.setattr(coleta, "_abrir", nao_existe)
    with pytest.raises(coleta.ArquivoAusente):
        coleta.baixar("https://exemplo/x.csv", tmp_path / "x.csv")
    fontes.definir_captura(JANEIRO)
    itens = [("votacoes-2027.csv", "https://exemplo/votacoes-2027.csv")]
    arquivos = coleta.coletar_arquivos(tmp_path, itens=itens)
    assert arquivos == {} and set(coleta.ausentes(itens, arquivos)) == {"votacoes-2027.csv"}
    with pytest.raises(coleta.ArquivoAusente):
        coleta.coletar_arquivos(tmp_path, itens=[("votacoes-2026.csv", "https://exemplo/votacoes-2026.csv")])


# --- três lados -------------------------------------------------------------


def _ids(tabelas) -> set:
    return set(tabelas["votacoes"]["id_votacao"])


DO_DESENVOLVIMENTO = {"100-1", "100-2", "100-4", "100-5", "100-9"}


def _anotar_abertos(monkeypatch) -> list[str]:
    abertos, ler = [], canonico.ler_csv
    monkeypatch.setattr(canonico, "ler_csv", lambda caminho, colunas=None: abertos.append(caminho.name) or ler(caminho, colunas))
    return abertos


def test_construcao_padrao_nao_abre_arquivo_de_2027_em_diante(bruto_2028, monkeypatch):
    _legislatura_58(bruto_2028)
    abertos = _anotar_abertos(monkeypatch)
    anos = lambda: {n.rsplit("-", 1)[1][:4] for n in abertos if n[-8:-4].isdigit()}
    lados = lambda tabelas: {lado for c in contratos.TABELAS for lado in canonico.lado_de(tabelas[c.nome][c.lado_do_lacre])}
    tabelas = canonico.construir(bruto_2028)
    assert anos() == {"2024", "2025"} and "orgaosDeputados-L57.csv" in abertos and "orgaosDeputados-L58.csv" not in abertos
    assert lados(tabelas) == {"desenvolvimento"} and _ids(tabelas) == DO_DESENVOLVIMENTO

    abertos.clear()
    com_posterior = canonico.construir(bruto_2028, incluir_posterior=True)
    assert anos() == {"2024", "2025", "2028"} and "orgaosDeputados-L58.csv" not in abertos
    assert _ids(com_posterior) == DO_DESENVOLVIMENTO | {"200-8"} and lados(com_posterior) == {"desenvolvimento", "posterior"}

    abertos.clear()
    com_prova = canonico.construir(bruto_2028, incluir_prova=True)
    assert anos() == {"2024", "2025", "2027"} and "orgaosDeputados-L58.csv" in abertos
    assert _ids(com_prova) == DO_DESENVOLVIMENTO | {"200-7"} and lados(com_prova) == {"desenvolvimento", "prova"}


@pytest.mark.parametrize("pedido, legislaturas", [({}, [56, 57]), ({"incluir_prova": True}, [56, 57, 58]), ({"incluir_posterior": True}, [56, 57])])
def test_frentes_da_58_nem_sao_montadas_para_o_desenvolvimento(bruto_2028, monkeypatch, pedido, legislaturas):
    # a data delas já as deixaria fora; a primeira barreira é não ler a linha (D-061)
    pedidas, montar = [], legislativo.construir_frentes
    monkeypatch.setattr(legislativo, "construir_frentes", lambda bruto, captura, legs: pedidas.append(legs) or montar(bruto, captura, legs))
    canonico.construir(bruto_2028, **pedido)
    assert pedidas == [legislaturas]


def _iguais(antes: dict, depois: dict) -> None:
    """Tabela a tabela, com as colunas de auditoria. A de temas vale pela data da captura e compara sem ela."""
    for contrato in contratos.TABELAS:
        fora = ["publico_em"] if contrato.nome == "temas_de_proposicao" else []
        pd.testing.assert_frame_equal(antes[contrato.nome].drop(columns=fora), depois[contrato.nome].drop(columns=fora), obj=contrato.nome)


def test_desenvolvimento_e_o_mesmo_com_2027_e_a_legislatura_58_envenenados(bruto):
    """Nada do ano nem da legislatura novos é aberto: os arquivos são lixo e nem assim algo muda ou falha."""
    antes = canonico.construir(bruto)
    for ano in (2027, 2028):
        arquivos_do_ano(bruto, ano)
    _legislatura_58(bruto)  # nos arquivos únicos, as linhas da 58ª ficam legíveis e com data de 2024
    veneno = [*bruto.glob("*-2027.csv"), *bruto.glob("*-2028.csv"), bruto / "orgaosDeputados-L58.csv"]
    assert len(veneno) == 21
    for arquivo in veneno:
        arquivo.write_bytes(b"\xff\xfe lixo")
    (bruto / sf.ARQUIVO).write_text('{"data": "2027-01-04" ESTRAGADA\n', encoding="utf-8")
    pasta = virar(bruto, JANEIRO_DE_2028)
    _iguais(antes, canonico.construir(pasta))
    with pytest.raises((UnicodeDecodeError, ValueError)):  # o veneno é de verdade: quem pede a prova tropeça nele
        canonico.construir(pasta, incluir_prova=True)


def test_ano_novo_nao_altera_lado_anterior(bruto):
    iguais = lambda a, b: pd.testing.assert_frame_equal(registro.impressoes(a), registro.impressoes(b))
    dev, prova, posterior = lacre.tabelas_para_auditoria_estrutural(bruto)
    assert _ids(dev) == DO_DESENVOLVIMENTO and all(t.empty for t in (*prova.values(), *posterior.values()))
    arquivos_do_ano(bruto, 2027)
    em_2027 = lacre.tabelas_para_auditoria_estrutural(pasta := virar(bruto, JANEIRO))
    iguais(dev, em_2027[0])
    assert _ids(em_2027[1]) == {"200-7"} and set(em_2027[1]["proposicoes"]["id_proposicao"]) == {400} and _ids(em_2027[2]) == set()
    arquivos_do_ano(pasta, 2028)
    em_2028 = lacre.tabelas_para_auditoria_estrutural(virar(pasta, JANEIRO_DE_2028))
    iguais(dev, em_2028[0])
    iguais(em_2027[1], em_2028[1])
    assert _ids(em_2028[2]) == {"200-8"} and set(em_2028[2]["proposicoes"]["id_proposicao"]) == {500}
    # o objeto votado em 2027 e em 2028 é uma MPV de 2025: a construção completa sabe a data dela
    for lado in (1, 2):
        assert em_2028[lado]["objetos_possiveis"]["conhecido_em"].item() == pd.Timestamp("2025-01-10 10:00:00")


def test_a_prova_nao_le_2028(bruto_2028, monkeypatch):
    _legislatura_58(bruto_2028)
    da_auditoria = lacre.tabelas_para_auditoria_estrutural(bruto_2028)[1]
    abertos = _anotar_abertos(monkeypatch)
    dev, prova, posterior = canonico.separar(canonico.construir(bruto_2028, incluir_prova=True))
    assert "votacoes-2027.csv" in abertos and not [n for n in abertos if "2028" in n]
    assert _ids(prova) == {"200-7"} and all(t.empty for t in posterior.values())
    pd.testing.assert_frame_equal(registro.impressoes(lacre._sem_repetir(prova, (dev,))), registro.impressoes(da_auditoria))


def test_abrir_prova_recusa_sempre_e_nao_le_nada(bruto_2027, monkeypatch):
    def ler(*_, **__):
        raise AssertionError("leu a prova")

    # nem com um registro de abertura que as conferências antigas aceitariam
    monkeypatch.setattr(lacre, "commit_congelado", lambda *_: "0" * 40)
    monkeypatch.setattr(lacre, "conferir_marca", lambda *_: None)
    for nome in ("construir", "ler_csv", "ler_anual"):
        monkeypatch.setattr(canonico, nome, ler)
    with pytest.raises(lacre.ProvaLacrada, match="segunda prova .*ainda não tem programa de abertura.*julho de 2027"):
        lacre.abrir_prova(bruto_2027)


def test_os_limites_dos_lados_valem_nas_duas_regras():
    instantes = {"2024-12-31T23:59:59": "desenvolvimento", "2026-12-31T23:59:59": "desenvolvimento", "2027-01-01T00:00:00": "prova", "2027-12-31T23:59:59": "prova", "2028-01-01T00:00:00": "posterior"}
    textos = pd.Series(list(instantes))
    assert list(canonico.lado_de(textos)) == list(canonico.lado_de(pd.to_datetime(textos))) == list(instantes.values())
    assert list(canonico.lado_de(textos.str[:10])) == [contratos.lado(d[:10]) for d in instantes] == list(instantes.values())
    assert contratos.PRIMEIRA_PROVA == ("2025-01-01", "2026-12-31")


def test_o_que_ja_esta_em_lado_anterior_nao_se_repete_no_seguinte(bruto):
    # pedido de coautoria de 2027 em projeto de 2024: só quem lê 2027 o enxerga, e adia o coautor para lá
    pedido = lambda id_, principal, ano: tl._prop(id_, f"{ano}-01-04T09:00:00", tipo="REQ", ano=str(ano), ementa="Requer coautoria.", principal=principal, status=f"{ano}-01-04T12:00:00")
    arquivos_do_ano(bruto, 2027)
    arquivos_do_ano(bruto, 2028)
    tl._csv(bruto / "proposicoes-2027.csv", [pedido(401, 100, 2027), tl._prop(400, "2027-01-04T09:00:00", ano="2027")])
    tl._csv(bruto / "proposicoesAutores-2027.csv", [tl._autor(400, 1, 1), tl._autor(400, 2, 2)])
    # e o mesmo em projeto de 2027: a prova não pode perder a assinatura por causa de dado de 2028
    tl._csv(bruto / "proposicoes-2028.csv", [pedido(402, 400, 2028)])
    pasta = virar(bruto, JANEIRO_DE_2028)
    em = lambda tabelas, id_: int((tabelas["autores_de_proposicao"]["id_proposicao"] == id_).sum())
    _, so_prova, _ = canonico.separar(canonico.construir(pasta, incluir_prova=True))
    _, _, completa = canonico.separar(canonico.construir(pasta, incluir_prova=True, incluir_posterior=True))
    assert em(so_prova, 100) == 1 and em(completa, 400) == 1  # sem o cuidado, repetiria
    dev, prova, posterior = lacre.tabelas_para_auditoria_estrutural(pasta)
    assert [em(lado, 100) for lado in (dev, prova, posterior)] == [2, 0, 0]
    assert [em(lado, 400) for lado in (dev, prova, posterior)] == [0, 2, 0]
    for nome, tabela in canonico.juntar(dev, prova, posterior).items():
        assert not tabela.duplicated(list(contratos.POR_NOME[nome].chave)).any(), nome


def test_segunda_fonte_segue_os_tres_lados(tmp_path):
    fontes.definir_captura(JANEIRO_DE_2028)
    linhas = []
    for ano, evento in ((2026, 1), (2027, 2), (2028, 3)):
        pd.DataFrame([(evento, f"{ano}-01-04T09:00:00", "Sessão Deliberativa", None)], columns=["id", "dataHoraInicio", "descricaoTipo", "localCamara.nome"]).to_csv(tmp_path / f"eventos-{ano}.csv", sep=";", index=False)
        pd.DataFrame([(f"{ano}-01-04", "PLEN", evento)], columns=["data", "siglaOrgao", "idEvento"]).to_csv(tmp_path / f"votacoes-{ano}.csv", sep=";", index=False)
        linhas.append(json.dumps({"data": f"{ano}-01-04", "evento": evento}))
    arquivo = tmp_path / sf.ARQUIVO
    arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    for pedido, esperado in (({}, [1]), ({"incluir_prova": True}, [1, 2]), ({"incluir_posterior": True}, [1, 3]), ({"incluir_prova": True, "incluir_posterior": True}, [1, 2, 3])):
        assert sf.eventos_a_coletar(tmp_path, **pedido) == esperado
        assert [l["evento"] for l in sf.ler_jsonl(arquivo, **pedido)] == esperado


# --- legislatura 58 (prova) e 59 (posterior) --------------------------------


def _acrescentar(caminho, linhas) -> None:
    """Põe linhas no fim de um CSV; cria o arquivo se ele não existe."""
    antes = pd.read_csv(caminho, sep=";", dtype=str, encoding="utf-8-sig").to_dict("records") if caminho.exists() else []
    tl._csv(caminho, [*antes, *linhas])


def _acrescentar_historico(pasta, deputado, *eventos) -> None:
    with open(pasta / "deputados-historico.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"id": deputado, "historico": list(eventos)}, ensure_ascii=False) + "\n")


def _exercicio(quando, legislatura, partido="PT", descricao="Posse"):
    return {"dataHora": quando, "idLegislatura": legislatura, "situacao": "Exercício", "condicaoEleitoral": "Titular", "siglaPartido": partido, "siglaUf": "SP", "descricaoStatus": descricao}


def _membros_da_nova(pasta, leg=58) -> None:
    """Uma entrada só da legislatura nova datada de 2024, uma já conhecida com outro fim, e um órgão que só existe nela."""
    tl._csv(pasta / f"orgaosDeputados-L{leg}.csv", [
        tl._membro(1, "CCJC", 2, "2024-02-01"), tl._membro(1, "CCJC", 1, "2023-03-10", "2024-02-02"), tl._membro(1, "CCJC", 3, "2023-03-10", "2024-06-01"), tl._membro(leg + 19, "NOVO", 1, "2024-02-01"),
    ])  # fmt: skip


def _frente_da_nova(pasta, leg=58) -> None:
    _acrescentar(pasta / "frentes.csv", [{"id": str(leg + 41), "titulo": "Frente nova", "dataCriacao": "2024-02-01", "idLegislatura": str(leg), "situacao": "", "coordenador_id": "1"}])
    _acrescentar(pasta / "frentesDeputados.csv", [{"id": str(leg + 41), "deputado_.id": "1", "deputado_.titulo": "Membro"}])


def _autor_que_assume_nela(pasta, leg=58) -> None:
    ano = fontes.inicio_da_legislatura(leg)[:4]
    _acrescentar_historico(pasta, 9, _exercicio(f"{ano}-02-01T10:00", leg))
    # suplente que assume em janeiro, ainda na anterior: a data é que é do ano novo, e não a legislatura
    _acrescentar_historico(pasta, 8, _exercicio(f"{ano}-01-04T10:00", leg - 1))


def _sigla_que_nasce_nela(pasta, leg=58) -> None:
    _acrescentar_historico(pasta, 7, _exercicio(f"{fontes.inicio_da_legislatura(leg)}T10:00", leg, "Bloco Novo..."))


CAMINHOS_DA_NOVA = (_membros_da_nova, _frente_da_nova, _autor_que_assume_nela, _sigla_que_nasce_nela)


def _legislatura_58(pasta, leg=58) -> None:
    for caminho in CAMINHOS_DA_NOVA:
        caminho(pasta, leg)


def _assinaturas_sem_exercicio(pasta) -> None:
    """Desde a captura de referência: quem assina projeto de 2024 e está na frente de 2023 sem exercício registrado."""
    _acrescentar(pasta / "proposicoesAutores-2024.csv", [tl._autor(100, 3, 9), tl._autor(100, 4, 8)])
    _acrescentar(pasta / "frentesDeputados.csv", [{"id": "10", "deputado_.id": "8", "deputado_.titulo": "Membro"}])


TODOS_OS_CAMINHOS = pytest.mark.parametrize("caminho", [*CAMINHOS_DA_NOVA, _legislatura_58], ids=lambda c: c.__name__.strip("_"))


@TODOS_OS_CAMINHOS
def test_legislatura_58_nao_altera_o_desenvolvimento(bruto, caminho):
    _assinaturas_sem_exercicio(bruto)
    antes = lacre.tabelas_para_auditoria_estrutural(bruto)[0]
    assert {8, 9} <= set(antes["autores_de_proposicao"]["id_deputado"]) and 8 in set(antes["membros_de_frente"]["id_deputado"])
    arquivos_do_ano(bruto, 2027)
    caminho(bruto)
    depois = lacre.tabelas_para_auditoria_estrutural(virar(bruto, FEVEREIRO))[0]
    _iguais(antes, depois)
    visoes = [tempo.Base(t).visao("100-1", "H1") for t in (antes, depois)]
    for nome in ("membros_de_orgao", "frentes", "membros_de_frente", "autores_de_proposicao", "orientacao_por_partido"):
        pd.testing.assert_frame_equal(*(v.tabela(nome) for v in visoes), obj=nome)


@TODOS_OS_CAMINHOS
def test_legislatura_59_nao_altera_desenvolvimento_nem_prova(bruto, caminho):
    """A 59ª, de 2031, está para a prova como a 58ª está para o desenvolvimento."""
    arquivos_do_ano(bruto, 2027)
    _membros_da_nova(bruto)  # a prova já tem o que a 58ª trouxe
    _acrescentar(bruto / "proposicoesAutores-2027.csv", [tl._autor(400, 2, 8), tl._autor(400, 3, 9)])  # assinam em 2027 sem exercício registrado
    antes = lacre.tabelas_para_auditoria_estrutural(pasta := virar(bruto, FEVEREIRO))
    assert {8, 9} <= set(antes[1]["autores_de_proposicao"]["id_deputado"]) and len(antes[1]["membros_de_orgao"])
    caminho(pasta, 59)
    depois = lacre.tabelas_para_auditoria_estrutural(virar(pasta, FEVEREIRO_DE_2031))
    _iguais(antes[0], depois[0])
    _iguais(antes[1], depois[1])


def test_o_que_a_legislatura_58_trouxe_so_e_publico_a_partir_dela(bruto):
    _legislatura_58(bruto)
    _, prova, posterior = lacre.tabelas_para_auditoria_estrutural(virar(bruto, FEVEREIRO))
    assert all(t.empty for t in posterior.values())  # a legislatura 58 é toda do lado da prova
    inicio = pd.Timestamp("2027-02-01 23:59:59")
    membros = prova["membros_de_orgao"]
    # entra a linha nova e a saída que só o arquivo novo conta; o que já existia não se repete
    assert set(zip(membros["id_orgao"], membros["id_deputado"], membros["evento"])) == {(1, 2, "entrada"), (77, 1, "entrada"), (1, 1, "saida")}
    orgao = prova["orgaos"].set_index("id_orgao").loc[77]
    assert set(membros["publico_em"]) == {inicio} and orgao["publico_em"] == inicio
    assert membros.loc[membros["id_deputado"] == 2, "inicio"].item() == pd.Timestamp("2024-02-01")  # a data da fonte continua lá
    for nome in ("frentes", "membros_de_frente"):
        assert list(prova[nome]["id_frente"]) == [99] and (prova[nome]["publico_em"] == inicio).all(), nome


def test_registro_de_inicio_da_58_datado_de_janeiro_fica_fora(bruto):
    _acrescentar_historico(bruto, 5, _exercicio("2027-01-15T00:00", 58, descricao="Nome no início da legislatura / Partido no início da legislatura"), _exercicio("2027-01-20T00:00", 58, descricao="Alteração de partido"), _exercicio("2027-02-01T00:00", 58, descricao="Partido no início da legislatura"))
    fontes.definir_captura(FEVEREIRO)
    arquivo = bruto / "deputados-historico.jsonl"
    with pytest.warns(UserWarning, match="1 evento"):
        eventos = canonico.construir_eventos_de_mandato(arquivo, incluir_prova=True)
    assert list(eventos.loc[eventos["id_deputado"] == 5, "quando"]) == [pd.Timestamp("2027-01-20"), pd.Timestamp("2027-02-01")]
    assert 5 not in set(canonico.construir_eventos_de_mandato(arquivo)["id_deputado"])


def test_falta_de_membros_da_57_e_erro_na_leitura(bruto):
    pasta = bruto.rename(bruto.parent / FEVEREIRO)
    fontes.definir_captura(FEVEREIRO)
    canonico.construir(pasta, incluir_prova=True)  # sem o arquivo da 58ª, segue
    (pasta / "orgaosDeputados-L57.csv").unlink()
    with pytest.raises(FileNotFoundError, match="L57"):
        canonico.construir(pasta)


# --- captura de 2027 com linha de ano anterior que já sabe o que houve em 2027 ---


MARCO = "2027-03-10"


def _orientacao(votacao, bancada, orientacao):
    return {"idVotacao": votacao, "siglaOrgao": "PLEN", "siglaBancada": bancada, "orientacao": orientacao}


def _objeto(votacao, proposicao, tipo, ano):
    return {"idVotacao": votacao, "proposicao_id": str(proposicao), "proposicao_siglaTipo": tipo, "proposicao_numero": "1", "proposicao_ano": str(ano), "proposicao_titulo": f"{tipo} 1/{ano}"}


@pytest.fixture()
def bruto_com_2026(bruto):
    """A base sintética com uma votação de 17/12/2026, um órgão sem data de criação e, em 2024, uma bancada que ninguém conhece."""
    votos = [_voto("600-1", f"2026-12-17T10:0{m}:00", voto, d, partido) for m, voto, d, partido in ((0, "Sim", 1, "PT"), (5, "Sim", 2, "MDB"), (6, "Não", 3, "PL"))]
    for conjunto, linhas in {
        "votacoes": [_votacao("600-1", "2026-12-17", "2026-12-17T10:30:00", evento="60")],
        "votacoesVotos": votos,
        "votacoesOrientacoes": [_orientacao("600-1", "PL", "Não")],
        "votacoesProposicoes": [_objeto("600-1", 600, "PL", 2026)],
        "votacoesObjetos": [_objeto("600-1", 600, "PL", 2026)],
        "eventos": [{"id": "60", "dataHoraInicio": "2026-12-17T09:55:00", "dataHoraFim": "2026-12-17T13:00:00", "descricaoTipo": "Sessão Deliberativa"}],
        "eventosPresencaDeputados": [{"idEvento": "60", "idDeputado": "1"}],
        "proposicoes": [tl._prop(600, "2026-06-01T10:00:00", ano="2026")],
        "proposicoesAutores": [tl._autor(600, 1, 1)],
        "proposicoesTemas": [tl._tema(600, 40)],
    }.items():
        tl._csv(bruto / f"{conjunto}-2026.csv", linhas)
    _acrescentar(bruto / "votacoesOrientacoes-2024.csv", [_orientacao("100-1", "NOVO27", "Sim")])
    _acrescentar(bruto / "orgaos.csv", [tl._orgao(2, "CESP", None, "2026-03-01T00:00:00")])
    return bruto


def _trocar(caminho, coluna, id_, valor) -> None:
    t = pd.read_csv(caminho, sep=";", dtype=str, encoding="utf-8-sig")
    alvo = t["id"] == id_ if "id" in t else t["uri"].str.endswith(f"/{id_}")
    assert alvo.sum() == 1
    t.loc[alvo, coluna] = valor
    tl._csv(caminho, t.to_dict("records"))


# Defeito do código: linha de 2027 que chegava às contas antes de sair, ou o arquivo de 2027 que não é aberto.


def _sigla_nova_em_votacao_de_2027(p):
    _acrescentar(p / "votacoes-2026.csv", [_votacao("999-1", "2027-01-04", "2027-01-04T10:30:00", evento="61")])
    _acrescentar(p / "votacoesVotos-2026.csv", [_voto("999-1", "2027-01-04T10:00:00", "Sim", 1, "NOVO27"), _voto("999-1", "2027-01-04T10:05:00", "Não", 2, "MDB")])


def _votos_identicos_em_votacao_de_2027(p):
    _acrescentar(p / "votacoes-2026.csv", [_votacao("599-1", "2027-01-04", "2027-01-04T10:30:00", evento="61")])  # id menor: ganharia o empate
    votos = pd.read_csv(p / "votacoesVotos-2026.csv", sep=";", dtype=str, encoding="utf-8-sig")
    _acrescentar(p / "votacoesVotos-2026.csv", votos.assign(idVotacao="599-1").to_dict("records"))


def _objeto_so_no_cadastro_de_2027(p):
    _acrescentar(p / "votacoesObjetos-2026.csv", [_objeto("600-1", 901, "RDF", 2027)])
    _acrescentar(p / "proposicoes-2027.csv", [tl._prop(901, "2027-01-10T10:00:00", tipo="RDF", ano="2027")])


DO_CODIGO = (_sigla_nova_em_votacao_de_2027, _votos_identicos_em_votacao_de_2027, _objeto_so_no_cadastro_de_2027)

# Retrato da fonte: a linha é de ano anterior, tem data de ano anterior, e o código não tem como saber que mudou em 2027.


def _membro_novo_em_frente(p):
    _acrescentar(p / "frentesDeputados.csv", [{"id": "10", "deputado_.id": "3", "deputado_.titulo": "Membro"}])


def _andamento_da_frente_em_2027(p):
    _trocar(p / "frentes.csv", "situacao", "10", "24/02/2023 - Recebidos REQ e adesões. 15/01/2027 - Nova adesão.")


def _coautor_novo(p):
    _acrescentar(p / "proposicoesAutores-2024.csv", [tl._autor(100, 3, 3, "PL")])


def _pedido_de_coautoria_com_andamento_em_2027(p):
    _acrescentar(p / "proposicoes-2026.csv", [tl._prop(601, "2026-11-01T10:00:00", tipo="REQ", ano="2026", ementa="Requer coautoria.", principal=100, status="2027-02-01T18:00:00")])


def _tipo_da_proposicao_trocado(p):
    _trocar(p / "proposicoes-2024.csv", "siglaTipo", "100", "PLP")


def _ementa_reescrita(p):
    _trocar(p / "proposicoes-2024.csv", "ementa", "100", "NOVA EMENTA: Texto aprovado em 2027.")


def _tema_novo(p):
    _acrescentar(p / "proposicoesTemas-2024.csv", [tl._tema(100, 77)])


def _orgao_reinstalado_em_2027(p):
    _trocar(p / "orgaos.csv", "dataInstalacao", "2", "2027-03-02T00:00:00")


def _fim_de_sessao_regravado(p):
    _trocar(p / "eventos-2026.csv", "dataHoraFim", "60", "2027-01-02T01:00:00")


def _registro_previo_regravado(p):
    _trocar(p / "votacoes-2026.csv", "ultimaApresentacaoProposicao_dataHoraRegistro", "600-1", "2027-01-05T10:00:00")


def _objeto_de_2026_so_no_cadastro_de_2027(p):
    """Difere do outro pelo ano: numerado em 2026, não dá para distinguir de uma falta qualquer no cadastro."""
    _acrescentar(p / "votacoesObjetos-2026.csv", [_objeto("600-1", 902, "RDF", 2026)])
    _acrescentar(p / "proposicoes-2027.csv", [tl._prop(902, "2027-01-10T10:00:00", tipo="RDF", ano="2026")])


DA_FONTE = (
    _membro_novo_em_frente, _andamento_da_frente_em_2027, _coautor_novo, _pedido_de_coautoria_com_andamento_em_2027, _tipo_da_proposicao_trocado, _ementa_reescrita,
    _tema_novo, _orgao_reinstalado_em_2027, _fim_de_sessao_regravado, _registro_previo_regravado, _objeto_de_2026_so_no_cadastro_de_2027,
)  # fmt: skip


def _nome(veneno) -> str:
    return veneno.__name__.strip("_")


@pytest.mark.parametrize("veneno", DO_CODIGO, ids=_nome)
def test_linha_de_2027_em_arquivo_de_2026_nao_altera_linha_do_desenvolvimento(bruto_com_2026, veneno):
    antes = canonico.construir(bruto_com_2026)
    nova = antes["orientacoes"].set_index("bancada_bruta")["tipo_bancada"]
    assert nova["NOVO27"] == "desconhecida" and antes["resultados"].set_index("id_votacao").loc["600-1", "elegivel"]
    arquivos_do_ano(bruto_com_2026, 2027)
    veneno(bruto_com_2026)
    _iguais(antes, canonico.construir(virar(bruto_com_2026, MARCO)))


@pytest.mark.parametrize("veneno", DA_FONTE, ids=_nome)
def test_o_retrato_de_2027_altera_o_desenvolvimento_e_por_isso_a_captura_e_recusada(bruto_com_2026, tmp_path, veneno):
    antes = canonico.construir(bruto_com_2026)
    arquivos_do_ano(bruto_com_2026, 2027)
    veneno(bruto_com_2026)
    depois = lacre.exigir_desenvolvimento(canonico.construir(virar(bruto_com_2026, MARCO)))  # a trava das datas não vê
    with pytest.raises(AssertionError):
        _iguais(antes, depois)
    canonico.gravar(depois, tmp_path / MARCO / "desenvolvimento")
    with pytest.raises(lacre.ProvaLacrada, match=f"captura {MARCO}"):
        placar_das_regras.tabelas_de_desenvolvimento(MARCO, tmp_path)


def test_a_prova_guarda_objeto_do_proprio_ano_que_falta_no_cadastro(bruto_2027):
    """A regra do ano só tira o que é posterior à votação: votação de 2027 sobre objeto de 2027 sem cadastro continua com ele."""
    _acrescentar(bruto_2027 / "votacoesObjetos-2027.csv", [_objeto("200-7", 903, "RDF", 2027), _objeto("200-7", 904, "RDF", 2028)])
    prova = lacre.tabelas_para_auditoria_estrutural(bruto_2027)[1]
    assert set(prova["objetos_possiveis"]["id_objeto"]) == {200, 903}


def test_voto_de_2027_sem_a_votacao_nos_arquivos_lidos_sai_na_leitura(bruto):
    """Sem isso, o nome dele entraria no cadastro com que a segunda fonte acha o id de cada deputado."""
    _acrescentar(bruto / "votacoes-2025.csv", [_votacao("995-1", "2027-01-04", "2027-01-04T10:30:00")])  # a votação dada em 2027 decide pelo voto, sem olhar a hora dele
    _acrescentar(bruto / "votacoesVotos-2025.csv", [{**_voto("995-1", "", "Sim", 6, "PT"), "dataHoraVoto": None}])
    _acrescentar(bruto / "votacoesVotos-2025.csv", [_voto("998-1", "2027-01-04T10:00:00", "Sim", 9, "PT"), _voto("997-1", "2025-05-04T10:00:00", "Sim", 8, "PT"), {**_voto("996-1", "", "Sim", 7, "PT"), "dataHoraVoto": None}])
    votacoes, votos = canonico.ler_anual(bruto, "votacoes"), canonico.ler_anual(bruto, "votacoesVotos")
    ficam = lambda lados: {"998-1", "997-1", "996-1", "995-1"} & set(canonico._so_dos_lados(votacoes, votos, lados)[1]["idVotacao"])
    assert ficam(["desenvolvimento"]) == {"997-1", "996-1"} and ficam(["desenvolvimento", "prova"]) == {"998-1", "997-1", "996-1", "995-1"}


def test_sigla_que_so_o_historico_de_mandato_traz_e_de_partido(bruto):
    """Ninguém votou pela sigla, e a bancada orientou: é o histórico que diz que ela é partido."""
    _acrescentar(bruto / "votacoesOrientacoes-2024.csv", [_orientacao("100-1", "PSOL", "Não")])
    tipo = lambda: canonico.construir(bruto)["orientacoes"].set_index("bancada_bruta")["tipo_bancada"]["PSOL"]
    assert tipo() == "desconhecida"
    _acrescentar_historico(bruto, 6, _exercicio("2023-02-01T12:00", 57, "PSOL"))
    assert tipo() == "partido"


# --- captura inteira --------------------------------------------------------


class Camara:
    """Serve os arquivos de uma pasta com as URLs verdadeiras; o que não está nela responde 404."""

    def __init__(self, bruto):
        (bruto / "deputados.csv").write_text(CADASTRO)
        (bruto / "legislaturas.csv").write_text(LEGISLATURAS)
        self.pasta, self.projeto, self.dia = bruto, bruto / "projeto", None
        self.historico = {(r := json.loads(l))["id"]: r["historico"] for l in (bruto / "deputados-historico.jsonl").read_text(encoding="utf-8").splitlines()}

    def _conteudo(self, url):
        if url.endswith("/historico"):
            return json.dumps({"dados": self.historico[int(url.split("/")[-2])]}).encode()
        arquivo = self.pasta / url.rsplit("/", 1)[1]
        return arquivo.read_bytes() if arquivo.exists() else None

    def tamanho(self, url):
        dados = self._conteudo(url)
        return -1 if dados is None else len(dados)

    def baixar(self, url, destino, aceitar=None):
        dados = self._conteudo(url)
        if dados is None:
            raise coleta.ArquivoAusente(url)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
        return {"url": url, "capturado_em": f"{self.dia}T13:00:00Z", "bytes": len(dados), "sha256": coleta.sha256_do_arquivo(destino)}

    def capturar(self, dia):
        self.dia = dia
        fontes.definir_captura(dia)
        catalogo = [(n, u) for n, u in principal.todos_os_arquivos() if (self.pasta / n).exists() or fontes.pode_faltar(n)]
        return incremental.capturar(dia, lambda _: sorted(self.historico), self.projeto / "bruto", self.projeto / "manifestos", self.projeto / "registro", segunda=_segunda_fonte_vazia, tamanho=self.tamanho, baixar=self.baixar, catalogo=catalogo)

    def manifesto(self, dia):
        return json.loads((self.projeto / f"manifestos/captura-{dia}.json").read_text(encoding="utf-8"))

    def guardados(self, dia):
        raiz = self.projeto / "registro/conteudo" / dia
        return {str(c.relative_to(raiz)) for c in raiz.rglob("*.parquet")}


@pytest.fixture()
def camara(bruto, monkeypatch):
    c = Camara(bruto)
    monkeypatch.setattr(coleta, "agora_utc", lambda: f"{c.dia}T13:01:00Z")
    return c


def test_votacao_de_2027_entra_no_livro_com_o_conteudo(camara):
    camara.capturar(REFERENCIA)
    arquivos_do_ano(camara.pasta, 2027)
    votos = camara.pasta / "votacoesVotos-2025.csv"
    votos.write_text(votos.read_text(encoding="utf-8-sig").replace("PSDB", "PSB"), encoding="utf-8-sig")
    r = camara.capturar(JANEIRO)

    assert r["mudancas_por_tabela"]["votos"] == {"nova": 1, "alterada": 1, "removida": 0}
    assert r["mudancas_por_tabela"]["votacoes"] == {"nova": 1, "alterada": 0, "removida": 0}
    assert r["so_impressao_digital"] == [] and r["linhas_guardadas"]["desenvolvimento"] == 3 and r["linhas_guardadas"]["prova"] > 0 and r["linhas_guardadas"]["posterior"] == 0
    pasta = camara.projeto / "registro"
    guardados = camara.guardados(JANEIRO)
    # a pasta é a do período, com o nome que ele tem no livro: 2027 é `posterior/` desde antes de ser a prova
    assert {"2025-2026/votos.parquet", "posterior/votos.parquet", "posterior/votacoes.parquet", "posterior/proposicoes.parquet"} <= guardados
    assert {n.split("/")[0] for n in guardados} == {"2025-2026", "posterior"}
    lidos = lambda periodo: set(pd.read_parquet(pasta / "conteudo" / JANEIRO / periodo / "votos.parquet")["id_votacao"])
    assert lidos("posterior") == {"200-7"} and lidos("2025-2026") == {"100-9"}
    livro = registro.ler_livro(pasta)
    da_captura = livro[livro["captura"] == JANEIRO]
    assert set(da_captura.loc[da_captura["tabela"] == "votos", "unidade"]) == {"200-7", "100-9"}
    assert "4@posterior" in set(da_captura.loc[da_captura["tabela"] == "proposicoes", "unidade"])

    assert len(registro.recuperar_versao("votos", "200-7", JANEIRO, pasta)) == 3
    assert set(registro.recuperar_versao("votos", "100-9", JANEIRO, pasta)["partido"]) == {"PT", "PSB", "PL"}
    assert registro.recuperar_versao("proposicoes", "4@posterior", JANEIRO, pasta)["id_proposicao"].item() == 400
    retrato = {c.nome for c in contratos.POR_NOME["proposicoes"].colunas if c.uso == "auditoria"}
    assert not retrato & set(registro.recuperar_versao("proposicoes", "4@posterior", JANEIRO, pasta).columns)  # D-060 vale na prova
    repetida = camara.capturar(JANEIRO)
    assert repetida["ja_registrada"] and repetida["unidades_que_diferem_do_livro"] == 0

    # e 2028 entra em período próprio, sem mexer no que 2027 já tinha
    arquivos_do_ano(camara.pasta, 2028)
    r = camara.capturar(JANEIRO_DE_2028)
    assert r["mudancas_por_tabela"]["votos"] == {"nova": 1, "alterada": 0, "removida": 0} and r["linhas_guardadas"]["prova"] == 0
    assert {n.split("/")[0] for n in camara.guardados(JANEIRO_DE_2028)} == {"2028"}
    assert registro.recuperar_versao("proposicoes", "5@2028", JANEIRO_DE_2028, pasta)["id_proposicao"].item() == 500


def test_modo_estrito_com_desenvolvimento_e_com_a_prova(camara):
    camara.capturar(REFERENCIA)
    arquivos_do_ano(camara.pasta, 2027)
    camara.capturar(JANEIRO)
    livro = registro.ler_livro(camara.projeto / "registro")
    dev, prova, _ = lacre.tabelas_para_auditoria_estrutural(camara.projeto / "bruto" / JANEIRO)
    visto = {c: registro.hora_de_brasilia(f"{c}T13:01:00Z") for c in (REFERENCIA, JANEIRO)}

    so_dev = registro.modo_estrito(dev, livro)
    assert (so_dev["votos"]["publico_em"] == visto[REFERENCIA]).all()
    estritas = registro.modo_estrito(canonico.juntar(dev, prova), livro)
    por_votacao = estritas["votos"].groupby("id_votacao")["publico_em"].first()
    assert por_votacao["100-1"] == visto[REFERENCIA] and por_votacao["200-7"] == visto[JANEIRO]
    # em 04/01/2027 o sistema já tinha o passado visto em 28/12/2026, e não os votos do próprio dia
    visao = tempo.Base(estritas).visao("200-7", "H2")
    assert set(visao.tabela("votos")["id_votacao"]) == {"100-1", "100-2", "100-9"}
    assert list(visao.em_exercicio()) == [1, 2, 3]


def test_evento_de_mandato_da_legislatura_58_entra(camara):
    camara.capturar(REFERENCIA)
    # a fonte já marca a posse, mas o cadastro ainda diz que o deputado 1 é só até a 57ª
    camara.historico[1].append({"dataHora": "2027-02-01T10:00", "idLegislatura": 58, "situacao": "Exercício", "condicaoEleitoral": "Titular", "siglaPartido": "PT", "siglaUf": "SP", "descricaoStatus": "Posse"})
    tl._csv(camara.pasta / "orgaosDeputados-L58.csv", [tl._membro(1, "CCJC", 1, "2027-02-02")])
    # registro que a fonte data de 2023, mas que só existe porque o deputado foi reeleito: fica fora
    da_58 = {"idLegislatura": 58, "situacao": None, "condicaoEleitoral": None, "siglaPartido": "PP", "siglaUf": "SP"}
    camara.historico[1] += [{**da_58, "dataHora": "2023-02-01T00:00", "descricaoStatus": "Nome no início da legislatura / Partido no início da legislatura"}, {**da_58, "dataHora": "2024-05-05T00:00", "descricaoStatus": "Outro"}]
    # troca de partido em janeiro, já contada na legislatura nova: fica
    camara.historico[1].append({**da_58, "dataHora": "2027-01-20T00:00", "descricaoStatus": "Alteração de partido"})
    with pytest.warns(UserWarning, match="legislatura nova"):
        r = camara.capturar(FEVEREIRO)
    assert r["mudancas_por_tabela"]["eventos_de_mandato"] == {"nova": 2, "alterada": 0, "removida": 0}
    evento = registro.recuperar_versao("eventos_de_mandato", "1|2027-02-01T10:00:00", FEVEREIRO, camara.projeto / "registro")
    assert evento["legislatura"].item() == 58
    assert "posterior/membros_de_orgao.parquet" in camara.guardados(FEVEREIRO)


def test_arquivo_que_ainda_nao_existe_nao_derruba_a_captura(camara):
    camara.capturar(REFERENCIA)
    r = camara.capturar(FEVEREIRO)
    assert not r["ja_registrada"] and r["mudancas_por_tabela"].keys() <= {"orgaos"}
    m = camara.manifesto(FEVEREIRO)
    assert {"votacoes-2027.csv", "proposicoes-2027.csv", "orgaosDeputados-L58.csv"} <= set(m["ausentes_na_fonte"])
    assert not set(m["ausentes_na_fonte"]) & set(m["arquivos"])
    assert "votacoes-2027.csv" not in {c.name for c in (camara.projeto / "bruto" / FEVEREIRO).iterdir()}
    # no dia seguinte os arquivos aparecem e entram
    arquivos_do_ano(camara.pasta, 2027)
    amanha = camara.capturar("2027-02-04")
    assert amanha["mudancas_por_tabela"]["votacoes"]["nova"] == 1
    assert set(camara.manifesto("2027-02-04")["ausentes_na_fonte"]) == {"orgaosDeputados-L58.csv"}
    # arquivo que já existia e some é erro, mesmo sendo do ano novo
    (camara.pasta / "votacoes-2027.csv").rename(camara.pasta / "guardado")
    catalogo = [("votacoes-2027.csv", fontes.url_anual("votacoes", 2027))]
    anterior = camara.manifesto("2027-02-04")
    plano = incremental.planejar("2027-02-05", [anterior], camara.projeto / "bruto", camara.tamanho, catalogo)
    with pytest.raises(coleta.ArquivoAusente):
        incremental.executar(plano, anterior, camara.projeto / "bruto", camara.baixar)


def test_arquivo_de_2027_so_com_cabecalho_e_lido(bruto_2027):
    for conjunto in fontes.ANUAIS + legislativo.CONJUNTOS_DE_PROPOSICAO:
        arquivo = bruto_2027 / f"{conjunto}-2027.csv"
        arquivo.write_text(arquivo.read_text(encoding="utf-8-sig").splitlines()[0] + "\n", encoding="utf-8-sig")
    dev, prova, posterior = lacre.tabelas_para_auditoria_estrutural(bruto_2027)
    assert posterior["votacoes"].empty and prova["votacoes"].empty and _ids(dev) == DO_DESENVOLVIMENTO


# --- linha de comando -------------------------------------------------------


@pytest.fixture()
def projeto(bruto, tmp_path, monkeypatch):
    """`python -m lab base` em um projeto vazio, com a coleta simulada. Devolve o que foi pedido à fonte."""
    destino = tmp_path / "projeto"
    (destino / "docs").mkdir(parents=True)
    (destino / "dados/bruto").mkdir(parents=True)
    monkeypatch.chdir(destino)

    class Projeto:
        pasta, pedidos, periodo = destino, [], None
        segunda = {"votacoes": 0, "paginas_com_erro": 0, "respostas_instaveis": 0, "paginas_refeitas": 0}

        def usar(self, captura):
            self.bruto = bruto.rename(destino / "dados/bruto" / captura)
            return self.bruto

        def manifesto(self, captura, **campos):
            pasta = destino / "manifestos"
            pasta.mkdir(exist_ok=True)
            (pasta / f"captura-{captura}.json").write_text(json.dumps({"captura": captura, "arquivos": {}, **campos}), encoding="utf-8")

    p = Projeto()
    meta = lambda arquivo: {"url": "teste", "capturado_em": "2026-12-28T12:00:00Z", "bytes": arquivo.stat().st_size, "sha256": coleta.sha256_do_arquivo(arquivo)}

    def coletar_arquivos(pasta, itens):
        p.pedidos, p.periodo = [nome for nome, _ in itens], (fontes.ANO_FINAL, fontes.LEGISLATURAS)
        return {nome: meta(pasta / nome) for nome in p.pedidos if (pasta / nome).exists()}

    monkeypatch.setattr(coleta, "coletar_arquivos", coletar_arquivos)
    monkeypatch.setattr(coleta, "coletar_historicos", lambda ids, arquivo: meta(arquivo))
    monkeypatch.setattr(coleta, "baixar", _sem_rede)
    monkeypatch.setattr(principal, "ids_de_deputados", lambda pasta: [1, 2, 3, 4])
    monkeypatch.setattr(sf, "eventos_a_coletar", lambda pasta, **_: [])
    monkeypatch.setattr(sf, "coletar", lambda pasta, eventos, **_: {**meta(pasta / sf.ARQUIVO), **p.segunda})
    for modulo, nomes in ((principal.graficos, ("cobertura_da_orientacao", "composicao_dos_votos", "concordancia_com_orientacao")), (principal.relatorio, ("relatorio_da_base", "dicionario"))):
        for nome in nomes:
            monkeypatch.setattr(modulo, nome, lambda *_: "")
    return p


def _executar_base(captura) -> None:
    """A base sintética tem defeito de propósito e passa do limite de reconciliação: a parada 1 (saída 3) vem no fim de tudo."""
    with pytest.raises(SystemExit) as saida:
        principal.base(captura)
    assert saida.value.code == 3


def test_base_nao_grava_a_prova_em_disco(projeto):
    projeto.usar(REFERENCIA)
    antiga = projeto.pasta / "dados/canonico" / REFERENCIA / "prova"
    antiga.mkdir(parents=True)
    (antiga / "votos.parquet").write_bytes(b"sobra de versao antiga")
    _executar_base(REFERENCIA)
    # em qualquer pasta e com qualquer nome: fora do bruto só há tabela de desenvolvimento
    gravados = [c for c in projeto.pasta.rglob("*.parquet")]
    assert {c.parent for c in gravados} == {projeto.pasta / "dados/canonico" / REFERENCIA / "desenvolvimento"}
    assert {c.stem for c in gravados} == {c.nome for c in contratos.TABELAS}
    for arquivo in gravados:
        tabela = pd.read_parquet(arquivo)
        assert (canonico.lado_de(tabela[contratos.POR_NOME[arquivo.stem].lado_do_lacre]) == "desenvolvimento").all(), arquivo.stem
    bruto_e_tabelas = {*projeto.bruto.rglob("*"), *gravados}
    outros = {str(c.relative_to(projeto.pasta)) for c in projeto.pasta.rglob("*") if c.is_file()} - {str(c.relative_to(projeto.pasta)) for c in bruto_e_tabelas}
    assert outros == {f"manifestos/captura-{REFERENCIA}.json", "relatorios/base.json", "docs/base.md", "docs/dicionario-de-dados.md"}


def test_o_relatorio_da_base_vale_com_e_sem_a_prova(projeto, monkeypatch):
    """Sem votação de 2027, nenhuma coluna ou medida da prova aparece; com ela, aparece."""
    textos = {}

    def escrever(medidas):
        acertos = medidas["comportamento"]["objeto"]["por_confianca"]  # a base mínima não tem votação de toda confiança
        medidas["comportamento"]["objeto"]["por_confianca"] = {c: acertos.get(c, {"acerto_de_grupo": 1.0}) for c in ("alta", "media", "baixa")}
        return textos.setdefault(medidas["captura"], RELATORIO_DA_BASE(medidas))

    monkeypatch.setattr(principal.relatorio, "relatorio_da_base", escrever)
    pasta = projeto.usar(REFERENCIA)
    _executar_base(REFERENCIA)
    sem = textos[REFERENCIA]
    assert "Desenvolvimento (2019–2026) |\n" in sem and "| Prova" not in sem and "na prova" not in sem and "Nada: a captura não tem votação de 2027." in sem
    arquivos_do_ano(pasta, 2027)
    (projeto.pasta / "dados/bruto" / JANEIRO).parent.mkdir(exist_ok=True)
    virar(pasta, JANEIRO)
    _executar_base(JANEIRO)
    com = textos[JANEIRO]
    assert "| Prova lacrada (2027) |" in com and "2027-01-04 a 2027-01-04" in com and "na prova" in com
    medidas = json.loads((projeto.pasta / "relatorios/base.json").read_text(encoding="utf-8"))
    assert medidas["desenvolvimento"]["votacoes"] == 5 and medidas["prova"]["votacoes"] == 1 and set(medidas["comportamento"]["concordancia_com_orientacao_pct"]["por_ano"]) == {"2024", "2025"}


@pytest.mark.parametrize("comando", ["base", "regras", "ciclo 1"])
def test_comando_do_laboratorio_recusa_captura_de_2027_antes_de_tudo(projeto, monkeypatch, comando):
    projeto.usar(JANEIRO)
    antes = {c for c in projeto.pasta.rglob("*")}
    monkeypatch.setattr("sys.argv", ["lab", *comando.split(), "--captura", JANEIRO])
    with pytest.raises(SystemExit, match=f"recusad.*captura {JANEIRO} é de 2027-01-01 em diante"):
        principal.main()
    assert projeto.pedidos == [] and {c for c in projeto.pasta.rglob("*")} == antes


@pytest.mark.parametrize("comando", ["laboratorio 2", "laboratorio --campeao", "prova --ensaio", "prova --conferir"])
def test_trocar_a_captura_de_referencia_por_uma_de_2027_e_recusado(projeto, monkeypatch, comando):
    monkeypatch.setattr(principal, "CAPTURA_DE_REFERENCIA", JANEIRO)
    monkeypatch.setattr("sys.argv", ["lab", *comando.split()])
    with pytest.raises(SystemExit, match=f"recusad.*captura {JANEIRO} é de 2027-01-01 em diante"):
        principal.main()


def test_a_captura_diaria_continua_em_2027(monkeypatch):
    feitas = []
    monkeypatch.setattr(principal, "capturar", feitas.append)
    for argumentos in (["--captura", MARCO], []):
        monkeypatch.setattr("sys.argv", ["lab", "capturar", *argumentos])
        monkeypatch.setattr(principal, "hoje_em_brasilia", lambda: FEVEREIRO)
        principal.main()
    assert feitas == [MARCO, FEVEREIRO]


def test_base_ajusta_anos_e_legislaturas_antes_de_baixar(projeto):
    arquivos_do_ano(projeto.usar(FEVEREIRO), 2027)
    _executar_base(FEVEREIRO)
    assert projeto.periodo == (2027, (56, 57, 58))
    assert {"votacoes-2027.csv", "orgaosDeputados-L58.csv"} <= set(projeto.pedidos)


def test_base_nao_busca_o_que_nao_existia_no_dia_da_captura(projeto):
    projeto.usar(FEVEREIRO)
    projeto.manifesto(FEVEREIRO, ausentes_na_fonte={"votacoes-2027.csv": {}, "orgaosDeputados-L58.csv": {}})
    _executar_base(FEVEREIRO)
    assert "eventos-2027.csv" in projeto.pedidos and not {"votacoes-2027.csv", "orgaosDeputados-L58.csv"} & set(projeto.pedidos)


def _instavel(*_, **__):
    raise sf.ColetaInstavel("evento 20")


def test_coleta_instavel_e_fonte_mudada_tem_saidas_diferentes(projeto, monkeypatch):
    pasta = projeto.usar(REFERENCIA)

    def saida(comando=principal.base):
        with pytest.raises(SystemExit) as fim:
            comando(REFERENCIA)
        return fim.value.code

    diferente = {"bytes": 0, "sha256": "outro"}
    projeto.manifesto(REFERENCIA, arquivos={sf.ARQUIVO: diferente})
    # difere do manifesto e a coleta foi firme: a fonte mudou, e o arquivo fica
    assert saida() == 2 and (pasta / sf.ARQUIVO).exists()
    # difere e houve resposta instável: a culpa é do portal, e o arquivo sai para ser refeito
    projeto.segunda = {**projeto.segunda, "respostas_instaveis": 1}
    assert saida() == 4 and not (pasta / sf.ARQUIVO).exists()
    # instável, mas o que difere é outro arquivo: a fonte mudou
    (pasta / sf.ARQUIVO).write_text("", encoding="utf-8")
    projeto.manifesto(REFERENCIA, arquivos={"votacoes-2024.csv": diferente})
    assert saida() == 2 and (pasta / sf.ARQUIVO).exists()
    # a coleta nem terminou
    monkeypatch.setattr(sf, "coletar", _instavel)
    assert saida() == 4
    monkeypatch.setattr(incremental, "capturar", _instavel)
    assert saida(principal.capturar) == 4


# --- segunda fonte ----------------------------------------------------------


def test_placar_no_texto_basta_para_esperar_votacao_da_sessao(tmp_path, monkeypatch):
    """Votação sem voto nos arquivos, mas com placar no texto: página vazia não pode ser aceita."""
    pd.DataFrame([("7", "2024-06-25T09:00:00")], columns=["id", "dataHoraInicio"]).to_csv(tmp_path / "eventos-2024.csv", sep=";", index=False)
    pd.DataFrame([("a", "2024-06-25", "PLEN", "7", "Aprovado. Sim: 300; não: 100; total: 400.")], columns=["id", "data", "siglaOrgao", "idEvento", "descricao"]).to_csv(tmp_path / "votacoes-2024.csv", sep=";", index=False)
    pd.DataFrame({"idVotacao": ["de outra"]}).to_csv(tmp_path / "votacoesVotos-2024.csv", sep=";", index=False)

    def baixar(url, destino, aceitar=None):
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(SESSAO_VAZIA, encoding="utf-8")

    monkeypatch.setattr(sf.coleta, "baixar", baixar)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)
    with pytest.raises(sf.ColetaInstavel, match="evento 7"):
        sf.coletar(tmp_path, [7])
    assert not (tmp_path / sf.ARQUIVO).exists()


@pytest.mark.parametrize("sistema, pagina", [("portal", pagina_do_portal()), ("painel", pagina_do_painel())], ids=["portal", "painel"])
def test_pagina_de_votacao_cortada_nao_e_aceita(sistema, pagina):
    assert sf.situacao_da_votacao(pagina, sistema) == "boa"
    # cortada no meio da lista de votantes: tem tudo que se reconhece, menos o fim
    cortada = pagina[: pagina.index("Sicrano")]
    assert "votação" in cortada.lower() and "Fulano" in cortada
    assert sf.situacao_da_votacao(cortada, sistema) == "instável"
    assert sf.situacao_da_votacao(pagina.replace("</html>", ""), sistema) == "instável"
