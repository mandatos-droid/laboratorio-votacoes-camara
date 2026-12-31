# Revisão independente do alvo de participação

Data: 31/12/2026. Alvo: os quatro commits sobre `c8aadb5`: `a1144ff` (contrato), `3b69d19` (regras P1 a P4), `c235c1c` (laboratório) e `d55078f` (regras medidas nas três rodadas). Li o protocolo, o contrato, o código e os testes. Refiz as regras P em dado real com código meu, que parte das tabelas canônicas e não importa o cálculo do projeto. Testei o caminho do laboratório só em base sintética. Comparei o alvo do voto antes e depois. Mudei o programa de propósito em 43 pontos para ver se os testes acusam. Não tive acesso à conclusão de quem construiu, salvo o que está nos commits, nas decisões e o relato, no pedido da revisão, de que a P4 perde para a P3. Nenhum candidato de participação foi medido em dado real.

**Veredito:** o programa pode medir o primeiro ciclo de participação, **com correções no registro do ciclo**: a conta está certa, não achei vazamento e o alvo do voto não mudou; mas quatro limites da régua e do dado têm de estar escritos antes da medida.

| Gravidade | Quantos | Achados |
| --- | --- | --- |
| Bloqueia | 0 | – |
| Importante | 4 | 1 a 4 |
| Menor | 6 | 5 a 10 |

**Antes do primeiro ciclo:** pôr os achados 1 a 4 nas `ressalvas` do registro. Nenhum deles pede mudança de código. O 5 decide se H3 pode andar no mesmo ciclo que H1 e H2.

## Achados

### 1. Em H3 a régua deixa um ganho fácil na mesa — importante

**O que está errado.** A P4 cruza a orientação com a última votação do dia, mas joga fora o histórico do deputado, que a P3 usa. Nenhuma regra junta os três sinais. A referência é uma ou outra, inteira.

**Evidência.** Conta feita só com os números já publicados em `relatorios/regras-de-participacao.json` (`geral` e `partido_em_obstrucao`), sem ajustar nada:

| Rodada | P3 | P4 | P3 fora da obstrução | P4 fora da obstrução | P4 na obstrução e P3 no resto | Contra a referência |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0,4359 | 0,4393 | 0,4278 | 0,4391 | 0,4282 | −1,8% |
| 2 | 0,4132 | 0,4116 | 0,3997 | 0,4119 | 0,3998 | −2,9% |
| 3 | 0,4152 | 0,4275 | 0,4133 | 0,4276 | 0,4133 | −0,5% |

**Risco.** Uma troca de regra sem modelo nenhum já melhora a referência nas três rodadas. "Vence sem relevância" conta como ganho. Um candidato pode ter ganho em H3 só por juntar duas regras que já existem. É a mesma lição da regra 8 no voto, que a seção 4.1 quis evitar. Não calculei o intervalo dessa combinação, então não afirmo que ela venceria.

**A régua de quatro regras é mais fraca que a de duas?** Não. Ela contém o que o protocolo 2.0 pedia, e a referência é a melhor no próprio teste. Ela só não é tão forte quanto parece em H3.

**Correção sugerida.** Não mudar as regras P agora: já foram medidas. Escrever nas `ressalvas` a tabela acima e dizer que ganho em H3 abaixo de uns 3% pode ser só a combinação de P3 e P4. Pôr no ciclo um candidato da família `regras` com as quatro regras P, para servir de comparação. Se o responsável quiser uma P5, ela é definida por escrito, por decisão nova, antes do ciclo.

### 2. O alvo só existe em votação que alcançou quórum — importante

**O que está errado.** A base não tem as votações encerradas por falta de quórum. Saber que a votação está na base já diz que uns 257 deputados registraram. Isso só se sabe depois.

**Evidência.**

- Nas 3.152 votações elegíveis, o menor número de Sim, Não e Abstenção somados é 256. O menor número de Sim ou Não é 252. Não há nenhuma abaixo.
- `docs/base.md`, linha 80, registra 10 votações sem quórum que só a segunda fonte tem, fora da base. A contagem não foi refeita para 2025–2026.

**Risco.** No voto isso pesa pouco. Aqui é o próprio alvo. A taxa de registro (0,775 a 0,785) e as probabilidades valem para "votação que valeu". Lidas como previsão de presença antes da votação, são otimistas, e mais nos dias de obstrução, em que o objetivo é derrubar o quórum. A comparação entre candidato e regra é justa, porque os dois são medidos nas mesmas linhas.

**Correção sugerida.** Escrever o limite nas `ressalvas` e na leitura do resultado: a previsão é condicionada a a votação ter tido quórum.

### 3. O histórico conta como ausência o tempo fora do mandato — importante

**O que está errado.** `dep_participacao` divide pelos registros possíveis desde o primeiro voto, sem descontar o tempo em que o deputado não estava em exercício (`lab/variaveis.py`, linha 30: "Licença não é descontada"). Suplente que sai e volta, e titular que foi ministro ou secretário, aparecem como faltosos. A P2 e a P3 usam esse número.

**Evidência.** Refiz o denominador só com votações em que o deputado estava em exercício. Nas linhas em que o denominador usado passa do meu em mais de 10% (H2):

| Rodada | Parcela das linhas | Deputados | Registro real | Média prevista pela P2 | Log loss da P2: nessas linhas / nas outras | Log loss da P3: nessas linhas / nas outras |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 6,0% | 77 | 0,749 | 0,614 | 0,615 / 0,497 | 0,501 / 0,432 |
| 2 | 6,1% | 78 | 0,761 | 0,628 | 0,597 / 0,504 | 0,456 / 0,411 |
| 3 | 11,1% | 106 | 0,786 | 0,645 | 0,563 / 0,485 | 0,447 / 0,411 |

**Risco.** A P2 está como foi definida, e por isso não é defeito de código. Mas a régua erra de forma previsível em 6% a 11% das linhas. Se elas fossem tão fáceis quanto as outras, o log loss da P2 cairia de 1,1% a 1,8%, e o da P3 de 0,7% a 1,0%. É uma ordem de grandeza, não a medida de uma regra nova. As árvores recebem `dep_votos`, que junto com `dep_participacao` revela o denominador. Podem aprender a correção e ganhar por isso.

**Correção sugerida.** Escrever nas `ressalvas`. Se houver ganho em H1 ou H2, o revisor do ciclo abre o resultado nessas linhas antes de ele contar. Uma variável que desconte o tempo fora do exercício é mudança de contrato, em ciclo próprio.

### 4. O sinal novo de H3 é quase todo a orientação de obstrução, e a hora dela não é conhecida — importante

**O que está errado.** A orientação da própria votação entra em H3 porque o protocolo a supõe pública antes do voto. A seção 3 do protocolo 1 já diz que é aproximação: a fonte não informa a hora. No voto, a orientação diz a direção. Aqui, "Obstrução" quase define o desfecho.

**Evidência**, do relatório publicado e refeita por mim:

| Rodada | Linhas com partido em obstrução | Dias | Registram | P3 nessas linhas | P4 nessas linhas | Efeito no log loss geral |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 9.616 (1,5%) | 39 | 18% | 0,969 | 0,455 | −0,0076 |
| 2 | 8.514 (2,9%) | 22 | 18% | 0,865 | 0,401 | −0,0135 |
| 3 | 958 (0,3%) | 18 | 16% | 1,039 | 0,412 | −0,0019 |

Fora dessas linhas, a P4 é pior que a P3 nas três rodadas (tabela do achado 1). Entre as regras P, tudo que H3 acrescenta a H2 vem da obstrução.

**Risco.** Se a orientação gravada for a que valia no fim da votação, e não no começo, parte do sinal é do próprio desfecho. Não há como verificar isso com esta base. O efeito é pequeno na rodada 3, onde quase não houve obstrução.

**Correção sugerida.** Dizer isso nas `ressalvas`. Ler todo ganho em H3 com e sem as linhas de obstrução. Um ganho que só exista nelas fica marcado como dependente da suposição.

### 5. A leitura à parte da obstrução não sai sozinha nos candidatos — menor

**O que está errado.** A seção 4.1 declara: em H3, as linhas em que o partido orienta Obstrução são lidas à parte. As regras P trazem isso em `partido_em_obstrucao`. No resultado de um ciclo, só aparece se o registro pedir `descricoes = ["orientacao_do_partido"]`. E `_categorica` (`lab/laboratorio.py`, linha 221) recusa essa variável se o ciclo também tiver H1 ou H2.

**Evidência.** `ciclos/LEIAME.md` diz "só em H3". `test_registro_recusado[descricao de H3]` confirma a recusa. A descrição traz só o log loss, sem taxa de registro nem intervalo. Usar a obstrução como recorte não resolve: ela tem 22 e 18 dias nas rodadas 2 e 3, abaixo do mínimo de 30, e sairia sem veredito.

**Risco.** Um ciclo com os três horizontes é medido uma vez só e fica sem a leitura que o protocolo declarou.

**Correção sugerida.** Registrar H3 em ciclo próprio, com a descrição. Ou gravar `partido_em_obstrucao` para todo candidato em H3.

### 6. Em H3, a rodada 3 perdeu uma conferência que existe no voto — menor

**O que está errado.** Na participação, as árvores do ciclo 1 só são refeitas nas rodadas 1 e 2 (`CONFERENCIA_DAS_VARIAVEIS`). Em H3 elas são o campeão do voto e têm número publicado também na rodada 3, em `relatorios/prova.json`. No alvo do voto, a conferência do campeão cobre essa rodada.

**Evidência.** Em sintético, troquei `afinidade`, `dep_votos` e `peso_sim` nas votações de teste da rodada 3, em H3. O ciclo de participação com árvores rodou até o fim. O resultado diz que as outras variáveis da rodada 3 não foram conferidas.

**Risco.** Pequeno. As três variáveis das regras P são conferidas nas três rodadas, o SHA-256 vai ao resultado e o limite está escrito. Mas o texto do limite sugere que não havia o que comparar, e em H3 há.

**Correção sugerida.** Em H3, refazer as árvores também na rodada 3 contra `relatorios/prova.json`.

### 7. O voto das previsões gravadas não é comparado com a base na hora do ciclo — menor

**O que está errado.** O desfecho do teste vem dos arquivos `regra-p<n>.parquet`. `participacao.rodar` confere o voto com a base quando os grava. O laboratório, ao lê-los, não confere de novo: só refaz o log loss e as probabilidades.

**Evidência.** Em sintético, troquei entre si o voto de duas linhas com a mesma probabilidade na P1 e na P2, uma que registrou e outra que não. O log loss das regras não muda, e o ciclo aceitou.

**Risco.** Só acontece com arquivo adulterado ou estragado. As regras P têm poucos grupos, e muitas trocas passam. O SHA-256 no resultado permite descobrir depois.

**Correção sugerida.** Em `_etapa_da_participacao`, comparar `primeira["voto"]` com `participacao.votos_das_linhas`. É uma linha.

### 8. "Menos de 20 votações passadas" conta desde o primeiro registro, e não desde a posse — menor

**O que está errado.** A seção 4.1 diz "deputado com menos de 20 votações passadas". A variável conta a partir do primeiro Sim ou Não. Quem está há 20 votações ou mais em exercício e registrou tarde, ou nunca, sai como "sem histórico".

**Evidência.** São 48, 137 e 11 linhas nas rodadas 1, 2 e 3 (H2). Registro real de 0,71, 0,67 e 0,82; a P2 deu 0,74, 0,77 e 0,77.

**Risco.** Nenhum nos números. A seção 4.1 aponta a variável pelo nome, e o contrato dela diz "desde a do primeiro voto". É só o texto do protocolo que pode ser lido de outro jeito.

**Correção sugerida.** Uma nota na próxima versão do protocolo.

### 9. Nomes e frases que podem enganar quem lê — menor

- `votos` e `taxa_de_sim`, no JSON, são linhas e taxa de registro. `como_ler` explica, no alto do arquivo. Quem extrair um trecho perde a explicação. No resultado do ciclo também há `votos` em `ajuste` e em `onde_e_medido`, e `no_geral_por_so_ter_um_dos_votos`.
- No painel, um ciclo só com a família `regras` mostra: "H1: não conferidas; nenhum candidato é de árvores: só as variáveis das regras P foram conferidas". A frase começa negando o que afirma depois.
- O painel não diz que o log loss mostrado em "iguais ao publicado", quando há árvores, é do alvo do voto e não da participação.
- `CLAUDE.md` descreve o comando e o módulo, e o que diz é verdade. A parte "Onde o projeto está" não fala do alvo novo.

**Correção sugerida.** Acrescentar ao JSON o par com nome próprio (`linhas`, `taxa_de_registro`) dentro de cada medida. Ajustar as duas frases do painel.

### 10. Travas sem teste — menor

Fiz 43 mutações: 23 em `lab/participacao.py` e 20 em `lab/laboratorio.py`. Rodei os testes de participação dos dois arquivos contra cada uma. Morreram 35. Sobreviveram 8:

| Mutação em `lab/participacao.py`, salvo a última | Leitura |
| --- | --- |
| Tirar o arredondamento na nona casa em `_em_faixas` | Equivalente: conferi todas as frações com denominador de 20 a 3.199, em 5 e 10 faixas, e nenhuma muda de faixa |
| `prever`: aceitar treino que termina no primeiro dia do teste (`>=` virou `>`) | Buraco: o teste só usa treino igual ao teste. As rodadas do projeto não caem nesse caso |
| `votos_das_linhas`: tirar `validate="one_to_one"` | Buraco: não há teste com voto repetido |
| `rodar`: comparar só a quantidade de linhas com as do voto | Buraco: os testes só tiram linha, não trocam. A comparação do voto, logo depois, pega parte dos casos |
| `ler_regras`: não conferir se as regras têm as mesmas linhas e votos | Buraco: sem teste |
| `conferir_com_as_variaveis`: comparar só a probabilidade, sem as linhas | Buraco: sem teste |
| `medir_horizonte`: exigir 3 dias em vez de 2 para comparar | Sem efeito aqui: toda rodada tem mais de dois dias |
| `lab/laboratorio.py`, `_treino_das_arvores`: filtrar Sim ou Não antes de juntar | Equivalente: a junção à esquerda deixa vazio, que conta como não registro |

Nenhuma sobrevivente muda um número com os dados de hoje. Todas as mutações do desfecho, da soma de 1 e 1, dos grupos, da descida, da referência e da volta ao voto original morreram.

**Correção sugerida.** Um teste para cada um dos cinco buracos.

## O que tentei e não quebrou

**As regras P, refeitas por mim.** Parti de votações, votos, resultados, orientações e eventos de mandato. Refiz quem está em exercício, o histórico, a última votação do dia e a orientação. Usei contas em inteiros nas faixas.

- 27 de 27 log loss iguais ao publicado na sexta casa: P1 e P2 em H1, P1 a P3 em H2 e P1 a P4 em H3, nas três rodadas.
- Linha a linha, a maior diferença de probabilidade para as previsões gravadas é zero. Nenhuma linha sobra ou falta. O desfecho é igual em todas.
- As três variáveis que as regras leem são iguais às minhas nas 1.615.977 linhas de H1 e nas 1.616.055 de H2 e de H3.
- Todos os grupos aparecem no treino: 10 na P2, 12 na P3 e 12 na P4.

| Rodada | H1: P1 / P2 | H2: P1 / P2 / P3 | P4, em H3 | Registro em H2 |
| --- | --- | --- | --- | --- |
| 1 | 0,533457 / 0,505805 | 0,533002 / 0,504365 / 0,435874 | 0,439317 | 0,777861 |
| 2 | 0,534587 / 0,512717 | 0,533799 / 0,509157 / 0,413247 | 0,411620 | 0,774698 |
| 3 | 0,522486 / 0,495360 | 0,521915 / 0,493811 / 0,415225 | 0,427506 | 0,784576 |

Em H3, P1 a P3 têm os valores de H2.

**A P4 perder para a P3 é efeito da definição.** A P4 não usa o histórico. Ela ganha muito na obstrução e perde um pouco em todo o resto. Na rodada 3 a obstrução cai para 0,3% das linhas, e as linhas sem orientação sobem de 6% (rodada 1) para 48%, porque a fonte veio vazia em 2025 (D-075). O ganho some e a perda fica.

**Vazamento.**

- Nas tabelas reais, 80 votações abrem antes de a anterior do dia encerrar. Minha conta exige encerramento estritamente anterior à abertura e dá o mesmo `dep_ultimo_voto_no_dia` em todas as linhas. Nenhuma votação encerra antes de abrir, então a própria nunca entra.
- Em sintético, com votações sobrepostas, troquei registro por não registro, e apaguei linhas, na votação alvo e em todas as que não tinham encerrado no corte. Em 30 votações e três horizontes, nenhuma das 35 variáveis nem os grupos mudou. Trocando o passado, mudou nos 90 casos.

**Linhas.** De 510 a 513 deputados por votação. São as mesmas linhas nas variáveis, nas regras P e nas previsões do voto. Quem toma posse no próprio dia não entra em H1 e entra em H2 se a posse for anterior à abertura. Ficam sem linha 775 votos Sim ou Não em H1 e 54 em H2, de 1.245.280.

**A adaptação à forma do voto.** O log loss publicado é igual ao da minha conta direta, que não adapta nada. Em sintético, as previsões dos candidatos voltam com o voto original e `p_registra`. A tabela sem adaptar é recusada por `resumo`.

**O laboratório com o alvo novo**, em sintético:

- As árvores, refeitas direto no scikit-learn com tabela montada por mim, dão as mesmas probabilidades nas três rodadas. Isso confirma o treino com todas as linhas.
- Execução que falha ao gravar deixa a pasta "falhou" e o livro certo, e o ciclo pode ser repetido. `--fechar` funciona e dá o nome final às previsões.
- Recorte por orientação conta também quem não registrou.
- A referência sai sem campeão. JSON das regras P adulterado e variável das regras P trocada são recusados.
- O painel mostra o ciclo sem campeão, sem "None" e sem colunas do campeão.

**O alvo do voto não mudou.** Rodei em `c8aadb5` e em `d55078f` dois ciclos sintéticos do voto, um com recorte e um sem. Eram quatro candidatos: árvores e regressão, com e sem separação e treino no recorte. Os 30 arquivos de previsão de cada ciclo são iguais byte a byte. O JSON é igual, fora a identificação da execução e os commits. Nos testes antigos do laboratório só mudaram as linhas de importação.

**Testes.** `test_participacao.py`, `test_laboratorio.py` e `test_painel.py`: 217 passam.

**Contrato e protocolo.** O bloco de participação e a seção 4.1 definem os mesmos grupos, faixas, limites e descida.

## O que não revisei

- Nenhum candidato de participação em dado real, por regra. Também não medi o tempo nem a memória que um ciclo real vai pedir: o treino da rodada 3 passa de 1,3 milhão de linhas.
- Os intervalos, o Brier, a acurácia e os recortes do JSON publicado. Conferi por conta própria o log loss, a taxa de registro, as linhas e o bloco da obstrução. As demais medidas saem de `lab/medidas.py`, que não mudou.
- A data real de publicação dos eventos de mandato. O projeto usa a data do evento.
- A hora em que cada orientação foi dada.
- A suíte inteira e os alvos do `Makefile`.
- O alvo do voto antes e depois em dado real: a comparação foi sintética.
