# Tabela de referência de bancadas

`bancadas.csv` diz o que é cada linha de orientação que não é a sigla de um partido, e quais partidos ela cobre.

| Coluna     | Conteúdo                                                                                   |
| ---------- | ------------------------------------------------------------------------------------------ |
| `bancada`  | Nome exatamente como aparece em `votacoesOrientacoes.siglaBancada`                         |
| `tipo`     | governo, maioria, minoria, oposicao, federacao ou bloco                                    |
| `partidos` | Siglas padronizadas dos partidos cobertos, separadas por `\|`                               |
| `origem`   | `nome`: lido do próprio nome da bancada. `documento`: nome truncado na fonte, completado por notícia oficial. `sem fonte`: não mapeado |
| `fonte`    | Endereço do documento, quando a origem é `documento`                                       |

## Suposições

- A fonte trunca nomes longos de bloco ("Bl UniPpFdrPsdbCid..."). A composição desses blocos veio de notícias da Agência Câmara da data de formação. A fonte não informa quando um partido entra ou sai de um bloco.
- Por isso a regra de precedência é: linha do próprio partido, depois federação, depois bloco. Um partido que volta a orientar sozinho deixa de herdar a orientação do bloco na mesma votação.
- O PRD entra no bloco "Bl UniPpFdrPsdbCid..." como sucessor do Patriota (fusão de Patriota e PTB em 2023). É suposição.
- Bancadas com origem `sem fonte` não cobrem nenhum partido. Somam 6 votações de 2019 e 2023.
- Origem `nome parcial`: o nome vem truncado e não achei documento com a composição. Só entram os partidos visíveis no nome ("Bl PlUniPpPsd..." cobre PL, UNIÃO, PP e PSD).
- Os blocos de 2025-2026 foram mapeados só por documento. Como o período está lacrado, a concordância entre voto e orientação não foi conferida para eles.
