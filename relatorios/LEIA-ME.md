# O que é cada arquivo

O [relatório do experimento](../docs/relatorio.md) cita `regras.json`, `prova-ensaio.json` e `base.json`. São os de **`experimento-1/`**, congelados. Os de mesmo nome soltos nesta pasta podem ter outro recorte.

## Primeiro experimento: não mudam

| Arquivo | O que é |
| --- | --- |
| `experimento-1/base.json` | Medidas da base com desenvolvimento em 2019–2024 e prova em 2025–2026 |
| `experimento-1/regras.json` | Regras simples nas rodadas 1 e 2 |
| `experimento-1/prova-ensaio.json` | Ensaio do programa da prova, na rodada 2 |
| `ciclo-1.json` | Ciclo 1 de modelagem, nas rodadas 1 e 2. `make ciclo` recusa refazê-lo |
| `prova-aberta.json` | Marca da abertura da primeira prova, em 30/12/2026 |
| `prova.json` | Resultado da primeira prova |

## Laboratório: os comandos escrevem

| Arquivo | O que é | Comando |
| --- | --- | --- |
| `base.json` | Medidas da base com desenvolvimento em 2019–2026. Dá origem a `docs/base.md` | `make base` |
| `regras.json` | Regras simples nas três rodadas. É a referência dos ciclos | `make regras` |
| `regras-de-participacao.json` | Regras P1 a P5, do alvo de participação, nas três rodadas. É a referência dos ciclos com esse alvo | `make participacao` |
| `ciclo-<n>.json` | Resultado do ciclo `n`, a partir do 2. Cada ciclo é medido uma vez | `make laboratorio CICLO=<n>` |
| `execucoes.jsonl` | Livro de execuções: uma linha no início e outra no fim de cada execução, inclusive a que falha. Passa a existir no primeiro ciclo do laboratório | `make laboratorio CICLO=<n>` |
| `prova-conferencia.json` | A primeira prova refeita como rodada 3 e comparada com `prova.json` | `python -m lab prova --conferir` |
| `prova-ensaio.json` | O último ensaio do programa da prova. Hoje é igual ao de `experimento-1/` | `python -m lab prova --ensaio` |
| `painel.html` | Página com os ciclos. Não é versionada | `make painel` |
| `exploracao/` | Votações por matéria e por espaço, de antes da troca dos períodos: cobre 2019–2024 | `python -m lab.exploracao` |
