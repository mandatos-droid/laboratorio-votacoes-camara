"""Contrato das previsões, das regras simples e da avaliação.

Este módulo só define formas e nomes. Quem implementa regra, modelo ou medida
segue o que está aqui; quem muda o que está aqui é o coordenador.

Três peças, cada uma em seu módulo:

    lab/regras.py     as regras simples do protocolo (seções 6, 6.1 e 6.2)
    lab/rodada.py     percorre as votações de uma rodada, pede as previsões e as guarda
    lab/medidas.py    recebe previsões e desfechos e devolve as medidas (seção 7)

Regras e modelos só enxergam o mundo por `lab.tempo.Base.visao(id_votacao, horizonte)`.
Nenhum deles recebe tabela inteira, e nenhum recebe o desfecho da votação que prevê.
O desfecho só é juntado à previsão em `lab/rodada.py`, depois de a previsão existir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import pandas as pd

from . import contratos
from .tempo import Visao

# ---------------------------------------------------------------------------------------
# Rodadas (protocolo 2.0, seção 2). A divisão é pelo dia da sessão.
# ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Rodada:
    numero: int
    treino: tuple[str, str]  # primeiro e último dia, inclusive
    teste: tuple[str, str]


RODADAS = (
    Rodada(1, ("2019-01-01", "2020-12-31"), ("2021-01-01", "2022-12-31")),
    Rodada(2, ("2019-01-01", "2022-12-31"), ("2023-01-01", "2024-12-31")),
    Rodada(3, ("2019-01-01", "2024-12-31"), contratos.PRIMEIRA_PROVA),
)
# A rodada 3 era a da primeira prova, aberta em 30/12/2026, e passou a desenvolvimento
# (D-086; protocolo 2.0, seção 2). A da segunda prova, que testa em 2027, não é definida
# aqui de propósito: ela só existirá no programa que a abrir.

# ---------------------------------------------------------------------------------------
# Previsão
# ---------------------------------------------------------------------------------------

# Uma linha por (votação, deputado em exercício no corte, método). A previsão é emitida
# para todos os deputados que `visao.em_exercicio()` devolve, porque antes do voto não se
# sabe quem vai registrar Sim ou Não. O alvo "voto" é avaliado depois, só entre os que
# registraram Sim ou Não.
COLUNAS_DA_PREVISAO = (
    "id_votacao",
    "id_deputado",
    "horizonte",  # H1, H2 ou H3
    "metodo",  # "regra-1" ... "regra-8", ou o nome de um modelo
    "p_sim",  # probabilidade de Sim, dado que o voto é Sim ou Não; estritamente entre 0 e 1
    "grupo",  # rótulo do grupo que deu a probabilidade (texto); vazio em modelo
    "regra_que_valeu",  # número da regra que de fato respondeu, depois da descida; vazio em modelo
)

# O que `lab/rodada.py` junta à previsão depois de ela existir. Nada disto pode ser lido
# por regra ou modelo ao prever a própria votação.
COLUNAS_DO_DESFECHO = (
    "id_votacao",
    "id_deputado",
    "voto",  # como está na tabela votos: Sim, Não, Abstenção, Obstrução, Artigo 17; vazio = sem voto
)

# Colunas de recorte (protocolo, seção 7), todas conhecidas antes do voto. Calculadas em
# `lab/rodada.py` a partir da mesma visão que a previsão usou.
COLUNAS_DE_RECORTE = (
    "dia",  # dia da sessão; é a unidade da reamostragem
    "ano",
    "partido",  # partido do deputado no corte
    "tipo_proposicao",
    "origem_da_orientacao",  # partido, federação, bloco ou nenhuma; só existe em H3
)

# ---------------------------------------------------------------------------------------
# Regra simples
# ---------------------------------------------------------------------------------------

SEM_SINAL = None  # o sinal da regra não existe para este deputado nesta votação


class Regra(Protocol):
    """Uma regra separa os deputados em grupos. Ela não calcula probabilidade.

    A probabilidade de Sim de um grupo é a frequência de Sim desse grupo nas votações
    de treino, somando 1 Sim e 1 Não (protocolo, seção 6). Quem faz essa conta é
    `lab/rodada.py`, igual para todas as regras: para cada votação de treino ele chama
    `grupos` com a visão daquela votação e conta, por grupo, os Sim e os Não que de
    fato ocorreram. Não há outro parâmetro ajustado.

    Onde `grupos` devolve SEM_SINAL, vale a regra de número imediatamente menor, e assim
    por diante. A regra 1 sempre tem sinal. A regra 7 é a exceção: fica fora da escada das
    seis e desce para a regra de `DESCIDA_DA_REGRA_7`.
    """

    numero: int
    horizonte: str  # o horizonte mínimo em que a regra pode ser usada
    nome: str

    def grupos(self, visao: Visao) -> pd.Series:
        """Rótulo do grupo de cada deputado em exercício.

        Índice: `id_deputado`, exatamente os de `visao.em_exercicio()`.
        Valor: texto curto que identifica o grupo, ou SEM_SINAL.
        Só pode ler a `visao` recebida. É função pura: a mesma visão dá a mesma resposta.
        """
        ...


# Uma regra de número N medida em um horizonte usa a visão desse horizonte. O protocolo
# compara, em cada horizonte, o modelo contra a melhor regra disponível nele:
REGRAS_POR_HORIZONTE = {"H1": (1, 2, 3, 7), "H2": (1, 2, 3, 4, 7), "H3": (1, 2, 3, 4, 5, 6, 7, 8)}

# A regra 7 ("lado do Governo", protocolo, seção 6.2) entrou depois de as seis estarem
# medidas e fica fora da escada delas: as regras 1 a 6 descem como antes, sem passar por
# ela, e ela desce para a regra abaixo indicada em cada horizonte.
DESCIDA_DA_REGRA_7 = {"H1": 3, "H2": 4, "H3": 4}

# A regra 8 ("orientação e afinidade", protocolo, seção 6.4) entrou depois do ciclo 1 e só
# existe em H3. Também fica fora da escada: nenhuma regra desce para ela, e ela desce
# para a regra 6.
DESCIDA_DA_REGRA_8 = {"H3": 6}
FAIXAS_DA_AFINIDADE = 10  # faixas iguais entre -1 e 1; a última inclui o 1
# Os mandatos presidenciais são lidos por `canonico.ler_mandatos_presidenciais`.

# ---------------------------------------------------------------------------------------
# Onde ficam os resultados
# ---------------------------------------------------------------------------------------

# Previsões com desfecho: dados/previsoes/<captura>/rodada-<n>/<horizonte>/<metodo>.parquet
# (não versionado: é derivado e grande). Medidas: relatorios/regras.json, versionado,
# gerado por `python -m lab regras`. Todo número publicado sai desse arquivo.
PASTA_DAS_PREVISOES = "dados/previsoes"
ARQUIVO_DAS_MEDIDAS = "relatorios/regras.json"

# ---------------------------------------------------------------------------------------
# Medidas (protocolo, seção 7)
# ---------------------------------------------------------------------------------------

MEDIDA_PRINCIPAL = "log_loss"
MEDIDAS_DE_APOIO = ("brier", "erro_de_calibracao", "acuracia")
FAIXAS_DE_CALIBRACAO = 10  # faixas com a mesma quantidade de votos
REAMOSTRAGENS = 2000  # de dias de votação, com reposição; intervalo de 95% pelos percentis
SEMENTE = 20261228  # fixa, para o número publicado sair igual em toda execução
VOTOS_DO_ALVO = ("Sim", "Não")  # o alvo "voto" só existe entre estes
