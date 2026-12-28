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
| `proposicoes` | Uma proposição apresentada de 2019 em diante, ou mais antiga que foi renumerada de 2019 em diante ou está ligada a votação nominal do Plenário (afetada, objeto possível ou citada em registro prévio). | Data e hora de apresentação. Sem hora na fonte, o fim do dia. Se a ordem dos identificadores mostra cadastro mais de 1 dia depois da data declarada, vale o cadastro estimado. Proposição anterior a 2019 só está aqui porque foi votada ou renumerada: vale o que vier antes, o encerramento da primeira votação ligada a ela ou o fim do ano da nova numeração. |
| `autores_de_proposicao` | Uma assinatura de autoria em uma proposição da tabela proposicoes. | A mesma da proposição, com dois adiamentos. Coautor de proposição que teve pedido de inclusão ou retirada de assinatura: último andamento do último pedido. Deputado que ainda não tinha assumido: o seu primeiro exercício. |
| `temas_de_proposicao` | Uma área temática atribuída a uma proposição da tabela proposicoes. | O fim do dia da captura. A classificação é feita depois da apresentação e a fonte não diz quando nem se foi refeita. Na prática, nenhuma votação já ocorrida enxerga tema. |
| `orgaos` | Um órgão da Câmara ou do Congresso: comissão, subcomissão, CPI, conselho, Mesa, Plenário... | Fim do dia de criação. Sem data de criação, o fim do dia do primeiro sinal de existência (instalação ou primeiro membro). Sem sinal nenhum, o fim do dia da captura. |
| `membros_de_orgao` | Uma entrada ou uma saída de um deputado em um cargo de um órgão. | Fim do dia da entrada ou da saída: a fonte não traz hora. A linha de entrada não informa que houve saída, nem quando. |
| `frentes` | Uma frente parlamentar registrada a partir da legislatura 56. Frente que só existe na fonte por causa de legislatura posterior ao período lacrado não é pública antes do início dela. | Fim do dia de criação da frente. |
| `membros_de_frente` | Um deputado na lista de integrantes de uma frente da tabela frentes. | Fim do maior destes dias: criação da frente, último andamento do diário da frente, primeiro exercício do deputado na legislatura. A fonte não data adesão nem saída, e a lista é a da captura. |
| `objetos_possiveis` | Um objeto que a fonte lista como possível para uma votação nominal do Plenário e que já existia quando ela encerrou. | encerrada_em da votação: só então a ligação entre o objeto e a votação é conhecida de todos. Para a própria votação que se prevê, vale `conhecido_em` anterior ao corte. |
| `objeto_previo` | Uma votação nominal do Plenário: a identificação do objeto só com informação pública antes de ela abrir. | encerrada_em da votação: só então a ligação entre o objeto e a votação é histórico público. Para a própria votação que se prevê, a visão entrega a linha quando `evidencia_em` é anterior ao corte. |
| `objeto_auditado` | Uma votação nominal do Plenário: a identificação do objeto com tudo, inclusive o texto oficial do resultado. | encerrada_em da votação. É campo de resultado: nunca entra na previsão da própria votação. |

Os horários da fonte estão em hora de Brasília, sem fuso. O acesso é sempre por corte: uma linha existe para a previsão só se `publico_em` for estritamente anterior ao instante de corte.

```mermaid
flowchart LR
  A["0h do dia da sessão<br/><b>corte H1</b>"] --> B["votações anteriores<br/>do mesmo dia encerram"] --> C["primeiro voto<br/><b>corte H2 e H3</b>"] --> D["último voto e registro<br/>do resultado<br/><b>encerrada_em</b>"]
  O["orientação das bancadas<br/>sem horário na fonte"] -. só em H3 .-> C
```

## `votacoes`

Uma votação nominal do Plenário (órgão PLEN com pelo menos um voto individual registrado).

- Chave: `id_votacao`
- Linhas: 2.562 no desenvolvimento e 606 na prova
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
- Linhas: 2.562 no desenvolvimento e 606 na prova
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
| `total_na_descricao` | inteiro | auditoria | regra sobre descricao | Total escrito no texto do resultado, quando há. | 3,1% |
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
- Linhas: 3.495 no desenvolvimento e 721 na prova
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
- Linhas: 1.036.418 no desenvolvimento e 245.390 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoesVotos.idVotacao | Identificador oficial da votação. | 0,0% |
| `id_deputado` | inteiro | chave | votacoesVotos.deputado_id | Identificador oficial do deputado. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `votado_em` | data e hora | auditoria | votacoesVotos.dataHoraVoto | Instante em que o voto foi registrado. | 1,4% |
| `voto_bruto` | texto | auditoria | votacoesVotos.voto | Valor original, sem alteração. | 0,0% |
| `voto` | texto | alvo | regra sobre voto_bruto | Sim, Não, Abstenção, Obstrução, Artigo 17 ou (vazio). | 0,0% |
| `escolha` | texto | alvo | regra sobre voto | Sim ou Não; vazio nos demais casos. É o alvo principal. | 2,8% |
| `partido_bruto` | texto | auditoria | votacoesVotos.deputado_siglaPartido | Sigla do partido como veio na linha do voto. | 0,0% |
| `partido` | texto | entrada | regra sobre partido_bruto | Sigla padronizada do partido no momento do voto. | 0,0% |
| `uf` | texto | entrada | votacoesVotos.deputado_siglaUf | Unidade da federação do deputado. | 0,0% |
| `legislatura` | inteiro | entrada | votacoesVotos.deputado_idLegislatura | Legislatura do mandato. | 0,0% |
| `fonte` | texto | auditoria | derivado | 'dados abertos' ou 'segunda fonte' (páginas do site da Câmara). | 0,0% |

## `orientacoes`

Uma bancada em uma votação nominal do Plenário.

- Chave: `id_votacao`, `bancada_bruta`
- Linhas: 56.518 no desenvolvimento e 6.583 na prova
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
- Linhas: 57.155 no desenvolvimento e 11.834 na prova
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
- Linhas: 504 no desenvolvimento e 134 na prova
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
- Linhas: 242.046 no desenvolvimento e 65.126 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_evento` | inteiro | chave | eventosPresencaDeputados.idEvento | Identificador oficial do evento. | 0,0% |
| `id_deputado` | inteiro | chave | eventosPresencaDeputados.idDeputado | Identificador oficial do deputado. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Fim da sessão. | 0,0% |

## `proposicoes`

Uma proposição apresentada de 2019 em diante, ou mais antiga que foi renumerada de 2019 em diante ou está ligada a votação nominal do Plenário (afetada, objeto possível ou citada em registro prévio).

- Chave: `id_proposicao`
- Linhas: 259.418 no desenvolvimento e 170.842 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_proposicao` | inteiro | chave | proposicoes.id | Identificador oficial da proposição. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `universo` | texto | auditoria | derivado | completo (apresentada de 2019 em diante: estão todas), renumerada ou referenciada (mais antiga, presente só porque foi renumerada ou votada). Contagem de proposições só vale no universo completo. | 0,0% |
| `tipo` | texto | entrada | proposicoes.siglaTipo | Sigla do tipo (PL, PEC, REQ, EMP...). | 0,0% |
| `apresentada_em` | data e hora | entrada | proposicoes.dataApresentacao | Data declarada da apresentação. Meia-noite quer dizer que a fonte não informa a hora. | 0,0% |
| `ementa_inicial` | texto | entrada | regra sobre ementa | Ementa até o marcador 'NOVA EMENTA'. Vazia quando a fonte só guarda a ementa nova. | 3,6% |
| `ementa` | texto | auditoria | proposicoes.ementa | Ementa como está na captura. Pode trazer a ementa do texto aprovado: vaza o andamento. | 3,6% |
| `numero` | inteiro | auditoria | proposicoes.numero | Número. Muda quando a proposição é renumerada. | 0,0% |
| `ano` | inteiro | auditoria | proposicoes.ano | Ano da numeração. Zero nos tipos sem numeração anual. | 0,0% |
| `palavras_chave` | texto | auditoria | proposicoes.keywords | Indexação feita pela Câmara depois da apresentação, sem data. | 87,0% |
| `id_principal` | inteiro | auditoria | proposicoes.uriPropPrincipal | Proposição principal na captura. Muda com a apensação e a fonte não diz quando. | 29,7% |
| `situacao_na_captura` | texto | auditoria | proposicoes.ultimoStatus_descricaoSituacao | Situação na captura. Traz o desfecho. | 54,2% |
| `regime_na_captura` | texto | auditoria | proposicoes.ultimoStatus_regime | Regime de tramitação na captura. A urgência é decidida em votação. | 85,0% |
| `ultimo_andamento_em` | data e hora | auditoria | proposicoes.ultimoStatus_dataHora | Data do último andamento na captura. | 0,0% |
| `ultimo_despacho` | texto | auditoria | proposicoes.ultimoStatus_despacho | Texto do último andamento na captura. Traz o desfecho. | 0,0% |
| `url_inteiro_teor` | texto | auditoria | proposicoes.urlInteiroTeor | Endereço do texto. O arquivo por trás dele pode ter sido trocado. | 0,6% |
| `atraso_estimado_dias` | número | auditoria | derivado da ordem dos ids | Cadastro estimado menos data declarada, em dias. | 0,0% |

## `autores_de_proposicao`

Uma assinatura de autoria em uma proposição da tabela proposicoes.

- Chave: `id_proposicao`, `ordem_assinatura`
- Linhas: 563.654 no desenvolvimento e 234.191 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_proposicao` | inteiro | chave | proposicoesAutores.idProposicao | Identificador oficial da proposição. | 0,0% |
| `ordem_assinatura` | inteiro | chave | proposicoesAutores.ordemAssinatura | Posição da assinatura. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `id_deputado` | inteiro | chave | proposicoesAutores.idDeputadoAutor | Deputado autor. Vazio quando o autor não é deputado. | 7,6% |
| `primeiro_signatario` | booleano | entrada | ordemAssinatura = 1 | A fonte trata todo signatário como autor; este é o que encabeça a proposição. | 0,0% |
| `proponente` | booleano | entrada | proposicoesAutores.proponente | Verdadeiro para proponente, falso para quem só apoiou. | 0,0% |
| `tipo_autor` | texto | entrada | proposicoesAutores.tipoAutor | Deputado(a), Senador(a), Órgão do Poder Executivo, comissão... | 0,0% |
| `nome_autor` | texto | entrada | proposicoesAutores.nomeAutor | Nome do autor na fonte. | 0,0% |
| `partido_bruto` | texto | auditoria | proposicoesAutores.siglaPartidoAutor | Sigla como veio da fonte. | 6,6% |
| `partido` | texto | entrada | partido_bruto padronizado | Partido do autor quando assinou (é o da época, não o atual). | 6,6% |
| `uf` | texto | entrada | proposicoesAutores.siglaUFAutor | Unidade da federação do autor. | 6,6% |
| `motivo_da_data` | texto | auditoria | derivado | proposição, pedido de coautoria ou primeiro exercício. | 0,0% |

## `temas_de_proposicao`

Uma área temática atribuída a uma proposição da tabela proposicoes.

- Chave: `id_proposicao`, `cod_tema`
- Linhas: 106.737 no desenvolvimento e 71.348 na prova
- Lado do lacre decidido por `proposicao_publica_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_proposicao` | inteiro | chave | proposicoesTemas.uriProposicao | Identificador oficial da proposição. | 0,0% |
| `cod_tema` | inteiro | chave | proposicoesTemas.codTema | Código do tema. | 0,0% |
| `publico_em` | data e hora | chave | data da captura | Ver a regra da tabela. | 0,0% |
| `proposicao_publica_em` | data e hora | auditoria | proposicoes.publico_em | Data pública da proposição. Só decide o lado do lacre; não é a data do tema. | 0,0% |
| `tema` | texto | entrada | proposicoesTemas.tema | Nome do tema. | 0,0% |
| `relevancia` | inteiro | auditoria | proposicoesTemas.relevancia | Campo da fonte sem documentação; é zero em 98% das linhas. | 0,0% |

## `orgaos`

Um órgão da Câmara ou do Congresso: comissão, subcomissão, CPI, conselho, Mesa, Plenário...

- Chave: `id_orgao`
- Linhas: 2.335 no desenvolvimento e 1.572 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_orgao` | inteiro | chave | orgaos.uri | Identificador oficial do órgão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `sigla` | texto | entrada | orgaos.sigla | Sigla. | 0,0% |
| `nome` | texto | entrada | orgaos.nome | Nome completo. | 0,0% |
| `tipo` | texto | entrada | orgaos.tipoOrgao | Comissão Permanente, Comissão Especial, CPI... | 0,3% |
| `casa` | texto | entrada | orgaos.casa | Câmara dos Deputados ou Congresso Nacional. | 0,3% |
| `criado_em` | data | auditoria | orgaos.dataInicio | Data de criação, quando a fonte informa. | 0,6% |
| `instalado_em` | data | auditoria | orgaos.dataInstalacao | Data da última instalação. Nas permanentes é a do ano da captura. | 27,9% |
| `extinto_em` | data | auditoria | orgaos.dataFim | Data de extinção. Só se conhece depois. | 8,7% |
| `situacao_na_captura` | texto | auditoria | orgaos.descricaoSituacao | Situação na captura. | 27,1% |
| `origem_da_data` | texto | auditoria | derivado | criação, primeiro sinal ou captura. | 0,0% |
| `no_cadastro` | booleano | auditoria | derivado | Falso quando o órgão só aparece na lista de membros. | 0,0% |

## `membros_de_orgao`

Uma entrada ou uma saída de um deputado em um cargo de um órgão.

- Chave: `id_orgao`, `id_deputado`, `cargo`, `inicio`, `evento`
- Linhas: 40.634 no desenvolvimento e 12.173 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_orgao` | inteiro | chave | orgaosDeputados.uriOrgao | Identificador oficial do órgão. | 0,0% |
| `id_deputado` | inteiro | chave | orgaosDeputados.uriDeputado | Identificador oficial do deputado. | 0,0% |
| `cargo` | texto | chave | orgaosDeputados.cargo | Titular, Suplente, Presidente, Relator... | 0,0% |
| `inicio` | data | chave | orgaosDeputados.dataInicio | Dia da entrada. Liga a saída à sua entrada. | 0,0% |
| `evento` | texto | chave | derivado | entrada ou saida. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `sigla_orgao` | texto | entrada | orgaosDeputados.siglaOrgao | Sigla do órgão. | 0,0% |
| `partido_na_captura` | texto | auditoria | orgaosDeputados.siglaPartido | Partido do deputado na captura, e não o da época. O da época sai de eventos_de_mandato. | 36,9% |
| `linhas_na_fonte` | inteiro | auditoria | contagem | Quantas linhas da fonte têm a mesma chave de entrada. | 0,0% |
| `datas_invertidas` | booleano | auditoria | derivado | Verdadeiro quando a fonte traz fim anterior ao início. Entrada e saída ficam públicas no mesmo instante. | 0,0% |

## `frentes`

Uma frente parlamentar registrada a partir da legislatura 56. Frente que só existe na fonte por causa de legislatura posterior ao período lacrado não é pública antes do início dela.

- Chave: `id_frente`
- Linhas: 634 no desenvolvimento e 38 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_frente` | inteiro | chave | frentes.id | Identificador oficial da frente. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `titulo` | texto | entrada | frentes.titulo | Nome da frente. | 0,0% |
| `criada_em` | data | entrada | frentes.dataCriacao | Dia do registro da frente. | 0,0% |
| `legislatura` | inteiro | entrada | frentes.idLegislatura | Legislatura em que foi registrada. | 0,0% |
| `id_coordenador_na_captura` | inteiro | auditoria | frentes.coordenador_id | Coordenador na captura. Muda ao longo da legislatura. | 0,0% |
| `historico` | texto | auditoria | frentes.situacao | Diário de andamentos em texto livre, com fatos posteriores à criação. | 0,0% |
| `ultimo_andamento_em` | data | auditoria | regra sobre historico | Maior data escrita no diário. | 0,0% |

## `membros_de_frente`

Um deputado na lista de integrantes de uma frente da tabela frentes.

- Chave: `id_frente`, `id_deputado`
- Linhas: 122.164 no desenvolvimento e 18.718 na prova
- Lado do lacre decidido por `publico_em`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_frente` | inteiro | chave | frentesDeputados.id | Identificador oficial da frente. | 0,0% |
| `id_deputado` | inteiro | chave | frentesDeputados.deputado_.id | Identificador oficial do deputado. | 0,0% |
| `publico_em` | data e hora | chave | derivado | Ver a regra da tabela. | 0,0% |
| `titulo_na_captura` | texto | auditoria | frentesDeputados.deputado_.titulo | Membro ou Coordenador, na captura. | 0,0% |
| `frente_criada_em` | data | auditoria | frentes.dataCriacao | Dia do registro da frente: a data mais cedo possível para a adesão. | 0,0% |
| `motivo_da_data` | texto | auditoria | derivado | criação da frente, andamento da frente ou primeiro exercício. | 0,0% |

## `objetos_possiveis`

Um objeto que a fonte lista como possível para uma votação nominal do Plenário e que já existia quando ela encerrou.

- Chave: `id_votacao`, `id_objeto`
- Linhas: 90.215 no desenvolvimento e 30.748 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoesObjetos.idVotacao | Identificador oficial da votação. | 0,0% |
| `id_objeto` | inteiro | chave | votacoesObjetos.proposicao_id | Identificador oficial do objeto (emenda, destaque, requerimento, parecer...). | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `conhecido_em` | data e hora | entrada | regra sobre proposicoes.dataApresentacao | Instante a partir do qual a existência do objeto era pública. Apresentação com hora: o instante. Só com o dia: 0h do dia seguinte. Só com o ano: 1º de janeiro do ano seguinte. Sem data: o encerramento da votação. | 0,0% |
| `apresentado_em` | data e hora | entrada | proposicoes.dataApresentacao | Apresentação como veio na fonte; vazio quando o objeto não está no cadastro lido. | 3,1% |
| `origem_da_data` | texto | auditoria | derivado | hora, dia, ano ou sem data: de onde veio `conhecido_em`. | 0,0% |
| `tipo_objeto` | texto | entrada | votacoesObjetos.proposicao_siglaTipo | Sigla do tipo do objeto (EMP, DTQ, RPD, REQ, PRLP...). | 0,0% |
| `especie` | texto | entrada | proposicoes.descricaoTipo | Espécie por extenso (Destaque de Emenda, Requerimento de Retirada de Pauta...). | 3,1% |
| `numero` | inteiro | entrada | votacoesObjetos.proposicao_numero | Número do objeto dentro do tipo. | 0,0% |
| `ano` | inteiro | entrada | votacoesObjetos.proposicao_ano | Ano do objeto; vazio quando a fonte traz zero. | 86,7% |
| `titulo` | texto | entrada | votacoesObjetos.proposicao_titulo | Título como a fonte escreve ('EMP 5 => MPV 946/2020'). | 0,0% |

## `objeto_previo`

Uma votação nominal do Plenário: a identificação do objeto só com informação pública antes de ela abrir.

- Chave: `id_votacao`
- Linhas: 2.562 no desenvolvimento e 606 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoes.id | Identificador oficial da votação. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `evidencia_em` | data e hora | entrada | derivado | Maior horário entre as evidências usadas. Regra que depende do estado na abertura: último segundo antes do primeiro voto. Regra da proposição afetada: a apresentação do requerimento. | 0,0% |
| `classe_do_objeto` | texto | entrada | regra sobre registros prévios e objetos possíveis | Classe do objeto. Vocabulário fechado, em `lab.objetos.CLASSES`. | 0,0% |
| `grupo_do_objeto` | texto | entrada | derivado de classe_do_objeto | texto_base, emenda, destaque, requerimento, outro ou nao_identificado. | 0,0% |
| `subtipo` | texto | entrada | regra sobre o texto | Espécie do requerimento ou da emenda, quando o texto a diz; vazio nos demais casos. | 0,0% |
| `id_objeto` | inteiro | entrada | ligação com objetos_possiveis | Objeto votado, quando a ligação tem um só candidato já apresentado. | 60,5% |
| `tipo_objeto` | texto | entrada | objetos_possiveis.tipo_objeto | Sigla do objeto ligado. | 60,5% |
| `numero_objeto` | inteiro | entrada | regra sobre o texto | Número da emenda citado no registro de abertura. | 81,3% |
| `id_destaque` | inteiro | entrada | ligação com objetos_possiveis | Destaque (DTQ) que levou o objeto a voto, quando ligado. | 86,8% |
| `numero_destaque` | inteiro | entrada | regra sobre o texto | Número do destaque citado no registro de abertura. | 59,2% |
| `metodo` | texto | entrada | derivado | Regra que decidiu. Lista em `lab.objetos.CONFIANCA_DO_METODO`. | 0,0% |
| `confianca` | texto | entrada | derivado de metodo | alta, media, baixa ou nenhuma, pela natureza da evidência. | 0,0% |
| `n_candidatos` | inteiro | auditoria | derivado | Quantos objetos possíveis casaram com o tipo e o número citados. | 0,0% |
| `texto_da_evidencia` | texto | auditoria | registros_previos.texto | Registro de abertura usado, para conferência. | 38,1% |

## `objeto_auditado`

Uma votação nominal do Plenário: a identificação do objeto com tudo, inclusive o texto oficial do resultado.

- Chave: `id_votacao`
- Linhas: 2.562 no desenvolvimento e 606 na prova
- Lado do lacre decidido por `data`

| Coluna | Tipo | Uso | Origem | Descrição | Vazios |
| --- | --- | --- | --- | --- | --- |
| `id_votacao` | texto | chave | votacoes.id | Identificador oficial da votação. | 0,0% |
| `data` | data | chave | votacoes.data | Dia da sessão. | 0,0% |
| `publico_em` | data e hora | chave | derivado | encerrada_em da votação. | 0,0% |
| `classe_do_objeto` | texto | resultado | regra sobre resultados.descricao e o registro de abertura | Classe do objeto. Vocabulário fechado, em `lab.objetos.CLASSES`. | 0,0% |
| `grupo_do_objeto` | texto | resultado | derivado de classe_do_objeto | texto_base, emenda, destaque, requerimento, outro ou nao_identificado. | 0,0% |
| `subtipo` | texto | resultado | regra sobre os textos | Espécie do requerimento ou da emenda, quando algum texto a diz. | 0,0% |
| `id_objeto` | inteiro | resultado | ligação com objetos_possiveis | Objeto votado, quando a ligação tem um só candidato. | 60,9% |
| `tipo_objeto` | texto | resultado | objetos_possiveis.tipo_objeto | Sigla do objeto ligado. | 60,9% |
| `numero_objeto` | inteiro | resultado | regra sobre os textos | Número da emenda citado. | 79,8% |
| `id_destaque` | inteiro | resultado | ligação com objetos_possiveis | Destaque (DTQ) que levou o objeto a voto, quando ligado. | 86,0% |
| `numero_destaque` | inteiro | resultado | regra sobre os textos | Número do destaque citado. | 57,4% |
| `metodo` | texto | auditoria | derivado | descricao, descricao+abertura, descricao+proposicao (espécie do requerimento em cuja tramitação a votação foi registrada), descricao+tramitacao_da_materia (requerimento votado na tramitação da própria matéria), abertura ou nenhum. | 0,0% |
| `confianca` | texto | auditoria | derivado | alta: o resultado nomeia a classe. media: abertura ou cadastro especificaram o que o resultado deixou em aberto. baixa: espécie não especificada, ou abertura e resultado se contradizem. | 0,0% |
| `conflito_com_a_abertura` | booleano | auditoria | derivado | O registro de abertura nomeia um objeto de outra família. Quase sempre é registro de abertura que ficou de uma votação anterior. | 0,0% |
| `n_candidatos` | inteiro | auditoria | derivado | Quantos objetos possíveis casaram com o tipo e o número citados. | 0,0% |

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
| `frentes.csv` | 1.441.274 | `383e0955b57ca90c` |
| `frentesDeputados.csv` | 98.474.147 | `e7a36aea5ac20748` |
| `legislaturas.csv` | 5.843 | `3a48fe1cc2d66679` |
| `orgaos.csv` | 1.734.647 | `1aa8a831b5e37521` |
| `orgaosDeputados-L56.csv` | 5.547.974 | `114ee5c86c3cbbc0` |
| `orgaosDeputados-L57.csv` | 4.575.258 | `d1c01fb5b9b34217` |
| `proposicoes-1994.csv` | 1.934.185 | `7661afae1439f7a2` |
| `proposicoes-1995.csv` | 4.914.946 | `dcc44cf632bfa8bf` |
| `proposicoes-1996.csv` | 3.576.424 | `8935def28e8907af` |
| `proposicoes-1997.csv` | 4.310.968 | `a6c2fe59e6c49890` |
| `proposicoes-1998.csv` | 3.011.954 | `178fd2d7e01a1510` |
| `proposicoes-1999.csv` | 6.628.275 | `02c5b98a483583d7` |
| `proposicoes-2000.csv` | 6.847.960 | `a857e576d5e461a1` |
| `proposicoes-2001.csv` | 11.636.431 | `404ed7d8a90bc05b` |
| `proposicoes-2002.csv` | 13.905.973 | `da8ce3b28194bfb1` |
| `proposicoes-2003.csv` | 26.470.135 | `3ccdfe1348e8378d` |
| `proposicoes-2004.csv` | 20.141.566 | `847cf542c2032d13` |
| `proposicoes-2005.csv` | 22.246.866 | `2eaaaabf4b6d0bd0` |
| `proposicoes-2006.csv` | 17.807.079 | `baab09f187ccb7b3` |
| `proposicoes-2007.csv` | 27.558.768 | `f9ed92604cf07528` |
| `proposicoes-2008.csv` | 25.072.785 | `d8ed92ddf807c03d` |
| `proposicoes-2009.csv` | 26.975.217 | `97619b2c112b8201` |
| `proposicoes-2010.csv` | 15.880.066 | `633ffb3bb57af1d2` |
| `proposicoes-2011.csv` | 28.564.670 | `296af08833978c40` |
| `proposicoes-2012.csv` | 19.574.899 | `918f912e50ea1d5d` |
| `proposicoes-2013.csv` | 24.318.576 | `2a52ec3f1795386f` |
| `proposicoes-2014.csv` | 14.577.470 | `9b8ccabaf7bd3425` |
| `proposicoes-2015.csv` | 34.129.497 | `b860d04a77ab0ce6` |
| `proposicoes-2016.csv` | 21.338.356 | `b2e2ad73a95cd04d` |
| `proposicoes-2017.csv` | 27.630.836 | `02afd4de5523971e` |
| `proposicoes-2018.csv` | 16.143.479 | `d6d56f145003ae20` |
| `proposicoes-2019.csv` | 33.477.502 | `2c264f7761c8b58f` |
| `proposicoes-2020.csv` | 25.285.101 | `17e8365733a202c9` |
| `proposicoes-2021.csv` | 34.611.248 | `a1105b658c18c9c8` |
| `proposicoes-2022.csv` | 23.244.996 | `bccdab0a471fab19` |
| `proposicoes-2023.csv` | 52.307.206 | `d7f6e602534f099e` |
| `proposicoes-2024.csv` | 53.126.065 | `96ec1bbb0079c463` |
| `proposicoes-2025.csv` | 90.313.492 | `4e67ea226d398e8f` |
| `proposicoes-2026.csv` | 54.032.033 | `4d8ac07d88813b3f` |
| `proposicoesAutores-1994.csv` | 524.964 | `792654474639abdb` |
| `proposicoesAutores-1995.csv` | 1.311.477 | `342e642bffce0bc8` |
| `proposicoesAutores-1996.csv` | 922.049 | `672b9ecc15eadea7` |
| `proposicoesAutores-1997.csv` | 1.133.180 | `29dc5d922f5aec4b` |
| `proposicoesAutores-1998.csv` | 904.547 | `2191b75711612ff5` |
| `proposicoesAutores-1999.csv` | 2.377.923 | `fcd565532fac57ab` |
| `proposicoesAutores-2000.csv` | 2.541.074 | `bbaf72cce7f917b8` |
| `proposicoesAutores-2001.csv` | 4.745.382 | `3844a611a2c3b917` |
| `proposicoesAutores-2002.csv` | 6.180.144 | `d794ccdf1988878f` |
| `proposicoesAutores-2003.csv` | 56.768.278 | `a556bb8a678f7d28` |
| `proposicoesAutores-2004.csv` | 19.450.950 | `b95379d02ae59c71` |
| `proposicoesAutores-2005.csv` | 19.148.894 | `78e6e462d49a541f` |
| `proposicoesAutores-2006.csv` | 12.115.692 | `f8706c473f19ad8c` |
| `proposicoesAutores-2007.csv` | 13.682.560 | `e6d7614f554b2c1f` |
| `proposicoesAutores-2008.csv` | 33.118.143 | `339f8817baf4a9fd` |
| `proposicoesAutores-2009.csv` | 11.111.578 | `6d5fbc09ba9b73d7` |
| `proposicoesAutores-2010.csv` | 5.510.681 | `27a9b00ec61eb49f` |
| `proposicoesAutores-2011.csv` | 10.148.271 | `d2d47fe23e5d9059` |
| `proposicoesAutores-2012.csv` | 7.078.409 | `687942cf307d6890` |
| `proposicoesAutores-2013.csv` | 10.910.571 | `faa43af8db5ce76d` |
| `proposicoesAutores-2014.csv` | 5.421.467 | `207c161263d3f8c1` |
| `proposicoesAutores-2015.csv` | 14.375.488 | `ec32e5bc75cef791` |
| `proposicoesAutores-2016.csv` | 8.759.412 | `eb068fa818455105` |
| `proposicoesAutores-2017.csv` | 16.145.231 | `12645b4f1bcb888b` |
| `proposicoesAutores-2018.csv` | 5.543.310 | `221cf4efd480e56b` |
| `proposicoesAutores-2019.csv` | 32.947.842 | `d6be37830b2893c0` |
| `proposicoesAutores-2020.csv` | 14.171.718 | `2dc6bb3074991153` |
| `proposicoesAutores-2021.csv` | 19.445.128 | `9a78765bb740b97f` |
| `proposicoesAutores-2022.csv` | 11.105.203 | `e9be9e4a577eacd1` |
| `proposicoesAutores-2023.csv` | 42.284.490 | `cbe7364c67b50260` |
| `proposicoesAutores-2024.csv` | 24.408.278 | `46ee5fd0355dda0c` |
| `proposicoesAutores-2025.csv` | 38.957.782 | `941282028b8f923f` |
| `proposicoesAutores-2026.csv` | 19.535.120 | `d934ff46522e20b5` |
| `proposicoesTemas-1994.csv` | 64.469 | `8843b115c0642e37` |
| `proposicoesTemas-1995.csv` | 168.707 | `2462c81c849e7fdc` |
| `proposicoesTemas-1996.csv` | 147.767 | `3d04c03f25ddfffe` |
| `proposicoesTemas-1997.csv` | 284.520 | `f94e7da82cdd19a8` |
| `proposicoesTemas-1998.csv` | 166.646 | `8f6925582bbe725a` |
| `proposicoesTemas-1999.csv` | 468.270 | `17048e9837de2e87` |
| `proposicoesTemas-2000.csv` | 358.876 | `6875cf2a68479f27` |
| `proposicoesTemas-2001.csv` | 401.255 | `96956f87e11a356b` |
| `proposicoesTemas-2002.csv` | 562.552 | `312532d80b8ec731` |
| `proposicoesTemas-2003.csv` | 983.105 | `0f357083163ae9b3` |
| `proposicoesTemas-2004.csv` | 597.933 | `d6d622b0831ea8c2` |
| `proposicoesTemas-2005.csv` | 853.022 | `67bf3e6fe761e94f` |
| `proposicoesTemas-2006.csv` | 895.910 | `1f321bcbce419f31` |
| `proposicoesTemas-2007.csv` | 1.327.929 | `5c7ff72c90cefe0c` |
| `proposicoesTemas-2008.csv` | 1.066.581 | `7d67fd06957d43af` |
| `proposicoesTemas-2009.csv` | 1.144.923 | `7a9e8c701d3bb81c` |
| `proposicoesTemas-2010.csv` | 608.539 | `720430af36d4eadb` |
| `proposicoesTemas-2011.csv` | 1.133.500 | `f68327ef7e264089` |
| `proposicoesTemas-2012.csv` | 654.190 | `4a40e776d45483c8` |
| `proposicoesTemas-2013.csv` | 902.939 | `3c1ef553947968c5` |
| `proposicoesTemas-2014.csv` | 482.918 | `1977fa812082d966` |
| `proposicoesTemas-2015.csv` | 1.288.729 | `0d8b179c23004e75` |
| `proposicoesTemas-2016.csv` | 840.157 | `6e7c29ff9a6be78e` |
| `proposicoesTemas-2017.csv` | 1.016.537 | `31eb9b8f0d5ab7b4` |
| `proposicoesTemas-2018.csv` | 604.295 | `fbf1329a10ca5a46` |
| `proposicoesTemas-2019.csv` | 1.885.456 | `c857ca25d77ad6be` |
| `proposicoesTemas-2020.csv` | 2.269.691 | `179ac4313dedffa5` |
| `proposicoesTemas-2021.csv` | 1.840.692 | `17f4ab95de0b7602` |
| `proposicoesTemas-2022.csv` | 1.230.028 | `8bd03e127f1358eb` |
| `proposicoesTemas-2023.csv` | 2.746.834 | `8c3d15c0a5b9ea8a` |
| `proposicoesTemas-2024.csv` | 2.848.009 | `ee6b01acb9eb7a51` |
| `proposicoesTemas-2025.csv` | 4.988.265 | `9535f43ad788ddbf` |
| `proposicoesTemas-2026.csv` | 3.556.656 | `2b506a6d4c73d302` |
| `segunda-fonte.jsonl` | 57.929.166 | `ada487e6f257789c` |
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
