"""As oito regras simples do protocolo (seções 6, 6.1, 6.2 e 6.4).

Cada regra só separa os deputados em exercício em grupos. A probabilidade de
Sim de cada grupo é contada no treino por `lab/rodada.py`, igual para todas.
Onde a regra devolve `SEM_SINAL`, vale a de número imediatamente menor; as regras 7 e
8 descem para onde `previsao` indica, e nenhuma desce para elas.

As regras leem apenas a visão recebida. Nenhuma lê o desfecho, a descrição ou a
classe do objeto lida da descrição da votação que se prevê. O objeto que a regra 7
usa é o identificado só com registros anteriores ao voto. A única referência de
fora da visão é a lista de mandatos presidenciais, que é fixa.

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

Leituras adotadas na regra 7, onde a seção 6.2 não entra em detalhe:

- Mandato em curso é o que contém o dia da sessão que se prevê. Só contam as
  votações passadas com dia da sessão dentro dele.
- Os votos do partido são os de quem estava nele no momento do voto, como na
  regra 3. Voto que não é Sim nem Não fica fora da conta.
- Primeiro autor é o primeiro signatário (ordem de assinatura 1). Se a linha dele
  ainda não é pública no corte, a origem é desconhecida, mesmo que haja coautor.
- Executivo é o tipo de autor "Órgão do Poder Executivo".
- O partido do deputado autor é o que consta da autoria (o de quando assinou). Se
  ele não tem 20 votos no mandato, ou não há partido, a origem é desconhecida.
- Senador, comissão, tribunal, Ministério Público e qualquer outro autor são
  "outra ou desconhecida", um grupo só com a proposição sem autor na visão.
- Objeto "outro" e objeto "não identificado" são grupos separados.

Leituras adotadas na regra 8, onde a seção 6.4 não entra em detalhe:

- A orientação é a da regra 6. Onde a regra 6 não tem sinal, inclusive para deputado
  sem partido, o valor é "sem direção", que é um grupo como os outros.
- A faixa inclui o limite de baixo e exclui o de cima, como nas outras regras: 0 cai em
  "0,0 a 0,2". A última inclui o 1. A afinidade é uma soma de frações e chega com erro
  na última casa: ela é arredondada na nona casa antes de escolher a faixa, para que
  quem está no limite caia do lado certo.
- Afinidade ausente é a do contrato dos modelos, o que inclui o deputado que tem 20
  votos em comum mas concordância de exatamente 50% com toda bancada que orientou.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd

from .canonico import ler_mandatos_presidenciais
from .previsao import FAIXAS_DA_AFINIDADE, SEM_SINAL, VOTOS_DO_ALVO, Regra
from .tempo import HORIZONTES, ErroDeHorizonte, Visao, partido_em

FAIXAS = 10  # de dez pontos percentuais; fixo por convenção (protocolo, seção 6.1)
MINIMO_DE_VOTOS = 20  # Sim ou Não anteriores; fixo por convenção (protocolo, seção 6.1)
SEM_PARTIDO = "S.PART."
AUTOR_EXECUTIVO = "Órgão do Poder Executivo"
AUTOR_DEPUTADO = "Deputado(a)"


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


def _contar_por(chave: pd.Series, a_favor: np.ndarray, contra: np.ndarray) -> pd.DataFrame:
    """Quantas linhas `a_favor` e quantas ao todo (`a_favor` ou `contra`) em cada valor da chave."""
    # Duas somas por inteiro: roda milhares de vezes sobre a tabela de votos inteira.
    codigos, valores = pd.factorize(chave)
    favor, contrario = (np.bincount(codigos[linhas & (codigos >= 0)], minlength=len(valores)) for linhas in (a_favor, contra))
    return pd.DataFrame({"favor": favor, "total": favor + contrario}, index=valores)


def _em_faixas(contagem: pd.DataFrame) -> pd.Series:
    return pd.Series([faixa(f, t) for f, t in zip(contagem["favor"], contagem["total"])], index=contagem.index, dtype=object)


def _faixa_por(chave: pd.Series, escolha: pd.Series) -> pd.Series:
    """Faixa da taxa de Sim de cada valor da chave, só com votos Sim ou Não."""
    e_sim, e_nao = ((escolha == valor).to_numpy(dtype=bool) for valor in VOTOS_DO_ALVO)
    return _em_faixas(_contar_por(chave, e_sim, e_nao))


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
        return _rotulos(visao, self.orientacao(visao).to_numpy())

    @staticmethod
    def orientacao(visao: Visao) -> pd.Series:
        """Sim, Não ou vazio: a orientação que vale para o partido de cada deputado em exercício."""
        # A precedência partido, federação, bloco já vem resolvida pela base, uma linha por partido.
        orientacoes = visao.orientacao_por_partido_da_votacao()
        orientacoes = orientacoes[orientacoes["orientacao"].isin(VOTOS_DO_ALVO)]
        por_partido = dict(zip(orientacoes["partido"], orientacoes["orientacao"]))
        return partido_atual(visao).map(por_partido)


@lru_cache(maxsize=1)
def _mandatos() -> tuple[tuple[pd.Timestamp, pd.Timestamp], ...]:
    """Primeiro e último dia de cada mandato presidencial, inclusive. Referência fixa, lida uma vez."""
    tabela = ler_mandatos_presidenciais()
    return tuple(zip(tabela["inicio"], tabela["fim"]))


def mandato_em(dia: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    """O mandato presidencial em curso no dia."""
    for inicio, fim in _mandatos():
        if inicio <= dia <= fim:
            return inicio, fim
    raise ValueError(f"nenhum mandato presidencial da tabela de referência contém o dia {dia:%Y-%m-%d}")


class LadoDoGoverno(_RegraBase):
    numero, horizonte, nome = 7, "H1", "Lado do Governo"

    def grupos(self, visao: Visao) -> pd.Series:
        alinhamento = self._alinhamento(visao)
        resto = f" | autor: {self._origem(visao, alinhamento)}"
        if visao.horizonte != "H1":
            resto += f" | objeto: {self._objeto(visao)}"
        rotulo = {partido: f"alinhamento {f}{resto}" for partido, f in _em_faixas(alinhamento).items() if f is not SEM_SINAL}
        return _rotulos(visao, partido_atual(visao).map(rotulo).to_numpy())

    @staticmethod
    def _alinhamento(visao: Visao) -> pd.DataFrame:
        """Por partido, votos iguais à orientação do Governo e total, no mandato em curso.

        Só votações já encerradas: em H3 a orientação da própria votação existe, mas não é lida.
        """
        inicio, fim = mandato_em(visao.alvo["data"])
        orientacoes = visao.tabela("orientacoes")
        orientacoes = orientacoes[(orientacoes["tipo_bancada"] == "governo").to_numpy(dtype=bool) & orientacoes["data"].between(inicio, fim).to_numpy(dtype=bool)]
        votos = visao.tabela("votos")
        do_governo = [votos["id_votacao"].isin(orientacoes.loc[(orientacoes["orientacao"] == v).to_numpy(dtype=bool, na_value=False), "id_votacao"]).to_numpy(dtype=bool) for v in VOTOS_DO_ALVO]
        do_partido = [(votos["escolha"] == v).to_numpy(dtype=bool, na_value=False) for v in VOTOS_DO_ALVO]
        igual = (do_governo[0] & do_partido[0]) | (do_governo[1] & do_partido[1])
        diferente = (do_governo[0] & do_partido[1]) | (do_governo[1] & do_partido[0])
        return _contar_por(votos["partido"], igual, diferente).drop(SEM_PARTIDO, errors="ignore")

    @staticmethod
    def _origem(visao: Visao, alinhamento: pd.DataFrame) -> str:
        """De onde vem a proposição, pelo primeiro signatário já público no corte."""
        desconhecida = "outro ou desconhecido"
        autores = visao.tabela("autores_de_proposicao")
        # Votação sem proposição não casa com linha nenhuma.
        primeiro = autores[(autores["id_proposicao"] == visao.alvo["id_proposicao"]).to_numpy(dtype=bool, na_value=False) & autores["primeiro_signatario"].to_numpy(dtype=bool)]
        if primeiro.empty:
            return desconhecida
        tipo, partido = primeiro[["tipo_autor", "partido"]].iloc[0]
        if tipo == AUTOR_EXECUTIVO:
            return "Executivo"
        if tipo != AUTOR_DEPUTADO or pd.isna(partido) or partido not in alinhamento.index:
            return desconhecida
        favor, total = alinhamento.loc[partido, ["favor", "total"]]
        if total < MINIMO_DE_VOTOS:
            return desconhecida
        return "deputado de partido alinhado" if 2 * favor >= total else "deputado de partido não alinhado"

    @staticmethod
    def _objeto(visao: Visao) -> str:
        """Texto-base, emenda, destaque, requerimento, outro ou não identificado, só com registros anteriores ao corte."""
        objeto = visao.objeto_previo_da_votacao()["grupo_do_objeto"].dropna()
        return "nao_identificado" if objeto.empty else str(objeto.iloc[0])


def faixa_da_afinidade(afinidade: float) -> str | None:
    """Rótulo da faixa da afinidade, de -1 a 1, ou `SEM_SINAL` se ela está ausente."""
    if math.isnan(afinidade):
        return SEM_SINAL
    numero = min(math.floor(round((afinidade + 1) * FAIXAS_DA_AFINIDADE / 2, 9)), FAIXAS_DA_AFINIDADE - 1)
    de, ate = (f"{2 * n / FAIXAS_DA_AFINIDADE - 1:.1f}".replace(".", ",") for n in (numero, numero + 1))
    return f"{de} a {ate}"


class OrientacaoEAfinidade(_RegraBase):
    numero, horizonte, nome = 8, "H3", "Orientação e afinidade"

    def grupos(self, visao: Visao) -> pd.Series:
        self._exigir_horizonte(visao)
        # Importado aqui porque `variaveis` importa este módulo.
        from .variaveis import afinidade_da_visao

        orientacao = OrientacaoDoPartido.orientacao(visao).astype(object).fillna("sem direção")
        faixas = [faixa_da_afinidade(a) for a in afinidade_da_visao(visao)]
        return _rotulos(visao, [None if f is SEM_SINAL else f"orientação: {o} | afinidade: {f}" for o, f in zip(orientacao, faixas)])


REGRAS: tuple[Regra, ...] = (TaxaDoPeriodo(), HistoricoDoDeputado(), HistoricoDoPartidoPorTipo(), ContinuidadeNoDia(), OrientacaoDoGoverno(), OrientacaoDoPartido(), LadoDoGoverno(), OrientacaoEAfinidade())
