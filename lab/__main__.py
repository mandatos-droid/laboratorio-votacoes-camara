"""Linha de comando: `python -m lab base` refaz a base a partir dos arquivos públicos."""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd

from . import canonico, coleta, contratos, fontes, graficos, lacre, qualidade, relatorio

DADOS = Path("dados")
MANIFESTOS = Path("manifestos")
DOCS = Path("docs")
RELATORIOS = Path("relatorios")


def captura_padrao() -> str:
    existentes = sorted(MANIFESTOS.glob("captura-*.json"))
    return existentes[-1].stem.removeprefix("captura-") if existentes else date.today().isoformat()


def ids_de_deputados(pasta: Path) -> list[int]:
    """Deputados das legislaturas da base, mais qualquer um que apareça em voto."""
    cadastro = canonico.ler_csv(pasta / "deputados.csv", ["uri", "idLegislaturaInicial", "idLegislaturaFinal"])
    dentro = (cadastro["idLegislaturaInicial"].astype(int) <= max(fontes.LEGISLATURAS)) & (cadastro["idLegislaturaFinal"].astype(int) >= min(fontes.LEGISLATURAS))
    ids = set(cadastro.loc[dentro, "uri"].str.rsplit("/", n=1).str[-1].astype(int))
    ids |= set(canonico.ler_anual(pasta, "votacoesVotos", ["deputado_id"])["deputado_id"].dropna().astype(int))
    return sorted(ids)


def base(captura: str) -> dict:
    bruto = DADOS / "bruto" / captura
    canonica = DADOS / "canonico" / captura
    manifesto = MANIFESTOS / f"captura-{captura}.json"

    print(f"[1/5] coleta da captura {captura}")
    arquivos = coleta.coletar_arquivos(bruto)
    arquivos["deputados-historico.jsonl"] = coleta.coletar_historicos(ids_de_deputados(bruto), bruto / "deputados-historico.jsonl")
    mudaram: list[str] = []
    if manifesto.exists():
        mudaram = coleta.comparar_com_manifesto(manifesto, bruto)
        if mudaram:
            print(f"      ATENÇÃO: {len(mudaram)} arquivo(s) diferem do manifesto: {', '.join(mudaram[:8])}")
        else:
            print("      todos os arquivos conferem com o manifesto")
        registrados = json.loads(manifesto.read_text(encoding="utf-8"))["arquivos"]
    else:
        coleta.gravar_manifesto(manifesto, captura, arquivos)
        registrados = arquivos
        print(f"      manifesto novo: {manifesto}")

    print("[2/5] tabelas canônicas")
    tabelas = canonico.construir(bruto)
    desenvolvimento, prova = canonico.separar(tabelas)
    canonico.gravar(desenvolvimento, canonica / "desenvolvimento")
    canonico.gravar(prova, canonica / "prova")

    print("[3/5] medidas de qualidade")
    desenvolvimento = lacre.carregar_desenvolvimento(canonica)
    prova = lacre._prova_para_auditoria_estrutural(canonica)
    todos_os_eventos = pd.concat([desenvolvimento["eventos_de_mandato"], prova["eventos_de_mandato"]], ignore_index=True)
    medidas = {
        "captura": captura,
        "arquivos_que_mudaram_na_fonte": mudaram,
        "arquivos": {nome: {"bytes": meta["bytes"], "sha256": meta["sha256"]} for nome, meta in registrados.items()},
        "desenvolvimento": qualidade.estrutural(desenvolvimento, desenvolvimento["eventos_de_mandato"]),
        "prova": qualidade.estrutural(prova, todos_os_eventos),
        "comportamento": qualidade.comportamento(desenvolvimento),
    }
    medidas = json.loads(json.dumps(medidas, ensure_ascii=False))  # chaves viram texto: o que se grava é o que se usa
    RELATORIOS.mkdir(exist_ok=True)
    (RELATORIOS / "base.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    print("[4/5] gráficos")
    via = {int(a): v for lado in ("desenvolvimento", "prova") for a, v in medidas[lado]["via_da_orientacao_por_ano_pct"].items()}
    graficos.cobertura_da_orientacao(via, int(contratos.LACRE_INICIO[:4]), DOCS / "base-cobertura-da-orientacao.png")
    graficos.composicao_dos_votos(medidas["comportamento"]["composicao_sobre_o_universo_pct"], DOCS / "base-composicao-dos-votos.png")
    graficos.concordancia_com_orientacao({int(a): v for a, v in medidas["comportamento"]["concordancia_com_orientacao_pct"]["por_ano_e_via"].items()}, DOCS / "base-concordancia-com-orientacao.png")

    print("[5/5] documentos")
    (DOCS / "base.md").write_text(relatorio.relatorio_da_base(medidas), encoding="utf-8")
    (DOCS / "dicionario-de-dados.md").write_text(relatorio.dicionario(medidas), encoding="utf-8")

    rec = medidas["desenvolvimento"]["reconciliacao"], medidas["prova"]["reconciliacao"]
    print(f"pronto: {medidas['desenvolvimento']['votacoes']} votações no desenvolvimento, {medidas['prova']['votacoes']} na prova; diferem do placar oficial {rec[0]['pct_que_diverge']}% e {rec[1]['pct_que_diverge']}%")
    if rec[0]["parada"] or rec[1]["parada"]:
        raise SystemExit("PARADA 1 do protocolo: a base não reconcilia com a fonte")
    return medidas


def main() -> None:
    analisador = argparse.ArgumentParser(prog="python -m lab", description="Laboratório de votações da Câmara")
    comandos = analisador.add_subparsers(dest="comando", required=True)
    c = comandos.add_parser("base", help="coleta, tabelas canônicas, qualidade, dicionário e gráficos")
    c.add_argument("--captura", default=None, help="data da captura (AAAA-MM-DD). Padrão: a do manifesto mais recente; sem manifesto, hoje")
    args = analisador.parse_args()
    if args.comando == "base":
        base(args.captura or captura_padrao())


if __name__ == "__main__":
    main()
