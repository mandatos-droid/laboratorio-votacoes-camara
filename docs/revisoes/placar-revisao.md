# Revisão independente do alvo do placar

Data: 31/12/2026. Alvo: os quatro commits sobre `4fc56f8`: `48d0ec5` (contrato), `5ae3645` (laboratório e `lab/placar.py`), `a68896a` (painel) e `ee89eed` (texto do contrato). Li o protocolo, o contrato, o código e os testes. Refiz a conta com código meu em base sintética. Refiz o caminho inteiro depois de trocar votos do teste. Rodei o mesmo ciclo sintético do voto e da participação antes e depois da mudança. Mudei `lab/placar.py` de propósito em 44 pontos. Simulei o critério de veredito com resultados inventados. Não tive acesso à conclusão de quem construiu, salvo o que está nos commits, nas decisões e no pedido da revisão. Nada do placar da seção 4.2 foi medido em dado real.

**Veredito:** o programa pode medir o ciclo do placar, **com correções no registro**: a conta é a do protocolo, não achei vazamento e os outros dois alvos não mudaram; mas o critério de "vence" é fácil demais, e isso tem de estar escrito antes de medir.

| Gravidade | Quantos | Achados |
| --- | --- | --- |
| Bloqueia | 0 | – |
| Importante | 3 | 1 a 3 |
| Menor | 7 | 4 a 10 |

**Antes do ciclo:** pôr as ressalvas do fim deste relatório no registro, e decidir se entra a segunda referência do achado 1. O achado 1 pede decisão do responsável ou do coordenador, porque muda o protocolo. Enquanto nada foi medido, ainda dá para mudar.

Todas as simulações usam as votações por dia reais das rodadas (só a contagem) e acertos ou erros inventados. Elas mostram como o critério se comporta. Não preveem o resultado do ciclo.

## Achados

### 1. O escore quase não exige nada, e um intervalo sem modelo nenhum pode vencer — importante

**O que está errado.** A referência é tão estreita que o escore dela é enorme. Quase qualquer intervalo largo a vence. Sobra só a faixa de cobertura, de 90% a 99%. Ela mede se o intervalo tem o tamanho certo, e não se o ponto informa alguma coisa.

**Evidência 1, com números já publicados.** `relatorios/prova.json` traz o intervalo independente da primeira prova, contado só entre quem votou. Um intervalo de 0 a 513, que não diz nada, tem escore de no máximo 513. O escore da referência é pelo menos a largura mais 40 vezes (erro médio menos meia largura), se o intervalo for simétrico:

| Horizonte | Largura | Erro médio do ponto | Escore da referência, no mínimo, cerca de |
| --- | --- | --- | --- |
| H1 | 38,4 | 87,5 | 2.770 |
| H2 | 34,6 | 82,5 | 2.640 |
| H3 | 23,5 | 35,2 | 960 |

O alvo de agora é outro, porque inclui a participação. Não calculei a referência dele.

**Evidência 2, em mundo inventado** (`r4_trivial.py`, erro do ponto de 36 votos, 604 votações em 132 dias, medido com `placar.comparar`):

| Método | Cobertura | Largura | Escore | Veredito |
| --- | --- | --- | --- | --- |
| Referência independente | 34% | 41 | 801 | – |
| De 0 a 513 | 100% | 513 | 513 | não vence, largo demais (mas vence no escore) |
| `conforme` | 94% | 172 | 213 | vence |
| **Sem ponto: quantis de 2,5% e 97,5% do placar em votações passadas** | 94% | 383 | 444 | **vence** |

**Risco.** "Vence nas três rodadas" pode ser lido como "sabemos prever o placar". O que ele prova é menos: um intervalo calibrado é melhor que um que já se sabia errado. O `conforme` é ele mesmo o método trivial: o quantil de 95% do erro absoluto. Nada no contrato separa um candidato com mérito de um trivial. O intervalo de 0 a 513 é barrado só pela cobertura.

**Correção sugerida.** Uma das duas, antes do registro:

- Mudar o protocolo (versão 2.5): acrescentar uma segunda referência, "sem modelo". É o intervalo entre os quantis de 2,5% e 97,5% do número de votos Sim nas votações do treino, igual para toda votação de teste. O candidato teria de vencer as duas no escore. É mudança pequena de código, com teste.
- Se não mudar, escrever no registro que vencer só diz que o tamanho do intervalo está calibrado, e comparar os candidatos pela largura e pelo escore entre si. A comparação com o intervalo sem modelo fica para o revisor do ciclo, definida desde já como acima.

### 2. A calibração e o teste não são da mesma população, e as rodadas puxam para lados opostos — importante

**O que está errado.** O método conforme só garante 95% se as votações de calibração e as de teste forem intercambiáveis. Aqui não são. É limite do desenho, não erro de código.

**Evidência**, só contagem de votações e dias (`r1_formas.py`):

| Rodada | Modelo da calibração ajustado até | Calibração | Teste | O que difere |
| --- | --- | --- | --- | --- |
| 1 | 17/02/2020 (334 votações) | 18/02 a 31/12/2020: 380 votações, 63 dias | 2021–2022: 1.263 votações, 178 dias | A calibração é toda de 2020, ano da pandemia |
| 2 | 04/05/2021 (863) | 05/05/2021 a 2022: 1.114 votações, 152 dias | 2023–2024: 571 votações, 123 dias | Governo e legislatura novos só no teste |
| 3 | 28/10/2021 (1.356) | 03/11/2021 a 2024: 1.192 votações, 213 dias | 2025–2026: 604 votações, 132 dias | A troca de governo está dentro da calibração (571 das 1.192 são de 2023–2024), com modelo que não a viu. O modelo do teste já a viu |

- Na rodada 2, a troca de governo não aparece na calibração. O intervalo tende a sair **estreito**.
- Na rodada 3, os erros da troca entram no tamanho do intervalo, e o modelo do teste já aprendeu com 2023–2024. O intervalo tende a sair **largo**.
- Em todas, o modelo da calibração tem menos dado. Em H1 e H2, a regressão da calibração usa 151, 456 e 817 votações. A do teste usa 380, 1.114 e 1.192. Isso também puxa para largo.

Quanto descompasso o critério tolera (`r5_descompasso.py`). `k` é o tamanho do erro na calibração dividido pelo do teste. A tabela dá a cobertura média do `conforme` e a chance de ficar na faixa:

| k | Cobertura média | Chance na rodada 1 / 2 / 3 | Chance nas três |
| --- | --- | --- | --- |
| 0,80 | 88% | 0,25 / 0,24 / 0,22 | 0,01 |
| 0,90 | 92% | 0,85 / 0,92 / 0,92 | 0,71 |
| 1,00 | 95% | 0,99 / 1,00 / 1,00 | 0,99 |
| 1,10 | 97% | 0,99 / 1,00 / 0,99 | 0,98 |
| 1,25 | 99% | 0,75 / 0,75 / 0,68 | 0,38 |
| 1,50 | 100% | 0,03 / 0,03 / 0,01 | 0,00 |

**Risco.** O veredito mede sobretudo se o erro teve o mesmo tamanho nos dois períodos. Um método pode perder a rodada 2 por estreito e a 3 por largo sem ter defeito próprio. Pode também cair na faixa porque dois desvios se compensam: o modelo mais fraco alarga e o governo novo estreita.

**Correção sugerida.** Ressalva no registro. Não mudar a divisão do treino depois de ver o resultado.

**A dúvida sobre H1 e H2.** A previsão de cada votação da segunda metade lê o passado público dela, inclusive votações anteriores da própria segunda metade. **Isso é legítimo e não cria descompasso.** No teste é igual: `lab/rodada.py` fixa a probabilidade de cada grupo no treino, mas refaz o grupo de cada deputado a cada votação, com o passado que a visão entrega. Nos dois casos as contagens ficam paradas e o histórico anda. O descompasso é só o da quantidade de treino, dito acima.

### 3. "Vence" não quer dizer que o intervalo cobre 95% — importante

**O que está errado.** A cobertura entra no veredito como ponto, sem a incerteza dela. A faixa começa em 90%.

**Evidência** (`r3_sorte.py`; `rho` é quanto os acertos do mesmo dia andam juntos, e o valor real não é conhecido):

| Cobertura verdadeira | rho | Passa na rodada 1 / 2 / 3 | Passa nas três |
| --- | --- | --- | --- |
| 85% | 0,5 | 0,01 / 0,06 / 0,04 | 0,000 |
| 88% | 0,2 | 0,10 / 0,19 / 0,17 | 0,003 |
| 88% | 0,5 | 0,19 / 0,27 / 0,25 | 0,013 |
| 90% | 0,2 | 0,52 / 0,53 / 0,52 | 0,15 |
| 92% | 0,2 | 0,93 / 0,87 / 0,88 | 0,72 |
| 95% | 0,2 | 1,00 / 1,00 / 1,00 | 1,00 |
| 99% | 0,2 | 0,46 / 0,45 / 0,38 | 0,08 |

**Risco.** Exigir as três rodadas barra bem a sorte: quem cobre 88% quase nunca passa. Mas quem cobre 92% de verdade ganha em 72% das vezes. Com `rho` de 0,2, o desvio-padrão da cobertura em uma rodada é de 1 a 2 pontos: 91% em uma rodada é compatível com 88%. Um ganho não autoriza dizer "cobre 95%".

**Correção sugerida.** Não mudar a faixa. Ler sempre a cobertura com o intervalo dela, que o programa já grava. Só dizer "cobre 95%" se o intervalo de 95% da cobertura contiver 95% nas três rodadas.

### 4. O alvo só existe em votação que alcançou quórum — menor

A base só tem votação válida: o menor total de Sim, Não e Abstenção é 256 (`docs/revisoes/participacao-revisao.md`, achado 2). A regra P é contada nessas votações, e o placar também. O protocolo 4.2 e a D-098 dizem "previsto antes da votação" sem esse limite. **Risco:** lido como previsão antes da votação, o ponto é otimista em dia de obstrução. Vale igual para todos os métodos e não muda a comparação. **Correção:** ressalva no registro.

### 5. O intervalo pode sair do possível, e isso conta como largura — menor

O programa não corta em 0 nem no número de deputados em exercício. É o que o contrato diz, e os testes fixam. Em votação com ponto perto de 0, metade da largura do `conforme` cobre valores impossíveis. Em mundo inventado com erro médio de 81 votos, o `conforme` com largura dobrada chegou a 805 votos, mais que os 513 da Casa. **Risco:** a largura publicada exagera a incerteza, contra o candidato. **Correção:** ressalva. Cortar seria mudança do protocolo, para todos os métodos.

### 6. `minimo_por_faixa` aceita valores que não permitem 95% — menor

`lab/laboratorio.py` aceita de 1 a 10.000. Com menos de 19 votações na faixa, a ordem do quantil passa de `n` e vale o maior erro. A cobertura esperada é então `n / (n + 1)`: 50% com uma votação, 91% com dez. **Risco:** um registro com mínimo pequeno faz um intervalo estreito demais em uma faixa, sem aviso. A rodada 1 tem só 380 votações de calibração, em 63 dias. **Correção:** usar 100 no registro, como no exemplo de `ciclos/LEIAME.md`, e nunca menos de 19. Escolher antes de contar quantas votações caem em cada faixa.

### 7. Um buraco nos testes: dias trocados por votações — menor

Trocar `int(metodo["dia"].nunique())` por `len(metodo)` em `placar.comparar` passa nos 42 testes. Os testes do mínimo de dias têm uma votação por dia. **Risco:** um erro futuro faria o mínimo de 30 dias contar votações. Hoje o código está certo, e as três rodadas têm 178, 123 e 132 dias. **Correção:** um teste com 30 votações em 29 dias ou menos, que tem de dar `SEM_VEREDITO`.

### 8. Este commit não tem o ciclo 4 — menor

Em `ee89eed` não existe `relatorios/ciclo-4.json`, e o livro termina no ciclo 3. O ramo principal do projeto já tem os dois, e a D-100. **Risco:** um ciclo 5 executado a partir daqui contaria um uso a menos da rodada 3 e menos comparações. O programa não acusa: a pasta `dados/previsoes/2026-12-28/ciclo-4` existe, mas `conferir_historia` só olha o livro e os resultados. **Correção:** juntar ao ramo principal antes do registro, e conferir no resultado que `usos_anteriores_da_rodada_3` conta os ciclos 1 a 4.

### 9. O painel não diz que a referência é fraca — menor

Gerei o painel com um ciclo inventado e olhei a página. Cobertura, largura, escore, motivo, faixa aceita e linha dos 95% saem certos. Mas a linha "Ganho" diz só "H3: bom, nas três rodadas". Quem lê não sabe que a referência já era conhecida por cobrir pouco, nem que 90% basta. O resultado em JSON traz a cobertura por faixa e se a faixa usou quantil próprio, e o painel não mostra. **Correção:** uma frase fixa no alvo do placar: "vencer diz que o tamanho do intervalo está calibrado; a referência é estreita de propósito".

### 10. Não está escrito o que acontece depois de um ganho no placar — menor

`CAMPEOES` só tem o alvo do voto. Nem o protocolo nem o contrato dizem se o método que vencer vira campeão do placar, qual deles vira se dois vencerem, e se o ciclo seguinte é medido contra ele ou contra o independente. **Risco:** escolher o vencedor depois de ver o teste, entre três métodos parecidos. **Correção:** escrever antes de medir. Sugestão: se mais de um vencer, a escolha é decisão registrada do responsável, com a mesma regra para os três horizontes.

## Ressalvas que devem ir escritas no registro do ciclo, antes de medir

1. **A referência é fraca de propósito.** Na primeira prova o intervalo independente cobriu 26,5% em H3, 12,1% em H2 e 11,6% em H1. Vencê-la no escore é esperado e não é achado. Vencer quer dizer que o tamanho do intervalo está calibrado, e não que o placar é previsível.
2. **Um intervalo sem modelo também poderia vencer.** Se houver ganho, o revisor o compara, antes de ele contar, com o intervalo entre os quantis de 2,5% e 97,5% do número de votos Sim nas votações do treino. O ganho só diz algo sobre o ponto se o escore for menor que o desse intervalo.
3. **Vencer não quer dizer cobrir 95%.** A faixa aceita começa em 90%. A cobertura é lida com o intervalo dela.
4. **A calibração não se parece com o teste.** Rodada 1: calibra em 2020, na pandemia. Rodada 2: governo e legislatura novos só no teste; espera-se intervalo estreito. Rodada 3: a troca de governo está na calibração, com modelo que não a viu; espera-se intervalo largo. "Estreito demais" na 2 ou "largo demais" na 3 pode ser só isso.
5. **O modelo da calibração é mais fraco que o do teste.** Em H1 e H2 a regressão usa 151, 456 e 817 votações, contra 380, 1.114 e 1.192. Isso alarga o intervalo.
6. **A previsão é condicionada a a votação ter tido quórum.**
7. **Os três métodos têm o mesmo ponto e quase o mesmo tamanho de intervalo.** Dois ou três vencerem é um achado, não três.
8. **O ponto soma probabilidades que erram juntas.** A regra P acerta mal quantos registram: na revisão do ciclo 4, a correlação entre a soma prevista e a real foi de 0,50 a 0,70 na referência de H2 e H3. O ponto trata registrar e votar Sim como independentes, dada cada probabilidade.
9. **O intervalo não é cortado em 0 nem no número de deputados.** A largura inclui valores impossíveis.
10. **As rodadas já foram muito usadas.** O campeão do voto foi escolhido com elas, e a P5 entrou depois de P1 a P4 medidas nelas. Em H3, a hora em que a orientação ficou pública é suposta.
11. **Votos Sim de quem está fora das linhas** entram no placar real e não no ponto: no teste, 160, 151 e 94 votos em H1 (no máximo 9 em uma votação) e 7, 8 e 23 em H2 e H3, de 282.150, 136.914 e 147.157. O efeito é desprezível.
12. **O que não se faz depois de ver o resultado:** mudar a divisão do treino, a faixa de cobertura, as faixas da parcela de Sim ou o `minimo_por_faixa`.

## O que tentei e não quebrou

**Vazamento**

- **Voto do teste no ponto.** Troquei os votos de uma votação de teste em base sintética e refiz tudo: variáveis, regras, modelo e regra P. O ponto, a variância e a soma de r dela e das anteriores ficaram iguais bit a bit, em H1, H2 e H3, em duas trocas por horizonte. As posteriores mudam, como devem: o voto já é passado público para elas.
- **Voto do teste no intervalo ou no quantil.** `medir_metodos` calcula todos os intervalos antes de chamar o desfecho, e o quantil só recebe a calibração. Os testes do projeto trocam o teste inteiro e exigem ponto, limites e quantil iguais. Usar o teste como calibração, por mutação, é acusado.
- **Segunda metade do treino na calibração.** O modelo e a regra P que a preveem são ajustados só na primeira. Refiz os dois com `ciclo.ajustar_*` e contagem à parte, nas três rodadas e nos três horizontes, e o resultado bate. Ajustar com o treino inteiro, por mutação, é acusado.

**Conta**

- Refiz ponto, variância, quantil em conta inteira, três famílias, faixas, limites, escore, cobertura, reamostragem e veredito com código meu, nas nove combinações do ciclo sintético. As 144 medidas e os 27 vereditos batem até a sexta casa. Apareceram os três motivos de não vencer. Em seis mundos maiores, de 700 e 600 votações, batem as médias, a diferença pareada e o "vence".
- `medidas.intervalos_por_dia` está certo com um valor por votação. Dias inteiros são sorteados, e a média é a das votações sorteadas. Minha versão, que repete votação por votação, dá os mesmos limites.
- As pontas de 90% e 99% contam como dentro. O veredito usa valores sem arredondar.

**Alvo, em dado real, só contagem**

- Os pares de votação e deputado das previsões do voto, da regra P usada e das variáveis são os mesmos nas nove combinações, sem repetição. As votações de teste são exatamente as elegíveis: 1.263, 571 e 604.
- O placar conta só "Sim", inclusive de quem está fora das linhas. Nenhuma votação de teste ou de calibração está sem voto ou sem linha. Votação sem nenhuma linha de voto é erro. Há três votações com zero Sim entre as de teste ou calibração da rodada 1 (uma e duas), e nelas só há votos Não, obstrução, abstenção e Artigo 17.
- `python -m lab laboratorio --campeao --horizonte H3`: 0,183405, 0,241696 e 0,296724, iguais aos publicados.

**Os outros alvos**

- Rodei em `4fc56f8` e em `ee89eed` o mesmo ciclo sintético do voto e o mesmo da participação, com árvores, regras separadas por partido e recorte, em H1 e H3. O resultado em JSON, sem hora e commit, é idêntico byte a byte. Todas as previsões gravadas têm o mesmo hash.
- `regras_nas_metades` só é preenchido pelo placar. Sem ele, o treino do voto segue o caminho antigo.
- Os testes antigos não foram alterados: nos arquivos que já existiam só há linhas novas e uma importação maior. Passam 329 testes de painel, medidas, participação, ciclo e laboratório, e os 42 do placar.

**Encaixe.** Campo que não existe neste alvo é recusa, mesmo vazio, antes da trava. Campeão ou regra P fora do publicado derruba o ciclo e fica no livro como falha. O percurso de trava, livro, `--fechar`, previsões provisórias e resultado inteiro ou nada é o mesmo dos outros alvos. O diff não o altera.

**Mutações.** Das 44, 42 são acusadas. Sobrevivem duas: (a) o quantil em ponto flutuante, que é equivalente (conferi que a ordem é a mesma de 1 a 20 mil votações); (b) a do achado 7, que é buraco. Foram mudados q, variância, placar real, quantil, cada família, faixas, escore, cobertura, veredito, pareamento por dia, ganho e divisão do treino.

**Documentos.** `ciclos/LEIAME.md` descreve o alvo como o código o faz, e o exemplo é lido pelo programa. A linha nova de `CLAUDE.md` está certa.

## O que não revisei

- Cobertura, largura, escore, erro do ponto ou referência em dado real. Não foram medidos.
- O tamanho real dos erros na calibração e no teste, e quanto os acertos do mesmo dia andam juntos. As simulações usam valores inventados.
- Quantas votações reais caem em cada faixa da parcela de Sim. Só se sabe somando probabilidades.
- `--campeao` em H1 e H2 com dado real.
- As variáveis, as regras P e as árvores por dentro: já têm revisão própria.
- A suíte inteira. Não rodei `test_base_real.py` nem os testes de captura, prova e lacre.
- Queda de energia ou `kill` no meio de um ciclo do placar: só li o código, que é o comum aos três alvos.
- O painel em tela estreita e no modo escuro.

Além das contagens da tabela de formas, listei em dado real as votações com até três votos Sim, para entender as de zero Sim. Isso leu votos, sem previsão nenhuma ao lado. Os programas e as saídas estão em `/tmp/claude-0/s/303690888829/scratchpad/fase3/revisao-placar/`.

## Verificação das correções (commit 28fb902)

Data: 31/12/2026. Alvo: `git diff ee89eed 28fb902` e a seção 4.2 do protocolo 2.5. Tudo em base sintética ou em mundo inventado. Nada do placar foi medido em dado real, nem as duas referências.

**Veredito: pode medir o ciclo.** As correções fazem o que o protocolo 2.5 diz. Não achei vazamento novo. O critério ficou duro para um método bom, e isso tem de entrar nas ressalvas. O commit medido tem de ser o que junta este código, o protocolo 2.5 e o ciclo 4 (achado 8, que continua valendo: `28fb902` ainda não os tem).

### O que conferi

1. **Referência sem modelo.** É a do contrato: quantis de 2,5% e 97,5%, com interpolação linear, do placar real de todas as votações do treino da rodada. Refiz a interpolação à mão nas nove combinações do ciclo sintético, e limites e mediana batem com o arquivo gravado. Ela é calculada antes de o desfecho do teste ser lido, e é medida pela mesma função dos outros métodos. O teste do projeto troca os votos do teste e exige os mesmos limites. Ler o teste, ou só a calibração, é acusado por mutação. Em dado real, só contagem: as 714, 1.977 e 2.548 votações de treino têm linha de voto, sem par repetido. A leitura nova não vai parar o ciclo por isso.
2. **Referência a vencer.** É a de menor escore médio, sem arredondar; no empate, a sem modelo. O teste do projeto traz um candidato que vence a independente e perde para a sem modelo: não vence. Tirar essa regra, por mutação, é acusado.
3. **Condições e motivos.** Saem certos, uma a uma e combinados. 0,95 em qualquer das pontas do intervalo da cobertura conta como contém. O mínimo de 30 conta dias: o buraco do achado 7 está fechado.
4. **Conta refeita com código meu.** Ciclo sintético inteiro: 180 medidas e 27 vereditos iguais ao JSON, com a referência a vencer e todos os motivos. A independente foi a escolhida em 9 comparações e a sem modelo em 18. Como nele ninguém vence, fiz mais 36 vereditos em doze mundos inventados de 600 votações: todos iguais, 11 deles "vence", com as duas referências.
5. **Outros alvos.** Os ciclos sintéticos do voto e da participação, em H1 e H3, continuam iguais aos de `4fc56f8`, no resultado e nas previsões.
6. **Mutações.** 17 nas regras novas, todas acusadas.
7. **Testes e painel.** Passam os 81 testes do placar e do painel e os 34 do laboratório que tratam do placar, do `LEIAME` e de parâmetros. Não repeti o resto. O painel mostra as duas referências, a que vale em cada rodada, as três condições, e diz que a independente é estreita e que não há campeão.

### A dureza do critério

Refiz a simulação com as votações por dia reais, acertos inventados e a reamostragem do projeto (`r6_tres_condicoes.py`). A condição do escore é dada por cumprida, e as rodadas são tratadas como independentes. Chance de passar nas três rodadas:

| Cobertura verdadeira | Acertos do mesmo dia | Só com a faixa (antes) | Com as três condições |
| --- | --- | --- | --- |
| 92% | independentes | 93% | 0% |
| **92%** | **rho 0,2** | **71%** | **9%** |
| 92% | rho 0,5 | 55% | 33% |
| 95% | independentes | 100% | 85% |
| **95%** | **rho 0,2** | **100%** | **78%** |
| 95% | rho 0,5 | 96% | 73% |
| 97% | rho 0,2 | 97% | 10% |

O método conforme não tem cobertura exata de 95% em cada rodada: o tamanho do intervalo sai de uma amostra. Com erros inventados e 30% da variância comum ao dia, a chance dele nas três rodadas é:

| Erro na calibração dividido pelo do teste | Só com a faixa | Com as três condições |
| --- | --- | --- |
| 0,80 | 1% | 0% |
| 0,90 | 72% | 5% |
| 1,00 | 99,5% | **47%** |
| 1,10 | 98% | **5%** |
| 1,25 | 38% | 0% |

Um método sem defeito, com calibração e teste da mesma população, perde mais ou menos metade das vezes. Com 10% de diferença no tamanho do erro, para qualquer lado, quase sempre perde. O achado 2 diz que essa diferença é esperada. **O resultado mais provável é "sem ganho", e isso não quer dizer que o intervalo seja ruim.** Não é motivo para mudar o protocolo agora.

### Achado novo

**11. Dá para vencer sem vencer a outra referência — menor.** O veredito só usa a de menor escore médio. A outra pode ter escore maior e muito variável, e a diferença para ela não excluir o zero. Montei um caso inventado (`r7_exemplo.py`): escore 22 do candidato, 24 da sem modelo e 25 da independente. O intervalo da diferença é de −2 a −2 contra a sem modelo, e de −9,2 a 2,2 contra a independente. Sai "vence". Antes não venceria. É o único jeito mais fácil que achei. É raro, e o protocolo o define assim. **Correção:** nenhuma no código. O resultado já traz a comparação informativa: se houver ganho, a leitura diz se ele também vale contra a outra.

### Ressalvas a trocar ou acrescentar no registro

- **Trocar as ressalvas 1, 2 e 3** por: a referência a vencer é a mais difícil das duas, e vencer exige as três condições. Ganho no placar não cria campeão.
- **Acrescentar:** o critério é duro. Em simulação, um método que cobre 95% de verdade passa nas três rodadas em 78% das vezes, e um que cobre 92%, em 9%. O método conforme com calibração perfeita passa em 47%, e com erro 10% maior ou menor na calibração, em 5%. "Sem ganho" não prova que o intervalo é ruim: ler a cobertura, a largura e o escore de cada rodada.
- **Acrescentar:** conter 95% no intervalo da cobertura não prova que a cobertura é 95%. Quanto mais os acertos do mesmo dia andam juntos, mais largo é esse intervalo e mais fácil é a terceira condição.
- As ressalvas 4 a 12 continuam. A 4 pesa mais agora: descompasso pequeno entre calibração e teste já tira o veredito.
