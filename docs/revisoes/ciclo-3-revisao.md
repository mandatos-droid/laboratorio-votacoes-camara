# Revisão independente do ciclo 3 do laboratório: o ganho de H2

Data: 31/12/2026. Alvo: `relatorios/ciclo-3.json` no commit `5ecf153` (medido no `40bebd0`, registro no `dc3f135`), candidato `arvores-rasas` em H2.

**O que foi revisto e como.** A conta, o candidato, o vazamento em H2, a origem do ganho, a régua, o acaso, a estabilidade e o que a D-095 afirma. Usei código meu, em pasta à parte, sobre as tabelas, as variáveis e as previsões gravadas. Reajustei o candidato com o scikit-learn direto. Montei oito réguas simples depois de visto o resultado. Rodei o teste de envenenamento do projeto em 61 votações reais. Li o registro do ciclo, o resultado em JSON e a D-095, que traz o resultado e os motivos para desconfiar. Não li a saída da execução nem análise de quem construiu ou rodou o ciclo. Nada de 2027 em diante foi lido. Não corrigi nada.

**Veredito: o ganho de H2 se sustenta com ressalvas.** A conta está certa, o candidato é o registrado e não achei vazamento. Mas a rodada 2 não resiste a uma tabela de 120 grupos nem à correção por comparações múltiplas; o ganho depende do objeto identificado na abertura, e não dos sinais do dia; e o trecho do desenvolvimento mais parecido com a segunda prova não mostra ganho.

- **Derruba o ganho**: o número está errado ou contaminado, ou o candidato não é o registrado.
- **Importante**: não muda o número, mas muda a leitura ou o que se deve exigir antes do próximo passo.
- **Menor**: efeito pequeno, caso raro ou lacuna de teste.

Em todo o relatório, "do registro" é o que foi escrito antes da medida. "Meu" ou "da revisão" é o que montei depois de ver o resultado. Diferença negativa favorece o candidato. O acaso é 0,693.

## 1. Resumo por gravidade

Nenhum achado derruba o ganho. Quatro são importantes e seis são menores.

| Nº | Gravidade | Achado | O que muda |
| --- | --- | --- | --- |
| 1 | Importante | A régua de H2 é fraca na rodada 2: contra uma tabela de 120 grupos, montada pela revisão, o candidato não vence nela (sobra 5% a 7% do ganho) | Com essa régua no protocolo, não há ganho do ciclo. Nas rodadas 1 e 3 a redução contra a régua mais dura fica em 4,7% e 4,9% |
| 2 | Importante | A rodada 2 é frágil mesmo contra a referência do ciclo, e o começo de mandato de 2023 não mostra ganho | "Três rodadas" são duas firmes e uma na borda. A segunda prova é começo de mandato e de legislatura |
| 3 | Importante | O ganho depende do objeto da votação, e não dos sinais do dia. A hora em que o objeto fica conhecido é a do relógio da fonte | A suspeita sobre as votações encerradas do dia não se confirma. O risco passa para o registro de abertura |
| 4 | Importante | As rodadas 1 e 2 já tinham sido vistas com a mesma família e as mesmas variáveis, e os parâmetros foram trocados depois | A evidência limpa é a rodada 3 |
| 5 | Menor | Na rodada 1, 46% do ganho vem de 11% dos votos em que a referência fica pior que o acaso (tipo REQ e objeto não identificado) | Sem eles a redução da rodada 1 cai de 9,0% para 5,7% |
| 6 | Menor | A D-095 diz que cada candidato separado por tipo fica pior que o par. Em 3 de 16 comparações o intervalo inclui zero | Ajustar a frase. A conclusão geral não muda |
| 7 | Menor | A suíte só envenena o futuro das variáveis em dado sintético | Lacuna de teste. Em 61 votações reais passou |
| 8 | Menor | O arquivo de variáveis é anterior às tabelas em disco e aos últimos commits de código, e na rodada 3 não há número publicado para conferi-lo | Coberto por amostra nesta revisão, não por regra do programa |
| 9 | Menor | Em 203 votações o registro de abertura é do primeiro voto ou posterior. Nelas o objeto prévio sai errado e os dois métodos ficam piores que o acaso | Não é vazamento. Mostra que o relógio do registro de abertura não é exato |
| 10 | Menor | Uma votação de 2020 tem votos com horário anterior à abertura; 27 votações têm a abertura com precisão de minuto | Só treino, no primeiro caso. Sem efeito medido |

## 2. Achados

### 1. A régua de H2 é fraca na rodada 2 (importante)

**O que encontrei.** Montei oito réguas no molde do protocolo: grupos, frequência de Sim no treino somando 1 e 1, descida quando falta sinal (seção 7). Seis foram escritas antes de eu medir qualquer uma. Duas, a G e a H, depois de a retirada de blocos mostrar o peso do objeto. Cada uma foi medida uma vez.

- A régua E cruza três coisas: o que o deputado fez na última votação encerrada do dia, o objeto da votação e a taxa de Sim do dia em cinco faixas. São 111 a 120 grupos no treino.
- Na rodada 2 a E dá 0,6132. A referência do ciclo dá 0,6356 e o candidato, 0,6116. A diferença do candidato para a E é −0,0016, com intervalo [−0,0174; +0,0134]: **não vence**. Sobra 7% do ganho declarado.
- A régua F é a E mais o histórico do deputado no objeto quando não há votação encerrada no dia. Na rodada 2 dá 0,6128: sobra 5%.
- Nas rodadas 1 e 3 o candidato vence as oito. Contra a mais dura de cada rodada (B na 1, E na 3), a redução é 4,7% e 4,9%: "vence sem relevância".
- Com uma régua só nas três rodadas: contra A, C, D, G e H o candidato vence com relevância nas três; contra B vence nas três, sem relevância em duas; contra E ou F não vence na rodada 2.

**Evidência.** `p08_regua.py` e `p12_regua2.py`; tabelas da seção 7.

**O que muda.** Pelo critério do protocolo, com a referência do registro, o ganho continua de pé. Mas, se a régua E ou F entrar no protocolo, como a regra 8 entrou depois do ciclo 1, o candidato deixa de ter ganho do ciclo: a rodada 2 vira empate. E a redução das rodadas 1 e 3 fica na borda dos 5%.

**Limite desta evidência.** As réguas foram montadas depois de visto o resultado, e eu olhei oito. Escolher a melhor de oito no próprio teste favorece a régua, como o protocolo faz com as regras. A régua E não é melhor que a referência do ciclo na rodada 1 (0,6672 contra 0,6622).

**Sugiro.** Decidir com o responsável se uma régua de H2 com o objeto e os sinais do dia entra no protocolo antes de o candidato virar campeão. Proponho a F, que cobre também a primeira votação do dia. Publicar o ganho ao lado dessa comparação, marcada como posterior ao ciclo.

### 2. A rodada 2 é frágil, e o começo de mandato não mostra ganho (importante)

**O que encontrei.** Contra a referência do próprio ciclo:

- A diferença da rodada 2 é −0,0240, com z de −2,7 por dia. Com a correção para as 18 comparações já feitas, o intervalo inclui zero por dia, por mês, por trimestre e por proposição (seção 8).
- 57% do ganho está em 5 dias e 94% em 10, de 123. Sem os 5 melhores dias a diferença é −0,0114, com intervalo [−0,0265; +0,0036]: não vence.
- O candidato vence em 12 de 21 meses e em 34 de 63 semanas. Perde em 48% dos dias.
- Tirando o partido PL, o tipo PL ou o objeto "emenda", um de cada vez, o limite de cima do intervalo passa de zero (+0,0001; +0,0118; +0,0010).
- Na primeira votação do dia o candidato é pior que a referência: +0,0133, com intervalo [−0,0172; +0,0436].
- De fevereiro a julho de 2023, começo de mandato presidencial e de legislatura (89 votações, 25 dias): candidato 0,6297, campeão 0,6273. Diferença para a referência da rodada: +0,0024, com intervalo [−0,0371; +0,0438].

Nas rodadas 1 e 3 nada disso acontece: z de −5,7 e −6,9, intervalo que exclui zero com a correção, e vitória mesmo sem os 20 melhores dias (sem relevância).

**Evidência.** `p07_decomposicao.py`, `p10_acaso.py`, `p17_inicio_de_mandato.py`.

**O que muda.** A segunda prova é 2027: começa um mandato presidencial e a legislatura 58, e a abertura está prevista para julho. O único trecho do desenvolvimento que se parece com isso é o primeiro semestre de 2023, e nele não há ganho. O intervalo é largo: isso não prova que o candidato perde, só que o laboratório não mostra que ele ganha nessa situação.

**Sugiro.** Escrever no relatório do ciclo que as três rodadas são duas firmes e uma na borda. Registrar antes da abertura, como leitura declarada, que o começo de mandato é o ponto fraco do candidato.

### 3. O ganho depende do objeto, e não dos sinais do dia (importante)

**O que encontrei.** Reajustei o candidato sem blocos de variáveis, com os mesmos parâmetros e semente. É evidência de revisão, não candidato novo.

- Sem o bloco do objeto (`objeto`, `dep_taxa_sim_no_objeto`, `part_taxa_sim_no_objeto`) o candidato perde para a referência nas três rodadas: 0,7089, 0,6516 e 0,6571.
- Sem as seis variáveis do dia ele continua vencendo nas três: 0,6088, 0,6111 e 0,5963. Elas valem 11%, −2% e 23% do ganho.
- O que o deputado fez antes no mesmo dia entra também por `dep_voto_anterior_na_proposicao`: em 1.953 das 2.192 votações com voto anterior na proposição, a votação anterior é do mesmo dia. Sem o bloco do dia e sem ela: 0,6161, 0,6402 e 0,6009. As duas juntas valem 23%, 119% e 34% do ganho. Só na rodada 2 o ganho depende delas.
- Há ganho na primeira votação do dia nas rodadas 1 (−0,0955, intervalo [−0,1292; −0,0620]) e 3 (−0,0280, [−0,0509; −0,0049]). Na 2 não há (+0,0133).
- **Fora da primeira votação do dia estão 78%, 112% e 85% do ganho, com 86%, 79% e 78% dos votos.** Na rodada 1 o ganho por voto é maior na primeira do dia (−0,0955 contra −0,0540); na 3 é menor (−0,0280 contra −0,0466).
- O objeto vem do registro de abertura lançado antes do primeiro voto e do estado da pauta na abertura. Em 2.982 das 3.152 votações, `evidencia_em` é, por construção, 1 segundo antes do primeiro voto. 211 registros de abertura foram lançados menos de 60 segundos antes do primeiro voto.

**Evidência.** `p09_ablacao.py`, `p07_decomposicao.py`, `p13_objeto.py`; tabelas da seção 6.

**O que muda.** A D-095 levanta que o ganho "pode vir quase todo das variáveis do próprio dia". Não vem. O risco principal muda de lugar: sai da conta das votações encerradas do dia, que conferi linha a linha (seção 5), e vai para o objeto. Conferi a coerência dele com as tabelas, não a verdade do relógio da fonte. Se o registro de abertura não estiver de fato público no primeiro voto, o candidato e a regra 7 perdem a base juntos.

**Sugiro.** Na coleta ao vivo de 2027, registrar a que horas o registro de abertura de cada votação aparece, além das orientações. Dizer no relatório do ciclo o que o candidato faz: sabe o que está sendo votado e como cada deputado e cada partido costumam votar nesse tipo de objeto.

### 4. As rodadas 1 e 2 não confirmam de forma independente (importante)

**O que encontrei.**

- No ciclo 1, o `modelo-arvores` com as mesmas 27 variáveis de H2 deu 0,6673 e 0,6388 nas rodadas 1 e 2 e não venceu. O registro do ciclo 3 diz, na ressalva 2, que os parâmetros rasos nasceram do resultado do ciclo 1.
- O candidato dá 0,6024 e 0,6116. A diferença entre os dois conjuntos de parâmetros (0,065 e 0,027) é do tamanho do ganho.
- O candidato decora parte do treino: a perda é 0,433, 0,498 e 0,515 no treino e 0,602, 0,612 e 0,586 no teste.
- Da rodada 3 não havia número publicado de árvores em H1 e H2 (ressalva 5 do registro). Nela o z é −6,9 por dia e −5,5 por mês, o intervalo exclui zero com a correção para 18 comparações, e o candidato vence as oito réguas, com redução de 4,9% a 11,3%.

**Evidência.** `relatorios/ciclo-3.json` (`conferencia_das_variaveis`), `ciclos/ciclo-3.toml`, `p02_reajuste.py`, `p10_acaso.py`.

**O que muda.** "Vence nas três rodadas" soa como três confirmações. São uma rodada limpa, uma em que os parâmetros foram escolhidos sabendo que os anteriores falhavam nela, e outra igual a essa e frágil.

**Sugiro.** Dizer isso ao lado do ganho. Não ajustar mais parâmetro de árvore olhando as três rodadas: a 3 já foi gasta por este ciclo.

### 5. Na rodada 1, quase metade do ganho vem de onde a referência fica pior que o acaso (menor)

- Tipo REQ: 6% dos votos e 32% do ganho. O candidato dá 0,4633 e a referência, 0,7903. A parcela real de Sim é 81%; a referência prevê 43% em média. O tipo REQ não existe em 2019 e tem 11 votações em 2020: o treino da rodada 1 quase não o viu.
- Objeto não identificado: 5% dos votos e 14% do ganho. Os dois ficam piores que o acaso (0,9403 e 1,1109). Aí "ganhar" é errar menos.
- Sem os dois, a rodada 1 dá 0,5933 contra 0,6293 da referência do ciclo: redução de 5,7%, ainda "vence com relevância". Nesse recorte a regra 7 fica um pouco melhor que a referência (0,6270), e contra ela a redução é 5,4%. Nas rodadas 2 e 3, sem os dois: 5,1% e 6,0%.
- Em cerca de um terço das votações a referência fica pior que o acaso (35%, 35% e 32% dos votos), e o candidato em 28% a 29%. É um recorte definido pelo desfecho: só descreve.

Evidência: `p11_req.py`. Sugiro mostrar o ganho com e sem o tipo REQ.

### 6. A frase da D-095 sobre separar por tipo vai além do medido (menor)

A D-095 diz que "em H1 e em H2, cada candidato separado por tipo fica pior que o mesmo candidato sem separação". Em 13 de 16 comparações o separado é pior e o intervalo exclui zero. Em 3 o intervalo inclui zero (seção 9). Em uma delas, a regressão em H2 na rodada 3, o separado é melhor no ponto (0,6396 contra 0,6453). Para as árvores do ciclo 1 por tipo, o par só existe nas rodadas 1 e 2. A hipótese do ciclo continua refutada. Sugiro trocar "cada candidato" por "em 13 de 16 comparações; nas outras 3 não há diferença clara".

### 7. A suíte só envenena o futuro das variáveis em dado sintético (menor)

`testes/test_variaveis.py:486` roda `vazamento.conferir` com `variaveis_da_votacao` em quatro votações sintéticas. Em dado real, `testes/test_base_real.py:238` usa três votações e funções simples, não as variáveis. Rodei o teste do projeto em 61 votações reais de H2: nenhuma variável mudou. Sugiro pôr na suíte uma amostra real de H2, com votações que não são a primeira do dia.

### 8. O arquivo de variáveis é anterior às tabelas em disco e aos últimos commits de código (menor)

As datas dos arquivos em `dados`, todas de 31/12: variáveis de H2 às 12h13; previsões das regras da rodada 3 às 13h19; tabelas canônicas regravadas às 13h45. O último commit de `lab/variaveis.py`, `lab/canonico.py` e `lab/objetos.py` é das 17h08, e o registro é das 18h45. O resultado identifica cada arquivo lido pelo SHA-256, mas não diz de que commit nem de que tabelas as variáveis saíram. O programa confere as variáveis refazendo as árvores do ciclo 1 nas rodadas 1 e 2; na rodada 3 não há número publicado, e o resultado diz isso.

Nesta revisão não achei diferença: nas 61 votações da amostra, 19 delas de 2025–2026, as 27 variáveis recalculadas pela definição, com o código do commit `5ecf153` e as tabelas de hoje, são iguais às gravadas; nove variáveis de H2 recalculadas por código meu são iguais em todas as linhas; e, em todas as linhas de teste, o grupo da regra 4 e o objeto do grupo da regra 7 nas previsões gravadas batem com as variáveis (`s21_regras_coerentes.txt`). Sugiro gravar, junto do arquivo de variáveis e das previsões das regras, o commit e o SHA-256 das tabelas que os geraram.

### 9. Em 203 votações o registro de abertura é do primeiro voto ou posterior (menor)

Nessas votações a visão não entrega o registro, e o objeto prévio sai "requerimento" (115) ou "não identificado" (88). O objeto auditado diz texto-base (87), emenda (60) ou destaque (31). Na rodada 1 são 111 votações, e nelas o candidato dá 0,9378 e a referência, 1,0182. Não é vazamento: é o corte valendo contra os dois métodos. Sem elas o candidato vence do mesmo jeito (redução de 9,2%, 4,2% e 7,1%). Mas é sinal de que o relógio do registro de abertura tem folga de segundos a minutos, o que pesa no achado 3. Evidência: `p16_abertura.py`.

### 10. Casos de borda nos horários (menor)

- A votação `2260971-103`, de 03/12/2020, tem 318 votos com horário 43 segundos anterior à abertura: os arquivos e a segunda fonte discordam. Está só no treino. Nenhum voto de teste tem horário anterior à abertura da própria votação.
- Em 27 votações elegíveis os votos vêm da segunda fonte, sem horário por voto, e a abertura tem precisão de minuto. 18 estão em períodos de teste.

Evidência: `p03_horarios.py`, `p15_extras.py`. Não medi efeito.

## 3. A conta

Refiz tudo a partir das previsões gravadas, com o voto lido de novo de `votos.parquet` (`p01_conta.py`).

- Os 48 arquivos que o resultado diz ter lido têm hoje o mesmo SHA-256.
- Nas 24 comparações (quatro candidatos, dois horizontes, três rodadas), o log loss, a diferença, o intervalo, os dois erros de calibração e o veredito saem iguais aos de `relatorios/ciclo-3.json` até a sexta casa.
- A referência é a de menor log loss entre as regras do horizonte e o campeão, nas seis combinações.
- Com três sementes minhas e 5.000 reamostragens, nenhum veredito muda.

| Rodada | Candidato | Referência | Diferença | Intervalo publicado | Intervalos com sementes minhas | Redução | Erro de calibração: candidato e referência | Veredito |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,602383 | 0,662219 (`modelo-regras`) | −0,059837 | [−0,0802; −0,0390] | [−0,0803; −0,0396], [−0,0802; −0,0387], [−0,0796; −0,0395] | 9,04% | 0,0367 e 0,0829 | vence com relevância |
| 2 | 0,611614 | 0,635584 (`modelo-regras`) | −0,023971 | [−0,0416; −0,0068] | [−0,0411; −0,0069], [−0,0423; −0,0076], [−0,0413; −0,0061] | 3,77% | 0,0397 e 0,0818 | vence sem relevância |
| 3 | 0,586461 | 0,628934 (`regra-7`) | −0,042473 | [−0,0547; −0,0303] | [−0,0541; −0,0306], [−0,0548; −0,0302], [−0,0546; −0,0303] | 6,75% | 0,0338 e 0,0492 | vence com relevância |

Concorrentes à referência em H2, pela minha conta, iguais aos publicados:

| Rodada | Regra 1 | Regra 2 | Regra 3 | Regra 4 | Regra 7 | `modelo-regras` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,694696 | 0,693385 | 0,681156 | 0,684102 | 0,665831 | **0,662219** |
| 2 | 0,680583 | 0,675972 | 0,662157 | 0,659656 | 0,656529 | **0,635584** |
| 3 | 0,676477 | 0,671549 | 0,663555 | 0,665894 | **0,628934** | 0,645335 |

## 4. O candidato é o registrado

Reajustei as árvores rasas nas três rodadas com montagem de treino, codificação e chamada minhas (`modelo.py`, `p02_reajuste.py`): scikit-learn 1.10.0, taxa 0,05, 300 árvores, 8 folhas, mínimo de 200 por folha, semente 20261229, as 27 variáveis de H2, treino só com votos Sim ou Não do período de treino.

| Rodada | Votos de treino | Votações de treino | Linhas de teste | Linhas com probabilidade igual à gravada | Maior diferença |
| --- | --- | --- | --- | --- | --- |
| 1 | 271.805 | 714 | 647.589 | 647.589 | 0 |
| 2 | 775.539 | 1.977 | 292.851 | 292.851 | 0 |
| 3 | 1.002.410 | 2.548 | 309.487 | 309.487 | 0 |

- As previsões são iguais bit a bit, e as contagens de treino são as do resultado.
- O registro (`ciclos/ciclo-3.toml`) tem o SHA-256 que o livro de execuções anota, entrou em um commit só (`dc3f135`, 18h45) e a execução começou às 19h26. Entre o registro e a execução, nada mudou em `lab`, `ciclos` e `requirements.txt`.
- Com outras cinco sementes o log loss varia pouco e o veredito não muda (seção 6).

## 5. Vazamento em H2

Não achei vazamento. O que conferi e com que cobertura:

| O que | Como | Cobertura | Resultado |
| --- | --- | --- | --- |
| `dia_votacoes_encerradas`, `dia_taxa_sim`, `dep_dia_votos`, `dep_dia_taxa_sim`, `dep_dia_alinhamento_ao_governo`, `dep_ultimo_voto_no_dia` | Recalculadas por código meu, das tabelas de votações, resultados, votos e orientações, só com votação elegível do mesmo dia encerrada estritamente antes da abertura | Todas as 3.152 votações elegíveis, 1.616.055 linhas | 0 linhas diferentes |
| `dep_voto_anterior_na_proposicao` | O mesmo, com a última votação encerrada da mesma proposição | Todas | 0 linhas diferentes |
| `ordem_no_dia` | Posição pela abertura entre todas as nominais do dia | Todas as 3.168 | Igual |
| `objeto` | `objeto_previo` com `evidencia_em` anterior à abertura | Todas as 3.152 | Igual; nenhuma evidência no corte ou depois |
| As 27 variáveis de H2 | `lab.vazamento.conferir` com `variaveis_da_votacao`, e a definição contra o arquivo gravado | 61 votações de 2021 a 2026: 13 primeiras do dia, 9 que abrem com outra do dia ainda aberta | Nenhuma muda com o futuro adulterado; todas iguais ao gravado |
| Votos com horário anterior à abertura da própria votação | Tabela de votos | Todos | 318, de uma votação de 2020; nenhum em período de teste |
| Votos com horário posterior ao encerramento | Tabela de votos | Todos | 0 |
| Encerramento | Maior entre o registro do resultado e o último voto | Todas | Confere nas 3.168; nenhum encerramento anterior ou igual à abertura |
| Pares quase idênticos no mesmo dia | Parcela de votos iguais entre a última encerrada e a seguinte | 2.581 pares | 18 pares com 100% de votos iguais; em nenhum os votantes são os mesmos. Não há votação repetida |
| Textos de abertura e de apresentação | Busca de palavras de resultado | 2.081 registros de abertura e 2.122 de apresentação | Nenhum traz placar nem "rejeitado". Os que trazem "aprovado", "suprimido" ou "mantido" descrevem o item ou o parecer (li os de abertura e uma amostra dos de apresentação) |

**De onde vêm os horários.**

- A abertura é o primeiro voto em 2.674 votações. Em 466 votações remotas de 2020 e 2021 todos os votos têm a hora do resultado, e a abertura vem das páginas do portal. Em 27 os votos vêm da segunda fonte, sem hora por voto.
- O encerramento é o maior entre o registro oficial do resultado e o último voto. Em 9 votações o registro é anterior ao último voto, e vale o último voto.
- 97 das 2.608 votações que não são a primeira do dia abrem antes de alguma anterior encerrar. Nesses casos a anterior não conta: em 90 votações elegíveis, o número de encerradas é menor que o de abertas antes, e nunca maior.
- As 16 votações não elegíveis contam em `ordem_no_dia` e não contam nos sinais do dia. Votação simbólica não está na base.
- Em 84 votações a abertura cai em dia civil diferente do dia da sessão. O "dia" das variáveis é o da sessão.

**O que o teste de envenenamento cobre e o que não cobre.** Ele adultera toda linha que fica pública do corte em diante e o catálogo das votações que abrem depois. Pega quem lê além do corte ou conta linhas futuras. Não pega data pública errada na fonte. Não refaz a tabela `objeto_previo` a partir dos arquivos brutos: ela chega pronta, e as linhas da própria votação com relógio anterior ao corte são poupadas. Não toca na premissa da votação alvo (dia, proposição, tipo) nem na abertura dela em H2.

**O objeto prévio contra o auditado.** Os dois concordam em 2.863 de 3.152 votações (91%). O ganho não se concentra onde discordam: na rodada 1 essas votações têm 11% dos votos e 14% do ganho; na 2 o candidato é pior nelas; na 3 têm 9% dos votos e 5% do ganho. O objeto auditado usa o texto do resultado; li-o só para esta descrição.

**A suspeita antiga sobre o tipo REQ** (achado 4 de `docs/revisoes/regras-revisao-1.md`): com os dados até 2026, os pedidos de urgência registrados como REQ e os registrados com o tipo do projeto têm parcela de Sim parecida (por período, 0,75 a 0,84 nos primeiros e 0,77 a 0,87 nos segundos) e 8 rejeitados de 158 contra 8 de 223. Não vejo sinal de que o tipo carregue o desfecho. O que acontece na rodada 1 é outra coisa (achado 5).

Programas: `p03_horarios.py`, `p04_variaveis_do_dia.py`, `p05_veneno.py`, `p13_objeto.py`, `p15_extras.py`, `p16_abertura.py`.

## 6. De onde vem o ganho

Diferença de log loss entre o candidato e a referência do ciclo, nas previsões gravadas. A "parcela do ganho" de um grupo é a soma da diferença nele dividida pela soma no teste inteiro. Negativa quer dizer que ali o candidato é pior.

**Primeira votação do dia (nenhuma encerrada antes) contra as demais**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Demais | 433.208 | 1080 | 86% | 0,6075 | 0,6616 | −0,0540 | 78% |
| 1 | Primeira do dia | 70.526 | 183 | 14% | 0,5707 | 0,6662 | −0,0955 | 22% |
| 2 | Demais | 178.533 | 447 | 79% | 0,6137 | 0,6477 | −0,0341 | 112% |
| 2 | Primeira do dia | 48.338 | 124 | 21% | 0,6041 | 0,5908 | +0,0133 | −12% |
| 3 | Demais | 188.823 | 469 | 78% | 0,5861 | 0,6327 | −0,0466 | 85% |
| 3 | Primeira do dia | 53.993 | 135 | 22% | 0,5876 | 0,6156 | −0,0280 | 15% |

Com intervalo por reamostragem de dias: primeira do dia, [−0,1292; −0,0620], [−0,0172; +0,0436] e [−0,0509; −0,0049] nas rodadas 1, 2 e 3; demais, [−0,0755; −0,0315], [−0,0533; −0,0158] e [−0,0605; −0,0331]. "Primeira do dia" aqui é não haver votação encerrada na abertura: são 183, 124 e 135 votações em 178, 123 e 132 dias.

**Por número de votações do dia já encerradas na abertura**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 70.526 | 183 | 14% | 0,5707 | 0,6662 | −0,0955 | 22% |
| 1 | 1 | 64.497 | 165 | 13% | 0,6054 | 0,6629 | −0,0575 | 12% |
| 1 | 2 | 55.936 | 141 | 11% | 0,6200 | 0,6974 | −0,0774 | 14% |
| 1 | 3 a 5 | 130.151 | 326 | 26% | 0,5944 | 0,6591 | −0,0647 | 28% |
| 1 | 6 a 10 | 122.074 | 299 | 24% | 0,6399 | 0,6828 | −0,0429 | 17% |
| 1 | 11 ou mais | 60.550 | 149 | 12% | 0,5613 | 0,5896 | −0,0283 | 6% |
| 2 | 0 | 48.338 | 124 | 21% | 0,6041 | 0,5908 | +0,0133 | −12% |
| 2 | 1 | 35.877 | 89 | 16% | 0,6042 | 0,6285 | −0,0243 | 16% |
| 2 | 2 | 28.887 | 72 | 13% | 0,6495 | 0,6520 | −0,0025 | 1% |
| 2 | 3 a 5 | 57.716 | 144 | 25% | 0,6130 | 0,6675 | −0,0545 | 58% |
| 2 | 6 a 10 | 40.341 | 103 | 18% | 0,6181 | 0,6630 | −0,0449 | 33% |
| 2 | 11 ou mais | 15.712 | 39 | 7% | 0,5601 | 0,5717 | −0,0116 | 3% |
| 3 | 0 | 53.993 | 135 | 22% | 0,5876 | 0,6156 | −0,0280 | 15% |
| 3 | 1 | 39.158 | 96 | 16% | 0,5739 | 0,6271 | −0,0532 | 20% |
| 3 | 2 | 32.077 | 79 | 13% | 0,5895 | 0,6155 | −0,0260 | 8% |
| 3 | 3 a 5 | 62.849 | 154 | 26% | 0,5843 | 0,6359 | −0,0516 | 31% |
| 3 | 6 a 10 | 40.426 | 99 | 17% | 0,5945 | 0,6448 | −0,0503 | 20% |
| 3 | 11 ou mais | 14.313 | 41 | 6% | 0,5963 | 0,6389 | −0,0426 | 6% |

**Por posição no dia**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1ª | 68.733 | 178 | 14% | 0,5616 | 0,6633 | −0,1017 | 23% |
| 1 | 2ª | 62.755 | 161 | 12% | 0,6001 | 0,6559 | −0,0557 | 12% |
| 1 | 3ª | 56.962 | 144 | 11% | 0,6365 | 0,7093 | −0,0727 | 14% |
| 1 | 4ª e 5ª | 94.292 | 236 | 19% | 0,5836 | 0,6601 | −0,0765 | 24% |
| 1 | 6ª a 10ª | 141.439 | 349 | 28% | 0,6335 | 0,6719 | −0,0384 | 18% |
| 1 | 11ª em diante | 79.553 | 195 | 16% | 0,5819 | 0,6178 | −0,0359 | 9% |
| 2 | 1ª | 48.003 | 123 | 21% | 0,6050 | 0,5918 | +0,0132 | −12% |
| 2 | 2ª | 35.366 | 88 | 16% | 0,6069 | 0,6305 | −0,0236 | 15% |
| 2 | 3ª | 28.063 | 70 | 12% | 0,6397 | 0,6454 | −0,0057 | 3% |
| 2 | 4ª e 5ª | 44.385 | 111 | 20% | 0,6120 | 0,6737 | −0,0616 | 50% |
| 2 | 6ª a 10ª | 49.335 | 124 | 22% | 0,6201 | 0,6620 | −0,0419 | 38% |
| 2 | 11ª em diante | 21.719 | 55 | 10% | 0,5774 | 0,5901 | −0,0127 | 5% |
| 3 | 1ª | 52.412 | 131 | 22% | 0,5783 | 0,6082 | −0,0299 | 15% |
| 3 | 2ª | 39.923 | 98 | 16% | 0,5872 | 0,6376 | −0,0503 | 19% |
| 3 | 3ª | 32.097 | 79 | 13% | 0,5876 | 0,6150 | −0,0274 | 9% |
| 3 | 4ª e 5ª | 46.527 | 114 | 19% | 0,5760 | 0,6192 | −0,0433 | 20% |
| 3 | 6ª a 10ª | 53.481 | 131 | 22% | 0,6004 | 0,6548 | −0,0544 | 28% |
| 3 | 11ª em diante | 18.376 | 51 | 8% | 0,5921 | 0,6430 | −0,0509 | 9% |

**Por tipo de proposição (tipos com menos de 5.000 votos juntos em "outros")**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MPV | 139.581 | 367 | 28% | 0,5830 | 0,6041 | −0,0211 | 10% |
| 1 | PEC | 90.588 | 207 | 18% | 0,6298 | 0,6977 | −0,0679 | 20% |
| 1 | PL | 176.526 | 448 | 35% | 0,5978 | 0,6462 | −0,0485 | 28% |
| 1 | PLP | 57.077 | 143 | 11% | 0,6876 | 0,7240 | −0,0364 | 7% |
| 1 | REQ | 29.873 | 72 | 6% | 0,4633 | 0,7903 | −0,3269 | 32% |
| 1 | outros | 10.089 | 26 | 2% | 0,6346 | 0,6982 | −0,0636 | 2% |
| 2 | MPV | 16.526 | 46 | 7% | 0,5516 | 0,5572 | −0,0056 | 2% |
| 2 | PEC | 26.364 | 59 | 12% | 0,5923 | 0,6174 | −0,0251 | 12% |
| 2 | PL | 117.638 | 304 | 52% | 0,6432 | 0,6784 | −0,0352 | 76% |
| 2 | PLP | 35.609 | 85 | 16% | 0,6176 | 0,6533 | −0,0357 | 23% |
| 2 | REQ | 24.106 | 61 | 11% | 0,4998 | 0,4537 | +0,0461 | −20% |
| 2 | outros | 6.628 | 16 | 3% | 0,6512 | 0,7092 | −0,0579 | 7% |
| 3 | MPV | 12.325 | 30 | 5% | 0,5684 | 0,5903 | −0,0219 | 3% |
| 3 | PDL | 12.106 | 32 | 5% | 0,5728 | 0,5553 | +0,0175 | −2% |
| 3 | PEC | 25.325 | 56 | 10% | 0,5207 | 0,5568 | −0,0361 | 9% |
| 3 | PL | 135.450 | 347 | 56% | 0,6072 | 0,6590 | −0,0519 | 68% |
| 3 | PLP | 38.310 | 92 | 16% | 0,5558 | 0,5801 | −0,0243 | 9% |
| 3 | REQ | 10.592 | 26 | 4% | 0,5091 | 0,6172 | −0,1081 | 11% |
| 3 | outros | 8.708 | 21 | 4% | 0,7294 | 0,7568 | −0,0274 | 2% |

**Por objeto identificado antes do voto**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | destaque | 121.421 | 299 | 24% | 0,5845 | 0,5870 | −0,0024 | 1% |
| 1 | emenda | 110.141 | 282 | 22% | 0,5897 | 0,5912 | −0,0016 | 1% |
| 1 | nao_identificado | 24.431 | 61 | 5% | 0,9403 | 1,1109 | −0,1706 | 14% |
| 1 | outro | 10.802 | 26 | 2% | 0,3918 | 0,6147 | −0,2229 | 8% |
| 1 | requerimento | 175.179 | 446 | 35% | 0,6310 | 0,7041 | −0,0731 | 42% |
| 1 | texto_base | 61.760 | 149 | 12% | 0,4820 | 0,6487 | −0,1667 | 34% |
| 2 | destaque | 38.281 | 93 | 17% | 0,5761 | 0,5498 | +0,0263 | −19% |
| 2 | emenda | 35.986 | 90 | 16% | 0,6804 | 0,7528 | −0,0724 | 48% |
| 2 | nao_identificado | 2.269 | 6 | 1% | 0,6627 | 0,5902 | +0,0726 | −3% |
| 2 | outro | 3.212 | 9 | 1% | 0,4138 | 0,4513 | −0,0375 | 2% |
| 2 | requerimento | 111.644 | 287 | 49% | 0,6587 | 0,6772 | −0,0185 | 38% |
| 2 | texto_base | 35.479 | 86 | 16% | 0,4465 | 0,4979 | −0,0514 | 34% |
| 3 | destaque | 48.886 | 121 | 20% | 0,5523 | 0,6073 | −0,0551 | 26% |
| 3 | emenda | 17.237 | 43 | 7% | 0,7515 | 0,7433 | +0,0082 | −1% |
| 3 | nao_identificado | 6.448 | 16 | 3% | 0,6326 | 0,7271 | −0,0945 | 6% |
| 3 | outro | 3.139 | 8 | 1% | 0,6094 | 0,7090 | −0,0996 | 3% |
| 3 | requerimento | 118.239 | 299 | 49% | 0,6571 | 0,6913 | −0,0342 | 39% |
| 3 | texto_base | 48.867 | 117 | 20% | 0,3839 | 0,4412 | −0,0572 | 27% |

**Por semestre**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2021, 1º sem. | 141.712 | 338 | 28% | 0,6139 | 0,6835 | −0,0696 | 33% |
| 1 | 2021, 2º sem. | 170.869 | 420 | 34% | 0,5970 | 0,6434 | −0,0464 | 26% |
| 1 | 2022, 1º sem. | 121.789 | 322 | 24% | 0,5974 | 0,6525 | −0,0551 | 22% |
| 1 | 2022, 2º sem. | 69.364 | 183 | 14% | 0,6007 | 0,6821 | −0,0814 | 19% |
| 2 | 2023, 1º sem. | 26.519 | 64 | 12% | 0,6374 | 0,6475 | −0,0101 | 5% |
| 2 | 2023, 2º sem. | 92.160 | 234 | 41% | 0,5899 | 0,6097 | −0,0197 | 33% |
| 2 | 2024, 1º sem. | 41.185 | 101 | 18% | 0,5899 | 0,5963 | −0,0064 | 5% |
| 2 | 2024, 2º sem. | 67.007 | 172 | 30% | 0,6446 | 0,6907 | −0,0461 | 57% |
| 3 | 2025, 1º sem. | 58.305 | 154 | 24% | 0,6103 | 0,6429 | −0,0326 | 18% |
| 3 | 2025, 2º sem. | 111.996 | 276 | 46% | 0,5983 | 0,6469 | −0,0486 | 53% |
| 3 | 2026, 1º sem. | 44.912 | 110 | 18% | 0,5407 | 0,6017 | −0,0611 | 27% |
| 3 | 2026, 2º sem. | 27.603 | 64 | 11% | 0,5626 | 0,5708 | −0,0081 | 2% |

Intervalos por semestre que incluem zero: o primeiro de 2022; os três primeiros da rodada 2; o segundo de 2026.

**Por partido (resumo; partidos com menos de 8.000 votos juntos em "outros")**

| Rodada | Grupos | Em quantos o candidato é melhor | Menor ganho | Maior ganho | Partido que mais pesa no ganho |
| --- | --- | --- | --- | --- | --- |
| 1 | 20 | 20 | NOVO (−0,0080) | PSOL (−0,0930) | PL (14% do ganho, 10% dos votos) |
| 2 | 9 | 8 | PDT (+0,0116) | PL (−0,0526) | PL (38% do ganho, 17% dos votos) |
| 3 | 9 | 9 | PL (−0,0294) | UNIAO (−0,0640) | outros (20% do ganho, 20% dos votos) |

**Por orientação que o partido viria a dar (só descreve: não é conhecida em H2)**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Não | 205.673 | 1185 | 41% | 0,6767 | 0,6847 | −0,0080 | 5% |
| 1 | Sim | 261.905 | 1202 | 52% | 0,5407 | 0,6423 | −0,1016 | 88% |
| 1 | sem Sim/Não | 36.156 | 1080 | 7% | 0,6268 | 0,6786 | −0,0519 | 6% |
| 2 | Não | 75.028 | 483 | 33% | 0,7811 | 0,9639 | −0,1828 | 252% |
| 2 | Sim | 124.393 | 518 | 55% | 0,4935 | 0,4209 | +0,0726 | −166% |
| 2 | sem Sim/Não | 27.450 | 340 | 12% | 0,6837 | 0,7114 | −0,0277 | 14% |
| 3 | Não | 40.647 | 504 | 17% | 0,8088 | 0,7967 | +0,0120 | −5% |
| 3 | Sim | 79.246 | 527 | 33% | 0,4457 | 0,5035 | −0,0578 | 44% |
| 3 | sem Sim/Não | 122.923 | 558 | 51% | 0,6037 | 0,6543 | −0,0506 | 60% |

**Por orientação que o Governo viria a dar (só descreve)**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Não | 187.809 | 491 | 37% | 0,6334 | 0,6675 | −0,0341 | 21% |
| 1 | Sim | 208.146 | 513 | 41% | 0,5423 | 0,6359 | −0,0936 | 65% |
| 1 | sem Sim/Não | 107.779 | 259 | 21% | 0,6644 | 0,7038 | −0,0395 | 14% |
| 2 | Não | 70.075 | 182 | 31% | 0,7269 | 0,8015 | −0,0746 | 96% |
| 2 | Sim | 113.369 | 278 | 50% | 0,5418 | 0,5245 | +0,0174 | −36% |
| 2 | sem Sim/Não | 43.427 | 111 | 19% | 0,6077 | 0,6579 | −0,0502 | 40% |
| 3 | Não | 72.394 | 184 | 30% | 0,7073 | 0,7003 | +0,0070 | −5% |
| 3 | Sim | 111.804 | 271 | 46% | 0,4996 | 0,5707 | −0,0711 | 77% |
| 3 | sem Sim/Não | 58.618 | 149 | 24% | 0,6030 | 0,6519 | −0,0489 | 28% |

**Votações disputadas contra folgadas (definido pelo resultado: só descreve)**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Disputada (40% a 60% de Sim) | 26.662 | 66 | 5% | 0,6603 | 0,6772 | −0,0170 | 1% |
| 1 | Folgada | 477.072 | 1197 | 95% | 0,5991 | 0,6614 | −0,0622 | 99% |
| 2 | Disputada (40% a 60% de Sim) | 16.051 | 39 | 7% | 0,7232 | 0,6970 | +0,0262 | −8% |
| 2 | Folgada | 210.820 | 532 | 93% | 0,6031 | 0,6309 | −0,0278 | 108% |
| 3 | Disputada (40% a 60% de Sim) | 16.288 | 41 | 7% | 0,6976 | 0,7319 | −0,0343 | 5% |
| 3 | Folgada | 226.528 | 563 | 93% | 0,5785 | 0,6215 | −0,0431 | 95% |

**Pelo que o deputado fez na última votação encerrada do dia**

| Rodada | Grupo | Votos | Votações | Parcela dos votos | Candidato | Referência | Diferença | Parcela do ganho |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Não | 175.061 | 1069 | 35% | 0,5880 | 0,6401 | −0,0521 | 30% |
| 1 | Sim | 205.777 | 1079 | 41% | 0,6246 | 0,6800 | −0,0554 | 38% |
| 1 | nenhuma | 70.526 | 183 | 14% | 0,5707 | 0,6662 | −0,0955 | 22% |
| 1 | outro | 2.791 | 404 | 1% | 0,8280 | 0,7831 | +0,0450 | 0% |
| 1 | sem_voto | 49.579 | 1080 | 10% | 0,5934 | 0,6539 | −0,0606 | 10% |
| 2 | Não | 66.697 | 437 | 29% | 0,6386 | 0,6898 | −0,0512 | 63% |
| 2 | Sim | 94.127 | 446 | 41% | 0,5937 | 0,6143 | −0,0206 | 36% |
| 2 | nenhuma | 48.338 | 124 | 21% | 0,6041 | 0,5908 | +0,0133 | −12% |
| 2 | outro | 1.253 | 230 | 1% | 0,6999 | 0,8479 | −0,1479 | 3% |
| 2 | sem_voto | 16.456 | 446 | 7% | 0,6202 | 0,6532 | −0,0331 | 10% |
| 3 | Não | 70.583 | 465 | 29% | 0,5886 | 0,6609 | −0,0723 | 50% |
| 3 | Sim | 99.050 | 469 | 41% | 0,5852 | 0,6172 | −0,0319 | 31% |
| 3 | nenhuma | 53.993 | 135 | 22% | 0,5876 | 0,6156 | −0,0280 | 15% |
| 3 | outro | 391 | 166 | 0% | 0,6293 | 0,6542 | −0,0249 | 0% |
| 3 | sem_voto | 18.799 | 469 | 8% | 0,5808 | 0,6086 | −0,0279 | 5% |

**Direção da votação e diferença entre deputados.** Dando a todos os deputados a média prevista da votação, o candidato fica com 0,6543, 0,6265 e 0,6274, e a referência com 0,6794, 0,6411 e 0,6415. Essa parte, que é acertar para que lado vai o Plenário, responde por 0,025, 0,015 e 0,014 da diferença. O resto (0,035, 0,010 e 0,028) vem de diferenciar deputados dentro da votação. Quem soubesse o placar e desse a todos a parcela real de Sim teria 0,472, 0,461 e 0,504: o candidato, com 0,60, ainda está longe disso.

**Reajuste sem um bloco de variáveis (evidência de revisão; mesmos parâmetros e semente)**

| O que foi tirado | Rodada 1 | Rodada 2 | Rodada 3 |
| --- | --- | --- | --- |
| Nada (o candidato) | 0,6024 | 0,6116 | 0,5865 |
| Referência da rodada | 0,6622 | 0,6356 | 0,6289 |
| Sem o bloco do dia (6 variáveis) | 0,6088; vence com relevância | 0,6111; vence sem relevância | 0,5963; vence com relevância |
| Sem o bloco do dia e sem dep_voto_anterior_na_proposicao | 0,6161; vence com relevância | 0,6402; não vence | 0,6009; vence sem relevância |
| Sem dep_voto_anterior_na_proposicao | 0,6146; vence com relevância | 0,6217; não vence | 0,5859; vence com relevância |
| Sem o bloco do objeto (objeto e as duas taxas no objeto) | 0,7089; não vence | 0,6516; não vence | 0,6571; não vence |
| Sem posição no dia (ordem_no_dia, dia_votacoes_encerradas) | 0,5996; vence com relevância | 0,6112; vence sem relevância | 0,5869; vence com relevância |
| Sem o tipo (tipo_proposicao e as duas taxas no tipo) | 0,5994; vence com relevância | 0,6281; não vence | 0,5947; vence com relevância |
| Sem as 10 variáveis só de H2 (as 17 de H1, na visão de H2) | 0,7161; não vence | 0,6552; não vence | 0,6633; não vence |
| Só o bloco do dia e o objeto (7 variáveis) | 0,6622; não vence | 0,6242; não vence | 0,6041; vence sem relevância |

**O mesmo candidato com outras cinco sementes**

| Rodada | Log loss (menor a maior) | Vereditos |
| --- | --- | --- |
| 1 | 0,6006 a 0,6034 | vence com relevância |
| 2 | 0,6090 a 0,6147 | vence sem relevância |
| 3 | 0,5862 a 0,5884 | vence com relevância |

**Importância por permutação no treino (aumento do log loss ao embaralhar; amostra de 250 mil votos de treino)**

| Posição | Rodada 1 | Rodada 2 | Rodada 3 |
| --- | --- | --- | --- |
| 1 | [bloco do dia, junto] 0,115 | `part_taxa_sim_no_objeto` 0,060 | `part_taxa_sim_no_objeto` 0,061 |
| 2 | `part_taxa_sim_no_objeto` 0,079 | [bloco do dia, junto] 0,050 | [bloco do dia, junto] 0,045 |
| 3 | `dia_taxa_sim` 0,074 | `dep_taxa_sim_no_objeto` 0,042 | `tipo_proposicao` 0,039 |
| 4 | `tipo_proposicao` 0,056 | `tipo_proposicao` 0,041 | `dep_voto_anterior_na_proposicao` 0,033 |
| 5 | `objeto` 0,048 | `dep_voto_anterior_na_proposicao` 0,033 | `objeto` 0,030 |
| 6 | `dia_votacoes_encerradas` 0,037 | `objeto` 0,028 | `dia_taxa_sim` 0,021 |
| 7 | `autor_alinhamento_ao_governo` 0,031 | `dia_taxa_sim` 0,027 | `dep_taxa_sim_no_objeto` 0,020 |
| 8 | `origem` 0,031 | `autor_alinhamento_ao_governo` 0,013 | `autor_alinhamento_ao_governo` 0,011 |
| 9 | `dep_taxa_sim_no_objeto` 0,029 | `dia_votacoes_encerradas` 0,010 | `dep_dia_taxa_sim` 0,008 |
| 10 | `dep_voto_anterior_na_proposicao` 0,027 | `dep_dia_taxa_sim` 0,010 | `dep_dia_alinhamento_ao_governo` 0,008 |

A permutação é no treino e mede o que o modelo usa, não o que generaliza. Na rodada 1 o bloco do dia é o que o modelo mais usa no treino e o que menos faz falta no teste.

## 7. A régua mais dura

**Montadas pela revisão, depois de visto o resultado.** Cada régua separa os votos em grupos, só com variáveis gravadas de H2. A probabilidade de um grupo é a frequência de Sim dele nos votos de treino da rodada, somando 1 Sim e 1 Não. Sem sinal, ou com grupo que não apareceu no treino, vale a régua indicada. Faixa inclui o limite de baixo; a última inclui o 1.

| Régua | Grupos | Sem sinal | Grupos no treino |
| --- | --- | --- | --- |
| A | O que o deputado fez na última votação encerrada do dia × taxa de Sim dele no dia (5 faixas, mais "sem voto") × taxa de Sim do dia (5 faixas) | Nenhuma encerrada no dia: regra 7 | 106 a 108 |
| B | Taxa de Sim do deputado no dia (5 faixas, mais "sem voto") × alinhamento do partido ao Governo (5 faixas) × objeto | Nenhuma encerrada no dia: regra 7 | 195 a 212 |
| C | Taxa de Sim do deputado em votações passadas com o mesmo objeto (10 faixas) × objeto × origem da proposição | Menos de 20 votos no objeto: regra 7 | 139 a 201 |
| D | A | C; depois regra 7 | |
| E | O que o deputado fez na última votação encerrada do dia × objeto × taxa de Sim do dia (5 faixas) | Nenhuma encerrada no dia: regra 7 | 111 a 120 |
| F | E | C; depois regra 7 | |
| G | Objeto × taxa de Sim do partido, no mandato, em votações com o mesmo objeto (10 faixas) | Partido sem 20 votos no objeto: regra 7 | 56 a 58 |
| H | G × o que o deputado fez na última votação encerrada da mesma proposição | G | 248 a 265 |

As seis primeiras foram escritas antes de qualquer uma ser medida. A G e a H foram escritas depois da retirada de blocos. Não ajustei faixa nem troquei sinal depois de medir. A descida vai direto para a previsão gravada da regra 7, que já traz a escada do protocolo.

**Réguas montadas pelo revisor depois de visto o resultado**

| Régua | Rodada | Log loss da régua | Referência do ciclo | Candidato | Candidato − régua | Intervalo de 95% | Redução | Veredito contra a régua | Sobra do ganho declarado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 1 | 0,6808 | 0,6622 | 0,6024 | −0,0784 | [−0,1017; −0,0552] | 11,5% | vence com relevância | 131% |
| A | 2 | 0,6637 | 0,6356 | 0,6116 | −0,0521 | [−0,0699; −0,0349] | 7,9% | vence com relevância | 217% |
| A | 3 | 0,6603 | 0,6289 | 0,5865 | −0,0739 | [−0,0914; −0,0557] | 11,2% | vence com relevância | 174% |
| B | 1 | 0,6318 | 0,6622 | 0,6024 | −0,0294 | [−0,0494; −0,0088] | 4,7% | vence sem relevância | 49% |
| B | 2 | 0,6359 | 0,6356 | 0,6116 | −0,0243 | [−0,0429; −0,0064] | 3,8% | vence sem relevância | 101% |
| B | 3 | 0,6226 | 0,6289 | 0,5865 | −0,0362 | [−0,0465; −0,0257] | 5,8% | vence com relevância | 85% |
| C | 1 | 0,6537 | 0,6622 | 0,6024 | −0,0513 | [−0,0723; −0,0288] | 7,8% | vence com relevância | 86% |
| C | 2 | 0,6728 | 0,6356 | 0,6116 | −0,0611 | [−0,0767; −0,0447] | 9,1% | vence com relevância | 255% |
| C | 3 | 0,6389 | 0,6289 | 0,5865 | −0,0524 | [−0,0670; −0,0381] | 8,2% | vence com relevância | 123% |
| D | 1 | 0,6770 | 0,6622 | 0,6024 | −0,0746 | [−0,0984; −0,0511] | 11,0% | vence com relevância | 125% |
| D | 2 | 0,6633 | 0,6356 | 0,6116 | −0,0517 | [−0,0692; −0,0338] | 7,8% | vence com relevância | 216% |
| D | 3 | 0,6610 | 0,6289 | 0,5865 | −0,0745 | [−0,0921; −0,0569] | 11,3% | vence com relevância | 175% |
| E | 1 | 0,6672 | 0,6622 | 0,6024 | −0,0648 | [−0,0882; −0,0411] | 9,7% | vence com relevância | 108% |
| E | 2 | 0,6132 | 0,6356 | 0,6116 | −0,0016 | [−0,0174; +0,0134] | 0,3% | não vence | 7% |
| E | 3 | 0,6167 | 0,6289 | 0,5865 | −0,0303 | [−0,0429; −0,0169] | 4,9% | vence sem relevância | 71% |
| F | 1 | 0,6634 | 0,6622 | 0,6024 | −0,0610 | [−0,0845; −0,0379] | 9,2% | vence com relevância | 102% |
| F | 2 | 0,6128 | 0,6356 | 0,6116 | −0,0012 | [−0,0155; +0,0126] | 0,2% | não vence | 5% |
| F | 3 | 0,6174 | 0,6289 | 0,5865 | −0,0309 | [−0,0429; −0,0178] | 5,0% | vence com relevância | 73% |
| G | 1 | 0,6384 | 0,6622 | 0,6024 | −0,0360 | [−0,0565; −0,0154] | 5,6% | vence com relevância | 60% |
| G | 2 | 0,6508 | 0,6356 | 0,6116 | −0,0392 | [−0,0563; −0,0245] | 6,0% | vence com relevância | 164% |
| G | 3 | 0,6308 | 0,6289 | 0,5865 | −0,0443 | [−0,0560; −0,0314] | 7,0% | vence com relevância | 104% |
| H | 1 | 0,6424 | 0,6622 | 0,6024 | −0,0400 | [−0,0615; −0,0172] | 6,2% | vence com relevância | 67% |
| H | 2 | 0,6502 | 0,6356 | 0,6116 | −0,0385 | [−0,0572; −0,0221] | 5,9% | vence com relevância | 161% |
| H | 3 | 0,6234 | 0,6289 | 0,5865 | −0,0370 | [−0,0462; −0,0287] | 5,9% | vence com relevância | 87% |

"Sobra" é a diferença do candidato para a régua dividida pela diferença dele para a referência do ciclo. Acima de 100% quer dizer que a régua é pior que a referência do ciclo naquela rodada.

**Contra a régua mais dura de cada rodada (escolhida no teste, como a melhor regra do protocolo)**

| Rodada | Régua mais dura | Log loss dela | Candidato | Diferença | Intervalo de 95% | Redução | Veredito | Sobra do ganho declarado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | B | 0,6318 | 0,6024 | −0,0294 | [−0,0494; −0,0088] | 4,7% | vence sem relevância | 49% |
| 2 | F | 0,6128 | 0,6116 | −0,0012 | [−0,0155; +0,0126] | 0,2% | não vence | 5% |
| 3 | E | 0,6167 | 0,5865 | −0,0303 | [−0,0429; −0,0169] | 4,9% | vence sem relevância | 71% |

- **Sobra do ganho contra a régua mais dura de cada rodada: 49%, 5% e 71%.** O candidato venceria pelo critério do protocolo nas rodadas 1 e 3, sem relevância, e não venceria na 2.
- A régua E vence a referência do ciclo na rodada 2 por 0,0224, com intervalo [−0,0437; −0,0018]. Na rodada 3 a diferença é −0,0122, com intervalo que inclui zero. Na 1 ela não é melhor que a referência (+0,0049, com intervalo que inclui zero).
- Na rodada 2, contra a F, o candidato é melhor na primeira votação do dia (−0,0427) e pior nas demais (+0,0101, com intervalo que inclui zero).

## 8. Acaso, comparações múltiplas e dependência entre dias

**Intervalo da diferença para a referência do ciclo, por unidade de reamostragem (20.000 reamostragens, semente minha)**

| Rodada | Unidade | Unidades | Intervalo de 95% | z | Intervalo com correção para 18 comparações | Exclui zero com a correção |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | votação | 1263 | [−0,0755; −0,0443] | −7,5 | [−0,0838; −0,0364] | sim |
| 1 | dia | 178 | [−0,0798; −0,0388] | −5,7 | [−0,0896; −0,0262] | sim |
| 1 | semana | 76 | [−0,0807; −0,0377] | −5,5 | [−0,0904; −0,0259] | sim |
| 1 | mês | 21 | [−0,0802; −0,0422] | −6,2 | [−0,0913; −0,0339] | sim |
| 1 | trimestre | 8 | [−0,0827; −0,0442] | −6,1 | [−0,0979; −0,0384] | sim |
| 1 | proposição | 322 | [−0,0816; −0,0370] | −5,3 | [−0,0934; −0,0248] | sim |
| 1 | blocos móveis de 5 dias de votação | | [−0,0808; −0,0391] | −5,5 | | |
| 1 | blocos móveis de 20 dias de votação | | [−0,0831; −0,0410] | −5,5 | | |
| 2 | votação | 571 | [−0,0383; −0,0097] | −3,3 | [−0,0466; −0,0023] | sim |
| 2 | dia | 123 | [−0,0416; −0,0072] | −2,7 | [−0,0502; +0,0026] | não |
| 2 | semana | 63 | [−0,0388; −0,0089] | −3,1 | [−0,0469; −0,0004] | sim |
| 2 | mês | 21 | [−0,0411; −0,0061] | −2,7 | [−0,0499; +0,0030] | não |
| 2 | trimestre | 8 | [−0,0429; −0,0049] | −2,4 | [−0,0526; +0,0060] | não |
| 2 | proposição | 231 | [−0,0404; −0,0069] | −2,8 | [−0,0488; +0,0021] | não |
| 2 | blocos móveis de 5 dias de votação | | [−0,0397; −0,0087] | −3,0 | | |
| 2 | blocos móveis de 20 dias de votação | | [−0,0412; −0,0089] | −2,9 | | |
| 3 | votação | 604 | [−0,0544; −0,0304] | −7,0 | [−0,0602; −0,0241] | sim |
| 3 | dia | 132 | [−0,0548; −0,0303] | −6,9 | [−0,0611; −0,0240] | sim |
| 3 | semana | 67 | [−0,0558; −0,0297] | −6,4 | [−0,0627; −0,0230] | sim |
| 3 | mês | 22 | [−0,0580; −0,0276] | −5,5 | [−0,0675; −0,0207] | sim |
| 3 | trimestre | 8 | [−0,0604; −0,0221] | −4,3 | [−0,0707; −0,0059] | sim |
| 3 | proposição | 254 | [−0,0539; −0,0308] | −7,2 | [−0,0598; −0,0244] | sim |
| 3 | blocos móveis de 5 dias de votação | | [−0,0559; −0,0290] | −6,2 | | |
| 3 | blocos móveis de 20 dias de votação | | [−0,0576; −0,0251] | −5,1 | | |

- **A dependência entre dias é pequena.** A autocorrelação da diferença média por dia fica entre −0,07 e +0,17 nas defasagens de 1 a 10 dias de votação. Reamostrar semanas, meses, trimestres, proposições ou blocos de 5 a 20 dias seguidos não muda nenhum veredito contra a referência do ciclo. O intervalo por dia do protocolo é adequado aqui.
- **Acaso puro.** Se o candidato não fosse melhor em nada, a chance de o intervalo excluir zero a favor dele em uma rodada seria 2,5%. Em três testes de dias diferentes, 0,0016%; em 18 comparações, 0,03%. O acaso não explica as rodadas 1 e 3. Para a rodada 2 sozinha a conta é outra: z de −2,7 dá cerca de 0,3% de um lado só, e 6% depois de multiplicar por 18. Não dá para descartar o acaso com folga.
- **As rodadas não são independentes no desenho.** O ruído dos testes é independente, porque os dias são outros. O que as rodadas têm em comum é o método: família, variáveis e parâmetros foram escolhidos depois de vistas as rodadas 1 e 2 (achado 4). Por isso a conta de acaso acima vale inteira só para a rodada 3.
- **A conta das 18 comparações** está certa: 6 do ciclo 1, 4 do ciclo 2 e 8 do ciclo 3. Ela não conta quantas vezes cada rodada foi vista com árvores em H2: uma configuração nas rodadas 1 e 2 antes deste ciclo (a do ciclo 1), nenhuma na 3; neste ciclo, três candidatos de árvores de uma vez.
- **Estabilidade.** Sem os 5, 10 e 20 melhores dias, a rodada 1 dá redução de 7,9%, 6,7% e 4,8%, e a 3 dá 5,6%, 4,7% e 3,2%, sempre com intervalo que exclui zero. A rodada 2 não vence já sem os 5. Tirando um partido, um tipo ou um objeto de cada vez, as rodadas 1 e 3 seguem vencendo: no pior caso de cada uma (sem o tipo REQ na 1, sem o tipo PL na 3) a redução é 6,6% e 5,2%. A rodada 2 não (achado 2).

## 9. O que mais o ciclo afirma: separar por tipo

Cada candidato separado contra o seu par sem separação, nas mesmas linhas (`p14_por_tipo.py`). Em H1 e H2 o par das árvores rasas por tipo são as árvores rasas; o da regressão por tipo é o campeão; o das árvores do ciclo 1 por tipo é o `modelo-arvores` do ciclo 1, que só tem previsão gravada nas rodadas 1 e 2.

| Horizonte | Par | Rodada 1 | Rodada 2 | Rodada 3 |
| --- | --- | --- | --- | --- |
| H1 | Árvores rasas | +0,1202, pior | +0,0492, pior | +0,0236, pior |
| H1 | Regressão sobre regras | +0,0334, pior | +0,0031, sem diferença clara | +0,0048, pior |
| H1 | Árvores do ciclo 1 | +0,2507, pior | +0,0891, pior | sem par gravado |
| H2 | Árvores rasas | +0,0654, pior | +0,0249, pior | +0,0089, sem diferença clara |
| H2 | Regressão sobre regras | +0,0240, pior | +0,0130, pior | −0,0057, sem diferença clara |
| H2 | Árvores do ciclo 1 | +0,1450, pior | +0,0497, pior | sem par gravado |

"Pior" quer dizer que o intervalo de 95% da diferença, separado menos par, fica todo acima de zero. A hipótese do ciclo, que separar por tipo reduz o log loss, é refutada: em nenhuma das 16 comparações o separado é melhor com intervalo que exclui zero. A frase da D-095 precisa do ajuste do achado 6. O registro previa modelo próprio só para PL, MPV, PEC e PLP; nas rodadas 2 e 3 o tipo REQ também passou do mínimo, o que está dentro da regra registrada.

## 10. O que tentei e não quebrou

- Refazer a conta inteira a partir das previsões: tudo igual até a sexta casa.
- Reajustar o candidato com código meu: previsões iguais bit a bit nas três rodadas.
- Recalcular das tabelas as variáveis do dia, só com o que encerrou antes da abertura: iguais em todas as linhas.
- Achar votação do mesmo dia contada antes de encerrar, votação repetida com outro identificador, ou voto de teste anterior à abertura: não há.
- Envenenar o futuro em 61 votações reais: nenhuma variável muda.
- Achar o desfecho no texto dos registros de abertura e de apresentação: não está.
- Trocar a semente do modelo: o log loss varia de 0,6006 a 0,6034, de 0,6090 a 0,6147 e de 0,5862 a 0,5884, e o veredito não muda.
- Trocar a semente e a unidade da reamostragem: nenhum veredito muda contra a referência do ciclo.
- Tirar os melhores dias, um partido, um tipo ou um objeto: as rodadas 1 e 3 seguem vencendo.
- Tirar as 94 votações remotas de 2021, em que a abertura vem da segunda fonte e o ganho por voto é maior (−0,146): a rodada 1 fica em −0,0523, com intervalo [−0,0721; −0,0312].
- Tirar o tipo REQ, suspeito desde a revisão das regras: o candidato segue vencendo nas três rodadas.
- Tirar as variáveis de tipo, de posição no dia ou o bloco do dia: as rodadas 1 e 3 seguem vencendo com relevância.
- Calibração: o erro do candidato é menor que o da referência nas três rodadas.
- Por partido: o candidato é melhor nos 20 grupos da rodada 1, em 8 de 9 na 2 e nos 9 da 3.

## 11. O que o resultado sustenta e o que não sustenta

**Sustenta.**

- No desenvolvimento, com o que a base reconstrói como público na abertura, as árvores rasas preveem o voto melhor que as regras do protocolo e que o campeão de H2 nos três testes.
- Em 2025–2026, período em que não havia medida de árvores em H2, a diferença é de 0,042 e não é acaso.
- O ganho aparece também na primeira votação do dia em duas rodadas. Ele vem de saber o objeto da votação e o histórico de cada deputado e partido nesse objeto.
- A calibração do candidato é melhor que a da referência.
- Separar por tipo não ajuda.

**Não sustenta.**

- Que o candidato vence nas três rodadas uma régua simples bem montada. Na rodada 2 ele empata com uma tabela de 120 grupos.
- Que a redução é relevante contra a régua mais dura: fica em 4,7% e 4,9% nas rodadas 1 e 3.
- Que o ganho vem de ler o que aconteceu no dia. Isso vale 23% a 34% do ganho nas rodadas 1 e 3.
- Que ele vencerá na segunda prova. Não foi medido em prova lacrada. A prova começa um mandato e uma legislatura, e no único trecho parecido do desenvolvimento não há ganho.
- Que H2 funciona ao vivo. A base supõe que o objeto e os votos do dia estavam públicos no primeiro voto, pelo relógio da fonte. A captura diária não mostra isso; só a coleta ao vivo pode mostrar.
- Que o voto fica previsível na abertura. O candidato dá 0,59 a 0,61; o acaso é 0,693; quem soubesse só o placar teria 0,46 a 0,50.

**O candidato era o controle. Isso muda algo?** Não muda a validade: ele foi registrado antes da medida, com parâmetros fixos, e o registro esperava que "pelo menos um candidato" vencesse nas três rodadas. O resultado mostra os quatro. Muda a leitura: a hipótese do ciclo foi refutada, e o que venceu é o modelo de árvores do ciclo 1 com outros parâmetros (achado 4).

**O que eu exigiria antes de ele virar o campeão de H2 que vai à segunda prova.**

1. Uma régua de H2 com o objeto e os sinais do dia no protocolo, escrita antes de ser medida pelo código do projeto, e o ciclo relido contra ela. Com a F, o resultado esperado é: vence nas rodadas 1 e 3, empata na 2.
2. A decisão, registrada, sobre o que fazer com esse empate: o protocolo pede as três rodadas.
3. O relatório do ciclo com o ganho ao lado da régua dura, com e sem o tipo REQ, e por primeira votação do dia.
4. A coleta ao vivo de 2027 registrando a hora do registro de abertura de cada votação.
5. A leitura por começo de mandato declarada antes da abertura.
6. Nenhum novo ajuste de parâmetro de árvores sobre as três rodadas.

## 12. O que não revisei

- A verdade dos horários da fonte: primeiro voto, registro do resultado e registro de abertura. Conferi a coerência entre eles.
- O programa que identifica o objeto prévio (`lab/objetos.py`) a partir dos arquivos brutos. Conferi a tabela gravada contra a auditada e contra os registros prévios.
- As 17 variáveis de H1 fora das 61 votações da amostra, menos `dep_voto_anterior_na_proposicao`, que conferi em todas.
- As previsões gravadas das regras e do campeão: usei-as como estão. Não refiz `make regras` nem o ajuste do campeão.
- H1, além da conta da seção 3 e da comparação por tipo.
- A coleta, a montagem das tabelas canônicas e a segunda fonte.
- Placar, divergência e o intervalo do erro de calibração.
- `lab/laboratorio.py`, que tem revisão própria.
- O efeito de trocar parâmetros do candidato: não é papel da revisão.

## 13. Programas

Ficaram fora do repositório, em `/tmp/claude-0/s/303690888829/scratchpad/fase3/revisao-ciclo-3/`, pasta temporária. Só `p05_veneno.py` usa código de `lab/`, porque o alvo dele é esse código.

| Programa | O que faz |
| --- | --- |
| `comum.py`, `modelo.py` | Leitura, log loss, calibração, intervalo e o reajuste do candidato |
| `p01_conta.py` | Seção 3 |
| `p02_reajuste.py` | Seção 4 |
| `p03_horarios.py`, `p15_extras.py` | Horários, sobreposições, pares do mesmo dia |
| `p04_variaveis_do_dia.py` | Recálculo das variáveis do dia em todas as linhas |
| `p05_veneno.py` | Teste de envenenamento do projeto em 61 votações reais |
| `p06_mestre.py`, `p07_decomposicao.py`, `p11_req.py` | Decomposições e estabilidade |
| `p08_regua.py`, `p12_regua2.py` | As oito réguas |
| `p09_ablacao.py` | Permutação no treino, blocos e sementes |
| `p10_acaso.py` | Intervalos por unidade e correção para 18 comparações |
| `p13_objeto.py`, `p16_abertura.py` | Objeto prévio, auditado e registro de abertura |
| `p14_por_tipo.py` | Seção 9 |
| `p17_inicio_de_mandato.py` | Começo de mandato de 2023 |
| `p19_tabelas.py` | Gera as tabelas deste relatório a partir das saídas |
