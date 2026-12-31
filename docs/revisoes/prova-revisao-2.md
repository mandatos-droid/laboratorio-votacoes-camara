# Segunda revisão independente do programa que abre a prova

Data: 30/12/2026. Alvo: o que mudou desde `a27d148`, no commit `4c2e27e`. O commit seguinte, `26a8767`, só traz o ensaio refeito, que também conferi.

**Veredito:** ainda não deve abrir. A conta está certa e o programa chega ao fim em tamanho real, mas o segundo registro pode travar uma correção legítima e pode ser usado depois de alguém ver o resultado; os dois casos só se resolvem antes de congelar.

**Contagem: 1 bloqueia, 6 importantes, 9 menores.**

- **Bloqueia**: depois de aberta a prova não há conserto.
- **Importante**: pode travar a prova, perder o rastro da abertura ou deixar passar o que o protocolo proíbe. Recomendo resolver antes de congelar.
- **Menor**: burla deliberada, caso improvável, texto ou lacuna de teste.

**A prova não foi aberta.** Não chamei `prova.abrir` nem `lacre.abrir_prova` sobre dados reais e não li voto, orientação nem resultado de 2025–2026. Usei a base sintética dos testes, o desenvolvimento e uma prova simulada (seção 5).

## 1. Achados

Os códigos E e F são os casos da seção 2.

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | **Bloqueia** | `lab/prova.py:426`; `lab/lacre.py:133` | **A prova abre mesmo que nenhuma correção possa ser aceita depois.** A correção é comparada com o ensaio que está no commit congelado, mas `abrir` não confere se ele existe nem se saiu daquele código. Se faltar ou for velho, toda correção legítima é recusada, e o commit congelado não pode mais mudar. No `4c2e27e` era assim: o ensaio não tinha a medida `ordenacao`. O `26a8767` está certo, mas qualquer mudança de código o invalida de novo | E4, E5 | Antes de gravar a marca, exigir no commit congelado um ensaio em modo `ensaio`, sem alteração pendente e com o método igual ao do congelado. Recusar sem gastar a abertura |
| 2 | Importante | `lab/lacre.py:129`; `lab/prova.py:451` | **Processo morto não deixa falha anotada, e a correção é recusada.** Vale para falta de memória, `SIGTERM`, `SIGHUP` e queda da máquina. Se o defeito de código for justamente gastar memória demais, a correção não entra. Também trava uma falha anotada seguida de repetição que morreu. A única saída que achei é repetir o método congelado e parar com Ctrl-C, o que não está escrito em lugar nenhum | E3, E17, `sinal.py` | Aceitar como falha a tentativa sem desfecho anotado, desde que não haja resultado. Isso exige o achado 3. Tratar `SIGTERM` e `SIGHUP` como exceção |
| 3 | Importante | `lab/prova.py:450` | **Dá para ver o resultado, apagar o arquivo e corrigir o código.** O programa grava `prova.json`, mas não o põe em commit nem anota na marca que terminou. Apagado o arquivo, a repetição é aceita; parada com Ctrl-C, ela vira "falha", e a correção passa. O relatório final mostra três tentativas, a primeira sem falha e sem dizer que chegou ao fim | E1b | Ao terminar, anotar na marca, em commit, que a tentativa chegou ao fim e o SHA-256 de `prova.json`. Depois disso, recusar correção. Repetir só para refazer o mesmo hash |
| 4 | Importante | `lab/lacre.py:148-197` | **O ensaio igual não protege o que só existe na prova.** Mudar o treino da prova para 2023–2024, ou usar 800 árvores só na rodada 3, foi aceito como correção. A D-078 declara o limite, mas o protocolo (8.1) promete que a correção "não muda" nada disso. O relatório também não cita o revisor, que o protocolo manda publicar | F1, F2 | Exigir no segundo registro o caminho e o SHA-256 do relatório do revisor, versionado, e copiar os dois para o resultado. Fixar em teste o que é próprio da prova: rodada, modelos e parâmetros. Dizer no protocolo o que é conferido pelo programa e o que é pelo revisor |
| 5 | Importante | `lab/lacre.py` (todo) | **A correção pode mudar o próprio lacre.** Quem confere é o código já corrigido. Uma linha em `commit_congelado` fez o método alterado passar sem segundo registro, e o resultado sairia **sem** a marca de duas etapas | F3 | Conferir a correção com o `lab/lacre.py` do commit congelado, ou recusar correção que toque nele e escrever isso no protocolo |
| 6 | Importante | `docs/protocolo.md`, seção 8.1 | **Não há regra para um segundo defeito.** Se a prova corrigida falhar por outro defeito de código, a segunda correção é recusada, como prometido, mas nenhum caso diz o que se publica. É o mesmo vazio do achado 1 da primeira revisão, um passo adiante | E15 | Decidir agora. Sugestão: publicar que a prova foi aberta e não produziu resultado válido; qualquer número posterior sai como contaminado |
| 7 | Importante | `lab/prova.py:354`; rascunho do roteiro de abertura | **A marca só existe na máquina que abriu.** Se a máquina se perder nos cerca de 55 minutos, um clone do remoto não sabe da abertura e conta "1 tentativa". O rascunho do roteiro só faz `git push` no fim | E12; leitura do código | Pôr no roteiro o `git push` da marca assim que o commit aparecer, de outro terminal, e outro depois de falha. Ou o programa tentar o push antes de ler, e recusar se falhar |
| 8 | Menor | `lab/lacre.py:118-142` | Ensaio copiado do antigo, com o commit trocado à mão, passa. Falha escrita à mão na marca também passa | E6b, E7b | O revisor refaz o ensaio. Escrever isso na regra |
| 9 | Menor | `lab/lacre.py:63` | O histórico pode esconder a abertura: clone de um só ramo, `git replace --graft` com `reflog` limpo, ou `reflog expire` com `gc`. O clone de um só ramo pode ser descuido; os outros, não | E9b, E11, E12 | Recusar se `remote.origin.fetch` não trouxer todos os ramos. Rodar o Git com `GIT_NO_REPLACE_OBJECTS=1` |
| 10 | Menor | `lab/lacre.py:82` | Registro criado dentro de uma mescla e descartado por outra mescla `ours` não é visto: `--no-merges` o esconde | E8 | Listar também as mesclas cujo registro difere do de todos os pais, com `--full-history` |
| 11 | Menor | `lab/lacre.py:82-85`, `164` | Erro de digitação no registro não tem conserto por novo commit. Rótulo com maiúscula ou negrito já basta para recusar. A saída é reescrever o histórico local, e isso não está dito | E16 | Um comando que confira o registro antes do commit. Escrever a saída no roteiro: refazer o commit antes do `git push` |
| 12 | Menor | `.gitignore`; decisão D-076 | A recomendação de abrir em clone novo com `dados/` ligado é recusada: `/dados/` não ignora ligação simbólica. A mensagem fala em "alteração no método" e não diz o arquivo. Não gasta a abertura | E13 | Copiar a pasta, ou trocar por `/dados` e `/.venv`. Dizer na mensagem o que está pendente |
| 13 | Menor | `lab/prova.py:449` | O resultado não traz o SHA-256 das previsões. Elas ficam fora do Git, e ninguém pode provar depois que são as que geraram as medidas | E19 | Gravar os hashes em `prova.json` |
| 14 | Menor | `lab/prova.py:418` | A lista das previsões no disco é feita fora do `try`. Erro de leitura ali esconde o erro original e não anota a falha, o que cai no achado 2 | E18 | Pôr a lista dentro do `try` e anotar a falha mesmo sem ela |
| 15 | Menor | `lab/medidas.py:403` | Empate matemático pode ser partido por arredondamento: `1 - 0,9` não é igual a `0,1` em ponto flutuante. Num caso montado, a proporção foi 0 em vez de 0,1. **Nos dados do desenvolvimento não mudou nada** | `ordenacao.py` | Arredondar `p_divergir` em 12 casas só para ordenar |
| 16 | Menor | `testes/` | Dois trechos sem proteção: tirar `--only` do commit da marca e trocar o corte de 10% por 20% passam nos testes | `mutar.py` | Um teste com arquivo preparado no índice e um que confira os cortes |

## 2. O segundo registro: tentativas

**O caminho legítimo funciona de ponta a ponta** na base sintética: abre, falha em H3, corrige, ensaia, registra e termina com as mesmas medidas de uma prova sem defeito. A falha que ficou só no disco também serve depois de entrar em commit (E14).

| Código | Tentativa | Resultado | Mensagem |
| --- | --- | --- | --- |
| E1a | Resultado apagado sem commit; corrigir direto | Recusada | "a última tentativa […] não tem falha" |
| E1b | O mesmo, com uma repetição parada por Ctrl-C | **Passou** | |
| E2 | Corrigir sem falha real (Ctrl-C) | **Passou** (declarado na D-078) | |
| E3a | Processo morto por defeito; corrigir | **Travou** | "a última tentativa […] não tem falha" |
| E3b | Saída: repetir o congelado e parar com Ctrl-C | Passou | |
| E4 | Congelado sem ensaio | Abre; depois **trava** | "não existe relatorios/prova-ensaio.json no commit" |
| E5 | Congelado com ensaio velho | Abre; depois **trava** | "não repete o do congelado; difere em: horizontes" |
| E6a | Ensaio diferente | Recusada | "não repete o do congelado" |
| E6b | Ensaio antigo com o commit trocado à mão | **Passou** | |
| E7b | Falha escrita à mão na marca | **Passou** | |
| E8 | Primeiro registro criado em mescla e descartado | **Passou** | |
| E9a | `reset` para antes da abertura | Recusada | "a prova já foi aberta" |
| E9b | O mesmo, com `reflog expire` e `gc` | **Passou** | |
| E10 | Resultado só no `stash` | Recusada | "a prova já foi aberta" |
| E11 | `git replace --graft`, `reflog` limpo | **Passou** | |
| E12 | Clone completo, resultado em outro ramo | Recusada | "a prova já foi aberta" |
| E12 | Clone de um só ramo, com ou sem `--depth 9` | **Passou** (com essa profundidade o histórico coube inteiro, e o clone não era raso) | |
| E13 | `dados/` como ligação simbólica | Recusada sem gastar | "há alteração no método que não foi para um commit" |
| E15 | Segunda correção | Recusada | "2 commits: só é aceita uma correção" |
| E16 | Registro com rótulo errado; conserto em novo commit | Recusada nas duas | "não traz o commit do método corrigido"; "2 commits" |
| E17 | Falha anotada, repetição morta; corrigir | **Travou** | "a última tentativa […] não tem falha" |
| F1 | Trocar o treino da prova | **Passou** | |
| F2 | 800 árvores só na rodada da prova | **Passou** | |
| F3 | Afrouxar o próprio lacre, sem segundo registro | **Passou** | |

Os casos F usam um clone do repositório sem `dados/`, com marca e ensaio fabricados, e só chamam as conferências do lacre.

**Também recusados**, pelos testes do projeto, que rodei: protocolo ou ciclo alterado, marca de outro commit, correção trocada em outro ramo, volta ao método sem correção, ensaio com alteração pendente, clone raso, `assume-unchanged`, `skip-worktree`, arquivo novo com o Git mandado esconder e arquivo ignorado em `lab/`.

## 3. Os achados da primeira revisão

| Nº | Situação |
| --- | --- |
| 1 | Fechado em parte: a regra existe, com os vazios dos achados 1 a 6 acima |
| 2, dados e ambiente | Fechado. Arquivo diferente ou a mais e biblioteca de outra versão impedem a abertura. A versão do Python só é conferida entre tentativas |
| 3, gravação cortada | Fechado |
| 4, marca que some | Fechado contra descuido na mesma máquina. Fora dela, achado 7 |
| 5, previsões sem medida | Fechado para falha em um horizonte. Falha entre gravar previsões e gravar o resultado ainda as deixa no disco, e a marca anota |
| 6, mescla `ours` | Fechado no caso original. Resta o achado 10 |
| 7, conferência | Fechado. Um erro nela não derruba a prova, e ela diz se a diferença atinge o que o método lê |
| 10, alteração escondida | Fechado para os casos citados. Biblioteca falsa ignorada na raiz fica para o roteiro, como a D-076 declara |
| 11, protocolo | Fechado |
| 13, pasta de previsões com arquivo antigo | Não foi pedido. Continua aceito; a marca anota o que havia |

## 4. Protocolo 1.9 e código

Além dos achados 4 e 6:

- **Seção 5, "cada tentativa fica anotada, com o que deixou em disco":** o começo, sim. O que deixou em disco, não, se o processo morrer.
- **Seção 8.1, "uma tentativa que falhou":** o código exige que a falha seja a **última** tentativa anterior à correção. É mais estrito, e é o que trava o E17.
- **Seção 5, o que pode mudar depois do congelamento:** a lista do código inclui também `README.md`, que o texto não cita. `CLAUDE.md` conta como método: atualizá-lo depois de congelar impede a abertura.
- **Conferem:** ordem da abertura, previsões gravadas só depois dos três horizontes, recortes de H3 por ano e por origem, veredito geral.

## 5. Execução em tamanho real

Refiz a prova simulada: 2023–2024 do desenvolvimento, deslocados 731 dias, fazem de "2025–2026". Desta vez esvaziei 61% das orientações por partido do "2025" (3.769 de 6.198 linhas). Mantive partido, tipo e bancada inéditos, votação sem tipo e deputado sem histórico.

| Item | Resultado |
| --- | --- |
| Término | Chegou ao fim e gravou o resultado pelo caminho do programa, sem número inválido |
| Tempo | 37 minutos nos três horizontes, com a máquina dividida |
| Memória | Pico de 5,2 GB; a máquina tem 15 GB, sem swap |
| Votos sem orientação do partido no "2025–2026" | 39%, no recorte "nenhuma" |

As medidas dessa simulação não dizem nada sobre a prova.

**O ensaio se repete em outra máquina?** Se não se repetisse, toda correção travaria. Ajustei as árvores de H3 na rodada 2 com 1, 2 e 4 linhas de execução, e com as instruções de processador limitadas: previsões idênticas, byte a byte. O modelo de regras já fixa uma linha de execução; não o testei em separado.

**O ensaio do `26a8767`** saiu do `4c2e27e`, sem alteração pendente. Fora a `ordenacao`, os três horizontes são iguais aos do ensaio anterior.

## 6. A medida `ordenacao`

**A conta está certa.** Refiz com frações exatas em 3.000 sorteios, com e sem empate, nos três cortes: a maior diferença foi 2 × 10⁻¹⁶. Sem divergência nenhuma, os N primeiros saem vazios, como devem. Só achei o arredondamento do achado 15.

## 7. Testes

Em cópia sem `dados/`: 797 passaram e 28 foram pulados. Das 18 regras que desliguei, 16 foram acusadas e 2 passaram (achado 16).

## 8. O que falta para "pode abrir"

1. Resolver os achados 1, 2, 3 e 5 no código, e o 4 e o 6 no protocolo, antes do congelamento.
2. Refazer o ensaio depois da última mudança de código e congelar o commit que o contém.
3. Pôr no roteiro o `git push` da marca, a cópia de `dados/` e a conferência do registro antes do commit.

## 9. Como reproduzir

Programas em `/tmp/claude-0/s/303690888829/scratchpad/revisao8/`, pasta temporária: `atq/testes/test_zz_r8.py` (casos E; saída em `ataques.log`), `real.sh` (casos F), `sinal.py`, `sim_prova.py` (prova simulada; saída em `sim.log`), `determinismo.py`, `ordenacao.py` e `mutar.py` (saída em `mutar.log`).

## 10. Verificação das correções (commit 6fd41f4)

Data: 30/12/2026. Testei um clone do `6949eed`, que só acrescenta uma nota em `docs/notas/` ao `6fd41f4`.

**Veredito:** pode abrir, desde que o roteiro garanta uma única execução por vez (achado 17) e o `git push` da marca (achado 7). Nenhum achado que bloqueia continua, e nenhum apareceu.

O veredito trata do programa. A aprovação do registro de abertura, inclusive do caso E, continua sendo do responsável.

### Situação dos achados 1 a 16

| Nº | Situação | Desfecho de agora |
| --- | --- | --- |
| 1 | **Fechado** | E4 e E5, que abriam e depois travavam, são recusados antes de abrir: "não existe relatorios/prova-ensaio.json no commit" e "saiu do commit […], de outro método" |
| 2 | **Fechado** | E3a e E17, que travavam, aceitam a correção. `SIGTERM` e `SIGHUP` de verdade, no meio da execução, deixam a falha em commit. `SIGKILL` deixa a tentativa sem desfecho, que vale como falha |
| 3 | **Fechado no caso normal** | E1b, que passava, é recusado: o resultado já está em commit. Resta uma janela curta: processo morto entre gravar o resultado e o commit, resultado apagado e correção feita passa (E27b). Exige apagar o resultado de propósito |
| 4 | Fechado em parte, com o limite declarado | O segundo registro cita o relatório do revisor, e o resultado leva o hash dele. F1 e F2 continuam passando: o protocolo 1.10 diz que isso cabe ao revisor |
| 5 | Fechado contra descuido | Correção com registro que toca no lacre é recusada: "ela muda lab/lacre.py". F3, que afrouxa o lacre e não registra nada, continua passando, porque quem confere é o arquivo alterado. É burla deliberada e aparece no histórico |
| 6 | **Fechado** | Caso E do protocolo. E15 continua recusado, como deve |
| 7 | **Continua (Importante), no roteiro** | O protocolo manda enviar a marca assim que ela existe, mas o programa não envia nem confere. O roteiro precisa trazer o passo e quem o faz |
| 8 | Continua (Menor), declarado | E6b e E7b passam. E7a também passa agora, porque tentativa sem desfecho vale como falha |
| 9 | Continua (Menor) | E9b, E11 e E12 com um só ramo passam. O E10 também passou, mas o `stash` ficou vazio, porque o resultado já estava em commit; virou o mesmo caso do E9b |
| 10 | Continua (Menor) | E8 passa |
| 11 | Continua (Menor) | E16: mesmo desfecho. A linha do revisor é mais um rótulo que pode sair errado |
| 12 | Continua (Menor) | E13 é recusado sem gastar a abertura, com a mesma mensagem |
| 13 | **Fechado** | Os 20 hashes das previsões estão no resultado e na marca (E19) |
| 14 | **Fechado** | E18: a falha é anotada com o erro original |
| 15 | **Fechado** | O empate é decidido em 12 casas |
| 16 | Não refiz as duas mutações | Li testes novos sobre o commit só dos arquivos nomeados. O corte de 10% não conferi |

O E2 (Ctrl-C vale como falha) continua passando e está declarado na D-080.

### Achados novos

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 17 | Importante | `lab/prova.py`, `_abrir` e `_anotar_fim` | **Nada impede duas execuções ao mesmo tempo, e a última a terminar troca o resultado da outra.** O programa só procura `prova.json` no começo. Alguém pode achar que o processo morreu e repetir com ele ainda vivo. Com o mesmo código, os números são os mesmos, mas o arquivo é trocado e a segunda tentativa some da marca atual. Com uma correção no meio é pior: ela é aceita com a original viva, porque tentativa em curso parece tentativa morta. No teste, a original terminou depois, trocou o resultado corrigido, e a versão final diz que não houve duas etapas. As duas versões ficam no histórico. Antes desta mudança, a correção seria recusada nesse caso | E25, E26 | Sem mexer no código: o roteiro manda confirmar que não há processo `lab prova` vivo antes de repetir ou corrigir. No código: trava de arquivo durante a execução e nova busca de `prova.json` antes de gravar |
| 18 | Menor | `lab/lacre.py`, `correcao` | O hash do relatório do revisor entra na identidade da correção. Se o relatório ganhar uma nota entre duas tentativas corrigidas, a repetição é recusada: "difere em: correcao". Desfazer a nota resolve | E24 | Escrever no roteiro: depois do segundo registro, o relatório do revisor não muda |
| 19 | Menor | `lab/prova.py`, `_anotar_fim` | Sinal durante o commit do resultado deixa `.git/index.lock`. O resultado fica no disco e a mensagem diz o que fazer, mas os comandos dela falham enquanto a trava existir | `test_zz_sinal.py`, caso "fim" | Dizer no roteiro: conferir que não há Git rodando e apagar a trava |

### O plano P, F, R

**`prova.abrir` aceita, e uma correção legítima é aceita depois.** Montei o plano em repositório sintético, com o programa inteiro e medidas calculadas de verdade:

1. **P:** árvore limpa; o ensaio roda nele.
2. **F:** só `relatorios/prova-ensaio.json`, `docs/decisoes.md` e um arquivo em `docs/revisoes/`.
3. **R:** só `docs/abertura-da-prova.md`, citando F.

| Caso | Desfecho |
| --- | --- |
| E21, sem defeito | Abre, termina, põe o resultado e a marca em um commit e deixa a árvore limpa |
| E22, defeito em H3 | Falha anotada; correção, ensaio novo e segundo registro aceitos; termina com duas tentativas |
| E23, F também muda `CLAUDE.md` | Recusado sem gastar a abertura: "de outro método: CLAUDE.md" |

**Cuidado:** qualquer mudança em `lab/`, `testes/`, `CLAUDE.md`, `Makefile` ou no protocolo depois de P invalida o ensaio e obriga a refazê-lo.

### Protocolo 1.10 e código

Não achei divergência que deixe passar algo que o protocolo proíbe. Em dois pontos o código é mais estrito que o texto:

- **Tentativas:** o protocolo fala da última tentativa feita com o método congelado. O código recusa se **qualquer** tentativa chegou ao fim.
- **Repetição:** o protocolo diz que não há repetição com o resultado em commit. O código recusa também com ele só no disco.

Um terceiro ponto depende de pessoa: o envio da marca ao remoto (achado 7). Não recomendo mudar o protocolo só por isso.

### Testes

Na cópia sem `dados/`, os quatro arquivos de teste ligados à mudança (`test_prova`, `test_tempo`, `test_medidas` e `test_base_real`): 227 passaram e 12 foram pulados. Não refiz a prova simulada em tamanho real, porque o caminho das medidas só mudou no arredondamento da `ordenacao`.

A prova não foi aberta, e nenhum dado real de 2025–2026 foi lido.

Programas em `/tmp/claude-0/s/303690888829/scratchpad/revisao9/`: `atq/testes/test_zz_r9.py` (casos E; saída em `ataques.log`), `real.sh` (casos F), `atq/testes/test_zz_sinal.py` e `sinal9.py` (sinais). Em `ataques.log` o E3 aparece como falha: é o meu roteiro, que ainda tentava a saída antiga depois de a correção já ter sido aceita.
