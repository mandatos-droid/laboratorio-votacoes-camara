# Laboratório de votações da Câmara

Antes de qualquer trabalho, leia nesta ordem:

1. [docs/regras.md](docs/regras.md) — como o projeto trabalha. Vale para toda sessão e todo agente.
2. [docs/protocolo.md](docs/protocolo.md) — o primeiro experimento: o que é previsto, horizontes, períodos, medidas e critério de sucesso. Não muda mais.
   [docs/protocolo-2.md](docs/protocolo-2.md) — o laboratório e a segunda prova (Fase 3 em diante).
3. [docs/decisoes.md](docs/decisoes.md) — registro numerado das decisões.

## Onde o projeto está

Os períodos mudaram de papel (D-086 e D-087). O **desenvolvimento** é 2019–2026, em três rodadas: a 3 treina em 2019–2024 e testa em 2025–2026, que era a primeira prova. A **segunda prova lacrada** é 2027, com a legislatura 58; 2028 em diante é o lado "posterior". A segunda prova ainda não tem programa de abertura: `prova.abrir` e `lacre.abrir_prova` recusam sempre, e o programa será construído e revisto antes de julho de 2027 (`docs/protocolo-2.md`, seção 6). As medidas do primeiro experimento estão congeladas em `relatorios/experimento-1/` (`base.json`, `regras.json` e `prova-ensaio.json` como eram), `relatorios/prova.json`, `relatorios/prova-aberta.json` e `relatorios/ciclo-1.json`, e `docs/relatorio.md` sai só delas. `make base` e `make regras` regravam os arquivos soltos em `relatorios/`.

**Laboratório (Fase 3).** O protocolo vigente é o 2.5 (`docs/protocolo-2.md`); as versões 2.1 a 2.5 foram adotadas pelo coordenador com o responsável ausente e esperam a confirmação dele (D-091, D-093, D-096, D-098, D-101). O desenvolvimento do laboratório é o da captura de 28/12/2026: os programas recusam captura de 2027 em diante. Cada ciclo é um arquivo em `ciclos/`, posto em commit antes de rodar, que nunca muda, e se mede uma vez, em clone limpo (`ciclos/LEIAME.md`); o livro `relatorios/execucoes.jsonl` só cresce. Não rode de novo um ciclo já medido. Estado dos ciclos, todos em `relatorios/ciclo-<n>.json` e revistos em `docs/revisoes/`: ciclo 2 (H3 sem orientação do partido), sem ganho (D-094); ciclo 3 (H1 e H2 por tipo), hipótese refutada e ganho de laboratório das árvores rasas em H2, que se sustenta com ressalvas (D-095, D-097); ciclo 4 (participação), ganho de laboratório das árvores em H2 e H3, com ressalvas (D-099, D-100); ciclo 5 (placar), sem ganho (D-103, com três frases corrigidas pela D-104). Ganho de laboratório não é resultado e não mudou campeão nenhum: os campeões do voto continuam sendo os métodos da primeira prova, e não há campeão de participação nem de placar. Ficam para o responsável: uma regra mais dura para H2 no voto, duas regras novas de participação, o que vai à segunda prova, a troca do código da captura diária no branch `capturas` e o desenho da coleta ao vivo (`docs/notas/coleta-ao-vivo.md`). Nenhum parâmetro de árvore é mais ajustado olhando as três rodadas.

Etapa de base concluída em 28/12/2026 (`docs/revisoes/`): três lacunas das Fases 0 e 1, segunda fonte de votos, quatro revisões independentes corrigidas, virada de ano preparada e reprodução do zero em máquina limpa (`docs/revisoes/base-reproducao.md`). Os dados brutos da captura de referência estão na release `captura-2026-12-28` (164 anexos, conferidos com o manifesto). Uma tarefa agendada faz a captura diária no branch `capturas`. Pendências abertas estão em D-054 e em `docs/notas/`. A primeira prova lacrada foi aberta uma única vez em 30/12/2026 (D-083): H1 e H2 não vencem as regras, H3 vence com relevância; o resultado é `relatorios/prova.json` e não se refaz. O relatório do experimento é `docs/relatorio.md`, gerado por `make relatorio`, revisto em `docs/revisoes/prova-resultado-revisao.md` e divulgado pelo README e pelo pull request 2 (D-086). Etapa atual: Fase 3, com o protocolo 2.0 aprovado (D-087). A primeira tarefa dela, a troca dos períodos no código, está feita. A primeira prova foi preparada com o ciclo 1 (decisão D-072, depois do Portão 2). O ciclo 1 está em `docs/ciclos/ciclo-1.md` e `relatorios/ciclo-1.json`, revisto em `docs/revisoes/ciclo-1-revisao.md`; não rode `make ciclo` de novo: as regras mudaram depois dele, e o programa recusa ciclo já medido. `make regras` mede as oito regras nas três rodadas do desenvolvimento e grava `relatorios/regras.json`; os grupos de cada regra estão nas seções 6.1, 6.2 e 6.4 do protocolo. Não rode `make prova` de novo: o programa recusa, e o registro `docs/abertura-da-prova.md` não se edita. O programa da prova foi revisto duas vezes (`docs/revisoes/prova-revisao.md` e `prova-revisao-2.md`) e corrigido (D-074 a D-079). A regra de falha depois da abertura, aprovada pelo responsável, é a seção 8.1 do protocolo. O programa da primeira prova (`prova.abrir_como_na_primeira`, que nenhum comando chama) fazia sozinho um commit com `relatorios/prova-aberta.json` antes de ler o período lacrado e outro com o resultado ao terminar. Este arquivo, o protocolo, `docs/ciclos/`, os testes e o `Makefile` contam como método: não mudam entre o commit congelado e a abertura. Nenhuma variável, parâmetro ou candidato muda depois de medido: isso é outro ciclo.

## O que não pode acontecer

- Ler as votações de 2027 em diante, ou o que veio com a legislatura 58, para regra, variável, modelo, medida de comportamento ou exploração: são a segunda prova lacrada (protocolo 2.0, seção 7). `canonico.construir` e `canonico.ler_anual` não o leem por padrão. Quem passa `incluir_prova=True` é só coleta e medida estrutural: `lab/lacre.py` (auditoria estrutural), `lab/__main__.py` (comando `base`), `lab/incremental.py` (captura diária) e as funções de coleta de `lab/segunda_fonte.py`. Os comandos do laboratório e os carregadores recusam captura de 2027 em diante (`lacre.exigir_captura_de_desenvolvimento`); a captura diária continua. Quem carrega as tabelas de desenvolvimento passa por `lacre.exigir_desenvolvimento`, que recusa linha de 2027 em diante.
- Mudar um arquivo do primeiro experimento: `relatorios/experimento-1/`, `relatorios/prova.json`, `relatorios/prova-aberta.json`, `relatorios/ciclo-1.json` e `docs/relatorio.md`.
- Mudar `registro.PERIODOS`. Os nomes são os que as primeiras capturas gravaram: no livro, `@prova` é 2025–2026 e `@posterior` é 2027. Prova nova pede período novo no fim da lista.
- Ler `registro/conteudo` em regra, variável ou modelo: a captura diária guarda ali o conteúdo de 2027.
- Calcular variável, regra ou modelo a partir das tabelas inteiras. O acesso é por `lab.tempo.Base.visao(id_votacao, horizonte)`.
- Usar `resultados.descricao` ou `classe_pela_descricao` para prever a própria votação.
- Commit de material de contexto (`contexto/`) ou de dados (`dados/`). O repositório é público.
- Publicar número que não saia de código versionado.

## Comandos

```bash
make base
```

```bash
make testes
```

```bash
make capturar
```

```bash
.venv/bin/python -m lab prova --conferir
```

```bash
make laboratorio CICLO=<n>
```

```bash
.venv/bin/python -m lab laboratorio --campeao
```

```bash
make painel
```

```bash
make participacao
```

`make participacao` mede as regras P1 a P5, do alvo de participação, e grava `relatorios/regras-de-participacao.json`; vem antes de um ciclo com esse alvo. `python -m lab prova --conferir` refaz a primeira prova como rodada 3 sobre o desenvolvimento gravado, sem abrir nada, e diz em `relatorios/prova-conferencia.json` se cada valor é o de `relatorios/prova.json` (cerca de 45 minutos). Ele compara medidas, vereditos e `ln2`, e não as previsões: os hashes delas diferem só pelo tipo da coluna `dia`, e os valores foram conferidos pela revisão (`docs/revisoes/troca-dos-periodos-revisao.md`, achado 7). `make laboratorio CICLO=<n>` roda o ciclo registrado em `ciclos/ciclo-<n>.toml`, em clone limpo (`ciclos/LEIAME.md`). `python -m lab laboratorio --campeao` só refaz o campeão e o compara com o publicado, sem gravar nada. `make painel` escreve `relatorios/painel.html`. `make capturar` faz a captura do dia e acrescenta a `registro/` quando cada dado foi visto. `make base` baixa os arquivos públicos, monta as tabelas, mede a qualidade, gera `docs/base.md`, `docs/dicionario-de-dados.md` e os gráficos, e roda os testes.

## Mapa do código

| Arquivo                        | Papel                                                              |
| ------------------------------ | ------------------------------------------------------------------ |
| `lab/fontes.py`                | Catálogo dos arquivos e da API                                     |
| `lab/coleta.py`                | Download, arquivo bruto imutável, manifesto com hash               |
| `lab/contratos.py`             | Contrato de cada tabela: grão, chave, data pública, uso por coluna |
| `lab/canonico.py`              | Monta as tabelas canônicas e separa desenvolvimento, prova e posterior |
| `lab/referencia/bancadas.csv`  | Quais partidos cada bloco ou federação cobre, com a fonte          |
| `lab/tempo.py`                 | Horizontes, corte e a visão "até o corte"                          |
| `lab/legislativo.py`           | Proposições, autores, temas, órgãos e frentes                      |
| `lab/segunda_fonte.py`         | Páginas de votação do portal: corrige votos, orientações e horários |
| `lab/objetos.py`               | Objeto de cada votação: o identificado antes do voto e o auditado  |
| `lab/registro.py`              | Livro de capturas: quando o sistema viu cada dado; modo estrito    |
| `lab/incremental.py`           | Captura do dia, baixando só o que precisa                          |
| `lab/lacre.py`                 | O lacre de 2027: auditoria estrutural, trava do desenvolvimento e recusa da abertura; conferência do registro da primeira prova |
| `lab/vazamento.py`             | Teste de vazamento por envenenamento do futuro                     |
| `lab/qualidade.py`             | Medidas estruturais (dois lados) e de comportamento (só desenvolvimento) |
| `lab/relatorio.py`, `lab/graficos.py` | Documentos e gráficos gerados                               |
| `lab/previsao.py`              | Contrato das previsões, das regras simples e das medidas           |
| `lab/regras.py`, `lab/rodada.py` | As regras simples e o percurso que as mede                       |
| `lab/medidas.py`               | Log loss, calibração, intervalo por dias, comparação e veredito    |
| `lab/placar_das_regras.py`     | Mede as regras no desenvolvimento e grava `relatorios/regras.json` |
| `lab/participacao.py`          | Alvo de participação: regras P1 a P5, previsões e medida (`make participacao`) |
| `lab/placar.py`                | Alvo do placar: quantos votos Sim, métodos de intervalo, medida e veredito; `lab/laboratorio.py` o chama |
| `lab/exploracao.py`            | Votações do desenvolvimento por matéria e espaço, para a planilha e o painel |
| `lab/contrato_dos_modelos.py`  | Contrato da etapa de modelos: variáveis por horizonte, modelo, ciclo |
| `lab/variaveis.py`             | As variáveis de cada votação e deputado, calculadas só pela visão  |
| `lab/modelos.py`, `lab/ciclo.py` | Candidatos de cada ciclo e o programa que ajusta, prevê e compara (`make ciclo`) |
| `lab/prova.py`                 | O programa da primeira prova, já aberta; o ensaio (`--ensaio`) e a conferência dela como rodada 3 (`--conferir`) |
| `lab/contrato_do_laboratorio.py` | Contrato dos ciclos 2 em diante: arquivo de ciclo, candidato, campeão, referência, ganho e livro de execuções |
| `lab/laboratorio.py`           | Roda um ciclo registrado em `ciclos/`, mede e grava `relatorios/ciclo-<n>.json` e o livro (`make laboratorio`) |
| `lab/painel.py`                | A página dos ciclos, só a partir dos JSON de `relatorios/` (`make painel`) |
| `lab/relatorio_da_prova.py`    | Gera `docs/relatorio.md` e os gráficos do experimento só a partir de `relatorios/` (`make relatorio`) |

Código, documentos e mensagens de commit em português.
