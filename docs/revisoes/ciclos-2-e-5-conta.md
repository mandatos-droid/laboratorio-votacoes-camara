# Conferência independente da conta dos ciclos 2 e 5 do laboratório

Data: 01/01/2027. Alvo: `relatorios/ciclo-2.json`, `relatorios/ciclo-5.json` e as decisões D-094 e D-103, no commit `310a2a8`.

**O que foi refeito e como.** Com programa próprio, sem usar o código de medida do projeto, refiz todas as medidas que sustentam os dois vereditos, a partir das previsões gravadas. No ciclo 2: log loss, referência, diferenças, intervalos, calibração e vereditos. No ciclo 5: cobertura, largura, escore, erro do ponto, intervalos, referência e as três condições. Os intervalos usam 2.000 reamostragens de dias, primeiro com a semente do projeto e depois com uma minha. Não ajustei modelo. Nada de 2027 foi lido. Nada foi corrigido.

**Veredito do ciclo 2: a leitura publicada se sustenta.** Todos os números conferem. Há duas precisões menores a fazer no texto.

**Veredito do ciclo 5: a leitura publicada se sustenta com correções.** O resultado "sem ganho" e todos os números do JSON conferem. Duas frases da D-103 sobre H1 e H2 dizem mais do que os números mostram, e a explicação da rodada 3 de H3 vale para 2025, mas não explica 2026.

## 1. A conta

| Ciclo | Valores comparados com o JSON | Diferenças acima de 0,000001 | Vereditos com outra semente |
| --- | --- | --- | --- |
| 2 | 240 | 0 | Os 12 iguais |
| 5 | 774 | 0 | Os 27 iguais, com os mesmos motivos |

- Os SHA-256 dos dois arquivos são os citados nas decisões.
- **Recorte do ciclo 2:** em cada rodada, os 13 métodos (quatro candidatos, campeão e oito regras) têm as mesmas linhas, os mesmos votos e a mesma origem da orientação. Essa origem é igual à das variáveis gravadas, e os votos são iguais aos da tabela de votos.

| Rodada | Votos no recorte | Votações | Dias | Parcela dos votos do teste |
| --- | --- | --- | --- | --- |
| 1 (2021–2022) | 29.245 | 1.037 | 169 | 5,8% |
| 2 (2023–2024) | 8.340 | 195 | 65 | 3,7% |
| 3 (2025–2026) | 111.605 | 537 | 124 | 46,0% |

- **Placar real do ciclo 5:** nas 2.438 votações de teste (1.263, 571 e 604), o número gravado é igual à contagem de "Sim" na tabela de votos. Nenhuma diferença.
- **Ponto e limites do ciclo 5:** refiz o ponto somando, por votação, a probabilidade de registrar vezes a de votar Sim, das previsões gravadas. Deu igual nos três horizontes e nas três rodadas. Os limites das duas referências e dos três métodos também saem iguais, usando as margens (quantis) publicadas.

## 2. Cada afirmação, uma por uma

### D-094 (ciclo 2)

| Afirmação | Publicado | Refeito | Confere |
| --- | --- | --- | --- |
| A referência foi o campeão nas três rodadas | sim | sim | Confere |
| Candidatos ajustados só no recorte ficam piores | de 7% a 27% | de 6,9% a 26,9% | Confere (ver achado 5) |
| Árvores com mais passos: redução | 1,2%; 0,2%; 2,6% | 1,19%; 0,21%; 2,62% | Confere |
| Elas vencem sem relevância nas rodadas 1 e 3 e não vencem na 2 | sim | intervalos [−0,0088; −0,0002], [−0,0127; +0,0093], [−0,0188; −0,0033] | Confere |
| Campeão contra a regra 8 | 0,366 e 0,420; 0,350 e 0,400; 0,406 e 0,460 | 0,3664 e 0,4202; 0,3502 e 0,4000; 0,4058 e 0,4601 | Confere |
| Parte do recorte na diferença total para a regra 8 | 7%, 4%, 51% | 7,2%, 4,0%, 51,3% | Confere |
| Parcela do recorte nos votos | 6%, 4%, 46% | 5,8%, 3,7%, 46,0% | Confere |

### D-103 (ciclo 5)

| Afirmação | Publicado | Refeito | Confere |
| --- | --- | --- | --- |
| Sem ganho em nenhum horizonte | sim | sim | Confere |
| Em H1 e H2 os três métodos perdem no escore nas três rodadas | sim | perdem nas rodadas 1 e 2; na 3, só um de seis perde de fato | **Não confere** (achado 1) |
| Em H3 vencem só na rodada 2 | sim | sim, os três | Confere |
| Cobertura de H3 na rodada 1 | 96,8% a 97,8% | 96,8% a 97,8% | Confere |
| Cobertura de H3 na rodada 3 | 80% a 83% | 80,3% a 83,3% | Confere |
| Cobertura de H3 nas rodadas 1 e 2 | 93% a 98% | 93,3% a 97,8% | Confere |
| Erro do ponto em H1 e H2 | 88 a 106 | 88,4 a 106,4 | Confere |
| Erro da mediana do treino | 100 a 119 | 99,9 a 119,0 | Confere |
| O ponto em H1 e H2 é "quase o mesmo" que a mediana | sim | 3% a 10% menor em H1; 11% a 20% menor em H2 | **Não confere em H2** (achado 2) |
| Em H1 e H2 o melhor intervalo é o sem modelo | sim | não em H1 na rodada 3, onde há empate | **Não confere** em um dos seis casos (achado 1) |
| Erro do ponto em H3 | 24, 26, 46 | 23,7; 25,9; 46,5 | Confere |
| Cobertura de votos independentes | 5% a 39% | 5,5% a 38,7% | Confere |
| Largura dos métodos em H3 | 120 a 160 | 122,3 a 163,3 | Confere, arredondado |
| Largura da referência sem modelo | cerca de 428 | 427,4; 429,0; 428,7 | Confere |
| O erro do ponto dobra em 2025–2026 | dobra | 1,8 vez o da rodada 2; 2025: 50,5; 2026: 36,6 | Em parte (achado 3) |

## 3. Achados

Nenhum achado muda o resultado "sem ganho" dos dois ciclos.

**1. Importante. Em H1 e H2, na rodada 3, "não vencem" não é "perdem".** A diferença negativa favorece o método.

| Rodada 3 | Conforme | Conforme escalado | Conforme por faixa |
| --- | --- | --- | --- |
| H1 | −8,0 [−29,4; +11,1] | −7,0 [−28,9; +11,9] | −6,1 [−27,8; +13,0] |
| H2 | +26,2 [−8,4; +64,5] | +21,4 [−15,2; +63,0] | +48,2 [+26,3; +69,2] |

Em H1 o escore dos três é até um pouco menor que o da referência, e o intervalo inclui o zero. Em H2, dois dos três também ficam com o zero dentro. Só o conforme por faixa em H2 perde de fato. Nas rodadas 1 e 2 os 12 casos perdem, com intervalo todo acima de zero. Texto que os números sustentam: "em H1 e H2 nenhum método vence a referência sem modelo; perdem nas rodadas 1 e 2 e, na rodada 3, empatam em cinco de seis casos".

**2. Importante. "O placar não é previsível" é forte demais, sobretudo em H2.** O ponto erra menos que a mediana do treino nos seis casos, e o intervalo da diferença exclui o zero em todos.

| Redução do erro do ponto contra a mediana | Rodada 1 | Rodada 2 | Rodada 3 |
| --- | --- | --- | --- |
| H1 | 10,5% | 10,1% | 3,5% |
| H2 | 17,2% | 20,0% | 11,5% |

Há algum sinal, pequeno. O que os números mostram é que ele não basta para um intervalo melhor que o sem modelo. Texto sustentado: "antes das orientações, este método prevê mal o placar".

**3. Importante. A explicação da rodada 3 de H3 vale para 2025 e não para 2026.** Está na seção 4. A maior parte do aumento do erro está nas votações com as orientações de bloco vazias, quase todas em 2025. Em 2026, o aumento que sobra vem de outro lugar: registraram voto mais deputados do que a regra de participação previa.

**4. Menor. Na rodada 1 de H3, a falha é por margem pequena.** O intervalo da cobertura do conforme escalado começa em 95,4%. Os três métodos passam nas outras duas condições, com escore muito menor que o da referência. "Sai largo" descreve bem, mas nenhum recebeu o motivo "largo demais", que só vale acima de 99%.

**5. Menor. No ciclo 2, um dos nove casos "piores" não é firme.** As árvores só no recorte, na rodada 1, ficam 6,9% piores, com intervalo de −0,0065 a +0,0506, que inclui o zero. Os outros oito excluem o zero.

**6. Menor. "O ganho do modelo não está concentrado neles" se sustenta, com um detalhe.** A diferença média por voto entre campeão e regra 8 é um pouco maior no recorte que no teste inteiro: 0,054 contra 0,044; 0,050 contra 0,045; 0,054 contra 0,049. Na rodada 3, 92% dos votos do recorte são de 2025: é quase só um ano.

## 4. A rodada 3 de H3: a explicação se sustenta?

"Sem orientação" é a parcela dos deputados em exercício para os quais nenhuma orientação de partido, federação ou bloco vale. Cobertura do método conforme; nos outros dois o quadro é o mesmo.

**Por ano**

| Ano | Votações | Parcela sem orientação | Erro do ponto | Cobertura |
| --- | --- | --- | --- | --- |
| 2021 | 758 | 6% | 22,9 | 98,3% |
| 2022 | 505 | 7% | 24,9 | 97,0% |
| 2023 | 298 | 2% | 23,8 | 95,3% |
| 2024 | 273 | 6% | 28,1 | 91,2% |
| **2025** | 430 | **62%** | **50,5** | **76,7%** |
| **2026** | 174 | **12%** | **36,6** | **89,1%** |

A diferença de erro entre 2025 e 2026 é de 13,8 votos, com intervalo de 4,4 a 24,0.

**Pela parcela sem orientação, na rodada 3**

| Ano | Parcela sem orientação na votação | Votações | Erro em H3 | Cobertura em H3 | Erro em H1, nas mesmas votações |
| --- | --- | --- | --- | --- | --- |
| 2025 | até 10% | 121 | 26,7 | 92,6% | 99,1 |
| 2025 | de 10% a 50% | 27 | 49,5 | 74,1% | 105,6 |
| 2025 | mais de 50% | 282 | 60,7 | 70,2% | 92,1 |
| 2026 | até 10% | 139 | 35,6 | 89,9% | 102,6 |
| 2026 | de 10% a 50% | 16 | 26,4 | 93,8% | 88,5 |
| 2026 | mais de 50% | 19 | 52,9 | 78,9% | 88,5 |
| 2025 e 2026 | até 10% | 260 | 31,5 | 91,2% | 101,0 |
| 2025 e 2026 | mais de 50% | 301 | 60,3 | 70,8% | 91,9 |

**O que sustenta a explicação**

- Nas votações com mais de metade sem orientação, o erro é 28,8 votos maior que nas com até 10% (intervalo de 18,1 a 39,8), e a cobertura é 20 pontos menor (de 11 a 30).
- As 301 votações com mais de metade sem orientação têm, todas, ao menos um bloco com a orientação vazia na fonte. Em 2025, 535 de 761 linhas de bloco estão vazias; em 2023 eram 11 de 585 e em 2024, 48 de 546.
- Não são votações mais difíceis em geral: em H1, que não usa orientação, elas não têm erro maior (diferença de −9,1, com intervalo de −22,8 a +4,4). Em H2 também não (+4,5, de −7,5 a +16,8). O problema aparece só em H3.
- Em 2025, com até 10% sem orientação, o erro é 26,7, perto dos 25,4 da rodada 2 na mesma faixa.

**O que a explicação não cobre**

- Em 2026 a fonte voltou a trazer a maior parte das orientações, mas o erro continuou alto. Com até 10% sem orientação, 2026 erra 10,1 votos a mais que a rodada 2 (de 4,9 a 16,0).
- Separei o erro em duas partes. A parte do voto, contada só entre quem votou, não piorou (17,8 contra 18,5 votos). A parte da participação piorou: o método esperava em média 12,5 registros a menos do que houve em 2026, e em 2023–2024 esperava 3,6 a mais.
- Conta de escala: a rodada 3 erra 20,6 votos a mais que a rodada 2. Se todas as votações dela errassem como as que têm até 10% sem orientação, erraria 5,6 a mais. Cerca de três quartos do aumento ficam com as votações sem orientação.

**Conclusão.** A explicação está certa como causa principal e é de 2025. Dizer "em 2025–2026, quando a fonte deixou vazias as orientações" junta dois anos diferentes. Para 2026 há outra leitura: participação subestimada. Esta análise compara votações já medidas, não é um experimento, e as faixas de 10% e 50% foram escolhidas por mim depois do resultado.

## 5. Leitura para quem não é da área

**Antes das orientações (H1, H2).** O método erra de 88 a 106 votos em média, em uma Câmara de 513. Para conter o resultado em cerca de 95% das vezes, precisa de um intervalo de 400 a 557 votos de largura. Isso não informa quase nada. Dizer sempre "entre 5 e 433 votos" funciona tão bem ou melhor.

**Depois das orientações (H3).** O erro cai para 24 a 26 votos quando as orientações existem. Quando faltam, como em boa parte de 2025, sobe para cerca de 60. O intervalo de 120 a 160 votos de largura cobriu o prometido em 2023–2024, um pouco mais que o prometido em 2021–2022 e menos que o prometido em 2025–2026.

**Serve para dizer se uma matéria passa?** Só como escala, e fora das medidas do protocolo, comparei a previsão com a maioria simples: Sim maior que Não entre os votos registrados.

| H3 | Votações | Sim vence de fato | O ponto acerta o lado | O intervalo fica de um lado só | Quando fica, é o lado certo |
| --- | --- | --- | --- | --- | --- |
| Rodada 1 | 1.263 | 54,9% | 99,0% | 73,8% a 82,8% | 99,8% |
| Rodada 2 | 571 | 64,4% | 98,2% | 81,6% a 83,5% | 99,6% |
| Rodada 3 | 604 | 64,7% | 85,6% | 40,4% a 44,0% | 95,8% a 97,1% |
| **Todas** | 2.438 | 59,6% | **95,5%** | **68,1% a 73,1%** | 99,1% a 99,3% |

As faixas vão do menor ao maior dos três métodos.

- Um intervalo de 120 a 160 votos serve para a maioria das votações, porque a maioria não é apertada. Não serve para as apertadas: com diferença de até 50 votos entre Sim e Não (78 votações), o ponto acerta o lado em 71%.
- Na rodada 3, com mais de metade sem orientação, o ponto acerta 77% e o intervalo do conforme fica de um lado só em 22%.
- Em H1 e H2 o intervalo praticamente nunca fica de um lado só: 0% em H1 e no máximo 0,4% em H2. Em H1 o ponto acerta o lado em 59%, o mesmo que dizer sempre "Sim" (60%); em H2, em 64%.
- **Limites.** A metade dos votos registrados só se conhece depois da votação. Usando a metade dos registros previstos, o ponto de H3 acerta 95,8%. Maioria simples não é a regra de todas as matérias: emenda à Constituição exige 308 votos Sim e lei complementar, 257. Isto é descritivo, feito depois do resultado, e **não é medida do protocolo**.

## 6. O que não refiz

- O ajuste dos modelos: nem o campeão, nem os candidatos do ciclo 2. Parti das previsões gravadas.
- As margens dos métodos do ciclo 5 na calibração. Conferi que os limites usam as margens publicadas, e não como elas saíram, porque as previsões da metade de calibração não estão gravadas.
- As previsões das regras do voto e de participação, e as variáveis.
- As medidas do JSON que não entram nos vereditos: Brier, acurácia, curvas, recortes por partido e tipo, a comparação do ciclo 2 no teste inteiro e as medidas do ciclo 5 por faixa.
- A verificação na Câmara de por que os blocos ficaram sem orientação, ou de por que mais deputados registraram voto em 2026.
