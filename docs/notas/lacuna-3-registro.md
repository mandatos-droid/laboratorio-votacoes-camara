# Lacuna 3: ingestão incremental e registro bitemporal

Data: 28/12/2026. Código: `lab/registro.py` e `lab/incremental.py`. Testes: `testes/test_registro.py` e `testes/test_incremental.py`.

## 1. Situação

- O registro funciona sobre a base real. O livro da primeira captura ocupa **1,10 MB**.
- Um dia com votação deve acrescentar cerca de **65 KB** ao registro. Um dia sem mudança, 0,6 KB.
- O modo estrito, hoje, não mostra **nada** antes de 28/12/2026 às 10:26:53 (Brasília). É o resultado correto.
- Nada foi gravado em `registro/` do repositório. A versão definitiva sai na integração.
- **O código das tabelas precisa estar estável antes da primeira gravação definitiva.** Mudança no código da base reinicia o histórico das unidades atingidas (seção 6).

## 2. Desenho

O registro guarda dois relógios. `publico_em` diz quando o fato ficou público. `visto_de` e `visto_ate` dizem entre quais capturas o sistema teve aquela versão.

| Arquivo em `registro/` | Conteúdo |
| --- | --- |
| `livro/<captura>.csv.gz` | Unidades novas, alteradas ou removidas: tabela, unidade, impressão digital, nº de linhas, situação |
| `livro/<captura>.json` | Ficha: instante, contagens, SHA-256 do livro e do código da base |
| `conteudo/<captura>/<tabela>.parquet` | Linhas das unidades novas ou alteradas, a partir da segunda captura |
| `conteudo/<captura>/prova/<tabela>.parquet` | O mesmo, para o período lacrado. O código só grava, nunca lê |

- **Impressão digital:** SHA-256 de um texto definido no início de `lab/registro.py`. Não depende da ordem de linhas ou colunas, nem do tipo de armazenamento. Um teste fixa o valor calculado à mão.
- **Versão que sai e volta igual** abre um período novo, porque no intervalo o sistema não a via.
- **Repetir uma captura** não grava nada. Uma gravação interrompida é refeita.
- **Modo estrito:** confere a impressão de cada unidade antes de aplicar o `visto_de`. Tabela que não está no livro é recusada.

### Diferenças em relação ao desenho pedido

| Mudança | Motivo |
| --- | --- |
| A unidade de `eventos_de_mandato` é deputado e instante, não só deputado | Com o deputado inteiro, cada evento novo faria todo o histórico dele contar como visto só agora. No modo estrito, ele sumiria do exercício |
| `UNIDADES` guarda uma tupla de colunas, não uma coluna | Consequência da linha anterior |
| Cada captura tem também uma ficha `.json` | Guarda o instante mesmo sem mudança, confere a integridade do livro e marca a gravação como concluída |
| O modo estrito também adia `registrado_em` | É essa coluna que libera os registros da própria votação em `lab/tempo.py` |
| `capturar` reúne coleta, manifesto e registro | A captura diária não pode depender de `python -m lab base`, que termina com erro na parada 1 ou quando um arquivo difere do manifesto |

## 3. Medidas

### Primeira captura, base real

| Medida | Valor |
| --- | --- |
| Unidades | 25.283 |
| Livro (`.csv.gz`) | 1.104.442 bytes |
| Ficha | 1.196 bytes |
| Montar as tabelas e registrar | 25 s, dos quais cerca de 5 s no registro |
| Aplicar o modo estrito ao desenvolvimento | 4 a 6 s |
| Memória máxima | 1,3 GB |

### Crescimento

Simulação com os 59 dias com votação de 2024: cada dia foi retirado da base e registrado como segunda captura.

| Situação | Acréscimo ao registro |
| --- | --- |
| Dia sem mudança | 0,6 KB |
| Dia com votação, mediana | 62 KB |
| Dia com votação, média | 65 KB |
| Dia com votação, máximo (2024) | 102 KB |
| Soma dos 59 dias | 3,8 MB |

- De 2019 a 2024 houve de 59 a 104 dias com votação por ano. Pela média, são de **4 a 7 MB por ano**.
- Cada captura também versiona um manifesto de cerca de 24 KB (4 KB comprimido).
- A simulação não inclui retificações da fonte nem as tabelas das outras lacunas.

### Coleta morna, com a fonte real

Uma segunda captura foi simulada em pasta de rascunho, no mesmo dia, com o nome 2026-12-29.

- Levou **122 s**, contra cerca de 4 minutos da coleta completa.
- Baixou 16 arquivos CSV (216 MB) e 649 históricos. Reaproveitou 42 CSV (659 MB) e 282 históricos.
- Com o mesmo código nos dois lados, o registro acusou **zero mudança** em 25.283 unidades.

### Estabilidade da fonte

| Observação de 28/12/2026 | Resultado |
| --- | --- |
| HEAD dos 58 CSV: tamanho igual ao do manifesto | 58 de 58 |
| 10 arquivos baixados duas vezes seguidas | Mesmo hash entre si e no manifesto |
| 16 CSV e 649 históricos baixados cerca de uma hora depois | Mesmo hash do manifesto |
| Horário de regeneração (`Last-Modified`) | 57 arquivos entre 03:30 e 12:31 UTC; `votacoesObjetos-2025.csv` às 21:19 UTC do dia anterior |

**O que um dia só não permite saber:**

- se a regeneração diária muda o conteúdo dos anos antigos;
- se há troca de conteúdo com o mesmo tamanho;
- com que frequência a fonte retifica um dado;
- se o horário de regeneração é sempre esse.

A partir da segunda captura, o manifesto traz `mudancas_na_fonte`, com a lista `mudou_com_mesmo_tamanho`. Na varredura completa, essa lista mede quanto a regra do tamanho deixa passar.

## 4. Coleta incremental

| Situação do arquivo | Ação |
| --- | --- |
| Sem o bruto da captura anterior na máquina (frio) | Baixa |
| Nenhuma das últimas 6 capturas foi completa (varredura) | Baixa tudo |
| Arquivo único, do ano corrente ou do anterior | Baixa |
| Ano mais antigo, com tamanho diferente ou sem resposta da fonte | Baixa |
| Ano mais antigo, com o mesmo tamanho | Reaproveita |
| Histórico de deputado da legislatura corrente ou posterior | Baixa |
| Histórico dos demais | Reaproveita; baixa a frio e na varredura |

Em contêiner novo toda captura é fria: baixa tudo. A economia só existe se `dados/bruto/` persistir entre capturas.

## 5. Captura diária: passo a passo

1. Clonar o repositório com o `registro/` atualizado e rodar `make ambiente`.
2. Rodar `python -m lab capturar` depois das 13h UTC (10h em Brasília). O horário vem de um dia só de observação.
3. O comando coleta, grava o manifesto e atualiza o registro. Se cair no meio, rodar de novo na mesma máquina.
4. Ler o resumo. Muitas unidades alteradas com `codigo_mudou` verdadeiro indicam mudança nossa, não da fonte.
5. Fazer commit só de `manifestos/captura-<data>.json` e `registro/`, e push. **Sem push, o dia se perde com o contêiner.**
6. Se o manifesto foi para o Git sem o livro e o bruto se perdeu, aquela captura não pode mais ser registrada. Por isso os dois vão no mesmo commit.

`python -m lab base` não faz parte da rotina. Ele sai com código 2 quando o bruto difere do manifesto e com código 3 na parada 1. Nenhum dos dois deve impedir uma captura.

## 6. Limitações

1. **Mudança no código da base conta como mudança do dado.** Aconteceu duas vezes hoje, com o mesmo bruto: 2.842 e depois 2.545 unidades mudaram só por causa do código. No modo estrito, elas passam a contar como vistas na captura seguinte. Não há vazamento, mas se perde histórico. A ficha avisa, e não corrige.
2. **A orientação da própria votação em H3 ignora o modo estrito.** `lab/tempo.py` a entrega sem olhar data nenhuma. Até haver ajuste, H3 não deve ser reportado em modo estrito.
3. **Uma captura por dia não alcança a véspera inteira.** Os arquivos são gerados de madrugada. Uma captura às 10h do dia D tende a trazer só o que houve até D-1. Na previsão H1 de D+1, os votos de D ficam de fora. Para cobri-los, seria preciso uma coleta noturna pela API.
4. **O modo estrito usa só a versão vigente.** Se uma unidade foi retificada, a versão antiga não aparece nos cortes anteriores à retificação. A unidade some até a versão nova ter sido vista.
5. **O conteúdo da primeira captura não é guardado.** Se a fonte retificar um dado dela, sabe-se que mudou, mas não o que era.
6. **`votacoes` não tem data pública.** O modo estrito não a altera, porque ela é a premissa da previsão.
7. **Votações de 2027 em diante caem no lado da prova.** O contrato define início para o lacre, mas não fim. Todo conteúdo novo vai para `conteudo/<captura>/prova/`, que o código não lê.
8. **Os votos de 2025–2026 que mudarem serão gravados em repositório público**, em parquet legível. É o desenho pedido, mas difere da regra atual de não deixar a prova em disco.

## 7. Edições de integração

| Arquivo | Edição |
| --- | --- |
| `lab/__main__.py` | Criar o comando `capturar`, que chama `incremental.capturar(captura, ids_de_deputados)`. O padrão da captura é a data de hoje em Brasília |
| `lab/__main__.py` | `captura_padrao()` deve devolver uma captura de referência fixa, 2026-12-28. Hoje devolve o manifesto mais recente: depois da segunda captura, `make base` tentaria refazer outra base |
| `Makefile` | Alvo `capturar: ambiente`, com `$(PY) -m lab capturar` |
| `lab/registro.py` | Declarar em `UNIDADES` cada tabela nova, e em `_CODIGO_DA_BASE` cada módulo novo que monte tabela. Um teste falha se faltar a unidade |
| `lab/contratos.py` | Nada é obrigatório. Decidir se o lacre termina em 31/12/2026 (limitação 7) |
| `lab/fontes.py` | Atualizar `ANO_FINAL` na virada do ano e `LEGISLATURAS` em 01/02/2027. A coleta já procura os arquivos de 2027 e avisa, mas as tabelas não os leem |
| `lab/tempo.py` | Bloquear H3 em modo estrito, ou aplicar a data à orientação da própria votação |
| `docs/` | Registrar as decisões e citar o modo estrito no protocolo, seção 4 |

**Ordem sugerida:** integrar as três lacunas, congelar o código das tabelas, rodar `python -m lab capturar --captura 2026-12-28` com o bruto que já está na máquina e só então iniciar a rotina diária.

## 8. Suposições

- **Suposição:** a fonte usa horário de Brasília sem fuso em todas as tabelas, como a base já assume.
- **Suposição:** 7 capturas entre varreduras completas é um intervalo razoável. O número veio do desenho e ainda não foi testado.
- **Suposição:** 2024 representa o tamanho dos dias de votação futuros.
- **Suposição:** quem saiu da Câmara antes da legislatura corrente raramente tem o histórico alterado. Se tiver, a mudança aparece na varredura.
- Se um manifesto não trouxer `capturado_em` em algum arquivo baixado, vale o fim do dia da captura em Brasília.
