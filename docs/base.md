<!-- Gerado por `python -m lab base`. Não edite à mão: mude o código e rode de novo. -->

# Relatório da base

Captura de **2026-12-28**. Fonte: arquivos e API de Dados Abertos da Câmara dos Deputados.

## Veredito

| Pergunta | Resposta | Evidência |
| --- | --- | --- |
| A base reconcilia com a fonte (parada 1 do protocolo) | **Sim** | Diferem do placar oficial 0,70% das votações no desenvolvimento e 0,82% na prova, contando as que a fonte entrega sem voto individual. O limite é 3%. |
| Dá para reconstruir quem estava em exercício | **Sim** | De 511 a 513 deputados por votação; 99,998% dos votos vêm de quem a reconstrução dá como em exercício. |
| O alvo de participação entra | **Sim** | Condição fixada antes de medir: pelo menos 99% dos votos dentro do universo e de 505 a 513 deputados em pelo menos 95% das votações. |
| Chaves únicas | **Sim** | Nenhuma votação, voto ou orientação duplicada. |

## Tamanho

| Medida | Desenvolvimento (2019–2024) | Prova lacrada (2025–2026) |
| --- | --- | --- |
| Votações nominais do Plenário | 2.562 | 606 |
| Dias com votação | 427 | 133 |
| Sessões | 504 | 134 |
| Linhas de voto | 1.036.418 | 245.390 |
| Deputados com voto | 874 | 590 |
| Período | 2019-02-12 a 2024-12-19 | 2025-02-11 a 2026-12-21 |

| Ano | Votações | Dias |
| --- | --- | --- |
| 2019 | 321 | 60 |
| 2020 | 396 | 66 |
| 2021 | 763 | 105 |
| 2022 | 507 | 73 |
| 2023 | 300 | 64 |
| 2024 | 275 | 59 |
| 2025 | 431 | 77 |
| 2026 | 175 | 56 |

## Reconciliação com o placar oficial

O arquivo de votações traz um placar, mas ele pode ser calculado a partir dos próprios votos. A conferência independente é o placar que a Câmara escreve no texto do resultado ("Sim: 340; não: 92").

| Situação das votações da base | Desenvolvimento | Prova |
| --- | --- | --- |
| confere | 2.482 | 592 |
| diferença pequena | 9 | 0 |
| diferença grande | 7 | 0 |
| votos repetidos | 6 | 0 |
| sem placar no texto | 57 | 12 |
| sem voto aberto | 1 | 2 |

- Diferença pequena é de até 5 votos, somando Sim e Não. Em geral é voto verbal computado no texto e ausente do registro eletrônico.
- Votos repetidos: os votos individuais são idênticos aos de outra votação (mesmos deputados, horários e votos). Fica a que confere com o texto oficial; as outras saem.
- Diferença grande, votos repetidos e votação sem voto aberto saem da avaliação e do histórico: 14 no desenvolvimento e 2 na prova. A regra é a mesma dos dois lados e não olha para quem ganhou.

### Votações que a fonte entrega sem nenhum voto individual

O texto oficial traz placar, mas nem os arquivos nem a API trazem os votos. Elas não estão na base, porque não há o que prever nem conferir.

|  | Desenvolvimento | Prova |
| --- | --- | --- |
| Votações do Plenário com placar no texto e sem voto individual | 14 | 5 |
| Têm gêmea na base: mesmo dia e mesmo placar (registro duplicado na fonte) | 12 | 4 |
| Eleições para conselhos (voto secreto) | 2 | 0 |
| **Perdidas: nominais de verdade, sem os votos** | **0** | **1** |

### Parada 1, nas duas leituras

| Leitura | Desenvolvimento | Prova |
| --- | --- | --- |
| Só as votações da base: contagem diferente do placar oficial | 17 de 2.562 = 0,66% | 2 de 606 = 0,33% |
| Contando também as votações válidas que faltam na base (é a leitura que vale) | **0,70%** | **0,82%** |
| Contando ainda as votações sem quórum que só a segunda fonte tem | 0,97% | 1,31% |

O limite do protocolo é 3%. Ele era 1% e foi elevado pelo responsável pelo projeto depois de a medida do desenvolvimento dar 1,52% (decisão D-027). Com a segunda fonte de votos a medida caiu para o valor acima; consultado, o responsável manteve os 3%. É uma mudança feita depois de ver o número, e por isso fica declarada aqui.

A leitura que vale para o veredito acima conta, além das votações da base, as que valeram e não estão nela: as que os arquivos entregam sem voto individual e a segunda fonte não recupera, e as que só a segunda fonte tem, com quórum.

Só na segunda fonte e fora da base: 1 com quórum e 7 sem quórum no desenvolvimento; 2 e 3 na prova. As sem quórum não produziram resultado. Na numeração do painel de votação de 2019–2024 há 210 números que não aparecem em nenhuma sessão varrida; não foi possível verificar o que são.

## Horários

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Votações que não são a primeira do dia | 2.135 (83,3%) | 473 (78,1%) |
| Votações por dia, mediana | 4,0 | 3,0 |
| Abrem antes de a anterior do dia encerrar | 74 | 10 |
| Encerram depois da meia-noite | 66 | 41 |
| Votos com horário posterior ao registro do resultado | 414 | 0 |
| Abertura depois do encerramento (seria erro) | 0 | 0 |

Consequências: uma votação só conta como encerrada no maior entre o registro do resultado e o último voto; e uma votação do mesmo dia só entra no horizonte H2 se encerrou antes de a seguinte abrir.

## O que se sabe do objeto antes da votação

| Registro | Existe (desenv.) | Público antes da abertura (desenv.) | Público na véspera (desenv.) | Público antes da abertura (prova) |
| --- | --- | --- | --- | --- |
| Registro de abertura da votação | 68,5% | 61,9% | 0,4% | 50,0% |
| Última apresentação na proposição | 67,9% | 65,5% | 20,9% | 61,1% |

A proposição afetada e o seu tipo existem para quase todas as votações (faltam em 3 no desenvolvimento e 1 na prova). O texto que descreve o que está sendo votado é bem mais raro, sobretudo na véspera.

## Qual objeto está sendo votado

A fonte não diz se a votação é sobre o texto-base, uma emenda, um destaque ou um requerimento. A base identifica isso por regra, usando só registros oficiais anteriores ao voto (`objeto_previo`). Uma segunda identificação, que usa também a descrição do resultado (`objeto_auditado`), serve de régua e nunca de entrada.

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Objeto identificado na abertura (H2) | 96,8% | 97,4% |
| Identificação de confiança alta | 50% | 32% |
| Identificação de confiança baixa | 31% | 41% |

- No desenvolvimento, a identificação prévia cai na mesma família da auditada (texto-base, emenda, destaque, requerimento) em 93,7% das votações identificadas, e na mesma classe em 89,5%.
- Por confiança: alta, 99,5% na família; média, 95,9%; baixa, 83,4%.
- Na véspera (H1) a visão não entrega o objeto: só o dia, a proposição afetada e o tipo dela. Entregar o que já estava registrado dependeria do que aconteceu no próprio dia.
- Fraquezas: requerimentos de andamento são reconhecidos pela falta de registro, sem a espécie; a régua também é regra e ainda não foi conferida por gente. Há uma amostra de 150 votações em `docs/curadoria/objetos-amostra.csv` para essa conferência.
- Na prova a composição é pior: menos votações têm registro de abertura antes do voto.

## Orientação das bancadas

![De onde vem a orientação que vale para cada voto](base-cobertura-da-orientacao.png)

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Votações com alguma orientação | 2.560 de 2.562 | 605 de 606 |
| Votações com orientação do Governo | 2.153 | 470 |
| Linhas de bancada sem orientação preenchida | 5.059 de 56.518 | 1.977 de 6.583 |
| Bancadas que a tabela de referência não conhece | 0 | 0 |

- A fonte trunca o nome dos blocos. A composição dos truncados veio de documento oficial e está em `lab/referencia/bancadas.csv`, com o endereço de cada fonte.
- Precedência: linha do próprio partido, depois federação, depois bloco.
- Linha própria vazia vale como "não orientou": o partido não herda a orientação do bloco naquela votação.
- A tabela não tem datas de entrada e saída de cada partido em cada bloco, porque a fonte não as informa.
- Na prova, a tabela de bancadas não pôde ser conferida contra os votos, porque o período está lacrado. É um risco declarado do horizonte H3.

## Deputados em exercício e partido

| Medida | Desenvolvimento | Prova |
| --- | --- | --- |
| Deputados em exercício por votação | 511 a 513 | 510 a 513 |
| Votos de quem a reconstrução não dá como em exercício | 22 de 1.036.418 | 32 de 245.390 |
| Partido na linha do voto igual ao último partido do histórico | 99,98% | 99,96% |

## Só no desenvolvimento: comportamento

Daqui em diante os números olham para o sentido do voto. Por isso existem só para 2019–2024.

![O que acontece com as 513 cadeiras](base-composicao-dos-votos.png)

- Sem registro de voto: 21,1% das cadeiras em exercício. Abstenção: 0,17%. Obstrução: 1,8%.
- Votações disputadas (de 40% a 60% de Sim): 5,9%.

![Quem segue a orientação, conforme a origem dela](base-concordancia-com-orientacao.png)

| Origem da orientação | Votos | Iguais à orientação |
| --- | --- | --- |
| bloco_pelo_nome | 69.060 | 91,9% |
| bloco_por_documento | 74.655 | 85,4% |
| direta | 730.830 | 93,9% |
| federacao | 43.748 | 98,5% |

A orientação de bloco é seguida bem menos que a do próprio partido ou da federação. Partidos que estão no nome do bloco (UNIÃO, PP) têm concordância tão baixa quanto os que entraram por documento, o que indica disciplina menor, e não erro de mapeamento.

### A descrição oficial não serve de entrada

A descrição do resultado é escrita depois do voto. Mesmo sem as palavras de desfecho, a forma como ela nomeia o objeto pode variar com o resultado, e não há como provar que não varia. Por isso `classe_pela_descricao` é tratada como resultado e não como entrada (decisão D-012).

Um indício, que não é prova: entre 42 votações cuja proposição tinha um requerimento de urgência como último registro anterior, a descrição cita "urgência" em 86% das 29 aprovadas e em 15% das 13 rejeitadas. A revisão independente mostrou que parte das rejeitadas vota outro requerimento da mesma proposição, de modo que a comparação mistura objetos.

## O que foi visto da prova lacrada nesta etapa

Só estrutura: nomes de colunas, contagens de linhas, votações e dias por ano, chaves, reconciliação de placar, horários, cobertura de campos, nomes das bancadas, origem da orientação, tamanho do universo em exercício, quantas votações têm o objeto identificado antes do voto (por método e confiança) e quantas votações têm placar no texto e nenhum voto individual. Nenhuma taxa de Sim, nenhuma concordância com orientação, nenhuma regra simples e nenhum modelo foram calculados em 2025–2026.
