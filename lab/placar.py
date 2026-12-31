"""O alvo do placar: quantos votos Sim a votação terá, com um intervalo de 95% (protocolo 2.0, seção 4.2).

`lab/laboratorio.py` lê o registro, cria a trava, chama `rodar` daqui e grava o resultado e o livro. As
formas e os nomes são os do bloco "Alvo do placar" de `lab/contrato_do_laboratorio.py`.

Em cada rodada e horizonte:

1. refaz o campeão do voto com o treino inteiro e o confere com o publicado; confere as regras P gravadas;
2. parte o treino pelo dia do meio. Com modelo e regra ajustados só na primeira metade, prevê a segunda:
   são as votações de calibração. Só depois conta os Sim delas e tira o tamanho de cada intervalo;
3. calcula o ponto e os intervalos do teste;
4. só então conta os Sim do teste, para medir.

O desfecho entra por `contar_sim`: no passo 2 (calibração, e o treino inteiro para a referência sem modelo)
e no passo 4, depois de todas as previsões existirem.

Os candidatos e a referência independente são a mesma conta: ponto mais ou menos `quantil` vezes `escala`.
A escala é 1 ou a raiz da soma de q * (1 - q). O quantil da independente é fixo; o dos candidatos sai dos
escores de calibração, que são |placar real - ponto| / escala. A outra referência, `sem-modelo`, é um
intervalo só para todas as votações: os quantis do placar no treino inteiro (`SemModelo`).

A referência a vencer é a de menor escore médio no teste, em cada rodada e horizonte. O candidato vence se
cumpre três condições (`veredito`). Ganho no placar não cria campeão.

Leituras que o contrato não fecha, feitas aqui antes de qualquer medida em dado real:

- **Limite de faixa.** A parcela de Sim prevista é arredondada na nona casa antes de escolher a faixa, como
  nas regras de participação, para quem está em 1/3 ou 2/3 cair do lado certo.
- **Ordem do quantil.** (n + 1) * 0,95 é feito em fração exata, por precaução. Até 300 mil votações, a conta
  em ponto flutuante dá a mesma ordem.
- **O ponto da referência sem modelo** é a mediana do placar no treino inteiro. Só serve para o erro do ponto
  dela. Não entra em veredito nenhum.
- **Poucos dias.** Sem veredito não há motivos, mas as condições que têm intervalo saem do mesmo jeito.
- **Cobertura da calibração.** É a parcela dos escores que não passa do quantil usado. É descritiva: o
  quantil saiu dessas mesmas votações.
- **Votação sem nenhuma linha de voto** é erro, e não placar zero.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

from . import ciclo, laboratorio, medidas, participacao, rodada  # `laboratorio` também importa este: nada dele é usado na carga
from .ciclo import LINHA
from .contrato_do_laboratorio import (
    CAMPEOES,
    COBERTURA_ACEITA,
    FAIXAS_DO_PLACAR,
    METODO_INDEPENDENTE,
    METODO_SEM_MODELO,
    MINIMO_DE_DIAS,
    NAO_VENCE_O_PLACAR,
    NIVEL_DO_INTERVALO,
    QUANTIS_DO_SEM_MODELO,
    REGRA_P_DO_PLACAR,
    SEM_VEREDITO,
    VENCE_O_PLACAR,
    Z_DO_INTERVALO,
    Candidato,
    Ciclo,
)
from .contrato_dos_modelos import VARIAVEIS_POR_HORIZONTE
from .previsao import PASTA_DAS_PREVISOES, RODADAS, Rodada
from .tempo import Base

COLUNAS = ("id_votacao", "dia", "horizonte", "metodo", "ponto", "baixo", "cima", "sim")
NIVEL = Fraction(str(NIVEL_DO_INTERVALO))
PENA = float(2 / (1 - NIVEL))  # por voto fora do intervalo: 40
NOMES_DAS_FAIXAS = ("menos de 1/3", "de 1/3 a 2/3", "2/3 ou mais")
MEDIDAS = ("cobertura", "largura", "escore", "erro_do_ponto")
ESCORE, ESTREITO, LARGO, INCOMPATIVEL = "escore", "estreito demais", "largo demais", "cobertura incompatível com 95%"
COMO_LER = "a unidade é a votação, e o alvo é o número de votos Sim; `escore` é o do intervalo: menor é melhor; `erro_do_ponto` é igual para todos os métodos, menos `sem-modelo`, cujo ponto é a mediana do placar no treino. A referência a vencer é a de menor escore das duas. A `independente` é estreita de propósito: vencê-la sozinha não quer dizer nada. Ganho no placar não cria campeão"


# ---------------------------------------------------------------------------------------
# Ponto, variância e placar real
# ---------------------------------------------------------------------------------------


def por_votacao(do_voto: pd.DataFrame, do_registro: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por votação, em ordem de `id_votacao`: `dia`, `ponto`, `variancia` e `registram` (a soma de r).

    `do_voto` traz `dia` e `p_sim`; `do_registro`, `p_registra`. As duas têm de ter exatamente os mesmos
    pares (votação, deputado), sem repetição. Nenhum desfecho é recebido.
    """
    juntas = do_voto[[*LINHA, "dia", "p_sim"]].merge(do_registro[[*LINHA, "p_registra"]], on=LINHA, how="outer", validate="one_to_one", indicator="lado")
    so_voto, so_registro = (int((juntas["lado"] == lado).sum()) for lado in ("left_only", "right_only"))
    if so_voto or so_registro or juntas.empty:
        raise ValueError(f"o voto e o registro não cobrem os mesmos pares: {so_voto} só no voto, {so_registro} só no registro, {len(juntas)} ao todo")
    juntas = juntas.sort_values(LINHA)
    p, r = (juntas[c].to_numpy(dtype="float64") for c in ("p_sim", "p_registra"))
    for nome, valores in (("p_sim", p), ("p_registra", r)):
        if not ((valores > 0) & (valores < 1)).all():  # pega também NaN
            raise ValueError(f"{nome} tem de estar estritamente entre 0 e 1")
    q = r * p
    somas = juntas.assign(ponto=q, variancia=q * (1 - q), registram=r).groupby("id_votacao", sort=True)
    if (somas["dia"].nunique(dropna=False) != 1).any():
        raise ValueError("há votação com mais de um dia")
    return somas.agg(dia=("dia", "first"), ponto=("ponto", "sum"), variancia=("variancia", "sum"), registram=("registram", "sum")).reset_index()


def contar_sim(base: Base, ids: Sequence[str]) -> tuple[pd.Series, pd.DataFrame]:
    """Votos Sim de cada votação pedida, em ordem de `id_votacao`, e os pares (votação, deputado) que os deram."""
    ids = sorted(ids)
    votos = rodada.desfechos(base, ids).astype({"id_deputado": "int64"})
    if votos.duplicated(LINHA).any():
        raise ValueError("a tabela de votos repete votação e deputado")
    sem_voto = set(ids) - set(votos["id_votacao"])
    if sem_voto:
        raise ValueError(f"{len(sem_voto)} votação(ões) sem nenhuma linha de voto: não há placar")
    sim = votos.loc[votos["voto"] == "Sim", LINHA]
    return sim.groupby("id_votacao").size().reindex(ids, fill_value=0).astype("int64"), sim


def placar_real(base: Base, linhas: pd.DataFrame) -> tuple[pd.Series, int]:
    """Votos Sim de cada votação das linhas, pela tabela de votos, e quantos deles são de quem está fora das linhas."""
    contados, sim = contar_sim(base, linhas["id_votacao"].unique())
    dentro = sim.merge(linhas[LINHA], on=LINHA, how="inner", validate="one_to_one")
    return contados, len(sim) - len(dentro)


def juntar_placar(base: Base, previstas: pd.DataFrame, linhas: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Acrescenta `sim`, o placar real, a previsões prontas. Diz também quantos Sim vêm de quem está fora das linhas."""
    sim, fora = placar_real(base, linhas)
    return previstas.assign(sim=previstas["id_votacao"].map(sim).to_numpy(dtype="int64")), {"votos_sim": int(sim.sum()), "fora_das_linhas": fora}


# ---------------------------------------------------------------------------------------
# Métodos de intervalo
# ---------------------------------------------------------------------------------------


def quantil_conforme(escores: np.ndarray) -> float:
    """O escore de ordem ceil((n + 1) * nível), em ordem crescente; o maior, se a ordem passar de n."""
    escores = np.sort(np.asarray(escores, dtype="float64"))
    if not len(escores) or not np.isfinite(escores).all():
        raise ValueError("o quantil precisa de escores de calibração, todos finitos")
    return float(escores[min(math.ceil((len(escores) + 1) * NIVEL), len(escores)) - 1])


def faixa(tabela: pd.DataFrame) -> np.ndarray:
    """0, 1 ou 2: a faixa da parcela de Sim prevista. Cada uma inclui o limite de baixo; a última, o 1."""
    parcela = (tabela["ponto"] / tabela["registram"]).to_numpy(dtype="float64")
    return np.searchsorted(np.round(FAIXAS_DO_PLACAR, 9), np.round(parcela, 9), side="right")


@dataclass(frozen=True)
class Metodo:
    """Um método calibrado: ponto mais ou menos o quantil da faixa vezes a escala. Não guarda desfecho nenhum."""

    familia: str
    quantis: tuple[float, float, float]  # um por faixa; iguais em quem não separa
    escalado: bool
    proprios: tuple[bool, bool, bool] | None = None  # só por faixa: se o quantil é da própria faixa ou o de todas

    def escala(self, tabela: pd.DataFrame) -> np.ndarray:
        return np.sqrt(tabela["variancia"].to_numpy(dtype="float64")) if self.escalado else np.ones(len(tabela))

    def quantil(self, tabela: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.quantis)[faixa(tabela)]

    def intervalos(self, tabela: pd.DataFrame) -> pd.DataFrame:
        """`ponto`, `baixo` e `cima`, sem corte em 0 nem no número de deputados e sem arredondar."""
        ponto, margem = tabela["ponto"].to_numpy(dtype="float64"), self.quantil(tabela) * self.escala(tabela)
        return pd.DataFrame({"id_votacao": tabela["id_votacao"], "dia": tabela["dia"], "ponto": ponto, "baixo": ponto - margem, "cima": ponto + margem})

    def escores(self, tabela: pd.DataFrame) -> np.ndarray:
        """|placar real - ponto| / escala. Só existe onde o placar real já foi juntado."""
        return np.abs(tabela["sim"].to_numpy(dtype="float64") - tabela["ponto"].to_numpy(dtype="float64")) / self.escala(tabela)

    def cobertura_na_calibracao(self, calibracao: pd.DataFrame) -> float:
        return float((self.escores(calibracao) <= self.quantil(calibracao)).mean())


INDEPENDENTE = Metodo(METODO_INDEPENDENTE, (Z_DO_INTERVALO,) * 3, escalado=True)


@dataclass(frozen=True)
class SemModelo:
    """A referência que não usa p nem r: o mesmo intervalo para toda votação, tirado do placar no treino inteiro."""

    baixo: float
    cima: float
    mediana: float
    votacoes: int
    familia: str = METODO_SEM_MODELO

    @classmethod
    def do_treino(cls, sim: pd.Series) -> SemModelo:
        if not len(sim):
            raise ValueError("a referência sem modelo precisa de votações de treino")
        baixo, cima = np.quantile(sim.to_numpy(dtype="float64"), QUANTIS_DO_SEM_MODELO, method="linear")
        return cls(float(baixo), float(cima), float(np.median(sim)), len(sim))

    def intervalos(self, tabela: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({"id_votacao": tabela["id_votacao"], "dia": tabela["dia"], "ponto": self.mediana, "baixo": self.baixo, "cima": self.cima})


def calibrar(candidato: Candidato, calibracao: pd.DataFrame) -> Metodo:
    """Tira o quantil do candidato das votações de calibração, que já trazem `sim`."""
    sem_quantil = Metodo(candidato.familia, (math.nan,) * 3, escalado=candidato.familia == "conforme-escalado")
    escores = sem_quantil.escores(calibracao)
    geral = quantil_conforme(escores)
    if candidato.familia != "conforme-por-faixa":
        return dataclasses.replace(sem_quantil, quantis=(geral,) * 3)
    das_faixas = [escores[faixa(calibracao) == i] for i in range(len(NOMES_DAS_FAIXAS))]
    proprios = tuple(len(dela) >= candidato.parametros["minimo_por_faixa"] for dela in das_faixas)
    return dataclasses.replace(sem_quantil, quantis=tuple(quantil_conforme(dela) if proprio else geral for dela, proprio in zip(das_faixas, proprios)), proprios=proprios)


# ---------------------------------------------------------------------------------------
# Medidas e veredito
# ---------------------------------------------------------------------------------------


def valores_por_votacao(tabela: pd.DataFrame) -> dict[str, np.ndarray]:
    """As quatro medidas em cada votação. A medida do método é a média delas."""
    real, ponto, baixo, cima = (tabela[c].to_numpy(dtype="float64") for c in ("sim", "ponto", "baixo", "cima"))
    largura = cima - baixo
    return {
        "cobertura": ((baixo <= real) & (real <= cima)).astype("float64"),
        "largura": largura,
        "escore": largura + PENA * np.maximum(baixo - real, 0) + PENA * np.maximum(real - cima, 0),
        "erro_do_ponto": np.abs(real - ponto),
    }


def medir(tabela: pd.DataFrame) -> dict:
    """Cada medida com o intervalo de 95% por reamostragem de dias. A linha é a votação."""
    valores = valores_por_votacao(tabela)
    intervalos = medidas.intervalos_por_dia(valores, tabela["dia"])
    return {nome: medidas._com_intervalo(v.mean(), intervalos[nome]) for nome, v in valores.items()}


def veredito(diferenca: tuple[float, float] | None, cobertura: float, da_cobertura: tuple[float, float] | None, dias: int) -> dict:
    """O veredito, as três condições e todos os motivos de quem não vence.

    `diferenca`: intervalo da diferença de escore, candidato menos a referência a vencer. `da_cobertura`:
    intervalo da cobertura do candidato. `dias`: dias de votação do teste, e não votações.
    """
    menor, maior = COBERTURA_ACEITA
    condicoes = {
        "escore_menor_que_o_da_referencia": None if diferenca is None else bool(diferenca[1] < 0),
        "cobertura_na_faixa_aceita": bool(menor <= cobertura <= maior),
        "intervalo_da_cobertura_contem_95": None if da_cobertura is None else bool(da_cobertura[0] <= NIVEL_DO_INTERVALO <= da_cobertura[1]),
    }
    if dias < MINIMO_DE_DIAS or None in condicoes.values():
        return {"veredito": SEM_VEREDITO, "condicoes": condicoes, "motivos": []}
    no_escore, _, compativel = condicoes.values()
    falhas = ((ESCORE, not no_escore), (ESTREITO, cobertura < menor), (LARGO, cobertura > maior), (INCOMPATIVEL, not compativel))
    return {"veredito": VENCE_O_PLACAR if all(condicoes.values()) else NAO_VENCE_O_PLACAR, "condicoes": condicoes, "motivos": [motivo for motivo, falhou in falhas if falhou]}


def a_vencer(referencias: dict[str, pd.DataFrame]) -> str:
    """A referência de menor escore médio no teste, sem arredondar. No empate, a sem modelo."""
    escores = {nome: float(valores_por_votacao(t)["escore"].mean()) for nome, t in referencias.items()}
    return min(escores, key=lambda nome: (escores[nome], nome != METODO_SEM_MODELO))


def comparar(metodo: pd.DataFrame, referencia: pd.DataFrame) -> tuple[dict, tuple[float, float] | None]:
    """O escore do candidato contra o de uma referência, nas mesmas votações e pareado nos mesmos dias.

    Devolve o que vai ao resultado e o intervalo da diferença sem arredondar, que é o que o veredito usa.
    """
    comuns = ["id_votacao", "dia", "sim"]
    if not metodo[comuns].reset_index(drop=True).equals(referencia[comuns].reset_index(drop=True)):
        raise ValueError("os métodos não têm as mesmas votações e placares, na mesma ordem")
    dele, dela = (valores_por_votacao(t)["escore"] for t in (metodo, referencia))
    diferenca = dele - dela
    intervalo = medidas.intervalos_por_dia({"d": diferenca}, metodo["dia"])["d"]
    return {
        "referencia": str(referencia["metodo"].iloc[0]),
        "votacoes": len(metodo),
        "dias": int(metodo["dia"].nunique()),
        "escore": {"metodo": medidas._r(dele.mean()), "referencia": medidas._r(dela.mean())},
        "diferenca_de_escore": medidas._com_intervalo(diferenca.mean(), intervalo),
        "vence_no_escore": None if intervalo is None else bool(intervalo[1] < 0),
    }, intervalo


def julgar(candidato: pd.DataFrame, referencias: dict[str, pd.DataFrame]) -> dict:
    """O candidato contra as duas referências. Só a comparação com a referência a vencer vale para o veredito."""
    escolhida = a_vencer(referencias)
    comparacoes = {nome: comparar(candidato, tabela) for nome, tabela in referencias.items()}
    cobertura = valores_por_votacao(candidato)["cobertura"]
    da_cobertura = medidas.intervalos_por_dia({"c": cobertura}, candidato["dia"])["c"]
    return {
        "comparacao": {**comparacoes[escolhida][0], "vale_para_o_veredito": True},
        "comparacoes_informativas": [{**c, "vale_para_o_veredito": False} for nome, (c, _) in comparacoes.items() if nome != escolhida],
        **veredito(comparacoes[escolhida][1], float(cobertura.mean()), da_cobertura, int(candidato["dia"].nunique())),
    }


def ganho_do_ciclo(rodadas: dict) -> dict:
    """Há ganho se o mesmo candidato vence em todas as rodadas do protocolo, em algum horizonte. Na forma de `ciclo.ganho_do_ciclo`."""
    esperadas, vereditos = {f"rodada-{r.numero}" for r in RODADAS}, {}
    for nome, horizontes in rodadas.items():
        for horizonte, medido in horizontes.items():
            for candidato, dele in medido["candidatos"].items():
                vereditos.setdefault(horizonte, {}).setdefault(candidato, {})[nome] = dele["veredito"]
    por_horizonte = {}
    for horizonte, candidatos in vereditos.items():
        vencem = sorted(c for c, v in candidatos.items() if set(v) == esperadas and set(v.values()) == {VENCE_O_PLACAR})
        por_horizonte[horizonte] = {"ganho": bool(vencem), "vencem_em_todas_as_rodadas": vencem, "vereditos": candidatos}
    return {"ganho": any(h["ganho"] for h in por_horizonte.values()), "por_horizonte": por_horizonte}


# ---------------------------------------------------------------------------------------
# Percurso
# ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Previstas:
    """O que se sabe de um conjunto de votações antes do desfecho delas."""

    linhas: pd.DataFrame  # LINHA: quem estava em exercício no corte
    votacoes: pd.DataFrame  # `por_votacao`


def _previstas(do_voto: pd.DataFrame, do_registro: pd.DataFrame) -> Previstas:
    return Previstas(do_voto[LINHA], por_votacao(do_voto, do_registro))


def prever_calibracao(etapa: laboratorio.Etapa, campeao: Candidato) -> tuple[Previstas, dict]:
    """Ajusta campeão e regra P só na primeira metade do treino e prevê a segunda. Não lê desfecho da segunda.

    Na família "regras", a primeira metade é partida de novo: as regras são contadas no primeiro quarto e a
    regressão é ajustada no segundo. As que a regressão recebe ao prever são contadas na primeira metade
    inteira, e já estão em `etapa.regras_nas_metades`.
    """
    if campeao.separado_por or campeao.treino != "tudo":
        raise ValueError(f"{campeao.nome}: campeão que separa ou que é ajustado em recorte ainda não tem calibração do placar")
    h, metades = etapa.horizonte, ciclo.partir_treino(etapa.base, etapa.r)
    da_metade = laboratorio.Etapa(etapa.base, metades, h, {}, etapa.variaveis, etapa.numeros)
    ajustado, usado = laboratorio.ajustar(da_metade, campeao)
    if campeao.familia == "regras":
        previsoes = etapa.regras_nas_metades
        entradas = ciclo._alargar(previsoes)
        linhas = entradas.index.to_frame(index=False).merge(previsoes.loc[previsoes["metodo"] == "regra-1", [*LINHA, "dia"]], on=LINHA, how="left", validate="one_to_one")
        entradas = entradas.reset_index(drop=True)
    else:
        ids = rodada.votacoes_do_periodo(etapa.base, metades.teste)
        do_periodo = etapa.variaveis[etapa.variaveis["id_votacao"].isin(ids)].sort_values(LINHA).reset_index(drop=True)
        linhas, entradas = do_periodo[[*LINHA, "dia"]], do_periodo[list(VARIAVEIS_POR_HORIZONTE[h])]
    p_sim = ajustado.prever(entradas[laboratorio._colunas(campeao, h)])
    da_regra, respostas = participacao.prever(etapa.base, etapa.variaveis, metades, h)
    registram = respostas[participacao.nome_da_regra(REGRA_P_DO_PLACAR[h])][participacao.P_REGISTRA]
    previstas = _previstas(linhas.assign(p_sim=p_sim), da_regra.assign(p_registra=registram.to_numpy()))
    return previstas, {"ajustado_so_em": list(metades.treino), "votacoes_de": list(metades.teste), "ajuste": usado}


def _por_faixa(tabela: pd.DataFrame, das_faixas: np.ndarray) -> dict:
    """Votações, cobertura e largura em cada faixa da parcela de Sim prevista."""
    valores, saida = valores_por_votacao(tabela), {}
    for i, nome in enumerate(NOMES_DAS_FAIXAS):
        dela = das_faixas == i
        media = lambda v: medidas._r(v[dela].mean()) if dela.any() else None
        saida[nome] = {"votacoes": int(dela.sum()), "cobertura": media(valores["cobertura"]), "largura": media(valores["largura"])}
    return saida


def _quantis(metodo: Metodo, calibracao: pd.DataFrame) -> dict:
    """O quantil usado e, em quem separa por faixa, o de cada uma, com as votações de calibração dela."""
    if metodo.proprios is None:
        return {"geral": medidas._r(metodo.quantis[0]), "por_faixa": None}
    na_faixa = np.bincount(faixa(calibracao), minlength=len(NOMES_DAS_FAIXAS))
    por_faixa = {nome: {"votacoes_de_calibracao": int(n), "quantil": medidas._r(q), "proprio": proprio} for nome, n, q, proprio in zip(NOMES_DAS_FAIXAS, na_faixa, metodo.quantis, metodo.proprios)}
    return {"geral": medidas._r(quantil_conforme(metodo.escores(calibracao))), "por_faixa": por_faixa}


def _de_onde_vem(metodo: Metodo | SemModelo, calibracao: pd.DataFrame) -> dict:
    """O que dá o tamanho do intervalo: o quantil, ou o placar do treino na referência sem modelo."""
    if isinstance(metodo, SemModelo):
        limites = {nome: medidas._r(getattr(metodo, nome)) for nome in ("baixo", "cima", "mediana")}
        return {"no_treino_inteiro": {"votacoes": metodo.votacoes, **limites, "ponto": "o ponto é a mediana do placar no treino; só serve ao erro do ponto e não entra em veredito"}}
    return {"quantil": _quantis(metodo, calibracao), "cobertura_na_calibracao": medidas._r(metodo.cobertura_na_calibracao(calibracao))}


def medir_metodos(registro: Ciclo, horizonte: str, calibracao: pd.DataFrame, do_treino: pd.Series, previstas: pd.DataFrame, desfecho: Callable[[], np.ndarray]) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Calibra, prevê e mede as referências e os candidatos. `desfecho` só é chamado com todos os intervalos prontos.

    `do_treino` é o placar real de cada votação do treino inteiro. Devolve os blocos do resultado
    (`referencias`, `referencia_a_vencer` e `candidatos`) e as previsões de cada método, já com `sim`.
    """
    referencias = {METODO_INDEPENDENTE: INDEPENDENTE, METODO_SEM_MODELO: SemModelo.do_treino(do_treino)}
    metodos = {**referencias, **{c.nome: calibrar(c, calibracao) for c in registro.candidatos}}
    intervalos = {nome: metodo.intervalos(previstas) for nome, metodo in metodos.items()}
    sim = desfecho()  # daqui em diante há placar real de teste
    das_faixas, blocos, tabelas = faixa(previstas), {}, {}
    for nome, metodo in metodos.items():
        gravado = nome if nome in referencias else f"ciclo-{registro.numero}-{nome}"
        tabelas[nome] = intervalos[nome].assign(horizonte=horizonte, metodo=gravado, sim=sim)[list(COLUNAS)]
        blocos[nome] = {
            "metodo": gravado,
            "familia": metodo.familia,
            **_de_onde_vem(metodo, calibracao),
            "medidas": medir(tabelas[nome]),
            "por_faixa": {"vale_para_o_ganho": False, "faixas": _por_faixa(tabelas[nome], das_faixas)},
        }
    das_referencias = {nome: tabelas[nome] for nome in referencias}
    for c in registro.candidatos:
        blocos[c.nome] |= {"parametros": c.parametros, **julgar(tabelas[c.nome], das_referencias)}
    medido = {"referencias": {nome: blocos.pop(nome) for nome in referencias}, "referencia_a_vencer": a_vencer(das_referencias), "candidatos": blocos}
    return medido, tabelas


def rodar_etapa(registro: Ciclo, fonte: laboratorio.Fonte, r: Rodada, horizonte: str, tabela: pd.DataFrame, publicados: dict) -> tuple[dict, dict, dict[str, pd.DataFrame]]:
    """Uma rodada em um horizonte: as medidas, a conferência do campeão e as previsões de cada método."""
    campeao, regra_p = CAMPEOES["voto", horizonte], participacao.nome_da_regra(REGRA_P_DO_PLACAR[horizonte])
    etapa = fonte.etapa(r, horizonte, tabela, (campeao,))
    # A mesma conferência do alvo de participação: contra o relatório das regras P e contra as variáveis.
    das_regras_p = fonte.etapa(r, horizonte, tabela, (), laboratorio.PARTICIPACAO).das_regras
    dias = int(etapa.regra_1["dia"].nunique())
    if campeao.familia == "regras":  # o ajuste no treino inteiro e a calibração usam as mesmas: contadas em uma metade, prevendo a outra
        metades = ciclo.partir_treino(fonte.base, r)
        etapa = dataclasses.replace(etapa, regras_nas_metades=laboratorio.prever_regras(fonte.base, metades, horizonte, etapa.numeros))
    do_campeao, usado = laboratorio.prever(etapa, campeao, campeao.nome)
    conferido = laboratorio._exigir_igual(laboratorio.comparar_com_o_publicado(etapa, do_campeao, publicados), etapa, "o campeão não se repete")

    da_calibracao, como = prever_calibracao(etapa, campeao)
    calibracao, sim_da_calibracao = juntar_placar(fonte.base, da_calibracao.votacoes, da_calibracao.linhas)
    do_teste = _previstas(do_campeao, das_regras_p[regra_p].rename(columns={"p_sim": participacao.P_REGISTRA}))
    do_treino, _ = contar_sim(fonte.base, rodada.votacoes_do_periodo(fonte.base, r.treino))
    contagem_do_teste = {}

    def desfecho() -> np.ndarray:
        juntas, contagem = juntar_placar(fonte.base, do_teste.votacoes, do_teste.linhas)
        contagem_do_teste.update(contagem)
        return juntas["sim"].to_numpy()

    blocos, tabelas = medir_metodos(registro, horizonte, calibracao, do_treino, do_teste.votacoes, desfecho)
    medido = {
        "treino": list(r.treino),
        "teste": list(r.teste),
        "votacoes_de_teste": len(do_teste.votacoes),
        "onde_e_medido": {"recorte": None, "votacoes": len(do_teste.votacoes), "dias": dias, "minimo_de_dias": MINIMO_DE_DIAS, "tem_veredito": dias >= MINIMO_DE_DIAS},
        "ponto": {"campeao_do_voto": campeao.nome, "regra_de_participacao": regra_p, "ajuste": usado},
        "calibracao": {**como, "votacoes": len(calibracao), "dias": int(calibracao["dia"].nunique()), "erro_do_ponto": medidas._r((calibracao["sim"] - calibracao["ponto"]).abs().mean())},
        "votos_sim": {"teste": contagem_do_teste, "calibracao": sim_da_calibracao},
        **blocos,
    }
    return medido, conferido, tabelas


def rodar(registro: Ciclo, fonte: laboratorio.Fonte, rodadas: Sequence[Rodada] = RODADAS) -> tuple[dict, list[tuple[int, pd.DataFrame]]]:
    """Todas as rodadas e horizontes de um ciclo do placar. Devolve as medidas e as previsões, sem gravar nada."""
    publicados = laboratorio.publicados_do_campeao(laboratorio.VOTO, registro.horizontes, fonte.raiz)
    por_rodada: dict = {f"rodada-{r.numero}": {} for r in rodadas}
    dos_campeoes: dict = {}
    das_variaveis: dict = {}
    previsoes = []
    for horizonte in registro.horizontes:  # por fora, para ler a tabela de variáveis uma vez só
        tabela = fonte.variaveis(horizonte)
        pelo_campeao = CAMPEOES["voto", horizonte] == laboratorio._ARVORES_DO_CICLO_1
        das_variaveis[horizonte] = {"pelo_campeao": pelo_campeao, "limite": None if pelo_campeao else laboratorio.SEM_ARVORES_NA_PARTICIPACAO, "rodadas": {}}
        for r in rodadas:
            nome = f"rodada-{r.numero}"
            por_rodada[nome][horizonte], conferido, tabelas = rodar_etapa(registro, fonte, r, horizonte, tabela, publicados)
            dos_campeoes.setdefault(nome, {})[horizonte] = conferido
            if pelo_campeao:
                das_variaveis[horizonte]["rodadas"][nome] = conferido
            previsoes += [(r.numero, t) for t in tabelas.values()]
    return {
        "conferencia_do_campeao": dos_campeoes,
        "conferencia_das_variaveis": das_variaveis,
        "arquivos_lidos": dict(fonte.lidos),
        "rodadas": por_rodada,
        "ganho_do_ciclo": ganho_do_ciclo(por_rodada),
        "como_ler": COMO_LER,
    }, previsoes


def gravar(previsoes: pd.DataFrame, captura: str, rodada_: int, pasta: Path | str = PASTA_DAS_PREVISOES) -> Path:
    """Grava as previsões de um método em um horizonte, em `<pasta>/<captura>/rodada-<r>/<horizonte>/<metodo>.parquet`."""
    if list(previsoes.columns) != list(COLUNAS):
        raise ValueError(f"colunas fora do contrato: {list(previsoes.columns)}")
    (horizonte,), (metodo,) = (previsoes[c].unique() for c in ("horizonte", "metodo"))
    destino = rodada.caminho(captura, rodada_, horizonte, metodo, pasta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    previsoes.reset_index(drop=True).to_parquet(destino, index=False)
    return destino
