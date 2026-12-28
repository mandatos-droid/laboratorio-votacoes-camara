"""As seis regras simples do protocolo (seções 6 e 6.1).

Cada regra só separa os deputados em exercício em grupos. A probabilidade de
Sim de cada grupo é contada no treino por `lab/rodada.py`, igual para todas.
Onde a regra devolve `SEM_SINAL`, vale a de número imediatamente menor.

As regras leem apenas a visão recebida. Nenhuma lê o desfecho, a descrição ou a
classe do objeto da votação que se prevê.

Leituras adotadas onde a seção 6.1 não entra em detalhe:

- Partido atual é o do último evento de mandato público no corte, e não o da
  linha do voto, que ainda não existe. "S.PART." (sem partido) não é partido:
  o deputado não tem sinal nas regras 3 e 6.
- O histórico do partido (regra 3) são os votos dados por quem estava nele no
  momento do voto. Sigla que mudou de nome ou nasceu de fusão começa do zero.
- A faixa inclui o limite de baixo e exclui o de cima: 10% cai em "10-20%". A
  última inclui 100%. A conta é em inteiros, sem arredondamento.
- Regra 4: "última" é a que encerrou por último. "Outro registro" é ter linha
  de voto que não seja Sim nem Não; "sem voto" é não ter linha.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .previsao import SEM_SINAL, VOTOS_DO_ALVO, Regra
from .tempo import HORIZONTES, ErroDeHorizonte, Visao, partido_em

FAIXAS = 10  # de dez pontos percentuais; fixo por convenção (protocolo, seção 6.1)
MINIMO_DE_VOTOS = 20  # Sim ou Não anteriores; fixo por convenção (protocolo, seção 6.1)
SEM_PARTIDO = "S.PART."


def partido_atual(visao: Visao) -> pd.Series:
    """Partido de cada deputado em exercício, pelo último evento de mandato já público."""
    partidos = partido_em(visao.tabela("eventos_de_mandato")).astype(object)
    partidos = partidos.reindex(_indice(visao))
    return partidos.where(partidos.notna(), None).rename("partido")


def _indice(visao: Visao) -> pd.Index:
    return pd.Index(visao.em_exercicio(), name="id_deputado")


def _rotulos(visao: Visao, valores) -> pd.Series:
    """Série de rótulos no índice do contrato, com `SEM_SINAL` onde o valor é vazio."""
    serie = pd.Series(valores, index=_indice(visao), dtype=object, name="grupo")
    return serie.where(serie.notna(), SEM_SINAL)


def faixa(sim: int, total: int) -> str | None:
    """Rótulo da faixa da taxa de Sim, ou `SEM_SINAL` com menos votos que o mínimo."""
    if total < MINIMO_DE_VOTOS:
        return SEM_SINAL
    numero = min(FAIXAS * int(sim) // int(total), FAIXAS - 1)
    passo = 100 // FAIXAS
    return f"{numero * passo}-{(numero + 1) * passo}%"


def _faixa_por(chave: pd.Series, escolha: pd.Series) -> pd.Series:
    """Faixa da taxa de Sim de cada valor da chave, só com votos Sim ou Não."""
    # Duas comparações e uma soma por inteiro: roda milhares de vezes sobre a tabela de votos inteira.
    codigos, valores = pd.factorize(chave)
    e_sim, e_nao = ((escolha == valor).to_numpy(dtype=bool) & (codigos >= 0) for valor in VOTOS_DO_ALVO)
    sim = np.bincount(codigos[e_sim], minlength=len(valores))
    nao = np.bincount(codigos[e_nao], minlength=len(valores))
    return pd.Series([faixa(s, s + n) for s, n in zip(sim, nao)], index=valores, dtype=object)


class _RegraBase:
    numero: int
    horizonte: str
    nome: str

    def _exigir_horizonte(self, visao: Visao) -> None:
        if HORIZONTES.index(visao.horizonte) < HORIZONTES.index(self.horizonte):
            raise ErroDeHorizonte(f"a regra {self.numero} só existe a partir de {self.horizonte}")


class TaxaDoPeriodo(_RegraBase):
    numero, horizonte, nome = 1, "H1", "Taxa de Sim do período anterior"

    def grupos(self, visao: Visao) -> pd.Series:
        return _rotulos(visao, "todos")


class HistoricoDoDeputado(_RegraBase):
    numero, horizonte, nome = 2, "H1", "Histórico do deputado"

    def grupos(self, visao: Visao) -> pd.Series:
        votos = visao.tabela("votos")
        por_deputado = _faixa_por(votos["id_deputado"], votos["escolha"])
        return _rotulos(visao, por_deputado.reindex(_indice(visao)).to_numpy())


class HistoricoDoPartidoPorTipo(_RegraBase):
    numero, horizonte, nome = 3, "H1", "Histórico do partido por tipo de proposição"

    def grupos(self, visao: Visao) -> pd.Series:
        tipo = visao.alvo["tipo_proposicao"]
        if pd.isna(tipo):
            return _rotulos(visao, SEM_SINAL)
        catalogo = visao.tabela("votacoes")
        do_tipo = catalogo.loc[(catalogo["tipo_proposicao"] == tipo).to_numpy(dtype=bool, na_value=False), "id_votacao"]
        votos = visao.tabela("votos")
        votos = votos.loc[votos["id_votacao"].isin(do_tipo).to_numpy(dtype=bool), ["partido", "escolha"]]
        por_partido = _faixa_por(votos["partido"], votos["escolha"]).drop(SEM_PARTIDO, errors="ignore")
        return _rotulos(visao, partido_atual(visao).map(por_partido.to_dict()).to_numpy())


class ContinuidadeNoDia(_RegraBase):
    numero, horizonte, nome = 4, "H2", "Alinhamento do deputado nas votações anteriores do mesmo dia"

    def grupos(self, visao: Visao) -> pd.Series:
        self._exigir_horizonte(visao)
        catalogo = visao.tabela("votacoes")
        do_dia = catalogo[catalogo["data"] == visao.alvo["data"]]
        if do_dia.empty:
            return _rotulos(visao, SEM_SINAL)
        # Duas que encerrem no mesmo segundo: vale a que abriu por último.
        ultima = do_dia.sort_values(["publico_em", "ordem_no_dia"])["id_votacao"].iloc[-1]
        votos = visao.tabela("votos")
        votos = votos[(votos["id_votacao"] == ultima).to_numpy(dtype=bool)]
        registro = pd.Series(np.where(votos["voto"].isin(VOTOS_DO_ALVO), votos["voto"], "outro registro"), index=votos["id_deputado"].to_numpy(), dtype=object)
        return _rotulos(visao, registro.reindex(_indice(visao)).fillna("sem voto").to_numpy())


class OrientacaoDoGoverno(_RegraBase):
    numero, horizonte, nome = 5, "H3", "Seguir a orientação do Governo"

    def grupos(self, visao: Visao) -> pd.Series:
        self._exigir_horizonte(visao)
        orientacoes = visao.orientacoes_da_votacao()
        do_governo = set(orientacoes.loc[orientacoes["tipo_bancada"] == "governo", "orientacao"].dropna())
        # Na base há no máximo uma linha do Governo por votação; se houvesse duas em conflito, não haveria sinal.
        unica = do_governo.pop() if len(do_governo) == 1 else None
        return _rotulos(visao, unica if unica in VOTOS_DO_ALVO else SEM_SINAL)


class OrientacaoDoPartido(_RegraBase):
    numero, horizonte, nome = 6, "H3", "Seguir a orientação do partido, federação ou bloco"

    def grupos(self, visao: Visao) -> pd.Series:
        self._exigir_horizonte(visao)
        # A precedência partido, federação, bloco já vem resolvida pela base, uma linha por partido.
        orientacoes = visao.orientacao_por_partido_da_votacao()
        orientacoes = orientacoes[orientacoes["orientacao"].isin(VOTOS_DO_ALVO)]
        por_partido = dict(zip(orientacoes["partido"], orientacoes["orientacao"]))
        return _rotulos(visao, partido_atual(visao).map(por_partido).to_numpy())


REGRAS: tuple[Regra, ...] = (TaxaDoPeriodo(), HistoricoDoDeputado(), HistoricoDoPartidoPorTipo(), ContinuidadeNoDia(), OrientacaoDoGoverno(), OrientacaoDoPartido())
