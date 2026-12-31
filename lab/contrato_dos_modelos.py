"""Contrato da etapa de modelos: variáveis, modelo e ciclo de modelagem.

Só define formas e nomes. Três peças seguem este contrato:

    lab/variaveis.py   calcula as variáveis de cada (votação, deputado, horizonte)
    lab/modelos.py     os modelos candidatos de cada ciclo
    lab/ciclo.py       ajusta no treino, prevê no teste, mede e compara com as regras

Regras que valem para as três:

- Variável nenhuma sai de tabela inteira. Cada linha é calculada só com
  `lab.tempo.Base.visao(id_votacao, horizonte)`, e por isso é refeita a cada votação
  com o que era público antes dela (protocolo, seção 5).
- O desfecho da votação nunca entra nas variáveis dela. Ele só é juntado depois, para
  ajustar o modelo (no treino) ou para medir (no teste).
- O modelo é ajustado uma vez por rodada, só com votações do treino, e não é reajustado
  dentro do teste. Essa cadência vale para o ciclo 1; mudá-la é decisão de um ciclo novo.
- A saída do modelo tem a mesma forma das regras (`previsao.COLUNAS_DA_PREVISAO`) e é
  medida pelo mesmo `lab.medidas`, nas mesmas linhas.
- Nada aqui toca o período lacrado, que é 2027 em diante. A primeira prova (2025–2026) já foi
  aberta e hoje é o teste da rodada 3 de `previsao.RODADAS`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd

CHAVE = ("id_votacao", "id_deputado", "horizonte")
AUSENTE = np.nan  # variável numérica sem valor; categórica sem valor leva o texto "ausente"
MINIMO_DE_VOTOS = 20  # abaixo disso, taxa e alinhamento ficam AUSENTE (o mesmo das regras)


@dataclass(frozen=True)
class Variavel:
    nome: str
    horizonte: str  # horizonte mínimo em que existe; nos anteriores a coluna não é gerada
    tipo: str  # "numero" ou "categoria"
    o_que_e: str


# "Passado" é sempre o que a visão do horizonte entrega: votações já encerradas.
# "Votos" são votos Sim ou Não. Taxas com menos de MINIMO_DE_VOTOS ficam AUSENTE.
# "No mandato" é dentro do mandato presidencial em curso (canonico.ler_mandatos_presidenciais).
# Só são "no mandato" as variáveis que dizem isso: Governo e Oposição trocam de dono a cada
# mandato, e a concordância com elas não atravessa a troca. Histórico do próprio deputado
# e fidelidade ao próprio partido atravessam.
VARIAVEIS = (
    # --- H1: véspera -------------------------------------------------------------------
    Variavel("tipo_proposicao", "H1", "categoria", "Tipo da proposição afetada (PL, PEC, MPV...)"),
    Variavel("origem", "H1", "categoria", "Origem da proposição, como na regra 7: executivo, deputado_alinhado, deputado_nao_alinhado, outra"),
    Variavel("ano_do_mandato", "H1", "numero", "Ano dentro do mandato presidencial em curso, de 1 a 4"),
    Variavel("dep_votos", "H1", "numero", "Quantos votos o deputado já deu"),
    Variavel("dep_taxa_sim", "H1", "numero", "Parcela de Sim nos votos passados do deputado"),
    Variavel("dep_taxa_sim_no_tipo", "H1", "numero", "O mesmo, só em votações do mesmo tipo de proposição"),
    Variavel("dep_alinhamento_ao_governo", "H1", "numero", "Parcela dos votos do deputado, no mandato, iguais à orientação do Governo"),
    Variavel("dep_fidelidade", "H1", "numero", "Parcela dos votos do deputado iguais à orientação Sim ou Não que valia para o partido dele em cada votação"),
    Variavel("dep_participacao", "H1", "numero", "Parcela das votações passadas, desde a do primeiro voto dele, em que o deputado votou Sim ou Não; o mínimo de 20 é de votações, não de votos"),
    Variavel("partido", "H1", "categoria", "Partido do deputado no corte"),
    Variavel("part_deputados", "H1", "numero", "Deputados do partido em exercício no corte"),
    Variavel("part_taxa_sim_no_tipo", "H1", "numero", "Parcela de Sim do partido em votações do mesmo tipo (o valor que a regra 3 põe em faixas)"),
    Variavel("part_alinhamento_ao_governo", "H1", "numero", "Parcela dos votos do partido, no mandato, iguais à orientação do Governo (o valor da regra 7)"),
    Variavel("part_coesao", "H1", "numero", "Média, nas votações passadas do mandato, da parcela do partido que votou com a maioria do próprio partido"),
    Variavel("autor_do_mesmo_partido", "H1", "numero", "1 se o primeiro autor é deputado do partido atual do deputado, 0 se é de outro, AUSENTE se não é deputado ou é desconhecido"),
    Variavel("autor_alinhamento_ao_governo", "H1", "numero", "Alinhamento ao Governo do partido do primeiro autor, quando é deputado"),
    Variavel("dep_voto_anterior_na_proposicao", "H1", "categoria", "O que o deputado fez na última votação passada sobre a mesma proposição: Sim, Não, outro, sem_voto, nenhuma"),
    # --- H2: abertura ------------------------------------------------------------------
    Variavel("objeto", "H2", "categoria", "Objeto identificado antes do voto: texto_base, emenda, destaque, requerimento, outro, nao_identificado"),
    Variavel("ordem_no_dia", "H2", "numero", "Posição da votação na sequência do dia"),
    Variavel("dia_votacoes_encerradas", "H2", "numero", "Votações do mesmo dia já encerradas"),
    Variavel("dia_taxa_sim", "H2", "numero", "Parcela de Sim, de todos os deputados, nas votações do dia já encerradas"),
    Variavel("dep_dia_votos", "H2", "numero", "Votos do deputado nas votações do dia já encerradas"),
    Variavel("dep_dia_taxa_sim", "H2", "numero", "Parcela de Sim do deputado nas votações do dia já encerradas (sem mínimo de votos)"),
    Variavel("dep_dia_alinhamento_ao_governo", "H2", "numero", "Parcela dos votos do deputado no dia iguais à orientação do Governo (sem mínimo)"),
    Variavel("dep_ultimo_voto_no_dia", "H2", "categoria", "O grupo da regra 4: Sim, Não, outro, sem_voto, nenhuma"),
    Variavel("dep_taxa_sim_no_objeto", "H2", "numero", "Parcela de Sim do deputado em votações passadas com o mesmo objeto"),
    Variavel("part_taxa_sim_no_objeto", "H2", "numero", "Parcela de Sim do partido em votações passadas, no mandato, com o mesmo objeto"),
    # --- H3: com a orientação da própria votação ---------------------------------------
    Variavel("orientacao_do_partido", "H3", "categoria", "Orientação que vale para o partido: Sim, Não, Liberado, Obstrução, nenhuma"),
    Variavel("origem_da_orientacao", "H3", "categoria", "partido, federação, bloco ou nenhuma"),
    Variavel("orientacao_do_governo", "H3", "categoria", "Sim, Não, Liberado, Obstrução, nenhuma"),
    Variavel("orientacao_da_oposicao", "H3", "categoria", "A da bancada Oposição ou Minoria, quando existe; senão nenhuma"),
    Variavel("peso_sim", "H3", "numero", "Parcela dos deputados em exercício cujo partido tem orientação Sim"),
    Variavel("peso_nao", "H3", "numero", "Parcela dos deputados em exercício cujo partido tem orientação Não"),
    Variavel("afinidade", "H3", "numero", "Soma de sinal × peso dividida pela soma de |peso|, sobre as bancadas que orientaram Sim (+1) ou Não (-1); peso = concordância do deputado com a orientação dessa bancada, NO MANDATO, menos 0,5; só bancadas com MINIMO_DE_VOTOS em comum no mandato; fica entre -1 e 1"),
    Variavel("dep_divergencia", "H3", "numero", "1 - dep_fidelidade, repetida aqui para o modelo cruzar com a orientação"),
)

VARIAVEIS_POR_HORIZONTE = {
    "H1": tuple(v.nome for v in VARIAVEIS if v.horizonte == "H1"),
    "H2": tuple(v.nome for v in VARIAVEIS if v.horizonte in ("H1", "H2")),
    "H3": tuple(v.nome for v in VARIAVEIS),
}

# Onde as variáveis ficam: dados/variaveis/<captura>/<horizonte>.parquet (não versionado).
# Uma linha por (votação elegível, deputado em exercício no corte); colunas: CHAVE, "dia",
# e as variáveis do horizonte. Nenhuma coluna de desfecho.
PASTA_DAS_VARIAVEIS = "dados/variaveis"


class Modelo(Protocol):
    """Um candidato. Recebe variáveis e devolve probabilidade de Sim."""

    nome: str  # vira a coluna `metodo` das previsões; começa com "modelo-"

    def ajustar(self, variaveis: pd.DataFrame, sim: np.ndarray) -> None:
        """Ajusta com linhas do treino em que o voto foi Sim ou Não. `sim` é 1 ou 0."""
        ...

    def prever(self, variaveis: pd.DataFrame) -> np.ndarray:
        """Probabilidade de Sim de cada linha, estritamente entre 0 e 1."""
        ...


# Um ciclo de modelagem (protocolo, seção 8, parada 2) é um conjunto de candidatos
# declarado em docs/ciclos/ciclo-<n>.md ANTES de qualquer medida. O resultado vai para
# relatorios/ciclo-<n>.json, gerado por `python -m lab ciclo <n>`.
# O `modelo-regras` do ciclo 1 combina as regras que existiam quando o ciclo foi registrado.
# A regra 8 entrou depois e não é entrada dele: senão o candidato deixaria de ser o registrado.
REGRAS_DO_MODELO_REGRAS = (1, 2, 3, 4, 5, 6, 7)
SEMENTE_DOS_MODELOS = 20261229
LIMITE_INFERIOR_DA_PROBABILIDADE = 1e-4  # as previsões são cortadas em [1e-4, 1 - 1e-4]
