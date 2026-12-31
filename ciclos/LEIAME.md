# Ciclos do laboratório

Cada ciclo é um arquivo, `ciclos/ciclo-<n>.toml`, a partir do 2. Ele diz o que se quer saber e o que será testado. O programa lê o arquivo, ajusta os candidatos nas três rodadas, mede e grava `relatorios/ciclo-<n>.json`. O ciclo 1 é de antes: o registro dele é `docs/ciclos/ciclo-1.md`.

As regras do ciclo estão em `docs/protocolo-2.md`, seção 3. As formas estão em `lab/contrato_do_laboratorio.py`.

## Regras

- **O registro vem antes.** O arquivo entra em commit, aprovado pelo responsável, antes de qualquer execução.
- **O registro não muda.** Mudou, é outro ciclo, com outro número. O programa recusa arquivo tocado por mais de um commit.
- **O código também está em commit.** O programa recusa se houver alteração fora de commit em `lab`, `ciclos`, `requirements.txt` ou `relatorios/regras.json`.
- **Um ciclo se mede uma vez.** Com resultado gravado, ou com execução concluída no livro, o programa recusa. Execução que falhou pode ser repetida.
- **Todo candidato aparece.** O resultado traz todos, nas três rodadas, com ou sem ganho.
- **Ganho não é resultado.** Só a segunda prova confirma.

## Campos

Nome de campo errado é recusado: não vira valor padrão. Nada aqui tem padrão escondido, salvo o que a tabela diz.

| Campo | Obrigatório | O que é |
| --- | --- | --- |
| `numero` | sim | O número do ciclo, igual ao do nome do arquivo |
| `pergunta` | sim | O que o responsável quer saber, em uma frase |
| `o_que_se_espera` | sim | O resultado que confirmaria a hipótese, escrito antes de medir |
| `alvo` | sim | Hoje só `"voto"` |
| `horizontes` | sim | Um ou mais de `"H1"`, `"H2"`, `"H3"` |
| `descricoes` | não | Variáveis categóricas pelas quais o resultado também é descrito. Não valem para o ganho |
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
| `nome` | sim | Letras minúsculas, números e hífen. Não pode ser o nome do campeão |
| `familia` | sim | `"regras"` (regressão sobre as regras simples) ou `"arvores"` |
| `entradas` | sim | `"todas"`, ou uma lista. Em `regras`, números de regra; em `arvores`, nomes de variável. Em cada horizonte valem as que existem nele |
| `parametros` | sim | Todos os da família. `regras`: `c`. `arvores`: `taxa_de_aprendizado`, `arvores`, `folhas`, `minimo_por_folha` |
| `sem` | não | Entradas a tirar. Padrão: nenhuma |
| `treino` | não | `"tudo"` (padrão) ou `"recorte"`: ajusta só com as linhas de treino do recorte |
| `separado_por` | não | Variável categórica. Ajusta um modelo para cada valor dela, e um geral para os demais |
| `minimo_por_grupo` | com `separado_por` | Votos de treino que um valor precisa ter para ganhar modelo próprio |

Três detalhes de `separado_por`:

- Na família `regras`, os votos contados são os da segunda metade do treino, onde a regressão é ajustada.
- Valor com votos só Sim, ou só Não, não tem o que ajustar e fica com o modelo geral. O resultado diz quais foram.
- Linha sem valor (`"ausente"`) fica sempre com o modelo geral.

## Exemplo

É só um exemplo de formato. Não é um ciclo registrado.

```toml
numero = 99
pergunta = "Quando o partido não orienta, dá para prever o voto melhor que a regra 8?"
o_que_se_espera = "O candidato vence a referência nas três rodadas, só nos votos sem orientação do partido."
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

## Como executar

O ciclo roda em clone limpo do commit que será medido. O clone tem de ser inteiro, sem `--depth`: o programa olha a história do registro.

```bash
git clone <repositório> clone && cd clone && git checkout <commit>
```

O livro e os resultados dos ciclos anteriores têm de estar nesse commit. É do livro que o programa tira quantos ciclos já usaram a rodada 3 e quantas comparações já foram feitas.

Os dados e o ambiente não são versionados. Ligue os que já existem:

```bash
ln -s <projeto>/dados dados && ln -s <projeto>/.venv .venv && touch -r .venv/pronto requirements.txt
```

O `touch` evita que o `make` reinstale o ambiente do projeto: no clone, `requirements.txt` nasce com a data de hoje.

```bash
make laboratorio CICLO=<n>
```

As previsões vão para `dados/previsoes/<captura>/ciclo-<n>/`, que por causa da ligação fica no projeto. O resultado e o livro ficam no clone. Traga os dois de volta, também quando a execução falhar (aí só há o livro):

```bash
cp relatorios/ciclo-<n>.json relatorios/execucoes.jsonl <projeto>/relatorios/
```

O livro só cresce. Antes de copiar, confira que o do projeto é o começo do que está no clone. Se outra execução entrou nele nesse meio-tempo, acrescente só as linhas novas.

Depois, `make painel` escreve `relatorios/painel.html` com todos os ciclos.
