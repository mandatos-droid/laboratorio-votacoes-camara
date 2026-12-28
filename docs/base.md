<!-- Gerado por `python -m lab base`. Não edite à mão: mude o código e rode de novo. -->

# Relatório da base

Captura de **2026-12-28**. Fonte: arquivos e API de Dados Abertos da Câmara dos Deputados.

## Veredito

| Pergunta | Resposta | Evidência |
| --- | --- | --- |
| A base reconcilia com a fonte (parada 1 do protocolo) | **Sim** | Diferem do placar oficial 0,90% das votações no desenvolvimento e 0,33% na prova. O limite é 1%. |
| Dá para reconstruir quem estava em exercício | **Sim** | De 511 a 513 deputados por votação; 99,998% dos votos vêm de quem a reconstrução dá como em exercício. |
| O alvo de participação entra | **Sim** | Condição fixada antes de medir: pelo menos 99% dos votos dentro do universo e de 505 a 513 deputados em pelo menos 95% das votações. |
| Chaves únicas | **Sim** | Nenhuma votação, voto ou orientação duplicada. |

## Tamanho

| Medida | Desenvolvimento (2019–2024) | Prova lacrada (2025–2026) |
| --- | --- | --- |
| Votações nominais do Plenário | 2.544 | 603 |
| Dias com votação | 426 | 133 |
| Sessões | 501 | 134 |
| Linhas de voto | 1.024.229 | 244.321 |
| Deputados com voto | 874 | 590 |
| Período | 2019-02-12 a 2024-12-19 | 2025-02-11 a 2026-12-21 |

| Ano | Votações | Dias |
| --- | --- | --- |
| 2019 | 316 | 60 |
| 2020 | 393 | 66 |
| 2021 | 755 | 104 |
| 2022 | 507 | 73 |
| 2023 | 300 | 64 |
| 2024 | 273 | 59 |
| 2025 | 429 | 77 |
| 2026 | 174 | 56 |

## Reconciliação com o placar oficial

O arquivo de votações traz um placar, mas ele pode ser calculado a partir dos próprios votos. A conferência independente é o placar que a Câmara escreve no texto do resultado ("Sim: 340; não: 92").

| Situação | Desenvolvimento | Prova |
| --- | --- | --- |
| confere | 2.466 | 590 |
| diferença pequena | 9 | 0 |
| diferença grande | 13 | 0 |
| sem placar no texto | 55 | 11 |
| sem voto aberto | 1 | 2 |

- Diferença pequena é de até 5 votos, somando Sim e Não. Em geral é voto verbal computado no texto e ausente do registro eletrônico.
- Diferença grande e votação sem voto aberto saem da avaliação e do histórico: 14 no desenvolvimento e 2 na prova. A regra é a mesma dos dois lados e não olha para quem ganhou.
- O desenvolvimento ficou em 0,90%, perto do limite de 1%. Vale acompanhar.

## Horários

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Votações que não são a primeira do dia | 2.118 (83,3%) | 470 (77,9%) |
| Votações por dia, mediana | 4,5 | 3,0 |
| Abrem antes de a anterior do dia encerrar | 63 | 9 |
| Encerram depois da meia-noite | 65 | 39 |
| Votos com horário posterior ao registro do resultado | 764 | 0 |
| Abertura depois do encerramento (seria erro) | 0 | 0 |

Consequências: uma votação só conta como encerrada no maior entre o registro do resultado e o último voto; e uma votação do mesmo dia só entra no horizonte H2 se encerrou antes de a seguinte abrir.

## O que se sabe do objeto antes da votação

| Registro | Existe (desenv.) | Público antes da abertura (desenv.) | Público na véspera (desenv.) | Público antes da abertura (prova) |
| --- | --- | --- | --- | --- |
| Registro de abertura da votação | 69,0% | 62,4% | 0,5% | 49,9% |
| Última apresentação na proposição | 70,2% | 65,6% | 21,0% | 60,9% |

A proposição afetada e o seu tipo existem para quase todas as votações (faltam em 3 no desenvolvimento e 1 na prova). O texto que descreve o que está sendo votado é bem mais raro, sobretudo na véspera.

## Orientação das bancadas

![De onde vem a orientação que vale para cada voto](base-cobertura-da-orientacao.png)

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Votações com alguma orientação | 2.542 de 2.544 | 602 de 603 |
| Votações com orientação do Governo | 2.141 | 467 |
| Linhas de bancada sem orientação preenchida | 5.023 de 56.078 | 1.969 de 6.546 |
| Bancadas que a tabela de referência não conhece | 0 | 0 |

- A fonte trunca o nome dos blocos. A composição dos truncados veio de documento oficial e está em `lab/referencia/bancadas.csv`, com o endereço de cada fonte.
- Precedência: linha do próprio partido, depois federação, depois bloco.
- Na prova, a tabela de bancadas não pôde ser conferida contra os votos, porque o período está lacrado. É um risco declarado do horizonte H3.

## Deputados em exercício e partido

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Deputados em exercício por votação | 511 a 513 | 510 a 513 |
| Votos de quem a reconstrução não dá como em exercício | 22 de 1.024.229 | 32 de 244.321 |
| Partido na linha do voto igual ao último partido do histórico | 99,98% | 99,96% |

## Só no desenvolvimento: comportamento

Daqui em diante os números olham para o sentido do voto. Por isso existem só para 2019–2024.

![O que acontece com as 513 cadeiras](base-composicao-dos-votos.png)

- Sem registro de voto: 21,5% das cadeiras em exercício. Abstenção: 0,17%. Obstrução: 1,4%.
- Votações disputadas (de 40% a 60% de Sim): 6,0%.

![Quem segue a orientação, conforme a origem dela](base-concordancia-com-orientacao.png)

| Origem da orientação | Votos | Iguais à orientação |
| --- | --- | --- |
| bloco_pelo_nome | 68.825 | 91,9% |
| bloco_por_documento | 75.019 | 85,4% |
| direta | 725.214 | 93,8% |
| federacao | 43.612 | 98,5% |

A orientação de bloco é seguida bem menos que a do próprio partido ou da federação. Partidos que estão no nome do bloco (UNIÃO, PP) têm concordância tão baixa quanto os que entraram por documento, o que indica disciplina menor, e não erro de mapeamento.

### O texto do resultado muda com o desfecho

Entre 41 requerimentos de urgência identificados por registro anterior à votação, a descrição oficial cita "urgência" em 86% dos 29 aprovados e em 17% dos 12 rejeitados. Quem lê o tipo da votação nesse texto aprende o resultado junto. Por isso `classe_pela_descricao` é tratada como resultado e não como entrada (decisão D-012).

## O que foi visto da prova lacrada nesta etapa

Só estrutura: nomes de colunas, contagens de linhas, votações e dias por ano, chaves, reconciliação de placar, horários, cobertura de campos, nomes das bancadas, origem da orientação e tamanho do universo em exercício. Nenhuma taxa de Sim, nenhuma concordância com orientação, nenhuma regra simples e nenhum modelo foram calculados em 2025–2026.
