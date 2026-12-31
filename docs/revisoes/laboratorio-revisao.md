# Revisão independente do programa do laboratório

Data: 31/12/2026. Alvo: commits `73fb57a` (contrato) e `428a5da` (programa): `lab/contrato_do_laboratorio.py`, `lab/laboratorio.py`, `lab/painel.py`, as diferenças em `lab/modelos.py`, `lab/__main__.py` e `Makefile`, `ciclos/LEIAME.md` e os testes. Li o código, rodei casos sintéticos próprios, refiz contas com código meu, mudei o programa de propósito para ver se os testes acusam e rodei em dado real só o que era permitido: `--campeao --horizonte H3` e um ciclo 99 local, cujo único candidato é o campeão com outro nome. Não tive acesso à conclusão de quem construiu, além do que está na D-090 e nas mensagens de commit.

**Veredito:** o programa pode medir o primeiro ciclo **com correções**: a conta está certa e não achei vazamento, mas um ciclo pode ser medido duas vezes sem deixar rastro.

| Gravidade | Quantos | Achados |
| --- | --- | --- |
| Bloqueia | 1 | 1 |
| Importante | 8 | 2 a 9 |
| Menor | 9 | 10 a 18 |

- **Bloqueia**: pode fazer um ciclo declarar ganho ou perda errados, deixar o teste influenciar o ajuste, ou deixar um ciclo ser medido duas vezes sem rastro.
- **Importante**: não muda o número do ciclo 2 como ele está previsto, mas pode levar a conclusão ou contagem errada.
- **Menor**: impacto pequeno, caso raro ou lacuna de teste.

**Antes do ciclo 2:** o achado 1, e os achados 2, 3 e 4, que se corrigem no mesmo trecho. O 8 e o 9 pedem uma frase escrita antes da medida. O 6 pode esperar até o primeiro ciclo em H1 ou H2.

## Achados

### 1. Um ciclo pode ser medido duas vezes sem rastro — bloqueia

**O que está errado.** A recusa de "já medido" só olha dois arquivos do próprio clone: o JSON e o livro (`lab/laboratorio.py:779-780`). O programa não olha se já há previsões do ciclo em `dados`, nem compara o livro com o que está em commit.

**Evidência**, em base sintética:

| Caso | O que aconteceu |
| --- | --- |
| Ciclo medido em um clone e de novo em outro, os dois ligados à mesma pasta `dados`, como manda o `ciclos/LEIAME.md` | O segundo foi aceito. As previsões do primeiro foram regravadas sem aviso. Cada livro mostra uma execução só |
| No mesmo clone, JSON e livro apagados do disco | Aceito, mesmo com os dois arquivos em commit. O livro novo só tem a segunda execução |
| Já existe `dados/previsoes/<captura>/ciclo-2/` | Aceito |

**Risco.** O livro fica no clone e é copiado à mão. Um clone descartado leva embora o registro de que o ciclo foi medido. Se nada mudou entre as duas vezes, o número é o mesmo. O caso grave junta este achado com o 2: medir, ver o resultado, descartar o clone, emendar o registro que ainda não foi publicado e medir de novo.

**Correção sugerida.**

1. Recusar se a pasta de previsões do ciclo já existir em `dados`. Ela é comum a todos os clones. Depois de uma falha, a pasta é movida à mão, e isso é anotado.
2. Escrever também nessa pasta uma marca de início, antes de ler dado. Assim o segundo clone vê a execução que não chegou a gravar previsões.
3. Recusar se o livro em commit não for o começo do livro em disco, ou se um `ciclo-<n>.json` em commit não estiver no disco.

Nada disso impede quem queira apagar tudo. Impede o engano e deixa rastro no uso normal.

### 2. O registro pode mudar entre uma execução que falhou e a seguinte — importante

**O que está errado.** O programa conta commits do arquivo na história atual (`conferir_registro`, linha 243). Um `git commit --amend` reescreve a história e deixa um commit só. O livro guarda o SHA-256 do registro, mas o programa não o compara com o das execuções anteriores do mesmo ciclo.

**Evidência.** Registrei, rodei com falha, troquei `c = 0.5` por `c = 0.9` com `--amend` e rodei de novo. Aceito. O livro ficou com `f224cf…` na primeira execução e `7d34f7…` na segunda.

**Risco.** O registro muda depois de uma tentativa que já pode ter deixado previsões com o voto em disco (achado 13). Há rastro no livro, mas ninguém é avisado.

**Correção sugerida.** Recusar se o livro tiver linha do mesmo ciclo com outro `sha256_do_registro`. Exigir que o commit do registro já esteja no repositório público antes de rodar.

### 3. Execução morta depois de gravar o resultado some das contagens — importante

**O que está errado.** O resultado é gravado antes da linha de fim. Com SIGKILL entre os dois, o JSON existe e o livro só tem o início. As contagens dos ciclos seguintes saem só das linhas "concluída" (`ciclos_concluidos`, linha 716).

**Evidência.** Matei o processo logo depois de `_gravar_resultado`. O ciclo 3 seguinte gravou `usos_anteriores_da_rodada_3 = 1` e `comparacoes_ate_aqui = 4`. O certo era 2 e 8. Com o JSON apagado, o ciclo 2 voltou a ser aceito. O mesmo erro de contagem ocorre, sem aviso, quando há um `ciclo-<n>.json` sem linha no livro ou quando o livro não foi levado ao commit: testei com um `ciclo-5.json` solto e a contagem ficou em 1.

**Risco.** O relatório diz que a rodada 3 foi usada menos vezes do que foi. O painel avisa que o livro e os resultados não batem; o programa que mede, não.

**Correção sugerida.** Antes de começar, recusar se os ciclos com resultado em `relatorios/` não forem os mesmos com execução concluída no livro. Dar um modo de fechar a linha que falta.

### 4. Dois processos ao mesmo tempo: os dois medem, e o que falha aparece como concluído — importante

**O que está errado.** Não há trava. A existência do resultado é conferida no começo e não de novo ao gravar: `os.replace` (linha 767) troca o arquivo sem olhar. `anotar_fim` decide "concluída" só pela existência do JSON (linha 800), sem saber quem o gravou.

**Evidência.**

- Os dois processos terminam: o livro tem dois inícios e dois fins "concluída", e o JSON do primeiro é trocado pelo do segundo.
- O segundo falha com `ValueError` depois de o primeiro concluir: o livro diz "concluída" para o segundo, sem erro, com o hash do resultado do primeiro.

**Risco.** O livro afirma uma coisa falsa. O rastro existe, porque há duas linhas de início.

**Correção sugerida.** Uma trava criada de forma exclusiva na pasta de previsões do ciclo (serve também ao achado 1). Gravar o resultado sem substituir. Decidir "concluída" por uma marca do próprio processo, ou pelo campo `execucao` dentro do JSON.

### 5. Recorte com poucos dias pode vencer por acaso — importante

**O que está errado.** O programa aceita recorte com dois dias de votação em uma rodada. `medidas.comparar` só exige dois. Com poucos dias, a reamostragem dá intervalo estreito demais.

**Evidência.** Simulei diferenças diárias sem ganho nenhum (média zero, 4.000 sorteios por linha). A frequência esperada é 2,5%.

| Dias no recorte | "Vence" por acaso |
| --- | --- |
| 2 | 25,5% |
| 3 | 12,4% |
| 5 | 8,4% |
| 8 | 6,4% |
| 13 | 4,1% |
| 30 | 3,2% |
| 120 | 2,7% |

Com o programa em si, um candidato melhor por pouco em 2 dias e 6 votos recebeu "vence com relevância".

**Risco.** Não atinge o ciclo 2: o recorte "nenhuma" tem 169, 65 e 124 dias nas rodadas 1, 2 e 3. Atinge ciclos por tipo de matéria ou partido pequeno. Um dia só faz a execução falhar no fim do ajuste, com `ErroDeMedida`.

**Correção sugerida.** Fixar no contrato um mínimo de dias por rodada (30, por exemplo) e contá-los antes de ajustar. Abaixo dele, não há veredito, e portanto não há ganho.

### 6. As variáveis não são conferidas em H1 e H2, e a rodada 1 não é conferida em nenhum horizonte — importante

**O que está errado.** A única conferência das entradas é o log loss do campeão. Em H1 e H2 o campeão é a regressão sobre regras, que não lê variável nenhuma. A rodada 1 não tem publicado no contrato, embora `relatorios/ciclo-1.json` tenha o valor dos dois modelos nela. Nenhum hash de arquivo de `dados` vai ao resultado.

**Evidência.** Em sintético, troquei todas as variáveis numéricas de `H1.parquet` por números sorteados. O ciclo em H1, com candidato de árvores, rodou até o fim e gravou `igual: true` nas duas conferências.

**Risco.** `dados/` não é versionado. Variáveis feitas por outro código passariam despercebidas no ciclo por tipo de matéria, que é o próximo da fila. Em H3, o campeão lê todas as variáveis, e uma troca assim muda o número: ali a conferência serve. As previsões das regras são conferidas contra `relatorios/regras.json`, com log loss regra a regra.

**Correção sugerida.** Gravar no resultado o SHA-256 de cada arquivo lido de `dados`. É o achado 8 da revisão do ciclo 1, ainda aberto. Ter em commit os hashes das variáveis e recusar se diferirem. Acrescentar a rodada 1 à conferência, com `relatorios/ciclo-1.json`. Em H3 o valor bate: 0,183405.

### 7. Há caminhos para rodar código ou conferência alterados sem recusa — importante

**O que está errado.** `CODIGO_DO_LABORATORIO` não tem os dois arquivos da conferência do campeão. E `git status` não vê arquivo ignorado, nem olha o que está solto na raiz.

**Evidência.** `conferir_registro` aceitou todos estes casos:

| Caso | Efeito |
| --- | --- |
| `relatorios/prova.json` alterado e fora de commit | O número com que o campeão é comparado pode mudar sem recusa. O teste `test_campeao_diferente_do_publicado_faz_falhar` faz isso e chega até a medida |
| Módulo solto na raiz com o nome de uma biblioteca | `python -m lab` procura primeiro na raiz. Criei um `threadpoolctl.py` lá, e ele foi carregado no lugar do verdadeiro |
| `lab/novo.py` listado em `.git/info/exclude` | Não aparece como pendente |
| `git update-index --assume-unchanged` no código e no registro | As duas alterações passam. Exige intenção |

**Risco.** Em clone limpo, nada disso acontece sozinho. Mas o programa não confere que o clone é limpo: só olha a lista.

**Correção sugerida.** Pôr os dois arquivos de `CONFERENCIA_DO_CAMPEAO` na lista. Recusar qualquer arquivo `.py` não rastreado na raiz e em `lab`, inclusive ignorado (`git status --ignored`, fora `__pycache__`). Comparar o hash do registro com o de `HEAD`.

### 8. O contrato não diz o que um ganho em recorte faz com o campeão — importante

**O que está errado.** O protocolo 2.0 define campeão como o candidato com ganho mais recente "em um alvo e horizonte". A D-090 deixa um ciclo ser medido só em um recorte. Lido ao pé da letra, quem vence só nas linhas sem orientação vira campeão de H3 inteiro, mesmo se for pior no resto. O contrato só diz que o campeão muda "por decisão registrada".

**Evidência.** `lab/contrato_do_laboratorio.py`, comentários de `CAMPEOES` e de "Ganho do ciclo". Em `test_com_recorte_so_contam_as_linhas_dele`, o candidato vence com relevância no recorte e não vence no teste inteiro.

**Risco.** É a leitura que mais facilita para o candidato. Três dos quatro candidatos do ciclo 2 são ajustados só no recorte: fora dele, não foram treinados para prever.

**Correção sugerida.** Escrever antes do ciclo 2: ganho em recorte só vale para o recorte. Para virar campeão do horizonte, o método inteiro (candidato no recorte, campeão no resto) precisa ser registrado e vencer em todas as linhas.

### 9. No ciclo 2, a rodada 3 já foi vista neste mesmo recorte — importante

**O que está errado.** O resultado vai dizer `usos_anteriores_da_rodada_3 = 1`, como se fosse um uso genérico. Mas `docs/relatorio.md` (linha 148) já publicou, para as linhas "nenhuma" de 2025–2026, o campeão com 0,406 e a regra 8 com 0,460. A hipótese nasceu depois de se ver esse quadro. E o recorte não é a mesma coisa nas três rodadas.

**Evidência.** Contagens do ciclo 99 e das variáveis, sem candidato novo:

| Rodada | Votos de treino no recorte | Votos no teste | Votações | Votos por votação | Dias |
| --- | --- | --- | --- | --- | --- |
| 1 | 13.889 | 29.245 | 1.037 | 28 | 169 |
| 2 | 43.134 | 8.340 | 195 | 43 | 65 |
| 3 | 51.474 | 111.605 | 537 | 208 | 124 |

O próprio relatório diz que o vazio de 2025 vem da fonte (D-075).

**Risco.** Ler a rodada 3 como teste limpo desta hipótese. E ler as três rodadas como o mesmo fenômeno: até 2024 são de 13 a 78 votos por votação, conforme o ano; em 2025, cerca de 270.

**Correção sugerida.** Dizer as duas coisas no registro do ciclo 2, antes de medir. Não é defeito do programa.

### 10. Na família `regras`, `treino = "recorte"` só filtra a segunda metade — menor

As regras continuam contadas com todas as linhas da primeira metade do treino; só a regressão é ajustada no recorte (`_treino_das_regras`, linha 334, e `ajustar`). Um teste diz isso em comentário, mas o contrato e o `ciclos/LEIAME.md` dizem só "ajusta só com as linhas de treino que estão no recorte". Não é vazamento, e parece a leitura mais útil. O quarto candidato do ciclo 2 depende dela. **Correção:** escrever nos dois lugares.

### 11. O conteúdo do registro é relido no fim — menor

O resultado grava `conteudo` lendo o arquivo de novo depois de medir (linha 821), e o SHA-256 é o do começo. Alterei o arquivo durante a execução: o resultado saiu com `c = 0.9` em `conteudo`, tendo medido `0.5`. O hash gravado não bate com o conteúdo, e só quem comparar percebe. O painel mostra o `conteudo`. **Correção:** ler o arquivo uma vez e usar os mesmos bytes para o registro, o hash e o resultado.

### 12. O livro pode ficar ilegível por causa da mensagem de erro — menor

`ler_livro` usa `splitlines()`, que também quebra em U+2028, e a gravação não escapa esse caractere. Uma falha com ele na mensagem travou todas as execuções seguintes ("linha ilegível"). O painel lê do mesmo jeito. Linha com JSON válido e sem os campos dá `KeyError`, e não recusa clara. **Correção:** separar só por `\n` e conferir os campos.

### 13. Falha entre gravar as previsões e gravar o resultado deixa as previsões — menor

Simulei disco cheio em `_gravar_resultado`. Ficaram os 18 arquivos de previsão, com o voto, e o livro diz "falhou". O comentário da linha 828 diz que as previsões só vão ao disco com tudo pronto, o que é verdade, mas quem ler a pasta mede o ciclo sem que ele conste como medido. **Correção:** gravar em pasta provisória e trocar o nome depois do resultado, ou apagar na falha.

### 14. A descrição pode ser mal lida — menor

- **Instável perto de zero.** As contribuições somam 1 e a conta é a que o texto diz. Mas, com diferença total de −0,000051, os dois valores deram 1.268,6 e −1.267,6. Não há aviso. Ao lado do quociente deveria ir a parcela em log loss por voto.
- **O JSON não diz que não vale para o ganho.** `no_teste_inteiro` traz `vale_para_o_ganho: false`; `descricoes` não traz, nem diz que é no teste inteiro.
- **"(outros)"** lista os nomes agrupados. Não esconde nada além do valor de cada um.

### 15. O painel mostra só a rodada 3 na descrição e não qualifica o ganho — menor

- A descrição sai só da rodada 3 (`RODADA_DESCRITA`). No ciclo 2, a resposta a "quanto do ganho vem dos votos sem orientação" apareceria como 51,3%. Nas rodadas 1 e 2, a mesma conta dá 7,2% e 4,0%. São números do campeão, já medido.
- O quadro diz "Ganho: Sim, em H3 (nome)". Não diz se é com ou sem relevância, nem que vale só no recorte, nem que o ganho só conta depois da revisão (protocolo 2.0, seção 3, passo 5). O aviso do topo existe e está certo.

### 16. Diferenças entre o contrato e o protocolo 2.0 — menor

- **"Vence" sem relevância conta como ganho.** É a leitura que mais facilita declarar ganho, depois da do achado 8. Está dita na D-090 e segue o ciclo 1. O protocolo diz só "pelo critério de veredito".
- **A referência não está no arquivo do ciclo.** O protocolo diz que o registro traz "a referência a vencer". Aqui ela é escolhida no próprio teste, em cada rodada. Isso desfavorece o candidato, mas é diferente do texto.
- **O candidato ficou mais amplo** que "família, variáveis e parâmetros": entraram `treino` e `separado_por`.
- **"Dois ciclos seguidos sem ganho: o alvo para"** não é conferido nem mostrado.
- **`comparacoes_ate_aqui`** não inclui o ciclo 1 (seis comparações) nem diz isso.

### 17. Parâmetros absurdos passam pela leitura — menor

`c = 1e-320` e `taxa_de_aprendizado = 50` são aceitos. Um inteiro de 400 algarismos dá `OverflowError` em vez de recusa. Dois candidatos iguais com nomes diferentes também são aceitos. Só gasta execução. **Correção:** faixas aceitas por parâmetro.

### 18. Conferências sem teste — menor

Fiz 43 mudanças em `lab/laboratorio.py`, uma de cada vez, e rodei `testes/test_laboratorio.py` sem os casos de recusa do registro e da linha de comando. Os testes acusaram 28. As 15 que passaram:

| Mudança que passou | Leitura |
| --- | --- |
| Não conferir as previsões das regras com `regras.json` | **Buraco.** É a única conferência das previsões das regras |
| Não conferir que elas são das votações de teste | **Buraco**, o mesmo da revisão do ciclo 1 |
| Aceitar `regras.json` de outra captura | **Buraco** |
| Aceitar votação de treino sem variáveis | **Buraco.** O treino encolheria calado |
| Aceitar linha de treino sem variáveis em `categoria_no_treino` | **Buraco.** Viraria "ausente" |
| `rodar` não chamar `_conferir_valores` | **Buraco.** A função é testada, a chamada não |
| Descrição com a melhor regra do recorte, e não do teste inteiro | **Buraco** |
| Não ordenar as linhas de treino das árvores | Buraco em sintético. Em dado real a conferência do campeão deveria acusar; não testei |
| Tirar a recusa de recorte vazio no treino; tirar a de recorte sem voto no teste | Pela leitura do código, outra conferência para o programa adiante, com mensagem pior |
| Não olhar alteração pendente só do registro | Equivalente: a pasta `ciclos` é conferida logo depois |
| Tirar o `fsync` do livro | Não dá para testar sem derrubar a máquina |
| Três mudanças minhas que não alteravam nada | Equivalentes. Refiz uma delas do jeito certo (campeão fora da referência), e o teste acusou |

## O que tentei e não quebrou

- **Vazamento.** Troquei os desfechos de todas as votações posteriores ao treino, na base e nas previsões das regras. Nenhuma previsão mudou, nas duas famílias, com `treino = "recorte"` e com `separado_por`. Troquei também as variáveis das votações posteriores ao treino: o ajuste não mudou. Categoria nova não entra no ajuste. O filtro do recorte usa a variável calculada antes do voto.
- **Ajuste no recorte.** Refiz com código meu a montagem do treino das duas famílias, só nas linhas do recorte, e ajustei com as mesmas classes de modelo. As previsões são iguais, linha a linha.
- **Fidelidade ao campeão, em dado real.** `--campeao` em H3: 0,183405, 0,241696 e 0,296724, iguais aos publicados. No ciclo 99, o candidato-clone é igual ao campeão em todas as linhas das três rodadas (maior diferença zero), com as mesmas medidas, diferença 0, intervalo [0; 0] e "não vence". Nas rodadas 1 e 2, as probabilidades são também idênticas às gravadas pelo ciclo 1.
- **`ModeloRegras()` e `ModeloArvores()`** sem argumentos dão as mesmas previsões, bit a bit, que os de `29b13d1`.
- **Conta.** Refiz, a partir das previsões gravadas de um ciclo sintético, log loss, referência, diferença, intervalo por dias e o sinal do veredito, em três rodadas, dois horizontes e dois candidatos. Tudo confere até a sexta casa. Não refiz ali o erro de calibração, que separa "com" de "sem relevância". Em dado real, o log loss do campeão no recorte também confere.
- **Recorte.** Candidato, campeão e regras usam as mesmas linhas. Só entram na reamostragem os dias que têm voto no recorte. A referência é escolhida nas linhas do recorte. Variável e previsões concordam em todas as linhas de teste de 2021 a 2026. No treino da rodada 1 (2019–2020) essa conferência não existe.
- **Conferência no teste inteiro, e não no recorte.** A folga de arredondamento, na rodada 2, corresponde a no máximo 0,00003 de log loss se estivesse toda no recorte. Não preocupa.
- **Ganho.** Rodada faltando, ou candidatos diferentes em cada rodada, não dá ganho.
- **Registro no Git.** Recusados: fora de commit, alterado, dois commits, alterado e revertido, apagado e recriado, alterado dentro de um merge, módulo novo em `lab`. Renomear para outro número é aceito, e é outro ciclo.
- **Leitura do registro.** Fora os casos do achado 17, tudo que tentei foi recusado antes de ler dado, com mensagem clara.
- **Painel.** Nenhum HTML passou sem escape em pergunta, nome, valor, veredito e erro. Não há recurso externo. Não achei conta nova além de contagens.

## O que não revisei

- As variáveis, as regras e a base: tomei como certas as revisões anteriores.
- `treino = "recorte"`, `separado_por` e parâmetros novos em dado real, porque isso mediria candidato novo.
- H1 e H2 em dado real. Não rodei o campeão neles.
- Se o ajuste das árvores dá os mesmos números em outra máquina ou com outro número de núcleos.
- A suíte inteira. Rodei só `test_laboratorio.py` e `test_painel.py` (105 testes, todos passam).
- Sinal ou Ctrl-C repetido durante a anotação do fim.

## O que gravei

- Em `dados`: só `previsoes/2026-12-28/ciclo-99/`, seis arquivos, já apagada. Comparei a lista de arquivos, tamanhos e datas antes e depois. A única outra diferença são 20 arquivos de `previsoes/2026-12-28/prova-conferencia/`, regravados às 15h59 (UTC) com os mesmos tamanhos. Não fui eu: `relatorios/prova-conferencia.json` do projeto principal mudou na mesma hora, o que indica um `prova --conferir` rodando lá.
- No clone: um commit local com `ciclos/ciclo-99.toml`, mais o resultado, o livro e o painel desse ciclo.
- Nenhum candidato novo foi medido em dado real.
