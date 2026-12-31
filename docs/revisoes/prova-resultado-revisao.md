# Revisão independente do resultado da prova e do relatório

Data: 31/12/2026. Alvo: `relatorios/prova.json`, `relatorios/prova-aberta.json`, `docs/relatorio.md`, os quatro gráficos e `lab/relatorio_da_prova.py`, no commit `df341f0`.

**Veredito:** o resultado se sustenta, porque a conta refeita por fora dá os mesmos números e os mesmos três vereditos; o relatório se sustenta nos números, mas quatro pontos do texto precisam de ajuste antes da divulgação, porque um leitor de fora entenderia errado ou não veria um resultado desfavorável.

**Contagem: 0 bloqueiam, 4 importantes, 9 menores.**

- **Bloqueia a divulgação**: o número ou o veredito está errado.
- **Importante**: o texto diz mais do que os dados sustentam, ou omite algo que muda a leitura.
- **Menor**: precisão, lacuna de teste ou proteção do gerador.

**O que li e o que não li.** Li os arquivos de previsão da prova. Não li `dados/bruto` nem tabela canônica, não reconstruí a base de 2025–2026 e não rodei `prova`, `ciclo`, `regras` nem `base`. Só abri `lab/medidas.py` depois de terminar a conta. Nada foi corrigido.

## 1. Achados

| Nº | Gravidade | Onde | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | Importante | `docs/relatorio.md`, "Resposta"; `_resposta` no gerador | **A frase do topo não é o que foi medido.** Ela diz que o voto "só foi previsto melhor que por uma regra simples" em H3. Em H1 o modelo tem log loss menor que o das regras 1, 2 e 7, e em H2, que o das regras 1 a 4, com intervalo que exclui zero. O próprio relatório diz isso mais abaixo. O que falhou foi vencer a **melhor** regra | Tabelas "Contra" de H1 e H2 | "O modelo só venceu a melhor regra simples depois das orientações das bancadas. Na véspera e na abertura da votação, não." As outras duas frases de `_resposta` já dizem "a melhor regra simples" |
| 2 | Importante | "Outras medidas" e "H1, na véspera" | **O acerto de H1 aparece sem o ponto de comparação.** A tabela traz 60,7%. Dizer Sim para todo voto acerta 60,6%. O modelo diz Sim em 99,9% dos votos e acerta 272 a mais, em 242.691. O leitor pode tomar 60,7% por capacidade de prever | `geral.taxa_de_sim` em `prova.json` (0,605968) contra `acuracia` (0,607089) | Pôr na tabela a linha "Dizer sempre Sim" (60,6%) e uma frase: em H1 o modelo quase nunca aponta Não |
| 3 | Importante | "H3 em detalhe" | **Medidas previstas no protocolo ficaram fora, e o relatório não avisa.** A seção 7 prevê recortes por partido e por tipo de proposição, e o log loss e o Brier da divergência. Os recortes omitidos trazem os casos em que o modelo tem log loss maior que o da regra 8: tipo REP (0,625 contra 0,590; 3 votações, 1 dia), tipo REC (0,607 contra 0,588; 4 votações, 3 dias) e partido Missão (0,369 contra 0,303; 135 votos). Os grupos são pequenos, mas o relatório só mostra recortes em que o modelo ganha. A divergência omitida favorece o modelo: log loss de 0,172 contra 0,212 | `recortes.partido`, `recortes.tipo_proposicao` e `divergencia.log_loss` em `prova.json` | Dizer que o modelo perde em 1 de 22 partidos e em 2 de 11 tipos, com os números de votos e dias, e apontar o arquivo. Incluir o log loss e o Brier da divergência |
| 4 | Importante | "Resposta em uma tela" | **A suposição de que H3 depende só aparece no fim.** A resposta diz "depois das orientações das bancadas" como momento observado. A hora das orientações não é medida; é a primeira ressalva da lista de limites, já no fim do documento. Quem lê só a primeira tela não a vê | Leitura do texto | Um item na primeira tela: "H3 supõe que as orientações eram públicas antes do primeiro voto; a fonte não informa a hora" |
| 5 | Menor | `lab/relatorio_da_prova.py`, `carregar` | **Só `prova.json` tem selo.** O gerador aceita sem acusar um `ciclo-1.json`, `prova-ensaio.json` ou `base.json` com número trocado. Aceita também na marca o SHA-256 do registro, o commit congelado e o SHA-256 do manifesto zerados, embora o registro e o manifesto estejam no disco e `prova.json` traga os três em `abertura` | Seção 5 | Conferir a marca contra `prova.json/abertura` e contra os arquivos. Os outros JSON ficam por conta do Git; dizer isso na documentação do módulo |
| 6 | Menor | `lab/relatorio_da_prova.py`, `_comparacao` | **Contradição dentro de `prova.json` passa, se o selo for refeito.** O mesmo log loss é lido de lugares diferentes e não é comparado: a primeira tela pode dizer 0,197 e a tabela seguinte 0,297. Também não se confere se a referência é a regra de menor log loss: com a regra 4 no lugar da 7, o relatório anunciou vitória em H2 | Seção 5 | Conferir que `comparacao`, `log_loss_absoluto` e `geral` concordam, que a referência é a de menor log loss e que os votos por origem somam o total |
| 7 | Menor | `testes/test_relatorio_da_prova.py` | **Nenhum teste compara os gráficos.** Troquei o gráfico de calibração pelo de origem e os 42 testes passaram | Seção 5 | Comparar os gráficos regerados com os versionados, ou guardar o SHA-256 dos dados desenhados |
| 8 | Menor | `docs/abertura-da-prova.md`, item 1; D-075 | **A consequência declarada para a regra 8 não ocorreu.** O registro diz que as regras 6 e 8 "descem para regras mais fracas na maior parte" dos votos sem orientação. A regra 8 respondeu ela mesma em 108.447 dos 111.605 (97,2%), porque "sem direção" é um dos grupos dela. O erro da declaração não favorece o modelo: a régua ficou mais forte do que se disse | Cruzar `regra_que_valeu` e `origem_da_orientacao` na tabela da regra 8; `quem_respondeu` em `prova.json` | O registro não se edita. Anotar em `docs/decisoes.md` e, no limite 2, dizer que a regra 8 continuou respondendo |
| 9 | Menor | "Por ano e por origem" | **O texto diz que falta o intervalo da diferença, e ele responde a uma dúvida do leitor.** Os intervalos de cada método se sobrepõem nas quatro origens. Pela minha conta, o da diferença exclui zero nos dois anos e nas quatro origens. Nas votações disputadas ele inclui zero (−0,076 a 0,001), e o relatório não diz | Seção 2, segunda tabela | Se for publicado, calcular por código versionado, marcado como posterior à prova. Até lá, dizer que a vantagem nas disputadas não está estabelecida |
| 10 | Menor | "Quem diverge da orientação" | **Falta dizer quão concentrado é o topo.** O 1% do topo do modelo são 1.198 votos, em 49 dias, 130 votações e 103 deputados; uma só votação traz 55 deles. O 92,2% aparece sem o tamanho do grupo | Ordenar por probabilidade de divergir | Escrever o número de votos do topo e que eles se repetem nos mesmos deputados |
| 11 | Menor | "Placar" | **A causa da cobertura baixa é afirmada, não medida.** O texto diz que a cobertura "mostra que essa suposição falha". Probabilidade errada para a votação inteira também derruba a cobertura. E o intervalo tem 0,5 voto de folga de cada lado, que o relatório não diz: sem ela, a cobertura seria de 25,2%, e não 26,5% | `_placar_por_votacao` em `lab/medidas.py` | "Os votos de uma votação erram juntos, e o intervalo não conta com isso". Citar a folga |
| 12 | Menor | Limite 4 | **O efeito da mudança da afinidade não é dito.** A D-071 o mediu: na rodada 2, o log loss das árvores seria 0,2533 em vez de 0,2417, sem mudar veredito | `docs/decisoes.md`, D-071 | Citar os dois números |
| 13 | Menor | "Resultado na prova"; gráfico por origem | **Dois detalhes de leitura.** O registro fala em 606 votações e 133 dias, e o relatório, em 604 e 132, sem explicar as 2 não elegíveis. O título "erra menos em todas as origens" vale para log loss: em federação a regra 8 acerta 98,3% dos votos e o modelo, 98,2% | Seção 2; seção 2 do protocolo | Uma frase sobre as 2 votações. No título, "tem log loss menor" |

## 2. A minha conta contra o arquivo

Programa próprio, sem importar nada de `lab`. O intervalo usa 10.000 sorteios de dias, com outra semente.

| Horizonte | Método | Log loss | Brier | Acerto | Erro de calibração | Votos | Votações | Dias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | modelo-regras | 0,662799 | 0,235346 | 0,607089 | 0,031683 | 242.691 | 604 | 132 |
| H1 | **regra 3, a melhor** | 0,663548 | 0,235675 | 0,604794 | 0,030421 | 242.691 | 604 | 132 |
| H2 | modelo-regras | 0,645335 | 0,227018 | 0,626301 | 0,105623 | 242.816 | 604 | 132 |
| H2 | **regra 7, a melhor** | 0,628934 | 0,220018 | 0,629201 | 0,049219 | 242.816 | 604 | 132 |
| H3 | modelo-arvores | 0,296724 | 0,090167 | 0,876544 | 0,010044 | 242.816 | 604 | 132 |
| H3 | **regra 8, a melhor** | 0,345317 | 0,104535 | 0,866319 | 0,016678 | 242.816 | 604 | 132 |

| Horizonte | Diferença | Meu intervalo | Intervalo do arquivo | Redução | Meu veredito | Arquivo |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | −0,000749 | −0,00678 a 0,00483 | −0,00677 a 0,00477 | 0,113% | não vence | igual |
| H2 | 0,016402 | 0,00206 a 0,03037 | 0,00177 a 0,03032 | −2,608% | não vence | igual |
| H3 | −0,048594 | −0,06422 a −0,03436 | −0,06421 a −0,03444 | 14,072% | vence com relevância | igual |

H3 por ano, por origem e nas disputadas. O log loss é o do arquivo; o intervalo da diferença é só meu e não sai de código versionado:

| Recorte | Votos | Modelo | Regra 8 | Diferença, intervalo de 95% (meu) |
| --- | --- | --- | --- | --- |
| 2025 | 170.301 | 0,3274 | 0,3795 | −0,074 a −0,032 |
| 2026 | 72.515 | 0,2246 | 0,2650 | −0,049 a −0,031 |
| Partido | 28.371 | 0,1803 | 0,2132 | −0,042 a −0,025 |
| Federação | 31.556 | 0,0769 | 0,0949 | −0,023 a −0,013 |
| Bloco | 71.284 | 0,2695 | 0,3290 | −0,082 a −0,038 |
| Nenhuma | 111.605 | 0,4058 | 0,4601 | −0,085 a −0,028 |
| Com alguma origem | 131.211 | 0,2039 | 0,2477 | −0,056 a −0,032 |
| Disputadas | 16.288 | 0,4528 | 0,4968 | −0,076 a 0,001 |

Só nos votos com alguma origem de orientação, a redução é de 17,7%. O vazio de 2025 não explica a vitória.

Ordenação da divergência, com 119.893 votos e 9.391 divergências (7,8%):

| Método | 1% do topo | N primeiros | 10% do topo |
| --- | --- | --- | --- |
| Modelo de árvores | 92,2431% | 56,9801% | 49,3690% |
| Regra 8 | 65,6686% | 45,0577% | 39,1649% |
| Regra 6 | 9,0191% | 9,0191% | 9,0191% |

**Maior diferença por medida**, em todos os métodos e horizontes:

| Medida | Maior diferença | Onde |
| --- | --- | --- |
| Log loss | 0,0000005 | arredondamento na sexta casa |
| Brier | 0,0000005 | arredondamento |
| Erro de calibração | 0,0000005 | arredondamento |
| Diferença de log loss e redução percentual | 0,0000005 | arredondamento |
| Acerto | 0,0000163 (4 votos) | regra 7 em H1: 206 votos têm probabilidade de exatamente 0,5. Contei como Não, e o arquivo, como Sim. Esse número não está no relatório |
| Votos, votações e dias | 0 | – |
| Ordenação da divergência | 0 nas seis casas | – |
| Log loss por ano, por origem e nas disputadas | 0,0000005 | arredondamento |
| Extremo do intervalo do log loss, geral | 0,0014 | modelo de árvores em H3; sorteio diferente |
| Extremo do intervalo da diferença | 0,0018 | H3 contra a regra 3; sorteio diferente |
| Extremo do intervalo nos recortes de H3 | 0,0053 | sorteio diferente, na terceira casa |

O erro de calibração depende de como se tratam os empates. Dividi os votos empatados em proporção, e bate com o arquivo. Cortando as faixas sem cuidar dos empates, os seis números da tabela "Outras medidas" mudam no máximo 0,014 (regra 3 em H1), e nenhum veredito muda.

## 3. Integridade das previsões e sinais de vazamento

**Integridade.** Nos 20 arquivos:

- o SHA-256 é o de `prova.json` e o da marca;
- os métodos de um mesmo horizonte têm as mesmas linhas, com os mesmos votos, dias e recortes;
- não há linha duplicada, probabilidade vazia nem fora de [0, 1]: vão de 0,0018 a 0,9984;
- os dias vão de 11/02/2025 a 21/12/2026, e o ano bate com o dia;
- há linhas sem Sim nem Não (66.813 em H1 e 66.671 em H2 e H3), como prevê o contrato: a previsão sai para todos em exercício. Elas não entram na conta;
- 604 votações e os totais de votos batem com o relatório.

**Vazamento.** Procurei o que seria estranho e não achei sinal. **Isso não prova que não houve vazamento:** só as tabelas de previsão foram olhadas, e um vazamento pequeno não apareceria assim.

| O que olhei | O que achei |
| --- | --- |
| Probabilidades extremas em H1 | Nenhuma acima de 95% nem abaixo de 5%; vão de 0,43 a 0,88 |
| H1 dentro do mesmo dia | A probabilidade de um deputado não muda entre votações da mesma proposição no mesmo dia. É o que se espera de quem só usa a véspera |
| H1 e H2 iguais onde não deviam | Não. A regra 7 e o modelo mudam, em média, 0,12 por voto; as regras 1 a 3 mudam pouco, como se espera |
| Regras 1, 2, 3, 4 e 7 em H2 e H3 | Iguais, como o protocolo manda |
| Recorte com acerto perto de 100% | O maior é federação, 98,2%; a regra 8 acerta 98,3% nele. NOVO tem 98,2% e a regra 8, 98,8% |
| Votos sem orientação em H3 | 82,0% de acerto; a regra 8, 81,6%. O modelo não acerta quase tudo |
| 21 votações sem orientação Sim ou Não para nenhum partido | 80,9% de acerto; a regra 8, 84,7%. O modelo não sabe mais que a regra ali |
| Por mês | De 77,8% a 94,0% em H3. A queda de maio a julho de 2025 aparece também na regra 8. O modelo tem log loss maior que o da regra 8 em 4 dos 22 meses e em 26 dos 132 dias |
| Votações quase unânimes (95% ou mais de um lado) | 97,3% nos dois métodos |

## 4. O relatório contra os arquivos

- **230 células de tabela** conferidas por caminhos escritos por mim: nenhuma difere. Cobrem todas as tabelas de "Resposta em uma tela", "H3 em detalhe", "H1 e H2 em detalhe", "Resultado na prova" e "Placar".
- **Números do texto** conferidos: parcelas sem orientação, reconciliação, votos da divergência e votações disputadas. Nenhum difere.
- **"Como a prova foi aberta":** hashes, commits, versões, início, duração e tentativas batem com a marca. Recalculei no disco o SHA-256 do registro, do manifesto e do resultado: batem. No Git, o commit da marca é de 10h12min18s e o do resultado, de 10h57 (Brasília).
- **Gráficos:** os quatro mostram os valores das tabelas, e os títulos se sustentam nos dados, com a ressalva do achado 13.
- **Regeneração:** em um clone, `python -m lab relatorio` refaz o texto e os quatro gráficos sem nenhum byte diferente.

**H1 e H2.** O texto é direto: diz "não vence" nos dois e, em H2, que a regra é melhor que o modelo e que a calibração do modelo é pior. O que falta é o achado 2.

**"Vence" e "acerta".** O limite 7 separa as duas coisas e está certo: são 2.483 votos a mais acertados em H3, cerca de 4 por votação.

## 5. O gerador

Em um clone, com um campo trocado por vez. "Selo refeito" quer dizer que também pus na marca o SHA-256 do `prova.json` alterado.

| O que mudei | Selo intacto | Selo refeito |
| --- | --- | --- |
| Veredito de H1 | Recusou | Recusou: não é o que os números dão |
| Log loss do modelo de H3 em `comparacao` | Recusou | **Passou**, com 0,197 na primeira tela e 0,297 adiante |
| Redução de H3 apagada | Recusou | Recusou, com o nome do campo |
| Log loss da regra 8 em `log_loss_absoluto` | Recusou | **Passou** |
| H2 comparado com a regra 4, com os dois vereditos ajustados | Recusou | **Passou**, anunciando vitória em H2 |
| `horizontes.H3.veredito` | Recusou | **Passou**; o campo não é lido |
| Votos de "nenhuma" que não somam o total | Recusou | **Passou** |
| Commit congelado em `prova.json/abertura` | Recusou | **Passou** |

| O que mudei fora de `prova.json` | Resultado |
| --- | --- |
| SHA-256 do resultado na marca | Recusou |
| SHA-256 do registro, commit congelado ou SHA-256 do manifesto na marca | **Passou**, e o valor errado foi para o relatório |
| SHA-256 de uma previsão na marca | **Passou**; o campo não é lido |
| Topo de 1% em `prova-ensaio.json` | **Passou** |
| Log loss das árvores em `ciclo-1.json`, rodada 2 | **Passou** no gerador. Na rodada 1, passou também nos testes |
| Parcela sem orientação em `base.json` | **Passou** |
| Regra 8 apagada de `regras.json` | Recusou, com o nome do campo |

Refazer o selo é adulteração, e o Git a mostra. Por isso os achados 5 e 6 são menores.

## 6. O que tentei e não quebrou

- **Dias dependentes entre si.** Uma matéria pode ocupar vários dias, e o sorteio por dia supõe dias independentes. Refiz com blocos maiores. H3 fica entre −0,064 e −0,032 por mês, entre −0,063 e −0,035 por semana e entre −0,060 e −0,037 pelo prefixo do identificador da votação. H2 continua contra o modelo nos três.
- **Vitória só nos votos sem orientação.** Não: a redução é maior nos outros (17,7% contra 11,8%).
- **Vitória só em um ano.** Não: 13,7% em 2025 e 15,2% em 2026.
- **Outra regra como a melhor.** Não: a escolha é a mesma pela minha conta nos três horizontes.
- **Regra de calibração.** Em H3 o modelo tem erro menor que a regra 8, sem precisar da tolerância.

## 7. Limites desta revisão

- Conferi a conta a partir das previsões. Não conferi se elas saíram de fato do método congelado: isso exigiria rodar a prova de novo.
- Os votos usados são os que estão nos arquivos de previsão. Não os comparei com a fonte.
- Os intervalos da diferença por recorte e os blocos por semana, mês e proposição são contas desta revisão, feitas depois de ver o resultado. Não são prova.

## 8. Como reproduzir

Os programas não estão no repositório; ficaram em `/tmp/claude-0/s/303690888829/scratchpad/revisao10/`, que é temporário. Todos leem só `dados/previsoes/2026-12-28/prova/` e `relatorios/`.

| Programa | O que faz |
| --- | --- |
| `contas.py` | Medidas, melhor regra, vereditos, hashes e integridade |
| `det.py`, `extra.py` | Recortes, ordenação, placar, blocos maiores e quem respondeu na regra 8 |
| `vaz.py` | Sinais de vazamento |
| `numeros.py` | Células e números do relatório contra os JSON |
| `ataque.py` | Trocas no clone `copia/` |

Para refazer sem eles: log loss, Brier e acerto são médias simples nas linhas com voto Sim ou Não. No erro de calibração, ordena-se por `p_sim`, cortam-se 10 faixas de mesmo tamanho e dividem-se os empates em proporção. No intervalo, sorteiam-se com reposição os 132 dias e recalcula-se a razão entre as somas.
