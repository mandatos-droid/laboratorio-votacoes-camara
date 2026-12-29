"""As variáveis dos modelos, conforme `lab/contrato_dos_modelos.py`.

    python -m lab.variaveis <captura>    calcula e grava os três horizontes

Há dois caminhos para o mesmo número:

- `variaveis_da_votacao(visao)` é a definição: conta tudo de novo, só com a visão.
- `construir(base, horizonte)` percorre as votações pela ordem do corte e guarda
  contadores entre uma e outra. O que entra nos contadores é o que a visão seguinte
  passa a entregar, linha a linha, e nunca a votação que o laço acabou de visitar:
  em H2 e H3 uma votação do dia pode abrir antes de a anterior encerrar.

Os dois só diferem em como contam o passado (`_PassadoInteiro` e `_PassadoAcumulado`).
A montagem das colunas (`_colunas`) é uma só. Os testes exigem resultado idêntico.

Tudo que é contado é um voto Sim ou Não contra uma direção Sim ou Não. Na taxa de Sim
a direção é sempre Sim; no alinhamento, na fidelidade e na afinidade é a orientação.

Leituras adotadas onde o contrato não entra em detalhe:

- Histórico sem "no mandato" no contrato é o desde 2019. A concordância com cada bancada
  que pesa em `afinidade` é só a do mandato, para todas as bancadas.
- Partido do passado é o da linha do voto; partido de agora é o do último evento de
  mandato. "S.PART." fica escrito em `partido`, mas não é partido: sem variável `part_`,
  sem orientação e sem comparação com o partido do autor.
- Mínimo de 20: conta os votos Sim ou Não que entram na conta. Em `dep_participacao` a
  conta é de votações, e o mínimo é de 20 votações desde o primeiro voto. Em
  `part_coesao` é de 20 votos do partido no mandato.
- `dep_participacao`: "desde o primeiro voto" são as votações que encerraram junto com a
  do primeiro Sim ou Não do deputado, ou depois, inclusive ela. Licença não é descontada.
- `part_coesao`: a parcela é sobre os votos Sim ou Não; empate vale 0,5; votação em que
  ninguém do partido votou Sim ou Não fica fora da média.
- Autor, origem e objeto são os da regra 7. Objeto "nao_identificado" é um valor como os
  outros também no histórico.
- Última votação (do dia ou da proposição) é a que encerrou por último, como na regra 4.
- `orientacao_da_oposicao`: a da Oposição; se ela não orientou, a da Minoria.
- `afinidade`: soma de sinal x peso dividida pela soma dos pesos em valor absoluto, com
  peso = concordância - 0,5. Fica entre -1 e 1. Bancada de que o deputado costuma
  discordar puxa para o lado contrário. Se todo peso é zero, fica AUSENTE.
- Bancada é a mesma quando muda só a grafia: "GOV." e "Governo", "PODE" e "Podemos".
"""

from __future__ import annotations

import sys
from collections.abc import Hashable, Sequence
from functools import lru_cache
from pathlib import Path
from typing import Protocol

import numpy as np
import pandas as pd

from .canonico import sigla_de_partido
from .contrato_dos_modelos import AUSENTE, CHAVE, MINIMO_DE_VOTOS, PASTA_DAS_VARIAVEIS, VARIAVEIS, VARIAVEIS_POR_HORIZONTE
from .contratos import LACRE_INICIO
from .previsao import VOTOS_DO_ALVO
from .regras import AUTOR_DEPUTADO, AUTOR_EXECUTIVO, SEM_PARTIDO, LadoDoGoverno, mandato_em, partido_atual
from .rodada import _ORIGEM, _visao, votacoes_do_periodo
from .tempo import HORIZONTES, Base, Visao

SEM_CATEGORIA = "ausente"
NENHUMA = "nenhuma"
CATEGORICAS = tuple(v.nome for v in VARIAVEIS if v.tipo == "categoria")
_SEMPRE = ("1900-01-01", "2199-12-31")
_BANCADAS_UNICAS = ("governo", "maioria", "minoria", "oposicao")

# Um contexto diz quais votações entram na conta e contra que direção: (nome, valor).
Contexto = tuple[str, Hashable]
Contagem = tuple[np.ndarray, np.ndarray]  # votos na direção e votos ao todo


# ---------------------------------------------------------------------------------------
# Leitura das linhas que a visão entrega
# ---------------------------------------------------------------------------------------


def _sinal(valores: pd.Series) -> np.ndarray:
    """+1 onde é Sim, -1 onde é Não, 0 no resto."""
    sim, nao = ((valores == v).to_numpy(dtype=bool, na_value=False) for v in VOTOS_DO_ALVO)
    return sim.astype(np.int8) - nao.astype(np.int8)


def _texto(valor: object) -> str | None:
    return None if pd.isna(valor) else str(valor)


@lru_cache(maxsize=None)
def _nome_da_bancada(tipo: str, bruta: str) -> str:
    if tipo in _BANCADAS_UNICAS:
        return tipo
    return f"{tipo}:{sigla_de_partido(bruta) if tipo == 'partido' else bruta}"


def _bancadas(orientacoes: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por votação e bancada que orientou Sim ou Não: `id_votacao`, `bancada`, `sinal`.

    Bancada com duas linhas em conflito na mesma votação não orientou.
    """
    linhas = pd.DataFrame(
        {
            "id_votacao": orientacoes["id_votacao"].to_numpy(dtype=object),
            "bancada": [_nome_da_bancada(t, b) for t, b in zip(orientacoes["tipo_bancada"], orientacoes["bancada_bruta"])],
            "sinal": _sinal(orientacoes["orientacao"]),
        }
    )
    linhas = linhas[linhas["sinal"] != 0].drop_duplicates()
    return linhas[~linhas.duplicated(["id_votacao", "bancada"], keep=False)]


def _registros(votos: pd.DataFrame) -> dict[int, str]:
    """O que cada deputado fez em uma votação: Sim, Não ou outro. Quem não está não tem linha."""
    return {int(d): v if v in VOTOS_DO_ALVO else "outro" for d, v in zip(votos["id_deputado"], votos["voto"])}


# ---------------------------------------------------------------------------------------
# O passado, contado de dois jeitos
# ---------------------------------------------------------------------------------------


class _Passado(Protocol):
    def deputados(self, contexto: Contexto, ids: np.ndarray) -> Contagem: ...

    def partidos(self, contexto: Contexto, siglas: Sequence[str]) -> Contagem: ...

    def todos(self, contexto: Contexto) -> tuple[int, int]: ...

    def participacao(self, ids: np.ndarray) -> Contagem:
        """Votações com Sim ou Não do deputado e votações desde o primeiro voto dele."""
        ...

    def coesao(self, mandato: pd.Timestamp, siglas: Sequence[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Soma das parcelas, votações e votos do partido no mandato."""
        ...

    def encerradas_no_dia(self, dia: pd.Timestamp) -> int: ...

    def ultima(self, contexto: Contexto) -> dict[int, str] | None:
        """Registros da última votação encerrada do dia ou da proposição; `None` se não houve."""
        ...

    def primeiro_autor(self, id_proposicao: int) -> tuple[str | None, str | None] | None:
        """Tipo e partido do primeiro signatário, se a linha dele já é pública."""
        ...


class _PassadoInteiro:
    """Conta tudo de novo sobre as tabelas inteiras da visão. É a definição."""

    def __init__(self, visao: Visao):
        self._visao = visao
        self._catalogo = visao.tabela("votacoes")
        self._ids = pd.Index(self._catalogo["id_votacao"].to_numpy(dtype=object))
        self._votos = visao.tabela("votos")
        self._votacao = self._posicao(self._votos["id_votacao"])
        self._voto = _sinal(self._votos["escolha"])
        self._deputado, self._deputados = pd.factorize(self._votos["id_deputado"].to_numpy(dtype="int64"))
        self._partido, self._partidos = pd.factorize(self._votos["partido"].to_numpy(dtype=object))
        self._bancadas = _bancadas(visao.tabela("orientacoes"))

    def _posicao(self, ids: pd.Series) -> np.ndarray:
        """Posição de cada votação no catálogo. Fatora antes: são um milhão de linhas e poucos nomes."""
        codigos, nomes = pd.factorize(ids)
        posicoes = self._ids.get_indexer(np.asarray(nomes, dtype=object))
        if (posicoes < 0).any():
            raise ValueError("há linha pública de votação que não está no catálogo da visão")
        return posicoes[codigos] if len(codigos) else np.array([], dtype=int)

    def _no_mandato(self, inicio: pd.Timestamp) -> np.ndarray:
        return self._catalogo["data"].between(*mandato_em(inicio)).to_numpy(dtype=bool)

    def _da_bancada(self, nome: str) -> np.ndarray:
        linhas = self._bancadas[(self._bancadas["bancada"] == nome).to_numpy(dtype=bool)]
        sinal = np.zeros(len(self._ids), dtype=np.int8)
        sinal[self._posicao(linhas["id_votacao"])] = linhas["sinal"].to_numpy()
        return sinal

    def _do_objeto(self, objeto: str) -> np.ndarray:
        previo = self._visao.tabela("objeto_previo")
        grupo = np.full(len(self._ids), "nao_identificado", dtype=object)
        previo = previo[previo["grupo_do_objeto"].notna()]
        grupo[self._posicao(previo["id_votacao"])] = previo["grupo_do_objeto"].to_numpy(dtype=object)
        return grupo == objeto

    def _direcao(self, contexto: Contexto) -> np.ndarray:
        """A direção que vale em cada linha de voto: +1 Sim, -1 Não, 0 se a votação não entra."""
        nome, valor = contexto
        if nome == "fidelidade":
            return self._direcao_do_partido()
        if nome == "todas":
            por_votacao = np.ones(len(self._ids), dtype=np.int8)
        elif nome == "tipo":
            por_votacao = (self._catalogo["tipo_proposicao"] == valor).to_numpy(dtype=bool, na_value=False)
        elif nome == "objeto":
            por_votacao = self._do_objeto(valor)
        elif nome == "objeto_no_mandato":
            objeto, inicio = valor
            por_votacao = self._do_objeto(objeto) & self._no_mandato(inicio)
        elif nome == "governo":
            por_votacao = self._da_bancada("governo") * self._no_mandato(valor)
        elif nome == "dia":
            por_votacao = (self._catalogo["data"] == valor).to_numpy(dtype=bool)
        elif nome == "governo_no_dia":
            por_votacao = self._da_bancada("governo") * (self._catalogo["data"] == valor).to_numpy(dtype=bool)
        elif nome == "bancada_no_mandato":
            bancada, inicio = valor
            por_votacao = self._da_bancada(bancada) * self._no_mandato(inicio)
        else:
            raise KeyError(contexto)
        return por_votacao.astype(np.int8)[self._votacao]

    def _direcao_do_partido(self) -> np.ndarray:
        orientacoes = self._visao.tabela("orientacao_por_partido")
        partido = pd.Index(self._partidos).get_indexer(orientacoes["partido"].to_numpy(dtype=object))
        votacao = self._posicao(orientacoes["id_votacao"])
        # a última coluna é a de quem não tem partido na linha do voto (código -1): nunca é preenchida
        quadro = np.zeros((len(self._ids), len(self._partidos) + 1), dtype=np.int8)
        conhecido = partido >= 0
        quadro[votacao[conhecido], partido[conhecido]] = _sinal(orientacoes["orientacao"])[conhecido]
        return quadro[self._votacao, self._partido]

    def _contar(self, contexto: Contexto, codigos: np.ndarray, quantos: int) -> Contagem:
        produto = self._voto * self._direcao(contexto)
        valido = codigos >= 0
        favor = np.bincount(codigos[valido & (produto == 1)], minlength=quantos)
        return favor, favor + np.bincount(codigos[valido & (produto == -1)], minlength=quantos)

    @staticmethod
    def _buscar(vetores: Sequence[np.ndarray], nomes: np.ndarray, pedidos) -> tuple[np.ndarray, ...]:
        posicao = pd.Index(nomes).get_indexer(pedidos)
        return tuple(np.append(v, 0)[posicao] for v in vetores)  # quem não aparece (-1) lê o zero do fim

    def deputados(self, contexto, ids):
        return self._buscar(self._contar(contexto, self._deputado, len(self._deputados)), self._deputados, ids)

    def partidos(self, contexto, siglas):
        return self._buscar(self._contar(contexto, self._partido, len(self._partidos)), self._partidos, siglas)

    def todos(self, contexto):
        produto = self._voto * self._direcao(contexto)
        return int((produto == 1).sum()), int((produto != 0).sum())

    def participacao(self, ids):
        votou = self._voto != 0
        encerradas = self._catalogo["publico_em"].to_numpy(dtype="datetime64[s]")
        primeira = np.full(len(self._deputados), np.datetime64("9999-01-01", "s"))
        np.minimum.at(primeira, self._deputado[votou], encerradas[self._votacao[votou]])
        desde = len(encerradas) - np.searchsorted(encerradas, primeira, side="left")
        return self._buscar((np.bincount(self._deputado[votou], minlength=len(self._deputados)), desde), self._deputados, ids)

    def coesao(self, mandato, siglas):
        largura = len(self._partidos)
        valido = self._no_mandato(mandato)[self._votacao] & (self._partido >= 0)
        celula = self._votacao * largura + self._partido
        sim, nao = (np.bincount(celula[valido & (self._voto == s)], minlength=len(self._ids) * largura) for s in (1, -1))
        total = sim + nao
        com_voto = np.flatnonzero(total)  # pela ordem do catálogo, para a soma sair igual bit a bit
        partido = com_voto % max(largura, 1)
        parcela = np.maximum(sim, nao)[com_voto] / total[com_voto]
        soma = np.bincount(partido, weights=parcela, minlength=largura)
        votacoes = np.bincount(partido, minlength=largura)
        votos = np.bincount(partido, weights=total[com_voto], minlength=largura).astype(int)
        return self._buscar((soma, votacoes, votos), self._partidos, siglas)

    def encerradas_no_dia(self, dia):
        return int((self._catalogo["data"] == dia).sum())

    def ultima(self, contexto):
        nome, valor = contexto
        coluna = {"dia": "data", "proposicao": "id_proposicao"}[nome]
        candidatas = self._catalogo[(self._catalogo[coluna] == valor).to_numpy(dtype=bool, na_value=False)]
        if candidatas.empty:
            return None
        ultima = candidatas.sort_values(["publico_em", "ordem_no_dia"])["id_votacao"].iloc[-1]
        return _registros(self._votos[self._votacao == self._ids.get_loc(ultima)])

    def primeiro_autor(self, id_proposicao):
        autores = self._visao.tabela("autores_de_proposicao")
        primeiro = autores[(autores["id_proposicao"] == id_proposicao).to_numpy(dtype=bool, na_value=False) & autores["primeiro_signatario"].to_numpy(dtype=bool)]
        if primeiro.empty:
            return None
        tipo, partido = primeiro[["tipo_autor", "partido"]].iloc[0]
        return _texto(tipo), _texto(partido)


class _Contador:
    """Votos na direção e contra ela, por contexto e por nome (deputado ou partido)."""

    def __init__(self) -> None:
        self._codigo: dict[Hashable, int] = {}
        self._contas: dict[Contexto, np.ndarray] = {}

    def codigos(self, nomes: Sequence[Hashable]) -> np.ndarray:
        """Código de cada nome, criando os que faltam. `None` recebe -1 e não é contado."""
        return np.array([-1 if n is None else self._codigo.setdefault(n, len(self._codigo)) for n in nomes], dtype=int)

    def somar(self, contexto: Contexto, codigos: np.ndarray, produto: np.ndarray) -> None:
        valido = codigos >= 0
        favor, contra = (np.bincount(codigos[valido & (produto == s)], minlength=len(self._codigo)) for s in (1, -1))
        self.acrescentar(contexto, np.stack([favor, favor + contra]))

    def acrescentar(self, contexto: Contexto, parcelas: np.ndarray) -> None:
        conta = self._contas.get(contexto)
        if conta is None:
            self._contas[contexto] = parcelas
            return
        if conta.shape[1] < parcelas.shape[1]:
            conta = np.pad(conta, ((0, 0), (0, parcelas.shape[1] - conta.shape[1])))
        self._contas[contexto] = conta + parcelas

    def ler(self, contexto: Contexto, nomes: Sequence[Hashable], linhas: int = 2) -> tuple[np.ndarray, ...]:
        conta = self._contas.get(contexto, np.zeros((linhas, 0), dtype=int))
        largura = conta.shape[1]
        posicao = np.array([self._codigo.get(n, largura) for n in nomes], dtype=int)
        posicao[posicao >= largura] = largura  # quem ainda não apareceu nesta conta lê o zero do fim
        return tuple(np.append(linha, 0)[posicao] for linha in conta)

    def total(self, contexto: Contexto) -> tuple[int, ...]:
        return tuple(int(linha.sum()) for linha in self._contas.get(contexto, np.zeros((2, 0), dtype=int)))


class _PassadoAcumulado:
    """Contadores que avançam com o que cada visão passa a entregar.

    As visões têm de vir pela ordem do instante de corte. Cada tabela da visão é um
    começo da mesma tabela ordenada por data pública: o que há de novo é o que passa do
    que já foi lido.
    """

    _TABELAS = ("votacoes", "votos", "orientacoes", "orientacao_por_partido", "objeto_previo", "autores_de_proposicao")

    def __init__(self) -> None:
        self._lidas = dict.fromkeys(self._TABELAS, 0)
        self._corte: pd.Timestamp | None = None
        self._deputados, self._partidos = _Contador(), _Contador()
        self._votacoes = 0
        self._antes_do_primeiro: dict[int, int] = {}
        self._por_dia: dict[pd.Timestamp, int] = {}
        self._ultima: dict[Contexto, tuple[tuple, dict[int, str]]] = {}
        self._autor: dict[int, tuple[str | None, str | None]] = {}

    def avancar(self, visao: Visao) -> None:
        if self._corte is not None and visao.instante < self._corte:
            raise ValueError("as visões têm de vir pela ordem do instante de corte")
        self._corte = visao.instante
        novas = {}
        for nome in self._TABELAS:
            tabela = visao.tabela(nome)
            novas[nome] = tabela.iloc[self._lidas[nome] :]
            self._lidas[nome] = len(tabela)
        autores = novas["autores_de_proposicao"]
        autores = autores[autores["primeiro_signatario"].to_numpy(dtype=bool)]
        for proposicao, tipo, partido in zip(autores["id_proposicao"], autores["tipo_autor"], autores["partido"]):
            self._autor.setdefault(int(proposicao), (_texto(tipo), _texto(partido)))
        self._avancar_votacoes(visao, novas)

    def _avancar_votacoes(self, visao: Visao, novas: dict[str, pd.DataFrame]) -> None:
        catalogo = novas["votacoes"]
        ids = set(catalogo["id_votacao"])
        for nome in ("votos", "orientacoes", "orientacao_por_partido", "objeto_previo"):
            if not set(novas[nome]["id_votacao"].unique()) <= ids:
                raise ValueError(f"{nome}: chegou linha de votação que não encerrou agora")
        if catalogo.empty:
            return
        encerradas = visao.tabela("votacoes")["publico_em"].to_numpy(dtype="datetime64[s]")
        votos = novas["votos"].reset_index(drop=True)
        linhas_de_voto = votos.groupby("id_votacao", sort=False).indices
        bancadas = _bancadas(novas["orientacoes"]).groupby("id_votacao", sort=False)[["bancada", "sinal"]]
        bancadas = {i: dict(zip(g["bancada"], g["sinal"])) for i, g in bancadas}
        por_partido = novas["orientacao_por_partido"]
        fidelidade: dict[str, dict[str, int]] = {}
        for id_votacao, partido, sinal in zip(por_partido["id_votacao"], por_partido["partido"], _sinal(por_partido["orientacao"])):
            fidelidade.setdefault(id_votacao, {})[partido] = int(sinal)
        objetos = novas["objeto_previo"]
        objetos = {i: _texto(g) for i, g in zip(objetos["id_votacao"], objetos["grupo_do_objeto"])}
        for linha in catalogo.itertuples(index=False):
            i = linha.id_votacao
            da_votacao = votos.iloc[linhas_de_voto.get(i, [])]
            antes = int(np.searchsorted(encerradas, np.datetime64(linha.publico_em, "s"), side="left"))
            self._somar(linha, da_votacao, bancadas.get(i, {}), fidelidade.get(i, {}), objetos.get(i) or "nao_identificado", antes)

    def _somar(self, votacao, votos: pd.DataFrame, bancadas: dict[str, int], por_partido: dict[str, int], objeto: str, antes: int) -> None:
        dia, inicio = votacao.data, mandato_em(votacao.data)[0]
        self._votacoes += 1
        self._por_dia[dia] = self._por_dia.get(dia, 0) + 1

        ids = [int(d) for d in votos["id_deputado"]]
        siglas = [_texto(p) for p in votos["partido"]]
        deputado, partido = self._deputados.codigos(ids), self._partidos.codigos(siglas)
        voto = _sinal(votos["escolha"])
        contextos = {("todas", None): 1, ("objeto", objeto): 1, ("objeto_no_mandato", (objeto, inicio)): 1, ("dia", dia): 1}
        if not pd.isna(votacao.tipo_proposicao):
            contextos["tipo", votacao.tipo_proposicao] = 1
        if "governo" in bancadas:
            contextos["governo", inicio] = contextos["governo_no_dia", dia] = bancadas["governo"]
        contextos |= {("bancada_no_mandato", (b, inicio)): s for b, s in bancadas.items()}
        contextos["fidelidade", None] = np.array([por_partido.get(s, 0) for s in siglas], dtype=int)
        for contexto, direcao in contextos.items():
            self._deputados.somar(contexto, deputado, voto * direcao)
            self._partidos.somar(contexto, partido, voto * direcao)

        for d, v in zip(ids, voto):
            if v:
                self._antes_do_primeiro.setdefault(d, antes)

        valido = partido >= 0
        sim, nao = (np.bincount(partido[valido & (voto == s)], minlength=len(self._partidos._codigo)) for s in (1, -1))
        total = sim + nao
        parcela = np.divide(np.maximum(sim, nao), total, out=np.zeros(len(total)), where=total > 0)
        self._partidos.acrescentar(("coesao", inicio), np.stack([parcela, total > 0, total]).astype(float))

        registros = _registros(votos)
        chaves = [("dia", dia)] + ([] if pd.isna(votacao.id_proposicao) else [("proposicao", int(votacao.id_proposicao))])
        for chave in chaves:
            quando = (votacao.publico_em, votacao.ordem_no_dia)
            if chave not in self._ultima or quando >= self._ultima[chave][0]:
                self._ultima[chave] = (quando, registros)

    def deputados(self, contexto, ids):
        return self._deputados.ler(contexto, ids.tolist())

    def partidos(self, contexto, siglas):
        return self._partidos.ler(contexto, siglas)

    def todos(self, contexto):
        return self._deputados.total(contexto)

    def participacao(self, ids):
        votos = self.deputados(("todas", None), ids)[1]
        return votos, np.array([self._votacoes - self._antes_do_primeiro.get(d, self._votacoes) for d in ids.tolist()], dtype=int)

    def coesao(self, mandato, siglas):
        return self._partidos.ler(("coesao", mandato), siglas, linhas=3)

    def encerradas_no_dia(self, dia):
        return self._por_dia.get(dia, 0)

    def ultima(self, contexto):
        return self._ultima.get(contexto, (None, None))[1]

    def primeiro_autor(self, id_proposicao):
        return self._autor.get(id_proposicao)


# ---------------------------------------------------------------------------------------
# Montagem das colunas
# ---------------------------------------------------------------------------------------


def _taxa(contagem: Contagem, minimo: int = MINIMO_DE_VOTOS) -> np.ndarray:
    parte, total = contagem
    return np.divide(parte, total, out=np.full(len(total), AUSENTE), where=total >= max(minimo, 1))


def _o_que_fizeram(registros: dict[int, str] | None, ids: np.ndarray) -> np.ndarray:
    if registros is None:
        return np.full(len(ids), NENHUMA, dtype=object)
    return np.array([registros.get(d, "sem_voto") for d in ids.tolist()], dtype=object)


class _Montagem:
    """As colunas de uma votação, dadas a visão dela e um jeito de contar o passado."""

    def __init__(self, visao: Visao, passado: _Passado):
        self.visao, self.passado = visao, passado
        self.ids = visao.em_exercicio()
        self.dia = pd.Timestamp(visao.alvo["data"])
        self.mandato = mandato_em(self.dia)[0]
        self.partido = partido_atual(visao).to_numpy(dtype=object)
        # "S.PART." não é partido: para as contas, vale o mesmo que não haver partido conhecido
        self.siglas = sorted({p for p in self.partido if p is not None and p != SEM_PARTIDO})
        posicao = {p: i for i, p in enumerate(self.siglas)}
        self._linha = np.array([posicao.get(p, len(self.siglas)) for p in self.partido], dtype=int)

    def _por_deputado(self, valores, vazio=AUSENTE) -> np.ndarray:
        """Leva um valor por sigla a cada deputado; quem não tem partido fica com `vazio`."""
        return np.append(np.asarray(valores), vazio)[self._linha]

    def _do_deputado(self, nome: str, valor: Hashable = None, minimo: int = MINIMO_DE_VOTOS) -> np.ndarray:
        return _taxa(self.passado.deputados((nome, valor), self.ids), minimo)

    def _do_partido(self, nome: str, valor: Hashable = None) -> np.ndarray:
        return self._por_deputado(_taxa(self.passado.partidos((nome, valor), self.siglas)))

    def _autoria(self) -> dict[str, object]:
        """Origem como na regra 7 e o que se sabe do partido do primeiro autor."""
        proposicao = self.visao.alvo["id_proposicao"]
        autor = None if pd.isna(proposicao) else self.passado.primeiro_autor(int(proposicao))
        tipo, partido = autor or (None, None)
        if tipo != AUTOR_DEPUTADO or partido is None or partido == SEM_PARTIDO:
            origem = "executivo" if tipo == AUTOR_EXECUTIVO else "outra"
            return {"origem": origem, "autor_do_mesmo_partido": AUSENTE, "autor_alinhamento_ao_governo": AUSENTE}
        favor, total = (int(c[0]) for c in self.passado.partidos(("governo", self.mandato), [partido]))
        com_sinal = total >= MINIMO_DE_VOTOS
        # a comparação é em inteiros, como na regra 7: 50% exatos é alinhado
        origem = "outra" if not com_sinal else "deputado_alinhado" if 2 * favor >= total else "deputado_nao_alinhado"
        return {
            "origem": origem,
            "autor_do_mesmo_partido": self._por_deputado(np.array([float(s == partido) for s in self.siglas])),
            "autor_alinhamento_ao_governo": favor / total if com_sinal else AUSENTE,
        }

    def h1(self) -> dict[str, object]:
        tipo, proposicao = _texto(self.visao.alvo["tipo_proposicao"]), self.visao.alvo["id_proposicao"]
        soma, votacoes, votos = self.passado.coesao(self.mandato, self.siglas)
        anterior = None if pd.isna(proposicao) else self.passado.ultima(("proposicao", int(proposicao)))
        return {
            "tipo_proposicao": tipo,
            "ano_do_mandato": self.dia.year - self.mandato.year + 1,
            "dep_votos": self.passado.deputados(("todas", None), self.ids)[1],
            "dep_taxa_sim": self._do_deputado("todas"),
            "dep_taxa_sim_no_tipo": AUSENTE if tipo is None else self._do_deputado("tipo", tipo),
            "dep_alinhamento_ao_governo": self._do_deputado("governo", self.mandato),
            "dep_fidelidade": self._do_deputado("fidelidade"),
            "dep_participacao": _taxa(self.passado.participacao(self.ids)),
            "partido": self.partido,
            "part_deputados": self._por_deputado(np.bincount(self._linha, minlength=len(self.siglas) + 1)[:-1].astype(float)),
            "part_taxa_sim_no_tipo": AUSENTE if tipo is None else self._do_partido("tipo", tipo),
            "part_alinhamento_ao_governo": self._do_partido("governo", self.mandato),
            "part_coesao": self._por_deputado(np.where(votos >= MINIMO_DE_VOTOS, soma / np.maximum(votacoes, 1), AUSENTE)),
            "dep_voto_anterior_na_proposicao": _o_que_fizeram(anterior, self.ids),
            **self._autoria(),
        }

    def h2(self) -> dict[str, object]:
        objeto = LadoDoGoverno._objeto(self.visao)
        sim, votos = self.passado.todos(("dia", self.dia))
        return {
            "objeto": objeto,
            "ordem_no_dia": self.visao.alvo["ordem_no_dia"],
            "dia_votacoes_encerradas": self.passado.encerradas_no_dia(self.dia),
            "dia_taxa_sim": sim / votos if votos >= MINIMO_DE_VOTOS else AUSENTE,
            "dep_dia_votos": self.passado.deputados(("dia", self.dia), self.ids)[1],
            "dep_dia_taxa_sim": self._do_deputado("dia", self.dia, minimo=1),
            "dep_dia_alinhamento_ao_governo": self._do_deputado("governo_no_dia", self.dia, minimo=1),
            "dep_ultimo_voto_no_dia": _o_que_fizeram(self.passado.ultima(("dia", self.dia)), self.ids),
            "dep_taxa_sim_no_objeto": self._do_deputado("objeto", objeto),
            "part_taxa_sim_no_objeto": self._do_partido("objeto_no_mandato", (objeto, self.mandato)),
        }

    def h3(self) -> dict[str, object]:
        orientacoes = self.visao.orientacoes_da_votacao()
        por_partido = self.visao.orientacao_por_partido_da_votacao().dropna(subset=["orientacao"])
        orientacao = self._pela_sigla(dict(zip(por_partido["partido"], por_partido["orientacao"])))
        governo, oposicao, minoria = (self._da_bancada(orientacoes, tipo) for tipo in ("governo", "oposicao", "minoria"))
        em_exercicio = max(len(self.ids), 1)
        return {
            "orientacao_do_partido": orientacao,
            "origem_da_orientacao": self._pela_sigla({p: _ORIGEM[via] for p, via in zip(por_partido["partido"], por_partido["via"])}),
            "orientacao_do_governo": governo or NENHUMA,
            "orientacao_da_oposicao": oposicao or minoria or NENHUMA,
            "peso_sim": np.count_nonzero(orientacao == "Sim") / em_exercicio,
            "peso_nao": np.count_nonzero(orientacao == "Não") / em_exercicio,
            "afinidade": self._afinidade(orientacoes),
            "dep_divergencia": 1 - self._do_deputado("fidelidade"),
        }

    def _pela_sigla(self, valores: dict[str, str]) -> np.ndarray:
        return self._por_deputado(np.array([valores.get(s, NENHUMA) for s in self.siglas], dtype=object), vazio=NENHUMA)

    @staticmethod
    def _da_bancada(orientacoes: pd.DataFrame, tipo: str) -> str | None:
        """A orientação da bancada, ou `None` se ela não orientou. Duas em conflito não orientam (regra 5)."""
        dadas = set(orientacoes.loc[(orientacoes["tipo_bancada"] == tipo).to_numpy(dtype=bool, na_value=False), "orientacao"].dropna())
        return str(dadas.pop()) if len(dadas) == 1 else None

    def _afinidade(self, orientacoes: pd.DataFrame) -> np.ndarray:
        soma, pesos = np.zeros(len(self.ids)), np.zeros(len(self.ids))
        bancadas = _bancadas(orientacoes)
        for bancada, sinal in sorted(zip(bancadas["bancada"], bancadas["sinal"].tolist())):  # ordem fixa: a soma sai igual bit a bit
            peso = np.nan_to_num(self._do_deputado("bancada_no_mandato", (bancada, self.mandato)) - 0.5, nan=0.0)
            soma += sinal * peso
            pesos += np.abs(peso)
        return np.divide(soma, pesos, out=np.full(len(soma), AUSENTE), where=pesos > 0)


def _colunas(visao: Visao, passado: _Passado) -> dict[str, np.ndarray]:
    """Todas as colunas de uma votação, na ordem do contrato, com um valor por deputado."""
    montagem = _Montagem(visao, passado)
    valores = montagem.h1()
    if visao.horizonte != "H1":
        valores |= montagem.h2()
    if visao.horizonte == "H3":
        valores |= montagem.h3()
    if set(valores) != set(VARIAVEIS_POR_HORIZONTE[visao.horizonte]):
        raise ValueError(f"variáveis fora do contrato: {sorted(set(valores) ^ set(VARIAVEIS_POR_HORIZONTE[visao.horizonte]))}")
    quantos = len(montagem.ids)
    colunas = {
        "id_votacao": np.full(quantos, visao.alvo["id_votacao"], dtype=object),
        "id_deputado": montagem.ids.astype("int64"),
        "horizonte": np.full(quantos, visao.horizonte, dtype=object),
        "dia": np.full(quantos, np.datetime64(montagem.dia, "ms")),
    }
    for nome in VARIAVEIS_POR_HORIZONTE[visao.horizonte]:
        valor, categorica = valores[nome], nome in CATEGORICAS
        if not isinstance(valor, np.ndarray):
            valor = np.full(quantos, valor, dtype=object if categorica else float)
        colunas[nome] = np.where(pd.isna(valor), SEM_CATEGORIA, valor) if categorica else valor.astype(float)
    return colunas


def _tabela(colunas: dict[str, np.ndarray]) -> pd.DataFrame:
    textos = [c for c in colunas if c in CATEGORICAS or c in ("id_votacao", "horizonte")]
    return pd.DataFrame(colunas).astype(dict.fromkeys(textos, "str"))


# ---------------------------------------------------------------------------------------
# Uso
# ---------------------------------------------------------------------------------------


def variaveis_da_votacao(visao: Visao) -> pd.DataFrame:
    """Uma linha por deputado em exercício no corte. Lê só a visão e os mandatos presidenciais."""
    return _tabela(_colunas(visao, _PassadoInteiro(visao)))


def afinidade_da_visao(visao: Visao) -> pd.Series:
    """Só a variável `afinidade`, por deputado em exercício: a mesma conta de `variaveis_da_votacao`.

    É por aqui que a regra 8 (`lab/regras.py`) a lê. Só existe em H3.
    """
    montagem = _Montagem(visao, _PassadoInteiro(visao))
    valores = montagem._afinidade(visao.orientacoes_da_votacao())
    return pd.Series(valores, index=pd.Index(montagem.ids, name="id_deputado"), name="afinidade", dtype=float)


def construir(base: Base, horizonte: str, ids: Sequence[str] | None = None) -> pd.DataFrame:
    """O mesmo que `variaveis_da_votacao` em cada votação pedida, uma abaixo da outra.

    Sem `ids`, todas as elegíveis da base, em ordem de abertura.
    """
    ids = votacoes_do_periodo(base, _SEMPRE) if ids is None else list(ids)
    if not ids:
        raise ValueError("nenhuma votação para calcular")
    # Só o corte de cada visão é guardado: a visão em si é refeita quando chega a vez dela.
    cortes = {i: base.visao(i, horizonte).instante for i in ids}
    passado = _PassadoAcumulado()
    partes = {}
    for id_votacao in sorted(cortes, key=cortes.__getitem__):
        visao = _visao(base, id_votacao, horizonte)
        passado.avancar(visao)
        partes[id_votacao] = _colunas(visao, passado)
    return _tabela({nome: np.concatenate([partes[i][nome] for i in ids]) for nome in partes[ids[0]]})


def cobertura(variaveis: pd.DataFrame) -> pd.DataFrame:
    """Parcela de linhas sem valor, por variável (linha) e ano (coluna)."""
    nomes = [c for c in variaveis.columns if c not in (*CHAVE, "dia")]
    vazias = pd.DataFrame({c: variaveis[c].eq(SEM_CATEGORIA) if c in CATEGORICAS else variaveis[c].isna() for c in nomes})
    por_ano = vazias.groupby(variaveis["dia"].dt.year.to_numpy()).mean().T
    return por_ano.assign(todos=vazias.mean())


def caminho(captura: str, horizonte: str, pasta: Path | str = PASTA_DAS_VARIAVEIS) -> Path:
    return Path(pasta) / captura / f"{horizonte}.parquet"


def gravar(variaveis: pd.DataFrame, captura: str, pasta: Path | str = PASTA_DAS_VARIAVEIS) -> Path:
    """Grava as variáveis de um horizonte, conferindo as colunas com o contrato."""
    horizontes = variaveis["horizonte"].unique().tolist()
    if len(horizontes) != 1:
        raise ValueError(f"um arquivo guarda um horizonte só; recebi {horizontes}")
    if list(variaveis.columns) != [*CHAVE, "dia", *VARIAVEIS_POR_HORIZONTE[horizontes[0]]]:
        raise ValueError(f"colunas fora do contrato: {list(variaveis.columns)}")
    destino = caminho(captura, horizontes[0], pasta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    variaveis.to_parquet(destino, index=False)
    return destino


def ler(captura: str, horizonte: str, pasta: Path | str = PASTA_DAS_VARIAVEIS) -> pd.DataFrame:
    return pd.read_parquet(caminho(captura, horizonte, pasta))


def main(captura: str) -> None:
    from .placar_das_regras import tabelas_de_desenvolvimento

    tabelas = tabelas_de_desenvolvimento(captura)
    if (tabelas["votacoes"]["data"] >= pd.Timestamp(LACRE_INICIO)).any():
        raise ValueError("há votação do período lacrado na pasta de desenvolvimento")
    base = Base(tabelas)
    for horizonte in HORIZONTES:
        variaveis = construir(base, horizonte)
        print(f"{gravar(variaveis, captura)}: {len(variaveis)} linhas, {variaveis['id_votacao'].nunique()} votações")
        print((100 * cobertura(variaveis)).round(1).to_string())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("uso: python -m lab.variaveis <captura>")
    main(sys.argv[1])
