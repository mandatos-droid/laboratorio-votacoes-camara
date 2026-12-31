# Revisão independente do ciclo 4 do laboratório: o ganho de participação em H2 e H3

Data: 31/12/2026. Alvo: `relatorios/ciclo-4.json` no commit `a0a4007` (medido no `8053799`, que é também o commit do registro), candidatos `arvores` e `arvores-rasas`, alvo de participação, horizontes H2 e H3.

**O que foi revisto e como.** A conta, os candidatos, o vazamento, a ressalva 2 do registro, a régua, a origem do ganho, o acaso, a relação entre H2 e H3, a calibração e o que o resultado permite dizer. Usei código meu, em pasta à parte, sobre as tabelas, as variáveis e as previsões gravadas. Reajustei as duas árvores com o scikit-learn direto, nas três rodadas e nos três horizontes. Refiz quem está em exercício e as variáveis que contam registro em todas as linhas. Rodei o teste de envenenamento do projeto em 30 votações reais de H3. Montei sete réguas simples, escritas antes de medir qualquer uma, e duas depois. Retirei blocos de variáveis e reajustei. Li o registro do ciclo, o resultado em JSON e a D-099, que traz o resultado e os motivos para desconfiar. Não li a saída da execução nem análise de quem construiu ou rodou o ciclo. Nada de 2027 em diante foi lido. Não corrigi nada.

**Veredito.**

- **H2: o ganho se sustenta com ressalvas.** A conta está certa, os candidatos são os registrados e não achei vazamento. Mas a régua é fraca. Contra as réguas que escrevi antes de medir, sobra de 24% a 39% do ganho das árvores rasas, sem relevância, e as árvores do ciclo 1 deixam de vencer na rodada 1. Contra uma tabela de 144 grupos montada depois, não sobra nada em nenhuma rodada.
- **H3: o ganho se sustenta com ressalvas.** As mesmas de H2, e mais duas: é o ganho de H2 repetido (na rodada 3 a orientação piora as árvores), e na rodada 3 as árvores de H3 erram a soma por votação em 18 deputados, para baixo.

O resultado não sustenta um campeão de árvores para a participação. Sustenta uma regra nova, com a taxa do dia.

- **Derruba o ganho**: o número está errado ou contaminado, ou o candidato não é o registrado.
- **Importante**: não muda o número, mas muda a leitura ou o que se deve exigir antes do próximo passo.
- **Menor**: efeito pequeno, caso raro ou lacuna.

Em todo o relatório, "do registro" é o que foi escrito antes da medida. "Meu" ou "da revisão" é o que montei depois de ver o resultado do ciclo. "Régua da lista" é uma das sete que escrevi antes de medir qualquer uma delas (`reguas-antes-de-medir.md`). "Régua posterior" é uma das duas que montei depois de ver a decomposição. Diferença negativa favorece o candidato. "Sobra do ganho" é a diferença do candidato para a régua dividida pela diferença dele para a referência do ciclo. Dizer "todos registram com a taxa do treino" (P1) dá 0,533, 0,534 e 0,522.

## 1. Resumo por gravidade

Nenhum achado derruba o ganho. Seis são importantes e cinco são menores.

| Nº | Gravidade | Achado | O que muda |
| --- | --- | --- | --- |
| 1 | Importante | A régua é fraca: as regras P não usam a taxa do dia. Contra as réguas da lista, as árvores rasas ainda vencem nas três rodadas, sem relevância: sobra de 24% a 39% do ganho em H2 e de 33% a 46% em H3. As árvores do ciclo 1 não vencem na rodada 1 de H2 | O ganho declarado é quase todo a distância entre a régua do registro e uma régua simples. "Dois candidatos vencem" vira "um vence, por pouco" |
| 2 | Importante | Contra uma tabela posterior de 144 grupos (taxa do dia, última do dia, número de votações encerradas e histórico em exercício), nenhuma árvore vence em H2, em nenhuma rodada. Em H3, a versão com a orientação tira a rodada 3. Seis variáveis dão de 85% a 100% do ganho | Com essa régua no protocolo não há ganho do ciclo. O que o ciclo achou é um sinal, não um modelo |
| 3 | Importante | Na primeira votação do dia não há ganho. Em H2, rodada 1, as árvores são piores que a régua ali | O ganho só existe depois que alguma votação do dia encerrou. São de 14% a 22% das linhas sem ganho, como em H1 |
| 4 | Importante | H3 é o ganho de H2. O que a orientação acrescenta às árvores está na obstrução (rodadas 1 e 2). Na rodada 3 as árvores de H3 são piores que as de H2 fora da obstrução | Não há um ganho de H3 separado. O de H3 herda a suposição sobre a hora da obstrução e piora quando a fonte vem sem orientação |
| 5 | Importante | A soma das probabilidades por votação é mais enviesada nas árvores que na régua nos seis casos, e chega a −18 deputados em H3, rodada 3. Em H2 o erro absoluto da soma não melhora | O ganho é em quem registra, não em quantos registram. Para o placar, que soma, as árvores não são melhores que a regra |
| 6 | Importante | Ressalva 2: o ganho não vem dela (2% a 12% do ganho, em 6% a 11% das linhas). Mas as árvores não corrigem o histórico: nas linhas atingidas perdem para a régua mais dura da lista, que usa o histórico em exercício | A suspeita do registro não se confirma. O defeito da variável continua lá, e conserta-se com uma conta simples |
| 7 | Menor | Contra a régua mais dura da lista a evidência é fraca em H2, rodadas 1 e 2, e em H3, rodada 3: com a correção para 27 comparações, ou sem os 5 melhores dias, o intervalo encosta no zero ou passa dele | Contra a referência do ciclo o acaso está afastado. Contra a régua dura, são firmes a rodada 3 de H2 e as rodadas 1 e 2 de H3 |
| 8 | Menor | 1.081 linhas deixam de existir no dia em que o deputado sai do exercício (0,07% das linhas), 153 delas por evento com hora de meia-noite. A hora real de publicação dos eventos não é conhecida | Sem efeito medido. Fica o limite do modo reconstruído |
| 9 | Menor | Em H3, rodada 3, a referência é a P3, uma regra de H2: a P5 perde para ela. A régua de H3 não ganha nada da orientação em 2025–2026 | O "ganho de H3" na rodada 3 é medido contra uma regra de H2 |
| 10 | Menor | As variáveis `peso_sim` e `peso_nao` mudam de distribuição em 2025 (a soma cai de 0,81–0,92 para 0,34). Em H3, rodada 3, tirá-las melhora as árvores, e tirar as oito variáveis de H3 não piora | Explica a calibração ruim da rodada 3. Não é vazamento |
| 11 | Menor | A D-099 trata os dois candidatos como iguais. As árvores do ciclo 1 são mais frágeis: na rodada 1 de H2 não vencem quatro das cinco réguas da lista, e perdem para a régua posterior com intervalo todo acima de zero | Se algum candidato for citado, que seja só o raso |

## 2. Achados

### 1. A régua é fraca: falta a taxa do dia (importante)

**O que encontrei.** As regras P usam o histórico do deputado, o que ele fez na última votação encerrada do dia e a orientação do partido. Não usam em quantas das votações encerradas do dia ele registrou. Escrevi sete réguas antes de medir qualquer uma (seção 7). Cada uma foi medida uma vez.

- A régua A é a P3 com mais um sinal, a taxa do dia em quatro valores. São 36 grupos. Sozinha, ela baixa o log loss da P3 em 3,3%, 4,4% e 2,4%.
- A régua mais dura da lista, em H2, é a E na rodada 1 e a D nas rodadas 2 e 3 (C com o alinhamento do partido ou com o objeto). Contra ela as árvores rasas reduzem o log loss em 1,26%, 1,62% e 2,24%. O intervalo exclui zero nas três. É "vence sem relevância" nas três. Sobra 26%, 24% e 39% do ganho.
- Contra uma régua só nas três rodadas, as árvores rasas vencem todas, sempre sem relevância: contra a C (36 grupos), 1,29%, 1,68% e 2,41%.
- As árvores do ciclo 1 não vencem na rodada 1 de H2 contra a A, a C, a D nem a E. Contra a E: −0,0007, intervalo [−0,0044; +0,0033].
- Em H3, a mais dura da lista é a F3 nas rodadas 1 e 2 e a D, que é de H2, na rodada 3. As árvores rasas reduzem 2,86%, 3,28% e 1,71%. Sobra 46%, 41% e 33%.

**Evidência.** `p05_reguas.py`; tabelas da seção 7. As réguas estão em `reguas-antes-de-medir.md`, gravado antes de `p05_reguas.py` rodar.

**O que muda.** Pelo critério do protocolo, com a referência do registro, o ganho continua de pé. Mas de 61% a 76% do ganho de H2 é a distância entre a P3 e uma tabela de 216 grupos, feita com os sinais do dia, que o candidato também recebe, e com o histórico em exercício. A relevância some: nenhuma rodada passa de 5% em H2. A frase "os dois candidatos vencem" deixa de valer para as árvores do ciclo 1.

**Limite desta evidência.** Escolher a melhor de cinco a sete réguas no próprio teste favorece a régua, como o protocolo faz com as regras. As réguas B a F3 usam o histórico em exercício, que não é variável do contrato: o candidato não o recebe. A régua A só usa variáveis do contrato, e contra ela sobra 31%, 32% e 56% do ganho de H2. As réguas D, E e F3 têm grupos de uma linha só no treino; a soma de 1 e 1 segura a probabilidade, e é o molde das regras. A régua B, que só troca o histórico, quase não muda nada (achado 6).

**Sugiro.** Definir no protocolo uma regra P6, de H2, com a taxa do dia, e reler o ciclo contra ela em um ciclo novo, antes de qualquer candidato virar campeão. Ver o achado 2 para o desenho.

### 2. Uma tabela de 144 grupos empata com as árvores em H2 (importante)

**O que encontrei.** A decomposição (seção 6) mostrou onde está o que sobra contra as réguas da lista: nas linhas de quem não registrou em nenhuma votação encerrada do dia e, nas rodadas 1 e 2, sobretudo nos dias com quatro ou mais votações já encerradas. As réguas da lista não separam "faltou a 1 de 1" de "faltou a 8 de 8". Montei então duas réguas, **depois** de ver isso:

- **G (H2):** a régua C com o número de votações encerradas no dia em quatro faixas (1; 2 a 3; 4 a 7; 8 ou mais). São 144 grupos possíveis, 118 a 120 no treino.
- **G3 (H3):** a G cruzada com a orientação do partido. São 455 a 472 grupos no treino.

| Horizonte | Rodada | Régua posterior | Árvores rasas | Diferença | Intervalo | Veredito |
| --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | 0,4134 (G) | 0,4153 | +0,0019 | [−0,0005; +0,0045] | não vence |
| H2 | 2 | 0,3859 (G) | 0,3865 | +0,0006 | [−0,0028; +0,0040] | não vence |
| H2 | 3 | 0,3936 (G) | 0,3923 | −0,0013 | [−0,0034; +0,0010] | não vence |
| H3 | 1 | 0,4083 (G3) | 0,4041 | −0,0043 | [−0,0068; −0,0019] | vence sem relevância (1,04%) |
| H3 | 2 | 0,3777 (G3) | 0,3710 | −0,0067 | [−0,0098; −0,0037] | vence sem relevância (1,77%) |
| H3 | 3 | 0,3932 (G3) | 0,3945 | +0,0013 | [−0,0009; +0,0034] | não vence |

- A G sozinha baixa o log loss da P3 em 5,1%, 6,6% e 5,2%. É o tamanho do ganho declarado.
- As árvores do ciclo 1 perdem para a G na rodada 1 de H2: +0,0065, intervalo [+0,0033; +0,0098].
- Em H3, rodada 3, a própria G, que é de H2, já empata com as árvores de H3: 0,3936 contra 0,3945.
- A retirada de blocos diz o mesmo por outro caminho (`p07_retiradas.py`, seção 6). As árvores rasas só com seis variáveis (`dep_participacao`, `dep_votos`, `dep_dia_votos`, `dep_ultimo_voto_no_dia`, `dia_votacoes_encerradas`, `ordem_no_dia`) ficam com 94%, 100% e 85% do ganho de H2. Sem o partido, o ganho não muda. Sem as variáveis do dia do deputado, as árvores perdem para a P3 nas três rodadas.

**Evidência.** `p09_regua_posterior.py`; `p07_retiradas.py`.

**O que muda.** Com a G no protocolo, não haveria ganho do ciclo em H2: nenhuma rodada. Em H3 também não: a rodada 3 cai. O que o ciclo achou é que o número de votações do dia em que o deputado já registrou prevê a seguinte. Isso cabe em uma tabela. As árvores não acrescentam nada medido a ela em H2.

**Limite desta evidência.** A G e a G3 foram desenhadas olhando onde o candidato ganha no teste. Isso as favorece. Medi cada uma uma vez e não mexi em faixa nenhuma. As faixas do número de votações são as que eu já tinha usado na decomposição. Mesmo assim, é evidência mais fraca que a das réguas da lista. Uma regra de protocolo tem de ser escrita de novo, sem olhar estes números, e medida em um ciclo próprio.

**Sugiro.** Tratar o resultado do ciclo 4 como a descoberta de um sinal para a régua. Escrever a P6 (H2) e a P7 (H3) no protocolo: taxa do dia, última do dia, número de votações encerradas e histórico em exercício; em H3, mais a orientação. Não declarar campeão de participação antes disso.

### 3. Na primeira votação do dia não há ganho (importante)

**O que encontrei.** Diferença das árvores rasas para a referência do ciclo, só nas linhas da primeira votação do dia (nenhuma encerrada antes):

| Horizonte | Rodada | Parcela das linhas | Referência | Árvores rasas | Diferença | Intervalo |
| --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | 14,5% | 0,5373 | 0,5475 | +0,0102 | [+0,0037; +0,0176] |
| H2 | 2 | 21,7% | 0,5299 | 0,5330 | +0,0031 | [−0,0046; +0,0112] |
| H2 | 3 | 22,4% | 0,5015 | 0,4985 | −0,0029 | [−0,0073; +0,0013] |
| H3 | 1 | 14,5% | 0,5312 | 0,5314 | +0,0001 | [−0,0062; +0,0077] |
| H3 | 2 | 21,7% | 0,5225 | 0,5081 | −0,0145 | [−0,0183; −0,0105] |
| H3 | 3 | 22,4% | 0,5015 | 0,4974 | −0,0041 | [−0,0113; +0,0028] |

- Em H2, rodada 1, as árvores rasas são piores que a régua nessas linhas, com intervalo todo acima de zero. As do ciclo 1 também: +0,0192, [+0,0102; +0,0298].
- O único caso com ganho é H3, rodada 2, que tem a obstrução.
- É o mesmo que o ciclo mostrou em H1: sem sinal do próprio dia, nenhum candidato vence a P2 nas três rodadas.
- Nas demais linhas a redução contra a referência sobe para 6,2%, 9,2% e 7,3% em H2.

**Evidência.** `p06_decomposicao.py`, linhas "só a primeira do dia".

**O que muda.** O ganho de H2 e de H3 é um ganho "do meio do dia em diante". A primeira votação do dia, e o dia de uma votação só, ficam como em H1: vale o histórico. Quem usar a probabilidade para o placar tem de saber que em uma de cada cinco linhas ela não é melhor que a regra.

**Sugiro.** Publicar o resultado sempre com essa separação. No ciclo novo, registrar o recorte "primeira do dia" como descrição.

### 4. H3 é o ganho de H2 (importante)

**O que encontrei.** Comparei as árvores rasas de H3 com as de H2, nas mesmas linhas (`p08_acaso_h2h3_calibracao.py`):

| Rodada | Árvores de H2 | Árvores de H3 | Diferença | Intervalo | Parcela da diferença nas linhas de obstrução | Fora da obstrução |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,4153 | 0,4041 | −0,0112 | [−0,0150; −0,0075] | 78% | −0,0025, [−0,0044; −0,0008] |
| 2 | 0,3865 | 0,3710 | −0,0154 | [−0,0206; −0,0107] | 65% | −0,0056, [−0,0080; −0,0035] |
| 3 | 0,3923 | 0,3945 | +0,0021 | [−0,0015; +0,0054] | – | +0,0043, [+0,0017; +0,0067] |

- A régua faz o mesmo caminho: a P5 melhora a P3 em 0,0057 e 0,0117 nas rodadas 1 e 2, e piora 0,0008 na 3. Por isso o ganho "do mesmo tamanho" nos dois horizontes: a orientação ajuda a régua e as árvores quase na mesma medida.
- As árvores de H3 reajustadas sem as oito variáveis de H3 são as de H2: as previsões saem iguais bit a bit às gravadas de H2. Elas ficam com 57%, 49% e 110% do ganho de H3 contra a referência de H3.
- Sem as linhas em que o partido orienta Obstrução, o ganho de H3 continua: redução de 5,99%, 7,50% e 4,59%. A obstrução responde por 2,7%, 4,0% e 9,0% do ganho contra a referência. Na rodada 3 são 958 linhas, em que a P3 dá 1,039 e as árvores 0,438.
- Na rodada 3, fora da obstrução, as árvores de H3 são piores que as de H2, com intervalo todo acima de zero. O dano está nas linhas sem orientação do partido: 47,7% das linhas, em que as árvores de H3 dão em média 0,699, as de H2 dão 0,756, e o registro real é 0,756.

**O que muda.** Não há dois ganhos. Há o de H2, e em H3 um acréscimo que vem da obstrução, cuja hora não é conhecida (ressalva 3 do registro). Onde a obstrução quase não existe e a fonte vem sem orientação (2025), as variáveis de H3 atrapalham.

**Sugiro.** Ler H3 como "H2 mais a obstrução". Se houver método de participação em H3, que seja o de H2 com a obstrução tratada à parte, e não um modelo com as oito variáveis de H3.

### 5. A soma por votação é mais enviesada nas árvores que na régua (importante)

**O que encontrei.** O próximo ciclo soma a probabilidade de registrar sobre os deputados de cada votação. Somei as probabilidades gravadas por votação e comparei com o número real de registros.

| Horizonte | Rodada | Método | Erro de calibração | Probabilidade média | Taxa de registro | Viés da soma por votação (deputados) | Erro absoluto médio da soma | Raiz do erro quadrático | Correlação entre soma prevista e real |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | árvores rasas | 0,018 | 0,795 | 0,778 | +8,6 | 33,3 | 44,0 | 0,55 |
| H2 | 1 | árvores | 0,014 | 0,792 | 0,778 | +7,3 | 35,3 | 46,3 | 0,50 |
| H2 | 1 | referência | 0,010 | 0,779 | 0,778 | +0,7 | 33,2 | 42,8 | 0,58 |
| H2 | 1 | régua E | 0,012 | 0,787 | 0,778 | +4,6 | 32,5 | 42,8 | 0,57 |
| H2 | 2 | árvores rasas | 0,027 | 0,758 | 0,775 | −8,6 | 31,6 | 40,6 | 0,64 |
| H2 | 2 | árvores | 0,019 | 0,762 | 0,775 | −6,3 | 32,5 | 42,4 | 0,59 |
| H2 | 2 | referência | 0,028 | 0,786 | 0,775 | +5,7 | 31,7 | 42,2 | 0,62 |
| H2 | 2 | régua D | 0,022 | 0,785 | 0,775 | +5,5 | 31,3 | 41,7 | 0,60 |
| H2 | 3 | árvores rasas | 0,017 | 0,773 | 0,785 | −6,1 | 29,3 | 38,1 | 0,57 |
| H2 | 3 | árvores | 0,013 | 0,773 | 0,785 | −6,1 | 29,7 | 39,1 | 0,54 |
| H2 | 3 | referência | 0,011 | 0,781 | 0,785 | −1,6 | 30,4 | 39,8 | 0,50 |
| H2 | 3 | régua D | 0,012 | 0,791 | 0,785 | +3,4 | 30,1 | 40,3 | 0,48 |
| H3 | 1 | árvores rasas | 0,022 | 0,798 | 0,778 | +10,6 | 30,7 | 41,4 | 0,64 |
| H3 | 1 | árvores | 0,032 | 0,810 | 0,778 | +16,5 | 33,4 | 44,9 | 0,61 |
| H3 | 1 | referência | 0,019 | 0,792 | 0,778 | +7,1 | 32,2 | 41,6 | 0,62 |
| H3 | 1 | régua F3 | 0,021 | 0,795 | 0,778 | +8,6 | 31,5 | 41,1 | 0,64 |
| H3 | 2 | árvores rasas | 0,020 | 0,763 | 0,775 | −5,8 | 26,2 | 33,6 | 0,76 |
| H3 | 2 | árvores | 0,020 | 0,758 | 0,775 | −8,4 | 27,5 | 35,9 | 0,74 |
| H3 | 2 | referência | 0,026 | 0,782 | 0,775 | +3,6 | 28,5 | 37,6 | 0,70 |
| H3 | 2 | régua F3 | 0,018 | 0,780 | 0,775 | +2,9 | 28,2 | 37,8 | 0,68 |
| H3 | 3 | árvores rasas | 0,036 | 0,749 | 0,785 | −18,2 | 32,7 | 40,6 | 0,63 |
| H3 | 3 | árvores | 0,035 | 0,749 | 0,785 | −18,1 | 33,9 | 42,6 | 0,61 |
| H3 | 3 | referência | 0,011 | 0,781 | 0,785 | −1,6 | 30,4 | 39,8 | 0,50 |
| H3 | 3 | régua D | 0,012 | 0,791 | 0,785 | +3,4 | 30,1 | 40,3 | 0,48 |

- O viés da soma das árvores rasas é maior, em valor absoluto, que o da referência nos seis casos. Na rodada 1 erram para cima (+8,6 e +10,6 deputados). Nas rodadas 2 e 3 erram para baixo (−8,6 e −6,1 em H2; −5,8 e −18,2 em H3). O da referência fica entre −1,6 e +7,1.
- Em H2 o erro absoluto médio da soma quase não muda: 33,3 contra 33,2; 31,6 contra 31,7; 29,3 contra 30,4. Em H3 melhora 1,5 e 2,3 deputados nas rodadas 1 e 2 (30,7 contra 32,2; 26,2 contra 28,5) e piora 2,4 na rodada 3 (32,7 contra 30,4).
- O desvio-padrão do número real de registros é de 46 a 51 deputados. Nenhum método prevê bem quantos registram: a correlação entre a soma prevista e a real vai de 0,48 a 0,76.
- A curva de calibração de H3, rodada 3, mostra onde está o erro (seção 9): nas faixas do meio, as árvores dizem 0,52 a 0,85 e a frequência real é 0,57 a 0,89. Nas pontas estão certas.
- O erro de calibração publicado confere: 0,0355 contra 0,0111. Sem as linhas sem orientação do partido, cai para 0,016. Nelas é 0,058.

**Evidência.** `p08_acaso_h2h3_calibracao.py`.

**O que muda.** O log loss premia acertar quem registra dentro de uma votação. As árvores fazem isso melhor que a P3, porque sabem quem faltou o dia todo. O placar precisa de outra coisa: quantos registram em cada votação. Nisso as árvores não ganham em H2, ganham pouco em H3 nas rodadas 1 e 2, e perdem em H3 na rodada 3. O protocolo 2.4 já decidiu usar a regra P no placar; este achado diz que a decisão não perdeu nada.

**Sugiro.** Antes de um candidato de participação entrar no placar, exigir também a medida por votação: viés e erro absoluto da soma, contra a regra. Escrever isso no registro do ciclo que propuser a troca.

### 6. Ressalva 2: o ganho não vem dela, e as árvores não a corrigem (importante)

**O que encontrei.** O registro avisou que `dep_participacao` conta como ausência o tempo fora do exercício, e que parte do ganho poderia ser só a correção disso. Usei a definição da revisão do código: linha atingida é aquela em que o denominador da variável passa em mais de 10% o número de votações passadas em que o deputado estava em exercício. Refiz os dois denominadores em todas as linhas (`p03_variaveis_e_linhas.py`); o da variável sai igual ao gravado.

| Horizonte | Rodada | Linhas atingidas | Parcela do ganho nelas | Redução sem elas | Veredito sem elas |
| --- | --- | --- | --- | --- | --- |
| H2 | 1 | 6,0% | 9,4% | 4,58% | vence sem relevância |
| H2 | 2 | 6,1% | 2,2% | 6,79% | vence com relevância |
| H2 | 3 | 11,1% | 11,9% | 5,52% | vence com relevância |
| H3 | 1 | 6,0% | 6,4% | 6,08% | vence com relevância |
| H3 | 2 | 6,1% | 3,9% | 7,82% | vence com relevância |
| H3 | 3 | 11,1% | 6,7% | 5,30% | vence sem relevância |

- Sem as linhas atingidas, nenhum veredito muda.
- A régua B é a P3 com o histórico contado só em exercício. Ela baixa o log loss da P3 em 0,32%, 0,60% e 0,94%. Contra ela sobra 93%, 91% e 83% do ganho das árvores rasas em H2.
- Nas linhas atingidas, as árvores rasas **perdem** para a régua mais dura da lista, que usa o histórico em exercício: +0,0064 [+0,0020; +0,0107], +0,0419 [+0,0316; +0,0533] e +0,0199 [+0,0126; +0,0281] em H2.
- Nessas linhas as árvores continuam errando para baixo: dizem em média 0,714, 0,660 e 0,698, e o registro real é 0,749, 0,761 e 0,786. O erro de calibração delas ali é 0,035, 0,101 e 0,088; o da régua, 0,020, 0,021 e 0,007.

**O que muda.** A suspeita do registro não se confirma: o ganho não é a correção da ressalva 2, e está espalhado nas linhas na proporção em que elas existem. Mas a revisão do código supôs que as árvores, tendo `dep_votos`, poderiam aprender a correção. Não aprendem. O defeito da variável custa às árvores mais do que à régua corrigida.

**Sugiro.** Uma variável de histórico que só conte votações em exercício é mudança de contrato e entra em ciclo próprio, como a revisão do código já disse. A conta é simples e está em `p03_variaveis_e_linhas.py`. A P6 deve usá-la.

### 7. Contra a régua mais dura, a evidência é fraca em três casos (menor)

- Contra a referência do ciclo, o z por dia vai de −7,7 a −14,6 nas doze comparações das árvores em H2 e H3. Por mês, de −6,2 a −12,9. A correção para 27 comparações pede 3,11; para 81, 3,42. O acaso está afastado.
- Contra a régua mais dura da lista, as árvores rasas têm z por dia de −3,4, −3,1 e −5,0 em H2, e por mês −2,4, −2,1 e −4,7. Com a correção para 27 comparações, o limite de cima do intervalo fica em −0,0004 na rodada 1 e +0,0004 na 2. Sem os 5 melhores dias, a rodada 2 não vence (limite de cima +0,0006).
- Em H3, contra a régua mais dura, as rodadas 1 e 2 são firmes (z de −8,3 e −7,7). A rodada 3 não: z de −2,6, limite de cima com correção de +0,0007, e 72% do ganho em 5 dias.
- O ganho contra a referência do ciclo não depende de poucos dias: os 5 melhores têm de 15% a 34% dele, e sem os 10 melhores as árvores ainda vencem nas seis combinações.

Tabela na seção 8. Programa: `p08_acaso_h2h3_calibracao.py`.

### 8. Linhas que somem no dia da saída do exercício (menor)

- Refiz os trechos de exercício a partir dos eventos de mandato. As minhas linhas são as da tabela: 1.616.055, de 510 a 513 por votação, sem nenhuma a mais ou a menos.
- Em 235 saídas do exercício que caem em dia de votação, o deputado tem linha nas votações abertas antes do evento e deixa de ter nas seguintes. São 1.081 linhas que não existem, 0,07% do total. Em 41 delas há voto Sim ou Não registrado. Em 153 o evento tem hora de meia-noite, e o deputado não tem linha no dia inteiro.
- Se a saída só ficou pública depois, essas linhas existiriam para quem previsse na hora, e quase todas seriam "não registrou". O efeito na taxa geral é de 0,05 ponto percentual. Não muda a comparação: candidato e régua são medidos nas mesmas linhas.
- Quem entra no próprio dia tem linha só nas votações abertas depois da posse: 1.167 linhas, com registro de 0,653. Nas 232 linhas que faltam antes da posse não há voto nenhum.
- Há sinal de que as licenças não são retroativas: nos 7 dias antes de uma licença para tratamento de saúde, o registro é 0,40 (88 linhas). As faltas anteriores à licença estão no alvo.

| Linha, pela distância da entrada em exercício | Linhas (2019–2026) | Taxa de registro |
| --- | --- | --- |
| No próprio dia | 1.167 | 0,653 |
| 1 a 7 dias antes | 5.569 | 0,761 |
| 8 a 30 dias antes | 24.029 | 0,770 |
| Mais de 30 dias antes | 1.585.290 | 0,771 |

| Linha, pela distância da saída do exercício (descritivo: a saída é futuro) | Linhas | Taxa de registro |
| --- | --- | --- |
| No próprio dia, depois da abertura | 166 | 0,464 |
| 1 a 7 dias depois | 5.545 | 0,719 |
| 8 a 30 dias depois | 17.384 | 0,724 |
| Mais de 30 dias depois | 1.086.962 | 0,766 |
| Trecho ainda em aberto | 505.998 | 0,784 |

- De 98,5% a 98,9% do ganho de H2 está em linhas de deputados com mais de 30 dias de exercício, que são de 97,9% a 98,8% das linhas. O ganho não se concentra em quem entra ou sai.
- 54 votos Sim ou Não, de 1.245.280, são de deputados sem linha (20 deputados; 32 deles em 2025 e 2026).

Programas: `p03_variaveis_e_linhas.py` e `p04_linhas.py`. **Limite:** a data pública de cada evento é a do próprio evento (modo reconstruído, protocolo 1, seção 4). Não há como conferir, com esta base, quando cada afastamento apareceu.

### 9. Em H3, rodada 3, a referência é uma regra de H2 (menor)

Na rodada 3 a P5 dá 0,416054 e a P3 dá 0,415225. A referência de H3 é a P3. As réguas da lista mostram o mesmo: a F3 (0,4015) empata com a C (0,4020), e a mais dura é a D, de H2. Em 2025–2026 a orientação não ajuda nenhuma régua. O protocolo manda usar a melhor regra do horizonte e dos anteriores, e foi o que o programa fez. Fica só a leitura: o "ganho de H3" da rodada 3 é ganho contra uma regra de H2.

### 10. As variáveis de H3 mudam de distribuição em 2025 (menor)

- A parcela de linhas com `orientacao_do_partido` = nenhuma é de 2% a 7% por ano de 2019 a 2024, 62% em 2025 e 12% em 2026. A soma `peso_sim + peso_nao` é de 0,81 a 0,92 por ano até 2024, 0,34 em 2025 e 0,81 em 2026. É a fonte vazia de 2025 (D-075).
- No treino, votação com soma de pesos baixa é votação mais vazia: a correlação entre a soma e a taxa de registro da votação é de 0,15 a 0,52 por ano. Em 2025 a soma é baixa por outro motivo, e as árvores preveem registro baixo.
- Retiradas, em H3 (`p07_retiradas.py`, seção 6): sem `peso_sim` e `peso_nao`, o log loss das rodadas 1 e 2 não piora (−0,0012 e +0,0002 para o candidato inteiro). Na rodada 3 melhora: 0,3894 contra 0,3945 (−0,0051, intervalo [−0,0067; −0,0034]), e o erro de calibração cai de 0,036 para 0,023.
- Sem `orientacao_do_partido`, as rodadas 1 e 2 pioram 0,0022 e 0,0025, e a rodada 3 piora 0,0081: as outras variáveis de H3 passam a carregar o sinal e erram mais.

**O que isso diz sobre vazamento.** `peso_sim` e `peso_nao` não carregam o desfecho do deputado: são iguais para todos os deputados da votação, e eu os refiz da tabela de orientações, sem ler voto. Carregam algo da votação (quantas bancadas orientaram), e esse sinal não é estável. Tirá-los não custa nada nas rodadas 1 e 2.

### 11. Os dois candidatos não são igualmente firmes (menor)

A D-099 diz que "os dois candidatos de árvores vencem". Contra a referência do ciclo, sim. Contra as réguas da lista, as árvores do ciclo 1 não vencem a rodada 1 de H2 (quatro réguas de cinco). Contra a G perdem a rodada 1 com intervalo todo acima de zero. Na primeira votação do dia são piores que a régua em H2, rodada 1 (+0,0192). O candidato raso é melhor ou igual em todas as leituras.

## 3. A conta

Refiz tudo a partir das previsões gravadas, com o voto lido de novo de `votos.parquet` (`p01_conta.py`).

- Os 86 arquivos que o resultado diz ter lido têm hoje o mesmo SHA-256.
- Nas 27 comparações (três candidatos, três horizontes, três rodadas), o log loss do candidato e da referência, a diferença, o intervalo, os dois erros de calibração, a redução e o veredito saem iguais aos de `relatorios/ciclo-4.json` até a sexta casa. A maior diferença é zero.
- O log loss das regras P confere, e a referência é a regra P de menor log loss nas nove combinações: P2 em H1; P3 em H2; P5, P5 e P3 em H3.
- As linhas das previsões são as da tabela de variáveis no período de teste, e o voto gravado é o da tabela de votos.
- Com três sementes minhas e 5.000 reamostragens, e reamostrando semanas e meses, nenhum veredito muda.

| Horizonte | Rodada | Candidato | Linhas | Candidato | Referência | Diferença | Intervalo publicado (refeito) | Intervalos com sementes minhas (5.000) | Por semana | Por mês | Redução | Calibração: candidato e referência | Veredito |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 1 | árvores | 647.575 | 0,511937 | 0,505805 (P2) | +0,006132 | [+0,0005; +0,0123] | [+0,0003; +0,0121], [+0,0003; +0,0121], [−0,0000; +0,0122] | [+0,0003; +0,0123] | [−0,0005; +0,0132] | −1,21% | 0,037 e 0,013 | não vence |
| H1 | 1 | árvores rasas | 647.575 | 0,502746 | 0,505805 (P2) | −0,003059 | [−0,0078; +0,0018] | [−0,0079; +0,0017], [−0,0078; +0,0016], [−0,0081; +0,0016] | [−0,0078; +0,0018] | [−0,0086; +0,0028] | 0,60% | 0,024 e 0,013 | não vence |
| H1 | 1 | regressão sobre as regras P | 647.575 | 0,526100 | 0,505805 (P2) | +0,020296 | [+0,0134; +0,0273] | [+0,0134; +0,0271], [+0,0135; +0,0271], [+0,0132; +0,0273] | [+0,0121; +0,0292] | [+0,0089; +0,0334] | −4,01% | 0,072 e 0,013 | não vence |
| H2 | 1 | árvores | 647.589 | 0,419960 | 0,435874 (P3) | −0,015914 | [−0,0199; −0,0115] | [−0,0199; −0,0118], [−0,0198; −0,0118], [−0,0200; −0,0119] | [−0,0203; −0,0114] | [−0,0207; −0,0107] | 3,65% | 0,014 e 0,010 | vence sem relevância |
| H2 | 1 | árvores rasas | 647.589 | 0,415336 | 0,435874 (P3) | −0,020538 | [−0,0238; −0,0170] | [−0,0239; −0,0172], [−0,0238; −0,0171], [−0,0240; −0,0171] | [−0,0243; −0,0167] | [−0,0248; −0,0165] | 4,71% | 0,018 e 0,010 | vence sem relevância |
| H2 | 1 | regressão sobre as regras P | 647.589 | 0,447282 | 0,435874 (P3) | +0,011408 | [+0,0080; +0,0152] | [+0,0080; +0,0149], [+0,0080; +0,0150], [+0,0080; +0,0150] | [+0,0069; +0,0162] | [+0,0046; +0,0196] | −2,62% | 0,051 e 0,010 | não vence |
| H3 | 1 | árvores | 647.589 | 0,410792 | 0,430146 (P5) | −0,019353 | [−0,0232; −0,0154] | [−0,0232; −0,0154], [−0,0232; −0,0153], [−0,0233; −0,0153] | [−0,0231; −0,0156] | [−0,0239; −0,0154] | 4,50% | 0,032 e 0,019 | vence sem relevância |
| H3 | 1 | árvores rasas | 647.589 | 0,404091 | 0,430146 (P5) | −0,026054 | [−0,0296; −0,0225] | [−0,0296; −0,0226], [−0,0295; −0,0225], [−0,0296; −0,0226] | [−0,0299; −0,0224] | [−0,0310; −0,0220] | 6,06% | 0,022 e 0,019 | vence com relevância |
| H3 | 1 | regressão sobre as regras P | 647.589 | 0,455110 | 0,430146 (P5) | +0,024964 | [+0,0196; +0,0306] | [+0,0198; +0,0304], [+0,0197; +0,0306], [+0,0197; +0,0306] | [+0,0180; +0,0324] | [+0,0143; +0,0376] | −5,80% | 0,068 e 0,019 | não vence |
| H1 | 2 | árvores | 292.788 | 0,532788 | 0,512717 (P2) | +0,020071 | [+0,0072; +0,0325] | [+0,0072; +0,0328], [+0,0074; +0,0328], [+0,0067; +0,0328] | [+0,0049; +0,0363] | [+0,0049; +0,0376] | −3,91% | 0,068 e 0,015 | não vence |
| H1 | 2 | árvores rasas | 292.788 | 0,513647 | 0,512717 (P2) | +0,000930 | [−0,0058; +0,0076] | [−0,0059; +0,0077], [−0,0059; +0,0077], [−0,0061; +0,0078] | [−0,0060; +0,0085] | [−0,0068; +0,0103] | −0,18% | 0,038 e 0,015 | não vence |
| H1 | 2 | regressão sobre as regras P | 292.788 | 0,513007 | 0,512717 (P2) | +0,000290 | [−0,0012; +0,0017] | [−0,0012; +0,0018], [−0,0012; +0,0018], [−0,0013; +0,0017] | [−0,0014; +0,0019] | [−0,0013; +0,0019] | −0,06% | 0,017 e 0,015 | não vence |
| H2 | 2 | árvores | 292.851 | 0,387853 | 0,413247 (P3) | −0,025394 | [−0,0311; −0,0191] | [−0,0314; −0,0189], [−0,0313; −0,0191], [−0,0314; −0,0189] | [−0,0318; −0,0184] | [−0,0316; −0,0174] | 6,14% | 0,019 e 0,028 | vence com relevância |
| H2 | 2 | árvores rasas | 292.851 | 0,386476 | 0,413247 (P3) | −0,026771 | [−0,0323; −0,0206] | [−0,0326; −0,0205], [−0,0325; −0,0206], [−0,0326; −0,0205] | [−0,0330; −0,0200] | [−0,0332; −0,0184] | 6,48% | 0,027 e 0,028 | vence com relevância |
| H2 | 2 | regressão sobre as regras P | 292.851 | 0,412339 | 0,413247 (P3) | −0,000907 | [−0,0023; +0,0005] | [−0,0023; +0,0004], [−0,0023; +0,0005], [−0,0024; +0,0005] | [−0,0025; +0,0007] | [−0,0024; +0,0007] | 0,22% | 0,021 e 0,028 | não vence |
| H3 | 2 | árvores | 292.851 | 0,372622 | 0,401506 (P5) | −0,028883 | [−0,0340; −0,0240] | [−0,0338; −0,0239], [−0,0338; −0,0239], [−0,0339; −0,0239] | [−0,0334; −0,0241] | [−0,0334; −0,0233] | 7,19% | 0,020 e 0,026 | vence com relevância |
| H3 | 2 | árvores rasas | 292.851 | 0,371041 | 0,401506 (P5) | −0,030464 | [−0,0350; −0,0262] | [−0,0347; −0,0260], [−0,0348; −0,0260], [−0,0349; −0,0260] | [−0,0343; −0,0262] | [−0,0348; −0,0255] | 7,59% | 0,020 e 0,026 | vence com relevância |
| H3 | 2 | regressão sobre as regras P | 292.851 | 0,398393 | 0,401506 (P5) | −0,003112 | [−0,0057; −0,0005] | [−0,0057; −0,0005], [−0,0058; −0,0005], [−0,0058; −0,0006] | [−0,0060; −0,0006] | [−0,0056; −0,0006] | 0,78% | 0,023 e 0,026 | vence sem relevância |
| H1 | 3 | árvores | 309.504 | 0,488433 | 0,495360 (P2) | −0,006927 | [−0,0104; −0,0035] | [−0,0104; −0,0035], [−0,0105; −0,0035], [−0,0106; −0,0035] | [−0,0106; −0,0033] | [−0,0107; −0,0026] | 1,40% | 0,021 e 0,013 | vence sem relevância |
| H1 | 3 | árvores rasas | 309.504 | 0,488634 | 0,495360 (P2) | −0,006726 | [−0,0100; −0,0035] | [−0,0099; −0,0037], [−0,0100; −0,0036], [−0,0100; −0,0036] | [−0,0102; −0,0036] | [−0,0101; −0,0034] | 1,36% | 0,023 e 0,013 | vence sem relevância |
| H1 | 3 | regressão sobre as regras P | 309.504 | 0,502168 | 0,495360 (P2) | +0,006808 | [+0,0040; +0,0099] | [+0,0038; +0,0098], [+0,0039; +0,0097], [+0,0038; +0,0099] | [+0,0036; +0,0102] | [+0,0030; +0,0106] | −1,37% | 0,050 e 0,013 | não vence |
| H2 | 3 | árvores | 309.487 | 0,392635 | 0,415225 (P3) | −0,022590 | [−0,0267; −0,0189] | [−0,0266; −0,0186], [−0,0266; −0,0185], [−0,0265; −0,0186] | [−0,0266; −0,0185] | [−0,0264; −0,0183] | 5,44% | 0,013 e 0,011 | vence com relevância |
| H2 | 3 | árvores rasas | 309.487 | 0,392312 | 0,415225 (P3) | −0,022913 | [−0,0265; −0,0193] | [−0,0267; −0,0192], [−0,0265; −0,0190], [−0,0266; −0,0192] | [−0,0265; −0,0191] | [−0,0261; −0,0192] | 5,52% | 0,017 e 0,011 | vence com relevância |
| H2 | 3 | regressão sobre as regras P | 309.487 | 0,419332 | 0,415225 (P3) | +0,004107 | [+0,0015; +0,0067] | [+0,0015; +0,0066], [+0,0015; +0,0067], [+0,0016; +0,0067] | [+0,0012; +0,0072] | [+0,0002; +0,0081] | −0,99% | 0,033 e 0,011 | não vence |
| H3 | 3 | árvores | 309.487 | 0,395548 | 0,415225 (P3) | −0,019676 | [−0,0246; −0,0149] | [−0,0247; −0,0148], [−0,0245; −0,0147], [−0,0247; −0,0146] | [−0,0241; −0,0148] | [−0,0244; −0,0155] | 4,74% | 0,035 e 0,011 | vence sem relevância |
| H3 | 3 | árvores rasas | 309.487 | 0,394457 | 0,415225 (P3) | −0,020768 | [−0,0254; −0,0161] | [−0,0255; −0,0160], [−0,0254; −0,0159], [−0,0255; −0,0160] | [−0,0250; −0,0161] | [−0,0249; −0,0168] | 5,00% | 0,036 e 0,011 | vence sem relevância |
| H3 | 3 | regressão sobre as regras P | 309.487 | 0,420658 | 0,415225 (P3) | +0,005434 | [+0,0009; +0,0094] | [+0,0010; +0,0094], [+0,0012; +0,0094], [+0,0011; +0,0095] | [+0,0011; +0,0097] | [+0,0003; +0,0103] | −1,31% | 0,047 e 0,011 | não vence |

Log loss das regras P, pela minha conta, igual ao publicado:

| Horizonte | Rodada | Taxa de registro | P1 | P2 | P3 | P4 | P5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 1 | 0,7775 | 0,533457 | 0,505805 | – | – | – |
| H2 | 1 | 0,7779 | 0,533002 | 0,504365 | 0,435874 | – | – |
| H3 | 1 | 0,7779 | 0,533002 | 0,504365 | 0,435874 | 0,439317 | 0,430146 |
| H1 | 2 | 0,7740 | 0,534587 | 0,512717 | – | – | – |
| H2 | 2 | 0,7747 | 0,533799 | 0,509157 | 0,413247 | – | – |
| H3 | 2 | 0,7747 | 0,533799 | 0,509157 | 0,413247 | 0,411620 | 0,401506 |
| H1 | 3 | 0,7841 | 0,522486 | 0,495360 | – | – | – |
| H2 | 3 | 0,7846 | 0,521915 | 0,493811 | 0,415225 | – | – |
| H3 | 3 | 0,7846 | 0,521915 | 0,493811 | 0,415225 | 0,427506 | 0,416054 |

O registro (`ciclos/ciclo-4.toml`) tem o SHA-256 que o livro de execuções anota (`c553e6a2…d092`), entrou em um commit só (`8053799`, 21h01min25s) e a execução começou às 21h01min52s. Entre o registro e o resultado, nada mudou em `lab`, `ciclos` e `requirements.txt`. O resultado tem o SHA-256 que a D-099 cita (`bf887b61…e26a`).

## 4. Os candidatos são os registrados

Reajustei as duas árvores nas três rodadas e nos três horizontes, com montagem de treino, codificação e chamada minhas (`modelo.py`, `p02_reajuste.py`): scikit-learn 1.10.0, semente 20261229, todas as variáveis do horizonte, treino com **todas** as linhas do período de treino e desfecho de registro (1 em Sim ou Não, 0 no resto, inclusive em quem não tem linha de voto).

| Horizonte | Rodada | Candidato | Variáveis | Linhas de treino (publicado) | Votações de treino | Linhas de teste | Linhas com probabilidade igual à gravada | Maior diferença |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | 1 | árvores rasas | 17 | 366.110 (366.110) | 714 | 647.575 | 647.575 | 0 |
| H1 | 1 | árvores | 17 | 366.110 (366.110) | 714 | 647.575 | 647.575 | 0 |
| H1 | 2 | árvores rasas | 17 | 1.013.685 (1.013.685) | 1977 | 292.788 | 292.788 | 0 |
| H1 | 2 | árvores | 17 | 1.013.685 (1.013.685) | 1977 | 292.788 | 292.788 | 0 |
| H1 | 3 | árvores rasas | 17 | 1.306.473 (1.306.473) | 2548 | 309.504 | 309.504 | 0 |
| H1 | 3 | árvores | 17 | 1.306.473 (1.306.473) | 2548 | 309.504 | 309.504 | 0 |
| H2 | 1 | árvores rasas | 27 | 366.128 (366.128) | 714 | 647.589 | 647.589 | 0 |
| H2 | 1 | árvores | 27 | 366.128 (366.128) | 714 | 647.589 | 647.589 | 0 |
| H2 | 2 | árvores rasas | 27 | 1.013.717 (1.013.717) | 1977 | 292.851 | 292.851 | 0 |
| H2 | 2 | árvores | 27 | 1.013.717 (1.013.717) | 1977 | 292.851 | 292.851 | 0 |
| H2 | 3 | árvores rasas | 27 | 1.306.568 (1.306.568) | 2548 | 309.487 | 309.487 | 0 |
| H2 | 3 | árvores | 27 | 1.306.568 (1.306.568) | 2548 | 309.487 | 309.487 | 0 |
| H3 | 1 | árvores rasas | 35 | 366.128 (366.128) | 714 | 647.589 | 647.589 | 0 |
| H3 | 1 | árvores | 35 | 366.128 (366.128) | 714 | 647.589 | 647.589 | 0 |
| H3 | 2 | árvores rasas | 35 | 1.013.717 (1.013.717) | 1977 | 292.851 | 292.851 | 0 |
| H3 | 2 | árvores | 35 | 1.013.717 (1.013.717) | 1977 | 292.851 | 292.851 | 0 |
| H3 | 3 | árvores rasas | 35 | 1.306.568 (1.306.568) | 2548 | 309.487 | 309.487 | 0 |
| H3 | 3 | árvores | 35 | 1.306.568 (1.306.568) | 2548 | 309.487 | 309.487 | 0 |

- As 18 previsões são iguais bit a bit às gravadas.
- As contagens de treino são as do resultado. São todas as linhas do período, e não só as de voto Sim ou Não.
- Parâmetros: taxa 0,05, 300 árvores, 8 folhas e mínimo de 200 por folha nas rasas; 0,1, 200, 31 e 50 nas do ciclo 1. São os do registro.
- Com outras duas sementes (1 e 20270101), o log loss das árvores rasas muda no máximo 0,0008, e nenhum veredito muda, em H2 e H3 (`p07_retiradas.py`, modo `sementes`).

## 5. Vazamento

Não achei vazamento. O que conferi e com que cobertura:

| O que | Como | Cobertura | Resultado |
| --- | --- | --- | --- |
| Linhas: quem está em exercício na abertura | Trechos de exercício refeitos por código meu, dos eventos de mandato | Todas as 3.152 votações elegíveis, 1.616.055 linhas | 0 linhas a mais ou a menos |
| `dep_votos` | Votos Sim ou Não do deputado em votações encerradas estritamente antes da abertura | Todas as linhas de H2 | 0 diferentes |
| `dep_participacao` | Numerador e denominador refeitos; mínimo de 20 | Todas as linhas de H2 | 0 diferentes |
| `dia_votacoes_encerradas`, `dep_dia_votos`, `dep_ultimo_voto_no_dia` | Só votações elegíveis do mesmo dia encerradas estritamente antes da abertura | Todas as linhas de H2 | 0 diferentes |
| `part_deputados` | Contagem das linhas do partido na votação | Todas as linhas com partido | 0 diferentes; 881 linhas sem partido ficam sem valor |
| `orientacao_do_partido`, `peso_sim`, `peso_nao` | Refeitos da tabela de orientações por partido, sem ler voto | Todas as linhas de H3 | 0 diferentes |
| As 27 colunas de H2 dentro do arquivo de H3 | Comparação coluna a coluna | Todas as linhas | Iguais |
| As 35 variáveis de H3 | `lab.vazamento.conferir` com `variaveis_da_votacao`, e a definição contra o arquivo gravado | 30 votações de 2021 a 2026, 10 por período de teste: 8 primeiras do dia, 12 com partido em obstrução, 6 em que nem todas as anteriores do dia contam como encerradas | Nenhuma muda com o futuro adulterado; todas iguais ao gravado |
| Abertura e encerramento | Tabelas de votações e de resultados | Todas | Nenhuma votação encerra antes de abrir ou no mesmo instante; todo voto fica público no encerramento da votação dele |
| Uma tabela de quatro sinais refeitos por mim dá o log loss das árvores em H2 | Régua G | Três rodadas | As árvores não tiram de outro lugar o que a tabela não tem |

**As perguntas do pedido, uma a uma.**

- **(a) Linhas.** "Em exercício no corte" usa só eventos com data anterior ao corte. Essa data é a do próprio evento, e não a da publicação: é o modo reconstruído do protocolo, e não tenho como conferir. Quem entra ou sai perto da data registra menos que os demais (achado 8), o que é esperado e não revela o desfecho por si. As linhas que somem no dia da saída são 0,07% do total. O ganho não se concentra nessas linhas.
- **(b) Variáveis do dia.** A revisão do ciclo 3 recalculou as seis variáveis do dia e `dep_voto_anterior_na_proposicao` em todas as linhas de H2. O arquivo `H2.parquet` tem hoje o mesmo SHA-256 que o resultado do ciclo 3 anotou (`7a5d4f6f…243a`). A conferência dela vale para este ciclo. Refiz mesmo assim as três que contam registro, e deu igual.
- **(c) Registro na própria votação.** Nenhuma variável o carrega. `dep_votos` e `dep_dia_votos` contam só votações encerradas antes da abertura, e nenhuma votação encerra antes de abrir. `part_deputados` conta linhas, não votos. `afinidade` e `dep_voto_anterior_na_proposicao` passaram no envenenamento em votação real (a segunda, em todas as linhas, na revisão do ciclo 3).
- **(d) Obstrução e pesos.** Sem as linhas de obstrução o ganho de H3 fica em 5,99%, 7,50% e 4,59% (achado 4). A hora da orientação continua desconhecida: é a ressalva 3 do registro, e pesa no acréscimo de H3 sobre H2, não no ganho que H3 herda de H2. Os pesos não carregam o desfecho do deputado (achado 10).

**O que não é vazamento, mas é condição.** O alvo só existe em votação que teve quórum. Nas 3.152 votações elegíveis o menor número de registros Sim ou Não é 252, e só 12 têm menos de 257. Saber que a votação está na base já diz que metade da Casa registrou.

## 6. De onde vem o ganho

Diferença de log loss entre as árvores rasas e a referência do ciclo, nas previsões gravadas (`p06_decomposicao.py`). A "parcela do ganho" de um grupo é a soma da diferença nele dividida pela soma no teste inteiro. Negativa quer dizer que ali o candidato é pior. A última coluna é a diferença para a régua mais dura da lista (E, D e D em H2; F3, F3 e D em H3).

**Resumo.** O ganho está em quem não registrou na última votação encerrada do dia: 16% a 18% das linhas e 76% a 85% do ganho de H2. Dentro disso, em quem não registrou nenhuma votação do dia: 9% a 11% das linhas e 45% a 72% do ganho. Não depende do partido, do tipo, do objeto, do ano nem da hora. Não está na primeira votação do dia.

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | demais | 85,5% | 0,782 | 0,4187 | 0,3929 | −0,0257 | 107% | −0,0083 |
| 1 | primeira do dia | 14,5% | 0,752 | 0,5373 | 0,5475 | +0,0102 | −7% | +0,0128 |
| 2 | demais | 78,3% | 0,779 | 0,3809 | 0,3458 | −0,0351 | 103% | −0,0105 |
| 2 | primeira do dia | 21,7% | 0,760 | 0,5299 | 0,5330 | +0,0031 | −3% | +0,0086 |
| 3 | demais | 77,6% | 0,786 | 0,3904 | 0,3617 | −0,0287 | 97% | −0,0132 |
| 3 | primeira do dia | 22,4% | 0,780 | 0,5015 | 0,4985 | −0,0029 | 3% | +0,0057 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0 | 14,5% | 0,752 | 0,5373 | 0,5475 | +0,0102 | −7% | +0,0128 |
| 1 | 1 | 13,1% | 0,762 | 0,4486 | 0,4573 | +0,0087 | −6% | −0,0055 |
| 1 | 2 a 3 | 21,1% | 0,776 | 0,4243 | 0,4019 | −0,0224 | 23% | −0,0011 |
| 1 | 4 a 7 | 27,5% | 0,783 | 0,4172 | 0,3807 | −0,0365 | 49% | −0,0100 |
| 1 | 8 ou mais | 23,8% | 0,798 | 0,3990 | 0,3639 | −0,0351 | 41% | −0,0144 |
| 2 | 0 | 21,7% | 0,760 | 0,5299 | 0,5330 | +0,0031 | −3% | +0,0086 |
| 2 | 1 | 15,6% | 0,786 | 0,3879 | 0,3876 | −0,0003 | 0% | −0,0028 |
| 2 | 2 a 3 | 22,9% | 0,782 | 0,3699 | 0,3397 | −0,0302 | 26% | −0,0009 |
| 2 | 4 a 7 | 24,2% | 0,779 | 0,3788 | 0,3262 | −0,0525 | 47% | −0,0177 |
| 2 | 8 ou mais | 15,6% | 0,766 | 0,3934 | 0,3435 | −0,0499 | 29% | −0,0213 |
| 3 | 0 | 22,4% | 0,780 | 0,5015 | 0,4985 | −0,0029 | 3% | +0,0057 |
| 3 | 1 | 15,9% | 0,796 | 0,3977 | 0,3916 | −0,0061 | 4% | −0,0197 |
| 3 | 2 a 3 | 23,5% | 0,796 | 0,3829 | 0,3535 | −0,0294 | 30% | −0,0030 |
| 3 | 4 a 7 | 24,3% | 0,796 | 0,3857 | 0,3468 | −0,0389 | 41% | −0,0084 |
| 3 | 8 ou mais | 13,9% | 0,740 | 0,4028 | 0,3675 | −0,0353 | 21% | −0,0316 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | outro registro | 1,1% | 0,377 | 0,6500 | 0,5976 | −0,0525 | 3% | −0,1544 |
| 1 | primeira do dia | 14,5% | 0,752 | 0,5373 | 0,5475 | +0,0102 | −7% | +0,0128 |
| 1 | registrou | 66,4% | 0,886 | 0,3449 | 0,3372 | −0,0078 | 25% | −0,0016 |
| 1 | sem registro | 18,0% | 0,426 | 0,6761 | 0,5857 | −0,0904 | 79% | −0,0238 |
| 2 | outro registro | 1,8% | 0,240 | 0,6433 | 0,5403 | −0,1030 | 7% | −0,0455 |
| 2 | primeira do dia | 21,7% | 0,760 | 0,5299 | 0,5330 | +0,0031 | −3% | +0,0086 |
| 2 | registrou | 60,4% | 0,909 | 0,3000 | 0,2955 | −0,0046 | 10% | +0,0025 |
| 2 | sem registro | 16,1% | 0,350 | 0,6563 | 0,5139 | −0,1424 | 85% | −0,0557 |
| 3 | outro registro | 0,4% | 0,312 | 0,6169 | 0,5855 | −0,0314 | 1% | −0,0638 |
| 3 | primeira do dia | 22,4% | 0,780 | 0,5015 | 0,4985 | −0,0029 | 3% | +0,0057 |
| 3 | registrou | 61,0% | 0,899 | 0,3180 | 0,3102 | −0,0078 | 21% | −0,0013 |
| 3 | sem registro | 16,3% | 0,373 | 0,6558 | 0,5490 | −0,1068 | 76% | −0,0568 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | menos da metade | 4,9% | 0,533 | 0,6636 | 0,6234 | −0,0402 | 10% | −0,0142 |
| 1 | metade ou mais | 28,2% | 0,798 | 0,4974 | 0,4668 | −0,0306 | 42% | −0,0061 |
| 1 | nenhuma | 9,0% | 0,251 | 0,6256 | 0,5233 | −0,1023 | 45% | −0,0459 |
| 1 | primeira do dia | 14,5% | 0,752 | 0,5373 | 0,5475 | +0,0102 | −7% | +0,0128 |
| 1 | todas | 43,4% | 0,910 | 0,2971 | 0,2920 | −0,0051 | 11% | −0,0013 |
| 2 | menos da metade | 3,7% | 0,495 | 0,6425 | 0,6020 | −0,0406 | 6% | −0,0113 |
| 2 | metade ou mais | 18,4% | 0,805 | 0,4784 | 0,4446 | −0,0338 | 23% | −0,0091 |
| 2 | nenhuma | 10,7% | 0,202 | 0,6177 | 0,4358 | −0,1819 | 72% | −0,0818 |
| 2 | primeira do dia | 21,7% | 0,760 | 0,5299 | 0,5330 | +0,0031 | −3% | +0,0086 |
| 2 | todas | 45,6% | 0,926 | 0,2654 | 0,2646 | −0,0008 | 1% | +0,0056 |
| 3 | menos da metade | 3,2% | 0,471 | 0,6387 | 0,5942 | −0,0445 | 6% | −0,0186 |
| 3 | metade ou mais | 19,2% | 0,769 | 0,5152 | 0,4803 | −0,0350 | 29% | −0,0144 |
| 3 | nenhuma | 9,1% | 0,252 | 0,6069 | 0,4803 | −0,1266 | 50% | −0,0754 |
| 3 | primeira do dia | 22,4% | 0,780 | 0,5015 | 0,4985 | −0,0029 | 3% | +0,0057 |
| 3 | todas | 46,2% | 0,919 | 0,2792 | 0,2734 | −0,0058 | 12% | −0,0002 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,0 a 0,2 | 0,6% | 0,605 | 0,5078 | 0,4536 | −0,0541 | 1% | +0,0386 |
| 1 | 0,2 a 0,4 | 1,5% | 0,532 | 0,5711 | 0,5275 | −0,0436 | 3% | +0,0152 |
| 1 | 0,4 a 0,6 | 8,3% | 0,583 | 0,6049 | 0,5825 | −0,0224 | 9% | +0,0040 |
| 1 | 0,6 a 0,8 | 48,2% | 0,743 | 0,4956 | 0,4742 | −0,0214 | 50% | −0,0066 |
| 1 | 0,8 a 1,0 | 41,3% | 0,870 | 0,3259 | 0,3079 | −0,0179 | 36% | −0,0070 |
| 1 | sem histórico | 0,1% | 0,747 | 0,5221 | 0,5227 | +0,0006 | −0% | −0,0087 |
| 2 | 0,0 a 0,2 | 0,6% | 0,545 | 0,4847 | 0,4621 | −0,0226 | 1% | +0,0783 |
| 2 | 0,2 a 0,4 | 1,3% | 0,593 | 0,5207 | 0,4832 | −0,0375 | 2% | +0,0395 |
| 2 | 0,4 a 0,6 | 8,2% | 0,592 | 0,5643 | 0,5337 | −0,0306 | 9% | +0,0011 |
| 2 | 0,6 a 0,8 | 40,7% | 0,727 | 0,4777 | 0,4445 | −0,0332 | 50% | −0,0110 |
| 2 | 0,8 a 1,0 | 47,4% | 0,854 | 0,3263 | 0,3039 | −0,0224 | 40% | −0,0070 |
| 2 | sem histórico | 1,9% | 0,792 | 0,4552 | 0,4788 | +0,0235 | −2% | +0,0206 |
| 3 | 0,0 a 0,2 | 0,4% | 0,506 | 0,5136 | 0,4579 | −0,0557 | 1% | +0,0911 |
| 3 | 0,2 a 0,4 | 1,3% | 0,657 | 0,5419 | 0,4907 | −0,0512 | 3% | +0,0290 |
| 3 | 0,4 a 0,6 | 11,4% | 0,595 | 0,5776 | 0,5403 | −0,0373 | 19% | −0,0113 |
| 3 | 0,6 a 0,8 | 43,1% | 0,752 | 0,4695 | 0,4430 | −0,0265 | 50% | −0,0120 |
| 3 | 0,8 a 1,0 | 43,4% | 0,874 | 0,3135 | 0,2991 | −0,0145 | 27% | −0,0076 |
| 3 | sem histórico | 0,3% | 0,804 | 0,4456 | 0,4413 | −0,0043 | 0% | −0,0094 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | atingida (denominador mais de 10% acima) | 6,0% | 0,749 | 0,5006 | 0,4682 | −0,0325 | 9% | +0,0064 |
| 1 | não atingida | 93,9% | 0,780 | 0,4316 | 0,4118 | −0,0198 | 91% | −0,0060 |
| 1 | sem histórico | 0,1% | 0,747 | 0,5221 | 0,5227 | +0,0006 | −0% | −0,0087 |
| 2 | atingida (denominador mais de 10% acima) | 6,1% | 0,761 | 0,4556 | 0,4459 | −0,0097 | 2% | +0,0419 |
| 2 | não atingida | 92,0% | 0,775 | 0,4096 | 0,3806 | −0,0290 | 100% | −0,0101 |
| 2 | sem histórico | 1,9% | 0,792 | 0,4552 | 0,4788 | +0,0235 | −2% | +0,0206 |
| 3 | atingida (denominador mais de 10% acima) | 11,1% | 0,786 | 0,4472 | 0,4226 | −0,0245 | 12% | +0,0199 |
| 3 | não atingida | 88,6% | 0,784 | 0,4111 | 0,3884 | −0,0228 | 88% | −0,0126 |
| 3 | sem histórico | 0,3% | 0,804 | 0,4456 | 0,4413 | −0,0043 | 0% | −0,0094 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 30 dias ou mais | 98,8% | 0,778 | 0,4352 | 0,4148 | −0,0205 | 99% | −0,0053 |
| 1 | menos de 30 dias em exercício | 1,2% | 0,759 | 0,4881 | 0,4638 | −0,0242 | 1% | −0,0034 |
| 2 | 30 dias ou mais | 98,0% | 0,775 | 0,4123 | 0,3854 | −0,0270 | 99% | −0,0067 |
| 2 | menos de 30 dias em exercício | 2,0% | 0,774 | 0,4581 | 0,4401 | −0,0180 | 1% | +0,0095 |
| 3 | 30 dias ou mais | 98,6% | 0,785 | 0,4149 | 0,3919 | −0,0230 | 99% | −0,0092 |
| 3 | menos de 30 dias em exercício | 1,4% | 0,784 | 0,4375 | 0,4194 | −0,0181 | 1% | +0,0050 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2021 | 60,0% | 0,804 | 0,4201 | 0,3988 | −0,0213 | 62% | −0,0097 |
| 1 | 2022 | 40,0% | 0,738 | 0,4595 | 0,4402 | −0,0193 | 38% | +0,0014 |
| 2 | 2023 | 52,2% | 0,777 | 0,4092 | 0,3841 | −0,0251 | 49% | −0,0025 |
| 2 | 2024 | 47,8% | 0,773 | 0,4176 | 0,3890 | −0,0286 | 51% | −0,0106 |
| 3 | 2025 | 71,2% | 0,773 | 0,4132 | 0,3866 | −0,0266 | 83% | −0,0122 |
| 3 | 2026 | 28,8% | 0,813 | 0,4202 | 0,4063 | −0,0139 | 17% | −0,0012 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | destaque | 23,7% | 0,792 | 0,4019 | 0,3727 | −0,0293 | 34% | −0,0123 |
| 1 | emenda | 22,3% | 0,762 | 0,4290 | 0,4007 | −0,0283 | 31% | −0,0033 |
| 1 | nao_identificado | 4,8% | 0,781 | 0,4159 | 0,4011 | −0,0148 | 3% | +0,0096 |
| 1 | outro | 2,1% | 0,810 | 0,4405 | 0,4284 | −0,0121 | 1% | −0,0048 |
| 1 | requerimento | 35,3% | 0,766 | 0,4709 | 0,4572 | −0,0137 | 24% | −0,0073 |
| 1 | texto_base | 11,8% | 0,808 | 0,4194 | 0,4069 | −0,0126 | 7% | +0,0049 |
| 2 | destaque | 16,3% | 0,803 | 0,3570 | 0,3139 | −0,0431 | 26% | −0,0172 |
| 2 | emenda | 15,8% | 0,780 | 0,3831 | 0,3438 | −0,0393 | 23% | −0,0116 |
| 2 | nao_identificado | 1,1% | 0,737 | 0,4495 | 0,4079 | −0,0416 | 2% | +0,0026 |
| 2 | outro | 1,6% | 0,696 | 0,4368 | 0,3951 | −0,0417 | 2% | −0,0250 |
| 2 | requerimento | 50,3% | 0,759 | 0,4503 | 0,4346 | −0,0158 | 30% | −0,0005 |
| 2 | texto_base | 15,1% | 0,804 | 0,3769 | 0,3468 | −0,0301 | 17% | −0,0072 |
| 3 | destaque | 20,0% | 0,788 | 0,3823 | 0,3489 | −0,0334 | 29% | −0,0156 |
| 3 | emenda | 7,1% | 0,783 | 0,3971 | 0,3732 | −0,0239 | 7% | −0,0169 |
| 3 | nao_identificado | 2,6% | 0,786 | 0,3731 | 0,3585 | −0,0146 | 2% | −0,0115 |
| 3 | outro | 1,3% | 0,766 | 0,3846 | 0,3525 | −0,0321 | 2% | −0,0248 |
| 3 | requerimento | 49,5% | 0,772 | 0,4423 | 0,4261 | −0,0162 | 35% | −0,0042 |
| 3 | texto_base | 19,4% | 0,815 | 0,3945 | 0,3652 | −0,0294 | 25% | −0,0102 |

Tipo de proposição, só os tipos com 5% das linhas ou mais:

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MPV | 29,1% | 0,742 | 0,4641 | 0,4391 | −0,0250 | 35% | −0,0059 |
| 1 | PEC | 16,4% | 0,854 | 0,3607 | 0,3381 | −0,0226 | 18% | −0,0112 |
| 1 | PL | 35,5% | 0,769 | 0,4488 | 0,4311 | −0,0177 | 31% | −0,0039 |
| 1 | PLP | 11,3% | 0,778 | 0,4247 | 0,4009 | −0,0238 | 13% | −0,0019 |
| 1 | REQ | 5,7% | 0,809 | 0,4322 | 0,4197 | −0,0124 | 3% | −0,0048 |
| 2 | MPV | 8,1% | 0,700 | 0,4674 | 0,4274 | −0,0400 | 12% | −0,0129 |
| 2 | PEC | 10,3% | 0,871 | 0,3111 | 0,2748 | −0,0363 | 14% | −0,0106 |
| 2 | PL | 53,2% | 0,755 | 0,4309 | 0,4006 | −0,0303 | 60% | −0,0093 |
| 2 | PLP | 14,9% | 0,817 | 0,3677 | 0,3514 | −0,0163 | 9% | +0,0025 |
| 2 | REQ | 10,7% | 0,771 | 0,4493 | 0,4352 | −0,0141 | 6% | −0,0032 |
| 3 | PDL | 5,3% | 0,739 | 0,4731 | 0,4527 | −0,0203 | 5% | −0,0133 |
| 3 | PEC | 9,3% | 0,883 | 0,3184 | 0,2872 | −0,0312 | 13% | −0,0150 |
| 3 | PL | 57,4% | 0,762 | 0,4287 | 0,4045 | −0,0241 | 60% | −0,0107 |
| 3 | PLP | 15,2% | 0,812 | 0,4023 | 0,3815 | −0,0208 | 14% | −0,0039 |

Partido, só os partidos com 5% das linhas ou mais:

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | MDB | 6,8% | 0,715 | 0,4954 | 0,4695 | −0,0259 | 9% | −0,0018 |
| 1 | PL | 10,3% | 0,765 | 0,4450 | 0,4228 | −0,0221 | 11% | −0,0029 |
| 1 | PP | 8,9% | 0,726 | 0,4791 | 0,4510 | −0,0281 | 12% | −0,0075 |
| 1 | PSB | 5,5% | 0,796 | 0,4259 | 0,4122 | −0,0137 | 4% | −0,0063 |
| 1 | PSD | 7,5% | 0,757 | 0,4774 | 0,4597 | −0,0177 | 6% | −0,0029 |
| 1 | PSDB | 5,7% | 0,772 | 0,4540 | 0,4371 | −0,0169 | 5% | −0,0003 |
| 1 | PSL | 6,7% | 0,861 | 0,3225 | 0,3057 | −0,0167 | 5% | −0,0037 |
| 1 | PT | 10,5% | 0,810 | 0,4157 | 0,3927 | −0,0230 | 12% | −0,0143 |
| 1 | REPUBLICANOS | 6,9% | 0,795 | 0,4237 | 0,4060 | −0,0176 | 6% | −0,0022 |
| 2 | MDB | 8,5% | 0,729 | 0,4613 | 0,4270 | −0,0343 | 11% | −0,0119 |
| 2 | PL | 18,7% | 0,716 | 0,4527 | 0,4097 | −0,0431 | 30% | −0,0181 |
| 2 | PP | 9,7% | 0,774 | 0,4166 | 0,3941 | −0,0225 | 8% | −0,0026 |
| 2 | PSD | 8,5% | 0,759 | 0,4487 | 0,4262 | −0,0225 | 7% | −0,0042 |
| 2 | PT | 13,3% | 0,836 | 0,3842 | 0,3734 | −0,0108 | 5% | +0,0059 |
| 2 | REPUBLICANOS | 8,2% | 0,822 | 0,3717 | 0,3532 | −0,0185 | 6% | +0,0007 |
| 2 | UNIAO | 11,5% | 0,769 | 0,4081 | 0,3835 | −0,0246 | 11% | −0,0060 |
| 3 | MDB | 8,2% | 0,702 | 0,4950 | 0,4622 | −0,0327 | 12% | −0,0198 |
| 3 | PL | 17,6% | 0,795 | 0,3925 | 0,3723 | −0,0201 | 15% | −0,0043 |
| 3 | PP | 9,6% | 0,746 | 0,4313 | 0,4069 | −0,0244 | 10% | −0,0108 |
| 3 | PSD | 9,0% | 0,752 | 0,4755 | 0,4517 | −0,0238 | 9% | −0,0101 |
| 3 | PT | 13,0% | 0,835 | 0,3929 | 0,3765 | −0,0164 | 9% | −0,0075 |
| 3 | REPUBLICANOS | 8,6% | 0,795 | 0,3996 | 0,3719 | −0,0277 | 10% | −0,0063 |
| 3 | UNIAO | 11,2% | 0,778 | 0,4172 | 0,3937 | −0,0235 | 11% | −0,0072 |

Hora da abertura. Não há variável de hora nem de sessão virtual no contrato, e todas as votações são de "Sessão Deliberativa" na tabela de sessões. Descrevi pela hora do primeiro voto, em cinco faixas: o candidato é melhor que a referência em todas, nas três rodadas, de −0,0042 (6h a 14h, rodada 1) a −0,0415 (21h a 24h, rodada 2). As votações abertas entre 21h e 24h têm de 17% a 27% das linhas e de 28% a 42% do ganho.

Taxa de registro da votação. É descritivo: o grupo é definido pelo desfecho.

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | cheia (>= 0,85) | 24,9% | 0,895 | 0,3107 | 0,2765 | −0,0342 | 41% | −0,0183 |
| 1 | esvaziada (< 0,70) | 22,3% | 0,631 | 0,5801 | 0,5682 | −0,0119 | 13% | −0,0007 |
| 1 | intermediária | 52,8% | 0,785 | 0,4338 | 0,4160 | −0,0178 | 46% | −0,0011 |
| 2 | cheia (>= 0,85) | 21,0% | 0,897 | 0,2853 | 0,2725 | −0,0128 | 10% | +0,0039 |
| 2 | esvaziada (< 0,70) | 20,5% | 0,623 | 0,5690 | 0,5135 | −0,0555 | 43% | −0,0298 |
| 2 | intermediária | 58,5% | 0,784 | 0,4047 | 0,3830 | −0,0217 | 47% | −0,0019 |
| 3 | cheia (>= 0,85) | 22,8% | 0,890 | 0,3085 | 0,2870 | −0,0216 | 21% | +0,0013 |
| 3 | esvaziada (< 0,70) | 15,4% | 0,630 | 0,5811 | 0,5501 | −0,0309 | 21% | −0,0380 |
| 3 | intermediária | 61,8% | 0,784 | 0,4134 | 0,3920 | −0,0214 | 58% | −0,0056 |

**Em H3.**

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | demais | 85,5% | 0,782 | 0,4130 | 0,3825 | −0,0305 | 100% | −0,0143 |
| 1 | primeira do dia | 14,5% | 0,752 | 0,5312 | 0,5314 | +0,0001 | −0% | +0,0020 |
| 2 | demais | 78,3% | 0,779 | 0,3679 | 0,3330 | −0,0349 | 90% | −0,0133 |
| 2 | primeira do dia | 21,7% | 0,760 | 0,5225 | 0,5081 | −0,0145 | 10% | −0,0100 |
| 3 | demais | 77,6% | 0,786 | 0,3904 | 0,3648 | −0,0256 | 96% | −0,0101 |
| 3 | primeira do dia | 22,4% | 0,780 | 0,5015 | 0,4974 | −0,0041 | 4% | +0,0045 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Liberado | 1,0% | 0,808 | 0,4201 | 0,3962 | −0,0239 | 1% | −0,0099 |
| 1 | Não | 40,8% | 0,778 | 0,4401 | 0,4099 | −0,0301 | 47% | −0,0162 |
| 1 | Obstrução | 1,5% | 0,183 | 0,4688 | 0,4214 | −0,0474 | 3% | −0,0590 |
| 1 | Sim | 50,6% | 0,800 | 0,4139 | 0,3905 | −0,0234 | 45% | −0,0083 |
| 1 | nenhuma | 6,1% | 0,735 | 0,4902 | 0,4742 | −0,0161 | 4% | −0,0025 |
| 2 | Liberado | 7,7% | 0,778 | 0,4192 | 0,3795 | −0,0396 | 10% | −0,0203 |
| 2 | Não | 32,5% | 0,788 | 0,4110 | 0,3829 | −0,0282 | 30% | −0,0098 |
| 2 | Obstrução | 2,9% | 0,178 | 0,4074 | 0,3654 | −0,0421 | 4% | −0,0253 |
| 2 | Sim | 52,7% | 0,806 | 0,3850 | 0,3555 | −0,0295 | 51% | −0,0114 |
| 2 | nenhuma | 4,2% | 0,685 | 0,4994 | 0,4640 | −0,0354 | 5% | −0,0254 |
| 3 | Liberado | 4,7% | 0,765 | 0,4595 | 0,4399 | −0,0196 | 4% | −0,0021 |
| 3 | Não | 16,2% | 0,813 | 0,4007 | 0,3799 | −0,0208 | 16% | −0,0088 |
| 3 | Obstrução | 0,3% | 0,162 | 1,0387 | 0,4382 | −0,6004 | 9% | −0,7233 |
| 3 | Sim | 31,1% | 0,822 | 0,3905 | 0,3661 | −0,0244 | 37% | −0,0085 |
| 3 | nenhuma | 47,7% | 0,756 | 0,4278 | 0,4131 | −0,0147 | 34% | −0,0009 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | menos da metade | 4,9% | 0,533 | 0,6574 | 0,6134 | −0,0440 | 8% | −0,0194 |
| 1 | metade ou mais | 28,2% | 0,798 | 0,4785 | 0,4532 | −0,0253 | 27% | −0,0092 |
| 1 | nenhuma | 9,0% | 0,251 | 0,6647 | 0,5204 | −0,1443 | 50% | −0,0628 |
| 1 | primeira do dia | 14,5% | 0,752 | 0,5312 | 0,5314 | +0,0001 | −0% | +0,0020 |
| 1 | todas | 43,4% | 0,910 | 0,2908 | 0,2820 | −0,0088 | 15% | −0,0069 |
| 2 | menos da metade | 3,7% | 0,495 | 0,5511 | 0,5169 | −0,0342 | 4% | −0,0241 |
| 2 | metade ou mais | 18,4% | 0,805 | 0,4684 | 0,4377 | −0,0307 | 18% | −0,0106 |
| 2 | nenhuma | 10,7% | 0,202 | 0,6018 | 0,4273 | −0,1745 | 61% | −0,0755 |
| 2 | primeira do dia | 21,7% | 0,760 | 0,5225 | 0,5081 | −0,0145 | 10% | −0,0100 |
| 2 | todas | 45,6% | 0,926 | 0,2582 | 0,2541 | −0,0041 | 6% | +0,0010 |
| 3 | menos da metade | 3,2% | 0,471 | 0,6387 | 0,5902 | −0,0485 | 7% | −0,0225 |
| 3 | metade ou mais | 19,2% | 0,769 | 0,5152 | 0,4782 | −0,0370 | 34% | −0,0164 |
| 3 | nenhuma | 9,1% | 0,252 | 0,6069 | 0,4798 | −0,1271 | 55% | −0,0759 |
| 3 | primeira do dia | 22,4% | 0,780 | 0,5015 | 0,4974 | −0,0041 | 4% | +0,0045 |
| 3 | todas | 46,2% | 0,919 | 0,2792 | 0,2798 | +0,0006 | −1% | +0,0062 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | atingida (denominador mais de 10% acima) | 6,0% | 0,749 | 0,4877 | 0,4598 | −0,0279 | 6% | −0,0016 |
| 1 | não atingida | 93,9% | 0,780 | 0,4264 | 0,4004 | −0,0260 | 94% | −0,0126 |
| 1 | sem histórico | 0,1% | 0,747 | 0,5157 | 0,5043 | −0,0114 | 0% | −0,0056 |
| 2 | atingida (denominador mais de 10% acima) | 6,1% | 0,761 | 0,4463 | 0,4268 | −0,0194 | 4% | +0,0266 |
| 2 | não atingida | 92,0% | 0,775 | 0,3974 | 0,3659 | −0,0315 | 95% | −0,0153 |
| 2 | sem histórico | 1,9% | 0,792 | 0,4572 | 0,4391 | −0,0181 | 1% | −0,0070 |
| 3 | atingida (denominador mais de 10% acima) | 11,1% | 0,786 | 0,4472 | 0,4346 | −0,0126 | 7% | +0,0318 |
| 3 | não atingida | 88,6% | 0,784 | 0,4111 | 0,3893 | −0,0218 | 93% | −0,0117 |
| 3 | sem histórico | 0,3% | 0,804 | 0,4456 | 0,4387 | −0,0069 | 0% | −0,0120 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2021 | 60,0% | 0,804 | 0,4111 | 0,3885 | −0,0227 | 52% | −0,0124 |
| 1 | 2022 | 40,0% | 0,738 | 0,4587 | 0,4275 | −0,0311 | 48% | −0,0112 |
| 2 | 2023 | 52,2% | 0,777 | 0,3942 | 0,3636 | −0,0306 | 52% | −0,0114 |
| 2 | 2024 | 47,8% | 0,773 | 0,4095 | 0,3791 | −0,0303 | 48% | −0,0138 |
| 3 | 2025 | 71,2% | 0,773 | 0,4132 | 0,3924 | −0,0208 | 71% | −0,0064 |
| 3 | 2026 | 28,8% | 0,813 | 0,4202 | 0,3995 | −0,0207 | 29% | −0,0080 |

| Rodada | Grupo | Parcela das linhas | Registro | Referência | Candidato | Diferença | Parcela do ganho | Diferença para a régua mais dura da lista |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | cheia (>= 0,85) | 24,9% | 0,895 | 0,3005 | 0,2658 | −0,0347 | 33% | −0,0244 |
| 1 | esvaziada (< 0,70) | 22,3% | 0,631 | 0,5667 | 0,5376 | −0,0291 | 25% | −0,0109 |
| 1 | intermediária | 52,8% | 0,785 | 0,4334 | 0,4127 | −0,0207 | 42% | −0,0064 |
| 2 | cheia (>= 0,85) | 21,0% | 0,897 | 0,2838 | 0,2564 | −0,0274 | 19% | −0,0169 |
| 2 | esvaziada (< 0,70) | 20,5% | 0,623 | 0,5173 | 0,4730 | −0,0442 | 30% | −0,0257 |
| 2 | intermediária | 58,5% | 0,784 | 0,4033 | 0,3765 | −0,0268 | 51% | −0,0064 |
| 3 | cheia (>= 0,85) | 22,8% | 0,890 | 0,3085 | 0,2923 | −0,0162 | 18% | +0,0066 |
| 3 | esvaziada (< 0,70) | 15,4% | 0,630 | 0,5811 | 0,5268 | −0,0543 | 40% | −0,0614 |
| 3 | intermediária | 61,8% | 0,784 | 0,4134 | 0,3993 | −0,0141 | 42% | +0,0017 |

**Retirada de blocos de variáveis** (evidência de revisão; árvores rasas reajustadas sem o bloco; os blocos foram fixados antes de medir, salvo o dos pesos, que o pedido de revisão indicou). "Sobra do ganho" é contra a referência do ciclo.

| Horizonte | Caso | Rodada | Log loss | Diferença para a referência do ciclo | Intervalo | Veredito | Sobra do ganho | Diferença para a régua mais dura da lista | Intervalo | Diferença para o candidato inteiro | Intervalo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | sem o dia do deputado [23 variáveis] | 1 | 0,4516 | +0,0157 | [+0,0105; +0,0212] | não vence | −77% | +0,0310 | [+0,0242; +0,0380] | +0,0363 | [+0,0309; +0,0420] |
| H2 | sem o dia do deputado [23 variáveis] | 2 | 0,4417 | +0,0284 | [+0,0204; +0,0370] | não vence | −106% | +0,0488 | [+0,0416; +0,0566] | +0,0552 | [+0,0482; +0,0623] |
| H2 | sem o dia do deputado [23 variáveis] | 3 | 0,4343 | +0,0190 | [+0,0139; +0,0242] | não vence | −83% | +0,0329 | [+0,0273; +0,0391] | +0,0419 | [+0,0365; +0,0476] |
| H2 | sem o dia da Casa [24 variáveis] | 1 | 0,4249 | −0,0110 | [−0,0134; −0,0084] | vence sem relevância | 53% | +0,0043 | [+0,0014; +0,0071] | +0,0095 | [+0,0075; +0,0115] |
| H2 | sem o dia da Casa [24 variáveis] | 2 | 0,3985 | −0,0147 | [−0,0192; −0,0102] | vence sem relevância | 55% | +0,0057 | [+0,0029; +0,0085] | +0,0120 | [+0,0089; +0,0149] |
| H2 | sem o dia da Casa [24 variáveis] | 3 | 0,4047 | −0,0106 | [−0,0137; −0,0069] | vence sem relevância | 46% | +0,0033 | [+0,0013; +0,0054] | +0,0123 | [+0,0092; +0,0158] |
| H2 | sem o dia (deputado e Casa) [20 variáveis] | 1 | 0,4514 | +0,0155 | [+0,0107; +0,0209] | não vence | −75% | +0,0307 | [+0,0243; +0,0374] | +0,0360 | [+0,0309; +0,0418] |
| H2 | sem o dia (deputado e Casa) [20 variáveis] | 2 | 0,4453 | +0,0320 | [+0,0235; +0,0407] | não vence | −120% | +0,0525 | [+0,0449; +0,0600] | +0,0588 | [+0,0520; +0,0657] |
| H2 | sem o dia (deputado e Casa) [20 variáveis] | 3 | 0,4364 | +0,0212 | [+0,0159; +0,0265] | não vence | −93% | +0,0351 | [+0,0296; +0,0410] | +0,0441 | [+0,0384; +0,0498] |
| H2 | sem o histórico de presença [25 variáveis] | 1 | 0,4218 | −0,0141 | [−0,0176; −0,0103] | vence sem relevância | 69% | +0,0012 | [−0,0022; +0,0044] | +0,0064 | [+0,0052; +0,0077] |
| H2 | sem o histórico de presença [25 variáveis] | 2 | 0,4131 | −0,0002 | [−0,0091; +0,0096] | não vence | 1% | +0,0203 | [+0,0134; +0,0280] | +0,0266 | [+0,0228; +0,0309] |
| H2 | sem o histórico de presença [25 variáveis] | 3 | 0,4016 | −0,0136 | [−0,0179; −0,0094] | vence sem relevância | 59% | +0,0003 | [−0,0042; +0,0047] | +0,0093 | [+0,0078; +0,0109] |
| H2 | sem o partido [21 variáveis] | 1 | 0,4142 | −0,0217 | [−0,0249; −0,0180] | vence sem relevância | 106% | −0,0064 | [−0,0094; −0,0034] | −0,0011 | [−0,0017; −0,0006] |
| H2 | sem o partido [21 variáveis] | 2 | 0,3867 | −0,0266 | [−0,0321; −0,0206] | vence com relevância | 99% | −0,0062 | [−0,0097; −0,0023] | +0,0002 | [−0,0004; +0,0008] |
| H2 | sem o partido [21 variáveis] | 3 | 0,3920 | −0,0232 | [−0,0269; −0,0196] | vence com relevância | 101% | −0,0093 | [−0,0127; −0,0059] | −0,0003 | [−0,0006; +0,0001] |
| H2 | sem a matéria [17 variáveis] | 1 | 0,4154 | −0,0205 | [−0,0241; −0,0167] | vence sem relevância | 100% | −0,0052 | [−0,0081; −0,0023] | +0,0001 | [−0,0035; +0,0034] |
| H2 | sem a matéria [17 variáveis] | 2 | 0,3907 | −0,0226 | [−0,0288; −0,0161] | vence com relevância | 84% | −0,0022 | [−0,0066; +0,0028] | +0,0042 | [+0,0009; +0,0079] |
| H2 | sem a matéria [17 variáveis] | 3 | 0,3963 | −0,0189 | [−0,0221; −0,0155] | vence sem relevância | 83% | −0,0050 | [−0,0078; −0,0018] | +0,0040 | [+0,0020; +0,0060] |
| H2 | só dia e histórico de presença (6 variáveis) [6 variáveis] | 1 | 0,4166 | −0,0193 | [−0,0227; −0,0158] | vence sem relevância | 94% | −0,0040 | [−0,0065; −0,0015] | +0,0013 | [−0,0019; +0,0043] |
| H2 | só dia e histórico de presença (6 variáveis) [6 variáveis] | 2 | 0,3866 | −0,0267 | [−0,0321; −0,0209] | vence com relevância | 100% | −0,0063 | [−0,0100; −0,0022] | +0,0001 | [−0,0028; +0,0032] |
| H2 | só dia e histórico de presença (6 variáveis) [6 variáveis] | 3 | 0,3957 | −0,0196 | [−0,0227; −0,0164] | vence sem relevância | 85% | −0,0057 | [−0,0086; −0,0025] | +0,0033 | [+0,0018; +0,0049] |

| Horizonte | Caso | Rodada | Log loss | Diferença para a referência do ciclo | Intervalo | Veredito | Sobra do ganho | Diferença para a régua mais dura da lista | Intervalo | Diferença para o candidato inteiro | Intervalo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H3 | sem as 8 variáveis de H3 [27 variáveis] | 1 | 0,4153 | −0,0148 | [−0,0198; −0,0097] | vence sem relevância | 57% | −0,0007 | [−0,0043; +0,0035] | +0,0112 | [+0,0075; +0,0150] |
| H3 | sem as 8 variáveis de H3 [27 variáveis] | 2 | 0,3865 | −0,0150 | [−0,0222; −0,0077] | vence sem relevância | 49% | +0,0029 | [−0,0027; +0,0085] | +0,0154 | [+0,0107; +0,0206] |
| H3 | sem as 8 variáveis de H3 [27 variáveis] | 3 | 0,3923 | −0,0229 | [−0,0265; −0,0193] | vence com relevância | 110% | −0,0090 | [−0,0124; −0,0055] | −0,0022 | [−0,0054; +0,0015] |
| H3 | sem orientacao_do_partido [34 variáveis] | 1 | 0,4063 | −0,0238 | [−0,0279; −0,0197] | vence com relevância | 91% | −0,0097 | [−0,0128; −0,0067] | +0,0022 | [+0,0004; +0,0042] |
| H3 | sem orientacao_do_partido [34 variáveis] | 2 | 0,3736 | −0,0279 | [−0,0331; −0,0229] | vence com relevância | 92% | −0,0100 | [−0,0138; −0,0064] | +0,0025 | [+0,0008; +0,0043] |
| H3 | sem orientacao_do_partido [34 variáveis] | 3 | 0,4026 | −0,0126 | [−0,0174; −0,0077] | vence sem relevância | 61% | +0,0013 | [−0,0036; +0,0063] | +0,0081 | [+0,0058; +0,0106] |
| H3 | sem peso_sim e peso_nao [33 variáveis] | 1 | 0,4029 | −0,0273 | [−0,0308; −0,0237] | vence com relevância | 105% | −0,0131 | [−0,0157; −0,0105] | −0,0012 | [−0,0022; −0,0001] |
| H3 | sem peso_sim e peso_nao [33 variáveis] | 2 | 0,3712 | −0,0303 | [−0,0346; −0,0262] | vence com relevância | 99% | −0,0124 | [−0,0153; −0,0094] | +0,0002 | [−0,0009; +0,0013] |
| H3 | sem peso_sim e peso_nao [33 variáveis] | 3 | 0,3894 | −0,0259 | [−0,0301; −0,0218] | vence sem relevância | 124% | −0,0119 | [−0,0168; −0,0075] | −0,0051 | [−0,0067; −0,0034] |
| H3 | sem as orientações de governo e oposição e os pesos [31 variáveis] | 1 | 0,4049 | −0,0252 | [−0,0286; −0,0214] | vence com relevância | 97% | −0,0111 | [−0,0137; −0,0082] | +0,0009 | [−0,0003; +0,0021] |
| H3 | sem as orientações de governo e oposição e os pesos [31 variáveis] | 2 | 0,3722 | −0,0293 | [−0,0338; −0,0251] | vence com relevância | 96% | −0,0115 | [−0,0143; −0,0084] | +0,0011 | [−0,0000; +0,0024] |
| H3 | sem as orientações de governo e oposição e os pesos [31 variáveis] | 3 | 0,3922 | −0,0230 | [−0,0272; −0,0188] | vence sem relevância | 111% | −0,0091 | [−0,0139; −0,0047] | −0,0022 | [−0,0036; −0,0007] |

- Sem as variáveis do dia do deputado não há ganho: as árvores perdem para a P3 nas três rodadas.
- Sem as do dia da Casa (número de encerradas, taxa de Sim do dia, posição) sobra metade, e as árvores perdem para a régua mais dura da lista.
- Sem o histórico de presença, a rodada 2 fica sem ganho.
- Sem o partido nada muda. Sem a matéria (tipo, origem, objeto, autor) sobra de 83% a 100%.

## 7. As réguas mais duras

Molde das regras P: grupos só com o que era público no corte; probabilidade do grupo igual à frequência de registro no treino da rodada, somando 1 e 1; grupo sem linha no treino desce (`p05_reguas.py`, `p09_regua_posterior.py`).

**A lista, escrita antes de medir qualquer uma** (`reguas-antes-de-medir.md`):

| Régua | Horizonte | Grupos | Primeira votação do dia | Grupo que o treino não viu |
| --- | --- | --- | --- | --- |
| A. Taxa do dia | H2 | (taxa do dia × última do dia: 6) × histórico do contrato (6) = 36 | P2 | P3 |
| B. P3 com histórico em exercício | H2 | última do dia (2) × histórico em exercício (6) = 12 | Histórico em exercício em 10 faixas; sem ele, P1 | P3 |
| C. A com histórico em exercício | H2 | 6 × 6 = 36 | Como na B | B |
| D. C com o objeto | H2 | C × objeto (6) = 216 | Como na B | C |
| E. C com o alinhamento do partido ao Governo | H2 | C × alinhamento (6) = 216 | Como na B | C |
| B3. P5 com histórico em exercício | H3 | orientação (4) × última do dia (3) × histórico em exercício (6) = 72 | – | P4 |
| F3. C com a orientação | H3 | orientação (4) × (taxa do dia × última: 6, mais "primeira do dia") × histórico em exercício (6) = 168 | – | B3 |

- **Taxa do dia:** `dep_dia_votos / dia_votacoes_encerradas`, em quatro valores: nenhuma; menos da metade; metade ou mais, mas não todas; todas.
- **Histórico em exercício:** entre as votações encerradas antes da abertura em que o deputado tinha linha, a parcela em que registrou Sim ou Não; mínimo de 20; cinco faixas iguais mais "sem histórico".
- Em H3 valem também as réguas de H2.

**As duas posteriores**, montadas depois de ver a decomposição e as retiradas: G e G3 (achado 2).

**Log loss de cada régua e dos candidatos**

| Horizonte | Rodada | P3 | P5 | A | B | C | D | E | B3 | F3 | Mais dura da lista | G (posterior) | G3 (posterior) | Árvores rasas | Árvores |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | 0,4359 | – | 0,4216 | 0,4345 | 0,4208 | 0,4223 | 0,4206 | – | – | E | 0,4134 | – | 0,4153 | 0,4200 |
| H2 | 2 | 0,4132 | – | 0,3951 | 0,4108 | 0,3931 | 0,3928 | 0,3964 | – | – | D | 0,3859 | – | 0,3865 | 0,3879 |
| H2 | 3 | 0,4152 | – | 0,4052 | 0,4113 | 0,4020 | 0,4013 | 0,4024 | – | – | D | 0,3936 | – | 0,3923 | 0,3926 |
| H3 | 1 | 0,4359 | 0,4301 | 0,4216 | 0,4345 | 0,4208 | 0,4223 | 0,4206 | 0,4294 | 0,4160 | F3 | 0,4134 | 0,4083 | 0,4041 | 0,4108 |
| H3 | 2 | 0,4132 | 0,4015 | 0,3951 | 0,4108 | 0,3931 | 0,3928 | 0,3964 | 0,3993 | 0,3836 | F3 | 0,3859 | 0,3777 | 0,3710 | 0,3726 |
| H3 | 3 | 0,4152 | 0,4161 | 0,4052 | 0,4113 | 0,4020 | 0,4013 | 0,4024 | 0,4116 | 0,4015 | D | 0,3936 | 0,3932 | 0,3945 | 0,3955 |

Contra a referência do ciclo, cada régua da lista sozinha já tem intervalo todo abaixo de zero nas três rodadas de H2. A redução é de 3,3%, 4,4% e 2,4% na A; 0,3%, 0,6% e 0,9% na B; 3,5%, 4,9% e 3,2% na C; 3,1%, 4,9% e 3,4% na D; 3,5%, 4,1% e 3,1% na E. Em H3, a F3 reduz 3,3%, 4,5% e 3,3%, e a B3, 0,2%, 0,5% e 0,9%.

**Árvores rasas contra cada régua da lista.** Em negrito, a mais dura da rodada e do horizonte.

| Horizonte | Rodada | Régua | Régua | Candidato | Diferença | Intervalo | Redução | Calibração: candidato e régua | Veredito | Sobra do ganho declarado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | P3 (referência do ciclo) | 0,4359 | 0,4153 | −0,0205 | [−0,0238; −0,0170] | 4,71% | 0,018 e 0,010 | vence sem relevância | 100% |
| H2 | 1 | A | 0,4216 | 0,4153 | −0,0063 | [−0,0091; −0,0033] | 1,49% | 0,018 e 0,010 | vence sem relevância | 31% |
| H2 | 1 | B | 0,4345 | 0,4153 | −0,0191 | [−0,0224; −0,0156] | 4,41% | 0,018 e 0,011 | vence sem relevância | 93% |
| H2 | 1 | C | 0,4208 | 0,4153 | −0,0054 | [−0,0083; −0,0025] | 1,29% | 0,018 e 0,012 | vence sem relevância | 27% |
| H2 | 1 | D | 0,4223 | 0,4153 | −0,0070 | [−0,0094; −0,0042] | 1,65% | 0,018 e 0,016 | vence sem relevância | 34% |
| H2 | 1 | **E** | 0,4206 | 0,4153 | −0,0053 | [−0,0084; −0,0023] | 1,26% | 0,018 e 0,012 | vence sem relevância | 26% |
| H2 | 2 | P3 (referência do ciclo) | 0,4132 | 0,3865 | −0,0268 | [−0,0323; −0,0206] | 6,48% | 0,027 e 0,028 | vence com relevância | 100% |
| H2 | 2 | A | 0,3951 | 0,3865 | −0,0086 | [−0,0127; −0,0043] | 2,19% | 0,027 e 0,020 | vence sem relevância | 32% |
| H2 | 2 | B | 0,4108 | 0,3865 | −0,0243 | [−0,0300; −0,0179] | 5,91% | 0,027 e 0,031 | vence com relevância | 91% |
| H2 | 2 | C | 0,3931 | 0,3865 | −0,0066 | [−0,0109; −0,0021] | 1,68% | 0,027 e 0,019 | vence sem relevância | 25% |
| H2 | 2 | **D** | 0,3928 | 0,3865 | −0,0064 | [−0,0101; −0,0024] | 1,62% | 0,027 e 0,022 | vence sem relevância | 24% |
| H2 | 2 | E | 0,3964 | 0,3865 | −0,0099 | [−0,0147; −0,0047] | 2,50% | 0,027 e 0,020 | vence sem relevância | 37% |
| H2 | 3 | P3 (referência do ciclo) | 0,4152 | 0,3923 | −0,0229 | [−0,0265; −0,0193] | 5,52% | 0,017 e 0,011 | vence com relevância | 100% |
| H2 | 3 | A | 0,4052 | 0,3923 | −0,0129 | [−0,0162; −0,0095] | 3,18% | 0,017 e 0,007 | vence sem relevância | 56% |
| H2 | 3 | B | 0,4113 | 0,3923 | −0,0190 | [−0,0229; −0,0150] | 4,62% | 0,017 e 0,013 | vence sem relevância | 83% |
| H2 | 3 | C | 0,4020 | 0,3923 | −0,0097 | [−0,0134; −0,0060] | 2,41% | 0,017 e 0,011 | vence sem relevância | 42% |
| H2 | 3 | **D** | 0,4013 | 0,3923 | −0,0090 | [−0,0124; −0,0055] | 2,24% | 0,017 e 0,012 | vence sem relevância | 39% |
| H2 | 3 | E | 0,4024 | 0,3923 | −0,0101 | [−0,0137; −0,0065] | 2,51% | 0,017 e 0,012 | vence sem relevância | 44% |
| H3 | 1 | P5 (referência do ciclo) | 0,4301 | 0,4041 | −0,0261 | [−0,0296; −0,0225] | 6,06% | 0,022 e 0,019 | vence com relevância | 100% |
| H3 | 1 | A | 0,4216 | 0,4041 | −0,0175 | [−0,0222; −0,0130] | 4,16% | 0,022 e 0,010 | vence sem relevância | 67% |
| H3 | 1 | B | 0,4345 | 0,4041 | −0,0304 | [−0,0347; −0,0261] | 6,99% | 0,022 e 0,011 | vence sem relevância | 117% |
| H3 | 1 | C | 0,4208 | 0,4041 | −0,0167 | [−0,0213; −0,0121] | 3,97% | 0,022 e 0,012 | vence sem relevância | 64% |
| H3 | 1 | D | 0,4223 | 0,4041 | −0,0182 | [−0,0223; −0,0141] | 4,31% | 0,022 e 0,016 | vence sem relevância | 70% |
| H3 | 1 | E | 0,4206 | 0,4041 | −0,0165 | [−0,0216; −0,0116] | 3,93% | 0,022 e 0,012 | vence sem relevância | 63% |
| H3 | 1 | B3 | 0,4294 | 0,4041 | −0,0253 | [−0,0290; −0,0218] | 5,90% | 0,022 e 0,022 | vence com relevância | 97% |
| H3 | 1 | **F3** | 0,4160 | 0,4041 | −0,0119 | [−0,0147; −0,0091] | 2,86% | 0,022 e 0,021 | vence sem relevância | 46% |
| H3 | 2 | P5 (referência do ciclo) | 0,4015 | 0,3710 | −0,0305 | [−0,0350; −0,0262] | 7,59% | 0,020 e 0,026 | vence com relevância | 100% |
| H3 | 2 | A | 0,3951 | 0,3710 | −0,0241 | [−0,0310; −0,0174] | 6,09% | 0,020 e 0,020 | vence com relevância | 79% |
| H3 | 2 | B | 0,4108 | 0,3710 | −0,0397 | [−0,0479; −0,0315] | 9,67% | 0,020 e 0,031 | vence com relevância | 130% |
| H3 | 2 | C | 0,3931 | 0,3710 | −0,0220 | [−0,0291; −0,0152] | 5,61% | 0,020 e 0,019 | vence com relevância | 72% |
| H3 | 2 | D | 0,3928 | 0,3710 | −0,0218 | [−0,0285; −0,0154] | 5,55% | 0,020 e 0,022 | vence com relevância | 72% |
| H3 | 2 | E | 0,3964 | 0,3710 | −0,0253 | [−0,0334; −0,0178] | 6,39% | 0,020 e 0,020 | vence com relevância | 83% |
| H3 | 2 | B3 | 0,3993 | 0,3710 | −0,0283 | [−0,0329; −0,0239] | 7,08% | 0,020 e 0,028 | vence com relevância | 93% |
| H3 | 2 | **F3** | 0,3836 | 0,3710 | −0,0126 | [−0,0158; −0,0094] | 3,28% | 0,020 e 0,018 | vence sem relevância | 41% |
| H3 | 3 | P3 (referência do ciclo) | 0,4152 | 0,3945 | −0,0208 | [−0,0254; −0,0161] | 5,00% | 0,036 e 0,011 | vence sem relevância | 100% |
| H3 | 3 | A | 0,4052 | 0,3945 | −0,0108 | [−0,0159; −0,0060] | 2,65% | 0,036 e 0,007 | vence sem relevância | 52% |
| H3 | 3 | B | 0,4113 | 0,3945 | −0,0169 | [−0,0218; −0,0120] | 4,10% | 0,036 e 0,013 | vence sem relevância | 81% |
| H3 | 3 | C | 0,4020 | 0,3945 | −0,0075 | [−0,0129; −0,0026] | 1,87% | 0,036 e 0,011 | vence sem relevância | 36% |
| H3 | 3 | **D** | 0,4013 | 0,3945 | −0,0069 | [−0,0121; −0,0019] | 1,71% | 0,036 e 0,012 | vence sem relevância | 33% |
| H3 | 3 | E | 0,4024 | 0,3945 | −0,0080 | [−0,0132; −0,0030] | 1,98% | 0,036 e 0,012 | vence sem relevância | 38% |
| H3 | 3 | B3 | 0,4116 | 0,3945 | −0,0171 | [−0,0204; −0,0138] | 4,16% | 0,036 e 0,026 | vence sem relevância | 82% |
| H3 | 3 | F3 | 0,4015 | 0,3945 | −0,0070 | [−0,0100; −0,0039] | 1,75% | 0,036 e 0,017 | vence sem relevância | 34% |

**Árvores do ciclo 1 contra cada régua da lista**

| Horizonte | Rodada | Régua | Régua | Candidato | Diferença | Intervalo | Redução | Calibração: candidato e régua | Veredito | Sobra do ganho declarado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | P3 (referência do ciclo) | 0,4359 | 0,4200 | −0,0159 | [−0,0199; −0,0115] | 3,65% | 0,014 e 0,010 | vence sem relevância | 100% |
| H2 | 1 | A | 0,4216 | 0,4200 | −0,0017 | [−0,0054; +0,0022] | 0,39% | 0,014 e 0,010 | não vence | 10% |
| H2 | 1 | B | 0,4345 | 0,4200 | −0,0145 | [−0,0185; −0,0101] | 3,34% | 0,014 e 0,011 | vence sem relevância | 91% |
| H2 | 1 | C | 0,4208 | 0,4200 | −0,0008 | [−0,0045; +0,0031] | 0,20% | 0,014 e 0,012 | não vence | 5% |
| H2 | 1 | D | 0,4223 | 0,4200 | −0,0023 | [−0,0056; +0,0012] | 0,55% | 0,014 e 0,016 | não vence | 15% |
| H2 | 1 | **E** | 0,4206 | 0,4200 | −0,0007 | [−0,0044; +0,0033] | 0,16% | 0,014 e 0,012 | não vence | 4% |
| H2 | 2 | P3 (referência do ciclo) | 0,4132 | 0,3879 | −0,0254 | [−0,0311; −0,0191] | 6,14% | 0,019 e 0,028 | vence com relevância | 100% |
| H2 | 2 | A | 0,3951 | 0,3879 | −0,0073 | [−0,0115; −0,0027] | 1,84% | 0,019 e 0,020 | vence sem relevância | 29% |
| H2 | 2 | B | 0,4108 | 0,3879 | −0,0229 | [−0,0288; −0,0164] | 5,58% | 0,019 e 0,031 | vence com relevância | 90% |
| H2 | 2 | C | 0,3931 | 0,3879 | −0,0052 | [−0,0096; −0,0005] | 1,33% | 0,019 e 0,019 | vence sem relevância | 21% |
| H2 | 2 | **D** | 0,3928 | 0,3879 | −0,0050 | [−0,0089; −0,0007] | 1,27% | 0,019 e 0,022 | vence sem relevância | 20% |
| H2 | 2 | E | 0,3964 | 0,3879 | −0,0085 | [−0,0134; −0,0032] | 2,15% | 0,019 e 0,020 | vence sem relevância | 34% |
| H2 | 3 | P3 (referência do ciclo) | 0,4152 | 0,3926 | −0,0226 | [−0,0267; −0,0189] | 5,44% | 0,013 e 0,011 | vence com relevância | 100% |
| H2 | 3 | A | 0,4052 | 0,3926 | −0,0126 | [−0,0165; −0,0087] | 3,10% | 0,013 e 0,007 | vence sem relevância | 56% |
| H2 | 3 | B | 0,4113 | 0,3926 | −0,0187 | [−0,0231; −0,0146] | 4,54% | 0,013 e 0,013 | vence sem relevância | 83% |
| H2 | 3 | C | 0,4020 | 0,3926 | −0,0094 | [−0,0136; −0,0053] | 2,33% | 0,013 e 0,011 | vence sem relevância | 41% |
| H2 | 3 | **D** | 0,4013 | 0,3926 | −0,0087 | [−0,0127; −0,0048] | 2,16% | 0,013 e 0,012 | vence sem relevância | 38% |
| H2 | 3 | E | 0,4024 | 0,3926 | −0,0098 | [−0,0139; −0,0058] | 2,43% | 0,013 e 0,012 | vence sem relevância | 43% |
| H3 | 1 | P5 (referência do ciclo) | 0,4301 | 0,4108 | −0,0194 | [−0,0232; −0,0154] | 4,50% | 0,032 e 0,019 | vence sem relevância | 100% |
| H3 | 1 | A | 0,4216 | 0,4108 | −0,0108 | [−0,0162; −0,0053] | 2,57% | 0,032 e 0,010 | vence sem relevância | 56% |
| H3 | 1 | B | 0,4345 | 0,4108 | −0,0237 | [−0,0285; −0,0185] | 5,45% | 0,032 e 0,011 | vence sem relevância | 122% |
| H3 | 1 | C | 0,4208 | 0,4108 | −0,0100 | [−0,0154; −0,0046] | 2,37% | 0,032 e 0,012 | vence sem relevância | 52% |
| H3 | 1 | D | 0,4223 | 0,4108 | −0,0115 | [−0,0163; −0,0066] | 2,72% | 0,032 e 0,016 | vence sem relevância | 59% |
| H3 | 1 | E | 0,4206 | 0,4108 | −0,0098 | [−0,0157; −0,0039] | 2,34% | 0,032 e 0,012 | vence sem relevância | 51% |
| H3 | 1 | B3 | 0,4294 | 0,4108 | −0,0186 | [−0,0226; −0,0147] | 4,34% | 0,032 e 0,022 | vence sem relevância | 96% |
| H3 | 1 | **F3** | 0,4160 | 0,4108 | −0,0052 | [−0,0085; −0,0017] | 1,25% | 0,032 e 0,021 | vence sem relevância | 27% |
| H3 | 2 | P5 (referência do ciclo) | 0,4015 | 0,3726 | −0,0289 | [−0,0340; −0,0240] | 7,19% | 0,020 e 0,026 | vence com relevância | 100% |
| H3 | 2 | A | 0,3951 | 0,3726 | −0,0225 | [−0,0300; −0,0148] | 5,69% | 0,020 e 0,020 | vence com relevância | 78% |
| H3 | 2 | B | 0,4108 | 0,3726 | −0,0381 | [−0,0470; −0,0291] | 9,29% | 0,020 e 0,031 | vence com relevância | 132% |
| H3 | 2 | C | 0,3931 | 0,3726 | −0,0205 | [−0,0282; −0,0126] | 5,21% | 0,020 e 0,019 | vence com relevância | 71% |
| H3 | 2 | D | 0,3928 | 0,3726 | −0,0202 | [−0,0273; −0,0130] | 5,14% | 0,020 e 0,022 | vence com relevância | 70% |
| H3 | 2 | E | 0,3964 | 0,3726 | −0,0237 | [−0,0322; −0,0152] | 5,99% | 0,020 e 0,020 | vence com relevância | 82% |
| H3 | 2 | B3 | 0,3993 | 0,3726 | −0,0267 | [−0,0319; −0,0217] | 6,69% | 0,020 e 0,028 | vence com relevância | 92% |
| H3 | 2 | **F3** | 0,3836 | 0,3726 | −0,0110 | [−0,0149; −0,0071] | 2,87% | 0,020 e 0,018 | vence sem relevância | 38% |
| H3 | 3 | P3 (referência do ciclo) | 0,4152 | 0,3955 | −0,0197 | [−0,0246; −0,0149] | 4,74% | 0,035 e 0,011 | vence sem relevância | 100% |
| H3 | 3 | A | 0,4052 | 0,3955 | −0,0097 | [−0,0150; −0,0045] | 2,38% | 0,035 e 0,007 | vence sem relevância | 49% |
| H3 | 3 | B | 0,4113 | 0,3955 | −0,0158 | [−0,0209; −0,0107] | 3,83% | 0,035 e 0,013 | vence sem relevância | 80% |
| H3 | 3 | C | 0,4020 | 0,3955 | −0,0064 | [−0,0119; −0,0011] | 1,60% | 0,035 e 0,011 | vence sem relevância | 33% |
| H3 | 3 | **D** | 0,4013 | 0,3955 | −0,0058 | [−0,0112; −0,0006] | 1,44% | 0,035 e 0,012 | vence sem relevância | 29% |
| H3 | 3 | E | 0,4024 | 0,3955 | −0,0069 | [−0,0123; −0,0016] | 1,71% | 0,035 e 0,012 | vence sem relevância | 35% |
| H3 | 3 | B3 | 0,4116 | 0,3955 | −0,0160 | [−0,0195; −0,0127] | 3,89% | 0,035 e 0,026 | vence sem relevância | 81% |
| H3 | 3 | F3 | 0,4015 | 0,3955 | −0,0059 | [−0,0091; −0,0026] | 1,48% | 0,035 e 0,017 | vence sem relevância | 30% |

**Os dois candidatos contra as réguas posteriores**

| Horizonte | Rodada | Régua | Candidato | Régua | Candidato | Diferença | Intervalo | Redução | Veredito | Sobra do ganho declarado | z por dia | z por mês |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | G | árvores rasas | 0,4134 | 0,4153 | +0,0019 | [−0,0005; +0,0045] | −0,46% | não vence | −9% | +1,5 | +0,8 |
| H2 | 1 | G | árvores | 0,4134 | 0,4200 | +0,0065 | [+0,0033; +0,0098] | −1,58% | não vence | −41% | +3,9 | +2,2 |
| H2 | 2 | G | árvores rasas | 0,3859 | 0,3865 | +0,0006 | [−0,0028; +0,0040] | −0,14% | não vence | −2% | +0,3 | +0,2 |
| H2 | 2 | G | árvores | 0,3859 | 0,3879 | +0,0019 | [−0,0017; +0,0056] | −0,50% | não vence | −8% | +1,0 | +0,8 |
| H2 | 3 | G | árvores rasas | 0,3936 | 0,3923 | −0,0012 | [−0,0034; +0,0010] | 0,32% | não vence | 5% | −1,1 | −0,9 |
| H2 | 3 | G | árvores | 0,3936 | 0,3926 | −0,0009 | [−0,0037; +0,0018] | 0,23% | não vence | 4% | −0,7 | −0,5 |
| H3 | 1 | G | árvores rasas | 0,4134 | 0,4041 | −0,0093 | [−0,0140; −0,0048] | 2,26% | vence sem relevância | 36% | −3,8 | −2,4 |
| H3 | 1 | G | árvores | 0,4134 | 0,4108 | −0,0026 | [−0,0079; +0,0027] | 0,64% | não vence | 14% | −0,9 | −0,6 |
| H3 | 1 | G3 | árvores rasas | 0,4083 | 0,4041 | −0,0042 | [−0,0068; −0,0019] | 1,04% | vence sem relevância | 16% | −3,4 | −2,6 |
| H3 | 1 | G3 | árvores | 0,4083 | 0,4108 | +0,0025 | [−0,0008; +0,0056] | −0,60% | não vence | −13% | +1,5 | +1,1 |
| H3 | 2 | G | árvores rasas | 0,3859 | 0,3710 | −0,0149 | [−0,0215; −0,0083] | 3,86% | vence sem relevância | 49% | −4,3 | −2,8 |
| H3 | 2 | G | árvores | 0,3859 | 0,3726 | −0,0133 | [−0,0206; −0,0062] | 3,45% | vence sem relevância | 46% | −3,5 | −2,3 |
| H3 | 2 | G3 | árvores rasas | 0,3777 | 0,3710 | −0,0067 | [−0,0098; −0,0037] | 1,77% | vence sem relevância | 22% | −4,2 | −4,0 |
| H3 | 2 | G3 | árvores | 0,3777 | 0,3726 | −0,0051 | [−0,0090; −0,0013] | 1,35% | vence sem relevância | 18% | −2,6 | −2,5 |
| H3 | 3 | G | árvores rasas | 0,3936 | 0,3945 | +0,0009 | [−0,0033; +0,0049] | −0,23% | não vence | −4% | +0,4 | +0,4 |
| H3 | 3 | G | árvores | 0,3936 | 0,3955 | +0,0020 | [−0,0026; +0,0063] | −0,51% | não vence | −10% | +0,9 | +0,8 |
| H3 | 3 | G3 | árvores rasas | 0,3932 | 0,3945 | +0,0013 | [−0,0009; +0,0034] | −0,33% | não vence | −6% | +1,1 | +0,8 |
| H3 | 3 | G3 | árvores | 0,3932 | 0,3955 | +0,0024 | [−0,0002; +0,0049] | −0,61% | não vence | −12% | +1,8 | +1,3 |

**Os candidatos ainda venceriam pelo critério do protocolo?**

| Régua no lugar da referência | Árvores rasas, H2 | Árvores do ciclo 1, H2 | Árvores rasas, H3 | Árvores do ciclo 1, H3 |
| --- | --- | --- | --- | --- |
| A do registro (P3 ou P5) | Vence nas 3 (1 sem relevância) | Vence nas 3 (1 sem relevância) | Vence nas 3 (1 sem relevância) | Vence nas 3 (2 sem relevância) |
| A mais dura da lista, por rodada | Vence nas 3, todas sem relevância | **Não vence na rodada 1** | Vence nas 3, todas sem relevância | Vence nas 3, todas sem relevância |
| A posterior (G em H2, G3 em H3) | **Não vence em nenhuma** | **Não vence em nenhuma** | **Não vence na rodada 3** | **Não vence nas rodadas 1 e 3** |

## 8. Acaso, comparações múltiplas e dependência de poucos dias

O laboratório soma 27 comparações de candidato por horizonte, 9 delas neste ciclo. As três rodadas não são independentes: o treino de uma contém o da anterior, os deputados se repetem, e os testes das rodadas 2 e 3 são da mesma legislatura. Este é o primeiro ciclo do alvo de participação: as rodadas 1 e 2 não tinham sido vistas com candidato deste alvo. Os parâmetros rasos vieram do alvo do voto (ressalva 5 do registro). A rodada 3 já tinha sido usada três vezes, no voto.

z é a diferença média dividida pelo erro padrão, com o dia, a semana ou o mês como unidade. O "limite de cima com correção para 27" é o percentil de 99,907% da diferença, em 100.000 reamostragens de dias.

| Horizonte | Rodada | Candidato | Contra | Diferença | z por dia | z por semana | z por mês | Limite de cima com correção para 27 | Dias em que vence | Meses em que vence | Ganho nos 5 melhores dias | Nos 10 | Sem os 5: diferença e limite de cima | Sem os 10: diferença e limite de cima |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H2 | 1 | árvores rasas | referência do ciclo | −0,0205 | −11,9 | −10,4 | −9,5 | −0,0151 | 80% | 19/21 | 16% | 30% | −0,0185; −0,0155 | −0,0164; −0,0137 |
| H2 | 1 | árvores rasas | régua E | −0,0053 | −3,4 | −2,8 | −2,4 | −0,0004 | 65% | 15/21 | 41% | 66% | −0,0033; −0,0005 | −0,0020; +0,0008 |
| H2 | 1 | árvores | referência do ciclo | −0,0159 | −7,7 | −6,9 | −6,2 | −0,0094 | 71% | 18/21 | 21% | 38% | −0,0133; −0,0096 | −0,0113; −0,0076 |
| H2 | 1 | árvores | régua E | −0,0007 | −0,3 | −0,3 | −0,2 | +0,0055 | 56% | 9/21 | 355% | 549% | +0,0018; +0,0053 | +0,0033; +0,0068 |
| H2 | 2 | árvores rasas | referência do ciclo | −0,0268 | −8,8 | −8,1 | −6,8 | −0,0168 | 73% | 18/21 | 32% | 53% | −0,0211; −0,0159 | −0,0168; −0,0122 |
| H2 | 2 | árvores rasas | régua D | −0,0064 | −3,1 | −3,0 | −2,1 | +0,0004 | 50% | 13/21 | 56% | 95% | −0,0032; +0,0006 | −0,0004; +0,0034 |
| H2 | 2 | árvores | referência do ciclo | −0,0254 | −8,0 | −7,5 | −6,8 | −0,0151 | 71% | 16/21 | 34% | 55% | −0,0195; −0,0140 | −0,0153; −0,0104 |
| H2 | 2 | árvores | régua D | −0,0050 | −2,4 | −2,3 | −1,8 | +0,0020 | 50% | 13/21 | 69% | 116% | −0,0018; +0,0023 | +0,0010; +0,0050 |
| H2 | 3 | árvores rasas | referência do ciclo | −0,0229 | −12,0 | −12,0 | −12,9 | −0,0170 | 80% | 21/22 | 25% | 40% | −0,0198; −0,0170 | −0,0179; −0,0151 |
| H2 | 3 | árvores rasas | régua D | −0,0090 | −5,0 | −5,5 | −4,7 | −0,0035 | 61% | 17/22 | 46% | 63% | −0,0057; −0,0033 | −0,0043; −0,0019 |
| H2 | 3 | árvores | referência do ciclo | −0,0226 | −10,9 | −10,8 | −10,8 | −0,0163 | 79% | 21/22 | 25% | 41% | −0,0194; −0,0163 | −0,0173; −0,0142 |
| H2 | 3 | árvores | régua D | −0,0087 | −4,3 | −4,7 | −3,7 | −0,0027 | 56% | 17/22 | 52% | 70% | −0,0049; −0,0023 | −0,0032; −0,0008 |
| H3 | 1 | árvores rasas | referência do ciclo | −0,0261 | −14,6 | −13,4 | −10,9 | −0,0206 | 86% | 21/21 | 15% | 27% | −0,0235; −0,0206 | −0,0216; −0,0189 |
| H3 | 1 | árvores rasas | régua F3 | −0,0119 | −8,3 | −7,7 | −9,5 | −0,0073 | 76% | 20/21 | 21% | 34% | −0,0100; −0,0073 | −0,0088; −0,0062 |
| H3 | 1 | árvores | referência do ciclo | −0,0194 | −9,6 | −9,6 | −8,7 | −0,0130 | 73% | 20/21 | 19% | 35% | −0,0168; −0,0131 | −0,0144; −0,0109 |
| H3 | 1 | árvores | régua F3 | −0,0052 | −2,9 | −2,8 | −2,7 | +0,0007 | 63% | 16/21 | 45% | 72% | −0,0030; +0,0003 | −0,0016; +0,0020 |
| H3 | 2 | árvores rasas | referência do ciclo | −0,0305 | −13,4 | −14,5 | −12,7 | −0,0235 | 92% | 21/21 | 24% | 41% | −0,0262; −0,0225 | −0,0240; −0,0208 |
| H3 | 2 | árvores rasas | régua F3 | −0,0126 | −7,7 | −7,8 | −6,5 | −0,0074 | 74% | 19/21 | 33% | 53% | −0,0098; −0,0070 | −0,0078; −0,0052 |
| H3 | 2 | árvores | referência do ciclo | −0,0289 | −11,3 | −12,1 | −11,1 | −0,0210 | 85% | 20/21 | 27% | 45% | −0,0246; −0,0206 | −0,0210; −0,0175 |
| H3 | 2 | árvores | régua F3 | −0,0110 | −5,5 | −5,7 | −5,1 | −0,0047 | 68% | 16/21 | 43% | 66% | −0,0073; −0,0042 | −0,0048; −0,0020 |
| H3 | 3 | árvores rasas | referência do ciclo | −0,0208 | −8,5 | −9,0 | −9,7 | −0,0132 | 74% | 21/22 | 32% | 45% | −0,0166; −0,0129 | −0,0143; −0,0107 |
| H3 | 3 | árvores rasas | régua D | −0,0069 | −2,6 | −2,9 | −2,7 | +0,0007 | 50% | 17/22 | 72% | 97% | −0,0022; +0,0012 | −0,0002; +0,0029 |
| H3 | 3 | árvores | referência do ciclo | −0,0197 | −7,7 | −8,2 | −8,5 | −0,0116 | 75% | 20/22 | 32% | 48% | −0,0156; −0,0114 | −0,0130; −0,0091 |
| H3 | 3 | árvores | régua D | −0,0058 | −2,1 | −2,3 | −2,2 | +0,0023 | 52% | 15/22 | 82% | 112% | −0,0012; +0,0029 | +0,0009; +0,0047 |

- Contra a referência do ciclo, a evidência resiste a qualquer correção e não depende de poucos dias.
- Contra a régua mais dura da lista, ver o achado 7.

## 9. Calibração

Curva em dez faixas com a mesma quantidade de linhas, H3, rodada 3 (`p08_acaso_h2h3_calibracao.py`):

| Faixa | Árvores rasas: probabilidade média | Frequência real | Referência (P3): probabilidade média | Frequência real |
| --- | --- | --- | --- | --- |
| 1 | 0,217 | 0,224 | 0,367 | 0,335 |
| 2 | 0,521 | 0,569 | 0,496 | 0,490 |
| 3 | 0,675 | 0,745 | 0,745 | 0,753 |
| 4 | 0,758 | 0,824 | 0,818 | 0,818 |
| 5 | 0,810 | 0,863 | 0,858 | 0,880 |
| 6 | 0,847 | 0,888 | 0,863 | 0,879 |
| 7 | 0,877 | 0,908 | 0,875 | 0,881 |
| 8 | 0,904 | 0,924 | 0,931 | 0,939 |
| 9 | 0,927 | 0,939 | 0,931 | 0,937 |
| 10 | 0,954 | 0,963 | 0,931 | 0,934 |

- As árvores erram para baixo da faixa 2 à 9, de 1 a 7 pontos. É um erro de nível, não de ordem: a ordem das faixas está certa.
- Onde: nas linhas sem orientação do partido (147.554 linhas; probabilidade média de 0,699 e registro de 0,756; erro de calibração de 0,058). Nas linhas com orientação o erro é 0,016, e o da referência, 0,021.
- Quando: em 2025 (probabilidade média de 0,734 e registro de 0,773; erro de 0,041). Em 2026 o erro é 0,026, igual ao da referência.
- Em H2 a mesma árvore, sem as variáveis de H3, tem erro de 0,017 na rodada 3. O problema é das variáveis de H3 (achado 10).
- Em H2, rodada 2, as árvores também erram para baixo, da faixa 2 à 9, em 1 a 3 pontos (probabilidade média de 0,758 e registro de 0,775).

**Isso é problema para o placar?** Sim, em H3. Um erro de 3,6 pontos na probabilidade média vira 18 deputados a menos na soma de cada votação (achado 5). E um erro de nível comum a todos os deputados de uma votação é justamente o que o intervalo que supõe independência não cobre. Em H2 o viés é de 6 a 9 deputados, com sinal que muda de rodada para rodada, e a regra P3 tem viés menor nas três.

## 10. O que tentei e não quebrou

- **A conta.** 27 comparações iguais até a sexta casa; 86 arquivos com o mesmo SHA-256; vereditos estáveis com outras sementes e reamostrando semanas e meses.
- **Os candidatos.** 18 reajustes com previsões iguais bit a bit.
- **O registro.** Um commit só, anterior à execução; mesmo SHA-256 no livro.
- **As linhas.** Iguais às minhas em todas as votações.
- **As variáveis que contam registro.** Iguais às minhas em todas as linhas, com encerramento estritamente anterior à abertura.
- **O envenenamento em dado real.** 30 votações de H3, 35 variáveis: nada muda.
- **Poucos dias.** Sem os 10 melhores dias, as duas árvores ainda vencem a referência do ciclo nas três rodadas, em H2 e H3.
- **Comparações múltiplas contra a referência do ciclo.** z por mês de −6,2 ou mais forte em todas.
- **A ressalva 2.** Sem as linhas atingidas, nenhum veredito muda.
- **A obstrução.** Sem as linhas de obstrução, o ganho de H3 continua nas três rodadas.
- **Quem entra ou sai do exercício.** Menos de 2% do ganho.
- **Partido, tipo, objeto, ano, hora.** Contra a referência do ciclo, o ganho aparece em todo partido, tipo de proposição e objeto com 5% das linhas ou mais, nos seis anos de teste, em todas as faixas de hora e em todos os dias da semana, em H2 e H3.
- **A descrição por orientação do resultado.** Na rodada 3 de H3, as árvores rasas são melhores que a referência em todos os valores da orientação do partido, como a D-099 diz. Contra a régua mais dura da lista, a diferença nas linhas sem orientação é −0,0009.

## 11. O que o resultado sustenta e o que não sustenta

**Sustenta.**

- Na abertura de uma votação, dá para prever quem registra melhor do que a P3 prevê. A diferença é de 4,7% a 6,5% do log loss em H2, nas três rodadas, com acaso afastado, sem vazamento achado.
- O que prevê é o que o deputado fez nas votações já encerradas do dia: se registrou na última, em quantas registrou e quantas houve. Mais o histórico dele.
- Esse sinal cabe em uma tabela. A régua C, de 36 grupos, com a taxa do dia e o histórico em exercício, já fica com 58% a 75% do ganho de H2.
- O histórico contado só em exercício é melhor que `dep_participacao` para os deputados que entram e saem.

**Não sustenta.**

- Que seja preciso um modelo de árvores. Contra a tabela posterior de 144 grupos, as árvores não vencem em H2 em nenhuma rodada. Essa tabela foi montada depois de ver o teste; a afirmação firme é a das réguas da lista: sobra de 24% a 39%, sem relevância.
- Que os dois candidatos sejam equivalentes. As árvores do ciclo 1 caem antes.
- Que haja ganho na primeira votação do dia, ou na véspera.
- Que H3 tenha um ganho próprio. O acréscimo sobre H2 vem da obstrução, cuja hora não se conhece, e some em 2025–2026.
- Que a probabilidade das árvores sirva melhor ao placar que a da regra. A soma por votação é mais enviesada e o erro absoluto dela não melhora.
- Que a probabilidade seja previsão de presença ou de quórum. O alvo só existe em votação que teve quórum (ressalva 1 do registro e achado 2 da revisão do código). A probabilidade responde a "dado que esta votação valeu, este deputado registrou Sim ou Não?".
- Que valha para 2027. O teste da rodada 2 começa em 2023, início de legislatura como 2027. Em 2023 as árvores erram para baixo (probabilidade média de 0,749 e registro de 0,776 em H2). Nas linhas sem histórico, que são 1,9% do teste da rodada 2, as árvores perdem para a régua (+0,0235). Não medi mais do que isso.
- Que seja resultado. Ganho de laboratório só se confirma na segunda prova.

**O que eu exigiria antes de um candidato virar campeão de participação.**

1. Uma regra P6 (H2) e uma P7 (H3) no protocolo, com a taxa do dia, o número de votações encerradas e o histórico em exercício, escritas sem olhar os números desta revisão, medidas, e o candidato relido contra elas em ciclo novo.
2. A variável de histórico em exercício no contrato, com teste de vazamento, em ciclo próprio.
3. O veredito também por votação: viés e erro absoluto da soma, contra a regra, já que o uso é o placar.
4. A leitura à parte da primeira votação do dia, no registro.
5. Em H3, o candidato sem `peso_sim` e `peso_nao`, ou a obstrução tratada por regra sobre o método de H2. E a hora da orientação medida pela coleta ao vivo, antes de H3 contar.
6. Um candidato só, e não dois, com os parâmetros fixados antes.

## 12. O que não revisei

- A data real de publicação dos eventos de mandato e a hora em que cada orientação foi dada. A base não as tem.
- As variáveis que não contam registro (taxas de Sim, alinhamento, fidelidade, coesão, autoria, objeto), fora do envenenamento em 30 votações de H3 e do que a revisão do ciclo 3 conferiu em H2.
- O programa do laboratório e o da participação: já tinham revisão própria. Li os dois e não os testei de novo.
- H1 além da conta e do reajuste: não há ganho declarado.
- A regressão sobre as regras P além da conta: não vence.
- Os horários das 466 votações remotas de 2020 e 2021, que vêm das páginas do portal. A revisão do ciclo 3 os descreveu.
- A suíte de testes e os alvos do `Makefile`.
- Se a régua G seria a melhor tabela possível. Não procurei: medi duas réguas posteriores, uma vez cada.
- Qualquer coisa de 2027 em diante.

## 13. Programas

Em `/tmp/claude-0/s/303690888829/scratchpad/fase3/revisao-ciclo-4/`. Não importam `lab`, salvo o `p10`, que usa o teste de envenenamento do projeto de propósito.

| Programa | O que faz |
| --- | --- |
| `comum.py` | Leitura das tabelas, variáveis e previsões; log loss, calibração, intervalo e veredito |
| `modelo.py` | As árvores, direto no scikit-learn |
| `p01_conta.py` | A conta inteira, contra o JSON publicado |
| `p02_reajuste.py` | Os 18 reajustes |
| `p03_variaveis_e_linhas.py` | Linhas e variáveis de registro refeitas; histórico em exercício |
| `p04_linhas.py` | Quem entra ou sai do exercício perto da votação |
| `reguas-antes-de-medir.md` | A lista das sete réguas e as definições, escritas antes de medir |
| `p05_reguas.py` | As sete réguas da lista |
| `p06_decomposicao.py` | De onde vem o ganho |
| `p07_retiradas.py` | Retirada de blocos de variáveis e outras sementes |
| `p08_acaso_h2h3_calibracao.py` | Acaso, H2 contra H3, calibração e soma por votação |
| `p09_regua_posterior.py` | As duas réguas posteriores |
| `p10_veneno.py` | Envenenamento em 30 votações reais de H3 |
| `tabelas.py` | Monta as tabelas deste relatório a partir das saídas |
