<!-- Gerado por `python -m lab base`. Não edite à mão: mude o código e rode de novo. -->

# Relatório da base

Captura de **2026-12-28**. Fonte: arquivos e API de Dados Abertos da Câmara dos Deputados.

Dois lados, separados por data: o **desenvolvimento** (2019–2026), que regras e modelos usam, e a **prova lacrada** (2027), que nenhum deles lê. Esta captura não tem votação de 2027: os números são todos do desenvolvimento.

## Veredito

| Pergunta | Resposta | Evidência |
| --- | --- | --- |
| A base reconcilia com a fonte (parada 1 do protocolo) | **Sim** | Diferem do placar oficial 0,73% das votações no desenvolvimento, contando as que a fonte entrega sem voto individual. O limite é 3%. |
| Dá para reconstruir quem estava em exercício | **Sim** | De 510 a 513 deputados por votação; 99,996% dos votos vêm de quem a reconstrução dá como em exercício. |
| O alvo de participação entra | **Sim** | Condição fixada antes de medir: pelo menos 99% dos votos dentro do universo e de 505 a 513 deputados em pelo menos 95% das votações. |
| Chaves únicas | **Sim** | Nenhuma votação, voto ou orientação duplicada. |

## Tamanho

| Medida | Desenvolvimento (2019–2026) |
| --- | --- |
| Votações nominais do Plenário | 3.168 |
| Dias com votação | 560 |
| Sessões | 638 |
| Linhas de voto | 1.281.808 |
| Deputados com voto | 916 |
| Período | 2019-02-12 a 2026-12-21 |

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

| Situação das votações da base | Desenvolvimento |
| --- | --- |
| confere | 3.074 |
| diferença pequena | 9 |
| diferença grande | 7 |
| votos repetidos | 6 |
| sem placar no texto | 69 |
| sem voto aberto | 3 |

- Diferença pequena é de até 5 votos, somando Sim e Não. Em geral é voto verbal computado no texto e ausente do registro eletrônico.
- Votos repetidos: os votos individuais são idênticos aos de outra votação (mesmos deputados, horários e votos). Fica a que confere com o texto oficial; as outras saem.
- Diferença grande, votos repetidos e votação sem voto aberto saem da avaliação e do histórico: 16 no desenvolvimento. A regra é a mesma dos dois lados e não olha para quem ganhou.

### Votações que a fonte entrega sem nenhum voto individual

O texto oficial traz placar, mas nem os arquivos nem a API trazem os votos. Elas não estão na base, porque não há o que prever nem conferir.

|  | Desenvolvimento |
| --- | --- |
| Votações do Plenário com placar no texto e sem voto individual | 19 |
| Têm gêmea na base: mesmo dia e mesmo placar (registro duplicado na fonte) | 16 |
| Eleições para conselhos (voto secreto) | 2 |
| **Perdidas: nominais de verdade, sem os votos** | **1** |

### Parada 1, nas duas leituras

| Leitura | Desenvolvimento |
| --- | --- |
| Só as votações da base: contagem diferente do placar oficial | 19 de 3.168 = 0,60% |
| Contando também as votações válidas que faltam na base (é a leitura que vale) | **0,73%** |
| Contando ainda as votações sem quórum que só a segunda fonte tem | 1,04% |

O limite do protocolo é 3%. Ele era 1% e foi elevado pelo responsável pelo projeto depois de a medida do desenvolvimento dar 1,52% (decisão D-027). Com a segunda fonte de votos a medida caiu para o valor acima; consultado, o responsável manteve os 3%. É uma mudança feita depois de ver o número, e por isso fica declarada aqui.

A leitura que vale para o veredito acima conta, além das votações da base, as que valeram e não estão nela: as que os arquivos entregam sem voto individual e a segunda fonte não recupera, e as que só a segunda fonte tem, com quórum.

Só na segunda fonte e fora da base: 3 com quórum e 10 sem quórum no desenvolvimento. As sem quórum não produziram resultado. Na numeração do painel de votação de 2019–2024 há 210 números que não aparecem em nenhuma sessão varrida; não foi possível verificar o que são. Essa contagem é do primeiro experimento e não foi refeita para 2025–2026.

## Horários

| Medida | Desenvolvimento |
| --- | --- |
| Votações que não são a primeira do dia | 2.608 (82,3%) |
| Votações por dia, mediana | 4,0 |
| Abrem antes de a anterior do dia encerrar | 84 |
| Encerram depois da meia-noite | 107 |
| Votos com horário posterior ao registro do resultado | 414 |
| Abertura depois do encerramento (seria erro) | 0 |

Consequências: uma votação só conta como encerrada no maior entre o registro do resultado e o último voto; e uma votação do mesmo dia só entra no horizonte H2 se encerrou antes de a seguinte abrir.

## O que se sabe do objeto antes da votação

| Registro | Existe (desenv.) | Público antes da abertura (desenv.) | Público na véspera (desenv.) |
| --- | --- | --- | --- |
| Registro de abertura da votação | 66,1% | 59,7% | 0,3% |
| Última apresentação na proposição | 67,0% | 64,6% | 20,0% |

A proposição afetada e o seu tipo existem para quase todas as votações (faltam em 4 no desenvolvimento). O texto que descreve o que está sendo votado é bem mais raro, sobretudo na véspera.

## Qual objeto está sendo votado

A fonte não diz se a votação é sobre o texto-base, uma emenda, um destaque ou um requerimento. A base identifica isso por regra, usando só registros oficiais anteriores ao voto (`objeto_previo`). Uma segunda identificação, que usa também a descrição do resultado (`objeto_auditado`), serve de régua e nunca de entrada.

| Medida | Desenvolvimento |
| --- | --- |
| Objeto identificado na abertura (H2) | 96,9% |
| Identificação de confiança alta | 47% |
| Identificação de confiança baixa | 33% |

- No desenvolvimento, a identificação prévia cai na mesma família da auditada (texto-base, emenda, destaque, requerimento) em 93,7% das votações identificadas, e na mesma classe em 89,8%.
- Por confiança: alta, 99,2% na família; média, 96,7%; baixa, 84,4%.
- Na véspera (H1) a visão não entrega o objeto: só o dia, a proposição afetada e o tipo dela. Entregar o que já estava registrado dependeria do que aconteceu no próprio dia.
- Fraquezas: requerimentos de andamento são reconhecidos pela falta de registro, sem a espécie; a régua também é regra e ainda não foi conferida por gente. Há uma amostra de 150 votações em `docs/curadoria/objetos-amostra.csv` para essa conferência.
- Identificadas na abertura, por ano: 2019, 97,5%; 2020, 98,0%; 2021, 95,8%; 2022, 94,3%; 2023, 99,7%; 2024, 98,2%; 2025, 98,1%; 2026, 95,4%.

## Orientação das bancadas

![De onde vem a orientação que vale para cada voto](base-cobertura-da-orientacao.png)

| Medida | Desenvolvimento |
| --- | --- |
| Votações com alguma orientação | 3.165 de 3.168 |
| Votações com orientação do Governo | 2.623 |
| Linhas de bancada sem orientação preenchida | 7.036 de 63.101 |
| Bancadas que a tabela de referência não conhece | 0 |

- A fonte trunca o nome dos blocos. A composição dos truncados veio de documento oficial e está em `lab/referencia/bancadas.csv`, com o endereço de cada fonte.
- Precedência: linha do próprio partido, depois federação, depois bloco.
- Linha própria vazia vale como "não orientou": o partido não herda a orientação do bloco naquela votação.
- A tabela não tem datas de entrada e saída de cada partido em cada bloco, porque a fonte não as informa.

## Deputados em exercício e partido

| Medida | Desenvolvimento |
| --- | --- |
| Deputados em exercício por votação | 510 a 513 |
| Votos de quem a reconstrução não dá como em exercício | 54 de 1.281.808 |
| Partido na linha do voto igual ao último partido do histórico | 99,98% |

## Só no desenvolvimento: comportamento

Daqui em diante os números olham para o sentido do voto. Por isso existem só para 2019–2026.

![O que acontece com as 513 cadeiras](base-composicao-dos-votos.png)

- Sem registro de voto: 21,1% das cadeiras em exercício. Abstenção: 0,17%. Obstrução: 1,5%.
- Votações disputadas (de 40% a 60% de Sim): 6,1%.

![Quem segue a orientação, conforme a origem dela](base-concordancia-com-orientacao.png)

| Origem da orientação | Votos | Iguais à orientação |
| --- | --- | --- |
| bloco_pelo_nome | 72.828 | 91,9% |
| bloco_por_documento | 132.607 | 86,7% |
| direta | 757.766 | 93,9% |
| federacao | 75.023 | 98,5% |

A orientação de bloco é seguida bem menos que a do próprio partido ou da federação. Partidos que estão no nome do bloco (UNIÃO, PP) têm concordância tão baixa quanto os que entraram por documento, o que indica disciplina menor, e não erro de mapeamento.

### A descrição oficial não serve de entrada

A descrição do resultado é escrita depois do voto. Mesmo sem as palavras de desfecho, a forma como ela nomeia o objeto pode variar com o resultado, e não há como provar que não varia. Por isso `classe_pela_descricao` é tratada como resultado e não como entrada (decisão D-012).

Um indício, que não é prova: entre 45 votações cuja proposição tinha um requerimento de urgência como último registro anterior, a descrição cita "urgência" em 87% das 30 aprovadas e em 13% das 15 rejeitadas. A revisão independente mostrou que parte das rejeitadas vota outro requerimento da mesma proposição, de modo que a comparação mistura objetos.

## O que foi visto da prova lacrada nesta etapa

Nada: a captura não tem votação de 2027.

O período de 2025–2026 foi a primeira prova lacrada até 30/12/2026 e passou a desenvolvimento (decisões D-083 e D-086). As medidas da base como estavam no primeiro experimento ficam em `relatorios/experimento-1/base.json`.
