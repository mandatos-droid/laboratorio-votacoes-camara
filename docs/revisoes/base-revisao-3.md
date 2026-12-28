# Revisão independente da base — revisor 3

Data: 28/12/2026. Commit revisado: `d685ab3`. Alvo: objeto da votação, registro de capturas e modo estrito, reprodutibilidade.

**Veredito:** a classe de `objeto_previo` resistiu; não achei desfecho nela. As entregas da visão sobre a própria votação, não: elas revelam o futuro por três caminhos (achados 1, 2 e 4). E os números de hoje não podem ser refeitos por terceiros quando a fonte mudar (achado 3).

"Sim vence" quer dizer mais votos Sim que Não. Usei essa medida porque `aprovacao` é vazia em 558 das 2.560 votações.

## 1. Achados

| Nº | Gravidade | O que é | Evidência | Por que importa |
| --- | --- | --- | --- | --- |
| 1 | **Bloqueia** | A visão entrega `publico_em` da **própria** votação, que é o encerramento dela. Vem em `objeto_previo_da_votacao`, `objetos_possiveis_da_votacao` e `registros_previos_da_votacao` | E1. Em H2, corte 20:28:34 e `publico_em` entregue 20:47:07. Sai em 2.560 de 2.560 votações em H2 e em 2.327 em H1. `vazamento.conferir` aprovou a função que lê isso em 12 de 12 votações, nos três horizontes | Dá a duração da votação e, em H1, a hora dela. Do quinto mais curto ao mais longo, "Sim vence" vai de 43% a 70%. A correlação de postos com o número de votos é 0,52 (alvo de participação). Dentro da mesma classe de objeto a relação com o desfecho é fraca (de −0,17 a 0,18). O teste não vê porque `envenenar` trata `publico_em` como intocável |
| 2 | **Bloqueia** o uso de `objetos_possiveis` | Redações finais (RDF) aparecem como já existentes antes do voto, mas foram cadastradas depois. 428 das 525 linhas têm hora 00:01, que é marcador, e o código a lê como hora real | E2. 525 linhas, 149 documentos, 517 votações (20%). A tabela `proposicoes` da própria base estima o cadastro dessas RDF depois do **encerramento**, com mediana de 7 dias após a data declarada. Em 32 votações a RDF já aparece em H1 | Redação final só se escreve quando o texto passa. Vê-la antes conta o futuro da matéria. Em requerimentos de andamento, "Sim vence" em 6,5% das votações com RDF adiantada e 12,6% das demais (Fisher unilateral, p = 0,03). `datas_adiantadas` e `conferir` não acusam. A correção de cadastro tardio existe em `lab/legislativo.py` e não foi usada em `lab/objetos.py` |
| 3 | **Bloqueia** o "pronto" das regras | `make base` deixa de reproduzir os números assim que a fonte muda um arquivo, e o bruto da captura não está guardado em lugar público | E3. Pelo código: hash diferente leva a `SystemExit(2)` antes de montar tabela. `dados/` está no `.gitignore`; nenhum arquivo de `dados` é versionado. A decisão D-017 diz que a Câmara regenera tudo todos os dias | `docs/regras.md` exige que um comando reproduza os números em máquina limpa. O manifesto prova que mudou, mas não devolve o dado. Se este contêiner sumir, os 2,35 GB da captura somem. O livro também não ajuda: não guarda o conteúdo da primeira captura |
| 4 | Importante (**bloqueia** o modo estrito) | O modo estrito entrega dados da própria votação que o sistema ainda não tinha capturado | E4. `RELOGIOS` só tem `publico_em` e `registrado_em`. A visão decide por `evidencia_em` e `conhecido_em`, que não são adiados. Com o livro atual, em H2: `registros_previos` 0 linhas, `objeto_previo` entregue em 2.560 de 2.560 votações, `objetos_possiveis` em 2.374 | É o vazamento que o modo existe para impedir. A nota da lacuna 3 afirma que ele "não mostra nada" antes de 28/12/2026. É falso |
| 5 | Importante | Virada do ano: captura de 2027 baixa os arquivos, avisa, e não registra nenhuma votação de 2027 | E5, rede simulada, captura 2027-02-10: 7 arquivos de 2027 no manifesto, 0 mudanças no livro. `ANO_FINAL` e `LEGISLATURAS = (56, 57)` são fixos; `legislatura_do_dia` devolve 57 para qualquer data futura; não há `orgaosDeputados-L58` no catálogo | O modo estrito só serve para votações futuras, e é nelas que falha. Quando o código for atualizado, tudo de 2027 contará como visto naquele dia. Em contêiner descartável, o bruto se perde. Em 01/02/2027 a nova legislatura fica fora de `eventos_de_mandato` |
| 6 | Importante | A prova não tem data de fim | E5. Com `ANO_FINAL = 2027`, a prova montada passa a ter votações de 2025 e 2027 | O protocolo define a prova como 2025–2026. Atualizar o catálogo muda a prova em silêncio |
| 7 | Importante | 166 votações (6,5%) têm o registro de abertura lançado depois do primeiro voto. O prévio as trata como "sem abertura" e acerta a família em 7 | E6. São 87 dos 157 erros de família (55%). 48 votações de texto-base saem como `requerimento_procedimental`. São 88 das 547 de `sem_abertura` e 72 das 81 de `sem_abertura_em_fase_de_votacao` | A fonte só guarda a **última** abertura. Se havia uma anterior visível, foi sobrescrita. O estado reconstruído não é o que existia na hora. Não achei sinal de desfecho por aqui, mas o erro não é aleatório: concentra-se em texto-base e segundo turno |
| 8 | Importante | "Campo de abertura vazio" não significa "nenhuma abertura até ali" | E6. Em 73 das 806 votações com o campo vazio e proposição conhecida, a base já conhece abertura anterior da mesma proposição. Em 6 votações o campo traz abertura mais velha que outra já vista | A regra "sem abertura = requerimento" lê uma escolha não documentada da fonte, feita quando o resultado é registrado. Numa votação ao vivo, não está demonstrado que o vazio seria observável |
| 9 | Importante | Um evento de mandato inserido no passado muda a impressão de todos os seguintes do deputado | E4. Inserção de um evento antigo: 56 de 57 unidades mudaram. A causa é a coluna `sequencia` | No modo estrito o histórico passa a contar como visto só agora, e o deputado some do exercício. A escolha da unidade queria evitar isso. Adia, não adianta |
| 10 | Importante | No modo estrito, tema de proposição nunca fica utilizável | E5. `publico_em` do tema é o dia da captura mais recente e está fora da impressão. Tema visto em 28/12/2026 e igual em 16/07/2027 sai com data pública 16/07/2027 | A data anda a cada captura. Vale também para órgão sem data de criação |
| 11 | Menor | `segunda_fonte.py` não entra em `_CODIGO_DA_BASE` | `lab/registro.py`, constante `_CODIGO_DA_BASE` | Ele troca votos, orientações e horários. Mudança nele não acende `codigo_mudou` e parecerá mudança da Câmara |
| 12 | Menor | `alvo` entrega `id_votacao`, cujo prefixo identifica requerimentos em H1 | E6. Em 174 votações o prefixo difere da proposição afetada; em 161 é requerimento de urgência, com "Sim vence" em 99% | A D-036 proíbe o uso, mas nada no código impede nem acusa |
| 13 | Menor | Se o registro falha depois do manifesto e o contêiner some, a captura não pode ser retomada | E5. `RuntimeError: a captura 2026-12-29 já tem manifesto, mas 29 arquivo(s) locais faltam ou diferem` | Exige apagar o manifesto à mão |
| 14 | Menor | A mensagem de erro de `make base` manda rodar `lab base --captura <hoje>` | `lab/__main__.py`, função `base` | O comando reescreve `docs/base.md` com outros números, contra a D-034. A ajuda de `--captura` também diz que o padrão é o manifesto mais recente; é uma constante |
| 15 | Menor | O README diz que dá para saber o objeto "em 97% das votações" | E6. Identifica 2.479 de 2.560 (96,8%). Acerta a família em 2.322 (90,7% do total) | 97% é cobertura, não acerto. E a régua do acerto também é regra, sem conferência humana |
| 16 | Menor | `requirements.txt` fixa só 5 pacotes diretos, sem hash nem dependências indiretas | Leitura do arquivo | Uma instalação futura pode diferir |

### As emendas destacadas que o prévio não enxergou

- O número da nota está desatualizado. Hoje são 27, com 1 aprovada (3,7%), contra 15,3% nas 467 enxergadas.
- **Por que não foram enxergadas:** as 27 têm abertura lançada depois do primeiro voto. É o achado 7.
- **Por que quase todas foram rejeitadas:** não achei mecanismo. A chance de 1 ou menos em 27, com a taxa das demais, é de 7%. É compatível com acaso.
- Nas emendas votadas diretamente ocorre o contrário: 57% de aprovação com abertura tardia e 48% sem.

## 2. O que tentei derrubar e resistiu

- **Texto de abertura escrito depois do voto.** 20 textos têm palavra de desfecho. Li os 20: ela descreve o pedido ou uma fase anterior (primeiro turno, comissão, Senado), não o resultado.
- **Taxas extremas por método.** `abertura_continuacao` tem 3,4% de aprovação. As 57 que são requerimento de andamento foram todas rejeitadas, assim como as 26 votadas com a fase do texto já aberta. A explicação plausível é de procedimento: nessa hora só resta pedido de obstrução. Isso é conhecido antes do voto. Não provei.
- **Método dentro da mesma classe.** Em texto-base e urgência, "Sim vence" fica entre 94% e 100% em todos os métodos.
- **Limiares de 10 minutos e 30 dias.** Trocá-los por 1 minuto e 1 dia, ou por 1 dia e 10 anos, muda a classe de 0 votações. Só mudam método e confiança. A nota admite que foram escolhidos olhando 2019–2024.
- **`evidencia_em`.** Nas regras de abertura é sempre o último segundo antes do voto. Na regra da proposição afetada, nenhum caso contradiz `proposicoes.publico_em`.
- **Lista de objetos como retrato.** Entre votações seguidas do mesmo dia e proposição, a lista do que já existia é igual em 1.594 de 1.627 pares. O número de objetos quase não se liga ao desfecho dentro da classe (até 0,13 em módulo). Nenhum objeto tem ano posterior ao da votação.
- **Votação sem lista.** São 178, com desfecho muito diferente (81% contra 53%), mas 135 já são requerimento pela premissa. Nas demais não há diferença clara.
- **Modo estrito e `publico_em`.** Nunca adianta. O livro confere com as tabelas em disco.
- **Impressão digital.** Igual depois de embaralhar linhas e inverter colunas da base real.
- **Colunas fora da impressão.** São de auditoria, que a visão não entrega, mais `publico_em` das tabelas datadas pela captura. Mudança real nessa data passa despercebida no livro, mas o modo estrito não a adianta.
- **Sufixo `@prova`.** Não achei mistura entre os lados.
- **Contêiner novo sem `dados/bruto`.** Baixa tudo, compara com o livro e registra 0 mudanças quando nada mudou.
- **Reaproveitamento de arquivo velho.** Troca de conteúdo com o mesmo tamanho só aparece na varredura seguinte. Está documentado, e só atrasa.
- **Testes.** Na cópia, `test_registro`, `test_incremental` e `test_objetos`: 109 passam e 6 são pulados por falta das tabelas montadas.

## 3. O que olhei do período lacrado

- O livro em `registro/`: número de unidades e de linhas por tabela, e quantas têm o sufixo `@prova`.
- O manifesto e a listagem de arquivos: nomes, tamanhos, hashes e horários.
- Um teste do projeto e os meus usaram a base sintética, que tem uma votação inventada de 2025.
- Na leitura dos documentos vi o que já está publicado sobre 2025–2026 em contagens e cobertura de orientação.
- Não abri CSV de 2025 ou 2026, `segunda-fonte.jsonl` nem a saída de `tabelas_para_auditoria_estrutural` com dado real.

## 4. O que não consegui verificar

- **Se a fonte já mudou.** Não baixei nada. O achado 3 vem do código e da D-017.
- **O instante real de cadastro das RDF.** A data tardia é estimativa da própria base, pela ordem dos ids.
- **Como a Câmara preenche a "última abertura".** Não há documentação no repositório.
- **Se os textos de abertura foram editados depois.** A fonte só dá o horário do registro.
- **O tempo e o custo de uma captura diária real.** Pelo código, ela refaz as páginas da segunda fonte todo dia: 639 sessões e 3.175 votações.
- **O acerto real de `objeto_auditado`.** Falta a conferência humana da amostra.

## 5. Como reproduzir

Rodar na raiz, com `PYTHONPATH=. .venv/bin/python`. Preparo comum:

```python
import pandas as pd
from pathlib import Path
from lab import lacre, tempo, vazamento, registro
B = lacre.carregar_desenvolvimento("dados/canonico/2026-12-28")
v = B["votacoes"].set_index("id_votacao"); r = B["resultados"].set_index("id_votacao")
```

**E1**, encerramento da própria votação:

```python
base = tempo.Base(B)
def espia(x):
    t = x.objeto_previo_da_votacao()
    return float((t.publico_em.iloc[0] - x.instante).total_seconds()) if len(t) else None
i = B["objeto_previo"].id_votacao.iloc[1500]
print(espia(base.visao(i, "H2")), vazamento.conferir(B, i, "H2", espia))  # segundos até o fim; True
```

**E2**, redação final adiantada:

```python
o = B["objetos_possiveis"].copy()
o["aberta"] = o.id_votacao.map(v.aberta_em)
o["cadastro"] = o.id_objeto.map(B["proposicoes"].set_index("id_proposicao").publico_em)
k = o[(o.tipo_objeto == "RDF") & (o.conhecido_em < o.aberta) & (o.cadastro > o.publico_em)]
print(len(k), k.id_votacao.nunique(), (k.apresentado_em.dt.strftime("%H:%M") == "00:01").sum())  # 525 517 428
```

**E3:** `git ls-files | grep -c '^dados'` devolve 0; ver `base()` em `lab/__main__.py`.

**E4**, modo estrito e evento retroativo:

```python
be = tempo.Base(registro.modo_estrito(B, registro.ler_livro(Path("registro"))))
print(sum(len(be.visao(i, "H2").objeto_previo_da_votacao()) > 0 for i in v.index))  # 2560
ev = B["eventos_de_mandato"]; e = ev[ev.id_deputado == ev.groupby("id_deputado").size().idxmax()]
n = e.iloc[[0]].assign(quando=e.quando.iloc[0] + pd.Timedelta(hours=1)); n["publico_em"] = n.quando
f = pd.concat([e, n]).sort_values(["quando", "sequencia"]); f["sequencia"] = range(1, len(f) + 1)
h = lambda t: registro.impressoes({"eventos_de_mandato": t}).set_index("unidade").impressao
print(len(h(e)), (h(e) != h(f).reindex(h(e).index)).sum())  # 57 56
```

**E5:** em cópia do repositório, com a fixture `camara` de `testes/test_incremental.py`: capturar 2026-12-28; servir `votacoes-2027.csv` e os demais anuais de 2027; capturar 2027-02-10; olhar `mudancas`. Depois trocar `fontes.ANO_FINAL` para 2027 e montar a prova sintética. Para o tema, registrar duas vezes as mesmas tabelas, com `publico_em` do tema 200 dias depois na segunda. Para o achado 13, apagar a ficha do livro e a pasta bruta e capturar de novo.

**E6**, abertura tardia:

```python
from lab import objetos
c = objetos.comparar(B["objeto_previo"], B["objeto_auditado"])
a = B["registros_previos"].query("tipo == 'abertura'").set_index("id_votacao").registrado_em
c["tardia"] = c.id_votacao.map(a) >= c.id_votacao.map(v.aberta_em)
print(c.tardia.sum(), c[c.tardia].mesmo_grupo.sum(), c.mesmo_grupo.sum(), (c.relacao != "previo_nao_identificado").sum())  # 166 7 2322 2479
```
