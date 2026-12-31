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
    return {"log_loss": _iv(ll), "brier": _iv(ll / 3), "acuracia": _iv(1 - ll / 2), "erro_de_calibracao": _iv(ll / 20), "votos": votos, "votacoes": 21, "dias": 13, "taxa_de_sim": 0.587}


def _metodo(ll: float) -> dict:
    return {
        "geral": _geral(ll),
        "curva_de_calibracao": [{"p_media": (i + 0.5) / 10, "frequencia": (i + 0.4) / 10} for i in range(10)],
        "recortes": {
            "ano": {"2025": _geral(ll + 0.041, 3210), "2026": _geral(ll - 0.043, 2222)},
            "partido": {"GRANDE": _geral(ll, 3000), "MEDIO": _geral(1.1 - ll, 1700), "PEQUENO": {**_geral(1.1 - ll, 19), "dias": 1, "log_loss": {"valor": 1.1 - ll, "intervalo": None}}},
            "tipo_proposicao": {"PL": _geral(ll, 4000), "XYZ": _geral(ll + 0.02, 333)},
            "origem_da_orientacao": {o: _geral(ll + 0.017 * i, 1111 + 113 * i) for i, o in enumerate(("partido", "federação", "bloco", "nenhuma"))},
        },
        "divergencia": {"votos": 2718, "log_loss": _iv(ll / 1.7), "brier": _iv(ll / 5.3), "probabilidade_media_de_divergir": 0.111 + ll / 10, "taxa_de_divergencia": 0.123, "ordenacao": {"divergencias": 334, "proporcao_no_topo_de_1_pct": 0.9 - ll, "proporcao_nos_n_primeiros": 0.8 - ll, "proporcao_no_topo_de_10_pct": 0.7 - ll}},
        "placar": {"votos_por_votacao": 311.0, "erro_absoluto_medio": _iv(50 * ll, 3.3), "cobertura_do_intervalo_de_95": _iv(0.6 - ll / 2), "largura_media_do_intervalo": 44 * ll},
        "votacoes_disputadas": {"medidas": _geral(ll + 0.1, 987)},
    }  # fmt: skip


def _par(horizonte: str, regra: str, ll: float, ll_regra: float) -> dict:
    d = ll - ll_regra
    return {
        "metodo": MODELO[horizonte], "referencia": regra, "log_loss": {"metodo": ll, "referencia": ll_regra}, "reducao_percentual": -100 * d / ll_regra,
        "diferenca_de_log_loss": _iv(d, 0.023), "erro_de_calibracao": {"metodo": ll_regra / 25, "referencia": ll_regra / 20}, "veredito": "não vence",
    }  # fmt: skip


def _alinhar(arquivos: dict) -> dict:
    """Refaz os números que o gerador confere entre si: totais, erro de calibração e tamanho da base."""
    for lado in ("prova", "ensaio"):
        for h, bloco in arquivos[lado]["horizontes"].items():
            for metodo in (bloco["modelo"]["medidas"], *bloco["regras"].values()):
                anos, origens = (metodo["recortes"][r] for r in ("ano", "origem_da_orientacao"))
                if h == "H3":
                    anos["2025"]["votos"] = sum(o["votos"] for o in origens.values()) - anos["2026"]["votos"]
                metodo["geral"]["votos"] = sum(a["votos"] for a in anos.values())
            c = bloco["comparacao"]
            for metodo, nome in ((bloco["modelo"]["medidas"], "metodo"), (bloco["regras"][c["referencia"]], "referencia")):
                metodo["geral"]["erro_de_calibracao"]["valor"] = c["erro_de_calibracao"][nome]
    prova = arquivos["base"]["prova"]
    prova["votacoes"] = prova["reconciliacao"]["nao_elegiveis"] + arquivos["prova"]["horizontes"]["H3"]["modelo"]["medidas"]["geral"]["votacoes"]
    return arquivos


def _bloco(horizonte: str, teste: list[str]) -> dict:
    ll = {"H1": 0.655, "H2": 0.645, "H3": 0.311}[horizonte]
    perdas = {f"regra-{n}": 0.69 - 0.003 * n for n in REGRAS[horizonte]} | {MELHOR[horizonte]: {"H1": 0.640, "H2": 0.621, "H3": 0.402}[horizonte]}
    contra = {r: _par(horizonte, r, ll, v) for r, v in perdas.items()}
    return {
        "treino": TREINO, "teste": teste, "votacoes_de_teste": 21, "comparacao": copy.deepcopy(contra[MELHOR[horizonte]]), "contra_cada_regra": contra, "veredito": "não vence", "referencia": {"metodo": MELHOR[horizonte]},
        "log_loss_absoluto": {m: {"log_loss": v} for m, v in {MODELO[horizonte]: ll, **perdas}.items()},
        "modelo": {"metodo": MODELO[horizonte], "medidas": _metodo(ll)}, "regras": {r: _metodo(v) for r, v in perdas.items()},
    }  # fmt: skip


def _julgar(arquivos: dict, horizonte: str, veredito: str, intervalo=None, reducao=None, erro=None) -> None:
    c = arquivos["prova"]["horizontes"][horizonte]["comparacao"]
    c["veredito"] = arquivos["prova"]["vereditos"][horizonte] = arquivos["prova"]["horizontes"][horizonte]["veredito"] = veredito
    if intervalo:
        c["diferenca_de_log_loss"]["intervalo"] = list(intervalo)
    if reducao is not None:
        c["reducao_percentual"] = reducao
    if erro:
        c["erro_de_calibracao"] = {"metodo": erro[0], "referencia": erro[1]}
    _alinhar(arquivos)


@pytest.fixture()
def arquivos() -> dict:
    """H1 inclui zero, H2 favorece a regra, H3 vence com relevância."""
    rodadas = {"rodada-1": (["2019-01-01", "2020-12-31"], ["2021-01-01", "2022-12-31"], 0.211), "rodada-2": (["2019-01-01", "2022-12-31"], ["2023-01-01", "2024-12-31"], 0.251)}
    lado = lambda anos, x: {"via_da_orientacao_por_ano_pct": {a: {"nenhuma": x + 1.7 * i} for i, a in enumerate(anos)}, "reconciliacao": {"pct_que_diverge_contando_perdidas": x / 10, "pct_que_diverge_contando_todas": x / 5, "nao_elegiveis": 3}, "dias": 17}  # noqa: E731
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
    marca = saida["aberta"]
    marca |= {"captura": saida["prova"]["captura"], "versoes": saida["prova"]["versoes"], "correcao": None}
    marca["tentativas"][0]["inicio"] = saida["prova"]["execucao"]["inicio"]
    saida["prova"]["abertura"] = copy.deepcopy(marca)
    del saida["prova"]["abertura"]["tentativas"][0]["fim"]  # o fim só existe depois de o resultado ser gravado
    _julgar(saida, "H3", rp.COM)
    return saida


def _ligados(arquivos: dict, caminho: str) -> list[str]:
    """Os outros lugares de `prova.json` em que o mesmo log loss ou erro de calibração aparece."""
    achado = re.fullmatch(r"prova/horizontes/(H\d)/(.+)", caminho)
    if not achado:
        return [caminho]
    h, resto = achado.groups()
    bloco = f"prova/horizontes/{h}"
    grupos = []
    for metodo, lado in ((MODELO[h], "metodo"), *((f"regra-{n}", "referencia") for n in REGRAS[h])):
        onde = "modelo/medidas" if lado == "metodo" else f"regras/{metodo}"
        iguais = [f"log_loss_absoluto/{metodo}/log_loss", f"{onde}/geral/log_loss/valor"]
        if lado == "referencia":
            iguais.append(f"contra_cada_regra/{metodo}/log_loss/referencia")
        if lado == "metodo" or metodo == MELHOR[h]:
            iguais.append(f"comparacao/log_loss/{lado}")
            grupos.append([f"{onde}/geral/erro_de_calibracao/valor", f"comparacao/erro_de_calibracao/{lado}"])
        grupos.append(iguais)
    return next(([f"{bloco}/{c}" for c in g] for g in grupos if resto in g), [caminho])


def _trocar_ligados(arquivos: dict, caminho: str, mudar) -> dict:
    for lugar in _ligados(arquivos, caminho):
        arquivos = _trocar(arquivos, lugar, mudar)
    return arquivos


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


def test_os_graficos_versionados_sao_os_que_o_codigo_gera(tmp_path):
    """Byte a byte. Só vale com a fonte dos gráficos versionados: outra fonte muda o desenho, e não os números."""
    from matplotlib import font_manager, rcParams

    if "Inter" not in Path(font_manager.findfont(rcParams["font.family"][0])).name:
        pytest.skip("os gráficos versionados usam a fonte Inter, que esta máquina não tem configurada")
    rp.gravar(RELATORIOS, tmp_path)
    assert [nome for nome in IMAGENS if (tmp_path / nome).read_bytes() != (DOCS / nome).read_bytes()] == []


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
    resposta = "**Resposta.** O modelo só venceu a melhor regra simples depois das orientações das bancadas. Na véspera e na abertura da votação"
    assert f"{resposta}, ele tem log loss menor que o de regras mais fracas, mas não vence a melhor.\n" in _texto(arquivos)
    for contra in arquivos["prova"]["horizontes"]["H1"]["contra_cada_regra"].values():
        contra["diferenca_de_log_loss"]["intervalo"] = [-0.1, 0.1]  # em H1, nenhuma regra é superada
    assert f"{resposta}, não.\n" in _texto(arquivos)
    _julgar(arquivos, "H3", rp.NAO, (-0.1, 0.1))
    assert "Em nenhum dos três momentos" in _texto(arquivos)
    assert "O ganho medido é de qualidade" not in _texto(arquivos)
    for h in REGRAS:
        _julgar(arquivos, h, rp.COM, (-0.1, -0.05), 8.0, (0.01, 0.01))
    assert "Nos três momentos o modelo venceu" in _texto(arquivos)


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


def _selar(arquivos: dict, raiz: Path) -> Path:
    """Projeto mínimo em disco, com a marca de abertura de acordo com os arquivos que ela cita."""
    for pasta in ("relatorios", "docs", "manifestos"):
        (raiz / pasta).mkdir(exist_ok=True)
    marca, na_prova = arquivos["aberta"], arquivos["prova"]["abertura"]
    registro, manifesto = f"Método: `{marca['commit_congelado']}`; manifesto `{'a' * 64}`.\n", '{"arquivos": {}}'
    (raiz / rp.REGISTRO).write_text(registro, encoding="utf-8")
    (raiz / f"manifestos/captura-{marca['captura']}.json").write_text(manifesto, encoding="utf-8")
    marca["sha256_do_registro"] = na_prova["sha256_do_registro"] = hashlib.sha256(registro.encode()).hexdigest()
    marca["sha256_do_manifesto"] = na_prova["sha256_do_manifesto"] = hashlib.sha256(manifesto.encode()).hexdigest()
    return _gravar_json(arquivos, raiz)


def _gravar_json(arquivos: dict, raiz: Path) -> Path:
    """Grava os JSON e refaz só o selo de `prova.json`."""
    prova = json.dumps(arquivos["prova"])
    arquivos["aberta"]["tentativas"][-1]["fim"]["sha256_do_resultado"] = hashlib.sha256(prova.encode()).hexdigest()
    for nome, arquivo in rp.ARQUIVOS.items():
        (raiz / "relatorios" / arquivo).parent.mkdir(exist_ok=True)
        (raiz / "relatorios" / arquivo).write_text(prova if nome == "prova" else json.dumps(arquivos[nome]), encoding="utf-8")
    return raiz / "relatorios"


def test_grava_tudo_ou_nada(arquivos, tmp_path):
    pasta, docs = _selar(arquivos, tmp_path), tmp_path / "saida"
    docs.mkdir()
    destino = rp.gravar(pasta, docs, tmp_path)
    assert sorted(a.name for a in docs.iterdir()) == sorted([rp.DOCUMENTO, *IMAGENS])
    antes = destino.read_bytes()
    assert rp.gravar(pasta, docs, tmp_path).read_bytes() == antes
    (pasta / "prova.json").write_text(json.dumps(arquivos["prova"], indent=1), encoding="utf-8")
    with pytest.raises(rp.RelatorioRecusado, match=r"relatorios/prova\.json não é o que a marca .*SHA-256"):
        rp.gravar(pasta, docs, tmp_path)
    (pasta / "experimento-1/base.json").unlink()
    with pytest.raises(rp.RelatorioRecusado, match="falta o arquivo"):
        rp.gravar(pasta, docs, tmp_path)
    assert destino.read_bytes() == antes


# --- travas: a marca de abertura ---------------------------------------------------------


@pytest.mark.parametrize("campo", ["captura", "commit_congelado", "sha256_do_registro", "sha256_do_manifesto", "versoes", "correcao"])
@pytest.mark.parametrize("lado", ["aberta", "prova"])
def test_marca_que_discorda_de_prova_json_e_recusada(arquivos, tmp_path, campo, lado):
    pasta = _selar(arquivos, tmp_path)
    rp.carregar(pasta, tmp_path)
    (arquivos["aberta"] if lado == "aberta" else arquivos["prova"]["abertura"])[campo] = "0" * 40
    _gravar_json(arquivos, tmp_path)
    with pytest.raises(rp.RelatorioRecusado, match=rf"discordam em `abertura\.{campo}`"):
        rp.carregar(pasta, tmp_path)


def test_marca_com_outra_tentativa_ou_outro_registro_e_recusada(arquivos, tmp_path):
    pasta = _selar(arquivos, tmp_path)
    arquivos["aberta"]["tentativas"][0]["inicio"] = "2031-02-04T11:00:00-03:00"
    _gravar_json(arquivos, tmp_path)
    with pytest.raises(rp.RelatorioRecusado, match=r"abertura\.tentativas"):
        rp.carregar(pasta, tmp_path)
    arquivos["aberta"]["registro"] = arquivos["prova"]["abertura"]["registro"] = "docs/outro.md"
    _gravar_json(arquivos, tmp_path)
    with pytest.raises(rp.RelatorioRecusado, match="docs/outro.md"):
        rp.carregar(pasta, tmp_path)


@pytest.mark.parametrize("campo", ["captura", "versoes"])
def test_procedencia_do_resultado_diferente_da_marca_e_recusada(arquivos, tmp_path, campo):
    pasta = _selar(arquivos, tmp_path)
    arquivos["prova"][campo] = "outra"
    _gravar_json(arquivos, tmp_path)
    with pytest.raises(rp.RelatorioRecusado, match="a captura ou as versões"):
        rp.carregar(pasta, tmp_path)


@pytest.mark.parametrize("qual", ["registro", "manifesto"])
def test_registro_ou_manifesto_alterado_e_recusado(arquivos, tmp_path, qual):
    pasta = _selar(arquivos, tmp_path)
    caminho = tmp_path / (rp.REGISTRO if qual == "registro" else f"manifestos/captura-{arquivos['aberta']['captura']}.json")
    caminho.write_text(caminho.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(rp.RelatorioRecusado, match=f"{caminho.name} não é o que a marca de abertura registra"):
        rp.carregar(pasta, tmp_path)
    caminho.unlink()
    with pytest.raises(rp.RelatorioRecusado, match="falta o arquivo"):
        rp.carregar(pasta, tmp_path)


def test_commit_congelado_que_o_registro_nao_cita_e_recusado(arquivos, tmp_path):
    pasta = _selar(arquivos, tmp_path)
    arquivos["aberta"]["commit_congelado"] = arquivos["prova"]["abertura"]["commit_congelado"] = "0" * 40
    _gravar_json(arquivos, tmp_path)
    with pytest.raises(rp.RelatorioRecusado, match="commit congelado"):
        rp.carregar(pasta, tmp_path)


# --- travas: `prova.json` contra ele mesmo -----------------------------------------------


@pytest.mark.parametrize("h", REGRAS)
def test_o_mesmo_numero_em_dois_lugares_tem_de_concordar(arquivos, h):
    _texto(arquivos)
    bloco = f"prova/horizontes/{h}"
    for metodo in (MODELO[h], MELHOR[h], "regra-1"):
        for lugar in _ligados(arquivos, f"{bloco}/log_loss_absoluto/{metodo}/log_loss"):
            with pytest.raises(rp.RelatorioRecusado, match=f"o log loss de .* em {h} não é o mesmo"):
                _texto(_trocar(arquivos, lugar, lambda v: v + 0.0001))
    for lado in ("metodo", "referencia"):
        with pytest.raises(rp.RelatorioRecusado, match=f"o erro de calibração de .* em {h} não é o mesmo"):
            _texto(_trocar(arquivos, f"{bloco}/comparacao/erro_de_calibracao/{lado}", lambda v: v + 0.0001))


def test_a_referencia_tem_de_ser_a_regra_de_menor_log_loss(arquivos):
    # o caso da revisão: H2 contra a regra 4, com tudo o mais ajustado, anunciava vitória
    bloco = arquivos["prova"]["horizontes"]["H2"]
    bloco["comparacao"], bloco["referencia"]["metodo"] = copy.deepcopy(bloco["contra_cada_regra"]["regra-4"]), "regra-4"
    _julgar(arquivos, "H2", rp.SEM, (-0.05, -0.01), 3.0)
    with pytest.raises(rp.RelatorioRecusado, match="a referência de H2 .* é a regra-4, e a regra de menor log loss é a regra-7"):
        _texto(arquivos)


@pytest.mark.parametrize("lugar", ["vereditos/H3", "horizontes/H3/veredito", "horizontes/H3/comparacao/veredito"])
def test_o_veredito_tem_de_ser_o_mesmo_em_todo_lugar(arquivos, lugar):
    with pytest.raises(rp.RelatorioRecusado, match="o veredito de H3 .* não é o mesmo"):
        _texto(_trocar(arquivos, f"prova/{lugar}", lambda _: rp.SEM))


@pytest.mark.parametrize("lugar", ["modelo/metodo", "referencia/metodo"])
def test_a_comparacao_tem_de_ser_a_do_horizonte(arquivos, lugar):
    with pytest.raises(rp.RelatorioRecusado, match="não é entre o modelo e a referência"):
        _texto(_trocar(arquivos, f"prova/horizontes/H1/{lugar}", lambda _: "regra-1"))


def test_totais_que_nao_fecham_sao_recusados(arquivos):
    medidas_h3 = "prova/horizontes/H3/modelo/medidas/recortes"
    for caminho, mensagem in ((f"{medidas_h3}/origem_da_orientacao/nenhuma/votos", "não somam"), (f"{medidas_h3}/ano/2026/votos", "não somam"), ("base/prova/votacoes", "a conta não fecha")):
        with pytest.raises(rp.RelatorioRecusado, match=mensagem):
            _texto(_trocar(arquivos, caminho, lambda v: v + 1))


# --- os textos que mudam com os números --------------------------------------------------


def test_partidos_e_tipos_em_que_o_modelo_fica_atras(arquivos):
    texto = _texto(arquivos)
    assert "maior que o da regra 8** em 2 de 3 partidos (MEDIO e PEQUENO; 1.719 votos) e em 0 de 2 tipos de proposição." in texto
    linhas = {l.split(" | ")[0]: l for l in texto.splitlines() if l.startswith(("| GRANDE", "| MEDIO", "| PEQUENO", "| XYZ"))}
    assert [n for n, l in linhas.items() if l.endswith("| **Sim** |")] == ["| MEDIO", "| PEQUENO"]
    assert linhas["| PEQUENO"].count("| – |") == 2  # um dia só: sem intervalo
    del arquivos["prova"]["horizontes"]["H3"]["regras"]["regra-8"]["recortes"]["partido"]["MEDIO"]
    with pytest.raises(rp.RelatorioRecusado, match="não têm os mesmos grupos"):
        _texto(arquivos)


def test_o_lado_que_mais_ocorre_da_o_ponto_de_comparacao(arquivos):
    medidas_h1 = arquivos["prova"]["horizontes"]["H1"]["modelo"]["medidas"]["geral"]
    assert "| H1 | Dizer sempre Sim | 58,7% | – | – |" in _texto(arquivos)
    medidas_h1["taxa_de_sim"], medidas_h1["acuracia"]["valor"] = 0.31, 0.691
    texto = _texto(arquivos)
    assert "| H1 | Dizer sempre Não | 69,0% | – | – |" in texto
    assert "O acerto do modelo, 69,1%, é praticamente o de dizer sempre Não, 69,0%." in texto
    medidas_h1["acuracia"]["valor"] = 0.75
    assert "O modelo acerta 75,0% dos votos; dizer sempre Não acerta 69,0%." in _texto(arquivos)


def test_disputadas_dizem_se_os_intervalos_se_sobrepoem(arquivos):
    disputadas = arquivos["prova"]["horizontes"]["H3"]["modelo"]["medidas"]["votacoes_disputadas"]["medidas"]["log_loss"]
    disputadas["intervalo"] = [0.40, 0.48]  # o da regra 8 vai de 0,471 a 0,533
    assert "não fica estabelecida" in _texto(arquivos)
    disputadas["intervalo"] = [0.40, 0.46]
    assert "não se sobrepõem" in _texto(arquivos) and "não fica estabelecida" not in _texto(arquivos)


# --- (d) os números saem dos JSON --------------------------------------------------------


def test_todo_numero_lido_aparece_no_texto(arquivos):
    """Troca um por um os números lidos: o texto tem de mudar, ou o número está sendo ignorado."""
    original, trocados = _texto(arquivos), 0
    for caminho in _lidos(arquivos):
        valor = rp.Dados(arquivos)(caminho)
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            continue
        # a melhor regra tem de continuar a melhor: o log loss dela só pode descer
        da_referencia = any(lugar.endswith("comparacao/log_loss/referencia") for lugar in _ligados(arquivos, caminho))
        if da_referencia:
            assert _texto(_trocar_ligados(arquivos, caminho, lambda v: v * 0.97)) != original, caminho
            trocados += 1
            continue
        novo = _trocar_ligados(arquivos, caminho, lambda v: v + 7 if isinstance(v, int) else v * 1.15 + (0.002 if v > 0 else -0.002))
        try:
            assert _texto(novo) != original, caminho
        except rp.RelatorioRecusado as erro:  # número conferido contra outro: some os totais e a base
            um_dia_so = caminho.endswith("PEQUENO/dias")  # com mais de um dia, o intervalo passa a ser exigido
            assert um_dia_so or "não somam" in str(erro) or "não fecha" in str(erro), caminho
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
    ("prova/horizontes/H3/modelo/medidas/placar/cobertura_do_intervalo_de_95/valor", 0.3141, "O intervalo previsto deveria", "31,4%"),
    ("base/prova/via_da_orientacao_por_ano_pct/2025/nenhuma", 71.23, "2. **A falta de orientação", "em 2025, 71,2%"),
    ("base/desenvolvimento/reconciliacao/pct_que_diverge_contando_perdidas", 0.456, "5. **Um limite", "0,46% no desenvolvimento"),
    ("prova/execucao/segundos", 1234.0, "| Duração |", "21 minutos"),
]


@pytest.mark.parametrize(("caminho", "valor", "linha", "esperado"), DIRIGIDAS, ids=[c[0] for c in DIRIGIDAS])
def test_numero_trocado_aparece_no_lugar_certo(arquivos, caminho, valor, linha, esperado):
    def achar(texto: str) -> list[str]:
        return [l for l in texto.splitlines() if linha in l]

    antes, depois = achar(_texto(arquivos)), achar(_texto(_trocar_ligados(arquivos, caminho, lambda _: valor)))
    assert depois and all(esperado in l for l in depois)
    assert not any(esperado in l for l in antes)


def test_numeros_com_virgula_sem_origem_nos_dados_sao_so_as_constantes(arquivos):
    """Com todos os números dos JSON trocados, só as constantes do protocolo ficam iguais no texto.

    São três trocas, com fatores sorteados: uma razão pode coincidir em uma delas, não nas três.
    """

    def outro(no, sorte: random.Random, fatores: dict):
        if isinstance(no, dict):
            return {k: outro(v, sorte, fatores) for k, v in no.items()}
        if isinstance(no, list):
            return [outro(v, sorte, fatores) for v in no]
        if isinstance(no, bool) or not isinstance(no, (int, float)):
            return no
        fator = fatores.setdefault(no, sorte.uniform(1.04, 1.06))  # números iguais continuam iguais
        return type(no)(no * fator)

    def numeros(texto: str) -> list[str]:
        return re.findall(r"\d+,\d+", texto)

    versoes = [numeros(_texto(a)) for a in (arquivos, *(_alinhar(outro(arquivos, random.Random(semente), {})) for semente in (7, 8, 9)))]
    iguais = {quatro[0] for quatro in zip(*versoes, strict=True) if len(set(quatro)) == 1}
    pequenos = {n for n in iguais if re.fullmatch(r"0,00\d", n)}  # 8% deles some no arredondamento; o teste campo a campo os cobre
    assert iguais - pequenos == {"0,693", "0,01", "1,52"}
