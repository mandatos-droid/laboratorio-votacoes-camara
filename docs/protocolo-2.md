# Protocolo do laboratório e da segunda prova

**Versão 2.5.** A versão 2.0 foi aprovada pelo responsável em 31/12/2026 (D-087). A 2.1 acrescenta duas regras mais estritas, pedidas pela revisão independente da troca dos períodos. A 2.2 define o alvo de participação e as regras de referência dele (seção 4.1), antes de qualquer medida, como a decisão D-088 autoriza. A 2.3 acrescenta a regra P5, pedida pela revisão independente do código da participação. A 2.4 define o alvo do placar, a medida do intervalo e o veredito (seção 4.2), antes de qualquer medida. A 2.5 endurece o veredito do placar, a pedido da revisão independente do código, ainda antes de qualquer medida. Todas esperam a confirmação do responsável (seção 8). Vale para a Fase 3 em diante. O [protocolo do primeiro experimento](protocolo.md) fica como está: ele não muda depois de aberta a prova.

A partir daqui, mudança neste protocolo é registrada na seção 8 e em `docs/decisoes.md`, com data e motivo. Nenhuma mudança é feita depois de aberta a segunda prova.

## 1. O que muda e o que não muda

| Assunto | Primeiro experimento | Daqui em diante |
| --- | --- | --- |
| Unidade, horizontes, votação elegível, medidas | Seções 2, 3 e 7 do protocolo 1 | Iguais |
| Regras simples | Oito, seções 6.1 a 6.4 | Iguais. Regra nova só entra como hipótese de um ciclo |
| Períodos | Desenvolvimento 2019–2024, prova 2025–2026 | Desenvolvimento 2019–2026, segunda prova 2027 em diante |
| Quem propõe o que testar | O protocolo | O responsável, por hipótese registrada |
| Critério de veredito | Seção 8 do protocolo 1 | Igual, por alvo |
| Regra de falha depois da abertura | Seção 8.1 do protocolo 1 | Igual |

## 2. Períodos

| Uso | Treino | Teste | Situação do teste |
| --- | --- | --- | --- |
| Rodada 1 | 2019–2020 | 2021–2022 | Visto muitas vezes |
| Rodada 2 | 2019–2022 | 2023–2024 | Visto muitas vezes |
| Rodada 3 | 2019–2024 | 2025–2026 | Era a primeira prova. Visto uma vez, com o método do ciclo 1 |
| **Segunda prova** | 2019–2026 | **2027 em diante** | Lacrado desde 31/12/2026 |

- A rodada 3 é o teste mais limpo que o desenvolvimento tem, e deixa de ser limpo a cada ciclo que a usa. O relatório de cada ciclo diz quantos ciclos já a tinham usado.
- O que já se sabe de 2025–2026: o resultado da primeira prova, que está no [relatório](relatorio.md). Nenhuma variável, regra ou parâmetro foi ajustado nele.
- O que já foi visto de 2027 em diante: nada. Qualquer leitura estrutural futura é anotada aqui antes de ser feita.
- **Leitura estrutural anotada em 31/12/2026, antes de existir dado de 2027:** a captura diária publica, na ficha de cada dia, quantas unidades entraram, mudaram ou saíram em cada tabela, inclusive as de 2027. Ela conta linhas. Não lê o sentido de voto nem de orientação, e nenhuma medida de comportamento é feita sobre 2027.

## 3. Um ciclo do laboratório

1. **Hipótese.** O responsável diz, em português, o que quer saber. O coordenador escreve o arquivo do ciclo, `ciclos/ciclo-<n>.toml`, com a pergunta, o alvo, os horizontes, até quatro candidatos e a referência a vencer.
2. **Registro.** O arquivo entra em commit, aprovado pelo responsável, antes de qualquer execução. Não muda depois. Mudou, é outro ciclo.
3. **Execução.** Uma sessão separada roda o ciclo em clone limpo desse commit e devolve o relatório. Toda execução, inclusive a que falha, ganha uma linha em `relatorios/execucoes.jsonl`.
4. **Leitura.** O relatório mostra todos os candidatos, nas três rodadas, contra a referência. Não se escolhe o melhor depois de ver o teste.
5. **Revisão.** Um revisor independente tenta quebrar o ciclo que tiver ganho, antes de ele contar.

| Termo | Definição |
| --- | --- |
| Candidato | Uma família de modelo, uma lista de variáveis do contrato e parâmetros fixos |
| Família | Lista fechada, em código: regressão sobre regras e árvores, hoje. Família nova é mudança de código, com revisão |
| Variável | Só as do contrato (`lab/contrato_dos_modelos.py`). Variável nova é mudança de contrato, com teste de vazamento e revisão, e entra em um ciclo próprio |
| Referência | A melhor regra simples do recorte, ou o método campeão do alvo, o que for mais difícil de vencer |
| **Ganho do ciclo** | O mesmo candidato vence a referência, pelo critério de veredito, **nas três rodadas** |
| Campeão | O candidato com ganho mais recente em um alvo e horizonte. Começa sendo o método da primeira prova |

- **Ganho no laboratório não é resultado.** Quanto mais ciclos, maior a chance de um ganho por acaso. Só a segunda prova confirma.
- Dois ciclos seguidos sem ganho em um alvo: o alvo para, e o que existe vai à segunda prova.

## 4. Alvos

| Alvo | Definição | Medida principal | Referência inicial |
| --- | --- | --- | --- |
| **Voto** | Sim ou Não, entre quem votou Sim ou Não | Log loss | A melhor regra do horizonte; em H3, também o modelo de árvores do ciclo 1 |
| **Participação** | O deputado em exercício registra Sim ou Não, ou não | Log loss | Taxa de participação do deputado em votações passadas; em H2, se ele participou da votação anterior do dia |
| **Placar** | Número de votos Sim da votação, com intervalo de 95% | Cobertura do intervalo, com a largura ao lado | A soma das probabilidades do campeão do voto, com o intervalo que supõe votos independentes |

- **Participação:** obstrução, abstenção e ausência contam como "não registra Sim ou Não". A obstrução é decisão política e fica como recorte, não como alvo, neste primeiro ciclo.
- **Placar:** um intervalo só é melhor se cobre perto de 95% sem ficar largo demais. A medida que junta as duas coisas, e o que conta como "largo demais", são definidos no registro do ciclo do placar, antes de rodar.
- As referências de participação e de placar são regras novas. Elas são definidas por escrito, com os grupos, antes de serem medidas, como as regras do protocolo 1.

### 4.1 Participação: alvo, medida e regras de referência

Escrito antes de existir código que meça este alvo.

| Item | Definição |
| --- | --- |
| Linha | Cada deputado em exercício no corte, em cada votação elegível. São as mesmas linhas das previsões do voto |
| Desfecho | 1 se o deputado registrou Sim ou Não; 0 em qualquer outro caso: Abstenção, Obstrução, Artigo 17 ou nenhum registro |
| Previsão | Probabilidade de registrar Sim ou Não, estritamente entre 0 e 1 |
| Medida principal | Log loss, em todas as linhas |
| Medidas de apoio | Brier, erro de calibração em 10 faixas e acerto com corte em 0,5 |
| Intervalo e veredito | Os da seção 8 do protocolo 1: reamostragem de dias, redução mínima de 5% e piora de calibração de no máximo 0,01 |

As regras de referência seguem o molde das regras do voto. Cada uma separa as linhas em grupos, só com o que era público no corte. A probabilidade de um grupo é a frequência de registro dele no treino, somando 1 registro e 1 não registro. Onde a regra não tem sinal, vale a regra indicada.

| Regra | Horizonte | Grupos | Sem sinal |
| --- | --- | --- | --- |
| P1. Taxa geral | H1 | Um grupo só | Sempre tem sinal |
| P2. Histórico do deputado | H1 | A parcela das votações passadas em que o deputado registrou Sim ou Não (a variável `dep_participacao`), em dez faixas iguais de 0 a 1; a última inclui o 1 | Deputado com menos de 20 votações passadas: vale a P1 |
| P3. Última votação do dia | H2 | Dois sinais cruzados: se o deputado registrou Sim ou Não na última votação encerrada do dia, ou não; e a parcela da P2 em cinco faixas iguais, mais a faixa "sem histórico". São 12 grupos | Nenhuma votação encerrada no dia: vale a P2 |
| P4. Orientação do partido | H3 | Dois sinais cruzados: a orientação que vale para o partido do deputado (Sim ou Não; Obstrução; Liberado; nenhuma); e o que ele fez na última votação encerrada do dia (registrou; não registrou; primeira do dia). São 12 grupos | Grupo sem nenhuma linha no treino: vale a P3 |
| P5. Os três sinais | H3 | Os três sinais cruzados: a orientação do partido, como na P4 (4 valores); a última votação do dia, como na P4 (3 valores); e a parcela da P2 em cinco faixas iguais, mais "sem histórico" (6 valores). São 72 grupos | Grupo sem nenhuma linha no treino: vale a P4 |

- Em cada horizonte valem as regras dele e as dos anteriores: H1 tem P1 e P2; H2 tem P1 a P3; H3 tem P1 a P5. A referência é a de menor log loss no teste, como no voto.
- **A P5 entrou depois de as quatro primeiras estarem medidas** (versão 2.3). A revisão independente mostrou que a P4 deixa de fora o histórico do deputado, que a P3 usa, e que por isso perde para a P3 em duas das três rodadas: bastaria a um candidato juntar as duas para vencer a régua. A P5 é a tabela inteira dos três sinais, escrita sem olhar nenhum número além desses. Só pode tornar a referência mais difícil de vencer.
- A P3 e a P4 cruzam dois sinais de propósito. No voto, a régua de H3 era fraca até a regra 8, e uma tabela de 30 grupos explicava metade do ganho do modelo (revisão do ciclo 1). Aqui a régua já nasce com a tabela.
- Recorte declarado: em H3, as linhas em que a orientação do partido é Obstrução são lidas à parte. Não vale para o ganho.
- Não há campeão de participação ainda. O primeiro ciclo é medido contra a melhor regra.

### 4.2 Placar: alvo, medida do intervalo e veredito

Escrito antes de existir código que meça este alvo. O que se sabe de antes: na primeira prova, em H3, o intervalo que supõe votos independentes cobriu o placar real em 26,5% das votações, quando deveria cobrir 95%.

| Item | Definição |
| --- | --- |
| Unidade | Cada votação elegível do teste. Não é mais o par deputado e votação |
| Alvo | O número de votos Sim registrados na votação |
| Previsão do ponto | A soma, sobre os deputados em exercício no corte, de: probabilidade de registrar voto vezes probabilidade de Sim |
| De onde vêm as duas probabilidades | A de Sim, do campeão do voto no horizonte, ajustado só com o treino. A de registrar, da regra de participação de número mais alto do horizonte (P2 em H1, P3 em H2, P5 em H3), contada só no treino. Não se usa candidato de participação: o ciclo dele ainda não foi revisto |
| Previsão do intervalo | Dois números, o limite de baixo e o de cima, que devem conter o placar real em 95% das votações |
| Referência com modelo | O intervalo que supõe votos independentes: ponto mais ou menos 1,96 vez a raiz da soma, sobre os deputados, de q vezes (1 − q), em que q é a probabilidade de o deputado votar Sim (registrar vezes Sim) |
| Referência sem modelo | O mesmo intervalo para toda votação: do quantil de 2,5% ao de 97,5% do placar real nas votações elegíveis do treino. Não usa modelo nem regra nenhuma |
| Referência a vencer | Das duas, a de menor escore do intervalo no teste, em cada rodada e horizonte |

Medidas, por rodada e horizonte:

| Medida | Conta | Para quê |
| --- | --- | --- |
| Cobertura | Parcela das votações de teste cujo placar real está dentro do intervalo | A meta é 95% |
| Largura | Média de limite de cima menos limite de baixo, em votos | Intervalo largo cobre sempre e não informa |
| **Escore do intervalo** | Média, sobre as votações, de: largura, mais 40 vezes o quanto o placar real ficou abaixo do limite de baixo, mais 40 vezes o quanto ficou acima do limite de cima. O 40 é 2 dividido por 0,05 | É a medida que junta as duas coisas. Menor é melhor. Pune o intervalo largo pela largura e o estreito pelos erros |
| Erro do ponto | Média do valor absoluto de placar real menos ponto | É igual para todos os métodos de intervalo do ciclo; serve para dar a escala |

- O escore do intervalo é a regra de pontuação usual para intervalos centrais (Gneiting e Raftery, 2007). Quem declara o intervalo que de fato acredita tem o menor escore esperado.
- **Veredito de um método de intervalo, em uma rodada e horizonte:** ele vence se cumprir três condições. (1) O intervalo de 95% da diferença do escore médio para a referência a vencer, por reamostragem de dias de votação, fica todo abaixo de zero. (2) A cobertura dele fica entre 90% e 99%: acima de 99% é "largo demais"; abaixo de 90%, "estreito demais". (3) O intervalo de 95% da cobertura, pela mesma reamostragem, contém os 95%. Faltando uma, não vence, e o resultado diz qual.
- **Por que duas referências e três condições (versão 2.5).** A referência com modelo é estreita demais: na primeira prova cobriu 26,5% das votações em H3. Qualquer intervalo de tamanho razoável a vence no escore, até um que não use modelo nenhum. Por isso entra a referência sem modelo, e vale a mais difícil das duas. E a cobertura medida em um teste é só uma estimativa: um método que cobre 92% de verdade passaria na faixa de 90% a 99% na maior parte das vezes. Por isso a terceira condição.
- **Ganho no placar não cria campeão.** O que vai à segunda prova como intervalo do placar é decisão do responsável, depois da revisão do ciclo.
- **Ganho do ciclo:** o mesmo método vence nas três rodadas, em algum horizonte, como nos outros alvos.
- Os métodos de intervalo de um ciclo são calibrados só com o treino. O treino é partido pelo dia do meio: os modelos que dão as probabilidades são ajustados na primeira metade, e o tamanho do intervalo é tirado dos erros na segunda. Depois os modelos são ajustados no treino inteiro e preveem o teste. O teste não entra em nenhuma das duas etapas.

## 5. As quatro primeiras hipóteses

Cada uma vira um ciclo com registro próprio. A ordem é proposta do coordenador: da que menos depende de código novo para a que mais depende.

| Ordem | Hipótese | Pergunta | O que precisa antes |
| --- | --- | --- | --- |
| 1 | H3 sem orientação do partido | Nos votos em que o partido não orienta, um candidato vence a regra 8? Quanto do ganho geral vem deles? | Nada: recorte do que já existe |
| 2 | H1 e H2 por tipo de matéria | Na véspera e na abertura, o voto se prevê melhor em algum tipo de proposição? Um candidato que trata os tipos em separado vence a melhor regra? | Nada: variáveis já existem |
| 3 | Participação | Dá para prever quem registra voto melhor que a taxa histórica do deputado? | Alvo novo no contrato das previsões; duas regras de referência |
| 4 | Placar | Dá para dar um intervalo que cubra o placar real em cerca de 95% das votações? | Alvo novo; medida do intervalo; um modo de tratar votos que erram juntos |

## 6. Segunda prova

- **Abertura:** uma única vez. No recesso de julho de 2027, se houver pelo menos 150 votações nominais elegíveis do Plenário desde 01/02/2027; senão, em dezembro de 2027. Contar votações elegíveis é leitura estrutural e fica anotada.
- **O que vai:** por alvo e horizonte, o campeão, congelado em commit. Vai também o método da primeira prova, sem retoque, para medir se o ganho de H3 persiste em um terceiro período.
- **Critério:** o da seção 8 do protocolo 1, contra a melhor regra na própria prova.
- **Programa:** o da primeira prova, adaptado e revisto de novo antes de julho. Até lá, o código não tem caminho que leia 2027 em diante para regra, variável ou modelo.
- **Regra de falha:** a seção 8.1 do protocolo 1, casos A a E.

## 7. O lacre de 2027

- A construção do desenvolvimento lê até 31/12/2026. Nada de 2027 em diante entra em tabela, variável, regra ou modelo.
- **O desenvolvimento do laboratório é o da captura de referência, de 28/12/2026.** A fonte regrava os arquivos todo dia, e uma captura feita em 2027 traz, em linhas de anos anteriores, o que aconteceu em 2027: um coautor novo, uma ementa reescrita, a lista de uma frente. Por isso a base, as regras, as variáveis, os modelos e os ciclos só rodam sobre captura anterior a 01/01/2027, e o programa recusa as outras. Trocar a captura de referência é mudança deste protocolo.
- A captura diária continua guardando 2027 em diante, com o conteúdo, no branch `capturas`. É esse registro que permitirá, na segunda prova, usar só o que o sistema tinha visto antes de cada votação. O laboratório não lê esse registro.
- **Coleta ao vivo.** A partir de 02/2027, em dia de sessão, uma tarefa agendada consulta as páginas de votação a intervalos curtos e registra a que horas cada orientação apareceu. É o dado que falta para H3: hoje se supõe que as orientações eram públicas antes do voto. O desenho da tarefa é aprovado em separado, antes de fevereiro.

## 8. Mudanças

| Versão | Data | Mudança | Origem |
| --- | --- | --- | --- |
| 2.0 | 31/12/2026 | Primeira versão: períodos, ciclo do laboratório, alvos, quatro hipóteses, segunda prova e lacre de 2027 | D-086 e proposta do coordenador, aprovada pelo responsável (D-087) |
| 2.1 | 31/12/2026 | Seção 7: o desenvolvimento do laboratório é o da captura de 28/12/2026, e o programa recusa captura de 2027 em diante. Seção 2: fica anotada a leitura estrutural que a captura diária faz de 2027 (contagem de linhas). As duas mudanças só apertam o lacre | Revisão independente da troca dos períodos (`docs/revisoes/troca-dos-periodos-revisao.md`, achados 1 e 11). Adotadas pelo coordenador com o responsável ausente; a confirmar por ele (D-091) |
| 2.2 | 31/12/2026 | Seção 4.1, nova: definição do alvo de participação, da medida e das quatro regras de referência (P1 a P4), com os grupos | A seção 4 pedia a definição por escrito antes da medida. Escrita pelo coordenador, com o responsável ausente (D-088); a confirmar por ele (D-093) |
| 2.3 | 31/12/2026 | Seção 4.1: regra P5, com os três sinais cruzados, em H3. Entrou depois de P1 a P4 medidas, para endurecer a régua | Revisão independente do código da participação (`docs/revisoes/participacao-revisao.md`, achado 1). Adotada pelo coordenador; a confirmar pelo responsável (D-096) |
| 2.4 | 31/12/2026 | Seção 4.2, nova: alvo do placar (número de votos Sim, previsto antes da votação, com a participação incluída), referência, escore do intervalo e veredito com faixa de cobertura de 90% a 99% | A seção 4 pedia a definição antes da medida. Escrita pelo coordenador, com o responsável ausente (D-088); a confirmar por ele (D-098) |
| 2.5 | 31/12/2026 | Seção 4.2: entra a referência sem modelo (quantis do placar no treino), e vale a mais difícil das duas; o veredito passa a exigir que o intervalo da cobertura contenha os 95%; ganho no placar não cria campeão | Revisão independente do código do placar (`docs/revisoes/placar-revisao.md`, achados 1, 3 e 10), antes de qualquer medida deste alvo. Adotada pelo coordenador; a confirmar pelo responsável (D-101) |
