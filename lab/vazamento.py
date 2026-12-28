"""Teste de vazamento temporal: envenena o futuro e confere que nada muda.

Toda variável, regra simples ou modelo é uma função que recebe uma `Visao`.
`conferir` roda a função duas vezes para a mesma votação e o mesmo horizonte:
uma com a base verdadeira e outra com uma base em que tudo que só ficou
público a partir do corte foi adulterado. Se o resultado mudar, a função leu
o futuro.

O envenenamento só protege contra leitura além do corte. Ele não percebe uma
data pública errada: se uma linha diz que ficou pública antes do que ficou, o
veneno não a toca. Para isso existe `datas_adiantadas`, que confere, coluna a
coluna, que nenhuma data entregue pela visão é posterior à data pública da linha.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import contratos, tempo

_TROCA = {"Sim": "Não", "Não": "Sim"}
_DESLOCAMENTO = 7919


def _adulterar(serie: pd.Series) -> pd.Series:
    """Devolve a série com todo valor trocado por outro, do mesmo tipo."""
    if pd.api.types.is_bool_dtype(serie.dtype):
        return ~serie
    if pd.api.types.is_datetime64_any_dtype(serie.dtype):
        return serie + pd.Timedelta(days=4000)
    if pd.api.types.is_numeric_dtype(serie.dtype):
        return serie + _DESLOCAMENTO
    return serie.map(lambda v: _TROCA.get(v, "VENENO") if isinstance(v, str) else "VENENO").astype(serie.dtype)


def envenenar(tabelas: dict[str, pd.DataFrame], instante: pd.Timestamp, preservar_orientacao_de: str | None = None, alvo: str | None = None, horizonte: str | None = None) -> dict[str, pd.DataFrame]:
    """Devolve cópias das tabelas com o futuro adulterado.

    Em toda linha que só fica pública do corte em diante, todas as colunas que
    não são chave nem data pública recebem outro valor, e uma linha em cada
    duas é apagada (para pegar quem conta linhas futuras). No catálogo de
    votações, o mesmo vale para as votações que abrem do corte em diante,
    menos a que está sendo prevista.

    `preservar_orientacao_de`: votação cuja orientação o horizonte H3 entrega
    de propósito; essas linhas ficam intactas.
    """
    instante = pd.Timestamp(instante)
    saida = {}
    for nome in contratos.COM_DATA_PUBLICA:
        contrato = contratos.POR_NOME[nome]
        t = tabelas[nome].copy()
        futuro = np.array(t["publico_em"] >= instante, dtype=bool)
        adiar = futuro.copy()  # a data pública futura também é futuro: muda em toda linha, mesmo nas poupadas
        if nome in ("orientacoes", "orientacao_por_partido") and preservar_orientacao_de is not None:
            futuro &= np.array(t["id_votacao"] != preservar_orientacao_de, dtype=bool)
        relogio = tempo.PROPRIAS.get(nome)
        if relogio is not None and alvo is not None:
            # o que já estava registrado sobre a própria votação antes do corte é entrada legítima
            futuro &= ~np.array((t["id_votacao"] == alvo) & (t[relogio] < instante), dtype=bool)
        if futuro.any():
            intocaveis = set(contrato.chave) | {"publico_em", "data", "elegivel"}
            for coluna in t.columns:
                if coluna not in intocaveis:
                    t.loc[futuro, coluna] = _adulterar(t.loc[futuro, coluna])
            posicao = np.cumsum(futuro)
        if adiar.any():
            t.loc[adiar, "publico_em"] = t.loc[adiar, "publico_em"] + pd.Timedelta(days=4000)
        if futuro.any():
            t = t[~(futuro & (posicao % 2 == 0))]
        saida[nome] = t
    # Catálogo: tudo que abre do corte em diante é futuro. Das outras votações muda tudo
    # (inclusive dia e hora) e metade some; da votação que se prevê, em H1, muda o que só
    # se conhece quando ela abre.
    v = tabelas["votacoes"].copy()
    futuro = np.array(v["aberta_em"] >= instante, dtype=bool)
    do_alvo = np.array(v["id_votacao"] == alvo, dtype=bool)
    outras = futuro & ~do_alvo
    for coluna in v.columns:
        if coluna == "id_votacao":
            continue
        if outras.any():
            if pd.api.types.is_datetime64_any_dtype(v[coluna].dtype):
                # todas as futuras caem no mesmo dia distante: muda tanto a data de cada uma
                # quanto a contagem de dias com votação
                v.loc[outras, coluna] = pd.Timestamp("2200-01-01")
            else:
                v.loc[outras, coluna] = _adulterar(v.loc[outras, coluna])
        usos = {c.nome: c.uso for c in contratos.VOTACOES.colunas}
        if horizonte == "H1" and do_alvo.any() and usos[coluna] in ("abertura", "auditoria"):
            v.loc[do_alvo, coluna] = _adulterar(v.loc[do_alvo, coluna])
    posicao = np.cumsum(outras)
    saida["votacoes"] = v[~(outras & (posicao % 2 == 0))]
    return saida


def _iguais(a, b) -> bool:
    if isinstance(a, pd.DataFrame) and isinstance(b, pd.DataFrame):
        return a.reset_index(drop=True).equals(b.reset_index(drop=True))
    if isinstance(a, pd.Series) and isinstance(b, pd.Series):
        return a.equals(b)
    if isinstance(a, np.ndarray) and isinstance(b, np.ndarray):
        if a.shape != b.shape:
            return False
        try:
            return bool(np.array_equal(a, b, equal_nan=True))
        except TypeError:
            return a.tolist() == b.tolist()
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_iguais(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_iguais(x, y) for x, y in zip(a, b))
    try:
        if pd.isna(a) and pd.isna(b):
            return True
    except (TypeError, ValueError):
        pass
    return a == b


def conferir(tabelas: dict[str, pd.DataFrame], id_votacao: str, horizonte: str, funcao) -> bool:
    """Verdadeiro se `funcao(visao)` não muda quando o futuro é adulterado."""
    limpa = tempo.Base(tabelas).visao(id_votacao, horizonte)
    suja = tempo.Base(envenenar(tabelas, limpa.instante, id_votacao if horizonte == "H3" else None, alvo=id_votacao, horizonte=horizonte)).visao(id_votacao, horizonte)
    return _iguais(funcao(limpa), funcao(suja))


def datas_adiantadas(tabelas: dict[str, pd.DataFrame]) -> list[tuple[str, str, int]]:
    """Lista (tabela, coluna, linhas) em que uma data entregue pela visão é posterior à data pública da linha.

    Uma coluna assim carrega o futuro dentro de uma linha que a visão entrega.
    A lista tem de ser vazia.
    """
    achados = []
    for nome in tempo.tabelas_da_visao():
        if nome == "votacoes":
            continue  # o catálogo histórico recebe a data do encerramento na própria `Base`
        tabela = tabelas[nome]
        for coluna in tempo.colunas_visiveis(nome):
            if coluna == "publico_em" or not pd.api.types.is_datetime64_any_dtype(tabela[coluna].dtype):
                continue
            depois = int((tabela[coluna] > tabela["publico_em"]).sum())
            if depois:
                achados.append((nome, coluna, depois))
    return achados
