# Revisão independente do programa que abre a prova

Data: 29/12/2026. Alvo: `lab/prova.py` e o que ele chama, no commit `5b4b19a`.

**Veredito:** o programa ainda não deve abrir a prova. Não achei erro na conta: o ajuste não vê 2025–2026 e os números saem como registrado. Mas um defeito que só apareça depois da abertura não tem conserto previsto, e isso precisa ser decidido antes (achado 1).

**Contagem: 1 bloqueia, 7 importantes, 5 menores.**

- **Bloqueia**: resolver antes de abrir, porque depois não há como.
- **Importante**: não muda o número no caso normal, mas pode perder o resultado, medir outra coisa sem aviso ou levar a leitura errada. Recomendo corrigir antes, porque depois o código está congelado.
- **Menor**: caso improvável, burla deliberada ou lacuna de teste.

**A prova não foi aberta.** Não chamei `abrir_prova` nem `construir(incluir_prova=True)` na base real e não li arquivo anual de 2025–2026. Usei dado sintético, a base de desenvolvimento e uma prova simulada (seção 3). Os números que cito da prova são estruturais e já estavam em `relatorios/base.json`.

## 1. Achados

Os códigos A, B, C e D são os casos da seção 7.

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | **Bloqueia** | `lab/prova.py:241`; `lab/lacre.py:69-81` | **Defeito de código descoberto depois da abertura não tem saída.** O código corrigido é recusado porque o método mudou, e o registro novo é recusado porque são dois commits. Só restaria apagar arquivos ou contornar o lacre, já com a prova aberta e sem regra escrita | A7 | Escrever a regra antes de abrir, no protocolo e no próprio registro. Minha proposta está na seção 6. Se ela permitir correção, o programa precisa aceitar um segundo registro, em outro arquivo, que cite o primeiro |
| 2 | Importante | `lab/prova.py:254-260` | **O programa não confere os dados nem o ambiente que usa.** A abertura guarda o nome da captura, mas não o hash dos arquivos. Troquei os votos de 2025 no bruto entre duas tentativas, e a segunda leu os votos trocados sem avisar. Versão diferente do scikit-learn é anotada, mas não impede a abertura | A3, B12 | Antes de gravar a abertura, conferir o bruto com o manifesto (`coleta.comparar_com_manifesto`) e as versões com `requirements.txt`. Recusar se diferirem. Gravar o hash do manifesto na abertura |
| 3 | Importante | `lab/placar_das_regras.py:81` | **Falha durante a gravação tranca a prova sem resultado.** Disco cheio ou processo morto no meio da escrita deixa um `prova.json` cortado, e a repetição é recusada porque "a prova já foi aberta". Um `prova-aberta.json` cortado também impede repetir, com erro de leitura de JSON | A1, A2 | Gravar em arquivo temporário na mesma pasta e trocar o nome no fim (`os.replace`) |
| 4 | Importante | `lab/prova.py:228-247`; `lab/lacre.py:91` | **A marca de abertura some fácil.** Ela só é procurada no disco. Com ela em commit e fora do disco, o programa abre de novo e conta "1 tentativa". Trocar de ramo basta: abri outra vez com método e registro novos. `lacre.abrir_prova`, chamada direto com registro válido, entrega 2025 sem anotar nada | A5, A6, B10 | Procurar `prova-aberta.json` no histórico de todos os ramos, como já se faz com `prova.json`. Fazer commit e push da marca assim que ela for gravada. Anotar a abertura dentro de `lacre.abrir_prova` |
| 5 | Importante | `lab/prova.py:161-164` | **As medidas só são gravadas no fim, mas as previsões com o voto vão para o disco a cada horizonte.** Se H3 falhar, H1 e H2 já podem ser medidos por qualquer pessoa, e o relatório seguinte não conta que isso existia | A4 | Gravar as medidas de cada horizonte assim que saírem e o SHA-256 das previsões. Na repetição, exigir hash igual e registrar quais horizontes já existiam |
| 6 | Importante | `lab/lacre.py:69` | **A regra "um único commit" é furada por uma mescla.** O `git log` de um arquivo esconde o ramo que a mescla descartou. Com `merge -s ours`, um registro reescrito e um método trocado passam. Com `--full-history` aparecem os 3 commits | B9 | Usar `git log --all --full-history` |
| 7 | Importante | `lab/prova.py:114-134`, `157` | **A conferência com o desenvolvimento está certa, mas não basta e pode derrubar a prova.** (a) Conta blocos de linhas em todas as tabelas e não diz se mudou algo que regra ou modelo usa. (b) Um erro nela interrompe tudo depois de aberta. (c) No ensaio ela compara a tabela com ela mesma: o zero não prova nada | B13 | Escrever no registro o que se espera: diferença só em `proposicoes` e `autores_de_proposicao` (18 e 687 linhas, D-053) e zero nas outras. Comparar também as variáveis e as contagens de treino. Se a conferência falhar, anotar o erro e seguir |
| 8 | Importante | `relatorios/base.json`; `docs/base.md` | **Em 2025, 60,5% dos votos não têm orientação do partido; em 2019–2024 foram de 1,8% a 6,8% por ano.** Em 2026 são 11,8%. H3 será medido em situação que o desenvolvimento quase não teve, e a regra 6 desce para as regras fracas na maioria dos votos de 2025. O relatório da base não destaca isso | Campo `via_da_orientacao_por_ano_pct` | Declarar no registro, antes de abrir, que H3 será lido também por origem da orientação e por ano. Conferir, só pela estrutura, se o vazio é da fonte ou da base |
| 9 | Menor | `testes/test_prova.py` | **Nenhum teste acusa o veredito calculado contra a regra errada.** Trocar a referência por `regra-1` na linha 106 passa, porque na base sintética todos os vereditos coincidem. O código atual está certo | Mutação 16 | Teste com vereditos diferentes entre regras |
| 10 | Menor | `lab/lacre.py:82-88` | **Alteração escondida do Git passa.** `assume-unchanged` em `lab/`, `status.showUntrackedFiles=no` com arquivo novo em `lab/`, ou um `pandas.py` ignorado na raiz, que seria importado no lugar da biblioteca. É preciso querer burlar | B1, B2, B3 | Abrir em clone novo do commit congelado, só com `dados/` ligado. Usar `--untracked-files=all` |
| 11 | Menor | `lab/lacre.py:28` | **O protocolo pode mudar depois do congelamento sem que o programa acuse**, porque `docs/` está fora do método | B5 | Tirar `docs/protocolo.md` e `docs/ciclos/` das exceções |
| 12 | Menor | `lab/prova.py:221` | O ensaio só confere a data em `votacoes`. Votos de 2025 em `votos.parquet` passam, embora não entrem na medida | B11 | Conferir todas as tabelas |
| 13 | Menor | `lab/prova.py:142`, `258` | Arquivo antigo na pasta de previsões fica misturado com os novos. Nenhum teste acusa a falta de `definir_captura` (sem efeito na captura de referência) | D2; mutação 8 | Recusar pasta não vazia na primeira tentativa |

## 2. A prova mede o que o protocolo diz?

**Sim.**

| Item | Situação |
| --- | --- |
| Rodada | Treino 01/01/2019 a 31/12/2024; teste 01/01/2025 a 31/12/2026, pelo dia da sessão |
| Modelo por horizonte | `modelo-regras` em H1 e H2, `modelo-arvores` em H3, como na D-072 |
| Referência | A regra de menor log loss na própria prova, com a conta refeita sobre as previsões. A regra 8 entra em H3 |
| Mesmas linhas | A comparação recusa linhas, votos ou dias diferentes |
| Alvo e veredito | Só Sim e Não; veredito de `medidas.comparar`, sem arredondar |
| Parâmetros, semente, dia do meio | Os do ciclo 1, pelo mesmo código. O `modelo-regras` recebe só as regras 1 a 7 |

**Ensaio refeito em cópia limpa do commit `5b4b19a`**, na rodada 2:

| Comparação | Resultado |
| --- | --- |
| Previsões dos modelos contra as do ciclo 1, linha a linha | Diferença zero nos três horizontes (292.788, 292.851 e 292.851 linhas) |
| Medidas, ajuste e comparação contra `ciclo-1.json` | Iguais |
| Regras 1 a 8 contra `regras.json` (versão do commit `f5d770f`) | Iguais |
| Horizontes contra o `prova-ensaio.json` versionado | Iguais. O arquivo versionado saiu de código fora de commit (D-073) e precisa ser gerado de novo |

Em H3 a referência passa a ser a regra 8 (0,2870), e a redução do modelo no ensaio é de 15,8%.

## 3. O teste pode influenciar o ajuste?

**Não achei caminho.** Montei uma **prova simulada em tamanho real**: as votações de 2023–2024 do desenvolvimento, deslocadas 731 dias, viram "2025–2026" e se somam à base (3.137 votações, 569 de teste). Acrescentei partido, tipo e bancada inéditos, votações sem tipo, sem orientação e não elegíveis, e um deputado sem histórico.

| O que comparei: só desenvolvimento contra base com "futuro" | Resultado |
| --- | --- |
| Todas as variáveis das votações de 2019–2024, na versão incremental | Iguais nas 1.306.473 linhas de H1 e nas 1.306.568 de H2 e de H3 |
| Contagem dos grupos das oito regras em H3, nos grupos usados no teste | Diferença zero |
| Coeficientes e partição do `modelo-regras` (H2) | Iguais |

- **Partidos, categorias e bancadas:** as categorias são aprendidas só no treino, e a tabela de bancadas é fixa. A lista de partidos conhecidos cresce com 2025–2026, mas só serve para reconhecer bancada, e não havia bancada desconhecida em nenhum dos lados.
- **Limite:** a simulação usa tabelas já montadas. A diferença entre a construção que lê 2025–2026 e a padrão não foi medida por mim. A revisão 2 achou só as 18 proposições e as 687 linhas de autor; os modelos usam apenas o primeiro signatário. Se houver diferença, o treino muda junto e o programa só a relata.
- **Construção padrão refeita agora:** igual ao desenvolvimento gravado, com zero unidades diferentes. A conferência não acusa diferença falsa entre memória e disco.

## 4. Onde o programa pode falhar depois de aberto

Entre `prova-aberta.json` (linha 260) e `prova.json` (linha 263).

| Ponto | Tratado? | Exercitado? |
| --- | --- | --- |
| Construção com os arquivos de 2025–2026 | Já rodou em `make base`; de lá para cá o código da construção só ganhou a leitura dos mandatos | Não por mim |
| Conferência com o desenvolvimento levanta erro | **Não tratado** (achado 7) | Sim, erro provocado |
| Memória | Pico de 4,9 GB na simulação; a máquina tem 15 GB, sem swap | Sim |
| Tempo | 55 minutos nos três horizontes, com a máquina dividida. **Sem ponto de retomada**: se o processo morrer, recomeça do zero | Sim |
| Partido, bloco ou tipo de proposição inédito | Tratado: vale como ausente no modelo, e a regra desce | Sim |
| Bancada "desconhecida" | Tratado. A estrutura da prova mostra zero | Sim |
| Votação sem tipo ou sem proposição (há 1 na prova) | Tratado | Sim |
| Votação sem nenhuma orientação (há 1 na prova) | Tratado | Sim |
| Votação não elegível (há 2 na prova) | Tratado: sai do teste e do histórico | Sim |
| Deputado sem histórico ou sem partido | Tratado | Sim |
| Mandato presidencial | Tratado até 31/12/2026; a última votação é de 21/12/2026 | Sim |
| Grupo de regra que não apareceu no treino | Tratado: desce | Sim |
| Divisão por zero em taxa, coesão ou afinidade | Tratado | Sim |
| Recorte com um dia só | Tratado: sai sem intervalo | Sim |
| Teste inteiro com um dia só | Não tratado: para com erro. Não ocorre, são 133 dias | Sim |
| Virada de 31/12/2024 para 01/01/2025 | Tratado: a sessão que passa da meia-noite fica no treino, e H1 do dia 1º não a vê | Sim |
| Coluna ausente ou linha sem data pública | Para com erro. A estrutura da prova não mostra nenhuma | Só por leitura |
| Linha repetida de voto | Para com erro. A estrutura da prova mostra zero | Só por leitura |
| Previsões já existentes no disco | Sobrescreve; arquivo estranho fica (achado 13) | Sim |
| Gravação de `prova.json` ou de `prova-aberta.json` interrompida | **Não tratado** (achado 3) | Sim |

**A repetição pode ser abusada?** Repetir com o mesmo código e os mesmos dados dá o mesmo número, então ver a primeira tentativa não ajuda. O abuso possível é trocar o que o programa não confere, dados e ambiente (achado 2), ou apagar a marca (achado 4).

## 5. O ensaio é o mesmo caminho?

`executar` é a mesma função. O que muda:

| Diferença | Consequência |
| --- | --- |
| Rodada 2 em vez da rodada 3 | Menos treino. Coberto pela simulação |
| Tabelas do disco em vez de `abrir_prova` | A construção e a conferência do registro não são ensaiadas |
| As tabelas em uso e as gravadas são o mesmo objeto | A conferência dá zero por definição, e a memória é menor |
| Não há votação depois do teste nem partidos novos | Coberto pela simulação |
| Pasta de previsões, arquivo de saída e anotação da abertura | Só cobertos com dado sintético |

## 6. O que fazer se o programa falhar depois de aberto

Proposta para entrar no registro de abertura **antes** de abrir:

1. **Ninguém abre `dados/previsoes/.../prova/`.** A mensagem de erro vai para `docs/decisoes.md`.
2. **Falha de ambiente** (memória, processo morto, disco): repetir o mesmo comando, com o mesmo commit, os mesmos dados e as mesmas versões.
3. **Defeito de código que impede de terminar:** correção mínima, só do ponto que falhou, sem tocar em regra, variável, parâmetro ou medida. Antes de repetir:
   - o ensaio tem de sair idêntico ao anterior;
   - um caso sintético tem de reproduzir a falha e passar com a correção;
   - um revisor lê a diferença;
   - um segundo registro cita o primeiro, e os horizontes já calculados têm de sair idênticos.

   O resultado sai com a ressalva de que a prova foi aberta em duas etapas.
4. **Se a correção mudar o método, ou se alguém tiver visto medida ou previsão da prova:** o resultado é publicado como contaminado.
5. **Defeito achado depois de `prova.json` existir:** publica-se o resultado original e, ao lado, o corrigido, marcado como posterior. O original não é trocado.

## 7. O que tentei

**Não quebrou:**

- Abrir sem registro, com registro fora do Git, com commit de outro ramo, com método alterado em commit ou fora dele, ou com arquivo ignorado em `lab/`.
- Reabrir com `prova.json` no disco ou apagado depois de estar em commit.
- Ler 2025–2026 pelo modo `--ensaio`: ele não chama a construção nem precisa dos arquivos brutos.

**Quebrou, ou passou sem aviso:**

| Código | Caso | Resultado |
| --- | --- | --- |
| A1 | Disco cheio no meio de `prova.json`; repetir | Recusado, sem resultado |
| A2 | `prova-aberta.json` cortado | Erro de leitura de JSON |
| A3 | Votos de 2025 trocados no bruto entre tentativas | Segunda tentativa lê os trocados |
| A4 | Falha em H3 | 11 arquivos com voto no disco; a repetição não menciona |
| A5 | Apagar os dois arquivos sem commit; ou apagar a abertura já em commit, sem `prova.json` | Abre de novo |
| A6 | Outro ramo, com método e registro novos, sem `prova.json` | Abre de novo |
| A7 | Corrigir defeito depois de aberta | Recusado pelos dois caminhos |
| B1, B2, B3, B5 | Alterações escondidas; protocolo alterado | Aceitos |
| B9 | Registro e método trocados, história antiga em mescla `ours` | Aceito |
| B10 | `lacre.abrir_prova` direto, com registro válido | Entrega 2025 sem anotar |
| B11 | Ensaio com votos de 2025 em `votos.parquet` | Roda até o fim |
| B12 | Outra versão do scikit-learn | Abre |
| B13 | Erro na conferência | Para, com a abertura gasta |
| C1, D1, D2 | Um dia de teste; virada do ano com partido e bancada inéditos; previsões já no disco | Para com erro; certo; sobrescreve |

**Regras desligadas em cópia:** 30 mutações, **26 acusadas e 4 passaram.** Rodei seis arquivos de teste (`test_prova`, `test_ciclo`, `test_modelos`, `test_tempo`, `test_regras`, `test_rodada`), sem a base real.

- **Sem proteção:** o veredito contra a regra errada (achado 9) e a falta de `definir_captura` (achado 13).
- **Sem efeito hoje:** deixar a regra 8 entrar no `modelo-regras`, que não vai a H3, e pular a conferência das colunas, que as funções seguintes refazem em parte.
- **Acusadas, entre outras:** modelo trocado, referência errada, treino que invade o teste, desfecho invertido, dia do meio deslocado e cada conferência do lacre.

## 8. Como reproduzir

Os programas estão em `/tmp/claude-0/s/303690888829/scratchpad/revisao7/`, pasta temporária: `ensaio.py`; `pseudo.py` (prova simulada, com `variaveis` ou `prova`); `treino.py` (contagens e coeficientes); `padrao.py` (construção padrão contra o disco); `mut.py` (mutações); e `copia/testes/test_zz_ataques.py`, `test_zz_b.py` e `test_zz_c.py` (casos A a D).
