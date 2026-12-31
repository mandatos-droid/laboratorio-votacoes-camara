# Laboratório de votações da Câmara

Antes de qualquer trabalho, leia nesta ordem:

1. [docs/regras.md](docs/regras.md) — como o projeto trabalha. Vale para toda sessão e todo agente.
2. [docs/protocolo.md](docs/protocolo.md) — o primeiro experimento: o que é previsto, horizontes, períodos, medidas e critério de sucesso. Não muda mais.
   [docs/protocolo-2.md](docs/protocolo-2.md) — o laboratório e a segunda prova (Fase 3 em diante).
3. [docs/decisoes.md](docs/decisoes.md) — registro numerado das decisões.

## Onde o projeto está

Etapa de base concluída em 28/12/2026 (`docs/revisoes/`): três lacunas das Fases 0 e 1, segunda fonte de votos, quatro revisões independentes corrigidas, virada de ano preparada e reprodução do zero em máquina limpa (`docs/revisoes/base-reproducao.md`). Os dados brutos da captura de referência estão na release `captura-2026-12-28` (164 anexos, conferidos com o manifesto). Uma tarefa agendada faz a captura diária no branch `capturas`. Pendências abertas estão em D-054 e em `docs/notas/`. A prova lacrada foi aberta uma única vez em 30/12/2026 (D-083): H1 e H2 não vencem as regras, H3 vence com relevância; o resultado é `relatorios/prova.json` e não se refaz. O período 2025–2026 está gasto como prova. O relatório do experimento é `docs/relatorio.md`, gerado por `make relatorio`, revisto em `docs/revisoes/prova-resultado-revisao.md` e divulgado pelo README e pelo pull request 2 (D-086). Etapa atual: Fase 3, com o protocolo 2.0 aprovado (D-087). As votações de 2027 em diante são a segunda prova lacrada, desde 31/12/2026; o período 2025–2026 passa a ser desenvolvimento, mas o código ainda o trata como prova até a troca dos períodos, que é a primeira tarefa da Fase 3 e só começa depois do merge do pull request 2. Nenhum ciclo novo é registrado antes dessa troca. A prova foi preparada com o ciclo 1 (decisão D-072, depois do Portão 2). O ciclo 1 está em `docs/ciclos/ciclo-1.md` e `relatorios/ciclo-1.json`, revisto em `docs/revisoes/ciclo-1-revisao.md`; não rode `make ciclo` de novo, porque as regras mudaram depois dele. `make regras` mede as oito regras no desenvolvimento e grava `relatorios/regras.json`; os grupos de cada regra estão nas seções 6.1, 6.2 e 6.4 do protocolo. Não rode `make prova` de novo: o programa recusa, e o registro `docs/abertura-da-prova.md` não se edita. O programa da prova foi revisto duas vezes (`docs/revisoes/prova-revisao.md` e `prova-revisao-2.md`) e corrigido (D-074 a D-079). A regra de falha depois da abertura, aprovada pelo responsável, é a seção 8.1 do protocolo. `make prova` faz sozinho um commit com `relatorios/prova-aberta.json` antes de ler o período lacrado e outro com o resultado ao terminar. Este arquivo, o protocolo, `docs/ciclos/`, os testes e o `Makefile` contam como método: não mudam entre o commit congelado e a abertura. Nenhuma variável, parâmetro ou candidato muda depois de medido: isso é outro ciclo.

## O que não pode acontecer

- Ler as votações de 2027 em diante para regra, variável ou modelo: são a segunda prova lacrada (protocolo 2.0, seção 7).
- Ler 2025–2026 fora de `lab.lacre` enquanto a troca dos períodos não estiver feita e revista. `canonico.construir` e `canonico.ler_anual` não o leem por padrão; só `lab.lacre` passa `incluir_prova=True`.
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

`make capturar` faz a captura do dia e acrescenta a `registro/` quando cada dado foi visto. `make base` baixa os arquivos públicos, monta as tabelas, mede a qualidade, gera `docs/base.md`, `docs/dicionario-de-dados.md` e os gráficos, e roda os testes.

## Mapa do código

| Arquivo                        | Papel                                                              |
| ------------------------------ | ------------------------------------------------------------------ |
| `lab/fontes.py`                | Catálogo dos arquivos e da API                                     |
| `lab/coleta.py`                | Download, arquivo bruto imutável, manifesto com hash               |
| `lab/contratos.py`             | Contrato de cada tabela: grão, chave, data pública, uso por coluna |
| `lab/canonico.py`              | Monta as tabelas canônicas e separa desenvolvimento e prova        |
| `lab/referencia/bancadas.csv`  | Quais partidos cada bloco ou federação cobre, com a fonte          |
| `lab/tempo.py`                 | Horizontes, corte e a visão "até o corte"                          |
| `lab/legislativo.py`           | Proposições, autores, temas, órgãos e frentes                      |
| `lab/segunda_fonte.py`         | Páginas de votação do portal: corrige votos, orientações e horários |
| `lab/objetos.py`               | Objeto de cada votação: o identificado antes do voto e o auditado  |
| `lab/registro.py`              | Livro de capturas: quando o sistema viu cada dado; modo estrito    |
| `lab/incremental.py`           | Captura do dia, baixando só o que precisa                          |
| `lab/lacre.py`                 | Acesso à prova lacrada                                             |
| `lab/vazamento.py`             | Teste de vazamento por envenenamento do futuro                     |
| `lab/qualidade.py`             | Medidas estruturais (dois lados) e de comportamento (só desenvolvimento) |
| `lab/relatorio.py`, `lab/graficos.py` | Documentos e gráficos gerados                               |
| `lab/previsao.py`              | Contrato das previsões, das regras simples e das medidas           |
| `lab/regras.py`, `lab/rodada.py` | As regras simples e o percurso que as mede                       |
| `lab/medidas.py`               | Log loss, calibração, intervalo por dias, comparação e veredito    |
| `lab/placar_das_regras.py`     | Mede as regras no desenvolvimento e grava `relatorios/regras.json` |
| `lab/exploracao.py`            | Votações de 2019–2024 por matéria e espaço, para a planilha e o painel |
| `lab/contrato_dos_modelos.py`  | Contrato da etapa de modelos: variáveis por horizonte, modelo, ciclo |
| `lab/variaveis.py`             | As variáveis de cada votação e deputado, calculadas só pela visão  |
| `lab/modelos.py`, `lab/ciclo.py` | Candidatos de cada ciclo e o programa que ajusta, prevê e compara (`make ciclo`) |
| `lab/prova.py`                 | O programa da prova lacrada (`make prova`, uma única vez) e o ensaio dele no desenvolvimento |
| `lab/relatorio_da_prova.py`    | Gera `docs/relatorio.md` e os gráficos do experimento só a partir de `relatorios/` (`make relatorio`) |

Código, documentos e mensagens de commit em português.
