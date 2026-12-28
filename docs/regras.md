# Regras do projeto

## Trabalho

1. O contexto vem do que foi entregue para este projeto. O que faltar vira pergunta ou suposição marcada como suposição.
2. O repositório é público. Material de contexto não entra em commit sem aprovação.
3. Há três paradas obrigatórias: protocolo, resultado e publicação. Fora delas, a decisão é registrada em `docs/decisoes.md` com o motivo.
4. Todo número publicado sai de código versionado.

## Experimento

1. Toda variável tem a data em que se tornou pública. Só entra na previsão o que era público antes do horizonte.
2. A divisão é por tempo. Votações do mesmo dia ficam do mesmo lado do corte.
3. A prova lacrada é aberta uma única vez, com o método congelado em commit.
4. Nenhum modelo é avaliado antes de as regras simples estarem medidas no mesmo recorte.
5. Modelo de linguagem não prevê nem pontua votação passada. Pode escrever código, revisar e extrair dado estruturado de documento anterior à votação.
6. Se o modelo não vencer as regras simples, é isso que se publica.

## Pronto quer dizer

- Um comando reproduz os números a partir dos arquivos públicos, em máquina limpa.
- Os testes passam, inclusive os de vazamento temporal.
- Um revisor que não construiu a parte tentou derrubá-la e registrou o que achou.

## Agentes

- O coordenador não delega protocolo, contratos de dados nem integração.
- Todo agente recebe objetivo, entradas, saída esperada, arquivos que pode tocar e critério de pronto.
- O revisor recebe o código e o protocolo, não a conclusão de quem construiu.
- Só se paraleliza o que já tem contrato definido e não disputa os mesmos arquivos.
