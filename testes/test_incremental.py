"""Plano e execução da coleta incremental, sem rede: HEAD e download são injetados."""
import hashlib
import json
from datetime import datetime, timezone

import pytest

from lab import fontes, incremental, registro

U = "https://exemplo/"
NOMES = ("deputados.csv", "legislaturas.csv", "votos-2019.csv", "votos-2024.csv", "votos-2025.csv", "votos-2026.csv")
CATALOGO = [(n, U + n) for n in NOMES]
CADASTRO = "uri;idLegislaturaInicial;idLegislaturaFinal\nx/deputados/1;56;57\nx/deputados/2;56;56\n"
LEGISLATURAS = "idLegislatura;dataInicio;dataFim\n58;2027-02-01;2031-01-31\n57;2023-02-01;2027-01-31\n56;2019-02-01;2023-01-31\n"


class Fonte:
    """Imita a Câmara: conteúdo por URL e a lista do que foi pedido."""

    def __init__(self):
        self.conteudo = {U + n: f"{n}:v1" for n in NOMES}
        self.conteudo[U + "deputados.csv"] = CADASTRO
        self.conteudo[U + "legislaturas.csv"] = LEGISLATURAS
        for i in (1, 2):
            self.conteudo[fontes.url_historico(i)] = json.dumps({"dados": [{"dataHora": f"2023-02-0{i}T00:00"}]})
        self.heads, self.gets, self.minuto = [], [], 0

    def tamanho(self, url):
        self.heads.append(url)
        return len(self.conteudo[url].encode()) if url in self.conteudo else -1

    def baixar(self, url, destino, aceitar=None):
        self.gets.append(url)
        dados = self.conteudo[url].encode()
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
        return {"url": url, "capturado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "bytes": len(dados), "sha256": hashlib.sha256(dados).hexdigest(), "ultima_modificacao_na_fonte": None}


@pytest.fixture()
def lab(tmp_path):
    fonte = Fonte()

    def capturar(captura):
        fonte.heads.clear()
        fonte.gets.clear()
        return incremental.coletar(captura, lambda pasta: [1, 2], tmp_path / "bruto", tmp_path / "manifestos", fonte.tamanho, fonte.baixar, CATALOGO)

    capturar.fonte, capturar.pasta = fonte, tmp_path
    return capturar


def acoes(manifesto):
    return {n: m["origem"] for n, m in manifesto["arquivos"].items()}


def planejar(lab, captura, manifestos=None, **extra):
    pasta = lab.pasta
    manifestos = incremental.ler_manifestos(pasta / "manifestos") if manifestos is None else manifestos
    return incremental.planejar(captura, manifestos, pasta / "bruto", lab.fonte.tamanho, extra.get("catalogo", CATALOGO))


def test_primeira_captura_baixa_tudo_sem_perguntar_tamanho(lab):
    m = lab("2026-12-28")
    assert set(acoes(m).values()) == {"baixado"} and m["varredura_completa"]
    assert lab.fonte.heads == []
    assert all(x["capturado_em"] for x in m["arquivos"].values())


def test_frio_em_maquina_nova_baixa_tudo(lab):
    lab("2026-12-28")
    (lab.pasta / "bruto").rename(lab.pasta / "outra-maquina")
    m = lab("2026-12-29")
    assert set(acoes(m).values()) == {"baixado"} and m["varredura_completa"]
    assert m["arquivos"]["votos-2019.csv"]["motivo"].startswith("frio")


def test_morno_reaproveita_ano_antigo_e_diz_de_onde(lab):
    primeiro = lab("2026-12-28")
    m = lab("2026-12-29")
    assert acoes(m) == {
        "deputados.csv": "baixado", "legislaturas.csv": "baixado", "votos-2025.csv": "baixado", "votos-2026.csv": "baixado",
        "votos-2019.csv": "reaproveitado", "votos-2024.csv": "reaproveitado", "deputados-historico.jsonl": "misto",
    }
    assert not m["varredura_completa"]
    antigo = m["arquivos"]["votos-2019.csv"]
    assert antigo["de_captura"] == "2026-12-28"
    assert antigo["capturado_em"] == primeiro["arquivos"]["votos-2019.csv"]["capturado_em"]
    assert sorted(lab.fonte.heads) == [U + "votos-2019.csv", U + "votos-2024.csv"]
    # a terceira captura ainda aponta para a origem verdadeira
    assert lab("2026-12-30")["arquivos"]["votos-2019.csv"]["de_captura"] == "2026-12-28"
    assert (lab.pasta / "bruto/2026-12-30/votos-2019.csv").read_text() == "votos-2019.csv:v1"


def test_historico_baixa_so_a_legislatura_corrente(lab):
    lab("2026-12-28")
    m = lab("2026-12-29")
    h = m["arquivos"]["deputados-historico.jsonl"]
    assert (h["deputados_baixados"], h["deputados_reaproveitados"], h["de_captura"]) == (1, 1, "2026-12-28")
    assert fontes.url_historico(1) in lab.fonte.gets and fontes.url_historico(2) not in lab.fonte.gets
    linhas = (lab.pasta / "bruto/2026-12-29/deputados-historico.jsonl").read_text().splitlines()
    assert [json.loads(x)["id"] for x in linhas] == [1, 2]


def test_ano_antigo_com_tamanho_novo_ou_sem_resposta_e_baixado(lab):
    lab("2026-12-28")
    lab.fonte.conteudo[U + "votos-2019.csv"] += " retificado"
    m = lab("2026-12-29")
    assert acoes(m)["votos-2019.csv"] == "baixado" and "tamanho mudou" in m["arquivos"]["votos-2019.csv"]["motivo"]
    assert m["mudancas_na_fonte"]["mudou"] == ["votos-2019.csv"]
    lab.fonte.tamanho = lambda url: None
    p = {x.arquivo: x for x in planejar(lab, "2026-12-30").passos}
    assert p["votos-2024.csv"].acao == "baixar" and "não informou" in p["votos-2024.csv"].motivo


def test_varredura_a_cada_sete_capturas_acha_troca_de_mesmo_tamanho(lab):
    dias = ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04"]
    lab(dias[0])
    lab.fonte.conteudo[U + "votos-2019.csv"] = "votos-2019.csv:v2"  # mesmo tamanho
    feitas = [lab(d) for d in dias[1:]]
    assert [m["varredura_completa"] for m in feitas] == [False] * 6 + [True]
    assert all(m["mudancas_na_fonte"]["mudou"] == [] for m in feitas[:6])
    assert feitas[6]["mudancas_na_fonte"]["mudou_com_mesmo_tamanho"] == ["votos-2019.csv"]


def test_arquivo_local_adulterado_nao_e_reaproveitado(lab):
    lab("2026-12-28")
    alvo = lab.pasta / "bruto/2026-12-28/votos-2019.csv"
    alvo.write_text("votos-2019.csv:vX")
    passo = {x.arquivo: x for x in planejar(lab, "2026-12-29").passos}["votos-2019.csv"]
    assert passo.acao == "baixar" and "não confere" in passo.motivo


def test_virada_do_ano_procura_os_arquivos_novos_e_avisa(lab):
    ano = fontes.ANO_FINAL + 1
    novo = fontes.url_anual("votacoes", ano)
    lab.fonte.conteudo[novo] = "x"
    plano = planejar(lab, f"{ano}-01-02", manifestos=[])
    assert novo in {p.url for p in plano.passos}
    assert any("ANO_FINAL" in a for a in plano.avisos)
    assert any(f"votacoesVotos-{ano}.csv" in a for a in plano.avisos)


def test_captura_interrompida_continua_e_guarda_o_horario(lab):
    lab("2026-12-28")
    original = lab.fonte.baixar

    def falha(url, destino, aceitar=None):
        if url.endswith("votos-2026.csv"):
            raise RuntimeError("queda")
        return original(url, destino, aceitar)

    lab.fonte.baixar = falha
    with pytest.raises(RuntimeError, match="queda"):
        lab("2026-12-29")
    assert not (lab.pasta / "manifestos/captura-2026-12-29.json").exists()
    # enquanto isso a fonte muda um arquivo que já tinha sido reaproveitado
    lab.fonte.baixar = original
    lab.fonte.conteudo[U + "votos-2019.csv"] += " retificado"
    m = lab("2026-12-29")
    assert (lab.pasta / "bruto/2026-12-29/votos-2019.csv").read_text().endswith("retificado")
    assert (lab.pasta / "bruto/2026-12-28/votos-2019.csv").read_text() == "votos-2019.csv:v1"
    assert m["arquivos"]["deputados.csv"]["retomado"] and m["arquivos"]["deputados.csv"]["capturado_em"]
    assert registro.instante_da_captura(m)[1] == "manifesto"


def test_captura_ja_feita_ou_anterior_e_recusada(lab):
    lab("2026-12-28")
    manifesto = lab.pasta / "manifestos/captura-2026-12-28.json"
    antes = manifesto.read_bytes()
    for captura in ("2026-12-28", "2026-12-27"):
        with pytest.raises(RuntimeError, match="não é posterior"):
            lab(captura)
    assert manifesto.read_bytes() == antes


def test_manifesto_antigo_sem_origem_conta_como_completo():
    antigo = {"captura": "2026-12-28", "arquivos": {"a": {"bytes": 1, "sha256": "x"}}}
    parcial = {"captura": "2026-12-29", "arquivos": {"a": {"origem": "reaproveitado"}}}
    assert not incremental.varredura_vencida([antigo])
    assert not incremental.varredura_vencida([antigo] + [parcial] * 5)
    assert incremental.varredura_vencida([antigo] + [parcial] * 6)


# --- captura inteira --------------------------------------------------------


def _segunda_fonte_vazia(pasta):
    """Faz o papel da coleta da segunda fonte: grava o arquivo sem nada a corrigir."""
    import hashlib

    (pasta / "segunda-fonte.jsonl").write_text("", encoding="utf-8")
    return {"url": "teste", "capturado_em": incremental.coleta.agora_utc(), "bytes": 0, "sha256": hashlib.sha256(b"").hexdigest()}


@pytest.fixture()
def camara(bruto):
    """A base sintética do projeto servida como se fosse a fonte."""
    fonte = Fonte()
    (bruto / "deputados.csv").write_text(CADASTRO)
    (bruto / "legislaturas.csv").write_text(LEGISLATURAS)
    fonte.conteudo = {U + c.name: c.read_text(encoding="utf-8") for c in bruto.glob("*.csv")}
    ids = []
    for linha in (bruto / "deputados-historico.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(linha)
        ids.append(r["id"])
        fonte.conteudo[fontes.url_historico(r["id"])] = json.dumps({"dados": r["historico"]})
    catalogo = [(c.name, U + c.name) for c in sorted(bruto.glob("*.csv"))]
    pasta = bruto / "projeto"

    def capturar(captura):
        return incremental.capturar(captura, lambda _: ids, pasta / "bruto", pasta / "manifestos", pasta / "registro", segunda=_segunda_fonte_vazia, tamanho=fonte.tamanho, baixar=fonte.baixar, catalogo=catalogo)

    capturar.fonte, capturar.pasta = fonte, pasta
    return capturar


def _com_horarios_distintos(camara, monkeypatch):
    """Cada captura simulada acontece no dia do seu nome."""
    original = camara.fonte.baixar
    camara.dia = None
    camara.fonte.baixar = lambda url, destino, aceitar=None: {**original(url, destino, aceitar), "capturado_em": f"{camara.dia}T13:00:00Z"}
    monkeypatch.setattr(incremental.coleta, "agora_utc", lambda: f"{camara.dia}T13:01:00Z")


def test_captura_inteira_registra_retificacao_e_pode_ser_repetida(camara, monkeypatch):
    _com_horarios_distintos(camara, monkeypatch)
    camara.dia = "2026-12-28"
    primeira = camara(camara.dia)
    assert primeira["primeira"] and primeira["visto_de"] == "2026-12-28T10:01:00"

    camara.dia = "2026-12-29"
    votos = U + "votacoesVotos-2025.csv"
    camara.fonte.conteudo[votos] = camara.fonte.conteudo[votos].replace("PSDB", "PSB")
    segunda = camara(camara.dia)
    assert segunda["mudancas_por_tabela"]["votos"] == {"nova": 0, "alterada": 1, "removida": 0}
    # a mudança é em votação de 2025: o livro registra, o conteúdo não vai para o disco
    assert segunda["linhas_guardadas"] == {"desenvolvimento": 0, "posterior": 0} and segunda["so_impressao_digital"] == ["prova"]
    assert not (camara.pasta / "registro/conteudo").exists()

    camara.fonte.gets.clear()
    assert camara(camara.dia)["ja_registrada"] and camara.fonte.gets == []


def test_registro_que_faltou_e_feito_sem_coletar_de_novo(camara, monkeypatch):
    _com_horarios_distintos(camara, monkeypatch)
    camara.dia = "2026-12-28"
    camara(camara.dia)
    (camara.pasta / "registro/livro/2026-12-28.json").unlink()
    camara.fonte.gets.clear()
    assert not camara(camara.dia)["ja_registrada"] and camara.fonte.gets == []
    (camara.pasta / "bruto/2026-12-28/deputados.csv").unlink()
    with pytest.raises(RuntimeError, match="já tem manifesto"):
        camara(camara.dia)
