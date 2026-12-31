# Laboratório de votações da Câmara

**Pergunta:** usando só o que era público antes de cada votação nominal do Plenário, dá para prever como cada deputado vota melhor do que regras simples?

**Resposta:** só em parte. A prova foi aberta uma única vez, em 30/12/2026, sobre as votações de 2025–2026, com o método congelado antes.

| Momento da previsão | Veredito |
| --- | --- |
| Na véspera | O modelo **não vence** a melhor regra simples |
| Na abertura da votação | O modelo **não vence**: a melhor regra é melhor que ele |
| Depois das orientações das bancadas | O modelo **vence com relevância** a melhor regra simples |

![Log loss de cada método na prova, por horizonte](docs/relatorio-prova-por-horizonte.png)

O resultado depois das orientações supõe que elas eram públicas antes do primeiro voto, e a fonte não informa a hora de cada uma. Os números, os intervalos e os dez limites do resultado estão no [relatório do experimento](docs/relatorio.md).

```mermaid
flowchart LR
  A[Arquivos públicos<br/>da Câmara] --> B[Base auditada<br/>com data de cada informação]
  B --> C[Regras simples]
  B --> D[Modelos]
  C --> E[Prova em período<br/>lacrado]
  D --> E
  E --> F[Relatório<br/>reproduzível]
  style A fill:#cce3fd,stroke:#257de0
  style B fill:#cce3fd,stroke:#257de0
  style C fill:#cce3fd,stroke:#257de0
  style D fill:#cce3fd,stroke:#257de0
  style E fill:#cce3fd,stroke:#257de0
  style F fill:#cce3fd,stroke:#257de0
```

O primeiro experimento está concluído. O período 2025–2026 não serve mais como prova e passou a desenvolvimento. O que vier depois segue o [protocolo do laboratório](docs/protocolo-2.md) e será medido nas votações de 2027 em diante, lacradas desde já.

| Documento                                        | Conteúdo                                                              |
| ------------------------------------------------ | --------------------------------------------------------------------- |
| [Relatório do experimento](docs/relatorio.md)    | Veredito por horizonte, o que o resultado não sustenta e como a prova foi aberta |
| [Registro de abertura](docs/abertura-da-prova.md) | O que foi declarado antes de abrir a prova                           |
| [Protocolo](docs/protocolo.md)                   | O que é previsto, horizontes, períodos, medidas e critério de sucesso |
| [Protocolo do laboratório](docs/protocolo-2.md)  | A fase seguinte: três rodadas de desenvolvimento, hipóteses registradas e segunda prova |
| [Relatório da base](docs/base.md)                | Tamanho, reconciliação com a fonte, horários, cobertura               |
| [Dicionário de dados](docs/dicionario-de-dados.md) | Cada tabela e coluna, de onde vem e quando se torna pública         |
| [Regras](docs/regras.md)                         | Como o projeto trabalha                                               |
| [Decisões](docs/decisoes.md)                     | Registro numerado das decisões                                        |
| [Revisões](docs/revisoes/)                       | O que cada revisor independente tentou derrubar e o que achou         |

## Reproduzir

```bash
make base
```

O comando baixa 162 arquivos públicos, o histórico de 931 deputados e as páginas de votação de 2.496 eventos do Plenário (cerca de 3 GB), monta as 19 tabelas, mede a qualidade, gera os documentos e os gráficos e roda os testes. Leva cerca de meia hora na primeira vez, quase toda em download.

A Câmara regenera os arquivos todos os dias. Os números valem para a captura de 28/12/2026, cujo manifesto com os hashes está em `manifestos/`; a cópia dos arquivos está na release `captura-2026-12-28`, e [a reprodução em máquina limpa](docs/revisoes/base-reproducao.md) conta como usá-la. Se algum arquivo tiver mudado na fonte, o comando avisa quais.

```bash
make relatorio
```

Gera de novo o relatório do experimento e os gráficos, só a partir dos arquivos de `relatorios/`. Os arquivos `regras.json`, `prova-ensaio.json` e `base.json` que o relatório cita são os de `relatorios/experimento-1/`; os de mesmo nome fora dessa pasta são de depois ([o que é cada arquivo](relatorios/LEIA-ME.md)). A prova não roda de novo: o programa recusa. Para refazer a conta dela sobre a base e comparar cada valor com o publicado (cerca de 45 minutos):

```bash
.venv/bin/python -m lab prova --conferir
```

## O que a base mostrou

3.168 votações nominais do Plenário de 2019 a 2026, todas hoje de desenvolvimento. No primeiro experimento, 2.562 eram de desenvolvimento (2019–2024) e 606 da prova lacrada (2025–2026). A base junta duas publicações oficiais da Câmara: os arquivos de Dados Abertos e as páginas de votação do portal, que corrigem votos, orientações e horários onde os arquivos falham.

| Pergunta                                          | Resposta                                                                                 |
| ------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Os votos individuais batem com o placar oficial?  | Sim. Diferem em 0,73% das votações, contando as votações válidas que faltam na base. O limite do protocolo é 3% (o original era 1%) |
| Dá para saber o que está sendo votado?            | Em parte. Na abertura a regra identifica o objeto em 97% das votações e acerta a família em 94% das que identifica. Na véspera, identifica 5% |
| Dá para saber quem estava em exercício?           | Sim. De 510 a 513 deputados por votação; 99,996% dos votos vêm de quem a reconstrução prevê |
| Dá para ordenar as votações dentro do dia?        | Sim. Cada voto tem horário. 82% das votações não são a primeira do dia                   |
| Dá para saber a hora da orientação das bancadas?  | Não. A fonte não informa                                                                 |
| Dá para ler o tipo da votação na descrição oficial? | Não com segurança. A redação muda conforme o resultado                                 |

### A orientação de bancada mudou de natureza em 2023

![De onde vem a orientação que vale para cada voto](docs/base-cobertura-da-orientacao.png)

- De 2020 a 2022, mais de 90% dos votos tinham orientação do próprio partido. Em 2019 foram 73%, e em 2023, 21%.
- A parte que depende de federação ou de bloco foi de 78% dos votos em 2023, 73% em 2024, 32% em 2025 e 67% em 2026. A fonte trunca o nome dos blocos; a composição foi recuperada de documentos oficiais.
- Em 2025, 60% dos votos não têm orientação de partido, federação ou bloco. Um bloco de 17 partidos reuniu governo e oposição e quase não orientou.

### Bloco orienta, mas é menos seguido

![Quem segue a orientação, conforme a origem dela](docs/base-concordancia-com-orientacao.png)

Em 2023–2024, a orientação de federação foi seguida em 98% dos votos; a do próprio partido, em 91%; a de bloco, em 84% a 91%.

### Uma em cada cinco cadeiras não registra voto

![O que acontece com as 513 cadeiras em uma votação nominal](docs/base-composicao-dos-votos.png)

Os dois últimos gráficos olham para o sentido do voto e por isso cobrem só o desenvolvimento, até 2026.

## Fonte

[Dados Abertos da Câmara dos Deputados](https://dadosabertos.camara.leg.br/)
