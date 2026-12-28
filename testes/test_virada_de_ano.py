"""Virada de 2026 para 2027: anos e legislaturas da captura, lado posterior, arquivo que ainda não existe.

Tudo sem rede: a base sintética do projeto é servida como se fosse a Câmara e
cada captura simulada acontece no dia do seu nome.
"""
import json

import pandas as pd
import pytest
import test_legislativo as tl
from conftest import _csv, _votacao, _voto
from test_incremental import CADASTRO, LEGISLATURAS, _segunda_fonte_vazia

from lab import __main__ as principal
from lab import canonico, coleta, contratos, fontes, incremental, lacre, legislativo, registro, tempo
from lab import segunda_fonte as sf

REFERENCIA, JANEIRO, FEVEREIRO = "2026-12-28", "2027-01-05", "2027-02-03"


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


def test_estado_de_outra_captura_e_recusado(tmp_path):
    with pytest.raises(RuntimeError, match="definir_captura"):
        lacre.tabelas_para_auditoria_estrutural(tmp_path / JANEIRO)
    with pytest.raises(RuntimeError, match="definir_captura"):
        incremental.capturar(JANEIRO, lambda _: [], tmp_path, tmp_path, tmp_path)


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


def _arquivos_de_2027(pasta) -> None:
    """Uma votação de janeiro de 2027 sobre a MPV de 2025, um pedido apresentado em 2027 e a sessão."""
    objeto = {"idVotacao": "200-7", "proposicao_id": "200", "proposicao_siglaTipo": "MPV", "proposicao_numero": "1", "proposicao_ano": "2025", "proposicao_titulo": "MPV 1/2025"}
    _csv(pasta / "votacoes-2027.csv", [_votacao("200-7", "2027-01-04", "2027-01-04T10:30:00", evento="20")])
    _csv(pasta / "votacoesVotos-2027.csv", [_voto("200-7", "2027-01-04T10:00:00", "Sim", 1, "PT"), _voto("200-7", "2027-01-04T10:05:00", "Sim", 2, "MDB"), _voto("200-7", "2027-01-04T10:06:00", "Não", 3, "PL")])
    _csv(pasta / "votacoesOrientacoes-2027.csv", [{"idVotacao": "200-7", "siglaBancada": "PL", "orientacao": "Não"}])
    _csv(pasta / "votacoesProposicoes-2027.csv", [{"idVotacao": "200-7", "proposicao_id": "200", "proposicao_siglaTipo": "MPV", "proposicao_numero": "1", "proposicao_ano": "2025"}])
    _csv(pasta / "votacoesObjetos-2027.csv", [objeto])
    _csv(pasta / "eventos-2027.csv", [{"id": "20", "dataHoraInicio": "2027-01-04T09:55:00", "dataHoraFim": "2027-01-04T13:00:00", "descricaoTipo": "Sessão Deliberativa"}])
    _csv(pasta / "eventosPresencaDeputados-2027.csv", [{"idEvento": "20", "idDeputado": "1"}])
    tl._csv(pasta / "proposicoes-2027.csv", [tl._prop(400, "2027-01-04T09:00:00", tipo="REQ", ano="2027")])
    tl._csv(pasta / "proposicoesAutores-2027.csv", [tl._autor(400, 1, 1)])
    tl._csv(pasta / "proposicoesTemas-2027.csv", [tl._tema(400, 40)])


@pytest.fixture()
def bruto_2027(bruto):
    _arquivos_de_2027(bruto)
    pasta = bruto.rename(bruto.parent / JANEIRO)
    fontes.definir_captura(JANEIRO)
    return pasta


def _ids(tabelas) -> set:
    return set(tabelas["votacoes"]["id_votacao"])


def test_construcao_padrao_nao_abre_arquivo_de_2025_em_diante(bruto_2027, monkeypatch):
    abertos = []
    ler = canonico.ler_csv
    monkeypatch.setattr(canonico, "ler_csv", lambda caminho, colunas=None: abertos.append(caminho.name) or ler(caminho, colunas))
    anos = lambda: {n.rsplit("-", 1)[1][:4] for n in abertos if n[-8:-4].isdigit()}
    tabelas = canonico.construir(bruto_2027)
    assert anos() == {"2024"}
    for contrato in contratos.TABELAS:
        assert (canonico.lado_de(tabelas[contrato.nome][contrato.lado_do_lacre]) == "desenvolvimento").all(), contrato.nome

    abertos.clear()
    com_posterior = canonico.construir(bruto_2027, incluir_posterior=True)
    assert anos() == {"2024", "2027"}
    assert _ids(com_posterior) == _ids(tabelas) | {"200-7"}
    for contrato in contratos.TABELAS:
        assert (canonico.lado_de(com_posterior[contrato.nome][contrato.lado_do_lacre]) != "prova").all(), contrato.nome

    abertos.clear()
    com_prova = canonico.construir(bruto_2027, incluir_prova=True)
    assert anos() == {"2024", "2025"} and _ids(com_prova) == _ids(tabelas) | {"100-9"}


def test_ano_novo_nao_altera_desenvolvimento_nem_prova(bruto):
    antes = lacre.tabelas_para_auditoria_estrutural(bruto)
    assert all(t.empty for t in antes[2].values())
    _arquivos_de_2027(bruto)
    pasta = bruto.rename(bruto.parent / JANEIRO)
    fontes.definir_captura(JANEIRO)
    depois = lacre.tabelas_para_auditoria_estrutural(pasta)
    for lado in (0, 1):
        i, j = registro.impressoes(antes[lado]), registro.impressoes(depois[lado])
        pd.testing.assert_frame_equal(i, j)
    assert _ids(depois[2]) == {"200-7"} and set(depois[2]["proposicoes"]["id_proposicao"]) == {400}
    # o objeto de 2027 é uma MPV de 2025: a construção completa sabe a data dela
    assert depois[2]["objetos_possiveis"]["conhecido_em"].item() == pd.Timestamp("2025-01-10 10:00:00")


def test_o_que_ja_esta_em_lado_anterior_nao_se_repete_no_posterior(bruto):
    # pedido de coautoria de 2027 em projeto de 2024: só a construção completa o enxerga, e adia o coautor para 2027
    _arquivos_de_2027(bruto)
    # e o mesmo em projeto de 2025: a prova não pode perder a assinatura por causa de dado de 2027
    pedido = lambda id_, principal: tl._prop(id_, "2027-01-04T09:00:00", tipo="REQ", ano="2027", ementa="Requer coautoria.", principal=principal, status="2027-01-04T12:00:00")
    tl._csv(bruto / "proposicoes-2027.csv", [pedido(401, 100), pedido(402, 200)])
    tl._csv(bruto / "proposicoesAutores-2025.csv", [tl._autor(200, 1, 1), tl._autor(200, 2, 2)])
    pasta = bruto.rename(bruto.parent / JANEIRO)
    fontes.definir_captura(JANEIRO)
    completa = canonico.separar(canonico.construir(pasta, incluir_prova=True, incluir_posterior=True))[2]["autores_de_proposicao"]
    assert {100, 200} <= set(completa["id_proposicao"])
    dev, prova, posterior = lacre.tabelas_para_auditoria_estrutural(pasta)
    assert not {100, 200} & set(posterior["autores_de_proposicao"]["id_proposicao"])
    assert (prova["autores_de_proposicao"]["id_proposicao"] == 200).sum() == 2
    for nome, tabela in canonico.juntar(dev, posterior).items():
        assert not tabela.duplicated(list(contratos.POR_NOME[nome].chave)).any(), nome


def test_segunda_fonte_segue_os_tres_lados(tmp_path):
    fontes.definir_captura(JANEIRO)
    linhas = []
    for ano, evento in ((2024, 1), (2025, 2), (2027, 3)):
        pd.DataFrame([(evento, f"{ano}-01-04T09:00:00", "Sessão Deliberativa", None)], columns=["id", "dataHoraInicio", "descricaoTipo", "localCamara.nome"]).to_csv(tmp_path / f"eventos-{ano}.csv", sep=";", index=False)
        pd.DataFrame([(f"{ano}-01-04", "PLEN", evento)], columns=["data", "siglaOrgao", "idEvento"]).to_csv(tmp_path / f"votacoes-{ano}.csv", sep=";", index=False)
        linhas.append(json.dumps({"data": f"{ano}-01-04", "evento": evento}))
    arquivo = tmp_path / sf.ARQUIVO
    arquivo.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    for pedido, esperado in (({}, [1]), ({"incluir_prova": True}, [1, 2]), ({"incluir_posterior": True}, [1, 3]), ({"incluir_prova": True, "incluir_posterior": True}, [1, 2, 3])):
        assert sf.eventos_a_coletar(tmp_path, **pedido) == esperado
        assert [l["evento"] for l in sf.ler_jsonl(arquivo, **pedido)] == esperado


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


def test_votacao_de_2027_entra_no_livro_e_o_conteudo_de_2025_nao_e_gravado(camara):
    camara.capturar(REFERENCIA)
    _arquivos_de_2027(camara.pasta)
    votos = camara.pasta / "votacoesVotos-2025.csv"
    votos.write_text(votos.read_text(encoding="utf-8-sig").replace("PSDB", "PSB"), encoding="utf-8-sig")
    r = camara.capturar(JANEIRO)

    assert r["mudancas_por_tabela"]["votos"] == {"nova": 1, "alterada": 1, "removida": 0}
    assert r["mudancas_por_tabela"]["votacoes"] == {"nova": 1, "alterada": 0, "removida": 0}
    assert r["so_impressao_digital"] == ["prova"] and r["linhas_guardadas"]["desenvolvimento"] == 0 and r["linhas_guardadas"]["posterior"] > 0
    pasta = camara.projeto / "registro"
    guardados = camara.guardados(JANEIRO)
    assert "posterior/votos.parquet" in guardados and all(n.startswith("posterior/") for n in guardados)
    assert set(pd.read_parquet(pasta / "conteudo" / JANEIRO / "posterior/votos.parquet")["id_votacao"]) == {"200-7"}
    livro = registro.ler_livro(pasta)
    da_captura = livro[livro["captura"] == JANEIRO]
    assert set(da_captura.loc[da_captura["tabela"] == "votos", "unidade"]) == {"200-7", "100-9"}
    assert "4@posterior" in set(da_captura.loc[da_captura["tabela"] == "proposicoes", "unidade"])

    assert len(registro.recuperar_versao("votos", "200-7", JANEIRO, pasta)) == 3
    assert registro.recuperar_versao("proposicoes", "4@posterior", JANEIRO, pasta)["id_proposicao"].item() == 400
    with pytest.raises(registro.ErroDeRegistro, match="lacrado"):
        registro.recuperar_versao("votos", "100-9", JANEIRO, pasta)
    repetida = camara.capturar(JANEIRO)
    assert repetida["ja_registrada"] and repetida["unidades_que_diferem_do_livro"] == 0


def test_modo_estrito_com_desenvolvimento_e_com_posterior(camara):
    camara.capturar(REFERENCIA)
    _arquivos_de_2027(camara.pasta)
    camara.capturar(JANEIRO)
    livro = registro.ler_livro(camara.projeto / "registro")
    dev, _, posterior = lacre.tabelas_para_auditoria_estrutural(camara.projeto / "bruto" / JANEIRO)
    visto = {c: registro.hora_de_brasilia(f"{c}T13:01:00Z") for c in (REFERENCIA, JANEIRO)}

    so_dev = registro.modo_estrito(dev, livro)
    assert (so_dev["votos"]["publico_em"] == visto[REFERENCIA]).all()
    estritas = registro.modo_estrito(canonico.juntar(dev, posterior), livro)
    por_votacao = estritas["votos"].groupby("id_votacao")["publico_em"].first()
    assert por_votacao["100-1"] == visto[REFERENCIA] and por_votacao["200-7"] == visto[JANEIRO]
    # em 04/01/2027 o sistema já tinha o passado visto em 28/12/2026, e não os votos do próprio dia
    visao = tempo.Base(estritas).visao("200-7", "H2")
    assert set(visao.tabela("votos")["id_votacao"]) == {"100-1", "100-2"}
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
    _arquivos_de_2027(camara.pasta)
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
    assert posterior["votacoes"].empty and len(prova["votacoes"]) == 1 and len(dev["votacoes"]) == 4
