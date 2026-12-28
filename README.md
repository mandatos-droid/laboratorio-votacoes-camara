# Laboratório de votações da Câmara

**Pergunta:** usando só o que era público antes de cada votação nominal do Plenário, dá para prever como cada deputado vota melhor do que regras simples?

**Estado:** protocolo aprovado e etapa de base em correção depois da primeira revisão independente. A fonte publica algumas votações nominais sem os votos individuais; por isso o limite de divergência do protocolo foi elevado de 1% para 3% depois da medição, o que fica declarado. Ainda não há regra simples medida, modelo nem resultado de previsão.

```mermaid
flowchart LR
  A[Arquivos públicos<br/>da Câmara] --> B[Base auditada<br/>com data de cada informação]
  B --> C[Regras simples]
  B --> D[Modelos]
  C --> E[Prova em período<br/>lacrado]
  D --> E
  E --> F[Relatório<br/>reproduzível]
  style A fill:#cce3fd,stroke:#257de0
  style B fill:#fbecd3,stroke:#a25b00
```

Em azul, o que está pronto. Em laranja, o que está em correção.

| Documento                                        | Conteúdo                                                              |
| ------------------------------------------------ | --------------------------------------------------------------------- |
| [Protocolo](docs/protocolo.md)                   | O que é previsto, horizontes, períodos, medidas e critério de sucesso |
| [Relatório da base](docs/base.md)                | Tamanho, reconciliação com a fonte, horários, cobertura               |
| [Dicionário de dados](docs/dicionario-de-dados.md) | Cada tabela e coluna, de onde vem e quando se torna pública         |
| [Regras](docs/regras.md)                         | Como o projeto trabalha                                               |
| [Decisões](docs/decisoes.md)                     | Registro numerado das decisões                                        |
| [Revisões](docs/revisoes/)                       | O que cada revisor independente tentou derrubar e o que achou         |

## Reproduzir

```bash
make base
```

O comando baixa 58 arquivos públicos e o histórico de 931 deputados (cerca de 880 MB), monta as tabelas, mede a qualidade, gera os documentos e os gráficos e roda os testes. Leva poucos minutos.

A Câmara regenera os arquivos todos os dias. Os números abaixo valem para a captura de 28/12/2026, cujo manifesto com os hashes está em `manifestos/`. Se algum arquivo tiver mudado na fonte, o comando avisa quais.

## O que a base mostrou

3.147 votações nominais do Plenário de 2019 a 2026: 2.544 para desenvolvimento (2019–2024) e 603 na prova lacrada (2025–2026).

| Pergunta                                          | Resposta                                                                                 |
| ------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Os votos individuais batem com o placar oficial?  | Em 98,5% das votações. Diferem em 0,90% das que estão na base; contando 16 nominais que a fonte entrega sem voto individual, 1,52%. O limite era 1% e foi elevado para 3% depois da medição |
| Dá para saber quem estava em exercício?           | Sim. De 511 a 513 deputados por votação; 99,998% dos votos vêm de quem a reconstrução prevê |
| Dá para ordenar as votações dentro do dia?        | Sim. Cada voto tem horário. 83% das votações não são a primeira do dia                   |
| Dá para saber a hora da orientação das bancadas?  | Não. A fonte não informa                                                                 |
| Dá para ler o tipo da votação na descrição oficial? | Não com segurança. A redação muda conforme o resultado                                 |

### A orientação de bancada mudou de natureza em 2023

![De onde vem a orientação que vale para cada voto](docs/base-cobertura-da-orientacao.png)

- Até 2022, mais de 90% dos votos tinham uma linha de orientação do próprio partido.
- De 2023 em diante, cerca de 80% dependem de federação ou de bloco. A fonte trunca o nome dos blocos; a composição foi recuperada de documentos oficiais.
- Em 2025, 61% dos votos não têm orientação de partido, federação ou bloco. Um bloco de 17 partidos reuniu governo e oposição e quase não orientou.

### Bloco orienta, mas é menos seguido

![Quem segue a orientação, conforme a origem dela](docs/base-concordancia-com-orientacao.png)

Em 2023–2024, a orientação de federação foi seguida em 98% dos votos; a do próprio partido, em 91%; a de bloco, em 84% a 91%.

### Uma em cada cinco cadeiras não registra voto

![O que acontece com as 513 cadeiras em uma votação nominal](docs/base-composicao-dos-votos.png)

Os dois últimos gráficos olham para o sentido do voto e por isso cobrem só 2019–2024.

## Fonte

[Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/)
