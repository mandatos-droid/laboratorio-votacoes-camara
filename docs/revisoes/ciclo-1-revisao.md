# Revisão independente do ciclo 1 de modelagem

Data: 29/12/2026. Alvo: `relatorios/ciclo-1.json` (commit `87037f0`), gerado pelo código do commit `2cfd942`.

**Veredito:** o resultado resistiu: não achei vazamento, os números se refazem e o `modelo-arvores` vence a regra 6 em H3 nas duas rodadas; mas a régua de H3 é fraca, e uma tabela de contagem com 30 grupos captura 46% e 66% do ganho anunciado.

- **Bloqueia**: o número publicado está errado ou contaminado.
- **Importante**: não muda o número, mas pode levar a uma conclusão errada ou contaminar o próximo passo.
- **Menor**: impacto pequeno, caso que não ocorre na base, ou lacuna de teste.

Só li o desenvolvimento (2019–2024). Nada de 2025–2026 foi aberto.

## 1. Achados

Nenhum bloqueia. Quatro são importantes e seis são menores.

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | Importante | `docs/protocolo.md`, seção 6; `relatorios/ciclo-1.json` | **A régua de H3 é fraca, e a redução de 31% e 35% mede em parte essa fraqueza.** A regra 6 não olha a orientação das outras bancadas. Uma tabela que cruza a orientação do partido com a afinidade em dez faixas chega a 0,2270 e 0,2870. Contra ela, a redução do modelo cai para 19% e 16% | Seção 5; `regras_p.py` | Publicar o ganho junto dessa comparação, marcada como posterior ao ciclo. Decidir com o responsável se ela vira régua antes da prova, como foi feito com a regra 7 |
| 2 | Importante | `docs/protocolo.md`, seção 3 | **O ganho de H3 depende de saber, no primeiro voto, o que todas as bancadas orientaram, e a fonte não diz a que horas isso aconteceu.** Com a orientação só do próprio partido, sobram 46% e 38% do ganho. Não achei sinal de orientação escrita depois do voto, mas a base não permite excluir | Seção 6; `ablacao.py`, `orient.py` | Dizer isso ao lado do número. A captura diária não resolve: é preciso registrar a hora de cada orientação durante a sessão |
| 3 | Importante | `lab/contrato_dos_modelos.py:87`; `docs/ciclos/ciclo-1.md` | **A definição de `afinidade` mudou depois do registro do ciclo.** O registro é de 14h33 (`1c04e9d`). Às 15h37 (`011cb06`) ela passou a contar só o mandato em curso. Foi antes da medida gravada (15h39 em diante) e está na D-070, mas a variável pesa no resultado de H3, e a mudança favoreceu o modelo: sem ela, a rodada 2 daria 0,2533 em vez de 0,2417. A rodada 1 não muda. O veredito seria o mesmo | `git diff 1c04e9d 011cb06 -- lab/contrato_dos_modelos.py`; `afin_all.py` | Declarar como desvio, com o efeito medido. No ciclo 2, registrar o ciclo só depois de o contrato estar implementado |
| 4 | Importante | `lab/modelos.py:28-33`; `lab/variaveis.py:510-520` | **Em H1 e H2 o `modelo-arvores` decora votações.** Em H1 a perda é 0,56 e 0,59 no próprio treino e 0,77 e 0,75 no teste. Não é defeito de código: são centenas de milhares de votos, mas só 714 e 1.977 votações. Ver seção 7 | `sanidade.py` | Não usar as probabilidades dele em H1. Em H2, não apresentar como ganho |
| 5 | Menor | `testes/test_ciclo.py:117` | **Nenhum teste acusa o desfecho invertido no ajuste das árvores.** Trocar `== "Sim"` por `!= "Sim"` em `ciclo.py:189` passa em toda a suíte dos três arquivos. O número atual está certo, porque refiz o ajuste, mas o mesmo código vai rodar na prova | Seção 9 | Um teste em que uma variável determina o voto e a previsão tem de ir para o lado certo |
| 6 | Menor | `testes/test_variaveis.py:326` | **`peso_sim` não é testado quando há partido sem direção.** Contar "tudo que não é Não" passa. O teste só confere `peso_nao` | Seção 9 | Conferir `peso_sim` nos mesmos casos |
| 7 | Menor | `lab/ciclo.py:225` | Desligar a conferência de que as previsões das regras são das votações de teste não é acusado por nenhum teste | Seção 9 | Um teste |
| 8 | Menor | `lab/ciclo.py:79`, `275` | **O relatório não identifica o arquivo de variáveis que usou.** O commit é conferido, mas os Parquet foram gravados entre 15h28 e 15h32, antes dos commits do código. Na amostra de 24 votações eles são iguais ao que o código atual produz | `veneno.py`; datas dos arquivos | Gravar o SHA-256 de cada arquivo de variáveis |
| 9 | Menor | `lab/canonico.py` (tipo da proposição) | **A suspeita do achado 4 da revisão das regras passa para o modelo.** O tipo pode carregar um pouco do desfecho nos pedidos de urgência, e agora entra em três variáveis (`tipo_proposicao`, `dep_taxa_sim_no_tipo` e `part_taxa_sim_no_tipo`). Não vi decisão que a feche. Não explica o ganho de H3 | `docs/revisoes/regras-revisao-1.md` | Fechar antes de alegar ganho em H1 ou H2 |
| 10 | Menor | `relatorios/ciclo-1.json` | **O `modelo-regras` "vence sem relevância" em H1 e em H3 só na rodada 1.** As reduções são 0,9% e 1,3%. Pelo registro isso não é ganho, e o relatório trata certo | Vereditos do relatório | Não citar isolado |

## 2. Conferência independente dos números

Contas minhas a partir dos Parquet, com o voto lido de novo de `votos.parquet`. Os intervalos usam outro sorteio de dias (5.000 reamostragens).

| Rodada e horizonte | Método | Log loss | Brier | Acurácia | Diferença para a referência | Intervalo meu | Intervalo do relatório |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1, H1 | regra 3 (referência) | 0,677792 | 0,242536 | 0,561891 | | | |
| | `modelo-regras` | 0,671395 | 0,239655 | 0,562862 | −0,0064 | [−0,0123; −0,0006] | [−0,0120; −0,0005] |
| | `modelo-arvores` | 0,773369 | 0,279521 | 0,541818 | +0,0956 | [0,0746; 0,1173] | [0,0748; 0,1163] |
| 1, H2 | regra 7 (referência) | 0,665831 | 0,222951 | 0,650184 | | | |
| | `modelo-regras` | 0,662219 | 0,227277 | 0,652078 | −0,0036 | [−0,0117; 0,0045] | [−0,0115; 0,0045] |
| | `modelo-arvores` | 0,667297 | 0,226399 | 0,655219 | +0,0015 | [−0,0277; 0,0334] | [−0,0268; 0,0328] |
| 1, H3 | regra 6 (referência) | 0,264349 | 0,070860 | 0,916639 | | | |
| | `modelo-regras` | 0,260811 | 0,070370 | 0,917325 | −0,0035 | [−0,0056; −0,0017] | [−0,0055; −0,0016] |
| | `modelo-arvores` | 0,183405 | 0,050235 | 0,937040 | −0,0809 | [−0,0879; −0,0742] | [−0,0882; −0,0742] |
| 2, H1 | regra 3 (referência) | 0,662560 | 0,235530 | 0,576444 | | | |
| | `modelo-regras` | 0,670375 | 0,238617 | 0,603364 | +0,0078 | [−0,0043; 0,0195] | [−0,0038; 0,0189] |
| | `modelo-arvores` | 0,747343 | 0,260520 | 0,574237 | +0,0848 | [0,0509; 0,1251] | [0,0508; 0,1238] |
| 2, H2 | regra 7 (referência) | 0,656529 | 0,231526 | 0,625818 | | | |
| | `modelo-regras` | 0,635584 | 0,222418 | 0,632637 | −0,0209 | [−0,0454; 0,0011] | [−0,0461; 0,0011] |
| | `modelo-arvores` | 0,638781 | 0,224023 | 0,632086 | −0,0177 | [−0,0395; 0,0033] | [−0,0403; 0,0034] |
| 2, H3 | regra 6 (referência) | 0,373459 | 0,108675 | 0,866986 | | | |
| | `modelo-regras` | 0,372401 | 0,108101 | 0,868247 | −0,0011 | [−0,0044; 0,0024] | [−0,0043; 0,0022] |
| | `modelo-arvores` | 0,241696 | 0,069530 | 0,909574 | −0,1318 | [−0,1451; −0,1173] | [−0,1448; −0,1175] |

- **As medidas dos modelos e o log loss das referências são iguais ao relatório** até a 6ª casa. O limite de intervalo que mais mudou foi 0,0013, e nenhum veredito muda.
- **Acurácia da regra 7 em H2:** o relatório dá 0,650309 e 0,625893, e eu, 0,650184 e 0,625818. A diferença é de cerca de 0,0001: o projeto conta a probabilidade de exatamente 50% como Sim, e eu, como Não. Não afeta o veredito.
- **Reajuste do `modelo-arvores` na rodada 2, H3**, com montagem de treino, codificação e chamada minhas (mesma biblioteca e semente): 775.539 votos de treino, e **diferença zero nas 226.871 probabilidades**.
- **`modelo-regras`:** aplicando os coeficientes do relatório às regras gravadas, a maior diferença é 5 × 10⁻⁷. Não refiz o ajuste dos coeficientes.
- **Recortes:** o log loss de 464 recortes dos dois modelos confere (maior diferença 5 × 10⁻⁷).
- **Não refiz:** placar, divergência, votações disputadas e o intervalo do erro de calibração.

## 3. O ajuste usa só o treino? O que rodou é o que foi registrado?

**Só o treino.** O reajuste acima usa apenas anos anteriores ao teste, inclusive nas categorias, e reproduz as probabilidades. A referência é a regra de menor log loss **no teste**, como manda o protocolo; isso favorece a regra, não o modelo.

**O dia do meio está como a D-070 diz.** Minha conta dá 17/02/2020 (126 dias, 380 votações depois) e 04/05/2021 (304 dias, 1.114 depois), iguais às do relatório.

| Item | Registrado | Rodado | Desvio? |
| --- | --- | --- | --- |
| Candidatos e parâmetros | Seção "Candidatos" | Os mesmos | Não |
| Ajuste único, sem reajuste no teste | Sim | Sim | Não |
| `afinidade` | Contrato sem limite de mandato e sem fórmula do denominador | Só o mandato em curso; dividida pela soma dos pesos em módulo | **Sim, posterior ao registro** (achado 3) |
| `dep_participacao` | Sem dizer do que é o mínimo de 20 | Mínimo de 20 votações | Esclarecimento posterior ao registro |
| Dia do meio, "nas duas rodadas", categorias não vistas, padrões da biblioteca | Não dito | D-070 | Leituras, todas razoáveis |

**Alguma decisão da D-070 podia favorecer o resultado?** Só a da `afinidade`, que melhora a rodada 2 em 0,012. O motivo é defensável, porque o Governo muda de dono em 2023, e a data dos arquivos é coerente com "antes de medir". Que ninguém tenha medido por fora não tem como ser provado pelo repositório. Exigir o mesmo candidato nas duas rodadas é a leitura mais dura.

## 4. Decomposição do ganho em H3

Ganho é o log loss da regra 6 menos o do `modelo-arvores`: 0,0809 na rodada 1 e 0,1318 na rodada 2.

**(a) O partido orientou Sim ou Não?**

| Grupo | Rodada | % dos votos | Regra 6 | Modelo | Ganho por voto | % do ganho |
| --- | --- | --- | --- | --- | --- | --- |
| Orientou Sim ou Não | 1 | 92,8 | 0,2334 | 0,1653 | 0,0681 | **78,1** |
| Orientou Sim ou Não | 2 | 87,9 | 0,3252 | 0,2053 | 0,1199 | **80,0** |
| Sem direção | 1 | 7,2 | 0,6645 | 0,4171 | 0,2474 | **21,9** |
| Sem direção | 2 | 12,1 | 0,7244 | 0,5062 | 0,2182 | **20,0** |
| … nenhuma orientação | 1 / 2 | 5,8 / 3,7 | 0,637 / 0,543 | 0,366 / 0,350 | 0,270 / 0,193 | 19,4 / 5,4 |
| … Liberado | 1 / 2 | 1,0 / 7,8 | 0,722 / 0,799 | 0,712 / 0,590 | 0,010 / 0,209 | 0,1 / 12,3 |
| … Obstrução | 1 / 2 | 0,3 / 0,7 | 0,959 / 0,859 | 0,396 / 0,389 | 0,562 / 0,470 | 2,4 / 2,4 |

- **Os votos sem direção do partido respondem por 22% e 20% do ganho** (intervalos de 19% a 25% e de 14% a 27%). O ganho não vem só de preencher o vazio da regra 6.
- **Com orientação do partido o modelo ainda ganha:** 0,068 [0,061; 0,075] e 0,120 [0,104; 0,134], reduções de 29% e 37%.

**(b) Origem da orientação**

| Origem | % dos votos, R1 | % do ganho, R1 | % dos votos, R2 | % do ganho, R2 | Ganho por voto, R2 |
| --- | --- | --- | --- | --- | --- |
| Partido | 94,0 | 80,4 | 19,3 | 16,8 | 0,115 |
| Federação | 0 | 0 | 19,5 | 4,0 | 0,027 |
| Bloco | 0,2 | 0,2 | 57,5 | **73,9** | 0,169 |
| Nenhuma | 5,8 | 19,4 | 3,7 | 5,4 | 0,193 |

Na rodada 2, três quartos do ganho vêm de partidos representados só pelo bloco. Nos blocos definidos por documento, a maioria do partido vota contra a orientação em 6,5% dos casos (partidos com 5 votos ou mais); com linha própria, em 0,9%.

**(c) Ano**

| Ano | Regra 6 | Modelo | Ganho por voto |
| --- | --- | --- | --- |
| 2021 | 0,273 | 0,184 | 0,089 |
| 2022 | 0,251 | 0,182 | 0,068 |
| 2023 | 0,375 | 0,246 | 0,129 |
| 2024 | 0,372 | 0,237 | 0,135 |

**(d) Partido.** O modelo ganha em todas as siglas nas duas rodadas.

| Rodada | Maiores partes do ganho | Onde quase não há ganho por voto |
| --- | --- | --- |
| 1 | PSB 17,3% (5,7% dos votos), PDT 9,3%, PSDB 9,0%, PSD 7,1%, AVANTE 6,6% | PSL 0,027; PT 0,032; PP 0,033 |
| 2 | UNIÃO 21,6% (11,4% dos votos), PL 16,8%, PP 11,6%, MDB 9,9%, REPUBLICANOS 8,4% | PV 0,016; PCdoB 0,025; PT 0,029 |

**(e) Votou com ou contra a orientação.** *Recorte descritivo: é definido pelo próprio desfecho. Não mede acerto e não pode ser usado para prever.*

| Grupo | % dos votos, R1 / R2 | Regra 6, R1 / R2 | Modelo, R1 / R2 | % do ganho, R1 / R2 |
| --- | --- | --- | --- | --- |
| Com a orientação | 87,1 / 79,5 | 0,056 / 0,060 | 0,045 / 0,056 | 12,2 / 2,9 |
| Contra a orientação | 5,8 / 8,4 | 2,919 / 2,830 | 1,992 / 1,620 | 65,9 / 77,1 |

Entre os votos com orientação, o modelo aposta contra ela em 2,1% e 4,0% dos casos e acerta 72% e 81% dessas apostas. Assim encontra 24% e 34% das divergências. A acurácia nesse grupo vai de 93,8% para 94,7% e de 90,4% para 92,9%.

## 5. Uma regra simples chega perto?

**Análise posterior ao ciclo. Não é régua do protocolo.** Escrevi as duas definições em arquivo antes de medi-las, mas já tinha visto a decomposição do modelo por conjunto de variáveis (seção 6). Não medi outras. As duas contam o treino da rodada com (Sim + 1) / (Sim + Não + 2).

- **P1:** a regra 6; quando o partido não orienta, vale a orientação da bancada com que o deputado mais concordou no mandato (mínimo de 20 votos em comum).
- **P2:** cada grupo é a orientação do partido (Sim, Não, sem direção) cruzada com dez faixas da afinidade do deputado com as bancadas que orientaram. São 30 grupos.

| Método | R1, geral | R1, com direção | R1, sem direção | R2, geral | R2, com direção | R2, sem direção |
| --- | --- | --- | --- | --- | --- | --- |
| Regra 6 | 0,2643 | 0,2334 | 0,6645 | 0,3735 | 0,3252 | 0,7244 |
| P1 | 0,2517 | 0,2334 | 0,4878 | 0,3561 | 0,3252 | 0,5805 |
| P2 | 0,2270 | 0,2085 | 0,4652 | 0,2870 | 0,2437 | 0,6016 |
| `modelo-arvores` | 0,1834 | 0,1653 | 0,4171 | 0,2417 | 0,2053 | 0,5062 |

- **Seguir a bancada mais próxima (P1) não chega perto:** captura 16% e 13% do ganho.
- **A tabela P2 captura 46% e 66%.** O modelo ainda a vence: −0,044 [−0,049; −0,038] e −0,045 [−0,052; −0,039].
- **Leitura:** boa parte do ganho vem de a regra 6 ignorar as outras bancadas. O resto, de 16% a 19% de redução, é o que as árvores acrescentam a uma conta simples com a mesma informação.

## 6. Quanto o resultado de H3 depende da orientação

Reajustei o modelo com partes das variáveis, só para diagnóstico.

| Variáveis | Rodada 1 | Rodada 2 |
| --- | --- | --- |
| Todas | 0,1834 | 0,2417 |
| Todas, menos `afinidade` | 0,1890 | 0,2618 |
| H2 e só a orientação do próprio partido | 0,2270 | 0,3229 |
| H2 e as de várias bancadas, sem a do próprio partido | 0,2309 | 0,2794 |
| H2, sem orientação nenhuma (do relatório) | 0,6673 | 0,6388 |

**A linha de orientação pode refletir o desfecho?** Não achei indício, e não posso excluir.

- **A favor de ser anterior ao voto:** quem vota no primeiro minuto segue a orientação em 95% dos casos, e quem vota depois de 5 minutos, em 91%. Se a orientação fosse escrita para acompanhar o resultado, não se esperaria esse padrão. Mas quem vota cedo pode ser só o mais fiel.
- **Não foi ajustada para casar com a bancada:** 6,2% e 9,6% dos votos divergem dela.
- **Correções pela segunda fonte:** o critério compara a orientação com a de outra votação do dia e não olha o voto. São 38 votações de teste na rodada 1 e 3 na rodada 2 com voto ou orientação da segunda fonte; sem elas o ganho é 0,0802 e 0,1319, praticamente o mesmo.
- **O que fica em aberto:** as duas fontes saem do mesmo registro e nenhuma traz a hora. O corte de H3 é o primeiro voto, e parte das orientações pode ter sido dada com a votação já aberta.

## 7. Por que o `modelo-arvores` é pior que o acaso em H1

**É excesso de confiança por ter poucas votações para aprender, e não defeito de implementação.** O sentido de Sim muda a cada votação, e em H1 quase nada diz para que lado.

| Medida em H1 | Rodada 1 | Rodada 2 |
| --- | --- | --- |
| No próprio treino | 0,561 | 0,588 |
| Dentro do treino, em votações deixadas de fora | 0,748 | 0,686 |
| Dentro do treino, em proposições deixadas de fora | 0,776 | 0,710 |
| No teste | 0,773 | 0,747 |
| Só com seis variáveis sem direção, no teste | 0,835 | 0,708 |
| No teste, com o logito encolhido pelo melhor fator (0,25 e 0,30) | 0,683 | 0,673 |

- **A troca de período não é a causa principal na rodada 1:** no mesmo período, em proposições novas, a perda já é 0,776. Na rodada 2, a passagem para 2023–2024 soma cerca de 0,04.
- **O mecanismo:** todos os deputados da votação compartilham o tipo, a origem e o ano, e variáveis como `dep_votos`, `part_deputados` e `part_coesao` funcionam como relógio. O mínimo de 50 linhas por folha é menor que uma votação, que tem cerca de 400 votos. A árvore reconhece a votação e guarda o resultado dela.
- **Há pouco sinal, e ele é exagerado:** a correlação entre a média prevista e a observada por votação é 0,21 e 0,23. O fator da última linha foi escolhido olhando o teste. Serve só de diagnóstico.
- **Em H2 o mecanismo é o mesmo:** 0,254 e 0,361 no treino, 0,667 e 0,639 no teste. A correlação sobe para 0,40 e 0,43.

**Implicação:** as probabilidades do `modelo-arvores` em H1 não devem ser usadas nem mostradas como previsão. Em H2 ele empata com a regra 7. Em nenhum dos dois horizontes este ciclo mostra previsão melhor que as regras.

## 8. O que tentei e não quebrou

- **Vazamento, na base real.** Em 24 votações de 2021 a 2024, nos três horizontes, adulterei com `lab.vazamento` tudo que é público do corte em diante, inclusive os votos da própria votação. Seis delas abriram com outra do mesmo dia ainda em curso. **72 de 72 comparações iguais**, e também iguais aos Parquet gravados pela versão incremental. O controle, que lê 3 horas além do corte, mudou nas 24.
- **Datas adiantadas:** nenhuma na base real.
- **Estado incremental.** Refiz `afinidade` com código próprio, liberando cada votação só depois do encerramento: igual nas 1.306.568 linhas de H3 (maior diferença 8 × 10⁻¹⁶). É a variável que mais usa o estado acumulado.
- **`dep_voto_anterior_na_proposicao` e variáveis do dia:** usam só votações encerradas antes do corte e passaram no teste acima.
- **Sanidade:** só com variáveis sem direção, o modelo dá 0,835 e 0,708 em H1 e 0,831 e 0,757 em H2, sempre acima de 0,693.
- **Intervalo por dia estreito demais.** Reamostrando meses, proposições ou deputados, o ganho de H3 segue longe de zero: o pior limite é −0,069 na rodada 1 e −0,112 na rodada 2.
- **Ganho concentrado:** em H3 o modelo é melhor em todos os meses, em 95% e 90% das proposições e em 97% e 91% dos deputados.

## 9. Regras desligadas em cópia

Fiz 32 mutações: **29 acusadas e 3 passaram.** Rodei `test_ciclo.py`, `test_modelos.py` e `test_variaveis.py`. Nas últimas 22, só os do módulo alterado. Os 6 testes que dependem da base real ficaram de fora nas cópias.

| Passou | Situação |
| --- | --- |
| Desfecho invertido no ajuste das árvores | Sem proteção (achado 5) |
| `peso_sim` conta quem não tem direção | Sem proteção (achado 6) |
| Não conferir se as previsões das regras são das votações de teste | Sem proteção (achado 7) |

**Acusadas, entre outras:** teste dentro do treino, dia do meio deslocado, pior regra como referência, ganho com uma rodada só, parâmetros e semente trocados, categoria tratada como número, a própria votação no estado acumulado, estado fora de ordem, afinidade atravessando mandato e última votação do dia pela abertura.

## 10. O que o resultado permite e não permite dizer

**Permite:**

- Conhecida a orientação de todas as bancadas, um modelo prevê o voto melhor que seguir a orientação do partido, nas duas rodadas, inclusive quando o partido orientou.
- O ganho é maior em 2023–2024, quando a orientação vem sobretudo de blocos.
- Combinar as sete regras em uma regressão não basta.

**Não permite:**

- **Dizer que se prevê o voto melhor que regras simples antes da votação.** Em H1 e H2 não houve ganho.
- **Apresentar 31% e 35% como mérito do modelo.** Contra uma tabela simples com a mesma informação, são 19% e 16%.
- **Dizer que H3 é previsão feita antes do voto.** A hora da orientação é desconhecida.
- **Dizer que o modelo antecipa a dissidência.** Ele encontra de um quarto a um terço das divergências.
- **Falar de quem faltou ou obstruiu.** A medida só cobre quem votou Sim ou Não.
- **Projetar o tamanho do ganho para 2025–2026.** Ele variou de 0,081 a 0,132 entre as rodadas.

## 11. Como reproduzir

Os programas ficaram fora do repositório, em `/tmp/claude-0/s/303690888829/scratchpad/revisao6/`, pasta temporária: `num.py` e `extra.py` (conferência, recortes, outras reamostragens), `reajuste.py`, `coef.py` e `corte.py` (reajuste, coeficientes, dia do meio), `decomp.py` (seção 4), `regras_p.py` e `DECLARACAO.txt` (seção 5), `ablacao.py`, `orient.py` e `afin_all.py` (seção 6 e achado 3), `sanidade.py` (seção 7), `veneno.py` (seção 8), `mut.py` e `mut2.py` (seção 9). Só `veneno.py` e as mutações usam o código de `lab/` como alvo; `regras_p.py` e `afin_all.py` usam dele apenas a normalização de siglas.
