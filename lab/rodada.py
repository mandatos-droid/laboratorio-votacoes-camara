"""Percurso de uma rodada: conta os grupos no treino, prevê o teste e só então junta o desfecho.

    rodar = prever (não vê desfecho de votação de teste) + juntar_desfecho

O desfecho entra por um caminho só, `desfechos`, que lê a tabela de votos
inteira pela `Base`, fora de qualquer visão. Ele é chamado em dois lugares: em
`contar_grupos`, para as votações de treino, e em `juntar_desfecho`, depois de
todas as previsões de teste existirem. Regra nenhuma recebe o que ele devolve.

A probabilidade de um grupo é (Sim + 1) / (Sim + Não + 2), contada no treino e
fixa durante o teste. O grupo de cada deputado, ao contrário, é recalculado a
cada votação de teste, com o passado que a visão daquela votação entrega.
"""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import fields
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from .previsao import COLUNAS_DA_PREVISAO, COLUNAS_DE_RECORTE, COLUNAS_DO_DESFECHO, DESCIDA_DA_REGRA_7, DESCIDA_DA_REGRA_8, PASTA_DAS_PREVISOES, REGRAS_POR_HORIZONTE, VOTOS_DO_ALVO, Regra, Rodada
from .regras import partido_atual
from .tempo import Base, Visao

COLUNAS = (*COLUNAS_DA_PREVISAO, "voto", *COLUNAS_DE_RECORTE, "orientacao")

# Regras que ficam fora da escada: nenhuma desce para elas, e cada uma entra na escada pelo
# degrau que o contrato indica em cada horizonte (protocolo, seções 6.2 e 6.4).
FORA_DA_ESCADA = {7: DESCIDA_DA_REGRA_7, 8: DESCIDA_DA_REGRA_8}

_DEPOIS_DE_TUDO = pd.Timestamp("2200-01-01")
_ORIGEM = {"direta": "partido", "federacao": "federação", "bloco_pelo_nome": "bloco", "bloco_por_documento": "bloco"}


class _VisaoUnica(Visao):
    """A mesma visão, que calcula quem está em exercício uma vez só e reaproveita entre as regras."""

    @cached_property
    def _exercicio(self) -> np.ndarray:
        ids = super().em_exercicio()
        ids.flags.writeable = False  # é compartilhado: uma regra não pode alterar o que a outra lê
        return ids

    def em_exercicio(self) -> np.ndarray:
        return self._exercicio


def _visao(base: Base, id_votacao: str, horizonte: str) -> Visao:
    visao = base.visao(id_votacao, horizonte)
    return _VisaoUnica(**{campo.name: getattr(visao, campo.name) for campo in fields(Visao)})


# ---------------------------------------------------------------------------------------
# Votações e desfechos
# ---------------------------------------------------------------------------------------


def votacoes_do_periodo(base: Base, periodo: tuple[str, str]) -> list[str]:
    """Votações elegíveis com dia de sessão no período, inclusive nas pontas, em ordem de abertura.

    A `Base` já tira do histórico as não elegíveis: o catálogo inteiro é a lista das elegíveis.
    """
    catalogo = base.ate("votacoes", _DEPOIS_DE_TUDO)
    dentro = catalogo["data"].between(pd.Timestamp(periodo[0]), pd.Timestamp(periodo[1]))
    return catalogo[dentro].sort_values(["data", "aberta_em", "id_votacao"])["id_votacao"].tolist()


def desfechos(base: Base, ids: Sequence[str]) -> pd.DataFrame:
    """O voto de cada deputado nas votações pedidas. É a única leitura de desfecho do percurso."""
    votos = base.ate("votos", _DEPOIS_DE_TUDO)
    return votos.loc[votos["id_votacao"].isin(ids), list(COLUNAS_DO_DESFECHO)].reset_index(drop=True)


# ---------------------------------------------------------------------------------------
# Percurso
# ---------------------------------------------------------------------------------------


def descida_em(horizonte: str) -> dict[int, int | None]:
    """Para qual regra cada uma desce quando não responde. A regra 1 não desce.

    As regras 1 a 6 formam a escada: cada uma desce para a de número imediatamente
    menor. As de `FORA_DA_ESCADA` descem para o degrau que o contrato indica. É o único
    lugar que sabe disso.
    """
    return {n: FORA_DA_ESCADA[n][horizonte] if n in FORA_DA_ESCADA else n - 1 or None for n in REGRAS_POR_HORIZONTE[horizonte]}


def _conferir_pedido(rodada: Rodada, horizonte: str, regras: Sequence[Regra]) -> list[Regra]:
    if pd.Timestamp(rodada.treino[1]) >= pd.Timestamp(rodada.teste[0]):
        raise ValueError("o treino tem de terminar antes do primeiro dia do teste")
    em_ordem = sorted(regras, key=lambda r: r.numero)
    numeros = [r.numero for r in em_ordem]
    fora = set(numeros) - set(REGRAS_POR_HORIZONTE[horizonte])
    if fora:
        raise ValueError(f"regra que não existe em {horizonte}: {sorted(fora)}")
    descida = descida_em(horizonte)
    faltam = {descida[n] for n in numeros} - {None} - set(numeros)
    if not numeros or faltam or len(set(numeros)) != len(numeros):
        raise ValueError(f"a descida precisa de toda regra para a qual outra desce, uma de cada; recebi {numeros}")
    return em_ordem


def _grupos(regras: Sequence[Regra], visao: Visao) -> pd.DataFrame:
    """Uma coluna por número de regra, uma linha por deputado em exercício."""
    exercicio = visao.em_exercicio()
    colunas = {}
    for regra in regras:
        serie = regra.grupos(visao)
        if not np.array_equal(serie.index.to_numpy(), exercicio):
            raise ValueError(f"a regra {regra.numero} não devolveu exatamente os deputados em exercício")
        colunas[regra.numero] = serie.to_numpy(dtype=object)
    return pd.DataFrame(colunas, index=pd.Index(exercicio, name="id_deputado"), dtype=object)


def contar_grupos(base: Base, ids: Sequence[str], horizonte: str, regras: Sequence[Regra]) -> pd.DataFrame:
    """Sim e Não que de fato ocorreram em cada grupo de cada regra, nas votações de treino.

    Índice (regra, grupo); colunas `sim`, `nao` e `p_sim`. Só entram os deputados
    a quem a própria regra deu sinal. Grupo sem nenhum Sim ou Não não aparece.
    """
    votos = desfechos(base, ids)
    votos = votos[votos["voto"].isin(VOTOS_DO_ALVO)]
    por_votacao = dict(list(votos.groupby("id_votacao")))
    soma: dict[tuple[int, str], list[int]] = {}
    for id_votacao in ids:
        grupos = _grupos(regras, _visao(base, id_votacao, horizonte))
        if id_votacao not in por_votacao:
            continue
        da_votacao = por_votacao[id_votacao]
        sim = pd.Series((da_votacao["voto"] == "Sim").to_numpy(dtype=bool), index=da_votacao["id_deputado"].to_numpy(dtype="int64"))
        comuns = grupos.index.intersection(sim.index)
        grupos, sim = grupos.loc[comuns], sim.loc[comuns].to_numpy()
        for numero in grupos.columns:
            rotulos = grupos[numero].to_numpy()
            for rotulo in {r for r in rotulos if r is not None}:
                do_grupo = rotulos == rotulo
                conta = soma.setdefault((numero, rotulo), [0, 0])
                conta[0] += int(sim[do_grupo].sum())
                conta[1] += int((~sim[do_grupo]).sum())
    chaves = sorted(soma)
    indice = pd.MultiIndex.from_tuples(chaves, names=["regra", "grupo"]) if chaves else pd.MultiIndex.from_arrays([[], []], names=["regra", "grupo"])
    contagem = pd.DataFrame([soma[c] for c in chaves], index=indice, columns=["sim", "nao"], dtype="int64")
    contagem["p_sim"] = (contagem["sim"] + 1) / (contagem["sim"] + contagem["nao"] + 2)
    return contagem


def descer(grupos: pd.DataFrame, contagem: pd.DataFrame, descida: dict[int, int | None]) -> dict[int, pd.DataFrame]:
    """Aplica a descida: para cada regra, o grupo, a probabilidade e a regra que valeu.

    Desce quem não tem sinal e quem caiu em grupo que o treino não viu. `descida`
    diz para qual regra, sempre de número menor: quando chega a vez de uma regra,
    a resposta daquela para a qual ela desce já está pronta.
    """
    saida = {}
    for numero in sorted(grupos.columns):
        p = contagem["p_sim"].xs(numero, level="regra").to_dict() if numero in contagem.index.get_level_values("regra") else {}
        proprio = grupos[numero].to_numpy()
        p_sim = np.array([p.get(g, np.nan) for g in proprio], dtype=float)
        vale = ~np.isnan(p_sim)
        atual = pd.DataFrame({"p_sim": p_sim, "grupo": proprio, "regra_que_valeu": numero}, index=grupos.index)
        if descida[numero] is not None:
            atual = atual.where(pd.Series(vale, index=grupos.index), saida[descida[numero]])
        elif not vale.all():
            raise ValueError("a regra 1 tem de responder sempre: o treino não tem nenhum voto Sim ou Não")
        saida[numero] = atual
    return saida


def _recortes(visao: Visao) -> dict[str, object]:
    """Recortes e orientação de cada deputado, pela mesma visão da previsão."""
    partido = partido_atual(visao)
    vazio = np.full(len(partido), None, dtype=object)
    origem, orientacao = vazio, vazio
    if visao.horizonte == "H3":
        linhas = visao.orientacao_por_partido_da_votacao().dropna(subset=["orientacao"])
        # Origem existe para qualquer orientação dada, inclusive Obstrução e Liberado; a coluna
        # `orientacao` só guarda Sim ou Não, que é onde existe o evento de divergir.
        origem = partido.map({p: _ORIGEM[via] for p, via in zip(linhas["partido"], linhas["via"])}).astype(object).fillna("nenhuma").to_numpy()
        so_direcao = linhas[linhas["orientacao"].isin(VOTOS_DO_ALVO)]
        orientacao = partido.map(dict(zip(so_direcao["partido"], so_direcao["orientacao"]))).to_numpy(dtype=object)
    return {
        "dia": pd.Timestamp(visao.alvo["data"]),
        "ano": int(visao.alvo["ano"]),
        "partido": partido.to_numpy(),
        "tipo_proposicao": visao.alvo["tipo_proposicao"],
        "origem_da_orientacao": origem,
        "orientacao": orientacao,
    }


def _prever_votacoes(base: Base, ids: Sequence[str], horizonte: str, regras: Sequence[Regra], contagem: pd.DataFrame) -> Iterator[pd.DataFrame]:
    descida = descida_em(horizonte)
    for id_votacao in ids:
        visao = _visao(base, id_votacao, horizonte)
        recortes = _recortes(visao)
        for numero, previsao in descer(_grupos(regras, visao), contagem, descida).items():
            yield previsao.reset_index().assign(id_votacao=id_votacao, metodo=f"regra-{numero}", **recortes)


def prever(base: Base, rodada: Rodada, horizonte: str, regras: Sequence[Regra]) -> pd.DataFrame:
    """Previsões das votações de teste, ainda sem o desfecho delas."""
    regras = _conferir_pedido(rodada, horizonte, regras)
    treino, teste = votacoes_do_periodo(base, rodada.treino), votacoes_do_periodo(base, rodada.teste)
    if not treino or not teste:
        raise ValueError(f"rodada {rodada.numero}: {len(treino)} votações de treino e {len(teste)} de teste")
    contagem = contar_grupos(base, treino, horizonte, regras)
    previsoes = pd.concat(_prever_votacoes(base, teste, horizonte, regras, contagem), ignore_index=True)
    previsoes["horizonte"] = horizonte
    textos = ["id_votacao", "horizonte", "metodo", "grupo", "partido", "tipo_proposicao", "origem_da_orientacao", "orientacao"]
    return previsoes.astype({**dict.fromkeys(textos, "str"), "id_deputado": "int64", "p_sim": float, "regra_que_valeu": "int64", "ano": "int64"})[[c for c in COLUNAS if c != "voto"]]


def juntar_desfecho(base: Base, previsoes: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta `voto` a previsões prontas. Quem não tem linha de voto fica vazio.

    Voto de quem não estava em exercício no corte não tem previsão e não aparece.
    """
    votos = desfechos(base, previsoes["id_votacao"].unique()).astype({"id_deputado": "int64"})
    return previsoes.merge(votos, on=["id_votacao", "id_deputado"], how="left", validate="many_to_one")[list(COLUNAS)]


def rodar(base: Base, rodada: Rodada, horizonte: str, regras: Sequence[Regra]) -> pd.DataFrame:
    """Uma linha por (votação de teste, deputado em exercício no corte, regra), com o desfecho.

    `regras` tem de trazer toda regra para a qual alguma das pedidas desce
    (`descida_em`), até a regra 1.
    """
    return juntar_desfecho(base, prever(base, rodada, horizonte, regras))


# ---------------------------------------------------------------------------------------
# Disco
# ---------------------------------------------------------------------------------------


def caminho(captura: str, rodada: int, horizonte: str, metodo: str, pasta: Path | str = PASTA_DAS_PREVISOES) -> Path:
    return Path(pasta) / captura / f"rodada-{rodada}" / horizonte / f"{metodo}.parquet"


def gravar(previsoes: pd.DataFrame, captura: str, rodada: int, pasta: Path | str = PASTA_DAS_PREVISOES) -> list[Path]:
    """Grava um arquivo por horizonte e método, conforme `lab/previsao.py`."""
    if list(previsoes.columns) != list(COLUNAS):
        raise ValueError(f"colunas fora do contrato: {list(previsoes.columns)}")
    gravados = []
    for (horizonte, metodo), parte in previsoes.groupby(["horizonte", "metodo"], sort=True):
        destino = caminho(captura, rodada, horizonte, metodo, pasta)
        destino.parent.mkdir(parents=True, exist_ok=True)
        parte.reset_index(drop=True).to_parquet(destino, index=False)
        gravados.append(destino)
    return gravados


def ler(captura: str, rodada: int, horizonte: str, metodo: str, pasta: Path | str = PASTA_DAS_PREVISOES) -> pd.DataFrame:
    return pd.read_parquet(caminho(captura, rodada, horizonte, metodo, pasta))
