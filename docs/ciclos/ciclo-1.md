# Ciclo 1 de modelagem

**Escrito em 29/12/2026, antes de qualquer modelo ser ajustado ou medido.** Tudo o que está aqui fica fixo até o ciclo terminar. O que mudar depois é outro ciclo.

## Pergunta do ciclo

As variáveis do contrato (`lab/contrato_dos_modelos.py`), combinadas por um modelo, preveem o voto melhor que a melhor regra simples de cada horizonte, no desenvolvimento?

## Candidatos

| Nome | O que é | Variáveis | Parâmetros |
| --- | --- | --- | --- |
| `modelo-regras` | Regressão logística sobre as probabilidades que as regras simples do horizonte dão a cada voto | A probabilidade de cada regra do horizonte, em logit | Regularização L2 com C = 1; sem escolha de parâmetro |
| `modelo-arvores` | Árvores com gradiente (HistGradientBoosting do scikit-learn) | Todas as variáveis do horizonte | Taxa 0,1; 200 árvores; até 31 folhas; mínimo de 50 linhas por folha; sem parada antecipada; sem escolha de parâmetro |

- Nenhum parâmetro é escolhido olhando o teste. Os dois candidatos rodam uma vez, com os valores acima.
- `modelo-regras` responde se combinar as regras já basta. `modelo-arvores` responde se as variáveis trazem algo que as regras não têm.
- **Ajuste:** uma vez por rodada, só com votações do treino, sem reajuste dentro do teste. As variáveis de cada votação de teste são calculadas com tudo o que era público antes dela.
- **`modelo-regras` e o treino:** a probabilidade que uma regra dá a um voto do treino não pode ter sido contada com esse mesmo voto. Por isso o treino é partido pelo dia do meio: as regras são contadas na primeira metade e a regressão é ajustada na segunda. No teste valem as regras contadas no treino inteiro, como em `relatorios/regras.json`.
- Linhas do treino em que o voto não foi Sim nem Não não entram no ajuste.
- Não há modelo de participação neste ciclo. O alvo secundário fica para um ciclo próprio.

## Como se mede

- Nas mesmas linhas e com o mesmo código das regras (`lab/medidas.py`), por rodada e por horizonte.
- A referência de cada horizonte é a regra de menor log loss naquela rodada, entre as sete.
- Saem para `relatorios/ciclo-1.json`: as medidas de cada candidato, a comparação com a referência (diferença de log loss com intervalo de 95% por reamostragem de dias, redução percentual, erro de calibração e veredito) e os recortes.
- Em H1 e H2 a referência fica perto do acaso. Por isso o relatório mostra também o log loss em valor absoluto e a distância para 0,693.

## O que conta como ganho

O ciclo tem ganho em um horizonte se algum candidato tem veredito "vence" (com ou sem relevância) contra a referência **nas duas rodadas** desse horizonte. O ciclo tem ganho se tiver em pelo menos um horizonte.

Dois ciclos seguidos sem ganho acionam a parada 2 do protocolo.

## O que não se faz neste ciclo

- Ler qualquer coisa de 2025–2026.
- Trocar variável, parâmetro ou candidato depois de ver uma medida.
- Usar modelo de linguagem para prever ou pontuar votação.

## Depois do ciclo

Um revisor independente recebe o código e este documento, não a conclusão. Só então se decide o ciclo 2. A prova lacrada não é aberta sem o responsável.
