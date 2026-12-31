# Protocolo do experimento

**Versão 1.10 — 30/12/2026.** A 1.10 fecha os vazios que a segunda revisão do programa da prova achou na regra de falha (seções 5 e 8.1): o resultado entra em commit ao terminar, processo interrompido conta como falha, a correção não toca no lacre e cita o revisor, e há regra para um segundo defeito. Nenhuma regra, variável, modelo ou critério de sucesso muda. A 1.9 escreve, antes de a prova ser aberta, o que se faz se o programa falhar depois da abertura (seção 8.1), como a abertura fica anotada (seção 5) e uma medida descritiva de ordenação da divergência (seção 7). Nenhuma regra, variável, modelo ou critério de sucesso muda. A 1.8 registra mais uma leitura estrutural do período lacrado, feita na preparação da abertura (seção 5); não muda regra nem medida. A 1.7 acrescenta a regra 8, uma régua mais dura para H3, depois de visto o resultado do ciclo 1 (seção 6.4). A 1.6 define o que é um ciclo de modelagem e o que conta como ganho (seção 6.3), antes de qualquer modelo. A 1.5 acrescenta a regra 7, uma régua mais dura para H1 e H2, depois de vistas as medidas das seis regras no desenvolvimento (seção 6.2). A 1.4 define como cada regra simples separa os votos em grupos (seção 6.1), antes de qualquer medida. A 1.3 incorpora as correções da segunda e da terceira revisão independente; todas apertam o que a previsão pode ver.

Versões anteriores: A versão 1.0 foi aprovada no Portão 1. A 1.1 incorporou as correções da revisão independente da base. A 1.2 eleva de 1% para 3% o limite da parada 1, por decisão do responsável, depois de a medida dar 1,52%. É a única mudança que afrouxa um critério, e é de qualidade da base, não de sucesso da previsão. A partir daqui, mudança no protocolo é registrada na seção 11 e em `docs/decisoes.md`, com data e motivo. Nenhuma mudança é feita depois de aberta a prova.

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
- O alvo de participação entra. A condição era reconstruir quem estava em exercício em cada data, e ela foi cumprida: de 511 a 513 deputados por votação e 99,998% dos votos dentro do universo reconstruído ([relatório da base](base.md)).
- Aprovação ou rejeição só é calculada quando a regra de decisão da votação estiver identificada.
- **Votação elegível:** tem voto aberto, os votos individuais não diferem do placar escrito no texto oficial em mais de 5 votos e não repetem, voto a voto, os de outra votação. As demais (14 de 2.562 no desenvolvimento e 2 de 606 na prova) saem da avaliação, e a visão não entrega nada delas como histórico. A regra é a mesma nos dois lados do lacre e não olha para quem ganhou.

## 3. Horizontes

Cada resultado é reportado por horizonte. Eles nunca são misturados.

| Horizonte               | Instante de corte                    | O que pode entrar                                        |
| ----------------------- | ------------------------------------ | -------------------------------------------------------- |
| **H1 — Véspera**        | 0h do dia da sessão                  | Tudo que ficou público antes desse instante              |
| **H2 — Abertura**       | Primeiro voto registrado na votação  | H1 mais o que ficou público no dia, antes do primeiro voto |
| **H3 — Com orientação** | O mesmo de H2                        | H2 mais a orientação das bancadas para a própria votação |

- Uma linha só existe para a previsão se a sua data pública for **estritamente anterior** ao corte. A data pública de cada tabela está no [dicionário de dados](dicionario-de-dados.md).
- O horário de abertura vem das páginas de votação do portal da Câmara quando os arquivos não o trazem: em 467 votações de 31/03/2020 a 18/03/2021, todo voto tem nos arquivos a hora do resultado, e o corte cairia no fim da votação.
- Uma votação conta como encerrada no maior entre o registro oficial do resultado e o último voto. Só depois disso os votos e o resultado dela ficam públicos. Em H2, uma votação do mesmo dia só entra se encerrou antes de a seguinte abrir.
- H3 é uma aproximação: a fonte não informa a hora em que cada orientação foi dada.
- **O que a premissa dá em todos os horizontes:** o dia da sessão, a proposição afetada e o tipo dela (PL, MPV, PEC...). Mais nada.
- **Só a partir de H2:** a sessão, o horário de abertura e a posição da votação na sequência do dia, e também o que já estava registrado sobre a própria votação (registros prévios, objeto identificado, objetos possíveis). Em H1 a visão não entrega nada disso: a fonte guarda só o último registro anterior ao voto, de modo que haver ou não registro antigo já diz algo sobre o próprio dia.
- **Votações passadas:** a visão entrega o catálogo das votações já encerradas (dia, proposição, tipo, sessão, abertura, posição no dia). As que ainda não encerraram não aparecem, nem a contagem delas.
- O que a visão entrega sobre a própria votação não inclui a data do encerramento dela.
- A visão não entrega colunas de auditoria (por exemplo, a hora em que a sessão terminou).
- **Campos de resultado:** aprovação, placar, descrição oficial e tudo que é derivado deles. Nunca entram na previsão da própria votação. Isso inclui a classe do objeto lida da descrição: a redação desse texto muda conforme o desfecho (decisão D-012).
- Os textos de abertura da votação e de última apresentação na proposição entram para a própria votação quando o registro é anterior ao corte. Como histórico de outras votações, só depois de elas encerrarem: antes disso, a ligação entre o registro e a votação revelaria a pauta futura.
- **Objeto da votação:** a base identifica, por regra e só com registros anteriores ao voto, se a votação é sobre texto-base, emenda, destaque ou requerimento. Essa identificação entra como qualquer outra linha: só quando toda a evidência usada é anterior ao corte. Na prática existe em 97% das votações em H2. A identificação que usa a descrição do resultado serve de régua: a visão não a entrega nem como histórico.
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

- A divisão é pelo dia da sessão. Votações do mesmo dia ficam do mesmo lado.
- Dentro de cada teste, as variáveis são recalculadas a cada votação, só com o passado. A cadência de reajuste dos parâmetros é escolhida no desenvolvimento e congelada.
- A prova é aberta uma única vez, com o método congelado em commit. O código só monta a prova se `docs/abertura-da-prova.md` estiver versionado no Git, tiver entrado em um único commit, citar um commit do histórico, e nada do que está versionado tiver mudado desde então, fora documentos, relatórios, registro, manifestos e o `README.md`. Este protocolo e os registros dos ciclos (`docs/ciclos/`) contam como método: não mudam depois do congelamento.
- As tabelas do período lacrado não ficam em disco. São montadas em memória na auditoria estrutural e na abertura.
- Antes de abrir, o programa confere os arquivos brutos com o manifesto do commit congelado e as bibliotecas instaladas com `requirements.txt`. Qualquer diferença impede a abertura, sem gastá-la.
- A abertura fica anotada antes de qualquer leitura do período lacrado: o programa grava `relatorios/prova-aberta.json` e o põe em um commit só dele. A partir desse commit a prova conta como aberta, mesmo que o programa falhe. Cada tentativa fica anotada: o começo sempre; o que deixou em disco, quando o programa consegue anotar a falha. O commit da marca é enviado ao repositório remoto assim que existe, por quem opera a abertura.
- Antes de abrir, o programa confere também que o commit congelado traz o ensaio no desenvolvimento gerado pelo próprio método congelado, sem alteração pendente. Sem isso nenhuma correção poderia ser aceita depois (seção 8.1).
- Ao terminar, o programa põe `relatorios/prova.json` e a marca, com o SHA-256 do resultado e das previsões, em um commit. Com o resultado em commit não há repetição nem correção.
- As previsões da prova trazem o voto de cada deputado. Ficam em disco, fora do Git, na máquina em que a prova rodar, e só são gravadas depois de os três horizontes terminarem.
- **Já visto do período lacrado:**
  - Na sondagem inicial: contagens, taxa de Sim e acerto das regras de orientação por ano. Esses números saíram do README.
  - Na etapa de base: só estrutura. Nomes de colunas, contagens, chaves, reconciliação de placar, horários, cobertura de campos, nomes das bancadas, origem da orientação e tamanho do universo em exercício.
  - Na busca por uma segunda fonte de votos: um agente viu na tela, em respostas de um serviço da Câmara que devolve todas as votações de uma proposição, a data, a hora e o título de 10 votações de setembro de 2025 e o resumo de uma votação de 16/07/2025, com o placar. Não viu voto individual. O filtro que descarta 2025 em diante antes de qualquer leitura foi criado em seguida.
  - Na preparação da abertura (29/12/2026): contagem de linhas de orientação e de linhas com o campo vazio, por ano, tipo e nome de bancada. Motivo: em 2025, 60,5% dos votos ficam sem orientação do partido, contra 1,8% a 6,8% por ano em 2019–2024, e era preciso saber se o vazio vinha da fonte ou da base. Vem da fonte: as linhas dos blocos existem e chegam sem valor (535 de 761 em 2025; 59 de 1.138 em 2023–2024). Nenhum valor de orientação e nenhum voto foram lidos.
  - Nenhuma regra simples e nenhum modelo foram ajustados ou medidos nele.

## 6. Regras simples a vencer

| Nº  | Regra                                                        | Horizonte |
| --- | ------------------------------------------------------------ | --------- |
| 1   | Taxa de Sim do período anterior                              | H1        |
| 2   | Histórico do deputado                                        | H1        |
| 3   | Histórico do partido por tipo de proposição                  | H1        |
| 4   | Alinhamento do deputado nas votações anteriores do mesmo dia | H2        |
| 5   | Seguir a orientação do Governo                               | H3        |
| 6   | Seguir a orientação do partido, federação ou bloco           | H3        |

- **Toda regra emite probabilidade, e não resposta seca.** Cada regra separa os votos em grupos (por exemplo: "a orientação que vale para o partido é Sim"). A probabilidade de Sim de um grupo é a frequência de Sim desse grupo no treino, somando 1 Sim e 1 Não para evitar 0 e 1. Não há outro parâmetro. Assim um modelo não vence só por ser calibrado.
- Quando o sinal da regra não existe para um voto (o partido não orientou, o deputado não tem histórico), vale a regra de número imediatamente menor.
- A tabela que diz quais partidos cada bloco ou federação cobre faz parte da base. Regras e modelos usam a mesma.
- Precedência da orientação: linha do próprio partido, depois federação, depois bloco. Partido com linha própria vazia não orientou; não herda do bloco.
- A regra 3 usa o tipo da proposição afetada, que é premissa. Não usa a descrição do resultado.

### 6.1 Grupos de cada regra

A tabela acima diz o nome de cada regra, mas não como ela separa os votos em grupos. Sem isso a regra não tem como ser medida. A definição abaixo foi escrita e aprovada pelo responsável em 28/12/2026, **antes de qualquer medida** de qualquer regra na base real (decisão D-064).

| Nº | Grupo de cada deputado | Quando não há sinal |
| --- | --- | --- |
| 1 | Um grupo só, com todos | Nunca |
| 2 | Faixa da taxa de Sim do deputado nos votos Sim ou Não que ele deu em votações já encerradas | Menos de 20 votos anteriores |
| 3 | Faixa da taxa de Sim do partido atual do deputado, nas votações já encerradas sobre proposição do mesmo tipo | Menos de 20 votos do partido nesse tipo, ou votação sem tipo |
| 4 | O que o deputado fez na última votação do mesmo dia já encerrada: Sim, Não, outro registro ou sem voto | Nenhuma votação do mesmo dia encerrou antes desta abrir |
| 5 | A orientação do Governo para a votação: Sim ou Não | O Governo não orientou, ou orientou outra coisa |
| 6 | A orientação que vale para o partido do deputado, pela precedência partido, federação, bloco: Sim ou Não | Nenhuma orientação vale, ou ela não é Sim nem Não |

- **Faixas:** dez faixas de dez pontos percentuais (0 a 10%, 10 a 20%, e assim por diante).
- **Os números 10 e 20 são fixos.** Foram escolhidos por convenção, antes de qualquer medida, e não são ajustados.
- **Regra 4:** o protocolo diz "alinhamento nas votações anteriores do mesmo dia". Em H2 a orientação da própria votação não é conhecida, e por isso alinhamento a uma orientação não dá direção para o voto. A leitura adotada é a continuidade do próprio deputado no dia.
- Em toda regra, "votação já encerrada" é o que a visão do horizonte entrega.
- **Descida:** quando a regra não tem sinal, ou o grupo não apareceu no treino com algum Sim ou Não, vale a regra de número imediatamente menor. Por isso a definição das regras 2, 3 e 4 afeta todas, menos a 1.
- **Partido atual:** o do último evento de mandato público no corte. Deputado sem partido não tem sinal nas regras 3 e 6.
- **Histórico do partido (regra 3):** votos de quem estava no partido no momento de cada voto. Sigla nova ou renomeada começa do zero.
- **Faixa:** inclui o limite de baixo e exclui o de cima; a última inclui 100%. O mínimo de 20 conta só votos Sim e Não, e com exatamente 20 há sinal.
- **Regra 4:** "última" é a que encerrou por último. "Outro registro" é qualquer linha que não seja Sim nem Não; "sem voto" é não ter linha.
- **Contagem no treino:** cada regra conta só os deputados a quem ela mesma deu sinal.

### 6.2 Regra 7, "lado do Governo": régua adicional de H1 e H2

**Acrescentada depois de vistas as medidas das seis regras no desenvolvimento** (decisão D-065). As seis ficam perto do acaso em H1 e H2, e vencer uma régua assim prova pouco. A regra 7 só pode dificultar a vida do modelo: ela se soma às seis, e a melhor regra de cada horizonte continua sendo a de menor log loss. A definição abaixo foi escrita antes de a regra 7 ser medida.

O grupo de cada deputado é a combinação de:

1. **Alinhamento do partido atual ao Governo:** parcela dos votos Sim ou Não do partido iguais à orientação do Governo, nas votações já encerradas em que o Governo orientou Sim ou Não, contando só o mandato presidencial em curso. Dez faixas de dez pontos e mínimo de 20 votos, como na seção 6.1.
2. **Origem da proposição:** Executivo; deputado de partido com alinhamento de 50% ou mais; deputado de partido abaixo disso; outra ou desconhecida. Vale o primeiro autor.
3. **Só a partir de H2, o objeto da votação:** texto-base, emenda, destaque, requerimento, outro ou não identificado, como a base o identifica antes do voto.

- Sem sinal (partido sem 20 votos no mandato, deputado sem partido) ou grupo que não apareceu no treino: vale a regra 3 em H1 e a regra 4 em H2 e H3. A regra 7 não desce para as regras 5 e 6, e estas não descem para ela: as seis regras ficam exatamente como foram medidas.
- Os mandatos presidenciais vêm de `lab/referencia/mandatos_presidenciais.csv`.
- A regra 7 é medida nos três horizontes. Em H3 ela não usa a orientação da própria votação.
- **Leituras fixadas na implementação, antes de qualquer medida:**
  - Mandato em curso é o que contém o dia da sessão prevista; só contam votações passadas dentro dele. No começo de um mandato a regra não tem sinal até o partido somar 20 votos.
  - Votos do partido são os de quem estava nele no momento do voto, como na regra 3.
  - Primeiro autor é o signatário de ordem 1. Se a linha dele não é pública no corte, a origem é desconhecida.
  - Executivo é o autor do tipo "Órgão do Poder Executivo".
  - O partido do deputado autor é o que consta na autoria, isto é, o de quando assinou. Se esse partido tem menos de 20 votos no mandato, a origem é desconhecida. Alinhamento de exatamente 50% conta como alinhado.
  - "Outra ou desconhecida" é um grupo só: Senado, comissões, Mesa, tribunais e proposição sem autor na visão.
  - O objeto tem seis valores: texto-base, emenda, destaque, requerimento, outro e não identificado.

### 6.4 Regra 8, "orientação e afinidade": régua adicional de H3

**Acrescentada depois de visto o resultado do ciclo 1 no desenvolvimento** (decisão D-072). A regra 6 só olha a orientação do próprio partido, e o modelo de árvores usa a de todas as bancadas; parte do ganho do modelo media essa diferença. A regra 8 só pode dificultar a vida do modelo. O revisor do ciclo 1 já a mediu no desenvolvimento antes de ela entrar no protocolo (log loss de 0,227 e 0,287): ao contrário das regras 1 a 7, ela não foi definida às cegas.

O grupo de cada deputado é a combinação de:

1. **A orientação que vale para o partido dele:** Sim, Não ou sem direção (Liberado, Obstrução ou nenhuma).
2. **A faixa da afinidade dele** com as bancadas que orientaram a votação: dez faixas iguais entre -1 e 1. A afinidade é a variável `afinidade` do contrato dos modelos, com a mesma definição.

- São até 30 grupos. Sem afinidade (menos de 20 votos em comum no mandato, ou nenhuma bancada orientou Sim ou Não) ou com grupo que não apareceu no treino, vale a regra 6.
- A regra 8 só existe em H3. As regras 1 a 7 ficam exatamente como foram medidas.
- **Leituras fixadas na implementação, antes de a regra 8 ser medida pelo código do projeto:** a faixa inclui o limite de baixo e exclui o de cima, e a última inclui o 1; a posição na escala de faixas é arredondada na nona casa, para o erro de ponto flutuante não trocar a faixa; deputado sem partido, ou de partido com a linha própria vazia, entra como "sem direção"; quando a regra 6 também não responde, a descida segue a escada normal.
- O `modelo-regras` do ciclo 1 não recebe a regra 8 como entrada: ele combina as regras que existiam quando o ciclo foi registrado.

### 6.3 Modelos e ciclos de modelagem

- Um modelo usa só as variáveis do contrato (`lab/contrato_dos_modelos.py`), calculadas pela visão de cada votação. Variável nova entra no contrato antes de ser usada.
- **Ciclo de modelagem:** um conjunto de candidatos, com variáveis e parâmetros, escrito em `docs/ciclos/ciclo-<n>.md` antes de qualquer medida. O resultado sai em `relatorios/ciclo-<n>.json`.
- **Ganho de um ciclo:** algum candidato vence a melhor regra do horizonte nas duas rodadas do desenvolvimento, em pelo menos um horizonte. É o que a parada 2 conta.
- Cada ciclo é revisto por um revisor independente antes do seguinte.

## 7. Medidas

- **Principal:** log loss.
- **Apoio:** Brier, curva e erro de calibração, acurácia.
- **Erro de calibração:** média, em 10 faixas com a mesma quantidade de votos, da distância entre a probabilidade prevista e a frequência observada.
- **Recortes, todos definidos pelo que se sabe antes do voto:** ano, partido, tipo de proposição, origem da orientação (partido, federação, bloco, nenhuma).
- **Recortes descritivos, definidos pelo resultado:** votações disputadas (40% a 60% de Sim). Servem para entender o erro e não entram no critério de sucesso.
- **Divergência como evento (H3):** entre os votos Sim ou Não que têm orientação Sim ou Não, o evento é "votou diferente da orientação". Ele é avaliado sobre todos esses votos, com log loss e Brier da probabilidade de divergir. Não se mede acerto só dentro dos votos que divergiram: esse grupo é definido pelo próprio resultado.
- **Divergência, ordenação (H3, descritiva):** os votos com orientação Sim ou Não são ordenados da maior para a menor probabilidade prevista de divergir. Mede-se a proporção de divergências reais em três cortes do topo dessa ordem: os N primeiros, sendo N o número de divergências que ocorreram; o 1% do topo; e os 10% do topo. Cada proporção aparece ao lado da taxa geral de divergência. Votos empatados na probabilidade que atravessam o corte contam em proporção. Não tem intervalo e não entra no veredito. Foi definida na versão 1.9, antes de ser medida em qualquer base, para responder a uma pergunta de uso: quem o método aponta como provável dissidente diverge de fato?
- **Placar:** erro absoluto no número de Sim e cobertura do intervalo.
- **Incerteza:** intervalo de 95% por reamostragem de dias de votação.

## 8. Sucesso e parada

**Comparação, por horizonte:** na prova lacrada, o modelo congelado contra a melhor regra simples do mesmo horizonte. A melhor regra é a de menor log loss na própria prova, o que favorece as regras.

| Veredito                     | Condição                                                                                                  |
| ---------------------------- | --------------------------------------------------------------------------------------------------------- |
| **Vence com relevância**     | O intervalo de 95% da diferença de log loss exclui zero, a redução é de pelo menos 5% e a calibração não piora |
| **Vence sem relevância**     | O intervalo exclui zero, mas a redução é menor que 5%, ou a calibração piora                               |
| **Não vence**                | O intervalo inclui zero ou favorece a regra                                                               |

- "A calibração não piora": o erro de calibração do modelo é no máximo o da melhor regra mais 0,01.
- São três horizontes e três comparações, sem correção para comparações múltiplas. O relatório mostra as três.
- Qualquer que seja o veredito, é ele que se publica.
- O veredito de H3 é o geral. O relatório traz também H3 por origem da orientação e por ano, porque em 2025 a maior parte dos votos não tem orientação do partido (seção 5 e decisão D-075). Essas leituras não mudam o veredito.

**Parada:**

1. A base não reconcilia com a fonte: a contagem de votos difere do placar oficial em mais de **3%** das votações, contando as que a fonte publica com placar e sem nenhum voto individual.
   - Medido com a base corrigida pela segunda fonte: **0,70% no desenvolvimento e 0,82% na prova**. A medida conta as votações da base em que a contagem difere do placar e as votações válidas que não estão na base (sem voto individual em nenhuma fonte, ou só na segunda fonte e com quórum).
   - Contando também as votações sem quórum que só a segunda fonte tem, que não produziram resultado: 0,97% e 1,31%.
   - Limite do que foi verificado: na numeração do painel de votação de 2019–2024 há 210 números que não aparecem em nenhuma sessão varrida.
   - Antes da correção: 1,52% e 0,82%.
   - O limite original era 1%. Com ele a parada foi acionada em 28/12/2026, por causa de 16 votações nominais de 2019–2024 que os arquivos entregam sem os votos. O responsável elevou o limite para 3% no mesmo dia (decisão D-027). Horas depois os votos foram achados nas páginas de votação do portal da Câmara (decisão D-037).
   - **Ressalva:** o limite foi mudado depois de ver o número. Com a correção, a medida fica abaixo também do limite original, por margem pequena na prova; consultado, o responsável manteve os 3%.
2. Dois ciclos seguidos de modelagem sem ganho no desenvolvimento: o trabalho segue para a prova com o que existe.
3. Vazamento descoberto depois de aberta a prova: o resultado é publicado como contaminado.

### 8.1 Falha depois da abertura

Regra escrita antes da abertura e aprovada pelo responsável (decisões D-077 e D-079). Em todos os casos, ninguém lê previsão nem medida da prova antes de o problema estar registrado em `docs/decisoes.md`.

| Caso | O que se faz | Como se publica |
| --- | --- | --- |
| **A. Falha de ambiente** (memória, disco, processo interrompido) | Repete-se o mesmo comando, com o mesmo commit congelado, os mesmos dados e as mesmas versões. O programa confere os três | Resultado normal. As tentativas ficam no relatório |
| **B. Defeito de código que impede o programa de terminar** | Correção mínima, que não muda regra, variável, parâmetro, modelo nem medida. Um revisor independente lê a diferença e refaz o ensaio. Um segundo registro, `docs/abertura-da-prova-correcao.md`, cita o commit congelado original, o commit corrigido e o relatório do revisor. Só é aceita uma correção | Com a ressalva de abertura em duas etapas, a lista dos arquivos corrigidos e o relatório do revisor |
| **C. A correção muda o método, ou alguém viu previsão ou medida da prova antes de corrigir** | A prova não pode ser refeita como prova | Como contaminado |
| **D. Defeito achado depois de o resultado existir** | O resultado original não é apagado nem substituído | O original e, ao lado, o corrigido, marcado como posterior |
| **E. Segundo defeito de código, ou defeito em `lab/lacre.py`** | Não há segunda correção, e uma correção não pode tocar no lacre | Publica-se que a prova foi aberta e não produziu resultado válido. Qualquer número obtido depois sai como contaminado |

**O que o programa confere no caso B.** Ele só aceita o segundo registro se:

- o registro entrou em um único commit, cita o commit congelado do primeiro registro e um commit corrigido que descende dele;
- a correção muda algum arquivo do método e não toca em `lab/lacre.py`, neste protocolo nem nos registros dos ciclos;
- o relatório do revisor citado está versionado;
- não há resultado da prova, em disco ou em commit;
- a última tentativa feita com o método congelado não chegou ao fim: ou tem a falha anotada, ou foi interrompida sem desfecho (processo morto);
- o ensaio do commit corrigido é igual, medida a medida, ao do commit congelado.

**O que cabe ao revisor, porque o programa não vê.** Que a correção é mínima. Que ela não muda o que só existe na prova e por isso não aparece no ensaio: os períodos de treino e de teste da prova, o modelo de cada horizonte e os parâmetros. Que o ensaio foi de fato refeito no commit corrigido. Que o defeito era de código, e não de ambiente.

## 9. Vazamento

- Código de variável, de regra e de modelo recebe uma visão "até o corte". Não recebe as tabelas inteiras.
- Campos de resultado nunca entram na previsão da própria votação.
- **Teste por envenenamento:** para cada variável, o teste adultera todas as colunas de tudo que só ficou público do corte em diante, apaga metade dessas linhas e confere que o valor da variável não muda. Ele é aplicado a 20 funções que trapaceiam de modos diferentes, para provar que pega todas.
- **Teste de datas:** o envenenamento não vê data pública errada. Por isso outro teste confere, coluna a coluna, que nenhuma data entregue pela visão é posterior à data pública da linha.
- Votações do mesmo dia nunca ficam em lados opostos de um corte de treino e teste.
- Por padrão o código nem lê os arquivos de 2025–2026. Um teste percorre todo o código e acusa qualquer módulo fora da construção da base que use uma função de leitura de arquivo bruto ou da prova. É alarme, não cofre: os arquivos brutos estão no disco.
- Modelo de linguagem não prevê nem pontua votação passada.

## 10. Diferenças em relação ao documento-base

| Documento-base                                    | Este protocolo                           | Motivo                                                                           |
| ------------------------------------------------- | ---------------------------------------- | -------------------------------------------------------------------------------- |
| Modo estrito como padrão                          | Modo reconstruído                        | Não há captura anterior a 28/12/2026                                             |
| Cortes de 7 dias, 72h e 24h                       | H1, H2 e H3                              | 83% das votações não são a primeira do dia; a orientação não tem horário         |
| Classes Sim, Não, Abstenção, Obstrução e Ausência | Voto e participação em modelos separados | Abstenção é 0,2%; sem registro é cerca de 21% e depende do universo em exercício |
| Orientação como bloco de variáveis (E4)           | Só em H3                                 | Ela não existe antes da votação                                                  |
| PostgreSQL, API e interface no primeiro ciclo     | Arquivos, linha de comando e relatório   | Qualquer pessoa reproduz sem conta nem servidor                                  |
| Sem meta de desempenho                            | Critério relativo às regras simples      | Sem critério prévio, qualquer número vira sucesso                                |
| Características da votação como variável          | Só a proposição afetada e o tipo dela    | A descrição oficial é escrita depois do voto e muda com o desfecho               |

## 11. Mudanças desde o rascunho

| Versão | Data       | Mudança                                                                                                   | Origem                          |
| ------ | ---------- | --------------------------------------------------------------------------------------------------------- | ------------------------------- |
| 1.0    | 28/12/2026 | Regras simples passam a emitir probabilidade calibrada no treino (seção 6)                                | Ajuste aprovado no Portão 1     |
| 1.0    | 28/12/2026 | Limite numérico para calibração e ganho mínimo de 5% (seção 8). Os dois números foram propostos pelo coordenador | Ajuste aprovado no Portão 1     |
| 1.0    | 28/12/2026 | "Votos que divergem" deixa de ser recorte e vira evento avaliado sobre todos os votos com orientação (seção 7) | Ajuste aprovado no Portão 1     |
| 1.0    | 28/12/2026 | Tabela de blocos e federações faz parte da base (seção 6)                                                 | Ajuste aprovado no Portão 1     |
| 1.0    | 28/12/2026 | Cortes definidos por instante; encerramento definido; premissa reduzida a dia, proposição e tipo (seção 3) | Etapa de base, decisões D-009 a D-012 |
| 1.0    | 28/12/2026 | Votação elegível (seção 2)                                                                                | Etapa de base, decisão D-013    |
| 1.0    | 28/12/2026 | Participação confirmada como alvo secundário (seção 2)                                                    | Portão 1 e etapa de base, D-014 |
| 1.1    | 28/12/2026 | Sessão, horário e posição no dia saem de H1; colunas de auditoria saem da visão (seção 3)                 | Revisão da base, achados 2 e 3  |
| 1.1    | 28/12/2026 | Registro prévio só vira histórico depois de a votação encerrar (seção 3)                                  | Teste de datas, D-023           |
| 1.1    | 28/12/2026 | Votos repetidos tornam a votação não elegível; não elegíveis saem do histórico (seção 2)                  | Revisão da base, achados 9 e 10 |
| 1.1    | 28/12/2026 | Linha própria vazia não herda orientação do bloco (seção 6)                                               | Revisão da base, achado 8       |
| 1.1    | 28/12/2026 | Lacre mais rígido; prova fora do disco; teste de datas (seções 5 e 9)                                     | Revisão da base, achados 4 a 7  |
| 1.1    | 28/12/2026 | Parada 1 acionada: a medida passa a contar votações que a fonte entrega sem voto individual (seção 8)     | Revisão da base, achado 1       |
| 1.2    | 28/12/2026 | Objeto da votação identificado só com registros anteriores ao voto passa a existir como entrada (seção 3) | Lacuna 1 do roteiro, D-035      |
| 1.2    | 28/12/2026 | Votos, orientações e horário de abertura corrigidos pelas páginas de votação do portal, por regra igual dos dois lados do lacre (seções 3 e 8) | Segunda fonte, D-037 a D-039    |
| 1.7    | 29/12/2026 | Regra 8, "orientação e afinidade", como régua adicional de H3 (seção 6.4). Mudança feita depois de ver o resultado do ciclo 1; só endurece a régua | Revisão do ciclo 1; aprovação do responsável, D-072 |
| 1.8    | 29/12/2026 | Registro de mais uma leitura estrutural do período lacrado: linhas de orientação vazias por bancada (seção 5) | Revisão do programa da prova, achado 8; D-075 |
| 1.8    | 29/12/2026 | Lacre: o protocolo e os registros dos ciclos passam a contar como método; alteração que o Git foi configurado para não mostrar impede a abertura (seção 5) | Revisão do programa da prova, achados 10 e 11; D-076 |
| 1.9    | 29/12/2026 | Regra de falha depois da abertura (seção 8.1); abertura anotada em commit, conferência de dados e de bibliotecas, previsões fora do Git (seção 5); leituras de H3 por origem da orientação e por ano (seção 8); medida descritiva de ordenação da divergência (seção 7) | Revisão do programa da prova, achados 1 a 8; aprovação do responsável, D-077 |
| 1.10   | 30/12/2026 | Regra de falha: caso E para um segundo defeito ou defeito no lacre; a correção não toca no lacre e cita o revisor; processo interrompido conta como falha; o que o programa confere e o que cabe ao revisor (seção 8.1). O resultado entra em commit ao terminar; o ensaio do commit congelado é conferido antes de abrir; a marca é enviada ao remoto assim que existe (seção 5) | Segunda revisão do programa da prova, achados 1 a 7; D-079 |
| 1.6    | 29/12/2026 | Ciclo de modelagem e ganho de um ciclo (seção 6.3) | Início da etapa de modelos, D-069 |
| 1.5    | 29/12/2026 | Regra 7, "lado do Governo", como régua adicional (seção 6.2). Mudança feita depois de ver resultados do desenvolvimento; só endurece a régua | Revisão da medição das regras; aprovação do responsável, D-065 |
| 1.4    | 28/12/2026 | Grupos de cada regra simples, com as leituras de borda (seção 6.1) | Aprovação do responsável, D-064 |
| 1.3    | 28/12/2026 | A visão entrega o catálogo de votações passadas; em H1 não entrega nada da própria votação além da premissa; a data do encerramento sai das entregas; a régua do objeto sai da visão (seção 3) | Revisões 2 e 3, D-041, D-048 a D-050 |
| 1.3    | 28/12/2026 | Lacre: registro em um único commit; método é tudo que está versionado, menos documentos e relatórios (seção 5) | Revisão 2, D-052 |
| 1.2    | 28/12/2026 | Limite da parada 1 elevado de 1% para 3%, depois de a medida dar 1,52% (seção 8)                          | Decisão do responsável, D-027   |
