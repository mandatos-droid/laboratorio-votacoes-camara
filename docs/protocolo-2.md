# Protocolo do laboratório e da segunda prova

**Versão 2.1.** A versão 2.0 foi aprovada pelo responsável em 31/12/2026 (D-087); a 2.1 acrescenta duas regras mais estritas, pedidas pela revisão independente da troca dos períodos (seção 8), e espera a confirmação dele. Vale para a Fase 3 em diante. O [protocolo do primeiro experimento](protocolo.md) fica como está: ele não muda depois de aberta a prova.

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
