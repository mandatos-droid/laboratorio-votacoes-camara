# Protocolo do experimento

**Versão 0.1 — rascunho. Nada de modelagem começa antes de este protocolo ser aprovado.**

## 1. Pergunta

Usando só o que era público antes de cada votação nominal do Plenário da Câmara, dá para prever o voto de cada deputado melhor do que regras simples?

A previsão é condicional: a votação acontece e o seu objeto é conhecido. Prever se e quando uma matéria será votada fica fora.

## 2. O que é previsto

| Alvo             | Definição                                                          | Papel                          |
| ---------------- | ------------------------------------------------------------------ | ------------------------------ |
| **Voto**         | Sim ou Não, entre os deputados que registraram Sim ou Não          | Principal                      |
| **Participação** | O deputado em exercício registra Sim/Não, obstrui ou fica sem voto | Secundário, em modelo separado |
| **Placar**       | Soma das previsões individuais, com incerteza                      | Derivado                       |

- Abstenção e "Artigo 17" somam 0,4% dos registros. Ficam preservados no dado bruto e entram em "sem voto" no alvo de participação.
- O alvo de participação só entra se for possível reconstruir quem estava em exercício em cada data. Se não for, ele sai do primeiro produto e isso é declarado.
- Aprovação ou rejeição só é calculada quando a regra de decisão da votação estiver identificada.

## 3. Horizontes

Cada resultado é reportado por horizonte. Eles nunca são misturados.

| Horizonte               | O que pode entrar                                        |
| ----------------------- | -------------------------------------------------------- |
| **H1 — Véspera**        | Tudo que foi registrado até o fim do dia anterior        |
| **H2 — Abertura**       | H1 mais as votações já encerradas no mesmo dia           |
| **H3 — Com orientação** | H2 mais a orientação das bancadas para a própria votação |

- H3 é uma aproximação: a fonte não informa a hora em que cada orientação foi dada.
- O tipo e o objeto da votação são dados de entrada em todos os horizontes. Eles são extraídos por regra, sem os termos de resultado. A descrição oficial traz o resultado ("Aprovado... Sim: 340") e é campo proibido.
- Os cortes de 7 dias, 72 horas e 24 horas do documento-base ficam para quando houver notícias e declarações. Só com dados oficiais eles quase não diferem de H1.

## 4. Reconstrução do passado

Modo **informação pública reconstruída**: um registro oficial conta como público a partir da data e hora do próprio evento.

O modo estrito (só o que o sistema já tinha capturado) é impossível para o passado, porque a captura começou em 28/12/2026. Ele passa a valer para votações futuras.

## 5. Períodos

| Uso                       | Treino    | Teste         |
| ------------------------- | --------- | ------------- |
| Desenvolvimento, rodada 1 | 2019–2020 | 2021–2022     |
| Desenvolvimento, rodada 2 | 2019–2022 | 2023–2024     |
| **Prova lacrada**         | 2019–2024 | **2025–2026** |

- Dentro de cada teste, as variáveis são recalculadas a cada votação, só com o passado. A cadência de reajuste dos parâmetros é escolhida no desenvolvimento e congelada.
- A prova é aberta uma única vez, com o método congelado em commit.
- Já visto do período lacrado, na sondagem: contagens, taxa de Sim e acerto das regras de orientação por ano. Nenhum modelo foi ajustado nele.

## 6. Regras simples a vencer

| Regra                                                        | Horizonte |
| ------------------------------------------------------------ | --------- |
| Taxa de Sim do período anterior                              | H1        |
| Histórico do deputado                                        | H1        |
| Histórico do partido por tipo de votação                     | H1        |
| Alinhamento do deputado nas votações anteriores do mesmo dia | H2        |
| Seguir a orientação do Governo                               | H3        |
| Seguir a orientação do partido, bloco ou federação           | H3        |

## 7. Medidas

- **Principal:** log loss.
- **Apoio:** Brier, curva e erro de calibração, acurácia.
- **Recortes:** ano, partido, tipo de votação, votações disputadas (40% a 60% de Sim) e votos que divergem da orientação.
- **Placar:** erro absoluto no número de Sim e cobertura do intervalo.
- **Incerteza:** intervalo de 95% por reamostragem de dias de votação.

## 8. Sucesso e parada

**Sucesso, por horizonte:** na prova lacrada, o modelo congelado tem log loss menor que a melhor regra simples do mesmo horizonte, com intervalo de 95% que exclui zero, sem piorar a calibração.

Se isso não acontecer, o resultado negativo é publicado.

**Parada:**

1. A base não reconcilia com a fonte: a contagem de votos difere do placar oficial em mais de 1% das votações.
2. Dois ciclos seguidos de modelagem sem ganho no desenvolvimento: o trabalho segue para a prova com o que existe.
3. Vazamento descoberto depois de aberta a prova: o resultado é publicado como contaminado.

## 9. Vazamento

- Toda consulta de variável exige a data de corte.
- Campos proibidos como entrada: resultado, placar, descrição oficial e qualquer registro posterior ao corte.
- Testes automáticos inserem um registro futuro e confirmam que ele não altera nenhuma variável.
- Votações do mesmo dia nunca ficam em lados opostos de um corte de treino e teste.
- Modelo de linguagem não prevê nem pontua votação passada.

## 10. Diferenças em relação ao documento-base

| Documento-base                                    | Este protocolo                           | Motivo                                                                           |
| ------------------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------- |
| Modo estrito como padrão                          | Modo reconstruído                        | Não há captura anterior a 28/12/2026                                             |
| Cortes de 7 dias, 72h e 24h                       | H1, H2 e H3                              | 82% das votações não são a primeira do dia; a orientação não tem horário         |
| Classes Sim, Não, Abstenção, Obstrução e Ausência | Voto e participação em modelos separados | Abstenção é 0,2%; sem registro é cerca de 20% e depende do universo em exercício |
| Orientação como bloco de variáveis (E4)           | Só em H3                                 | Ela não existe antes da votação                                                  |
| PostgreSQL, API e interface no primeiro ciclo     | Arquivos, linha de comando e relatório   | Qualquer pessoa reproduz sem conta nem servidor                                  |
| Sem meta de desempenho                            | Critério relativo às regras simples      | Sem critério prévio, qualquer número vira sucesso                                |
