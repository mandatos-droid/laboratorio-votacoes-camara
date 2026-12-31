"""O relatório do experimento: sai só dos JSON versionados, muda com eles e falha quando falta campo.

Os JSON sintéticos são mínimos e inventados: têm a forma dos de `relatorios/`, com outros números.
"""
from __future__ import annotations

import ast
import copy
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import pytest

from lab import medidas, qualidade
from lab import relatorio_da_prova as rp

RELATORIOS, DOCS = Path("relatorios"), Path("docs")
IMAGENS = ["relatorio-prova-por-horizonte.png", "relatorio-h3-por-periodo.png", "relatorio-h3-por-origem.png", "relatorio-h3-calibracao.png"]
REGRAS = {"H1": (1, 2, 3, 7), "H2": (1, 2, 3, 4, 7), "H3": tuple(range(1, 9))}
MELHOR = {"H1": "regra-3", "H2": "regra-7", "H3": "regra-8"}
MODELO = {"H1": "modelo-regras", "H2": "modelo-regras", "H3": "modelo-arvores"}
TREINO, TESTE = ["2019-01-01", "2024-12-31"], ["2025-01-01", "2026-12-31"]


# --- JSON sintéticos ---------------------------------------------------------------------


def _iv(valor: float, folga: float = 0.031) -> dict:
    return {"valor": valor, "intervalo": [valor - folga, valor + folga]}


def _geral(ll: float, votos: int = 5432) -> dict:
    return {"log_loss": _iv(ll), "brier": _iv(ll / 3), "acuracia": _iv(1 - ll / 2), "erro_de_calibracao": _iv(ll / 20), "votos": votos, "votacoes": 21, "dias": 13}


def _metodo(ll: float) -> dict:
    return {
        "geral": _geral(ll),
        "curva_de_calibracao": [{"p_media": (i + 0.5) / 10, "frequencia": (i + 0.4) / 10} for i in range(10)],
        "recortes": {
            "ano": {"2025": _geral(ll + 0.041, 3210), "2026": _geral(ll - 0.043, 2222)},
            "origem_da_orientacao": {o: _geral(ll + 0.017 * i, 1111 + 113 * i) for i, o in enumerate(("partido", "federação", "bloco", "nenhuma"))},
        },
        "divergencia": {"votos": 2718, "taxa_de_divergencia": 0.123, "ordenacao": {"divergencias": 334, "proporcao_no_topo_de_1_pct": 0.9 - ll, "proporcao_nos_n_primeiros": 0.8 - ll, "proporcao_no_topo_de_10_pct": 0.7 - ll}},
        "placar": {"votos_por_votacao": 311.0, "erro_absoluto_medio": _iv(50 * ll, 3.3), "cobertura_do_intervalo_de_95": _iv(0.6 - ll / 2), "largura_media_do_intervalo": 44 * ll},
        "votacoes_disputadas": {"medidas": _geral(ll + 0.1, 987)},
    }  # fmt: skip


def _par(horizonte: str, regra: str, ll: float, ll_regra: float) -> dict:
    d = ll - ll_regra
    return {
        "metodo": MODELO[horizonte], "referencia": regra, "log_loss": {"metodo": ll, "referencia": ll_regra}, "reducao_percentual": -100 * d / ll_regra,
        "diferenca_de_log_loss": _iv(d, 0.023), "erro_de_calibracao": {"metodo": ll_regra / 25, "referencia": ll_regra / 20}, "veredito": "não vence",
    }  # fmt: skip


def _bloco(horizonte: str, teste: list[str]) -> dict:
    ll = {"H1": 0.655, "H2": 0.645, "H3": 0.311}[horizonte]
    perdas = {f"regra-{n}": 0.69 - 0.003 * n for n in REGRAS[horizonte]} | {MELHOR[horizonte]: {"H1": 0.640, "H2": 0.621, "H3": 0.402}[horizonte]}
    contra = {r: _par(horizonte, r, ll, v) for r, v in perdas.items()}
    return {
        "treino": TREINO, "teste": teste, "votacoes_de_teste": 21, "comparacao": copy.deepcopy(contra[MELHOR[horizonte]]), "contra_cada_regra": contra, "veredito": "não vence",
        "log_loss_absoluto": {m: {"log_loss": v} for m, v in {MODELO[horizonte]: ll, **perdas}.items()},
        "modelo": {"metodo": MODELO[horizonte], "medidas": _metodo(ll)}, "regras": {r: _metodo(v) for r, v in perdas.items()},
    }  # fmt: skip


def _julgar(arquivos: dict, horizonte: str, veredito: str, intervalo=None, reducao=None, erro=None) -> None:
    c = arquivos["prova"]["horizontes"][horizonte]["comparacao"]
    c["veredito"] = arquivos["prova"]["vereditos"][horizonte] = veredito
    if intervalo:
        c["diferenca_de_log_loss"]["intervalo"] = list(intervalo)
    if reducao is not None:
        c["reducao_percentual"] = reducao
    if erro:
        c["erro_de_calibracao"] = {"metodo": erro[0], "referencia": erro[1]}


@pytest.fixture()
def arquivos() -> dict:
    """H1 inclui zero, H2 favorece a regra, H3 vence com relevância."""
    rodadas = {"rodada-1": (["2019-01-01", "2020-12-31"], ["2021-01-01", "2022-12-31"], 0.211), "rodada-2": (["2019-01-01", "2022-12-31"], ["2023-01-01", "2024-12-31"], 0.251)}
    lado = lambda anos, x: {"via_da_orientacao_por_ano_pct": {a: {"nenhuma": x + 1.7 * i} for i, a in enumerate(anos)}, "reconciliacao": {"pct_que_diverge_contando_perdidas": x / 10, "pct_que_diverge_contando_todas": x / 5}}  # noqa: E731
    saida = {
        "prova": {
            "horizontes": {h: _bloco(h, TESTE) for h in REGRAS}, "vereditos": dict.fromkeys(REGRAS, "não vence"), "abertura_em_duas_etapas": False, "captura": "2031-02-03", "commit": "c" * 40,
            "execucao": {"inicio": "2031-02-04T09:08:07-03:00", "segundos": 3333.0}, "versoes": {"python": "9.9.9", "dependencias": {b: f"1.2.{i}" for i, b in enumerate(rp.BIBLIOTECAS)}},
            "conferencia_do_desenvolvimento": {"atinge_o_que_o_metodo_le": False, "erro": None, "unidades_que_diferem": 8, "por_tabela": {"votos": {"diferem": 0}, "proposicoes": {"diferem": 8}}},
        },
        "aberta": {"registro": "docs/abertura-da-prova.md", "sha256_do_registro": "1" * 64, "commit_congelado": "2" * 40, "sha256_do_manifesto": "3" * 64, "tentativas": [{"fim": {"sha256_do_resultado": "4" * 64}}]},
        "ensaio": {"commit": "5" * 40, "horizontes": {"H3": _bloco("H3", rodadas["rodada-2"][1])}},
        "ciclo": {"commit": "6" * 40, "rodadas": {r: {"H3": {"treino": tr, "teste": te, "votacoes_de_teste": 77, "candidatos": {"modelo-arvores": {"log_loss": ll}}}} for r, (tr, te, ll) in rodadas.items()}},
        "regras": {"rodadas": {r: {"H3": {"teste": te, "regras": {"regra-6": {"geral": _geral(ll + 0.14)}, "regra-8": {"geral": _geral(ll + 0.06)}}}} for r, (_, te, ll) in rodadas.items()}},
        "base": {"desenvolvimento": lado(["2019", "2020"], 2.2), "prova": lado(["2025", "2026"], 3.6)},
    }  # fmt: skip
    _julgar(saida, "H3", rp.COM)
    saida["prova"]["horizontes"]["H1"]["modelo"]["medidas"]["geral"]["votos"] = 5001  # em H1 há menos votos
    return saida


def _texto(arquivos: dict) -> str:
    return rp.texto(rp.Dados(arquivos))


def _trocar(arquivos: dict, caminho: str, mudar) -> dict:
    """Cópia com o valor do caminho trocado; `mudar` None apaga o campo."""
    novo = copy.deepcopy(arquivos)
    *pais, folha = caminho.split("/")
    no = novo
    for parte in pais:
        no = no[int(parte)] if isinstance(no, list) else no[parte]
    folha = int(folha) if isinstance(no, list) else folha
    if mudar is None:
        del no[folha]
    else:
        no[folha] = mudar(no[folha])
    return novo


# --- (a) o documento versionado ----------------------------------------------------------


def test_o_relatorio_versionado_e_o_que_o_codigo_gera():
    assert rp.texto(rp.carregar(RELATORIOS)).encode("utf-8") == (DOCS / rp.DOCUMENTO).read_bytes()


def test_os_enderecos_do_relatorio_existem():
    texto = (DOCS / rp.DOCUMENTO).read_text(encoding="utf-8")
    enderecos = {e.split("#")[0] for e in re.findall(r"\]\(([^)]+)\)", texto)}
    assert set(IMAGENS) <= enderecos
    assert [e for e in enderecos if not (DOCS / e).exists()] == []


def test_os_arquivos_do_desenvolvimento_concordam_entre_si():
    # o texto junta ciclo-1.json, regras.json e prova-ensaio.json: na rodada 2 os três medem a mesma coisa
    d = rp.carregar(RELATORIOS)
    ensaio = "ensaio/horizontes/H3"
    assert d(f"{ensaio}/log_loss_absoluto/modelo-arvores/log_loss") == d("ciclo/rodadas/rodada-2/H3/candidatos/modelo-arvores/log_loss")
    for regra in ("regra-6", "regra-8"):
        assert d(f"{ensaio}/log_loss_absoluto/{regra}/log_loss") == d(f"regras/rodadas/rodada-2/H3/regras/{regra}/geral/log_loss/valor")
    assert rp._tres_periodos(d)[1]["reducao"] == pytest.approx(d(f"{ensaio}/comparacao/reducao_percentual"), abs=1e-3)


def test_constantes_copiadas_sao_as_do_projeto():
    assert rp.REDUCAO_MINIMA == pytest.approx(100 * medidas.REDUCAO_MINIMA_RELEVANTE)
    assert rp.TOLERANCIA_DE_CALIBRACAO == medidas.PIORA_TOLERADA_DA_CALIBRACAO
    assert (rp.COM, rp.SEM, rp.NAO) == (medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA, medidas.NAO_VENCE)
    assert (rp.LIMITE_DA_PARADA, rp.LIMITE_ORIGINAL) == (100 * qualidade.MAXIMO_DE_VOTACOES_SEM_RECONCILIAR, 100 * qualidade.LIMITE_ORIGINAL)
    assert rp.MEDIDA_DA_PARADA == qualidade.MEDIDA_QUE_ACIONOU_A_PARADA
    with (DOCS / "curadoria/objetos-amostra.csv").open(encoding="utf-8-sig", newline="") as amostra:
        linhas = list(csv.DictReader(amostra))
    assert len(linhas) == rp.VOTACOES_DA_CURADORIA
    assert not any(linha["conferido_por"].strip() for linha in linhas)  # conferida, o item 10 dos limites muda


def test_o_gerador_so_importa_os_graficos():
    # `lab/__init__.py` carrega módulos da base; o que se garante é que nem o texto nem os gráficos os usam
    def do_projeto(modulo: str) -> set[str]:
        nos = [n for n in ast.walk(ast.parse(Path(modulo).read_text(encoding="utf-8"))) if isinstance(n, (ast.Import, ast.ImportFrom))]
        externos = {a.name.split(".")[0] for n in nos if isinstance(n, ast.Import) for a in n.names} | {n.module.split(".")[0] for n in nos if isinstance(n, ast.ImportFrom) and not n.level}
        return {a.name for n in nos if isinstance(n, ast.ImportFrom) and n.level for a in n.names} | (externos - set(sys.stdlib_module_names))

    assert do_projeto("lab/relatorio_da_prova.py") == {"graficos"}
    assert do_projeto("lab/graficos.py") == {"matplotlib"}


# --- (b) o texto segue o veredito --------------------------------------------------------

CASOS = {
    "com relevância": (rp.COM, (-0.05, -0.02), 9.0, (0.010, 0.012), "a redução é de pelo menos 5% e a calibração não piora"),
    "redução pequena": (rp.SEM, (-0.05, -0.02), 3.0, (0.010, 0.012), "mas a redução fica abaixo dos 5% exigidos"),
    "calibração pior": (rp.SEM, (-0.05, -0.02), 9.0, (0.040, 0.012), "mas a calibração piora mais que a tolerância de 0,01"),
    "inclui zero": (rp.NAO, (-0.05, 0.02), 9.0, (0.010, 0.012), "inclui zero"),
    "favorece a regra": (rp.NAO, (0.01, 0.02), -4.0, (0.010, 0.012), "a regra é melhor que o modelo"),
}


@pytest.mark.parametrize("horizonte", REGRAS)
@pytest.mark.parametrize("caso", CASOS)
def test_o_texto_muda_com_o_veredito(arquivos, horizonte, caso):
    veredito, intervalo, reducao, erro, motivo = CASOS[caso]
    _julgar(arquivos, horizonte, veredito, intervalo, reducao, erro)
    texto = _texto(arquivos)
    resumo = texto.split("## O que foi comparado")[0]
    linha = next(l for l in resumo.splitlines() if l.startswith(f"| **{horizonte}**"))
    assert linha.endswith(f"| **{veredito.capitalize()}** |")
    assert motivo in next(l for l in resumo.splitlines() if l.startswith(f"- **{horizonte}:**"))
    if horizonte != "H3":
        secao = texto.split(f"### {horizonte}, ")[1].split("###")[0]
        assert secao.split("\n\n")[1].startswith(f"**{veredito.capitalize()}.**") and motivo in secao


def test_a_resposta_geral_segue_os_tres_vereditos(arquivos):
    assert "O voto só foi previsto melhor que por uma regra simples depois das orientações das bancadas. Na véspera e na abertura da votação, não." in _texto(arquivos)
    _julgar(arquivos, "H3", rp.NAO, (-0.1, 0.1))
    assert "Em nenhum dos três momentos" in _texto(arquivos)
    assert "O ganho medido é de qualidade" not in _texto(arquivos)
    for h in REGRAS:
        _julgar(arquivos, h, rp.COM, (-0.1, -0.05), 8.0, (0.01, 0.01))
    assert "Nos três momentos o modelo previu" in _texto(arquivos)


def test_veredito_que_os_numeros_nao_sustentam_e_recusado(arquivos):
    _julgar(arquivos, "H1", rp.COM)
    with pytest.raises(rp.RelatorioRecusado, match="veredito de H1"):
        _texto(arquivos)


def test_abertura_com_correcao_e_mais_de_uma_tentativa(arquivos):
    assert "aberta uma única vez, com o método congelado antes." in _texto(arquivos)
    arquivos["prova"]["abertura_em_duas_etapas"] = True
    arquivos["prova"]["conferencia_do_desenvolvimento"]["atinge_o_que_o_metodo_le"] = True
    arquivos["aberta"]["tentativas"].insert(0, {"falha": "x"})
    texto = _texto(arquivos)
    assert "precisou de 2 tentativas" in texto and "Sim: abertura em duas etapas" in texto and "**A diferença atinge o que o método lê**" in texto


# --- (c) campo que falta -----------------------------------------------------------------


def _lidos(arquivos: dict) -> list[str]:
    d = rp.Dados(arquivos)
    rp.texto(d)
    return sorted(d.lidos)


def test_todo_campo_lido_faz_falta(arquivos):
    for caminho in _lidos(arquivos):
        with pytest.raises(rp.RelatorioRecusado, match="em relatorios/"):
            _texto(_trocar(arquivos, caminho, None))
        with pytest.raises(rp.RelatorioRecusado, match="em relatorios/"):
            _texto(_trocar(arquivos, caminho, lambda _: None))


def test_a_mensagem_diz_o_campo_e_o_arquivo(arquivos):
    del arquivos["prova"]["horizontes"]["H3"]["comparacao"]["reducao_percentual"]
    with pytest.raises(rp.RelatorioRecusado, match=r"falta o campo `horizontes\.H3\.comparacao\.reducao_percentual` em relatorios/prova\.json"):
        _texto(arquivos)


def _gravar(arquivos: dict, pasta: Path) -> Path:
    pasta.mkdir()
    prova = json.dumps(arquivos["prova"])
    arquivos["aberta"]["tentativas"][-1]["fim"]["sha256_do_resultado"] = hashlib.sha256(prova.encode()).hexdigest()
    for nome, arquivo in rp.ARQUIVOS.items():
        (pasta / arquivo).write_text(prova if nome == "prova" else json.dumps(arquivos[nome]), encoding="utf-8")
    return pasta


def test_grava_tudo_ou_nada(arquivos, tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    pasta = _gravar(arquivos, tmp_path / "relatorios")
    destino = rp.gravar(pasta, docs)
    assert sorted(a.name for a in docs.iterdir()) == sorted([rp.DOCUMENTO, *IMAGENS])
    antes = destino.read_bytes()
    assert rp.gravar(pasta, docs).read_bytes() == antes
    (pasta / "prova.json").write_text(json.dumps(arquivos["prova"], indent=1), encoding="utf-8")
    with pytest.raises(rp.RelatorioRecusado, match="SHA-256"):
        rp.gravar(pasta, docs)
    (pasta / "base.json").unlink()
    with pytest.raises(rp.RelatorioRecusado, match="falta o arquivo"):
        rp.gravar(pasta, docs)
    assert destino.read_bytes() == antes


# --- (d) os números saem dos JSON --------------------------------------------------------


def test_todo_numero_lido_aparece_no_texto(arquivos):
    """Troca um por um os números lidos: o texto tem de mudar, ou o número está sendo ignorado."""
    original, trocados = _texto(arquivos), 0
    for caminho in _lidos(arquivos):
        valor = rp.Dados(arquivos)(caminho)
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            continue
        novo = _trocar(arquivos, caminho, lambda v: v + 7 if isinstance(v, int) else v * 1.15 + (0.002 if v > 0 else -0.002))
        assert _texto(novo) != original, caminho
        trocados += 1
    assert trocados > 200


# campo, valor novo, trecho que identifica a linha, o que passa a aparecer nela
DIRIGIDAS = [
    ("prova/horizontes/H3/comparacao/log_loss/metodo", 0.2468, "| **H3**, depois", "| 0,247 |"),
    ("prova/horizontes/H2/comparacao/reducao_percentual", -7.77, "| **H2**, na abertura", "| −7,8% |"),
    ("prova/horizontes/H3/log_loss_absoluto/regra-5/log_loss", 0.5678, "| Regra 5 | – | – |", "| 0,568 |"),
    ("prova/horizontes/H2/regras/regra-7/geral/brier/valor", 0.1357, "| H2 | Regra 7 |", "| 0,136 |"),
    ("ciclo/rodadas/rodada-1/H3/candidatos/modelo-arvores/log_loss", 0.1234, "| Desenvolvimento, rodada 1 | 2021–2022 | 0", "| 0,123 |"),
    ("regras/rodadas/rodada-2/H3/regras/regra-8/geral/log_loss/valor", 0.3579, "| Desenvolvimento, rodada 2 | 2023–2024 | 0", "| 0,358 |"),
    ("prova/horizontes/H3/regras/regra-8/recortes/origem_da_orientacao/bloco/log_loss/valor", 0.4321, "| Bloco |", "| 0,432 |"),
    ("prova/horizontes/H3/modelo/medidas/recortes/ano/2026/log_loss/valor", 0.1987, "| 2026 | 2.222 | 0,1", "| 0,199 |"),
    ("ensaio/horizontes/H3/regras/regra-6/divergencia/ordenacao/proporcao_no_topo_de_1_pct", 0.1717, "| Desenvolvimento, 2023–2024 | Regra 6 |", "| 17,2% |"),
    ("prova/horizontes/H1/contra_cada_regra/regra-2/diferenca_de_log_loss/valor", -0.0456, "| −0,052 a −0,006 | 4,2% |", "| −0,046 |"),
    ("prova/horizontes/H3/modelo/medidas/placar/cobertura_do_intervalo_de_95/valor", 0.3141, "O intervalo do placar supõe", "31,4%"),
    ("base/prova/via_da_orientacao_por_ano_pct/2025/nenhuma", 71.23, "2. **A falta de orientação", "em 2025, 71,2%"),
    ("base/desenvolvimento/reconciliacao/pct_que_diverge_contando_perdidas", 0.456, "5. **Um limite", "0,46% no desenvolvimento"),
    ("prova/execucao/segundos", 1234.0, "| Duração |", "21 minutos"),
]


@pytest.mark.parametrize(("caminho", "valor", "linha", "esperado"), DIRIGIDAS, ids=[c[0] for c in DIRIGIDAS])
def test_numero_trocado_aparece_no_lugar_certo(arquivos, caminho, valor, linha, esperado):
    def achar(texto: str) -> list[str]:
        return [l for l in texto.splitlines() if linha in l]

    antes, depois = achar(_texto(arquivos)), achar(_texto(_trocar(arquivos, caminho, lambda _: valor)))
    assert depois and all(esperado in l for l in depois)
    assert not any(esperado in l for l in antes)


def test_numeros_com_virgula_sem_origem_nos_dados_sao_so_as_constantes(arquivos):
    """Com todos os números dos JSON trocados, só as constantes do protocolo ficam iguais no texto.

    São três trocas, com fatores sorteados: uma razão pode coincidir em uma delas, não nas três.
    """

    def outro(no, sorte: random.Random):
        if isinstance(no, dict):
            return {k: outro(v, sorte) for k, v in no.items()}
        if isinstance(no, list):
            return [outro(v, sorte) for v in no]
        if isinstance(no, bool) or not isinstance(no, (int, float)):
            return no
        return type(no)(no * sorte.uniform(1.04, 1.08))

    def numeros(texto: str) -> list[str]:
        return re.findall(r"\d+,\d+", texto)

    versoes = [numeros(_texto(a)) for a in (arquivos, *(outro(arquivos, random.Random(semente)) for semente in (7, 8, 9)))]
    iguais = {quatro[0] for quatro in zip(*versoes, strict=True) if len(set(quatro)) == 1}
    pequenos = {n for n in iguais if re.fullmatch(r"0,00\d", n)}  # 8% deles some no arredondamento; o teste campo a campo os cobre
    assert iguais - pequenos == {"0,693", "0,01", "1,52"}
