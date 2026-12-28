<!-- Gerado por `python -m lab base`. Não edite à mão: mude o código e rode de novo. -->

# Dicionário de dados

Tabelas canônicas da captura de **2026-12-28**. A definição vive em `lab/contratos.py`; este documento é gerado a partir dela e das tabelas gravadas.

## Como ler

| Uso | Significado |
| --- | --- |
| chave | Identifica a linha ou liga tabelas. |
| premissa | Dado pela condição da previsão: a votação acontece e o objeto é conhecido. Vale em todos os horizontes. |
| entrada | Pode virar variável, se a linha já era pública no corte. |
| alvo | O que se quer prever. |
| resultado | Desfecho de uma votação. Só fica visível depois que ela encerra; nunca entra na previsão dela mesma. |
| auditoria | Serve para conferir a base. Não entra em modelo. |

## Quando cada informação se torna pública

| Tabela | Grão | Pública a partir de |
| --- | --- | --- |
| `votacoes` | Uma votação nominal do Plenário (órgão PLEN com pelo menos um voto individual registrado). | Não se aplica: a tabela é o catálogo do que se quer prever. Só traz o que a premissa dá e os instantes de corte. |
| `resultados` | Uma votação nominal do Plenário. | encerrada_em: o maior entre o registro oficial do resultado e o último voto. |
| `registros_previos` | Um registro oficial ligado à votação e anterior a ela: a abertura da votação ou a última apresentação na proposição. | encerrada_em da votação: só então a ligação entre o registro e a votação é conhecida de todos. Para a própria votação que se prevê, a visão entrega à parte os registros com `registrado_em` anterior ao corte. |
| `votos` | Um deputado em uma votação nominal do Plenário. | encerrada_em da votação. O voto individual só conta como público quando a votação termina. |
| `orientacoes` | Uma bancada em uma votação nominal do Plenário. | encerrada_em da votação, por convenção: a fonte não informa a hora da orientação. A orientação da própria votação só é entregue no horizonte H3. |
| `orientacao_por_partido` | Um partido coberto por alguma linha de orientação (própria, de federação ou de bloco) em uma votação nominal do Plenário. Partido sem linha nenhuma não aparece. | O mesmo de orientacoes. |
| `eventos_de_mandato` | Um evento no histórico de um deputado: posse, afastamento, retorno, troca de partido. | A data e hora do próprio evento (modo de informação pública reconstruída). |
| `sessoes` | Uma sessão do Plenário em que houve votação nominal. | O início da sessão. |
| `presencas` | Um deputado presente em uma sessão do Plenário em que houve votação nominal. | O fim da sessão, por convenção: a fonte não informa a hora em que cada presença foi registrada. Sem fim registrado, vale o encerramento da última votação da sessão. |

Os horários da fonte estão em hora de Brasília, sem fuso. O acesso é sempre por corte: uma linha existe para a previsão só se `publico_em` for estritamente anterior ao instante de corte.

```mermaid
flowchart LR
  A["0h do dia da sessão<br/><b>corte H1</b>"] --> B["votações anteriores<br/>do mesmo dia encerram"] --> C["primeiro voto<br/><b>corte H2 e H3</b>"] --> D["último voto e registro<br/>do resultado<br/><b>encerrada_em</b>"]
  O["orientação das bancadas<br/>sem horário na fonte"] -. só em H3 .-> C
```

## `votacoes`

Uma votação nominal do Plenário (órgão PLEN com pelo menos um voto individual registrado).

- Chave: `id_votacao`
- Linhas: 2.544 no desenvolvimento e 603 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoes.id | Identificador oficial da votação. | 0,0% |
| `data` | data | premissa | votacoes.data | Dia da sessão. Uma sessão que passa da meia-noite mantém a data em que começou. É a unidade do corte entre treino e teste. | 0,0% |
| `ano` | inteiro | premissa | derivado de data | Ano da sessão. | 0,0% |
| `id_evento` | inteiro | abertura | votacoes.idEvento | Sessão em que a votação ocorreu. Só é conhecida no dia. | 0,0% |
| `aberta_em` | data e hora | abertura | menor votacoesVotos.dataHoraVoto | Instante do primeiro voto registrado. É o corte dos horizontes H2 e H3. | 0,0% |
| `ordem_no_dia` | inteiro | abertura | derivado de aberta_em | Posição da votação na sequência do dia, pela ordem de abertura. | 0,0% |
| `id_proposicao` | inteiro | premissa | votacoesProposicoes.proposicao_id | Proposição afetada. Quando há mais de uma, fica a que coincide com o prefixo do id da votação; senão, a de menor id. | 0,1% |
| `tipo_proposicao` | texto | premissa | votacoesProposicoes.proposicao_siglaTipo | Sigla do tipo da proposição afetada (PL, MPV, PEC, PLP, REQ...). | 0,1% |
| `n_proposicoes` | inteiro | auditoria | contagem em votacoesProposicoes | Quantas proposições a fonte associa à votação. | 0,0% |

## `resultados`

Uma votação nominal do Plenário.

- Chave: `id_votacao`
- Linhas: 2.544 no desenvolvimento e 603 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoes.id | Identificador oficial da votação. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Igual a encerrada_em. | 0,0% |
| `registrada_em` | data e hora | auditoria | votacoes.dataHoraRegistro | Quando a Câmara registrou o resultado. | 0,0% |
| `ultimo_voto_em` | data e hora | auditoria | maior votacoesVotos.dataHoraVoto | Instante do último voto registrado. | 0,0% |
| `aprovacao` | inteiro | resultado | votacoes.aprovacao | 1 aprovado, 0 rejeitado, vazio quando a fonte não informa. | 21,8% |
| `descricao` | texto | resultado | votacoes.descricao | Texto oficial do resultado. Traz o desfecho e, muitas vezes, o placar. | 0,0% |
| `classe_pela_descricao` | texto | resultado | regra sobre descricao | Classe grossa do objeto, lida do texto do resultado. Suspeita de vazamento: a redação muda conforme o desfecho (decisão D-012). | 0,0% |
| `sim_oficial` | inteiro | resultado | votacoes.votosSim | Votos Sim segundo o arquivo de votações. | 0,0% |
| `nao_oficial` | inteiro | resultado | votacoes.votosNao | Votos Não segundo o arquivo de votações. | 0,0% |
| `outros_oficial` | inteiro | resultado | votacoes.votosOutros | Demais votos segundo o arquivo de votações. | 0,0% |
| `sim_na_descricao` | inteiro | auditoria | regra sobre descricao | Votos Sim escritos no texto do resultado, quando há. | 2,2% |
| `nao_na_descricao` | inteiro | auditoria | regra sobre descricao | Votos Não escritos no texto do resultado, quando há. | 2,2% |
| `total_na_descricao` | inteiro | auditoria | regra sobre descricao | Total escrito no texto do resultado, quando há. | 3,0% |
| `n_sim` | inteiro | resultado | contagem em votos | Votos Sim contados nos votos individuais. | 0,0% |
| `n_nao` | inteiro | resultado | contagem em votos | Votos Não contados nos votos individuais. | 0,0% |
| `n_abstencao` | inteiro | resultado | contagem em votos | Abstenções contadas. | 0,0% |
| `n_obstrucao` | inteiro | resultado | contagem em votos | Obstruções contadas. | 0,0% |
| `n_artigo17` | inteiro | resultado | contagem em votos | Registros 'Artigo 17' (presidente da sessão). | 0,0% |
| `n_sem_valor` | inteiro | resultado | contagem em votos | Linhas de voto com o campo de voto vazio. | 0,0% |
| `reconciliacao` | texto | auditoria | regra sobre as contagens | confere, diferença pequena (até 5 votos), diferença grande, sem placar no texto, sem voto aberto ou votos repetidos (idênticos aos de outra votação). | 0,0% |
| `elegivel` | booleano | auditoria | regra sobre reconciliacao | Falso quando não há voto aberto, a diferença é grande ou os votos repetem os de outra votação. Votação não elegível fica fora da avaliação, e a visão não entrega nada dela. | 0,0% |

## `registros_previos`

Um registro oficial ligado à votação e anterior a ela: a abertura da votação ou a última apresentação na proposição.

- Chave: `id_votacao`, `tipo`
- Linhas: 3.468 no desenvolvimento e 716 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoes.id | Identificador oficial da votação. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `tipo` | texto | chave | derivado | 'abertura' ou 'apresentacao'. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `registrado_em` | data e hora | entrada | ultimaAberturaVotacao_dataHoraRegistro ou ultimaApresentacaoProposicao_dataHoraRegistro | Horário do próprio registro. Pode ser anos anterior à votação. | 0,0% |
| `texto` | texto | entrada | ultimaAberturaVotacao_descricao ou ultimaApresentacaoProposicao_descricao | Texto do registro. Descreve o que entra em votação ou o último documento apresentado. | 0,0% |
| `id_proposicao` | inteiro | entrada | ultimaApresentacaoProposicao_idProposicao | Proposição a que o registro de apresentação se refere. | 52,6% |

## `votos`

Um deputado em uma votação nominal do Plenário.

- Chave: `id_votacao`, `id_deputado`
- Linhas: 1.024.229 no desenvolvimento e 244.321 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoesVotos.idVotacao | Identificador oficial da votação. | 0,0% |
| `id_deputado` | inteiro | chave | votacoesVotos.deputado_id | Identificador oficial do deputado. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `votado_em` | data e hora | auditoria | votacoesVotos.dataHoraVoto | Instante em que o voto foi registrado. | 0,0% |
| `voto_bruto` | texto | auditoria | votacoesVotos.voto | Valor original, sem alteração. | 0,0% |
| `voto` | texto | alvo | regra sobre voto_bruto | Sim, Não, Abstenção, Obstrução, Artigo 17 ou (vazio). | 0,0% |
| `escolha` | texto | alvo | regra sobre voto | Sim ou Não; vazio nos demais casos. É o alvo principal. | 2,3% |
| `partido_bruto` | texto | auditoria | votacoesVotos.deputado_siglaPartido | Sigla do partido como veio na linha do voto. | 0,0% |
| `partido` | texto | entrada | regra sobre partido_bruto | Sigla padronizada do partido no momento do voto. | 0,0% |
| `uf` | texto | entrada | votacoesVotos.deputado_siglaUf | Unidade da federação do deputado. | 0,0% |
| `legislatura` | inteiro | entrada | votacoesVotos.deputado_idLegislatura | Legislatura do mandato. | 0,0% |

## `orientacoes`

Uma bancada em uma votação nominal do Plenário.

- Chave: `id_votacao`, `bancada_bruta`
- Linhas: 56.078 no desenvolvimento e 6.546 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoesOrientacoes.idVotacao | Identificador oficial da votação. | 0,0% |
| `bancada_bruta` | texto | chave | votacoesOrientacoes.siglaBancada | Nome da bancada como veio. Nomes de bloco vêm truncados na fonte. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `tipo_bancada` | texto | entrada | tabela de referência de bancadas | partido, federacao, bloco, governo, maioria, minoria, oposicao ou desconhecida. | 0,0% |
| `orientacao_bruta` | texto | auditoria | votacoesOrientacoes.orientacao | Valor original. | 9,0% |
| `orientacao` | texto | entrada | regra sobre orientacao_bruta | Sim, Não, Obstrução ou Liberado; vazio quando a bancada aparece sem orientar. | 9,0% |

## `orientacao_por_partido`

Um partido coberto por alguma linha de orientação (própria, de federação ou de bloco) em uma votação nominal do Plenário. Partido sem linha nenhuma não aparece.

- Chave: `id_votacao`, `partido`
- Linhas: 56.740 no desenvolvimento e 11.773 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | derivado | Identificador oficial da votação. | 0,0% |
| `partido` | texto | chave | linhas de orientação e tabela de bancadas | Sigla padronizada do partido. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `orientacao` | texto | entrada | orientacoes, pela regra de precedência | Orientação que vale para o partido: linha do próprio partido, depois federação, depois bloco. Linha própria vazia vale como 'não orientou' e não herda do bloco. | 7,1% |
| `via` | texto | entrada | derivado | De onde veio a linha que vale: direta, federacao, bloco_pelo_nome ou bloco_por_documento. | 0,0% |
| `bancada_bruta` | texto | auditoria | orientacoes.bancada_bruta | Linha de orientação que foi usada. | 0,0% |

## `eventos_de_mandato`

Um evento no histórico de um deputado: posse, afastamento, retorno, troca de partido.

- Chave: `id_deputado`, `sequencia`
- Linhas: 5.213 no desenvolvimento e 931 na prova
- Lado do lacre decidido por `quando`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_deputado` | inteiro | chave | API /deputados/{id}/historico | Identificador oficial do deputado. | 0,0% |
| `sequencia` | inteiro | chave | derivado | Ordem do evento no histórico do deputado, por data e hora. | 0,0% |
| `quando` | data e hora | chave | dataHora | Data e hora do evento. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Igual a quando. | 0,0% |
| `legislatura` | inteiro | entrada | idLegislatura | Legislatura do evento. | 0,0% |
| `situacao` | texto | entrada | situacao | Exercício, Licença, Afastado, SUPLENCIA, CONVOCADO, VACANCIA, FIM_MANDATO; vazio em eventos que só mudam nome ou partido. | 24,2% |
| `condicao` | texto | entrada | condicaoEleitoral | Titular ou Suplente. | 24,2% |
| `partido` | texto | entrada | regra sobre siglaPartido | Sigla padronizada do partido no evento. | 0,0% |
| `uf` | texto | entrada | siglaUf | Unidade da federação. | 0,0% |
| `descricao` | texto | auditoria | descricaoStatus | Texto oficial do evento. | 0,0% |

## `sessoes`

Uma sessão do Plenário em que houve votação nominal.

- Chave: `id_evento`
- Linhas: 501 no desenvolvimento e 134 na prova
- Lado do lacre decidido por `inicio`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_evento` | inteiro | chave | eventos.id | Identificador oficial do evento. | 0,0% |
| `inicio` | data e hora | entrada | eventos.dataHoraInicio | Início da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Igual a inicio. | 0,0% |
| `fim` | data e hora | auditoria | eventos.dataHoraFim | Fim da sessão. Só é conhecido depois; não é entrada. | 0,0% |
| `tipo` | texto | entrada | eventos.descricaoTipo | Tipo da sessão (deliberativa, extraordinária...). | 0,0% |

## `presencas`

Um deputado presente em uma sessão do Plenário em que houve votação nominal.

- Chave: `id_evento`, `id_deputado`
- Linhas: 240.621 no desenvolvimento e 65.126 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_evento` | inteiro | chave | eventosPresencaDeputados.idEvento | Identificador oficial do evento. | 0,0% |
| `id_deputado` | inteiro | chave | eventosPresencaDeputados.idDeputado | Identificador oficial do deputado. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Fim da sessão. | 0,0% |

## Arquivos de origem

| Arquivo | Bytes | SHA-256 (início) |
| --- | --- | --- |
| `deputados-historico.jsonl` | 5.323.045 | `c80ba475d3bf577d` |
| `deputados.csv` | 1.374.034 | `d5a08d8d280662da` |
| `eventos-2019.csv` | 2.542.514 | `379c02af62edf2d7` |
| `eventos-2020.csv` | 493.131 | `e7bc08405aacdb20` |
| `eventos-2021.csv` | 2.687.689 | `5a7ebf19aa272f70` |
| `eventos-2022.csv` | 1.147.791 | `05970a68e303b697` |
| `eventos-2023.csv` | 2.405.691 | `d8a6d993d6cd3acc` |
| `eventos-2024.csv` | 1.713.751 | `141acdbefeed932a` |
| `eventos-2025.csv` | 2.444.502 | `1ce8124bbe12a698` |
| `eventos-2026.csv` | 1.461.383 | `325d4e47c52c59da` |
| `eventosPresencaDeputados-2019.csv` | 23.990.744 | `11387debaa5d308e` |
| `eventosPresencaDeputados-2020.csv` | 10.812.116 | `f05f54aadf9192c6` |
| `eventosPresencaDeputados-2021.csv` | 23.091.164 | `761dc71935aafd90` |
| `eventosPresencaDeputados-2022.csv` | 11.947.556 | `141c8f827ff3257b` |
| `eventosPresencaDeputados-2023.csv` | 17.009.276 | `e34647d8d037918c` |
| `eventosPresencaDeputados-2024.csv` | 12.255.422 | `0841345ad784c4f8` |
| `eventosPresencaDeputados-2025.csv` | 17.358.368 | `5847a372ea5b6fd6` |
| `eventosPresencaDeputados-2026.csv` | 12.988.838 | `c2ee8f93098a1f4a` |
| `legislaturas.csv` | 5.843 | `3a48fe1cc2d66679` |
| `votacoes-2019.csv` | 5.822.654 | `659660548739e973` |
| `votacoes-2020.csv` | 1.251.121 | `400fcca14e325a60` |
| `votacoes-2021.csv` | 6.439.306 | `e8930cbb24e789ff` |
| `votacoes-2022.csv` | 3.658.359 | `7133cd485e3dee85` |
| `votacoes-2023.csv` | 6.705.050 | `ffccffb601495755` |
| `votacoes-2024.csv` | 6.270.874 | `5479d4b89a9396ef` |
| `votacoes-2025.csv` | 8.764.563 | `3b77fbc787abe078` |
| `votacoes-2026.csv` | 6.983.690 | `ad3e0e2b15698a8b` |
| `votacoesObjetos-2019.csv` | 22.240.255 | `b08bb885bb02dd94` |
| `votacoesObjetos-2020.csv` | 15.004.411 | `18e1482eaaf251b9` |
| `votacoesObjetos-2021.csv` | 30.344.503 | `05f45bebe1c97d71` |
| `votacoesObjetos-2022.csv` | 15.205.107 | `e59ae640bbd36045` |
| `votacoesObjetos-2023.csv` | 26.351.396 | `13157cc2ddad9752` |
| `votacoesObjetos-2024.csv` | 27.249.864 | `1eb6b2205b5e4d1e` |
| `votacoesObjetos-2025.csv` | 45.198.029 | `563cf8432cbe90be` |
| `votacoesObjetos-2026.csv` | 25.684.429 | `57bbe8a04c49bc83` |
| `votacoesOrientacoes-2019.csv` | 1.701.827 | `c6f12a0b2f3d6c17` |
| `votacoesOrientacoes-2020.csv` | 2.203.269 | `0201c381fa322008` |
| `votacoesOrientacoes-2021.csv` | 5.484.729 | `4360e6a782f89dc1` |
| `votacoesOrientacoes-2022.csv` | 3.395.543 | `1007825e8ccc4be8` |
| `votacoesOrientacoes-2023.csv` | 1.052.068 | `62c50b2b10e3e8d8` |
| `votacoesOrientacoes-2024.csv` | 1.023.616 | `1c73c8d5bc726b44` |
| `votacoesOrientacoes-2025.csv` | 1.095.383 | `ea3af53af24968aa` |
| `votacoesOrientacoes-2026.csv` | 640.002 | `8aefe6863b32ec95` |
| `votacoesProposicoes-2019.csv` | 3.195.936 | `b03e441118ceed4f` |
| `votacoesProposicoes-2020.csv` | 1.109.263 | `c3d7210513ab633e` |
| `votacoesProposicoes-2021.csv` | 4.560.062 | `0e3a7de5d16eb9d6` |
| `votacoesProposicoes-2022.csv` | 2.563.559 | `6846ab3237389c0d` |
| `votacoesProposicoes-2023.csv` | 4.733.837 | `826fbe8283865f96` |
| `votacoesProposicoes-2024.csv` | 3.875.216 | `324571f4d03ad390` |
| `votacoesProposicoes-2025.csv` | 5.005.992 | `3d35e764cc62f4bb` |
| `votacoesProposicoes-2026.csv` | 4.357.308 | `638ab2b77224102d` |
| `votacoesVotos-2019.csv` | 40.315.179 | `a9ccbafb326d9478` |
| `votacoesVotos-2020.csv` | 53.142.330 | `774e6d93431b2666` |
| `votacoesVotos-2021.csv` | 107.223.020 | `a6a4bb6b52a693e8` |
| `votacoesVotos-2022.csv` | 65.607.779 | `1ac7899df26aa5f4` |
| `votacoesVotos-2023.csv` | 42.793.597 | `1a8573a51bb7edae` |
| `votacoesVotos-2024.csv` | 38.680.746 | `8636ad0b9a94757e` |
| `votacoesVotos-2025.csv` | 58.233.239 | `3947bbacff2efc91` |
| `votacoesVotos-2026.csv` | 24.790.616 | `d9e335af6c2e2305` |

## O que ficou fora desta versão

- Votações de comissões e votações simbólicas do Plenário (sem voto individual).
- `votacoesObjetos`: em média 38 objetos possíveis por votação, sem indicação de qual foi votado. Está no bruto, não no canônico.
- Texto, autores e temas das proposições; frentes e comissões; notícias e redes sociais.
