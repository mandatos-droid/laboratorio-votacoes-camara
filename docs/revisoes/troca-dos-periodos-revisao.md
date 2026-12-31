# Revisão independente da troca dos períodos (Fase 3)

Data: 31/12/2026. Alvo: o commit `29b13d1` ("Fase 3: troca dos períodos"), comparado com o anterior, `2001b31`. Revisor independente, sem acesso à conclusão de quem construiu. Recebi o código, o protocolo 2.0 e as decisões. Trabalhei em clone limpo do commit, com `dados/` só para leitura. Não rodei `make base`, `make regras`, `make capturar` nem `python -m lab prova`. Montei capturas sintéticas de 2027 com dado envenenado, alternei o código antigo (`2b2e23f`, o da captura diária) e o novo sobre o mesmo livro de capturas, refiz a conta da primeira prova com o código do commit, comparei arquivos por hash e por valor e fiz 47 mutações no código. Os programas e as saídas estão em `revisao-troca/`, ao lado deste arquivo na pasta de trabalho da revisão; não entram no repositório.

**Veredito:** a troca pode servir de base para os ciclos do laboratório, com correções. Com a captura de referência (28/12/2026), nenhum dado de 2027 chega ao desenvolvimento; o achado 1 passa a bloquear no dia em que o desenvolvimento for montado de uma captura de 2027.

| Gravidade | Achados | Quais |
| --- | --- | --- |
| Bloqueia | 0 | |
| Importante | 3 | 1, 2, 3 |
| Menor | 9 | 4 a 12 |

- **Bloqueia**: leva dado de 2027 ao desenvolvimento, muda arquivo congelado ou faz a conferência dizer "igual" quando não é, no uso de hoje (captura de referência, comandos do `CLAUDE.md`).
- **Importante**: faz uma dessas três coisas por um comando que existe, mas fora do uso de hoje, ou desmente uma garantia escrita. Quem ler "bloqueia" como "pode acontecer por algum comando" deve contar os achados 1 e 3 como bloqueio.
- **Menor**: caso improvável, texto, ou lacuna de teste.

## Achados

### 1. Importante. Com captura de 2027, estado de 2027 entra em linha do desenvolvimento, e a trava não vê

**O que está errado.** `lacre.exigir_desenvolvimento` (`lab/lacre.py:67`) confere uma coisa só: a data de cada linha. A construção padrão não abre arquivo anual de 2027 nem a legislatura 58, e isso funciona. Mas vários arquivos são retrato do dia da captura, e os arquivos anuais até 2026 continuam mudando na fonte. Montado de uma captura de 2027, o desenvolvimento ganha, perde e altera linhas por causa do que aconteceu em 2027, e todas continuam com data anterior ao lacre. Nenhum comando recusa essa captura: `python -m lab base`, `regras` e `ciclo` aceitam `--captura` com qualquer data (`lab/__main__.py:203` e `210`). O que protege o laboratório hoje é a captura de referência ser de 28/12/2026. Isso não está em teste nem no protocolo 2.0, que diz na seção 7: "Nada de 2027 em diante entra em tabela, variável, regra ou modelo".

**Evidência.** `revisao-troca/test_rev_veneno.py`, sobre a base sintética dos testes. Montei o desenvolvimento na captura de 28/12/2026 e em uma de 10/03/2027 com os arquivos de 2027 e a legislatura 58. As duas saem iguais, salvo a data pública dos temas, que é a da captura. Depois apliquei 17 venenos, um de cada vez, e comparei. A trava passou em todos. Saída em `revisao-troca/veneno.txt`.

| O que mudou na captura de 2027 | Efeito no desenvolvimento |
| --- | --- |
| Deputado novo na lista de uma frente da legislatura 57 (`frentesDeputados.csv`) | Linha nova em `membros_de_frente`, com data pública de 28/03/2023 |
| Coautor novo em proposição de 2024 (`proposicoesAutores-2024.csv`) | Linha nova em `autores_de_proposicao`, com data pública de 10/01/2024 |
| Tipo de proposição de 2024 trocado na fonte | `proposicoes.tipo`, coluna de entrada, muda |
| Ementa de 2024 reescrita só com "NOVA EMENTA" | `proposicoes.ementa_inicial`, coluna de entrada, fica vazia |
| Tema novo em proposição de 2024 | Linha nova em `temas_de_proposicao`; a data pública é a da captura, e a visão não a entrega a votação anterior |
| Diário da frente com andamento de 15/01/2027 | Os 2 membros da frente saem do desenvolvimento |
| Pedido de coautoria de 2026 com andamento em 2027 | 1 coautor de proposição de 2024 sai |
| Órgão sem data de criação, com instalação refeita em 2027 | O órgão sai |
| Sessão de 17/12/2026 com fim regravado em 2027 | A presença sai |
| Registro prévio de votação de 2026 regravado com data de 2027 | O registro sai |
| Votação datada de 2027 dentro de `votacoes-2026.csv`, com sigla de partido nova | `orientacoes.tipo_bancada` de uma votação de 2024 passa de "desconhecida" a "partido", e `orientacao_por_partido` ganha uma linha de 2024 |
| A mesma, com votos idênticos aos de uma votação de 17/12/2026 | A votação de 2026 vira "votos repetidos" e deixa de ser elegível |
| Objeto de votação de 2026 cuja proposição só está em `proposicoes-2027.csv` | Linha nova em `objetos_possiveis` da votação de 2026 |

Sem efeito: evento de mandato de 2027 ou da legislatura 58, com qualquer data; frente e arquivo de membros de órgão da legislatura 58. Mudança nos membros de órgão da 57 só altera coluna de auditoria.

Os três últimos venenos da tabela são defeito de ordem no código, e não retrato da fonte:

- `lab/canonico.py:528` monta a lista de partidos conhecidos, e a linha 309 marca os votos repetidos, antes de a linha 541 tirar as linhas de fora dos lados pedidos. O teste `test_linha_de_2027_dentro_de_arquivo_de_2026_nao_entra_no_desenvolvimento` usa siglas que já existem e votos diferentes, e por isso não pega.
- `lab/objetos.py:452-460`: objeto fora do cadastro lido conta como conhecido no encerramento da votação. A regra foi escrita para proposição anterior a 2019. Para proposição de 2027 o efeito é o contrário do desejado, e ele só existe porque o arquivo de 2027 não é aberto.

Medi nos arquivos reais de 2019 a 2026 (`revisao-troca/anos_cruzados.py`): nenhuma votação está em arquivo de outro ano, e nenhum dos 238 mil objetos de votação do Plenário tem a proposição só em cadastro de ano posterior. Esses dois caminhos nunca aconteceram. Os de retrato acontecem: no livro da captura diária, entre 29 e 30/12/2026, mudaram um bloco de 89 proposições de 2019 e os objetos possíveis de três votações de dezembro de 2026. Os arquivos de proposições de anos passados trazem linhas com apresentação em ano posterior (o de 2024 tem 86 de 2025 e 32 de 2026).

**O que não acontece.** As tabelas de desenvolvimento gravadas em `dados/canonico/2026-12-28` não têm nenhuma data de 2027 em diante, em nenhuma coluna, e só trazem as legislaturas 56 e 57. Conferi com programa próprio.

**Risco.** Um ciclo rodado com `--captura` de 2027, ou uma troca da captura de referência, mede variável sobre linhas que já sabem o que houve em 2027. Nos casos sintéticos, o que o método de hoje lê (`LIDO_PELO_METODO`) só mudou pelos caminhos que nunca aconteceram. Variável nova sobre autoria, frente, tipo ou ementa seria atingida pelos que acontecem. As tabelas que a captura diária monta a partir de janeiro já saem assim; o laboratório não as lê.

**Correção sugerida.** (a) `placar_das_regras.tabelas_de_desenvolvimento` e os comandos `regras` e `ciclo` recusam captura com data igual ou posterior a `LACRE_INICIO`; a frase "o desenvolvimento do laboratório é o da captura de 28/12/2026" entra na seção 7 do protocolo 2.0. (b) Em `construir_votacoes_e_votos`, tirar as linhas de lado não pedido logo depois da leitura, antes de qualquer conta. (c) Em `objetos_datados`, objeto fora do cadastro lido e com ano igual ou posterior ao do lacre fica fora. (d) Levar os venenos da tabela para `testes/test_virada_de_ano.py`: os de código têm de dar desenvolvimento igual; os de retrato, recusa.

### 2. Importante. O teste de alarme não cobre o livro de capturas nem `incluir_posterior`

**O que está errado.** A D-089 diz que o que impede o laboratório de ler o conteúdo de 2027 em `registro/conteudo` é "regra escrita e teste de alarme". O teste que existe (`testes/test_base_real.py:194`) proíbe oito nomes fora dos módulos da base. Nenhum deles tem a ver com o livro. `incluir_posterior` também não está na lista: quando o lado posterior era 2027 isso não importava; hoje ele é 2028 em diante, que o protocolo 2.0 também lacra ("2027 em diante").

**Evidência.** Pus em `lab/` um módulo de fora da base (`revisao-troca/espiao.py`) com quatro leituras: `pd.read_parquet` de `registro/conteudo/<captura>/posterior/votos.parquet`; `registro.recuperar_versao("votos", ...)`; `canonico.construir(pasta, incluir_posterior=True)`; e `canonico.construir_eventos_de_mandato(caminho, **{"incluir_" + "prova": True})`. Rodei `pytest testes/test_base_real.py -k so_os_modulos`: `1 passed`. Procurei nos testes outro alarme sobre `registro`: não há.

**Risco.** O conteúdo de 2027 fica em repositório público, em formato pronto para leitura, e um módulo de regra, variável ou modelo que o leia passa em todos os testes. A última das quatro leituras é burla deliberada; as três primeiras são o caminho natural de quem quiser "só olhar".

**Correção sugerida.** Acrescentar à lista do teste `incluir_posterior`, `recuperar_versao`, `ler_livro`, `modo_estrito`, `construir_eventos_de_mandato` e `legislaturas_de_leitura`. Acusar texto com `conteudo` ou `registro` como parte de caminho. Permitir `read_parquet` só nas funções que hoje carregam tabela, previsão e variável. Corrigir a frase da D-089 enquanto o teste não existir.

### 3. Importante. `make ciclo` regrava `relatorios/ciclo-1.json`, que é arquivo congelado

**O que está errado.** O alvo `ciclo` do `Makefile` (linhas 34-35) roda `python -m lab ciclo 1`. `ciclo.conferir_registro` aceita, porque o registro do ciclo 1 está versionado, e `ciclo.gravar` escreve em `relatorios/ciclo-1.json` sem olhar se o arquivo existe. Com as três rodadas, o conteúdo novo seria outro. O `CLAUDE.md` põe esse arquivo na lista do que não pode mudar e avisa "não rode `make ciclo` de novo", mas o programa não recusa. Os outros três arquivos que os comandos regravam foram para `experimento-1/`; este ficou.

**Evidência.** Em cópia própria do repositório, troquei a conta por um boneco e chamei o comando (`revisao-troca/simula_make_ciclo.py`). Saída: `ciclo 1: sem ganho; medidas em relatorios/ciclo-1.json`. O SHA-256 do arquivo passou de `d0efc0ad…` para `3124fe4b…`, e `git status` mostrou ` M relatorios/ciclo-1.json`. Não rodei o ciclo de verdade.

**Risco.** A Fase 3 vai rodar ciclos, e `make ciclo` é o comando com esse nome. Quem o rodar espera o ciclo inteiro e fica com o arquivo do primeiro experimento trocado na árvore de trabalho. Há alarme depois do fato: `test_os_arquivos_do_primeiro_experimento_estao_congelados` falha, e o Git mostra a diferença. `make relatorio` leria o arquivo trocado.

**Correção sugerida.** `ciclo.gravar` recusa quando o destino existe no disco ou no histórico do Git, como `prova.abrir` faz. Ou o arquivo vai para `relatorios/experimento-1/` e o alvo do `Makefile` deixa de apontar para o ciclo 1.

### 4. Menor. A conferência publicada saiu de código fora de commit

**O que está errado.** `relatorios/prova-conferencia.json` anota `commit: 2001b31` e 16 arquivos de `lab/` em `alteracoes_fora_do_commit`. É a regra 4 do projeto ("todo número publicado sai de código versionado") em aberto. A D-089 declara o limite e promete refazer. Além disso, pelos horários dos arquivos, as tabelas de `dados/canonico/2026-12-28/desenvolvimento` foram regravadas (13h45 UTC) depois de a conferência terminar (13h08 UTC) e depois de `make regras` (13h38 UTC).

**Evidência e o que conferi.** Refiz a conta com o código do commit `29b13d1`, em clone sem alteração, sobre as tabelas que estão hoje no disco (`revisao-troca/refazer_prova.py`, 3.973 segundos; chama `prova.executar` e grava só na pasta da revisão). Comparei com programa próprio (`comparar_refeita.py`): 0 de 14.350 valores diferem de `relatorios/prova.json` (14.346 em `horizontes`, 3 vereditos e o `ln2`). Os 20 arquivos de previsão, 6.189.825 linhas, são iguais aos de `dados/previsoes/2026-12-28/prova`, valor a valor e na mesma ordem. O SHA-256 anotado na conferência é o de `relatorios/prova.json` (`9c0471fc…`), o mesmo da D-083. A contagem do commit, 14.349, não inclui o `ln2`.

**Correção sugerida.** Rodar `python -m lab prova --conferir` no commit e versionar o resultado, como a D-089 já prevê. Durante esta revisão o branch ganhou o commit `105f31a`, que diz fazer isso. Não o revisei; só li o arquivo dele: anota o commit `29b13d1`, nenhuma alteração fora de commit e 0 de 14.349 valores diferentes, o mesmo que achei.

### 5. Menor. Trocar de código no livro de capturas muda 42 unidades, e alternar muda de novo a cada vez

**O que está errado.** O texto de `lab/registro.py:36-37` diz que a troca dos lados "não faz nenhuma unidade antiga parecer nova, alterada ou removida". Não é o que acontece. O desenvolvimento novo é o da construção que lê 2019–2026; o do código antigo é o da que lê 2019–2024, e a parte anterior a 2025 das duas difere (D-053).

**Evidência.** `revisao-troca/livro_x_novo.py`: as tabelas gravadas pelo código novo, contra o livro versionado em `registro/`, dão 36 unidades alteradas e 6 removidas (35 e 3 de `autores_de_proposicao`, 1 e 3 de `proposicoes`), todas no período sem sufixo. Contra o livro do branch `capturas` em 30/12, 52 e 10, porque a fonte também mudou. O teste `test_o_livro_de_capturas_reconhece_a_base_com_os_lados_novos` fixa esses números, mas a D-089 não os cita. Na base sintética (`test_rev_livro.py`, saídas em `alternancia-*.txt`), com o antigo e o novo alternados sobre os mesmos dados, as duas unidades que diferem aparecem como "alterada" em toda captura que troca de código.

**Risco.** No modo estrito, o `visto_de` desses blocos passa a ser o dia da troca. Adia, não adianta. O livro atribui à fonte uma mudança que é do código; só o campo `codigo_mudou` da ficha avisa. Enquanto a última captura do livro for do código antigo, o `modo_estrito` do código novo recusa as tabelas ("1 unidade(s) não conferem com o livro", no caso sintético): o erro é claro, mas o modo estrito fica sem uso até o código novo registrar uma captura.

**Correção sugerida.** Corrigir a frase do módulo e registrar o número na D-089. Trocar o código do branch `capturas` uma vez só, antes de fevereiro, e não alternar.

### 6. Menor. Sem `relatorios/prova.json`, `prova.abrir` grava a marca de abertura antes de `abrir_prova` recusar

**O que está errado.** A recusa de `lacre.abrir_prova` vem na linha 565 de `lab/prova.py`, depois de `_anotar_abertura` (linha 562). O que impede isso no repositório real é a primeira conferência de `_abrir` (linha 545): o resultado existe.

**Evidência.** No repositório real, em cópia: `prova.abrir("2026-12-28", ".")` responde "a prova já foi aberta" e `git status` fica limpo, também com `relatorios/prova.json` apagado do disco. No repositório temporário dos testes, com registro válido e sem resultado, a mesma chamada termina em `ProvaLacrada`, e ficam dois commits, "Abre a prova lacrada: tentativa 1" e "a tentativa 1 falhou", com `relatorios/prova-aberta.json` gravado. `test_abrir_continua_recusando` não olha a marca nesse caso.

**Risco.** Só existe se o resultado sumir do disco e do histórico. Aí a marca de abertura, que é arquivo congelado, ganharia uma tentativa.

**Correção sugerida.** `prova.abrir` recusa na primeira linha, sem condição, enquanto não houver programa da segunda prova.

### 7. Menor. O que a conferência não compara

- **Previsões.** `comparar_com_a_prova` olha `horizontes`, `vereditos` e `ln2`. Não olha `previsoes`. Os 20 SHA-256 de previsão de `prova-conferencia.json` são todos diferentes dos de `prova.json`. A causa é o tipo da coluna `dia` nos metadados do arquivo (segundos na prova, que montou as tabelas em memória; milissegundos na conferência, que as leu do disco). Os valores são iguais: conferi os 20 arquivos (`comparar_previsoes.py`). Quem comparar os hashes vai achar que a conta mudou. O teste compara previsões valor a valor só na base sintética.
- **Forma.** Dão "iguais" (testei): lista contra objeto com chaves "0", "1"; chave `a/b` contra chave `a~1b`; veredito de horizonte que não está em `horizontes`. Nenhum dos três casos existe em `prova.json`.
- `conferencia_do_desenvolvimento`, `versoes` e `abertura` ficam de fora. Faz sentido, mas o arquivo não diz.

**Correção sugerida.** Comparar as previsões por valor dentro de `conferir` e gravar o resultado. Trocar o caminho em texto por tupla com o tipo de cada nível.

### 8. Menor. `docs/relatorio.md` aponta para arquivos que hoje são outros

O relatório, que não muda, diz que os números do desenvolvimento vêm de `relatorios/regras.json`, `relatorios/prova-ensaio.json` e `base.json` (linhas 128, 234, 362 e 365). O programa agora lê `relatorios/experimento-1/`. `relatorios/regras.json` e `relatorios/base.json` foram regravados com outro recorte: o segundo mede 3.168 votações de desenvolvimento, e o do experimento media 2.562. Só `docs/base.md` e o `CLAUDE.md` contam da pasta nova; o README não.

Conferi: `relatorio_da_prova.gravar`, em pasta à parte, devolve `relatorio.md` e os quatro gráficos byte a byte iguais aos versionados.

**Correção sugerida.** Uma linha no README e um `LEIA-ME` em `relatorios/` dizendo que os arquivos citados pelo relatório estão em `experimento-1/`.

### 9. Menor. Textos

- `README.md:73` e `docs/base.md:13` e `73`: "0,72%". O valor é 23 em 3.172, ou 0,7251%, que arredonda para 0,73%. O programa arredonda duas vezes: `base.json` guarda 0,725 e o texto formata com duas casas.
- `README.md:85`: "De 2023 em diante, cerca de 80% dependem de federação ou de bloco". Vale para 2023 (78%) e 2024 (73%). Em 2025 são 32% e em 2026, 67% (`relatorios/base.json`). A frase é anterior à troca, mas o gráfico ao lado agora é todo de desenvolvimento.
- `CLAUDE.md:18`: "só `lab.lacre` passa `incluir_prova=True`". `lab/__main__.py` passa em três chamadas (linhas 107, 138 e 140) e `lab/incremental.py` em uma (409), todas para coleta e medida estrutural.
- O código lacra 2027 e trata 2028 em diante como dado novo (`contratos.LACRE_FIM`); o protocolo 2.0 lacra "2027 em diante". Sem efeito se a segunda prova abrir em 2027.
- `lab/contrato_dos_modelos.py:20`: "A rodada da prova só existe em `lab/prova.py`". Hoje ela é a rodada 3 de `previsao.RODADAS`.
- `docs/base.md:80` repete "210 números" da numeração do painel de 2019–2024. É texto fixo em `lab/relatorio.py:101`, não sai de `base.json` e não foi refeito para 2025–2026.

### 10. Menor. Lacunas de teste

Das 47 mutações, 41 foram acusadas. As seis que sobreviveram:

| Mutação | Leitura |
| --- | --- |
| `registro._sufixo_do_periodo` com `side="left"` | Lacuna: falta linha datada do primeiro instante de um período |
| `prova._folhas` sem contar lista e objeto vazios | Lacuna. `prova.json` não tem valor vazio |
| `comparar_com_a_prova` só com os horizontes da conta refeita | Lacuna: falta horizonte que só a prova publicada tem |
| `canonico.construir` sem as siglas do histórico de mandato nos partidos conhecidos | Lacuna: nenhum teste depende de sigla que só o histórico traz |
| `relatorio_da_prova` lendo `relatorios/regras.json` em vez do de `experimento-1/` | Equivalente hoje: as rodadas 1 e 2 são iguais nos dois. Deixa de ser se `make regras` mudar |
| `construir_eventos_de_mandato` sem o corte pela legislatura | Equivalente: o corte pela data e `_de_legislatura_nova_com_data_antiga` tiram as mesmas linhas |

Fora das mutações: o teste da linha de 2027 em arquivo de 2026 não cobre sigla nova nem votos repetidos (achado 1); `test_todo_carregador_do_desenvolvimento_tem_a_trava` não cobre `exploracao.partidos_da_base`, que lê os arquivos sem `exigir_desenvolvimento` e tem recusa própria só para votos; `qualidade.comportamento` não tem recusa nenhuma e depende de quem chama.

A fixture `_a_leitura_de_entao` de `testes/test_prova.py` não esconde defeito que eu tenha achado. Ela põe `conferir_marca` e `canonico.construir` no lugar de `abrir_prova`, e os testes da marca, da correção e dos sinais seguem exercitando o código de verdade. `test_abrir_continua_recusando` usa a função real. O limite é outro: `test_a_conferencia_repete_a_prova_sem_abrir_nada` compara a conferência com uma prova feita pelo mesmo código, na mesma execução. Só a conferência sobre a base real diz se o código novo repete a prova de 30/12.

### 11. Menor. Leitura estrutural de 2027 sem a anotação que o protocolo pede

O protocolo 2.0 (seções 2 e 6) manda anotar qualquer leitura estrutural de 2027 antes de fazê-la. `python -m lab base` em captura de 2027 mede o lado da prova (`qualidade.estrutural`) e publica em `relatorios/base.json` e `docs/base.md` contagens, reconciliação, tipos de proposição e origem da orientação por ano. A ficha de cada captura diária publica quantas votações novas entraram. Nada no código pede ou confere a anotação. Com a captura de referência o lado da prova está vazio. Sugestão: `base` recusa medir o lado da prova sem uma linha correspondente na seção 2 do protocolo, ou a seção 2 já anota a leitura diária da contagem.

### 12. Menor. Proposição apresentada em 2026 e guardada no arquivo de 2027 não entra em lado nenhum

Na base sintética, uma proposição com apresentação em 30/12/2026 dentro de `proposicoes-2027.csv` não aparece no desenvolvimento (o arquivo não é aberto) nem na prova (a data é de 2026, e `separar` a põe no lado que se descarta). O livro nunca a vê. Vale para o código antigo e para o novo. O caso é comum na fonte: o arquivo de 2026 traz 382 proposições apresentadas em 2025. Não afeta o desenvolvimento. Pela leitura do código, afeta a segunda prova: votação de 2027 sobre uma dessas proposições fica sem a linha dela nas tabelas de `tabelas_para_auditoria_estrutural` e no modo estrito. Não testei esse efeito. É assunto para o programa da segunda prova.

## O que tentei e não quebrou

- **Arquivos congelados.** `relatorios/prova.json`, `prova-aberta.json`, `ciclo-1.json`, `docs/relatorio.md`, `docs/abertura-da-prova.md`, `docs/protocolo.md` e os gráficos `docs/relatorio-*.png` têm o mesmo hash nos dois commits. `relatorios/experimento-1/{base,regras,prova-ensaio}.json` são os mesmos blobs de `relatorios/` em `2001b31`.
- **Recusa da abertura.** `lab/prova.py` não tem mais nenhuma chamada com `incluir_prova=True`. `relatorios/prova.json` só é gravado por `_abrir`, depois da recusa pelo resultado que já existe.
- **A conferência refaz a conta.** `executar` mede as regras, monta as variáveis com `variaveis.construir` e ajusta o modelo; não lê previsão nem variável gravada. Números no achado 4.
- **Regras.** Em `relatorios/regras.json`, os 25.016 valores das rodadas 1 e 2 são os de `experimento-1/regras.json`. O que há a mais são 48 valores por rodada, todos em `H3/.../divergencia/ordenacao`. Na rodada 3, os blocos `regras` dos três horizontes (11.918 valores), `votacoes_de_teste`, treino, teste e a melhor regra são os de `relatorios/prova.json`.
- **Base.** `relatorios/base.json` tem as contagens de linhas das tabelas do disco e os hashes do manifesto. Os três gráficos de `docs/base-*.png` vão até 2026 e dizem "período de desenvolvimento". Os números do README que conferi saem de `base.json`, salvo os do achado 9.
- **Mandato e legislatura 58.** Evento de 2027 na legislatura 57, registro "no início da legislatura" da 58 com data de 2023, deputado que só assume em 2027, frente e membros de órgão da 58: nada disso altera o desenvolvimento.
- **Livro de capturas.** O código novo lê o livro de `registro/` e o do branch `capturas` (três capturas). `recuperar_versao` devolve o conteúdo que o código antigo gravou, na raiz e em `posterior/`. Na primeira captura com 2027, o antigo e o novo dão os mesmos nomes de unidade (`@posterior`) e as mesmas impressões; nada some nem duplica. O `modo_estrito` do código novo aceita o livro quando a última captura é do código novo; quando é do antigo, recusa (achado 5). Limite entre lados que não seja limite de período é acusado por `test_todo_limite_de_lado_e_limite_de_periodo`.
- **Variáveis e rodadas.** As três rodadas têm as datas do protocolo 2.0, com as duas pontas. As variáveis gravadas cobrem as 3.152 votações elegíveis de 2019 a 2026, nenhuma a mais. Nenhum código lê a chave `vencem_nas_duas_rodadas` de `ciclo-1.json`.
- **Testes.** Os 961 testes passam, rodados arquivo por arquivo em cópia do commit.

## O que não revisei

- Os commits seguintes do branch (`73fb57a` a `105f31a`: contrato e programa do laboratório, e a conferência refeita). Só olhei neles duas coisas: o arquivo da conferência (achado 4) e que o alvo `make ciclo` e `ciclo.gravar` continuam como no achado 3.
- `make base`, `make regras`, `make capturar` e `python -m lab prova --conferir` como comandos: não os rodei. Da conferência, rodei a função que faz a conta.
- Se as variáveis gravadas em `dados/variaveis` são, valor a valor, as que o código de hoje monta. Só conferi a cobertura. Elas são de antes da última gravação das tabelas.
- A captura diária de verdade no branch `capturas`, a tarefa agendada e a coleta pela rede. O código antigo só foi exercitado na base sintética.
- Dado real de 2027: não existe. Tudo o que digo sobre 2027 vem de caso sintético.
- A lógica de regras, variáveis, modelos e medidas, que a mudança não tocou.
- O texto do protocolo 2.0 e das decisões, além de conferir o que o código diz cumprir.
- A suíte em uma execução só, e os gráficos além de olhar os três da base.
