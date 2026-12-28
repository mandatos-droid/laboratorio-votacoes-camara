"""Teste de vazamento temporal: envenena o futuro e confere que nada muda.

Toda variável, regra simples ou modelo é uma função que recebe uma `Visao`.
`conferir` roda a função duas vezes para a mesma votação e o mesmo horizonte:
uma com a base verdadeira e outra com uma base em que tudo que só ficou
público a partir do corte foi adulterado. Se o resultado mudar, a função leu
o futuro.
"""
from __future__ import annotations

import pandas as pd

from . import contratos, tempo

_TROCA = {"Sim": "Não", "Não": "Sim"}


def _trocar(serie: pd.Series) -> pd.Series:
    return serie.map(lambda v: _TROCA.get(v, v) if isinstance(v, str) else v).astype(serie.dtype)


def envenenar(tabelas: dict[str, pd.DataFrame], instante: pd.Timestamp, preservar_orientacao_de: str | None = None) -> dict[str, pd.DataFrame]:
    """Devolve cópias das tabelas com o futuro adulterado.

    `preservar_orientacao_de`: votação cuja orientação o horizonte H3 entrega
    de propósito; essas linhas ficam intactas.
    """
    instante = pd.Timestamp(instante)
    saida = {"votacoes": tabelas["votacoes"]}
    for nome in contratos.COM_DATA_PUBLICA:
        t = tabelas[nome].copy()
        futuro = t["publico_em"] >= instante
        if nome in ("orientacoes", "orientacao_por_partido") and preservar_orientacao_de is not None:
            futuro &= t["id_votacao"] != preservar_orientacao_de
        if not futuro.any():
            saida[nome] = t
            continue
        if nome == "votos":
            t.loc[futuro, "voto"] = _trocar(t.loc[futuro, "voto"])
            t.loc[futuro, "escolha"] = _trocar(t.loc[futuro, "escolha"])
            t.loc[futuro, "partido"] = "VENENO"
        elif nome in ("orientacoes", "orientacao_por_partido"):
            t.loc[futuro, "orientacao"] = _trocar(t.loc[futuro, "orientacao"])
        elif nome == "resultados":
            t.loc[futuro, "aprovacao"] = 1 - t.loc[futuro, "aprovacao"]
            sim, nao = t.loc[futuro, "n_sim"].copy(), t.loc[futuro, "n_nao"].copy()
            t.loc[futuro, "n_sim"], t.loc[futuro, "n_nao"] = nao, sim
            t.loc[futuro, "descricao"] = "VENENO"
            t.loc[futuro, "classe_pela_descricao"] = "VENENO"
        elif nome == "eventos_de_mandato":
            t.loc[futuro, "situacao"] = "VENENO"
            t.loc[futuro, "partido"] = "VENENO"
        elif nome == "registros_previos":
            t.loc[futuro, "texto"] = "VENENO"
        elif nome == "sessoes":
            t.loc[futuro, "tipo"] = "VENENO"
        elif nome == "presencas":
            t = t[~futuro]
        saida[nome] = t
    return saida


def _iguais(a, b) -> bool:
    if isinstance(a, pd.DataFrame) and isinstance(b, pd.DataFrame):
        return a.reset_index(drop=True).equals(b.reset_index(drop=True))
    if isinstance(a, pd.Series) and isinstance(b, pd.Series):
        return a.equals(b)
    if hasattr(a, "tolist") and hasattr(b, "tolist"):
        return a.tolist() == b.tolist()
    return a == b or (a != a and b != b)


def conferir(tabelas: dict[str, pd.DataFrame], id_votacao: str, horizonte: str, funcao) -> bool:
    """Verdadeiro se `funcao(visao)` não muda quando o futuro é adulterado."""
    limpa = tempo.Base(tabelas).visao(id_votacao, horizonte)
    suja = tempo.Base(envenenar(tabelas, limpa.instante, id_votacao if horizonte == "H3" else None)).visao(id_votacao, horizonte)
    return _iguais(funcao(limpa), funcao(suja))
