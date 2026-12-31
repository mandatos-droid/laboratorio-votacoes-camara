"""Contrato do laboratório: arquivo de ciclo, candidato, referência, ganho e livro de execuções.

Só define formas e nomes (protocolo 2.0, seção 3). Quem segue este contrato:

    ciclos/ciclo-<n>.toml        o registro de um ciclo, escrito antes de qualquer medida
    lab/laboratorio.py           lê o registro, ajusta, prevê, mede e grava o resultado
    relatorios/ciclo-<n>.json    o resultado de um ciclo
    relatorios/execucoes.jsonl   o livro: toda execução, inclusive a que falha

O ciclo 1 é anterior a este contrato: o registro dele é `docs/ciclos/ciclo-1.md` e o
programa é `lab/ciclo.py`. Daqui em diante os ciclos começam no 2.

Regras que valem para todo ciclo:

- O registro entra em commit antes de qualquer execução e não muda depois. O programa
  recusa registro fora de commit, alterado, ou tocado por mais de um commit.
- A execução é feita em clone limpo. O programa recusa se houver alteração fora de
  commit em `CODIGO_DO_LABORATORIO`.
- Toda execução escreve no livro ao começar e ao terminar. Execução sem a linha do fim
  foi interrompida. O livro só cresce.
- Nenhum candidato é escolhido depois de visto o teste: o resultado traz todos os
  candidatos do registro, nas três rodadas, contra a referência.
- O acesso aos dados é o do contrato dos modelos: variáveis de `dados/variaveis`, feitas
  só pela visão de cada votação; regras contadas só no treino. Nada de 2027 em diante.
- O alvo aqui é o voto. Participação e placar entram neste contrato quando o ciclo deles
  for preparado, por mudança revista, antes do registro.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PRIMEIRO_CICLO = 2
PASTA_DOS_CICLOS = "ciclos"  # ciclos/ciclo-<n>.toml
RESULTADO_DO_CICLO = "relatorios/ciclo-{numero}.json"
LIVRO_DE_EXECUCOES = "relatorios/execucoes.jsonl"
# Previsões de um ciclo: dados/previsoes/<captura>/ciclo-<n>/rodada-<r>/<horizonte>/<metodo>.parquet
PASTA_DAS_PREVISOES_DO_CICLO = "ciclo-{numero}"
# O que decide os números de um ciclo. Alteração aqui, fora de commit, faz o programa recusar.
CODIGO_DO_LABORATORIO = ("lab", "ciclos", "requirements.txt", "relatorios/regras.json")

ALVOS = ("voto",)
MAXIMO_DE_CANDIDATOS = 4
FAMILIAS = ("regras", "arvores")  # lista fechada; família nova é mudança de código, com revisão

# Parâmetros que o registro tem de trazer, todos, para cada família. Nada fica implícito.
PARAMETROS = {
    "regras": ("c",),  # força da regularização L2 da regressão logística
    "arvores": ("taxa_de_aprendizado", "arvores", "folhas", "minimo_por_folha"),
}
TODAS = "todas"  # em `entradas`: todas as regras, ou todas as variáveis, que existem no horizonte
TREINOS = ("tudo", "recorte")


@dataclass(frozen=True)
class Recorte:
    """Onde o ciclo é medido: só as linhas em que a variável tem um dos valores.

    `variavel` é uma variável categórica do contrato dos modelos, disponível em todos os
    horizontes do ciclo. É conhecida antes do voto, como toda variável. Sem recorte, o
    ciclo é medido em todas as linhas do teste.
    """

    variavel: str
    valores: tuple[str, ...]


@dataclass(frozen=True)
class Candidato:
    """Uma família, as entradas dela e parâmetros fixos (protocolo 2.0, seção 3).

    `entradas`: na família "regras", números de regras simples; na família "arvores",
    nomes de variáveis do contrato. Em cada horizonte valem as da lista que existem
    nele; nome ou número que não existe em horizonte nenhum é erro. `TODAS` vale por
    todas as do horizonte. `sem` tira entradas, e serve para dizer "todas menos estas".

    `treino`: "tudo" ajusta com todas as linhas de treino; "recorte" ajusta só com as
    linhas de treino que estão no recorte do ciclo.

    `separado_por`: variável categórica do contrato. Se vier, ajusta-se um modelo para
    cada valor dela que tenha pelo menos `minimo_por_grupo` votos de treino, e um modelo
    geral, com todas as linhas, que responde pelos demais valores.

    O ajuste é o do ciclo 1: uma vez por rodada, só com o treino, sem reajuste dentro do
    teste, com `contrato_dos_modelos.SEMENTE_DOS_MODELOS`. Na família "regras" o treino é
    partido pelo dia do meio, como em `lab/ciclo.py`.
    """

    nome: str  # letras minúsculas, números e hífen; nas previsões o método é "ciclo-<n>-<nome>"
    familia: str
    entradas: tuple | str
    parametros: dict
    sem: tuple = ()
    treino: str = "tudo"
    separado_por: str = ""
    minimo_por_grupo: int = 0


@dataclass(frozen=True)
class Ciclo:
    """O que `ciclos/ciclo-<n>.toml` traz. Os nomes dos campos são as chaves do arquivo."""

    numero: int
    pergunta: str  # o que o responsável quer saber, em uma frase
    o_que_se_espera: str  # o resultado que confirmaria a hipótese, escrito antes de medir
    alvo: str
    horizontes: tuple[str, ...]
    candidatos: tuple[Candidato, ...]
    recorte: Recorte | None = None
    descricoes: tuple[str, ...] = field(default=())  # variáveis categóricas pelas quais o resultado é também descrito, sem valer para o ganho


# Campeão de cada alvo e horizonte: o método que foi à primeira prova (D-072), escrito
# como candidato. Só muda por decisão registrada, depois de um ganho revisto.
PARAMETROS_DAS_ARVORES_DO_CICLO_1 = {"taxa_de_aprendizado": 0.1, "arvores": 200, "folhas": 31, "minimo_por_folha": 50}
_REGRAS_DO_CICLO_1 = Candidato("modelo-regras", "regras", (1, 2, 3, 4, 5, 6, 7), {"c": 1.0})
_ARVORES_DO_CICLO_1 = Candidato("modelo-arvores", "arvores", TODAS, PARAMETROS_DAS_ARVORES_DO_CICLO_1)
CAMPEOES = {
    ("voto", "H1"): _REGRAS_DO_CICLO_1,
    ("voto", "H2"): _REGRAS_DO_CICLO_1,
    ("voto", "H3"): _ARVORES_DO_CICLO_1,
}

# Referência (protocolo 2.0, seção 3): em cada rodada e horizonte, entre as regras simples
# do horizonte e o campeão, o método de menor log loss nas linhas em que o ciclo é medido.
# É escolhida no próprio teste, como a melhor regra do protocolo 1: é a mais difícil de vencer.
#
# Veredito de um candidato em uma rodada e horizonte: `medidas.comparar` contra a
# referência, só nas linhas em que o ciclo é medido.
#
# Ganho do ciclo: em algum horizonte, o mesmo candidato vence a referência nas três
# rodadas. "Vence" vale com ou sem relevância, como no ciclo 1; o resultado diz qual.
#
# Conferência do campeão: toda execução refaz o campeão nas três rodadas. O log loss dele
# no teste inteiro tem de ser o publicado na rodada 2 (`relatorios/experimento-1/prova-ensaio.json`)
# e na rodada 3 (`relatorios/prova.json`). Se não for, a execução falha: o programa não
# está medindo o que a primeira prova mediu.
CONFERENCIA_DO_CAMPEAO = {2: "relatorios/experimento-1/prova-ensaio.json", 3: "relatorios/prova.json"}

# A rodada 3 já foi usada uma vez, pela primeira prova. Cada ciclo concluído conta mais uma.
USOS_DA_RODADA_3_ANTES_DO_LABORATORIO = 1

# Livro de execuções: um objeto JSON por linha, com estes campos. `evento` é "inicio" ou
# "fim"; os campos de baixo só existem no fim.
CAMPOS_DO_INICIO = ("execucao", "evento", "ciclo", "commit", "sha256_do_registro", "captura", "quando", "versoes")
CAMPOS_DO_FIM = (*CAMPOS_DO_INICIO, "situacao", "duracao_em_segundos", "erro", "resultado", "sha256_do_resultado")
SITUACOES = ("concluída", "falhou")
