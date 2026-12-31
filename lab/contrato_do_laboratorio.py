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
- Um ciclo se mede uma vez, em qualquer clone. Antes de ler dado, a execução cria, de
  forma exclusiva, a pasta de previsões do ciclo, que fica em `dados` e é comum a todos
  os clones, com a marca `MARCA_DA_EXECUCAO` dentro. Pasta que já existe é recusa. Se a
  execução falha, o programa apaga as previsões e troca o nome da pasta para
  `PASTA_DA_EXECUCAO_QUE_FALHOU`, com a marca: fica o rastro, e o ciclo pode ser repetido.
- O livro e os resultados em commit têm de estar no disco: o livro de `HEAD` é o começo
  do livro em disco, e todo `relatorios/ciclo-<n>.json` de `HEAD` existe. Os ciclos com
  resultado e os ciclos com execução concluída no livro têm de ser os mesmos; se não
  forem, o programa recusa até a linha que falta ser fechada (`--fechar`).
- O registro de um ciclo é sempre o mesmo: execução nova de um ciclo cujo registro tem
  outro SHA-256 no livro é recusada, e o commit do registro tem de estar em um ramo
  remoto do clone.
- Nenhum candidato é escolhido depois de visto o teste: o resultado traz todos os
  candidatos do registro, nas três rodadas, contra a referência.
- O acesso aos dados é o do contrato dos modelos: variáveis de `dados/variaveis`, feitas
  só pela visão de cada votação; regras contadas só no treino. Nada de 2027 em diante.
- Os alvos são o voto, a participação e o placar (protocolo 2.0, seções 4, 4.1 e 4.2).
  No placar a unidade é a votação, e o candidato é um método de intervalo: veja o fim
  deste arquivo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

PRIMEIRO_CICLO = 2
PASTA_DOS_CICLOS = "ciclos"  # ciclos/ciclo-<n>.toml
RESULTADO_DO_CICLO = "relatorios/ciclo-{numero}.json"
LIVRO_DE_EXECUCOES = "relatorios/execucoes.jsonl"
# Previsões de um ciclo: dados/previsoes/<captura>/ciclo-<n>/rodada-<r>/<horizonte>/<metodo>.parquet
PASTA_DAS_PREVISOES_DO_CICLO = "ciclo-{numero}"
MARCA_DA_EXECUCAO = "execucao.json"  # dentro da pasta de previsões do ciclo: quem a criou, de que commit e quando
PASTA_DA_EXECUCAO_QUE_FALHOU = "ciclo-{numero}-falhou-{execucao}"
# O que decide os números de um ciclo. Alteração aqui, fora de commit, faz o programa recusar.
# Também é recusa: arquivo `.py` não rastreado, mesmo ignorado, na raiz ou em `lab`.
CODIGO_DO_LABORATORIO = (
    "lab",
    "ciclos",
    "requirements.txt",
    "relatorios/regras.json",
    "relatorios/regras-de-participacao.json",
    "relatorios/prova.json",
    "relatorios/ciclo-1.json",
    "relatorios/experimento-1/prova-ensaio.json",
)

ALVOS = ("voto", "participacao", "placar")
MAXIMO_DE_CANDIDATOS = 4
FAMILIAS = ("regras", "arvores")  # lista fechada; família nova é mudança de código, com revisão

# Parâmetros que o registro tem de trazer, todos, para cada família. Nada fica implícito.
PARAMETROS = {
    "regras": ("c",),  # força da regularização L2 da regressão logística
    "arvores": ("taxa_de_aprendizado", "arvores", "folhas", "minimo_por_folha"),
}
# Faixa aceita de cada parâmetro, com as duas pontas. Fora dela o registro é recusado.
FAIXAS_DOS_PARAMETROS = {
    "c": (1e-4, 1e4),
    "taxa_de_aprendizado": (1e-3, 1.0),
    "arvores": (1, 5000),
    "folhas": (2, 1024),
    "minimo_por_folha": (1, 100_000),
}
# Dois candidatos com a mesma família, entradas, parâmetros, treino e separação são o
# mesmo candidato com dois nomes: o registro é recusado.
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
    linhas de treino que estão no recorte do ciclo. Na família "regras", o que se
    restringe ao recorte é a regressão, ajustada na segunda metade do treino; as regras
    continuam contadas com todas as linhas da primeira metade, como em toda medida delas.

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
    ressalvas: str  # o que já se sabia antes de medir e limita a leitura do resultado; obrigatório, nem que seja "nenhuma"
    alvo: str
    horizontes: tuple[str, ...]
    candidatos: tuple[Candidato, ...]
    recorte: Recorte | None = None
    # Variáveis categóricas pelas quais o resultado é também descrito, sem valer para o ganho.
    # Cada uma tem de existir em pelo menos um horizonte do ciclo, e é descrita só nos
    # horizontes em que existe (a orientação do partido, por exemplo, só existe em H3).
    descricoes: tuple[str, ...] = field(default=())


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
# Mínimo de dias: o intervalo sai da reamostragem de dias de votação, e com poucos dias
# ele fica estreito demais (com 2 dias, um candidato sem ganho nenhum "vence" em 25% das
# vezes; com 30, em 3%). Se, em uma rodada, as linhas em que o ciclo é medido tiverem
# menos de `MINIMO_DE_DIAS` dias com voto Sim ou Não, não há veredito nessa rodada e
# horizonte (`SEM_VEREDITO`), e portanto não há ganho. A contagem é feita antes de ajustar.
MINIMO_DE_DIAS = 30
SEM_VEREDITO = "sem veredito: poucos dias"
#
# Ganho do ciclo: em algum horizonte, o mesmo candidato vence a referência nas três
# rodadas. "Vence" vale com ou sem relevância, como no ciclo 1; o resultado diz qual.
#
# Ganho em recorte vale só para o recorte. Ele não muda o campeão do horizonte: para isso,
# o método inteiro (o candidato nas linhas do recorte e o campeão nas demais) tem de ser
# registrado em outro ciclo e vencer no teste inteiro. E ganho nenhum conta antes da
# revisão independente (protocolo 2.0, seção 3, passo 5).
#
# Conferência do campeão: toda execução refaz o campeão nas três rodadas. O log loss dele
# no teste inteiro tem de ser o publicado na rodada 1 (`relatorios/ciclo-1.json`), na
# rodada 2 (`relatorios/experimento-1/prova-ensaio.json`) e na rodada 3
# (`relatorios/prova.json`). Se não for, a execução falha: o programa não está medindo o
# que a primeira prova mediu.
CONFERENCIA_DO_CAMPEAO = {1: "relatorios/ciclo-1.json", 2: "relatorios/experimento-1/prova-ensaio.json", 3: "relatorios/prova.json"}

# Conferência das variáveis: `dados/` não é versionado, e em H1 e H2 o campeão não lê
# variável nenhuma. Por isso, em todo horizonte de um ciclo que tenha candidato da
# família "arvores", a execução refaz também as árvores do ciclo 1 (todas as variáveis do
# horizonte, parâmetros do ciclo 1) nas rodadas 1 e 2, e o log loss delas no teste inteiro
# tem de ser o de `relatorios/ciclo-1.json`. Em H3 é o próprio campeão. Na rodada 3 de H1 e
# H2 não há número publicado das árvores: fica o limite, dito no resultado.
CONFERENCIA_DAS_VARIAVEIS = {1: "relatorios/ciclo-1.json", 2: "relatorios/ciclo-1.json"}
# O resultado traz o SHA-256 de cada arquivo lido de `dados` (variáveis e previsões das regras).

# A rodada 3 já foi usada uma vez, pela primeira prova. Cada ciclo concluído conta mais uma.
USOS_DA_RODADA_3_ANTES_DO_LABORATORIO = 1
# O ciclo 1 comparou dois candidatos em três horizontes, nas rodadas 1 e 2. Entram na conta
# de `comparacoes_ate_aqui`, que soma candidatos vezes horizontes de todos os ciclos.
COMPARACOES_ANTES_DO_LABORATORIO = 6

# Livro de execuções: um objeto JSON por linha, com estes campos. `evento` é "inicio" ou
# "fim"; os campos de baixo só existem no fim.
CAMPOS_DO_INICIO = ("execucao", "evento", "ciclo", "commit", "sha256_do_registro", "captura", "quando", "versoes")
CAMPOS_DO_FIM = (*CAMPOS_DO_INICIO, "situacao", "duracao_em_segundos", "erro", "resultado", "sha256_do_resultado")
SITUACOES = ("concluída", "falhou")


# ---------------------------------------------------------------------------------------
# Alvo de participação (protocolo 2.0, seção 4.1)
# ---------------------------------------------------------------------------------------
#
# Linha: cada deputado em exercício no corte, em cada votação elegível: as mesmas linhas
# das previsões do voto. Desfecho: 1 se o deputado registrou Sim ou Não; 0 em qualquer
# outro caso (Abstenção, Obstrução, Artigo 17, nenhum registro). O desfecho só é juntado
# depois de a previsão existir, como no voto.
#
# Regras de referência. Cada uma separa as linhas em grupos, só com variáveis do contrato
# dos modelos (`dados/variaveis`, feitas pela visão de cada votação). A probabilidade de um
# grupo é a frequência de registro dele no treino da rodada, somando 1 registro e 1 não
# registro. Linha sem sinal, ou de grupo sem nenhuma linha no treino, desce para a regra
# de `DESCIDA_DA_PARTICIPACAO`.
#
#   P1 (H1)  um grupo só
#   P2 (H1)  `dep_participacao` em `FAIXAS_DA_P2` faixas iguais de 0 a 1 (a última inclui o 1);
#            sem valor: sem sinal
#   P3 (H2)  `dep_ultimo_voto_no_dia` reduzido a "registrou" (Sim ou Não) e "nao_registrou"
#            (outro ou sem_voto), cruzado com `dep_participacao` em `FAIXAS_DA_P3` faixas
#            iguais mais a faixa "sem_historico"; "nenhuma" votação encerrada no dia: sem sinal
#   P4 (H3)  `orientacao_do_partido` reduzida a "sim_ou_nao", "obstrucao", "liberado" e
#            "nenhuma", cruzada com o sinal da P3 em três valores: "registrou",
#            "nao_registrou" e "primeira_do_dia"; sempre tem sinal
#   P5 (H3)  os três sinais cruzados: a orientação reduzida da P4 (4 valores), o sinal do dia
#            da P4 (3 valores) e `dep_participacao` nas faixas da P3 (`FAIXAS_DA_P3` mais
#            "sem_historico"); 72 grupos; sempre tem sinal; grupo sem linha no treino desce
#            para a P4. Entrou depois de P1 a P4 medidas (protocolo 2.3), para a régua não
#            deixar de fora o histórico que a P3 usa. As regras P1 a P4 não mudam com ela.
REGRAS_DE_PARTICIPACAO_POR_HORIZONTE = {"H1": (1, 2), "H2": (1, 2, 3), "H3": (1, 2, 3, 4, 5)}
DESCIDA_DA_PARTICIPACAO = {1: None, 2: 1, 3: 2, 4: 3, 5: 4}
FAIXAS_DA_P2 = 10
FAIXAS_DA_P3 = 5
NOME_DA_REGRA_DE_PARTICIPACAO = "regra-p{numero}"  # o `metodo` nas previsões

# Previsões de participação: as colunas das previsões do voto (`rodada.COLUNAS`), em que
# `p_sim` passa a se chamar `P_REGISTRA`. O `voto` juntado depois é o da tabela de votos.
P_REGISTRA = "p_registra"
# dados/previsoes/<captura>/participacao/rodada-<r>/<horizonte>/<metodo>.parquet
PASTA_DAS_REGRAS_DE_PARTICIPACAO = "participacao"
# Medidas das regras de participação nas três rodadas, geradas por `python -m lab participacao`.
MEDIDAS_DA_PARTICIPACAO = "relatorios/regras-de-participacao.json"

# Medida: log loss em todas as linhas, e o veredito de `medidas.veredito`, com os mesmos
# limites. Para não mexer em `lab/medidas.py`, a tabela de participação é levada à forma
# do voto antes de medir: `p_sim` recebe `p_registra` e `voto` recebe "Sim" onde houve
# registro e "Não" onde não houve. Assim `medidas.comparar`, `medidas.medir`,
# `medidas.recortes` e `medidas.curva_de_calibracao` valem sem mudança. Os blocos de
# divergência e de placar de `medidas.resumo` não têm sentido aqui e ficam de fora.
#
# No laboratório, com `alvo = "participacao"`:
# - o treino das árvores são todas as linhas do período de treino, e não só as de voto
#   Sim ou Não; o desfecho é o registro;
# - a família "regras" é a regressão sobre o logit das regras P do horizonte; `entradas`
#   são números de regras P; o treino é partido pelo dia do meio, como no voto;
# - não há campeão: a referência é a regra P de menor log loss nas linhas medidas, e a
#   conferência do campeão não se aplica. A conferência das variáveis continua valendo,
#   com as árvores do ciclo 1 no alvo do voto;
# - as previsões das regras P gravadas são conferidas contra `MEDIDAS_DA_PARTICIPACAO`,
#   regra a regra, como as do voto contra `relatorios/regras.json`;
# - o mínimo de dias conta dias com linha, e não dias com voto Sim ou Não.


# ---------------------------------------------------------------------------------------
# Alvo do placar (protocolo 2.0, seção 4.2)
# ---------------------------------------------------------------------------------------
#
# Unidade: a votação elegível do teste. Alvo: o número de votos Sim registrados nela.
#
# Ponto: soma, sobre os deputados em exercício no corte (as linhas das previsões do voto),
# de q = r * p, em que p é a probabilidade de Sim do campeão do voto no horizonte
# (`CAMPEOES`), ajustado só com o treino, e r é a probabilidade de registrar voto da regra
# de participação `REGRA_P_DO_PLACAR[horizonte]`, contada só no treino.
#
# Duas referências (protocolo 2.5):
#   `METODO_INDEPENDENTE`  ponto mais ou menos `Z_DO_INTERVALO` vezes a raiz da soma de q * (1 - q)
#   `METODO_SEM_MODELO`    o mesmo intervalo para toda votação de teste: do quantil de 2,5% ao
#                          de 97,5% do placar real nas votações elegíveis do treino inteiro da
#                          rodada (`numpy.quantile`, interpolação linear). Não usa p nem r.
# A referência a vencer é, em cada rodada e horizonte, a de menor escore médio no teste
# (empate: `METODO_SEM_MODELO`). O resultado traz as medidas das duas.
#
# Um candidato do placar é um método de intervalo, de uma família de
# `FAMILIAS_DO_PLACAR`, sobre o mesmo ponto. Todas tiram o tamanho do intervalo dos erros
# em votações de calibração, que são a segunda metade do treino, partido pelo dia do meio
# (`ciclo.partir_treino`): para elas, p e r vêm de modelo e regra ajustados só na primeira
# metade. O quantil é o conforme: com n votações de calibração, o valor de ordem
# ceil((n + 1) * NIVEL_DO_INTERVALO) dos escores em ordem crescente; se essa ordem passar
# de n, o maior escore.
#
#   "conforme"            escore = |placar real - ponto|; intervalo = ponto +- quantil
#   "conforme-escalado"   escore = |placar real - ponto| / raiz da soma de q*(1-q);
#                         intervalo = ponto +- quantil * essa raiz na votação de teste
#   "conforme-por-faixa"  como "conforme", com um quantil para cada faixa da parcela de Sim
#                         prevista (ponto dividido pela soma de r), nas faixas de
#                         `FAIXAS_DO_PLACAR`; faixa com menos de `minimo_por_faixa`
#                         votações de calibração usa o quantil de todas
#
# No registro de um ciclo de placar, cada candidato traz `nome`, `familia` e `parametros`
# (só "conforme-por-faixa" tem parâmetro: `minimo_por_faixa`, inteiro de 20 a 10000: com
# menos de 20 votações de calibração o quantil conforme de 95% não existe). Os
# campos `entradas`, `sem`, `treino`, `separado_por` e `minimo_por_grupo` não existem
# neste alvo, e o ciclo não tem recorte nem descrições.
FAMILIAS_DO_PLACAR = ("conforme", "conforme-escalado", "conforme-por-faixa")
PARAMETROS_DO_PLACAR = {"conforme": (), "conforme-escalado": (), "conforme-por-faixa": ("minimo_por_faixa",)}
METODO_INDEPENDENTE = "independente"
METODO_SEM_MODELO = "sem-modelo"
QUANTIS_DO_SEM_MODELO = (0.025, 0.975)
MINIMO_POR_FAIXA_ACEITO = (20, 10_000)
REGRA_P_DO_PLACAR = {"H1": 2, "H2": 3, "H3": 5}
NIVEL_DO_INTERVALO = 0.95
Z_DO_INTERVALO = 1.96
FAIXAS_DO_PLACAR = (1 / 3, 2 / 3)  # limites internos: [0, 1/3), [1/3, 2/3), [2/3, 1]

# Medidas, por rodada e horizonte, sobre as votações de teste:
#   cobertura   parcela com limite de baixo <= placar real <= limite de cima
#   largura     média de limite de cima menos limite de baixo
#   escore      média de: largura + (2 / (1 - NIVEL)) * (baixo - real, se real < baixo)
#               + (2 / (1 - NIVEL)) * (real - cima, se real > cima)
#   erro_do_ponto  média de |real - ponto| (igual para todos os métodos)
# Cada uma com intervalo de 95% por reamostragem de dias de votação, com as mesmas
# reamostragens e semente de `lab/medidas.py`.
#
# Veredito de um candidato: `VENCE_O_PLACAR` se cumprir as três condições:
#   (1) o intervalo da diferença de escore (candidato menos a referência a vencer,
#       pareado nos mesmos dias) fica todo abaixo de zero;
#   (2) a cobertura do candidato está em `COBERTURA_ACEITA`, com as duas pontas;
#   (3) o intervalo de 95% da cobertura do candidato, pela mesma reamostragem de dias,
#       contém `NIVEL_DO_INTERVALO` (com as duas pontas).
# Senão `NAO_VENCE_O_PLACAR`, com os motivos ao lado, todos os que valerem: "escore",
# "estreito demais", "largo demais", "cobertura incompatível com 95%". Com menos de
# `MINIMO_DE_DIAS` dias de teste (dias, não votações): `SEM_VEREDITO`.
# Ganho do ciclo: o mesmo candidato vence nas três rodadas de algum horizonte.
# Ganho no placar não cria campeão (protocolo 2.5).
COBERTURA_ACEITA = (0.90, 0.99)
VENCE_O_PLACAR = "vence"
NAO_VENCE_O_PLACAR = "não vence"

# Previsões do placar: uma linha por votação de teste e método, com `id_votacao`, `dia`,
# `horizonte`, `metodo`, `ponto`, `baixo`, `cima` e, juntado depois, `sim` (o placar real).
# dados/previsoes/<captura>/ciclo-<n>/rodada-<r>/<horizonte>/<metodo>.parquet
#
# Conferências de toda execução: o campeão do voto refeito tem de dar o log loss publicado
# nas três rodadas (`CONFERENCIA_DO_CAMPEAO`), e as previsões da regra P usada têm de ser
# as de `MEDIDAS_DA_PARTICIPACAO`, como nos outros alvos.
