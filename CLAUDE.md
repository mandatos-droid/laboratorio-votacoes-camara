# Laboratório de votações da Câmara

Antes de qualquer trabalho, leia nesta ordem:

1. [docs/regras.md](docs/regras.md) — como o projeto trabalha. Vale para toda sessão e todo agente.
2. [docs/protocolo.md](docs/protocolo.md) — o que é previsto, horizontes, períodos, medidas e critério de sucesso.
3. [docs/decisoes.md](docs/decisoes.md) — registro numerado das decisões.

## Onde o projeto está

Etapa de base em correção depois da primeira revisão independente (`docs/revisoes/`). A parada 1 do protocolo foi acionada e resolvida no mesmo dia: o responsável elevou o limite de 1% para 3% (decisões D-026 e D-027). Falta integrar as três lacunas das Fases 0 e 1 e passar por nova revisão antes de medir regra simples.

## O que não pode acontecer

- Ler o período lacrado (2025–2026). `canonico.construir` e `canonico.ler_anual` não o leem por padrão; só `lab.lacre` passa `incluir_prova=True`. A prova só abre com `docs/abertura-da-prova.md` versionado.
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
| `lab/objetos.py`               | Objeto de cada votação: o identificado antes do voto e o auditado  |
| `lab/registro.py`              | Livro de capturas: quando o sistema viu cada dado; modo estrito    |
| `lab/incremental.py`           | Captura do dia, baixando só o que precisa                          |
| `lab/lacre.py`                 | Acesso à prova lacrada                                             |
| `lab/vazamento.py`             | Teste de vazamento por envenenamento do futuro                     |
| `lab/qualidade.py`             | Medidas estruturais (dois lados) e de comportamento (só desenvolvimento) |
| `lab/relatorio.py`, `lab/graficos.py` | Documentos e gráficos gerados                               |

Código, documentos e mensagens de commit em português.
