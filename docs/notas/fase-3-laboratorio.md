# Fase 3: laboratório histórico (proposta de contrato)

**Escrita em 30/12/2026, antes de a prova ser aberta. É proposta do coordenador e depende de aprovação do responsável.** Nada aqui muda o método que vai à prova.

## O que a Fase 3 entrega

No documento-base, o critério de saída é: o usuário formula uma hipótese, executa o teste e compara resultados sem alterar código à mão a cada variação.

Hoje isso é quase verdade para quem programa. Um ciclo é registrado em `docs/ciclos/`, roda com `make ciclo` e grava `relatorios/ciclo-<n>.json`. Falta o que deixa o responsável fazer isso sem o coordenador reescrever programa.

| Entrega do documento-base | O que já existe | O que falta |
| --- | --- | --- |
| Configurador | Ciclo descrito em texto; candidatos escritos em `lab/modelos.py` | Ciclo descrito em arquivo que o programa lê |
| Registro de execuções | Relatório por ciclo, com commit, captura e versões | Um livro com todas as execuções, inclusive as que falharam |
| Executor controlado | `make ciclo`, na máquina de quem roda | Execução em sessão separada, em clone limpo |
| Comparador de medidas | `medidas.comparar`, um candidato contra a melhor regra | Ciclos lado a lado, em painel |
| Linha do tempo | Decisões numeradas | Ciclos em ordem, com a hipótese e o desfecho |
| Relatório de reprodução | Cinco reproduções da base | Reprodução de um ciclo em máquina limpa |

## Contrato proposto

### 1. Uma hipótese é um arquivo

`ciclos/ciclo-<n>.toml`, que entra em commit antes de qualquer execução. É o registro do ciclo, e passa a ser o que o programa lê.

| Campo | Conteúdo | Limite |
| --- | --- | --- |
| `pergunta` | A hipótese, em uma frase, e o que se espera ver | Texto livre |
| `horizontes` | Quais de H1, H2 e H3 | Os três existentes |
| `candidatos` | Até quatro, cada um com família, variáveis e parâmetros | Ver abaixo |
| `familia` | `regressao-sobre-regras` ou `arvores` | Lista fechada; família nova é mudança de código, com revisão |
| `variaveis` | Grupos do contrato de variáveis, ou variáveis pelo nome | Só o que está em `lab/contrato_dos_modelos.py` |
| `parametros` | Os da família | Valores fixos; nenhuma busca olhando o teste |

- Variável nova continua sendo mudança de contrato: código, teste de vazamento e revisão. O laboratório combina o que existe; não inventa entrada.
- O arquivo não muda depois de registrado. Mudou, é outro ciclo (D-071).

### 2. Toda execução fica no livro

`relatorios/execucoes.jsonl`, uma linha por execução: ciclo, commit, captura, início, duração, versões, desfecho e o SHA-256 do relatório. Execução que falha também entra.

### 3. Onde se mede, depois da prova

Esta é a decisão que mais pesa, e é do responsável.

| Período | Papel hoje | Papel proposto depois da abertura |
| --- | --- | --- |
| 2019–2024 | Desenvolvimento: rodadas 1 e 2 | Igual |
| 2025–2026 | Prova lacrada | Rodada 3 do desenvolvimento. Deixa de servir como prova: já foi vista |
| 2027 em diante | Lado posterior, capturado todo dia | **Segunda prova lacrada**, aberta uma vez, em data fixada antes |

- Quanto mais ciclos rodam nas mesmas rodadas, mais o melhor resultado se deve ao acaso. O livro de execuções conta os ciclos, e o painel mostra o número ao lado de cada ganho.
- Um ganho no laboratório só vira afirmação depois de confirmado na segunda prova.
- A segunda prova precisa de tamanho mínimo e de data de abertura escritos agora. Proposta: abrir no recesso de julho de 2027, se houver pelo menos 150 votações nominais elegíveis; senão, em dezembro de 2027.
- A captura diária já guarda 2027 em diante. Falta a coleta ao vivo das sessões, que diz a que horas cada orientação ficou pública. Sem ela, H3 continua dependendo de uma suposição sobre esse horário.

### 4. Quem roda

Uma sessão separada, em clone limpo do commit do registro, roda o ciclo e envia o relatório. O coordenador integra e o painel se atualiza. O responsável descreve a hipótese em português; o coordenador escreve o arquivo, e o responsável o aprova antes do commit.

### 5. O que o laboratório não faz

- Não lê a segunda prova.
- Não usa modelo de linguagem para prever nem pontuar votação passada.
- Não escolhe o melhor de vários candidatos depois de ver o teste e o apresenta como resultado único: o relatório mostra todos.

## Decisões pedidas ao responsável

1. O período 2027 em diante vira segunda prova lacrada, com a regra de abertura acima?
2. As três primeiras hipóteses. Sugestões do coordenador, por valor para o produto:
   - **Participação:** prever quem vota e quem falta, o alvo secundário aprovado no Portão 1 e ainda sem modelo.
   - **H3 sem orientação do partido:** quanto do ganho sobrevive quando só há orientação do Governo, a situação de 60% dos votos de 2025.
   - **H1 e H2 por tipo de matéria:** se requerimentos, PECs e projetos se preveem de formas diferentes na véspera, onde hoje nenhum modelo vence as regras.
3. O painel de comparação fica como artefato privado ou vai para o repositório público?
