"""Plano e execução da coleta incremental, sem rede: HEAD e download são injetados."""
import hashlib
import json
from datetime import datetime, timezone

import pytest

from lab import __main__ as principal
from lab import fontes, incremental, registro
from lab import segunda_fonte as sf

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
    # a mudança é em votação de 2025, que é desenvolvimento: o livro registra e o conteúdo é guardado
    assert segunda["linhas_guardadas"] == {"desenvolvimento": 3, "prova": 0, "posterior": 0} and segunda["so_impressao_digital"] == []
    assert [str(c.relative_to(camara.pasta / "registro/conteudo")) for c in (camara.pasta / "registro/conteudo").rglob("*.parquet")] == ["2026-12-29/2025-2026/votos.parquet"]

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


# --- segunda fonte na captura do dia ----------------------------------------


VAZIA = '<html><div class="boxMensagem info">Não existem votações.</div></html>'


@pytest.fixture()
def com_portal(camara, monkeypatch):
    """A captura do dia com a coleta verdadeira da segunda fonte e um portal que só devolve página vazia."""
    _com_horarios_distintos(camara, monkeypatch)
    # a coleta verdadeira data o arquivo pelo relógio da máquina: duas capturas no mesmo segundo seriam recusadas
    monkeypatch.setattr(sf.coleta, "_gravado_em", lambda caminho: f"{camara.dia}T13:02:00Z")
    pedidos = []

    def baixar(url, destino):
        pedidos.append(url)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(camara.paginas.get(url, VAZIA), encoding="utf-8")

    monkeypatch.setattr(sf.coleta, "baixar", baixar)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)
    monkeypatch.setattr(sf, "eventos_a_coletar", lambda pasta, **lados: [10, 11])  # as duas sessões da base sintética
    catalogo = [(u.rsplit("/", 1)[1], u) for u in camara.fonte.conteudo if u.startswith(U)]
    ids = sorted(int(u.split("/")[-2]) for u in camara.fonte.conteudo if u.endswith("/historico"))
    raiz = camara.pasta

    def capturar(dia):
        camara.dia = dia
        return incremental.capturar(dia, lambda _: ids, raiz / "bruto", raiz / "manifestos", raiz / "registro", tamanho=camara.fonte.tamanho, baixar=camara.fonte.baixar, catalogo=catalogo)

    camara.paginas = {}
    capturar.pasta, capturar.pedidos, capturar.paginas = raiz, pedidos, camara.paginas
    capturar.manifesto = lambda dia: json.loads((raiz / f"manifestos/captura-{dia}.json").read_text(encoding="utf-8"))["arquivos"][sf.ARQUIVO]
    return capturar


def test_sessao_que_o_portal_nunca_mostra_nao_para_o_livro(com_portal):
    r = com_portal("2026-12-28")
    meta = com_portal.manifesto("2026-12-28")
    assert not r["ja_registrada"] and r["segunda_fonte"] == meta
    assert meta["sessoes_sem_a_votacao_esperada"] > 0 and len(meta["avisos"]) == meta["sessoes_sem_a_votacao_esperada"]
    assert (com_portal.pasta / "registro/livro/2026-12-28.json").exists()
    # no dia seguinte o caso continua lá e a captura também segue
    assert not com_portal("2026-12-29")["ja_registrada"]


def test_acima_do_limite_a_captura_falha_e_nada_vai_para_o_livro(com_portal, monkeypatch):
    monkeypatch.setattr(sf, "LIMITE_DE_SESSOES_SEM_VOTACAO", 0)
    with pytest.raises(sf.PortalMudou, match="layout"):
        com_portal("2026-12-28")
    assert not (com_portal.pasta / "registro/livro/2026-12-28.json").exists()


@pytest.mark.parametrize("maquina_nova", [False, True])
def test_captura_compara_com_a_anterior(com_portal, maquina_nova):
    """Sessão que só o portal conhece: se some de um dia para o outro, há aviso, com ou sem o bruto anterior."""
    com_portal("2026-12-28")
    pasta, manifestos = com_portal.pasta / "bruto", com_portal.pasta / "manifestos"
    linha = {"data": "2024-03-05", "evento": 10, "item": "11", "sistema": "painel", "titulo": "A", "erro": sf.INSTAVEL}
    arquivo = pasta / "2026-12-28" / sf.ARQUIVO
    arquivo.unlink()
    arquivo.write_text(json.dumps(linha, ensure_ascii=False) + "\n", encoding="utf-8")
    caminho = manifestos / "captura-2026-12-28.json"
    m = json.loads(caminho.read_text(encoding="utf-8"))
    m["arquivos"][sf.ARQUIVO]["sessoes_so_do_portal"] = {"10": 1}
    caminho.write_text(json.dumps(m), encoding="utf-8")
    if maquina_nova:
        arquivo.unlink()
    assert incremental.votacoes_na_captura_anterior("2026-12-28", pasta, manifestos) == {}
    assert incremental.votacoes_na_captura_anterior("2026-12-29", pasta, manifestos) == {10: 1}
    recebido = {}
    original = sf.coletar
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(sf, "coletar", lambda *a, **k: recebido.update(k) or original(*a, **k))
        com_portal("2026-12-29")
    assert recebido == {"tolerar": sf.LIMITE_DE_SESSOES_SEM_VOTACAO, "anteriores": {10: 1}}


META = {"paginas_refeitas": 3, "respostas_instaveis": 1, "sessoes_sem_a_votacao_esperada": 2, "avisos": ["evento 7: aviso de teste"]}


def test_comando_capturar_mostra_o_que_o_portal_teve_de_anormal(monkeypatch, capsys):
    resumo = {"ja_registrada": False, "unidades": 1, "mudancas": {}, "segunda_fonte": META}
    monkeypatch.setattr(incremental, "capturar", lambda *a, **k: resumo)
    principal.capturar("2026-12-28")
    saida = capsys.readouterr().out
    for trecho in ("3 página(s) pedidas de novo", "1 resposta(s) instável(is)", "2 sessão(ões) sem a votação esperada", "aviso: evento 7: aviso de teste"):
        assert trecho in saida


@pytest.mark.parametrize("erro, trecho", [(sf.PortalMudou("x"), "o layout mudou"), (sf.ColetaInstavel("x"), "repetir não adianta")])
def test_mensagem_de_falha_nao_manda_repetir_o_que_nao_se_resolve_assim(monkeypatch, capsys, erro, trecho):
    def falhar(*a, **k):
        raise erro

    monkeypatch.setattr(incremental, "capturar", falhar)
    with pytest.raises(SystemExit) as saida:
        principal.capturar("2026-12-28")
    texto = capsys.readouterr().out
    assert saida.value.code == 4 and trecho in texto and "rode o mesmo comando" not in texto


@pytest.mark.parametrize("avisos, codigo", [([], 2), (["evento 7: aviso de teste"], 4)])
def test_base_separa_aviso_do_portal_de_mudanca_na_fonte(tmp_path, monkeypatch, avisos, codigo):
    """Arquivo diferente do manifesto com aviso da coleta é falha do portal: sai com 4 e a execução seguinte refaz."""
    captura = "2026-12-28"
    arquivo = tmp_path / "bruto" / captura / sf.ARQUIVO
    arquivo.parent.mkdir(parents=True)
    arquivo.write_text("")
    (tmp_path / f"captura-{captura}.json").write_text("{}")
    recebido = {}
    monkeypatch.setattr(principal, "DADOS", tmp_path)
    monkeypatch.setattr(principal, "MANIFESTOS", tmp_path)
    monkeypatch.setattr(principal, "ids_de_deputados", lambda pasta: [])
    monkeypatch.setattr(principal.coleta, "coletar_arquivos", lambda *a, **k: {})
    monkeypatch.setattr(principal.coleta, "coletar_historicos", lambda *a, **k: {})
    monkeypatch.setattr(principal.coleta, "comparar_com_manifesto", lambda *a: [sf.ARQUIVO])
    monkeypatch.setattr(sf, "eventos_a_coletar", lambda *a, **k: [])
    monkeypatch.setattr(sf, "coletar", lambda *a, **k: recebido.update(k) or {**META, "respostas_instaveis": 0, "avisos": avisos})
    with pytest.raises(SystemExit) as saida:
        principal.base(captura)
    assert saida.value.code == codigo and arquivo.exists() == (codigo == 2)
    assert "tolerar" not in recebido  # a captura de referência não tolera sessão perdida
