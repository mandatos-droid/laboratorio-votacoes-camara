# Revisão independente das regras simples — revisor 1

Data: 28/12/2026. Alvo: a medição das seis regras no desenvolvimento, no commit `3a6a9d5` (`relatorios/regras.json`).

**Veredito:** a medição resistiu: não achei vazamento, e uma implementação minha, sem nada de `lab/`, dá as mesmas probabilidades linha a linha; o que precisa de cuidado é a leitura, porque em H1 e H2 a régua é fraca e, na rodada 2, todo o ganho da regra 3 vem de um único tipo de proposição.

**Contagem: 0 bloqueiam, 4 importantes, 7 menores.**

- **Bloqueia**: o número publicado está errado ou contaminado.
- **Importante**: não muda o número, mas pode levar a uma conclusão errada ou contaminar o próximo passo.
- **Menor**: impacto pequeno, caso que não ocorre na base, ou lacuna de teste.

Só li o desenvolvimento (2019–2024). Nada de 2025–2026 foi aberto.

## 1. Achados

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | Importante | `lab/regras.py:97`; `relatorios/regras.json` | **O ganho da regra 3 vem quase todo dos requerimentos (tipo REQ).** Na rodada 2, REQ é 10,6% dos votos e responde por 102% do ganho sobre a regra 1 em H1: fora de REQ, a regra 3 é 0,0005 pior que a taxa única. Na rodada 1, REQ é 5,9% dos votos e 61% do ganho | `req.py`; seção 4.2 | Dizer isso junto do número. Um modelo pode "vencer" em H1 só por tratar melhor os requerimentos, ou perder só neles: publicar a comparação também por tipo |
| 2 | Importante | `docs/protocolo.md`, seções 6 e 8 | **A régua de H1 e H2 é fraca.** Na rodada 1, as regras 1 e 2 em H1 são piores que responder sempre 50% (log loss 0,6947 e 0,6950, contra 0,6931), com o intervalo inteiro acima disso. Em H1 e H2 nenhuma regra usa a posição habitual do partido em relação ao Governo, o autor (público já em H1) ou o objeto da votação (público em H2) | Seção 4 | Avaliar a régua adicional da seção 5. Como as medidas já foram vistas, ela entra como mudança de protocolo, com data e motivo, e só pode endurecer a comparação |
| 3 | Importante | `docs/protocolo.md`, seção 8; `lab/placar_das_regras.py:40` | **Em H2 não há uma "melhor regra" estável.** É a 3 na rodada 1 e a 4 na rodada 2, e nas duas o intervalo da diferença inclui zero: +0,0029 [−0,0037; 0,0096] e −0,0025 [−0,0118; 0,0073] (regra 4 menos regra 3) | `contra_a_melhor` no relatório; `sonda2.py` | Não escrever que uma delas vence em H2. Na prova, mostrar o modelo contra as duas |
| 4 | Importante | `lab/canonico.py:227-232` | **O tipo da proposição, que é premissa, pode carregar um pouco do desfecho nos pedidos de urgência.** Um requerimento de urgência aparece ora como REQ, ora com o tipo do projeto. Em 2021–2024, os 7 rejeitados estão todos em REQ; os aprovados se dividem em 107 REQ e 121 de outro tipo (teste exato de Fisher, p = 0,006). Nos seis anos: 7 de 119 contra 3 de 155, p = 0,11. **É suspeita, não prova:** o recorte foi escolhido depois de ver os dados. Não infla a regra 3, porque o viés vai contra ela (o REQ fica com os rejeitados) | `fim.py`: descrição contém "Requerimento de Urgência" | Antes de qualquer modelo, descobrir na fonte quando e por que o registro passa ao projeto. Se for depois do resultado, tirar a distinção: em urgência, usar o mesmo tipo nos dois casos |
| 5 | Menor | `relatorios/regras.json` | **O relatório não permite auditar as regras sozinho.** Faltam a contagem de Sim e Não e a probabilidade de cada grupo no treino, o número de votações de treino e o commit do código | Ler as chaves do arquivo | Gravar a tabela de grupos de `contar_grupos` e o commit |
| 6 | Menor | `testes/test_rodada.py`, `testes/test_placar_das_regras.py` | **Regras desligadas que nenhum teste acusa:** contar o treino de H1 com a visão de H2; apontar como melhor a regra de **maior** log loss; mudar as datas das rodadas; trocar a semente. Os números atuais estão certos: conferi os quatro pontos por fora (a semente, pela proximidade dos intervalos) | Seção 8; `mut.py`, mutações 12, 14, 15, 16 e 19 | Um teste para cada. Prioridade: a melhor regra e o horizonte do treino, porque a prova usará o mesmo código |
| 7 | Menor | `testes/test_regras.py:173` | **O teste "última é a que encerrou por último, e não a que abriu" não testa isso.** As votações criadas por `historico` têm todas a mesma `ordem_no_dia`; ordenar só por essa coluna passa. Na base, as duas leituras diferem em 8 de 2.112 votações | `mut.py`, mutação 3 | Dar `ordem_no_dia` coerente às votações do teste |
| 8 | Menor | `lab/tempo.py:190` | **A regra 4 pula a última votação do dia quando ela não é elegível** e usa a anterior. Ocorre em 13 votações. O protocolo manda tirar as não elegíveis do histórico, mas a seção 6.1 não diz o efeito na regra 4. Saber que uma votação repete os votos de outra pode depender de algo posterior a ela | `sonda.py` | Declarar na seção 6.1. Não mudar a conta |
| 9 | Menor | `lab/regras.py:122`, `137` | **Dois desempates que a seção 6.1 não prevê:** duas votações encerradas no mesmo segundo, e duas orientações do Governo em conflito. Nenhum dos dois casos existe na base, e o segundo não tem teste | `sonda.py`; `mut.py`, mutações 4 e 7 | Só registrar |
| 10 | Menor | `lab/segunda_fonte.py` (horário de abertura) | **Em uma votação a abertura é posterior aos votos:** `2260971-103`, de 03/12/2020, abre 43 segundos depois do horário de todos os seus 318 votos. Está só no treino e não houve efeito: os votos dela só ficam públicos no encerramento | `sonda2.py` | Usar o menor dos dois horários |
| 11 | Menor | `docs/protocolo.md`, seções 2 e 7 | **O alvo exclui 22% dos deputados em exercício, e a exclusão depende da orientação.** Ver seção 3 | `sonda2.py` | Dizer junto do número que a medida é condicional a votar Sim ou Não |

## 2. Conferência independente dos números

Escrevi a minha leitura da seção 6.1 e a minha descida lendo os Parquet direto, com as datas públicas aplicadas à mão (`refaz.py`). O relatório arredonda na 6ª casa.

| Medida | Rodada | Meu valor | Relatório | Diferença |
| --- | --- | --- | --- | --- |
| Regra 1, H1, log loss | 1 | 0,694700 | 0,694700 | menos de 0,000001 |
| Regra 1, H1, acurácia | 1 | 0,439905 | 0,439905 | menos de 0,000001 |
| Regra 1, H1, log loss | 2 | 0,680585 | 0,680585 | menos de 0,000001 |
| Regra 1, H1, acurácia | 2 | 0,603461 | 0,603461 | menos de 0,000001 |
| Regra 6, H3, log loss | 1 | 0,264349 | 0,264349 | menos de 0,000001 |
| Regra 6, H3, log loss | 2 | 0,373459 | 0,373459 | menos de 0,000001 |
| Regra 6, H3, acurácia | 2 | 0,866986 | 0,866986 | menos de 0,000001 |

Fui além do pedido:

- **As 26 combinações** de rodada, horizonte e regra dão o mesmo número de linhas e de votos, e log loss, Brier e acurácia iguais até a 6ª casa.
- **Linha a linha:** a diferença entre a minha probabilidade e a do Parquet é zero em todas as linhas dos 26 arquivos.
- **A partir dos Parquet**, com contas minhas: log loss, Brier e acurácia iguais (maior diferença 5 × 10⁻⁷, só arredondamento). O erro de calibração, refeito por outro caminho, difere no máximo 8 × 10⁻⁷.
- **Recortes:** o log loss e o número de votos dos 1.030 recortes (ano, partido, tipo e origem) conferem.
- **Intervalos**, com outro sorteio de dias (4.000 reamostragens): o limite que mais mudou foi 0,0020 no log loss, 0,0007 no Brier e 0,0018 na acurácia. Em média, 0,0003, 0,0001 e 0,0007.

**Não refiz:** a medida de placar, a de divergência, o intervalo do erro de calibração e o recorte de votações disputadas.

## 3. A comparação é justa?

- **Mesmas linhas:** sim. Em cada rodada e horizonte, todos os arquivos têm os mesmos pares de votação e deputado, na mesma ordem.
- **503.734 contra 503.468 é legítimo.** H1 olha quem estava em exercício à 0h; H2 e H3, na abertura. Na rodada 1, 276 votos Sim ou Não são de quem assumiu no próprio dia e só entra em H2; 10 são de quem saiu no dia e só entra em H1. O saldo é 266. Na rodada 2, são 246 e 6, saldo de 240 (226.871 contra 226.631). Por isso H1 e H2 não devem ser subtraídos um do outro como se fossem as mesmas linhas.
- **Votos sem previsão:** 22 votos Sim ou Não, em todo o desenvolvimento, são de quem não consta em exercício na abertura.
- **Quem fica fora do alvo:**
  - 77,8% das linhas (rodada 1) e 77,5% (rodada 2) têm Sim ou Não. O resto é quase todo ausência.
  - Sem orientação Sim ou Não, 10,5% a 10,8% obstruem e 24% a 25% ficam sem voto. Com orientação, a ausência é de 19% a 22%.
  - Isso não favorece uma regra contra outra, porque as linhas são as mesmas. Mas o nível de todas é condicional: a regra 6 não é cobrada pelo deputado que evitou votar contra o partido.
- **Não elegíveis:** 14 votações, entre 2020 e 2024. O critério não olha quem ganhou.

## 4. O que os números permitem dizer

### 4.1 Permitem

- **Com a orientação do partido, prevê-se bem melhor do que sem ela.** A regra 6 fica 0,325 (rodada 1) e 0,208 (rodada 2) abaixo da regra 5, com intervalos longe de zero. Isso se mantém reamostrando semanas, meses ou proposições em vez de dias.
- **A regra 6 piorou de 0,264 para 0,373.** Entre os que ela responde, a divergência subiu de 6,2% para 9,6%. No grupo "orientação Não", o treino dizia 6,3% de Sim e ocorreram 11,1%. O treino da rodada 2 é todo de um governo, e o teste, de outro.
- **Parte da perda da regra 6 não é dela.** Ela responde por 93% e 88% dos votos do alvo. Nos demais, quem responde são as regras de baixo, com log loss entre 0,55 e 0,74.

### 4.2 Não permitem

- **Dizer que em H1 há sinal além dos requerimentos**, ao menos na rodada 2 (achado 1):

| Horizonte e regra | Rodada | Ganho sobre a regra 1 | Parte que vem de REQ | Ganho por voto fora de REQ |
| --- | --- | --- | --- | --- |
| H1, regra 3 | 1 | 0,0169 | 61% | 0,0071 |
| H1, regra 3 | 2 | 0,0180 | 102% | −0,0005 |
| H2, regra 3 | 1 | 0,0135 | 31% | 0,0100 |
| H2, regra 3 | 2 | 0,0184 | 101% | −0,0003 |
| H2, regra 4 | 1 | 0,0106 | 33% | 0,0076 |
| H2, regra 4 | 2 | 0,0209 | 53% | 0,0110 |

- **Usar a acurácia em H1 e H2.** Com probabilidades perto de 50%, ela vira de lado por pouco: a regra 1 acerta 44% na rodada 1 só porque a taxa do treino foi 49,4%, e 60% na rodada 2 porque foi 53,7%. Nesta, a regra 2 tem a mesma acurácia que a 1 em H1 porque prevê Sim para todos.
- **Comparar horizontes por subtração**, pelas linhas diferentes.
- **Tratar os números de H3 como previsão antes do voto.** A fonte não diz a hora da orientação. O protocolo declara isso, mas o limite não tem como ser conferido.

### 4.3 Perto do acaso: problema ou régua?

**As duas coisas, em proporções diferentes por horizonte.** Olhei só 2019–2020, que é treino nas duas rodadas:

- **O problema é difícil porque o sentido muda a cada votação.** A taxa de Sim por votação tem quartis de 13%, 41% e 76%. Mas 94% dos votos seguem a maioria do próprio partido. O voto é previsível quando se sabe a direção; o que falta em H1 e H2 é a direção.
- **Em H2 a régua é fraca.** Já se sabe o objeto da votação, e ele diz para que lado o Governo tende a orientar. O Governo orientou Sim em 78% dos destaques (121 de 156), 20% das emendas (25 de 127) e 30% dos requerimentos (70 de 235). Nenhuma regra usa isso.
- **Em H1 a parte do problema é maior.** O autor sozinho separa pouco: o Governo orientou Sim em 41% das votações sobre proposta do Executivo (127 de 309) e em 52% das demais (111 de 215).
- **Taxas de Sim acumuladas envelhecem mal na troca de governo.** O PT acompanhou o Governo em 28% dos votos em 2021–2022 e em 98% em 2023–2024; o PL foi de 94% para 37%. As regras 2 e 3 somam os dois períodos.

## 5. Régua adicional proposta

Não a implementei nem medi, nem no teste nem na prova.

**Regra G, "lado do Governo".** O grupo de cada deputado é a combinação de:

1. **Alinhamento do partido atual ao Governo.** Parcela dos votos Sim ou Não do partido iguais à orientação do Governo, em votações já encerradas em que ele orientou Sim ou Não, contando só o mandato presidencial em curso. As mesmas dez faixas e o mesmo mínimo de 20 votos.
2. **Origem da proposição:** Executivo; deputado de partido com alinhamento de 50% ou mais; deputado de partido abaixo disso; outra ou desconhecida.
3. **Só em H2, o objeto:** texto-base, emenda, destaque, requerimento, outro ou não identificado.

A probabilidade sai do treino, como nas demais. Como o alinhamento é relativo ao Governo, a regra atravessa a troca de governo. Sem sinal, vale a regra de número menor.

**O que exige da base:**

| Entrada | Situação |
| --- | --- |
| Orientação passada do Governo | Já está na visão. Existe em cerca de 80% das votações |
| Autor da proposição | Já está na visão. Conhecido em H1 em 2.250 de 2.548 votações (88%; 75% em 2019). Nas 298 restantes é preciso verificar o porquê: parte é proposição renumerada ou só referenciada |
| Objeto da votação (H2) | Já está na visão, por `objeto_previo_da_votacao` |
| Início de cada mandato presidencial | Falta. É uma tabela de duas linhas (2019 e 2023), com a fonte |
| Autor do destaque ou da emenda | Seria melhor que o autor do projeto, mas o objeto só tem identificador em 40% das votações. Deixar fora da primeira versão |

**Cuidados:**

- Fixar os grupos por escrito antes de medir. São até 40 em H1 e 240 em H2; os que não aparecerem no treino descem.
- Registrar que ela foi proposta depois de vistas as medidas das seis.
- Ela se soma às seis. A melhor regra continua sendo a de menor log loss na prova, e uma regra a mais só pode dificultar a vida do modelo.

## 6. Desvios em relação à seção 6.1

Comparei regra por regra. **Não há desvio que mude um número.** O que o texto não diz e o código decidiu:

| Regra | Decisão do código | Efeito |
| --- | --- | --- |
| 1 | "Período anterior" é o treino inteiro, fixo durante o teste | Coerente com a seção 6 |
| 1 a 4 | Em H2 e H3 são refeitas com a visão desse horizonte, embora a tabela da seção 6 as marque como H1 ou H2 | Coerente com "o que a visão do horizonte entrega" |
| Todas | O treino conta só quem estava em exercício no corte | No máximo 22 votos em H2 e H3 |
| 4 | Pula a última votação se ela não for elegível | 13 votações (achado 8) |
| 4 | Empate no encerramento: vale a que abriu por último | Nenhum caso |
| 5 | Duas orientações do Governo em conflito: sem sinal | Nenhum caso |
| 6 | Linha de federação vazia também impediria herdar do bloco | Nenhum caso |

## 7. O que tentei e não quebrou

- **Vazamento, na base real.** Sorteei 40 votações de 2020 a 2024 e, para cada horizonte, inverti todos os votos, orientações, partidos e resultados públicos do corte em diante, inclusive os da própria votação. Em 520 comparações, nenhum grupo mudou.
- **Regra 4 em H2.** Nas 2.112 votações com sinal, a anterior encerrou antes da abertura; a menor folga é de 1 segundo. Em 78 votações havia outra do mesmo dia ainda aberta, e ela não foi usada.
- **Abertura tardia.** Nenhuma votação encerra antes ou no instante em que abre. Nas 463 elegíveis em que a abertura difere do primeiro voto por correção do portal, ela é anterior a ele, o que é conservador. A exceção é o achado 10.
- **Orientação em H3.** Refiz a precedência partido, federação e bloco: as 57.155 linhas são iguais, sem blocos em conflito. A tabela não depende de quem votou.
- **Contagem do treino.** Usa só votações do treino: minha conta filtra pelo ano e coincide. A mutação que soma o teste ao treino é acusada.
- **Partido atual.** Difere do partido escrito no voto em 157 de 1.002.410 votos. Em até 8 deles o evento parece adiantado; não há efeito mensurável.
- **Desfecho na própria previsão.** O único caminho é `juntar_desfecho`, depois de a previsão existir.
- **Intervalo por dia estreito demais.** Reamostrar semanas, meses ou proposições dá intervalos parecidos e não muda nenhuma conclusão.
- **Peso das votações.** Dar o mesmo peso a cada votação muda pouco a regra 6: 0,261 e 0,369.

## 8. Regras desligadas em cópia

Fiz 19 mutações, uma por cópia, e rodei os cinco arquivos de teste das regras, da rodada, das medidas e do placar: **9 acusadas e 10 passaram**. Não rodei `test_base_real.py` nem o resto da suíte nas cópias.

| Passou | Situação |
| --- | --- |
| Treino de H1 contado com a visão de H2 | Sem proteção (achado 6) |
| Melhor regra é a de maior log loss | Sem proteção (achado 6) |
| Início do teste e do treino da rodada 1 (duas) | Sem proteção (achado 6) |
| Semente da reamostragem | Sem proteção (achado 6) |
| Regra 4 ordenada só pela posição no dia | Teste existe e não funciona (achado 7) |
| Conflito de orientação do Governo; empate no encerramento | Casos que não existem na base (achado 9) |
| Voto sem partido ou deputado na contagem da faixa | Não ocorre na base: todo voto tem os dois |
| Treino de H2 contado com a visão de H3 | Equivalente: o corte é o mesmo e as regras 1 a 4 não leem a orientação |

**Acusadas:** mínimo de 21, mínimo exclusivo, partido "S.PART.", orientação "Liberado" do Governo, somar 3 em vez de 2, treino mais teste, orientação sem direção, comparação com a melhor e o corte de 0,5 da acurácia.

## 9. Como reproduzir

Os programas ficaram fora do repositório, em `/tmp/claude-0/s/303690888829/scratchpad/revisao5/`, pasta temporária: `refaz.py` (conferência), `parq.py` (medidas a partir dos Parquet), `veneno.py` e `veneno2.py` (linha a linha e veneno), `sonda.py` e `sonda2.py` (horários, exercício, recortes), `req.py` e `fim.py` (requerimentos e urgência), `regua.py` (seção 4.3) e `mut.py` (mutações). Só `veneno2.py` e `mut.py` usam código de `lab/`, porque o alvo deles é esse código.
