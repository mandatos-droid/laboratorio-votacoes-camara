# Ciclos do laboratório

Cada ciclo é um arquivo, `ciclos/ciclo-<n>.toml`, a partir do 2. Ele diz o que se quer saber e o que será testado. O programa lê o arquivo, ajusta os candidatos nas três rodadas, mede e grava `relatorios/ciclo-<n>.json`. O ciclo 1 é de antes: o registro dele é `docs/ciclos/ciclo-1.md`.

As regras do ciclo estão em `docs/protocolo-2.md`, seção 3. As formas estão em `lab/contrato_do_laboratorio.py`.

## Regras

- **O registro vem antes.** O arquivo entra em commit, aprovado pelo responsável, antes de qualquer execução.
- **O registro não muda.** Mudou, é outro ciclo, com outro número. O programa recusa arquivo tocado por mais de um commit, e recusa repetir um ciclo cujo registro mudou desde uma execução que falhou.
- **O registro é público antes de rodar.** O commit dele tem de estar em um ramo remoto do clone.
- **O código também está em commit.** O programa recusa alteração fora de commit no que decide os números (`CODIGO_DO_LABORATORIO`, no contrato). Recusa também código solto, que o Git não rastreia, na raiz ou em `lab`.
- **Um ciclo se mede uma vez, em qualquer clone.** A pasta `dados/previsoes/<captura>/ciclo-<n>/` é a trava. O programa a cria antes de ler dado, com o arquivo `execucao.json`, que diz quem a criou. Se ela já existe, ele recusa. Execução que falhou pode ser repetida.
- **O livro e os resultados andam juntos.** O livro em commit tem de ser o começo do livro em disco. Os ciclos com resultado e os ciclos concluídos no livro têm de ser os mesmos. Se não forem, o programa recusa.
- **Poucos dias, sem veredito.** Se o recorte tem menos de 30 dias de votação em uma rodada, as medidas saem, mas essa rodada não tem veredito. Sem veredito em uma rodada, não há ganho no horizonte.
- **Todo candidato aparece.** O resultado traz todos, nas três rodadas, com ou sem ganho.
- **Ganho em recorte vale só para o recorte.** Ele não muda o campeão. Para isso, o método inteiro (o candidato no recorte e o campeão no resto) é registrado em outro ciclo e tem de vencer no teste inteiro.
- **Ganho não é resultado.** Ele só conta depois da revisão independente, e só a segunda prova confirma.

Estas recusas são um alarme contra o engano. Não são um cofre: quem quiser contorná-las consegue.

## Campos

Nome de campo errado é recusado: não vira valor padrão. Nada aqui tem padrão escondido, salvo o que a tabela diz.

| Campo | Obrigatório | O que é |
| --- | --- | --- |
| `numero` | sim | O número do ciclo, igual ao do nome do arquivo |
| `pergunta` | sim | O que o responsável quer saber, em uma frase |
| `o_que_se_espera` | sim | O resultado que confirmaria a hipótese, escrito antes de medir |
| `ressalvas` | sim | O que já se sabia antes de medir e limita a leitura do resultado. Sem nada a dizer, escreva `"nenhuma"` |
| `alvo` | sim | `"voto"`, `"participacao"` ou `"placar"`. O que muda nos dois últimos está em "Alvo de participação" e "Alvo do placar" |
| `horizontes` | sim | Um ou mais de `"H1"`, `"H2"`, `"H3"` |
| `descricoes` | não | Variáveis categóricas pelas quais o resultado também é descrito. Cada uma tem de existir em pelo menos um horizonte do ciclo, e é descrita só nos horizontes em que existe. Não valem para o ganho |
| `[recorte]` | não | Onde o ciclo é medido. Sem ele, valem todas as linhas do teste |
| `[[candidatos]]` | sim | De um a quatro |

Em `[recorte]`:

| Campo | Obrigatório | O que é |
| --- | --- | --- |
| `variavel` | sim | Variável categórica do contrato dos modelos, que exista em todos os horizontes do ciclo |
| `valores` | sim | Os valores que entram. Linha sem valor se pede com `"ausente"` |

Em cada `[[candidatos]]`:

| Campo | Obrigatório | O que é |
| --- | --- | --- |
| `nome` | sim | Letras minúsculas, números e hífen. Não pode ser o nome do campeão nem, no alvo de participação, o de uma regra P (`regra-p1`) |
| `familia` | sim | `"regras"` (regressão sobre as regras simples) ou `"arvores"` |
| `entradas` | sim | `"todas"`, ou uma lista. Em `regras`, números de regra (no alvo de participação, das regras P: 1 a 5); em `arvores`, nomes de variável. Em cada horizonte valem as que existem nele |
| `parametros` | sim | Todos os da família, dentro das faixas abaixo. `regras`: `c`. `arvores`: `taxa_de_aprendizado`, `arvores`, `folhas`, `minimo_por_folha` |
| `sem` | não | Entradas a tirar. Padrão: nenhuma |
| `treino` | não | `"tudo"` (padrão) ou `"recorte"`: ajusta só com as linhas de treino do recorte. Em `regras`, só a regressão, na segunda metade do treino, fica no recorte: as regras continuam contadas com todas as linhas da primeira metade |
| `separado_por` | não | Variável categórica. Ajusta um modelo para cada valor dela, e um geral para os demais |
| `minimo_por_grupo` | com `separado_por` | Votos de treino que um valor precisa ter para ganhar modelo próprio |

Faixas dos parâmetros, com as duas pontas:

| Parâmetro | De | Até |
| --- | --- | --- |
| `c` | 0,0001 | 10.000 |
| `taxa_de_aprendizado` | 0,001 | 1 |
| `arvores` | 1 | 5.000 |
| `folhas` | 2 | 1.024 |
| `minimo_por_folha` | 1 | 100.000 |

Dois candidatos iguais em tudo, menos no nome, são recusados.

Três detalhes de `separado_por`:

- Na família `regras`, os votos contados são os da segunda metade do treino, onde a regressão é ajustada.
- Valor com votos só Sim, ou só Não, não tem o que ajustar e fica com o modelo geral. O resultado diz quais foram.
- Linha sem valor (`"ausente"`) fica sempre com o modelo geral.

## Alvo de participação

Com `alvo = "participacao"`, o ciclo prevê se o deputado em exercício registra Sim ou Não. Quem se absteve, obstruiu, votou pelo Artigo 17 ou não tem registro conta como "não registrou". A definição está em `docs/protocolo-2.md`, seção 4.1.

`make participacao` vem antes do primeiro ciclo. Ele mede as regras P1 a P5, grava as previsões delas em `dados/previsoes/<captura>/participacao/` e escreve `relatorios/regras-de-participacao.json`, que tem de estar em commit. Sem isso, o ciclo falha.

O que muda no ciclo:

- **Linhas.** Todas as do período contam, no treino e no teste: cada deputado em exercício em cada votação. O mínimo de 30 dias conta dias com linha, e `minimo_por_grupo` conta linhas de treino.
- **Família `regras`.** `entradas` são números das regras P. H1 tem 1 e 2; H2 tem 1 a 3; H3 tem 1 a 5.
- **Sem campeão.** A referência é a melhor regra P. No resultado, o que fala do campeão sai nulo.
- **Conferências.** As regras P gravadas são comparadas com o relatório delas e refeitas com as variáveis. As árvores do ciclo 1 continuam a ser refeitas, no alvo do voto, quando o ciclo tem candidato de árvores.
- **Previsões.** A coluna da probabilidade é `p_registra`, e não `p_sim`.
- **Medidas.** Têm os nomes das do voto: `votos` são linhas, e `taxa_de_sim` é a taxa de registro. Divergência, placar e votações disputadas ficam de fora.

O resto vale igual: registro, trava, livro, recorte, `treino`, `separado_por`, `descricoes` e `--fechar`. Para ler à parte as linhas em que o partido está em obstrução, use `descricoes = ["orientacao_do_partido"]`. O ciclo pode ter outros horizontes: a descrição sai só em H3, onde a variável existe.

## Exemplo

É só um exemplo de formato. Não é um ciclo registrado.

```toml
numero = 99
pergunta = "Quando o partido não orienta, dá para prever o voto melhor que a regra 8?"
o_que_se_espera = "O candidato vence a referência nas três rodadas, só nos votos sem orientação do partido."
ressalvas = "A primeira prova já mostrou, nestes votos de 2025 e 2026, o campeão à frente da regra 8."
alvo = "voto"
horizontes = ["H3"]
descricoes = ["partido"]

[recorte]
variavel = "origem_da_orientacao"
valores = ["nenhuma"]

[[candidatos]]
nome = "arvores-no-recorte"
familia = "arvores"
entradas = "todas"
sem = ["orientacao_do_partido", "origem_da_orientacao"]
treino = "recorte"

[candidatos.parametros]
taxa_de_aprendizado = 0.1
arvores = 200
folhas = 31
minimo_por_folha = 50

[[candidatos]]
nome = "regras-por-tipo"
familia = "regras"
entradas = [1, 2, 3, 4, 7, 8]
separado_por = "tipo_proposicao"
minimo_por_grupo = 5000

[candidatos.parametros]
c = 1.0
```

## Alvo do placar

Com `alvo = "placar"`, o ciclo prevê quantos votos Sim a votação terá, com um intervalo que deve conter o placar real em 95% das votações. A unidade é a votação, e não o deputado. A definição está em `docs/protocolo-2.md`, seção 4.2.

O ponto é o mesmo para todos: a soma, sobre os deputados em exercício, da probabilidade de registrar voto vezes a de votar Sim. A primeira é a da regra P de número mais alto do horizonte (P2 em H1, P3 em H2, P5 em H3). A segunda é a do campeão do voto. O candidato é só o modo de tirar o tamanho do intervalo.

O ciclo também precisa de `make participacao` antes, com `relatorios/regras-de-participacao.json` em commit.

Cada `[[candidatos]]` traz três campos, e só eles:

| Campo | Obrigatório | O que é |
| --- | --- | --- |
| `nome` | sim | Letras minúsculas, números e hífen. Não pode ser o nome do campeão nem `independente` ou `sem-modelo`, que são os das referências |
| `familia` | sim | `"conforme"`, `"conforme-escalado"` ou `"conforme-por-faixa"` |
| `parametros` | sim | `{}` nas duas primeiras. Em `conforme-por-faixa`, `minimo_por_faixa`: inteiro de 20 a 10.000. Com menos de 20 votações, o intervalo de 95% não tem de onde sair |

Os campos `entradas`, `sem`, `treino`, `separado_por` e `minimo_por_grupo` não existem neste alvo. `[recorte]` e `descricoes` também não. Se vierem, mesmo vazios, o registro é recusado.

As três famílias tiram o tamanho do intervalo dos erros em votações de calibração:

| Família | Tamanho do intervalo |
| --- | --- |
| `conforme` | O mesmo número de votos para cima e para baixo em toda votação |
| `conforme-escalado` | Cresce com a incerteza da votação: a raiz da soma de q vezes (1 − q), em que q é a probabilidade de o deputado votar Sim |
| `conforme-por-faixa` | Um para cada faixa da parcela de Sim prevista: menos de 1/3, de 1/3 a 2/3, 2/3 ou mais. Faixa com menos de `minimo_por_faixa` votações de calibração usa o de todas |

O que muda no ciclo:

- **Calibração.** O treino é partido pelo dia do meio. Modelo e regra ajustados na primeira metade preveem a segunda, e os erros nela dão o tamanho do intervalo. Depois os dois são ajustados no treino inteiro e preveem o teste.
- **Duas referências.** `independente` supõe votos independentes. É estreita de propósito: já se sabia que cobre pouco, e vencê-la sozinha não quer dizer nada. `sem-modelo` é o mesmo intervalo para toda votação de teste: do quantil de 2,5% ao de 97,5% do placar real nas votações do treino inteiro. O ponto dela é a mediana do placar no treino, e só serve ao erro do ponto.
- **Referência a vencer.** Em cada rodada e horizonte, a de menor escore no teste. No empate, a `sem-modelo`. O resultado traz as medidas das duas e compara cada candidato com as duas. A comparação com a outra é só informativa.
- **Medidas.** Cobertura, largura, escore do intervalo (menor é melhor) e erro do ponto. Cada uma tem intervalo de 95% por reamostragem de dias.
- **Veredito.** O candidato só `vence` se cumprir três condições:
  1. o escore é menor que o da referência a vencer, com o intervalo da diferença todo abaixo de zero;
  2. a cobertura fica entre 90% e 99%, com as pontas;
  3. o intervalo de 95% da cobertura contém 95%, com as pontas.

  Senão, `não vence`, com todos os motivos que valerem: `escore`, `estreito demais`, `largo demais`, `cobertura incompatível com 95%`. Com menos de 30 dias de teste, não há veredito.
- **Ganho.** O mesmo candidato vence nas três rodadas de algum horizonte. Não há "com" ou "sem relevância". **Ganho no placar não cria campeão.**
- **Conferências.** O campeão do voto é refeito e comparado com o publicado, e as regras P são conferidas como no alvo de participação.
- **Previsões.** Uma linha por votação, em um arquivo por método: `ponto`, `baixo`, `cima` e `sim`, o placar real.

Um exemplo, que não é um ciclo registrado:

```toml
numero = 98
pergunta = "Dá para dar um intervalo que contenha o placar real em 95% das votações?"
o_que_se_espera = "Algum método vence a referência a vencer nas três rodadas de um horizonte."
ressalvas = "Na primeira prova, em H3, o intervalo independente cobriu 26,5% das votações."
alvo = "placar"
horizontes = ["H1", "H2", "H3"]

[[candidatos]]
nome = "conforme"
familia = "conforme"
parametros = {}

[[candidatos]]
nome = "escalado"
familia = "conforme-escalado"
parametros = {}

[[candidatos]]
nome = "por-faixa"
familia = "conforme-por-faixa"
parametros = { minimo_por_faixa = 100 }
```

## Como executar

O ciclo roda em clone limpo do commit que será medido. O clone tem de ser inteiro, sem `--depth`: o programa olha a história do registro.

```bash
git clone <repositório> clone && cd clone && git checkout <commit>
```

`<repositório>` é o endereço público. Em clone feito de uma pasta local, "ramo remoto" quer dizer só a pasta de onde ele veio, e o programa não tem como ver a diferença.

O livro e os resultados dos ciclos anteriores têm de estar nesse commit. É do livro que o programa tira quantos ciclos já usaram a rodada 3 e quantas comparações já foram feitas.

Os dados e o ambiente não são versionados. Ligue os que já existem:

```bash
ln -s <projeto>/dados dados && ln -s <projeto>/.venv .venv && touch -r .venv/pronto requirements.txt
```

O `touch` evita que o `make` reinstale o ambiente do projeto: no clone, `requirements.txt` nasce com a data de hoje.

```bash
make laboratorio CICLO=<n>
```

O programa cria a trava, `dados/previsoes/<captura>/ciclo-<n>/`. Por causa da ligação, ela fica no projeto e vale para todos os clones. As previsões entram nela em uma subpasta provisória e só ganham o nome final depois de o resultado estar gravado.

O resultado e o livro ficam no clone. Traga os dois de volta, também quando a execução falhar (aí só há o livro), e ponha-os em commit antes do próximo ciclo:

```bash
cp relatorios/ciclo-<n>.json relatorios/execucoes.jsonl <projeto>/relatorios/
```

O livro só cresce. Antes de copiar, confira que o do projeto é o começo do que está no clone. Se outra execução entrou nele nesse meio-tempo, acrescente só as linhas novas.

Depois, `make painel` escreve `relatorios/painel.html` com todos os ciclos.

## Se a execução falhar

**Falhou com erro, Ctrl-C ou sinal.** O programa apaga as previsões, muda o nome da pasta para `ciclo-<n>-falhou-<execução>` e escreve o erro nela e no livro. Não apague essa pasta: é o rastro. Traga o livro de volta e rode de novo, com o mesmo registro.

**Morreu depois de gravar o resultado.** O resultado existe e o livro só tem o início. No mesmo clone, feche a linha que falta. O comando não mede nada:

```bash
.venv/bin/python -m lab laboratorio --fechar <n>
```

**Morreu antes de gravar o resultado** (falta de energia, `kill -9`). O livro só tem o início e a pasta do ciclo continua lá, com o nome de trava. Confira em `execucao.json` qual foi a execução e que nenhum processo dela está vivo. Então faça à mão o que o programa faria: apague a subpasta `provisoria`, se houver, e mude o nome da pasta para `ciclo-<n>-falhou-<execução>`. A linha de início sem fim fica no livro e diz o que houve.
