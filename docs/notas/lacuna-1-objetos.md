# Lacuna 1 — qual objeto foi votado

Nota de quem construiu, para o coordenador e para o revisor. Código em `lab/objetos.py`, testes em `testes/test_objetos.py`, amostra para conferência humana em `docs/curadoria/objetos-amostra.csv`.

## 1. Resumo franco

- **Na abertura da votação (H2), a regra identifica a família do objeto em 97% das votações e acerta 94% das que identifica.** Família quer dizer: texto-base, emenda, destaque, requerimento ou outro. Na classe fina o acerto é 90%.
- **Esse número é uma média de três situações muito diferentes.** Destaques e emendas destacadas (metade das votações) têm registro oficial que nomeia o item: 99,5% de acerto. Texto-base tem registro genérico ("Votação em turno único."): 84% a 94% na família, e só 55% a 88% para distinguir texto original de substitutivo. Requerimentos de andamento (retirada de pauta, adiamento) **não têm registro nenhum antes do voto**: são identificados pela ausência de registro, com 83% de acerto na família e **sem a espécie**.
- **Na véspera (H1) não há quase nada: 5% das votações**, todas requerimentos de urgência que já eram a proposição afetada.
- **O objeto auditado não é gabarito.** Ele também é regra. Serve de régua porque lê o texto do resultado, mas ninguém conferiu. Por isso existe a amostra de 150 votações para uma pessoa conferir.
- **As regras foram escritas e medidas no mesmo período (2019–2024).** O acerto fora desse período tende a ser menor. No período lacrado só contei estrutura, e a composição lá é pior: mais votações sem registro de abertura (seção 8).
- **Achei três coisas que não são da lacuna 1 e que o coordenador precisa ver** (seção 12): o prefixo do id da votação identifica os requerimentos de urgência; em 2020 o "primeiro voto" é, na prática, o encerramento; e `classe_pela_descricao` rotula 72 votações de PEC como "emenda".

## 2. O que foi entregue

| Tabela              | Grão                                     | Linhas (2019–2024) | Uso                  |
| ------------------- | ---------------------------------------- | -----------------: | -------------------- |
| `objetos_possiveis` | Um objeto possível de uma votação        |             89.796 | entrada              |
| `objeto_previo`     | Uma votação: o objeto visto antes do voto |              2.544 | entrada              |
| `objeto_auditado`   | Uma votação: o objeto visto depois       |              2.544 | resultado, auditoria |

- `objetos.construir(pasta_bruta, base, incluir_prova=False)` devolve as três, com as colunas dos contratos em `objetos.TABELAS`. Leva 7 segundos na base real.
- `python -m lab.objetos dados/bruto/2026-12-28 dados/canonico/2026-12-28 docs/curadoria/objetos-amostra.csv` reproduz todos os números das seções 5 a 7 e regrava a amostra. Leva 15 segundos.
- Nas três tabelas `publico_em` é o encerramento da votação, como em `registros_previos`. Para a votação que se prevê valem `objetos_possiveis.conhecido_em` e `objeto_previo.evidencia_em`.

## 3. Vocabulário de `classe_do_objeto`

| Família (`grupo_do_objeto`) | Classe                          | O que é                                                                 |
| --------------------------- | ------------------------------- | ----------------------------------------------------------------------- |
| texto_base                  | `texto_principal`               | Projeto, MPV ou PEC no texto original                                   |
| texto_base                  | `substitutivo`                  | Substitutivo, subemenda substitutiva global, PLV, emenda aglutinativa global |
| emenda                      | `emenda`                        | Emenda ou grupo de emendas votado diretamente                           |
| emenda                      | `destaque_de_emenda`            | Emenda, ou parte dela, votada por destaque (art. 161, II)               |
| destaque                    | `destaque_de_texto`             | Parte do texto votada em separado (art. 161, I e V)                     |
| destaque                    | `destaque_de_preferencia`       | Preferência entre textos (art. 161, IV)                                 |
| destaque                    | `destaque_nao_especificado`     | É destaque; a espécie não foi determinada                               |
| requerimento                | `requerimento_de_urgencia`      | Requerimento de urgência                                                |
| requerimento                | `requerimento_procedimental`    | Retirada de pauta, adiamento, encerramento de discussão, interstício, votação parcelada, admissibilidade de destaques simples |
| requerimento                | `requerimento_nao_especificado` | É requerimento; a espécie não foi determinada                           |
| outro                       | `redacao_final`, `parecer`, `recurso`, `outro` | Redação final; parecer (pressupostos de MPV, admissibilidade, CCJ); recurso; o resto |
| nao_identificado            | `nao_identificado`              | Nada permitiu identificar                                               |

`subtipo` traz a espécie quando o texto a diz: `plenario`, `comissao`, `senado`, `aglutinativa`, `redacao` para emendas; `retirada_de_pauta`, `adiamento_da_discussao`, `adiamento_da_votacao`, `encerramento_da_discussao`, `quebra_de_intersticio`, `votacao_parcelada`, `admissibilidade_de_destaques`, `ordem_da_pauta`, `votacao_nominal` para requerimentos.

Emenda e destaque de texto ficam em famílias separadas de propósito: no destaque de texto o Sim mantém o texto; na emenda destacada o Sim aprova a emenda. O lado de cada bancada se inverte.

## 4. Método

### 4.1 O que entra e o que não entra

| Fonte                        | O que é lido                                                        | O que nunca é lido                                    |
| ---------------------------- | ------------------------------------------------------------------- | ----------------------------------------------------- |
| `votacoesObjetos-{ano}.csv`  | votação, id, sigla, número, ano e título do objeto                  | `descricao` (é o texto do resultado da votação)       |
| `proposicoes-{ano}.csv`      | id, sigla, número, ano, espécie (`descricaoTipo`), `dataApresentacao` | `ultimoStatus_*` (situação atual) e a ementa          |
| `votacoes` (canônica)        | catálogo: id, dia, primeiro voto, proposição afetada e tipo         |                                                       |
| `registros_previos`          | texto e horário do registro de abertura e da última apresentação    |                                                       |
| `resultados`                 | só no objeto auditado; e o encerramento, para `publico_em`          | o objeto prévio não recebe a tabela                   |

Um teste grava `descricao` e `ultimoStatus` com outro conteúdo nos arquivos e confere que nada muda.

### 4.2 Objetos possíveis

A lista da fonte é uma fotografia do dia da captura: traz tudo que se liga à proposição, inclusive o que foi apresentado depois da votação. Cada objeto ganha `conhecido_em`:

| Situação da data                                   | `conhecido_em`                           | Linhas |
| -------------------------------------------------- | ---------------------------------------- | -----: |
| Apresentação com hora                              | o instante                               | 86.046 |
| Apresentação só com o dia                          | 0h do dia seguinte                       |    984 |
| Fora do cadastro lido, com o ano da proposição     | 1º de janeiro do ano seguinte            |  2.350 |
| Sem data nenhuma (declarações de voto)             | o encerramento da votação                |    416 |

- Se a convenção empurra a data para depois do encerramento, vale o encerramento. O objeto continua na tabela e nunca serve de evidência prévia para aquela votação.
- 23 objetos apresentados depois de a votação encerrar ficam fora.
- 2.367 das 2.544 votações têm algum objeto possível; 88.498 linhas já eram conhecidas quando a votação abriu.

### 4.3 Objeto prévio

A função `montar_objeto_previo(votacoes, registros_previos, objetos_possiveis, proposicoes)` não recebe `resultados` nem `votos`. As regras, na ordem em que decidem:

| Nº  | Condição                                                                                                  | Método                               | Classe                           | Confiança |
| --- | --------------------------------------------------------------------------------------------------------- | ------------------------------------ | -------------------------------- | --------- |
| 1   | A proposição afetada é um requerimento e a espécie dele está no cadastro                                  | `proposicao_afetada`                 | a da espécie                     | alta      |
| 1   | Idem, sem espécie no cadastro                                                                             | `proposicao_afetada_sem_especie`     | `requerimento_nao_especificado`  | baixa     |
| 2   | Há registro de abertura lançado antes do primeiro voto e ele diz "Continuação da votação"                 | `abertura_continuacao`               | `requerimento_procedimental`     | média     |
| 2   | Há registro, mas outra votação nominal da mesma proposição, já encerrada, carrega o mesmo registro        | `abertura_ja_usada`                  | `requerimento_procedimental`     | baixa     |
| 2   | O registro nomeia um item (DTQ, emenda, requerimento, redação final, recurso)                             | `abertura_do_item`                   | a do texto                       | alta      |
| 2   | O registro abre a fase de votação do texto, até 10 minutos antes do primeiro voto                         | `abertura_de_fase_recente`           | texto principal, substitutivo ou parecer | média |
| 2   | Idem, mais de 10 minutos antes                                                                            | `abertura_de_fase_antiga`            | idem                             | baixa     |
| 3   | Sem registro, e uma votação anterior do dia, da mesma proposição, já teve abertura de texto, emenda ou destaque | `sem_abertura_em_fase_de_votacao` | `nao_identificado`               | nenhuma   |
| 3   | Sem registro, proposição nunca votada, nenhum requerimento de obstrução apresentado, requerimento de urgência apresentado há até 30 dias | `sem_abertura_com_urgencia_recente` | `requerimento_de_urgencia` | média |
| 3   | Idem, há mais de 30 dias                                                                                  | `sem_abertura_com_urgencia_antiga`   | `requerimento_de_urgencia`       | baixa     |
| 3   | Sem registro, nos demais casos                                                                            | `sem_abertura`                       | `requerimento_procedimental`     | baixa     |

- **Por que a ausência de registro indica requerimento.** O campo de abertura só registra a fase de votação do texto e os itens dela. Requerimento de retirada de pauta, de adiamento e de urgência não ganham esse registro. Das 957 votações sem registro lançado antes do primeiro voto, 83% são requerimentos.
- **Por que "Continuação da votação" indica requerimento.** O registro marca a retomada da votação em outra sessão. O que se vota em seguida, sem registro próprio, é requerimento de obstrução: 55 de 57.
- **Texto principal ou substitutivo.** "Votação em turno único." não diz qual texto. A regra responde `substitutivo` quando já existe substitutivo, subemenda substitutiva ou PLV entre os objetos apresentados, ou quando o último parecer apresentado antes do voto fala em um.
- **Ligação com o objeto (`id_objeto`).** O número citado no registro ("Emenda de Plenário nº 7", "DTQ 2") é casado com os objetos possíveis já apresentados, pelo tipo e pelo número. Só liga quando há um único candidato.
- **A confiança vem da natureza da evidência, e não do acerto medido.** O acerto por método está na seção 5.3.

**`evidencia_em`.** É o maior horário entre as evidências usadas. As regras 2 e 3 dependem do estado no instante da abertura (o registro existe ou não, já foi usado ou não, quanto tempo passou): para elas vale o último segundo antes do primeiro voto. Só a regra 1 dispensa esse estado. Nela vale a apresentação do requerimento, e por isso só ela aparece na véspera.

### 4.4 Objeto auditado

Lê o texto do resultado, tira as palavras de desfecho e classifica. O registro de abertura, de qualquer horário, só entra para especificar o que o resultado deixa em aberto:

| O resultado diz                         | Quem especifica                                                         | `metodo`                          |
| --------------------------------------- | ----------------------------------------------------------------------- | --------------------------------- |
| "Rejeitada a Emenda de Plenário nº 2"   | a abertura, se fala em DTQ da mesma emenda: vira `destaque_de_emenda`   | `descricao+abertura`              |
| "Rejeitado o destaque."                 | a abertura: emenda, texto ou preferência                                | `descricao+abertura`              |
| "Rejeitado o Requerimento."             | a abertura, se nomeia o requerimento                                    | `descricao+abertura`              |
| "Rejeitado o Requerimento."             | o cadastro, se a votação foi registrada na tramitação de um requerimento | `descricao+proposicao`           |
| "Rejeitado o Requerimento."             | a tramitação: registrada na tramitação da própria matéria, é `requerimento_procedimental` | `descricao+tramitacao_da_materia` |

- "Registrada na tramitação de" é a parte do id da votação antes do hífen. A última linha da tabela se apoia em um fato medido: dos 275 requerimentos de urgência que o texto do resultado confirma, 272 têm um requerimento nesse prefixo, 3 têm prefixo fora do cadastro e nenhum tem a própria matéria.
- Quando abertura e resultado nomeiam famílias diferentes, vale o resultado e a linha fica com `conflito_com_a_abertura` (33 casos; quase sempre abertura que ficou de uma votação anterior).
- O auditado **não** usa as inferências indiretas do prévio (ausência de registro, urgência pendente, registro já usado). Se usasse, deixaria de ser régua.

Composição do auditado: 1.385 votações decididas só pelo resultado, 558 com a abertura, 576 pela tramitação da matéria, 24 pelo cadastro, 1 só pela abertura. Confiança alta em 1.362, média em 1.144, baixa em 38.

## 5. Medidas em 2019–2024

Todas saem de `python -m lab.objetos` (chave `padrao` do JSON). Valem para as 2.544 votações nominais; restringindo às 2.525 elegíveis, o acerto de família passa de 93,8% para 93,9%.

### 5.1 Cobertura por horizonte

| Horizonte      | Votações com classe prévia | Parcela |
| -------------- | -------------------------: | ------: |
| H1 — Véspera   |                        129 |    5,1% |
| H2 — Abertura  |                      2.470 |   97,1% |

- Em H1 só aparecem requerimentos: 117 de urgência, 6 procedimentais e 6 sem espécie. Nenhum registro de abertura foi lançado antes do dia da sessão.
- O registro de abertura existe para 1.741 votações; em 1.587 foi lançado antes do primeiro voto e em 154, depois. O prévio não usa os 154.

### 5.2 Concordância entre prévio e auditado

| Recorte | Votações | Identificadas | Mesma família | Acerto de família | Mesma classe | Outra espécie | Família errada | Acerto de classe |
| ------- | -------: | ------------: | ------------: | ----------------: | -----------: | ------------: | -------------: | ---------------: |
| Tudo    |    2.544 |         2.470 |         2.316 |             93,8% |        2.211 |           103 |            154 |            89,6% |
| 2019    |      316 |           309 |           275 |             89,0% |          257 |            16 |             34 |            83,7% |
| 2020    |      393 |           392 |           380 |             96,9% |          365 |            15 |             12 |            93,1% |
| 2021    |      755 |           726 |           677 |             93,3% |          645 |            32 |             49 |            88,8% |
| 2022    |      507 |           476 |           445 |             93,5% |          425 |            20 |             31 |            89,3% |
| 2023    |      300 |           299 |           286 |             95,7% |          274 |            12 |             13 |            91,6% |
| 2024    |      273 |           268 |           253 |             94,4% |          245 |             8 |             15 |            91,4% |

Os acertos são sobre as identificadas. O acerto de classe exclui 2 votações em que o auditado não sabe a espécie.

### 5.3 Por método e por confiança

| Método                               | Confiança | Votações | Acerto de família | Acerto de classe |
| ------------------------------------ | --------- | -------: | ----------------: | ---------------: |
| `abertura_do_item`                   | alta      |    1.139 |             99,5% |            99,4% |
| `proposicao_afetada`                 | alta      |      141 |              100% |             100% |
| `abertura_de_fase_recente`           | média     |      203 |             93,6% |            72,4% |
| `sem_abertura_com_urgencia_recente`  | média     |      124 |             99,2% |            89,5% |
| `abertura_continuacao`               | média     |       57 |             96,5% |            96,5% |
| `sem_abertura`                       | baixa     |      541 |             83,4% |            82,2% |
| `abertura_de_fase_antiga`            | baixa     |      149 |             83,9% |            75,8% |
| `sem_abertura_com_urgencia_antiga`   | baixa     |       75 |             92,0% |            57,3% |
| `abertura_ja_usada`                  | baixa     |       38 |             68,4% |            68,4% |
| `proposicao_afetada_sem_especie`     | baixa     |        3 |              100% |               0% |
| `sem_abertura_em_fase_de_votacao`    | nenhuma   |       74 |                 — |                — |

| Confiança | Votações | Parcela | Acerto de família | Acerto de classe |
| --------- | -------: | ------: | ----------------: | ---------------: |
| alta      |    1.280 |   50,3% |             99,5% |            99,5% |
| média     |      384 |   15,1% |             95,8% |            81,5% |
| baixa     |      806 |   31,7% |             83,6% |            77,7% |
| nenhuma   |       74 |    2,9% |                 — |                — |

### 5.4 Precisão por classe prévia

"Quando o prévio diz X, quantas vezes o auditado concorda."

| Classe prévia                   | Votações | Família certa | Classe certa |
| ------------------------------- | -------: | ------------: | -----------: |
| `destaque_de_texto`             |      534 |          100% |         100% |
| `destaque_de_emenda`            |      467 |         99,8% |        99,8% |
| `emenda`                        |       57 |          100% |         100% |
| `destaque_de_preferencia`       |       40 |         92,5% |        90,0% |
| `parecer`                       |       53 |         94,3% |        94,3% |
| `requerimento_de_urgencia`      |      329 |         97,9% |        86,3% |
| `requerimento_procedimental`    |      679 |         84,4% |        83,5% |
| `substitutivo`                  |      139 |         91,4% |        87,8% |
| `texto_principal`               |      160 |         86,3% |        55,0% |
| `requerimento_nao_especificado` |        6 |          100% |        50,0% |
| `redacao_final`, `recurso`, `outro` |    6 |          100% |         100% |
| `nao_identificado`              |       74 |             — |            — |

### 5.5 Cobertura por classe auditada

"Do que o auditado diz ser X, quanto o prévio enxergou."

| Classe auditada                 | Votações | Prévio identificou | Na mesma família | Na mesma classe | Visível na véspera |
| ------------------------------- | -------: | -----------------: | ---------------: | --------------: | -----------------: |
| `requerimento_procedimental`    |      639 |                631 |      603 (94,4%) |     565 (88,4%) |                  6 |
| `destaque_de_texto`             |      562 |                546 |      535 (95,2%) |     534 (95,0%) |                  0 |
| `destaque_de_emenda`            |      491 |                474 |      466 (94,9%) |     466 (94,9%) |                  0 |
| `requerimento_de_urgencia`      |      293 |                293 |       293 (100%) |     284 (96,9%) |                120 |
| `substitutivo`                  |      221 |                216 |      172 (77,8%) |     122 (55,2%) |                  0 |
| `texto_principal`               |      136 |                123 |       93 (68,4%) |      88 (64,7%) |                  0 |
| `emenda`                        |       85 |                 71 |       57 (67,1%) |      57 (67,1%) |                  0 |
| `parecer`                       |       55 |                 55 |       50 (90,9%) |      50 (90,9%) |                  0 |
| `destaque_de_preferencia`       |       37 |                 37 |       36 (97,3%) |      36 (97,3%) |                  0 |
| `recurso`                       |       13 |                 13 |        2 (15,4%) |       2 (15,4%) |                  0 |
| `requerimento_nao_especificado` |        5 |                  5 |         5 (100%) |       3 (60,0%) |                  3 |
| `redacao_final`                 |        4 |                  3 |        3 (75,0%) |       3 (75,0%) |                  0 |
| `outro`                         |        3 |                  3 |        1 (33,3%) |       1 (33,3%) |                  0 |

### 5.6 Matriz de confusão por família

Linhas: prévio. Colunas: auditado.

| Prévio \ Auditado  | texto_base | emenda | destaque | requerimento | outro | Total |
| ------------------ | ---------: | -----: | -------: | -----------: | ----: | ----: |
| texto_base         |    **265** |      4 |        1 |           24 |     5 |   299 |
| emenda             |          0 | **523** |        1 |            0 |     0 |   524 |
| destaque           |          1 |      0 |  **571** |            2 |     0 |   574 |
| requerimento       |         72 |     18 |       10 |      **901** |    13 | 1.014 |
| outro              |          1 |      0 |        0 |            2 | **56** |    59 |
| nao_identificado   |         18 |     31 |       16 |            8 |     1 |    74 |
| Total              |        357 |    576 |      599 |          937 |    75 | 2.544 |

A matriz por classe está no JSON (`matriz_de_classes`).

### 5.7 Onde erra

| Erro                                                         | Votações | Causa                                                                                                  |
| ------------------------------------------------------------ | -------: | ------------------------------------------------------------------------------------------------------ |
| Prévio diz requerimento; era texto-base                      |       72 | O registro de abertura foi lançado depois do primeiro voto, ou não existe. A ausência é lida como requerimento |
| Prévio diz texto principal; era substitutivo                 |       50 | O registro é genérico e nenhum substitutivo ou PLV aparecia entre os objetos                           |
| Prévio diz urgência; era requerimento procedimental          |       38 | A regra da urgência pendente, sobretudo com requerimento apresentado há mais de 30 dias                |
| Prévio diz requerimento; era emenda ou destaque              |       28 | Registro de abertura lançado depois do primeiro voto                                                   |
| Prévio diz texto-base; era requerimento                      |       24 | Requerimento votado logo depois de aberta a fase de votação do texto                                   |
| Prévio diz requerimento; era recurso ou parecer              |       13 | Recurso quase nunca tem registro de abertura: só 2 de 13 identificados                                 |
| Prévio não identifica (meio da votação de destaques)         |       74 | Sem registro, e a sequência do dia não decide entre emenda, destaque e texto                           |

### 5.8 Ligação com o objeto

| Medida                                         | Valor |
| ---------------------------------------------- | ----: |
| Prévio com `id_objeto`                         | 1.008 |
| Auditado com `id_objeto`                       |   998 |
| Os dois com `id_objeto`                        |   893 |
| Mesmo objeto nos dois                          |   890 |

- Emendas de Plenário citadas com número: 294 de 294 ligadas. Emendas de comissão e do Senado: 0 de 130. Elas não estão entre os objetos possíveis da fonte (as de MPV são do Congresso).
- Destaques: a fonte só tem o DTQ como objeto a partir de 2022. De 2022 em diante, 176 de 226 destaques com número foram ligados; antes, nenhum de 348.

## 6. O prévio lê o desfecho?

Quatro evidências de que não. Nenhuma é prova definitiva.

1. **Assinatura.** A função do prévio não recebe `resultados` nem `votos`, e um teste confere que o código dela não cita `descricao`, `aprovacao`, placar nem a função que lê o resultado.
2. **Adulteração.** Com todas as descrições embaralhadas entre as votações, a aprovação invertida e os placares trocados, `objeto_previo` e `objetos_possiveis` saem idênticos na base real. O auditado muda em mais de 30% das linhas.
3. **Futuro envenenado.** Para a votação V, adulterei tudo que não era público quando V abriu: o catálogo das votações seguintes, os registros de V lançados do primeiro voto em diante, os registros de votações ainda não encerradas, os objetos ainda não apresentados. A linha de V não muda. Uma versão trapaceira da regra, que aceita o registro tardio, é acusada pelo mesmo teste. Cortar a base em qualquer instante também não muda as linhas anteriores.
4. **Taxa de aprovação.** Se a classe prévia carregasse o desfecho, ela separaria aprovadas de rejeitadas melhor do que a auditada. Acontece o contrário:

| Classe                       | Aprovação pela classe prévia | Aprovação pela classe auditada |
| ---------------------------- | ---------------------------: | -----------------------------: |
| `requerimento_de_urgencia`   |                 85,1% (329) |                    95,2% (293) |
| `requerimento_procedimental` |                 22,5% (670) |                    11,6% (639) |
| `texto_principal`            |                 86,9% (160) |                    97,8% (136) |
| `substitutivo`               |                 89,2% (139) |                    97,7% (221) |
| `parecer`                    |                  94,3% (53) |                     98,2% (55) |
| `destaque_de_emenda`         |                 15,5% (459) |                    14,7% (484) |
| `emenda`                     |                  49,1% (57) |                     49,4% (85) |
| `destaque_de_preferencia`    |                  23,1% (39) |                     24,3% (37) |

Entre parênteses, as votações com aprovação informada. Destaque de texto fica fora: a fonte não informa aprovação em "Mantido o texto".

- Em todas as classes a taxa prévia é igual ou menos extrema que a auditada. É o que se espera de uma classe correta com ruído.
- **Dentro de cada classe auditada, acertar não anda junto com aprovar:**

| Classe auditada              | Aprovação quando o prévio acertou a família | Quando não acertou |
| ---------------------------- | ------------------------------------------: | -----------------: |
| `substitutivo`               |                                 97,7% (172) |         98,0% (49) |
| `texto_principal`            |                                  97,8% (93) |         97,7% (43) |
| `emenda`                     |                                  49,1% (57) |         50,0% (28) |
| `requerimento_procedimental` |                                 11,3% (603) |         16,7% (36) |
| `destaque_de_emenda`         |                                 15,5% (459) |          0,0% (25) |

- **Um ponto a vigiar:** as 25 emendas destacadas que o prévio não enxergou foram todas rejeitadas. Com taxa de base de 15%, isso acontece por acaso em cerca de 2% das vezes. A amostra é pequena e não achei mecanismo, mas fica registrado.

**O que o prévio carrega de legítimo.** O método em si separa desfechos: "Continuação da votação" tem 3,5% de aprovação; sem registro, 20%; abertura de fase recente, 94%. Isso é a classe do objeto, conhecida antes do voto, e não o resultado. Requerimento de obstrução perde quase sempre.

## 7. Variante com o prefixo do id (decisão do coordenador)

O id da votação é `{proposição}-{sequência}`. A primeira parte é a proposição em cuja tramitação a votação foi registrada. Em 173 votações ela não é a proposição afetada: é um requerimento (167 vezes, 156 de urgência e 10 de quebra de interstício) e a fonte dá como afetado o projeto a que ele se refere.

Com `usar_prefixo_do_id=True` entra a regra `proposicao_do_registro`, e a regra da urgência pendente deixa de ser necessária:

| Medida                              | Padrão | Com o prefixo |
| ----------------------------------- | -----: | ------------: |
| Acerto de família                   |  93,8% |         93,8% |
| Acerto de classe                    |  89,6% |         91,2% |
| Precisão de `requerimento_de_urgencia` | 86,3% |        100% |
| Cobertura na véspera (H1)           |   5,1% |         10,0% |
| Votações com confiança alta         |  1.280 |         1.446 |

- **Por que está desligada por padrão.** O protocolo diz que a premissa dá o dia, a proposição afetada e o tipo dela. O id não está na lista. A sequência depois do hífen é atribuída no registro do resultado, e eu não a uso. O prefixo não depende do desfecho: há aprovados e rejeitados nos dois lados.
- **Minha recomendação:** ligar, e registrar no contrato de `votacoes` uma coluna de premissa com a proposição do registro. O coordenador já usa o prefixo para escolher a proposição afetada; em 173 votações a escolha falha porque a fonte não lista o requerimento entre as afetadas.

## 8. Período lacrado: só estrutura

Rodei as regras às cegas em 2025–2026. Não li nem medi descrição, aprovação ou placar. As contagens saem de `objetos.estrutura`, que não recebe resultado. **Elas vieram de um roteiro de rascunho** que monta a base em memória com `lab.lacre.tabelas_para_auditoria_estrutural`; para virar número publicado, o coordenador precisa ligar `objetos.estrutura` a `lab.qualidade` (seção 11).

| Medida                                   | 2019–2024 | 2025–2026 |
| ---------------------------------------- | --------: | --------: |
| Votações                                 |     2.544 |       603 |
| Com classe prévia na abertura            |     97,1% |     97,3% |
| Com classe prévia na véspera             |      5,1% |      3,6% |
| Com registro de abertura antes do voto   |     62,4% |     49,9% |
| Confiança alta                           |     50,3% |     31,8% |
| Confiança média                          |     15,1% |     24,7% |
| Confiança baixa                          |     31,7% |     40,8% |
| Sem identificação                        |      2,9% |      2,7% |

| Método                               | 2025–2026 |   | Classe prévia                | 2025–2026 |
| ------------------------------------ | --------: | - | ---------------------------- | --------: |
| `sem_abertura`                       |       197 |   | `requerimento_procedimental` |       210 |
| `abertura_do_item`                   |       166 |   | `destaque_de_texto`          |       107 |
| `abertura_de_fase_recente`           |        96 |   | `requerimento_de_urgencia`   |        88 |
| `sem_abertura_com_urgencia_recente`  |        44 |   | `texto_principal`            |        61 |
| `abertura_de_fase_antiga`            |        27 |   | `substitutivo`               |        58 |
| `proposicao_afetada`                 |        26 |   | `destaque_de_emenda`         |        32 |
| `sem_abertura_com_urgencia_antiga`   |        19 |   | `nao_identificado`           |        16 |
| `sem_abertura_em_fase_de_votacao`    |        16 |   | `destaque_de_preferencia`    |        12 |
| `abertura_continuacao`               |         9 |   | `emenda`                     |        11 |
| `abertura_ja_usada`                  |         3 |   | `parecer`, `redacao_final`, `recurso` | 8 |

- Objetos possíveis no período: 30.583 linhas, para 579 das 603 votações.
- **A composição mudou.** O método mais confiável cai de 45% para 28% das votações e a ausência de registro sobe de 21% para 33%. Se o acerto por método se mantiver, o acerto de família no período lacrado fica perto de 92%. Isso é projeção, e não medida.
- As 2.544 linhas de 2019–2024 saem idênticas quando o período lacrado entra na rodada.

## 9. Conferência de amostra na API (fora do código versionado)

O texto do resultado diz "Rejeitado o Requerimento." e não diz qual. A API de tramitações da proposição traz a sequência inteira, com o despacho "Votação do Requerimento do Dep. X, que solicita a retirada de pauta...". Sorteei 6 votações por ano entre as que o auditado marcou como `descricao+tramitacao_da_materia`, localizei o resultado pelo placar e li o despacho anterior com a mesma regra de leitura.

| Espécie lida na tramitação   | Votações |
| ---------------------------- | -------: |
| Retirada de pauta            |       17 |
| Adiamento da votação         |        7 |
| Votação parcelada            |        4 |
| Adiamento da discussão       |        3 |
| Encerramento da discussão    |        3 |
| Votação nominal de outro requerimento |  1 |
| Requerimento de urgência     |        0 |

- 35 de 36 localizadas (em uma a API não respondeu). **As 35 são requerimentos procedimentais; nenhuma é de urgência.** Isso sustenta a regra do auditado.
- Nessas 35 o prévio dizia `requerimento_procedimental` em 33, `requerimento_de_urgencia` em 1 e `substitutivo` em 1.
- Vale só como conferência: 36 chamadas, roteiro de rascunho, não reproduzido por comando versionado.
- **As tramitações fechariam a maior fraqueza do método** (seção 10, item 1). Os despachos de um dia têm todos o horário do início da sessão, então servem para auditar a espécie, e não, sozinhos, como evidência com horário.

## 10. Limites

1. **Requerimentos de andamento não têm evidência positiva antes do voto.** São 639 votações (25%). O prévio os reconhece pela falta de registro e não sabe a espécie. E a espécie decide quem vota Sim: retirada de pauta é da oposição, encerramento de discussão é da maioria.
2. **Texto-base depende de um registro genérico.** Entre a abertura da fase e a votação do texto podem ser votados requerimentos. A regra usa a espera de 10 minutos como sinal, e distingue mal texto original de substitutivo.
3. **Registro lançado depois do primeiro voto é invisível.** São 154 votações. Parte vira `nao_identificado`, parte vira requerimento por engano.
4. **A véspera é quase vazia.** Com dados oficiais, o objeto só se conhece no dia.
5. **Regras e medidas no mesmo período.** Os limiares (10 minutos, 30 dias) e as expressões foram escolhidos olhando 2019–2024. Não há medida fora da amostra.
6. **O auditado é regra, e não gabarito.** A régua tem 33 conflitos com a abertura e 576 classes inferidas pela tramitação.
7. **A fonte muda no tempo.** Destaque só é objeto de 2022 em diante; requerimento de obstrução como objeto é raro antes de 2021. A regra da urgência pendente acerta 67 de 68 em 2023–2024 e 65 de 102 em 2019–2021.
8. **Evidência por ausência só existe no modo reconstruído.** Em operação ao vivo, "não há registro de abertura" exige acompanhar as tramitações em tempo real.
9. **`dataApresentacao` é declarada.** A lacuna 2 mostra que o cadastro pode ser posterior à data declarada. Se for, um objeto conta como conhecido antes de existir no sistema.

## 11. O que o coordenador precisa editar para integrar

| Onde                         | Edição                                                                                                                    |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `lab/__init__.py`            | `contratos.registrar(objetos.TABELAS)`, depois do registro de `legislativo`                                               |
| `lab/canonico.py`            | Em `construir`, depois de `legislativo.construir`: `saida.update(objetos.construir(pasta_bruta, saida, incluir_prova))`. Com `incluir_prova=True` a base tem de ir inteira: as regras olham o histórico da proposição |
| `lab/tempo.py`               | Dois métodos na `Visao`, como `registros_previos_da_votacao`: a linha de `objeto_previo` da própria votação com `evidencia_em` anterior ao corte, e os `objetos_possiveis` dela com `conhecido_em` anterior ao corte. Referência: `objetos.previo_visivel` e `objetos.possiveis_visiveis` |
| `lab/vazamento.py`           | Em `envenenar`, poupar as linhas da votação-alvo em `objeto_previo` (`evidencia_em < instante`) e em `objetos_possiveis` (`conhecido_em < instante`), como já faz com `registros_previos`. Sem isso o veneno adultera entrada legítima |
| `lab/qualidade.py`, relatório | Chamar `objetos.estrutura` nos dois lados do lacre e `objetos.medidas` só no desenvolvimento. `medidas` recusa data de 2025 em diante |
| `lab/objetos.py`             | Trocar `ler_proposicoes` pela tabela canônica `proposicoes` da lacuna 2, para usar a mesma data pública. Não fiz porque não podia depender dela |
| `testes/test_objetos.py`     | O acessório `contratos_com_objetos` fica redundante. **`test_linha_da_propria_votacao_precisa_de_entrega_a_parte` passa a falhar quando `envenenar` for estendido**: ele documenta a falta. Trocar por um teste positivo |
| `docs/dicionario-de-dados.md` | Gerar de novo; os contratos já trazem origem e descrição de cada coluna                                                  |
| `docs/protocolo.md`, decisões | A seção 3 diz que a premissa dá só a proposição e o tipo, e a seção 10 diz que características da votação não entram. Se `objeto_previo` virar entrada em H2, as duas mudam. Decisões a registrar: objeto prévio como entrada; prefixo do id; o que fazer com as votações de 2020 (seção 12) |

**Extensão do envenenamento, descrita.** `vazamento.conferir` já roda com as três tabelas registradas: a visão comum só entrega histórico, sem nada da própria votação, e quem lê a tabela inteira é pego (teste `test_vazamento_conferir_aceita_as_tabelas_novas`). O que falta é a entrega à parte da linha da própria votação, nas duas tabelas de entrada. Enquanto ela não existir, uma variável que use `objeto_previo` da votação-alvo não tem por onde recebê-la.

## 12. Achados que não são da lacuna 1

1. **O prefixo do id identifica o requerimento votado** (seção 7). Vale também para a proposição afetada: em 173 votações `votacoes.id_proposicao` é o projeto, e não o requerimento que se votou.
2. **Em 2020, `aberta_em` é o encerramento.** Em 373 das 393 votações de 2020 e em 94 das 755 de 2021, todos os votos têm o mesmo segundo. O corte de H2 e H3 cai no fim da votação, e um registro lançado durante ela conta como anterior. O prévio de 2020 tem cobertura maior por isso (99,7%), e a espera de 10 minutos quase nunca se cumpre lá (4 recentes contra 43 antigas).
3. **`resultados.classe_pela_descricao` erra em 122 votações.** Rotula como "emenda" 72 votações de texto-base, quase todas "Proposta de Emenda à Constituição", e como "destaque" 50 pareceres ("na parte em que manifesta..."). A coluna já é campo de resultado; o erro só afeta relatório.
4. **`ultimaAberturaVotacao` é o último registro antes do resultado, e não antes do voto.** Se um novo registro de abertura é lançado durante a votação, o anterior some da fonte. É perda de informação, e não vazamento.

## 13. Suposições

| Nº  | Suposição                                                                                                             |
| --- | --------------------------------------------------------------------------------------------------------------------- |
| S1  | `dataApresentacao` é o instante em que o documento se tornou público                                                  |
| S2  | Sigla e espécie de uma proposição são as do protocolo e não mudam depois                                              |
| S3  | A lista de objetos possíveis é fotografia da captura; filtrada pela apresentação, reproduz o que existia na época     |
| S4  | O horário do registro de abertura é o do lançamento real                                                              |
| S5  | No modo reconstruído, a falta de registro antes do corte é informação legítima                                        |
| S6  | Requerimento de urgência sempre tem tramitação própria; o votado na tramitação da matéria é procedimental. Usada só no auditado; sustentada por 275 de 275 urgências confirmadas e 35 de 35 na conferência pela API |
| S7  | `aberta_em` é o início da votação. Falsa em 2020 e em parte de 2021                                                   |
| S8  | Os limiares de 10 minutos e 30 dias valem fora de 2019–2024                                                           |
| S9  | Linha que só usa a premissa (requerimento afetado sem espécie no cadastro, 3 casos) recebe `evidencia_em` igual ao último segundo da véspera |
| S10 | Os três links da amostra abrem as páginas certas. Testei um de cada tipo                                              |

## 14. Amostra para conferência humana

`docs/curadoria/objetos-amostra.csv`: 150 votações de 2019–2024, 25 por ano. Dentro do ano as classes auditadas se revezam, para que classe rara também apareça. Sorteio com semente fixa; um teste confere que o arquivo é o que o código gera.

| Coluna                                                    | Conteúdo                                                        |
| --------------------------------------------------------- | --------------------------------------------------------------- |
| `id_votacao`, `data`, `aberta_em`, `proposicao_afetada`   | Identificação                                                   |
| `texto_da_abertura`, `abertura_antes_do_primeiro_voto`    | Registro de abertura e se ele era visível antes do voto         |
| `texto_da_ultima_apresentacao`                            | Último documento apresentado na proposição                      |
| `previo_*`                                                | Classe, subtipo, objeto, método e confiança do prévio           |
| `auditado_*`                                              | O mesmo, do auditado                                            |
| `descricao_oficial`                                       | Texto do resultado                                              |
| `link_da_tramitacao`, `link_da_sessao`, `link_da_votacao_na_api` | Ficha de tramitação no portal, página da sessão e a votação na API |
| `conferido_por`, `objeto_correto`, `observacao`           | **Vazias. Quem confere preenche**                               |

A ficha de tramitação é o melhor lugar para conferir: mostra, em ordem, o despacho que anuncia o que se vota e o resultado com o placar.
