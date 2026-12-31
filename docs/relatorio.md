<!-- Gerado por `python -m lab relatorio`. Não edite à mão: mude o código e rode de novo. -->

# Relatório do experimento

## Resposta em uma tela

**Pergunta.** Usando só o que era público antes de cada votação nominal do Plenário da Câmara, dá para prever o voto de cada deputado melhor do que regras simples?

**Resposta.** O modelo só venceu a melhor regra simples depois das orientações das bancadas. Na véspera e na abertura da votação, ele tem log loss menor que o de regras mais fracas, mas não vence a melhor.

**Como ler.** O log loss mede o erro de uma probabilidade: quanto menor, melhor. Quem diz 50% para todo voto tira 0,693. A diferença é o log loss do modelo menos o da regra: negativa favorece o modelo. As contas são feitas antes do arredondamento.

| Momento da previsão | Modelo | Melhor regra na prova | Log loss do modelo | Log loss da regra | Redução | Diferença, intervalo de 95% | Veredito |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **H1**, na véspera | Modelo de regras | Regra 3 | 0,663 | 0,664 | 0,1% | −0,007 a 0,005 | **Não vence** |
| **H2**, na abertura da votação | Modelo de regras | Regra 7 | 0,645 | 0,629 | −2,6% | 0,002 a 0,030 | **Não vence** |
| **H3**, depois das orientações das bancadas | Modelo de árvores | Regra 8 | 0,297 | 0,345 | 14,1% | −0,064 a −0,034 | **Vence com relevância** |

- **H1:** o intervalo da diferença inclui zero: não dá para dizer que o modelo é melhor.
- **H2:** o intervalo da diferença exclui zero a favor da regra 7: a regra é melhor que o modelo.
- **H3:** o intervalo da diferença exclui zero, a redução é de pelo menos 5% e a calibração não piora.
- **H3 depende de uma suposição:** a de que as orientações das bancadas eram públicas antes do primeiro voto. A fonte não informa a hora de cada orientação. É o [limite 1](#o-que-o-resultado-não-sustenta).
- A prova foi aberta uma única vez, com o método congelado antes.

## O que foi comparado

A previsão é condicional: supõe que a votação acontece e que se sabe qual proposição está em jogo. O alvo é o voto Sim ou Não de quem votou Sim ou Não. As definições completas estão no [protocolo](protocolo.md).

**Três momentos de previsão**, chamados de horizontes:

| Horizonte | Quando | O que se pode usar |
| --- | --- | --- |
| H1 | 0h do dia da sessão | O que ficou público antes do dia |
| H2 | Primeiro voto da votação | H1 mais o que ficou público no dia, antes do primeiro voto |
| H3 | O mesmo de H2 | H2 mais a orientação das bancadas para a própria votação |

**Oito regras simples.** Cada uma separa os votos em grupos e prevê, para cada grupo, a frequência de Sim que ele teve no treino:

| Nº | Regra | O que usa | Horizontes |
| --- | --- | --- | --- |
| 1 | Taxa de Sim | Frequência geral de Sim | H1, H2, H3 |
| 2 | Histórico do deputado | Taxa de Sim do deputado em votações passadas | H1, H2, H3 |
| 3 | Histórico do partido | Taxa de Sim do partido no mesmo tipo de proposição | H1, H2, H3 |
| 4 | Continuidade no dia | O que o deputado fez na votação anterior do mesmo dia | H2, H3 |
| 5 | Orientação do Governo | Sim ou Não do Governo para a votação | H3 |
| 6 | Orientação do partido | Sim ou Não do partido, da federação ou do bloco | H3 |
| 7 | Lado do Governo | Alinhamento do partido ao Governo, origem da proposição e, a partir de H2, o objeto votado | H1, H2, H3 |
| 8 | Orientação e afinidade | Orientação do partido e afinidade do deputado com as bancadas que orientaram | H3 |

**Dois modelos.** O modelo de regras, uma regressão logística, combina as probabilidades das regras; vai à prova em H1 e H2. O modelo de árvores, um conjunto de árvores de decisão ajustadas em sequência, usa todas as variáveis do projeto; vai à prova em H3. A descrição de cada um está no [registro do ciclo 1](ciclos/ciclo-1.md).

**Períodos.** O método foi desenvolvido em duas rodadas e só depois medido na prova:

| Uso | Treino | Teste | Votações no teste |
| --- | --- | --- | --- |
| Desenvolvimento, rodada 1 | 2019–2020 | 2021–2022 | 1.263 |
| Desenvolvimento, rodada 2 | 2019–2022 | 2023–2024 | 571 |
| **Prova** | 2019–2024 | **2025–2026** | 604 |

**Critério de veredito**, por horizonte, contra a regra de menor log loss na própria prova. O intervalo de 95% vem de reamostrar dias de votação:

| Veredito | Condição |
| --- | --- |
| Vence com relevância | O intervalo da diferença exclui zero, o log loss cai pelo menos 5% e o erro de calibração não sobe mais que 0,01 |
| Vence sem relevância | O intervalo exclui zero, mas falta uma das outras duas condições |
| Não vence | O intervalo inclui zero ou favorece a regra |

## Resultado na prova

| Horizonte | Votações | Votos Sim ou Não | Dias |
| --- | --- | --- | --- |
| H1 | 604 | 242.691 | 132 |
| H2 | 604 | 242.816 | 132 |
| H3 | 604 | 242.816 | 132 |

A base tem 606 votações no período, em 133 dias. Ficam fora 2 não elegíveis: para entrar, a votação precisa ter voto aberto, que confira com o placar oficial e não repita o de outra votação ([seção 2 do protocolo](protocolo.md#2-o-que-é-previsto)). A medida usa as outras 604, em 132 dias.

O número de votos muda um pouco entre H1 e H2 porque só contam os deputados que estavam em exercício no instante da previsão.

![Log loss de cada método na prova, por horizonte](relatorio-prova-por-horizonte.png)

Log loss de todos os métodos. Em negrito, a melhor regra de cada horizonte; o traço indica regra que não existe naquele horizonte. Dizer sempre 50% dá 0,693.

| Método | H1 | H2 | H3 |
| --- | --- | --- | --- |
| Modelo | 0,663 | 0,645 | 0,297 |
| Regra 1 | 0,676 | 0,676 | 0,676 |
| Regra 2 | 0,672 | 0,672 | 0,672 |
| Regra 3 | **0,664** | 0,664 | 0,664 |
| Regra 4 | – | 0,666 | 0,666 |
| Regra 5 | – | – | 0,632 |
| Regra 6 | – | – | 0,473 |
| Regra 7 | 0,671 | **0,629** | 0,629 |
| Regra 8 | – | – | **0,345** |

Outras medidas, do modelo e da melhor regra. A linha "Dizer sempre" é o ponto de comparação do acerto: o de quem dá a todos os votos a resposta mais comum.

| Horizonte | Método | Acerto | Brier | Erro de calibração |
| --- | --- | --- | --- | --- |
| H1 | Modelo de regras | 60,7% | 0,235 | 0,032 |
| H1 | Regra 3 | 60,5% | 0,236 | 0,030 |
| H1 | Dizer sempre Sim | 60,6% | – | – |
| H2 | Modelo de regras | 62,6% | 0,227 | 0,106 |
| H2 | Regra 7 | 62,9% | 0,220 | 0,049 |
| H2 | Dizer sempre Sim | 60,6% | – | – |
| H3 | Modelo de árvores | 87,7% | 0,090 | 0,010 |
| H3 | Regra 8 | 86,6% | 0,105 | 0,017 |
| H3 | Dizer sempre Sim | 60,6% | – | – |

- **Acerto** (acurácia): parcela dos votos em que o lado mais provável foi o que ocorreu.
- **Brier:** média do quadrado da distância entre a probabilidade e o que ocorreu. Quanto menor, melhor.
- **Erro de calibração:** distância média entre a probabilidade prevista e a frequência observada, em 10 faixas com o mesmo número de votos. Quanto menor, melhor.

## H3 em detalhe

### Desenvolvimento e prova

![Log loss em H3 nos três períodos de teste](relatorio-h3-por-periodo.png)

| Período | Teste | Modelo de árvores | Regra 8 | Regra 6 | Redução contra a regra 8 |
| --- | --- | --- | --- | --- | --- |
| Desenvolvimento, rodada 1 | 2021–2022 | 0,183 | 0,227 | 0,264 | 19,2% |
| Desenvolvimento, rodada 2 | 2023–2024 | 0,242 | 0,287 | 0,373 | 15,8% |
| **Prova** | 2025–2026 | 0,297 | 0,345 | 0,473 | 14,1% |

- Os três métodos tiveram log loss maior na prova que no desenvolvimento.
- A redução contra a regra 8 foi menor na prova que nas duas rodadas do desenvolvimento.
- **De onde vêm os números do desenvolvimento:** os do modelo, de `relatorios/ciclo-1.json`; os das regras 6 e 8, de `relatorios/regras.json`. O arquivo do ciclo é anterior à regra 8 e compara o modelo com a regra 6. A redução contra a regra 8 é calculada aqui, a partir dos dois arquivos.

### Por ano e por origem da orientação

Estas leituras foram declaradas antes de abrir a prova. **Elas não mudam o veredito, que é o geral.**

| Ano | Votos | Modelo | Intervalo de 95% | Regra 8 | Intervalo de 95% |
| --- | --- | --- | --- | --- | --- |
| 2025 | 170.301 | 0,327 | 0,290 a 0,369 | 0,380 | 0,333 a 0,429 |
| 2026 | 72.515 | 0,225 | 0,204 a 0,247 | 0,265 | 0,241 a 0,290 |

A origem diz de onde vem a orientação que vale para o partido do deputado: do próprio partido, da federação, do bloco ou de nenhum deles.

![Log loss em H3 por origem da orientação](relatorio-h3-por-origem.png)

| Origem | Votos | Parcela | Modelo | Intervalo de 95% | Regra 8 | Intervalo de 95% |
| --- | --- | --- | --- | --- | --- | --- |
| Partido | 28.371 | 11,7% | 0,180 | 0,155 a 0,208 | 0,213 | 0,185 a 0,243 |
| Federação | 31.556 | 13,0% | 0,077 | 0,059 a 0,097 | 0,095 | 0,079 a 0,112 |
| Bloco | 71.284 | 29,4% | 0,270 | 0,245 a 0,297 | 0,329 | 0,293 a 0,365 |
| Nenhuma | 111.605 | 46,0% | 0,406 | 0,361 a 0,456 | 0,460 | 0,402 a 0,528 |

- **46,0% dos votos da prova estão em "nenhuma"**: o partido do deputado não tinha orientação própria, de federação nem de bloco.
- O log loss do modelo é menor que o da regra 8 nas quatro origens.
- O intervalo é o de cada método, e não o da diferença entre os dois. Os arquivos do resultado não trazem o intervalo da diferença por ano nem por origem.

### Por partido e por tipo de proposição

**O log loss do modelo é maior que o da regra 8** em 1 de 22 partidos (MISSAO; 135 votos) e em 2 de 11 tipos de proposição (REC e REP; 2.827 votos). As tabelas trazem todos os grupos, do maior para o menor, e a última coluna marca esses casos.

Os intervalos são de cada método, e não da diferença entre os dois: não dizem se a vantagem de um lado ou do outro, em cada grupo, está estabelecida. Grupos com poucos votos ou poucos dias dizem pouco. O traço indica grupo de um dia só, sem intervalo. Estas leituras também não mudam o veredito.

| Partido | Votos | Dias | Modelo | Intervalo de 95% | Regra 8 | Intervalo de 95% | Modelo maior? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PL | 43.303 | 132 | 0,248 | 0,217 a 0,281 | 0,297 | 0,266 a 0,330 |  |
| PT | 33.657 | 132 | 0,106 | 0,082 a 0,130 | 0,144 | 0,120 a 0,167 |  |
| UNIAO | 26.882 | 132 | 0,384 | 0,347 a 0,424 | 0,426 | 0,377 a 0,480 |  |
| PP | 22.141 | 132 | 0,361 | 0,314 a 0,413 | 0,424 | 0,368 a 0,488 |  |
| REPUBLICANOS | 21.240 | 132 | 0,400 | 0,337 a 0,466 | 0,450 | 0,369 a 0,540 |  |
| PSD | 20.846 | 132 | 0,391 | 0,345 a 0,441 | 0,444 | 0,386 a 0,514 |  |
| MDB | 17.754 | 132 | 0,394 | 0,337 a 0,452 | 0,470 | 0,401 a 0,548 |  |
| PODE | 8.773 | 132 | 0,355 | 0,312 a 0,406 | 0,398 | 0,346 a 0,454 |  |
| PSB | 7.662 | 132 | 0,287 | 0,240 a 0,335 | 0,328 | 0,286 a 0,370 |  |
| PDT | 7.624 | 132 | 0,292 | 0,225 a 0,366 | 0,328 | 0,267 a 0,397 |  |
| PSDB | 6.862 | 132 | 0,402 | 0,358 a 0,446 | 0,451 | 0,395 a 0,513 |  |
| PSOL | 6.384 | 132 | 0,110 | 0,080 a 0,146 | 0,137 | 0,108 a 0,173 |  |
| PCDOB | 4.876 | 132 | 0,158 | 0,111 a 0,213 | 0,174 | 0,140 a 0,209 |  |
| AVANTE | 3.464 | 132 | 0,375 | 0,309 a 0,457 | 0,453 | 0,382 a 0,550 |  |
| NOVO | 2.505 | 128 | 0,062 | 0,038 a 0,091 | 0,091 | 0,074 a 0,111 |  |
| PV | 2.234 | 132 | 0,136 | 0,107 a 0,170 | 0,161 | 0,132 a 0,192 |  |
| SOLIDARIEDADE | 2.136 | 132 | 0,342 | 0,300 a 0,385 | 0,399 | 0,353 a 0,450 |  |
| PRD | 1.906 | 130 | 0,369 | 0,320 a 0,417 | 0,455 | 0,409 a 0,498 |  |
| CIDADANIA | 1.423 | 129 | 0,415 | 0,367 a 0,463 | 0,499 | 0,431 a 0,564 |  |
| REDE | 999 | 128 | 0,169 | 0,131 a 0,211 | 0,180 | 0,144 a 0,219 |  |
| MISSAO | 135 | 45 | 0,369 | 0,187 a 0,586 | 0,303 | 0,164 a 0,463 | **Sim** |
| DC | 10 | 5 | 0,418 | 0,125 a 0,932 | 0,606 | 0,412 a 0,732 |  |

| Tipo | Votos | Dias | Modelo | Intervalo de 95% | Regra 8 | Intervalo de 95% | Modelo maior? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PL | 135.450 | 86 | 0,314 | 0,277 a 0,356 | 0,364 | 0,318 a 0,423 |  |
| PLP | 38.310 | 34 | 0,229 | 0,177 a 0,297 | 0,270 | 0,227 a 0,320 |  |
| PEC | 25.325 | 15 | 0,267 | 0,164 a 0,363 | 0,308 | 0,196 a 0,431 |  |
| MPV | 12.325 | 13 | 0,262 | 0,208 a 0,328 | 0,289 | 0,226 a 0,367 |  |
| PDL | 12.106 | 11 | 0,338 | 0,228 a 0,515 | 0,432 | 0,287 a 0,672 |  |
| REQ | 10.592 | 22 | 0,292 | 0,218 a 0,405 | 0,347 | 0,257 a 0,476 |  |
| PRC | 3.277 | 4 | 0,323 | 0,163 a 0,413 | 0,397 | 0,244 a 0,532 |  |
| MSC | 1.711 | 3 | 0,202 | 0,176 a 0,269 | 0,233 | 0,226 a 0,238 |  |
| REC | 1.627 | 3 | 0,607 | 0,212 a 1,044 | 0,588 | 0,250 a 0,821 | **Sim** |
| REP | 1.200 | 1 | 0,625 | – | 0,590 | – | **Sim** |
| SAP | 893 | 2 | 0,462 | 0,462 a 0,462 | 0,704 | 0,609 a 0,795 |  |

O partido é o último do deputado que era público no instante da previsão, e as siglas dos tipos são as da Câmara.

### Calibração

![Probabilidade prevista e frequência observada em H3](relatorio-h3-calibracao.png)

Um método calibrado acerta o tamanho da própria dúvida: entre os votos a que ele dá a mesma chance de Sim, a parcela que de fato foi Sim é igual a essa chance. No gráfico, isso é estar sobre a diagonal.

A calibração do modelo não é pior que a da regra 8: erro de 0,010 contra 0,017.

### Quem diverge da orientação

O evento aqui é votar diferente da orientação do partido, medido em todos os votos com orientação Sim ou Não. Nada nesta parte entra no veredito.

**A probabilidade de divergir**, na prova:

| Método | Log loss | Intervalo de 95% | Brier | Intervalo de 95% | Taxa de divergência prevista | Taxa observada |
| --- | --- | --- | --- | --- | --- | --- |
| Modelo de árvores | 0,172 | 0,159 a 0,187 | 0,046 | 0,042 a 0,051 | 8,3% | 7,8% |
| Regra 8 | 0,212 | 0,196 a 0,229 | 0,057 | 0,052 a 0,063 | 8,3% | 7,8% |

**A ordem dos votos.** Medida descritiva e sem intervalo. Os votos são postos em ordem, do mais ao menos provável de contrariar a orientação do partido, e se conta quantos do topo de fato a contrariaram. A comparação é com a taxa geral de divergência.

| Período | Método | Taxa geral | No 1% do topo | Nos N primeiros | Nos 10% do topo |
| --- | --- | --- | --- | --- | --- |
| Prova, 2025–2026 | Modelo de árvores | 7,8% | 92,2% | 57,0% | 49,4% |
| Prova, 2025–2026 | Regra 8 | 7,8% | 65,7% | 45,1% | 39,2% |
| Prova, 2025–2026 | Regra 6 | 7,8% | 9,0% | 9,0% | 9,0% |
| Desenvolvimento, 2023–2024 | Modelo de árvores | 9,6% | 91,9% | 58,0% | 56,5% |
| Desenvolvimento, 2023–2024 | Regra 8 | 9,6% | 81,9% | 50,9% | 49,4% |
| Desenvolvimento, 2023–2024 | Regra 6 | 9,6% | 11,1% | 11,1% | 11,1% |

- **Só cobre votos com orientação Sim ou Não:** 119.893 dos 242.816 votos da prova (49,4%). No desenvolvimento são 199.421. Ficam fora os votos sem orientação e aqueles em que a orientação não era Sim nem Não.
- O 1% do topo são cerca de 1.199 votos na prova e 1.994 no desenvolvimento; os 10%, cerca de 11.989 e 19.942.
- N é o número de divergências que ocorreram: 9.391 na prova e 19.058 no desenvolvimento.
- Os números do desenvolvimento são do ensaio do programa da prova (`relatorios/prova-ensaio.json`).
- A regra 6 dá a mesma probabilidade a um grupo grande de votos. Empates contam em proporção, e por isso os três cortes dela saem iguais.

### Votações disputadas

São as que terminaram com 40% a 60% de Sim: 41 votações, em 26 dias, com 16.288 votos. Também é leitura descritiva: o grupo é definido pelo resultado, que ninguém conhece antes, e não entra no veredito.

| Método | Log loss | Intervalo de 95% | Acerto |
| --- | --- | --- | --- |
| Modelo de árvores | 0,453 | 0,395 a 0,520 | 77,8% |
| Regra 8 | 0,497 | 0,451 a 0,543 | 77,3% |

Os intervalos dos dois métodos se sobrepõem, e os arquivos não trazem o intervalo da diferença. **Nas votações disputadas, a vantagem de um método sobre o outro não fica estabelecida.**

## H1 e H2 em detalhe

### H1, na véspera

**Não vence.** O modelo tem log loss de 0,663 e a regra 3, de 0,664; o intervalo da diferença inclui zero: não dá para dizer que o modelo é melhor. O erro de calibração do modelo é maior que o da regra 3, dentro da tolerância de 0,01: erro de 0,032 contra 0,030.

O acerto do modelo, 60,7%, é praticamente o de dizer sempre Sim, 60,6%.

| Contra | Log loss da regra | Diferença | Intervalo de 95% | Redução |
| --- | --- | --- | --- | --- |
| Regra 1 | 0,676 | −0,014 | −0,023 a −0,005 | 2,0% |
| Regra 2 | 0,672 | −0,009 | −0,017 a −0,002 | 1,4% |
| Regra 3 (a melhor) | 0,664 | −0,001 | −0,007 a 0,005 | 0,1% |
| Regra 7 | 0,671 | −0,008 | −0,015 a −0,001 | 1,2% |

O log loss do modelo é menor que o das regras 1, 2 e 7, com intervalo que exclui zero, mas o critério é vencer a melhor.

| Ano | Votos | Modelo | Intervalo de 95% | Regra 3 | Intervalo de 95% |
| --- | --- | --- | --- | --- | --- |
| 2025 | 170.217 | 0,674 | 0,658 a 0,689 | 0,671 | 0,661 a 0,679 |
| 2026 | 72.474 | 0,637 | 0,609 a 0,662 | 0,646 | 0,627 a 0,663 |

### H2, na abertura da votação

**Não vence.** O modelo tem log loss de 0,645 e a regra 7, de 0,629; o intervalo da diferença exclui zero a favor da regra 7: a regra é melhor que o modelo. A calibração do modelo é pior que a da regra 7: erro de 0,106 contra 0,049.

| Contra | Log loss da regra | Diferença | Intervalo de 95% | Redução |
| --- | --- | --- | --- | --- |
| Regra 1 | 0,676 | −0,031 | −0,052 a −0,013 | 4,6% |
| Regra 2 | 0,672 | −0,026 | −0,045 a −0,010 | 3,9% |
| Regra 3 | 0,664 | −0,018 | −0,035 a −0,003 | 2,7% |
| Regra 4 | 0,666 | −0,021 | −0,037 a −0,005 | 3,1% |
| Regra 7 (a melhor) | 0,629 | 0,016 | 0,002 a 0,030 | −2,6% |

O log loss do modelo é menor que o das regras 1, 2, 3 e 4, com intervalo que exclui zero, mas o critério é vencer a melhor.

| Ano | Votos | Modelo | Intervalo de 95% | Regra 7 | Intervalo de 95% |
| --- | --- | --- | --- | --- | --- |
| 2025 | 170.301 | 0,664 | 0,637 a 0,688 | 0,646 | 0,625 a 0,665 |
| 2026 | 72.515 | 0,603 | 0,557 a 0,642 | 0,590 | 0,563 a 0,614 |

## Placar

Somando as probabilidades de uma votação, sai uma previsão do número de votos Sim. Em H3, com média de 402 votos Sim ou Não por votação:

| Período | Método | Erro médio, em votos | Intervalo de 95% do erro | Placar real dentro do intervalo previsto | Largura média do intervalo previsto, em votos |
| --- | --- | --- | --- | --- | --- |
| Prova | Modelo de árvores | 35,2 | 29,3 a 41,6 | 26,5% | 23,5 |
| Prova | Regra 8 | 40,6 | 33,7 a 48,4 | 24,7% | 25,9 |
| Desenvolvimento, rodada 2 | Modelo de árvores | 18,8 | 16,8 a 21,1 | 35,2% | 19,5 |
| Desenvolvimento, rodada 2 | Regra 8 | 23,3 | 20,6 a 26,4 | 28,9% | 20,8 |

O intervalo previsto deveria conter o placar real em 95% das votações. O do modelo o contém em 26,5%. Os votos de uma mesma votação erram juntos, e o intervalo não conta com isso; uma probabilidade errada para a votação inteira tem o mesmo efeito. **O placar previsto não é utilizável como está.**

O intervalo é calculado como se os votos fossem independentes, com meio voto de folga de cada lado, porque o placar é um número inteiro (correção de continuidade).

## O que o resultado não sustenta

1. **A hora da orientação não é medida.** H3 supõe que as orientações de todas as bancadas eram públicas antes do primeiro voto. A fonte não informa a que hora cada uma foi dada, e o resultado de H3 depende dessa suposição.
2. **A falta de orientação na prova quase não existia no desenvolvimento.** Parcela dos votos sem orientação de partido, federação ou bloco: em 2025, 60,5% e em 2026, 11,8%. No desenvolvimento foi de 1,8% a 6,8% por ano. O vazio vem da fonte (decisão D-075), e o resultado geral mistura situações diferentes.
3. **As regras 7 e 8 entraram depois de vistos resultados do desenvolvimento** (decisões D-065 e D-072). Elas só podem dificultar a vitória do modelo, mas não foram escolhidas às cegas.
4. **Uma variável mudou depois do registro do ciclo 1.** É a afinidade do deputado com as bancadas; a mudança veio antes de qualquer modelo ser medido, e fica declarada como desvio (decisão D-071).
5. **Um limite de qualidade da base foi afrouxado depois de visto o número.** A divergência aceita entre os votos e o placar oficial subiu de 1% para 3% das votações quando a medida deu 1,52% (decisão D-027). A medida final, 0,70% no desenvolvimento e 0,82% na prova, ficou abaixo dos dois limites. Contando também votações sem quórum, que não produziram resultado, ela é de 0,97% e 1,31%.
6. **São três comparações, sem correção para comparações múltiplas.** Quanto mais comparações, maior a chance de uma dar certo por acaso; por isso as três são mostradas.
7. **O acerto simples muda pouco em H3.** O modelo acerta 87,7% dos votos e a regra 8, 86,6%. O ganho medido é de qualidade da probabilidade, e não de muitos votos a mais acertados.
8. **Não há modelo de participação.** Prever quem vota, obstrui ou falta era um alvo secundário aprovado e não foi construído. Tudo aqui vale para quem votou Sim ou Não.
9. **A execução da prova não foi repetida por terceiros.** O programa recusa rodar de novo. Uma conferência independente depende de uma decisão sobre o uso de 2025–2026 daqui em diante.
10. **Falta conferência humana.** Uma amostra de 150 votações, para verificar se a base identifica certo o que estava sendo votado, ainda não foi conferida por pessoas.

## Como a prova foi aberta

| Item | Valor |
| --- | --- |
| Registro de abertura | [`docs/abertura-da-prova.md`](abertura-da-prova.md) |
| SHA-256 do registro | `8afcbc54611f4d1303999ce52730a911e94f208a1d866f05f0a56a74a82d54e1` |
| Commit do método congelado | `74fc9dbdf0021fdb8eb1d89fcfb31ef1f3af6d08` |
| Commit da marca de abertura | `f3e3ba6fc3a3d347e6efd0dba3b6b656d6023b4b` |
| Captura dos dados | 2026-12-28 |
| SHA-256 do manifesto dos dados | `28502f83f4f98e47c62c5b35c4ffcb4bdffb07da7e65544d4a6793231b21d0b5` |
| Versões | Python 3.13.18, numpy 2.5.3, pandas 3.0.5, pyarrow 24.0.0, scikit-learn 1.10.0, scipy 1.18.1 |
| Início | 30/12/2026, 10h12 (Brasília) |
| Duração | 45 minutos |
| Tentativas | 1 |
| Correção depois de aberta | Não |
| SHA-256 do resultado (`relatorios/prova.json`) | `9c0471fc9f2a0f8fed3139762291f71e54483b7f3b1449293473b7599104d88b` |

O commit da marca foi feito pelo programa antes de ler o período da prova.

Antes de usar os dados, o programa montou de novo as tabelas do desenvolvimento e as comparou com as gravadas. Unidades que diferem: 42, em `autores_de_proposicao` (38) e `proposicoes` (4). Nenhuma está no que o método lê.

O que já tinha sido visto de 2025–2026 antes da abertura está listado na [seção 5 do protocolo](protocolo.md#5-períodos).

## Como reproduzir

Os dados brutos estão na release `captura-2026-12-28` do repositório. A Câmara regenera os arquivos todos os dias; para chegar aos mesmos números é preciso usar essa cópia. A [reprodução da base em máquina limpa](revisoes/base-reproducao.md) conta como isso foi feito.

| O que | Comando | Reproduz? |
| --- | --- | --- |
| Base | `make base` | Sim, com os dados da release |
| Regras no desenvolvimento | `make regras` | Sim |
| Ciclo 1 | `make ciclo` | Só no código da época, commit `2cfd942`. As regras mudaram depois, e o comando não deve ser rodado na versão atual |
| Ensaio do programa da prova, em 2023–2024 | `python -m lab prova --ensaio` | Sim. O arquivo versionado é do commit `6fd41f4` |
| Este relatório e os gráficos | `make relatorio` | Sim, só com os arquivos de `relatorios/`. O texto sai igual em qualquer máquina; os gráficos saem iguais byte a byte só com a fonte Inter instalada, e os números desenhados não dependem dela |
| **A prova** | `make prova` | **Não.** O programa recusa rodar de novo |

## Onde está cada coisa

- [Protocolo](protocolo.md): pergunta, horizontes, regras, medidas e critério.
- [Registro de abertura](abertura-da-prova.md): o que foi declarado antes de abrir.
- [Decisões](decisoes.md): registro numerado, com data e motivo.
- [Ciclo 1](ciclos/ciclo-1.md): os dois modelos.
- [Relatório da base](base.md) e [dicionário de dados](dicionario-de-dados.md).
- [Revisões](revisoes/): o que os revisores independentes acharam.
- `relatorios/prova.json`: o resultado da prova. `relatorios/prova-aberta.json`: a marca de abertura.
- `relatorios/prova-ensaio.json`, `relatorios/ciclo-1.json` e `relatorios/regras.json`: medidas do desenvolvimento.
- `lab/relatorio_da_prova.py`: o programa que escreve este documento.

**O que o programa confere.** `relatorios/prova.json`, o registro de abertura e o manifesto dos dados têm de ter o SHA-256 anotado na marca de abertura. Os outros arquivos de medidas (`ciclo-1.json`, `regras.json`, `prova-ensaio.json` e `base.json`) não têm selo próprio: valem pelo histórico do Git.
