# Laboratório de votações da Câmara

**Pergunta:** usando só o que era público antes de cada votação nominal do Plenário, dá para prever como cada deputado vota melhor do que regras simples?

**Estado:** protocolo em rascunho, aguardando aprovação. Ainda não há modelo nem resultado de previsão.

```mermaid
flowchart LR
  A[Arquivos públicos<br/>da Câmara] --> B[Base auditada<br/>com data de cada informação]
  B --> C[Regras simples]
  B --> D[Modelos]
  C --> E[Prova em período<br/>lacrado]
  D --> E
  E --> F[Relatório<br/>reproduzível]
```

| Documento                      | Conteúdo                                                              |
| ------------------------------ | --------------------------------------------------------------------- |
| [Protocolo](docs/protocolo.md) | O que é previsto, horizontes, períodos, medidas e critério de sucesso |
| [Regras](docs/regras.md)       | Como o projeto trabalha                                               |
| [Decisões](docs/decisoes.md)   | Registro numerado das decisões                                        |
| [Exploração](exploracao/)      | Scripts da sondagem inicial                                           |

## O que a sondagem inicial mostrou

Arquivos anuais de 2019 a 2026, baixados em 28/12/2026: 3.147 votações nominais do Plenário, em 559 dias diferentes.

![Acerto de três regras simples por ano](docs/linha-de-base.png)

- Seguir a orientação do próprio partido acerta de 91% a 95% dos votos Sim/Não. Um modelo com "93% de acerto" pode não ter aprendido nada.
- De 2023 em diante, só de 7% a 20% dos votos têm orientação registrada com a sigla exata do partido do deputado. O resto exige reconstruir blocos e federações.
- O arquivo de orientações não informa a que hora cada orientação foi dada.

![Composição média de uma votação](docs/composicao-dos-votos.png)

- Cerca de 20% das cadeiras ficam sem registro de voto em cada votação. Abstenção é 0,2%.
- 82% das votações não são a primeira do dia: a mediana é de 4 votações por dia de votação.
- Em 21% das votações o campo de resultado vem vazio. São todas destaques, com a descrição "Mantido" ou "Suprimido o texto".

Esses números são exploratórios e serão refeitos pelo pipeline na etapa de base.

## Fonte

[Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/)
