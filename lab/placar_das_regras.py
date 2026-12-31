"""Mede as regras simples no desenvolvimento e grava `relatorios/regras.json`.

Percorre cada rodada e cada horizonte, pede as previsões a `lab.rodada`, mede cada
regra com `lab.medidas` e aponta a de menor log loss em cada horizonte, que é a régua
que um modelo terá de vencer (protocolo, seções 6 a 8). Só lê o desenvolvimento.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import pandas as pd

from . import lacre, medidas, regras, rodada
from .previsao import ARQUIVO_DAS_MEDIDAS, PASTA_DAS_PREVISOES, REGRAS_POR_HORIZONTE, RODADAS, Rodada
from .tempo import HORIZONTES, Base


def tabelas_de_desenvolvimento(captura: str, raiz: Path | str = "dados/canonico") -> dict[str, pd.DataFrame]:
    """As tabelas gravadas por `make base`. É por aqui que regra, variável, modelo e ensaio as recebem.

    Recusa captura de 2027 em diante (`lacre.exigir_captura_de_desenvolvimento`) e linha de fora
    do desenvolvimento (`lacre.exigir_desenvolvimento`).
    """
    lacre.exigir_captura_de_desenvolvimento(captura)
    pasta = Path(raiz) / captura / "desenvolvimento"
    arquivos = sorted(pasta.glob("*.parquet"))
    if not arquivos:
        raise FileNotFoundError(f"sem tabelas em {pasta}: rode `make base` antes")
    return lacre.exigir_desenvolvimento({arquivo.stem: pd.read_parquet(arquivo) for arquivo in arquivos})


def _log_loss(previsoes: pd.DataFrame) -> float:
    alvo = medidas.alvo_voto(previsoes)
    return medidas.log_loss(alvo["p_sim"].to_numpy(), (alvo["voto"] == "Sim").to_numpy().astype(int))


def medir_horizonte(base: Base, r: Rodada, horizonte: str) -> tuple[dict, pd.DataFrame]:
    """Medidas de cada regra do horizonte e a comparação de cada uma com a melhor."""
    numeros = REGRAS_POR_HORIZONTE[horizonte]
    previsoes = rodada.rodar(base, r, horizonte, [regra for regra in regras.REGRAS if regra.numero in numeros])
    por_metodo = {metodo: tabela.reset_index(drop=True) for metodo, tabela in previsoes.groupby("metodo", sort=True)}
    perdas = {metodo: _log_loss(tabela) for metodo, tabela in por_metodo.items()}
    melhor = min(perdas, key=lambda metodo: (perdas[metodo], metodo))
    dias = previsoes["dia"].nunique()
    saida = {
        "treino": list(r.treino),
        "teste": list(r.teste),
        "votacoes_de_teste": int(previsoes["id_votacao"].nunique()),
        "melhor_regra": melhor,
        "regras": {},
    }
    for metodo, tabela in por_metodo.items():
        resumo = medidas.resumo(tabela)
        resposta = tabela["regra_que_valeu"].value_counts().sort_index()
        resumo["quem_respondeu"] = {f"regra-{int(numero)}": int(n) for numero, n in resposta.items()}
        if metodo != melhor:
            # A comparação é pareada por dia de votação: com um dia só não há intervalo.
            resumo["contra_a_melhor"] = medidas.comparar(tabela, por_metodo[melhor]) if dias >= 2 else None
        saida["regras"][metodo] = resumo
    return saida, previsoes


def medir(
    base: Base,
    captura: str,
    rodadas: Sequence[Rodada] = RODADAS,
    horizontes: Sequence[str] = HORIZONTES,
    pasta_das_previsoes: Path | str | None = PASTA_DAS_PREVISOES,
) -> dict:
    saida: dict = {"captura": captura, "rodadas": {}}
    for r in rodadas:
        desta = saida["rodadas"][f"rodada-{r.numero}"] = {}
        for horizonte in horizontes:
            desta[horizonte], previsoes = medir_horizonte(base, r, horizonte)
            if pasta_das_previsoes is not None:
                rodada.gravar(previsoes, captura, r.numero, pasta=pasta_das_previsoes)
            del previsoes
    return saida


def gravar(saida: dict, destino: Path | str = ARQUIVO_DAS_MEDIDAS) -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return destino
