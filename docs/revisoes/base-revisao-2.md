# Revisão independente da base, nº 2

Alvo: commit `d685ab3`, captura 2026-12-28. Data: 28/12/2026. Todo número de comportamento é de 2019–2024.

Escopo: núcleo corrigido (`canonico`, `contratos`, `tempo`, `vazamento`, `lacre`, `qualidade`, `__main__`), segunda fonte de votos e tabelas legislativas. Fora do escopo: `objetos.py`, `registro.py`, `incremental.py`.

**Resultado: 13 achados. 2 bloqueiam, 5 são importantes, 6 são menores.** Um dos que bloqueiam foi corrigido no commit `d53a173`, que entrou enquanto eu revisava; conferi a correção. A segunda fonte de votos resistiu a tudo que tentei.

- **Bloqueia**: resolver antes de medir regra ou modelo.
- **Importante**: pode distorcer resultado ou deixar passar erro.
- **Menor**: impacto pequeno ou só documental.

**Aviso sobre o alvo.** Durante a revisão o coordenador regravou os parquet (15h47) e fez o commit `d53a173`, que muda `tempo.py`, `vazamento.py`, `objetos.py` e `registro.py`. `canonico.py`, `segunda_fonte.py`, `legislativo.py`, `lacre.py`, `qualidade.py` e `contratos.py` são iguais nos dois commits. Cada achado diz onde foi reproduzido. Não li `docs/revisoes/base-revisao-3.md`; vi as decisões D-041 a D-046 no `git diff` de `docs/decisoes.md`.

## 1. Achados

Os blocos E1 a E8, no fim da seção, reproduzem a evidência.

| Nº | Gravidade | O que é | Evidência | Por que importa |
| --- | --- | --- | --- | --- |
| 1 | **Bloqueia** (corrigido em `d53a173`) | **A visão entregava a hora em que a própria votação encerra.** As entregas "da própria votação" (registros prévios, objeto prévio, objetos possíveis, orientação) traziam a coluna `publico_em`, que é o encerramento. | E1, em `d685ab3`: a hora do encerramento chega em 2.317 de 2.546 votações em H1 e em 2.546 de 2.546 em H2. A duração (encerramento menos abertura) tem correlação de postos de 0,46 com o número de votantes Sim ou Não. A aprovação vai de 28% no quinto mais curto a 61% no mais longo. `conferir` aprovava a função que lê essa coluna. | Vazava o alvo de participação e o desfecho, nos três horizontes, pela via oficial. Em `d53a173` a coluna não vem mais e a leitura por trás da visão é pega (E1 dá 0 e 0). |
| 2 | **Bloqueia** | **A visão não entrega o catálogo de votações passadas, e o catálogo inteiro fica à mão sem proteção.** Nenhuma tabela da visão liga votação passada a proposição ou tipo. `visao.tabela("votacoes")` dá erro. O único caminho é `Base.votacoes`, atributo público com todas as votações, inclusive as futuras. O envenenamento só adultera 5 colunas dele, não apaga linhas e não toca em `data` nem em `aberta_em`. | E2, em `d685ab3` e `d53a173`: lista vazia de tabelas com `id_votacao` e `tipo_proposicao`. Três funções que leem o catálogo passam em `conferir` em H1: quantas nominais haverá no dia do alvo (11), a hora de abertura do alvo (19:07:22) e quantos dias futuros têm votação (196). | A regra simples 3 (histórico do partido por tipo de proposição) não pode ser escrita só com a visão, o que contraria a seção 9 do protocolo. Quem a escrever vai ler o catálogo inteiro, e o teste não vê o que mais se tira dele. A hora e a posição no dia saíram de H1 pela D-021 e voltam por aqui. |
| 3 | Importante | **A parada 1 não conta votações nominais que só a segunda fonte tem.** No arquivo da segunda fonte há 8 votações nominais de 2019–2024 sem votação correspondente na base. Nenhum documento as cita. | E3. Três têm quórum (Sim mais Não de 387, 440 e 426); duas delas existem nos arquivos como registro sem voto e sem placar no texto (`2270789-108`, `2267811-81`). Cinco têm Sim mais Não abaixo de 257. Com as 8: 25 de 2.568 = **0,97%**. Com as 3: 20 de 2.563 = 0,78%. Publicado: 0,66%. Além disso, 316 das 821 sessões deliberativas de 2019–2024 nunca foram varridas na segunda fonte. | O número publicado é um piso. O protocolo (`d53a173`) diz que a medida "passa também no limite original" de 1%; com as 8 a folga é de 0,03 ponto. A coleta parte das sessões que os arquivos já conhecem, então não acha o que os arquivos omitem por inteiro. |
| 4 | Importante | **`proposicoes.publico_em` é cedo demais para documento escrito depois de ato do Plenário.** A regra confia na hora declarada da apresentação. A redação final (RDF) declara a hora do início da sessão (14:00, 09:00) ou o marcador 00:01. | E4, nos dois commits. Em 78 votações, `visao.tabela("proposicoes")` em H2 já mostra uma RDF do dia para a proposição votada; nenhuma dessas votações é sobre a redação final. Exemplo: `2179189-45` abre às 16:09:52, rejeita um requerimento, e a RDF consta como pública às 14:00. Em 18 de 60 dias-proposição a RDF antecede a abertura da primeira nominal do dia; em 31 de 60, o encerramento da última. 436 linhas declaram 00:01 (430 são RDF); em 12 delas a data pública fica 00:01. Para o mesmo fato a base tem dois relógios: a proposição fica pública, na mediana, 253 minutos antes do registro digitado (`registros_previos.registrado_em`), em 1.595 de 1.623 casos. | Redação final só se escreve quando o texto passa. A linha revela o desfecho do dia antes do voto. A D-042 corrigiu isso em `objetos_possiveis`, mas `legislativo.py` não mudou: a mesma RDF segue visível em `proposicoes`. O cuidado da D-023 com `registrado_em` também é contornado: em H2, 61 de 62 registros escondidos têm a proposição já visível. O teste de datas não vê, porque compara colunas da mesma linha. |
| 5 | Importante | **Em H1, existir a entrega "da própria votação" depende do que aconteceu no dia.** O registro de apresentação é o último antes do voto. Ele só aparece em H1 se nada foi apresentado no dia antes de a votação abrir. O mesmo vale para o objeto prévio e para os objetos possíveis, que vêm de uma ligação com a votação que a fonte só grava no voto. | E5. Aprovação em 2019–2024: com registro de apresentação em H1, 36% (515 votações); sem, 47% (2.031). Com objeto prévio em H1, 92% (129); sem, 42%. Com algum objeto possível em H1, 39% (2.173); sem, 72% (373). | O protocolo diz que em H1 a premissa dá dia, proposição e tipo, "mais nada". Parte do sinal é legítima (o que já existia na véspera) e parte é seleção feita pelo próprio dia. Os dados não separam as duas. É decisão de protocolo: tirar as três entregas de H1 ou declarar o risco. |
| 6 | Importante | **O lacre continua furável.** (a) Código em pasta que o `.gitignore` esconde (`dados/`, `contexto/`, `__pycache__/`) dentro de `lab/` não aparece no `git status` nem no `git diff`. (b) Código de método fora de `lab/` não é conferido. (c) Reescrever o registro com um commit novo reabre a prova; nada marca que ela já foi aberta. (d) O teste de alarme só percorre `lab/`, isenta por nome de arquivo e não reconhece chamada posicional. | E6, com o `lacre.commit_congelado` real em repositório de teste: os casos (a), (b) e (c) devolvem o commit sem erro. O teste não acusa `canonico.construir(pasta, True)`, `segunda_fonte.ler_jsonl(arquivo, True)`, `objetos.construir(pasta, base, True)` nem a leitura direta de `segunda-fonte.jsonl`. `exploracao/*.py`, versionados, leem 2019–2026 e medem regras; o teste não os percorre. | A prova só abre uma vez. "Método congelado" hoje quer dizer "pasta `lab/` rastreada pelo Git", e "uma única vez" não é conferido por nada. |
| 7 | Importante | **Seis regras da base não têm teste que as proteja.** | E7. Com a troca feita em cópia de `d685ab3`, os testes passam com: horário da segunda fonte não aplicado; registro duplicado pela segunda fonte continua elegível; troca de votos sem conferir a contagem com o texto; troca de votos com nome sem id; registro prévio posterior ao encerramento mantido; objetos possíveis da própria votação entregues sem corte. | As quatro primeiras são a segunda fonte, que troca voto, horário e elegibilidade. A última abriria em H1 todos os objetos da votação. Uma regressão entraria sem aviso. |
| 8 | Menor | **A base gravada não é a que `canonico.construir(bruto)` devolve.** `make base` grava a metade de desenvolvimento de uma construção que leu 2025–2026. | E8: `proposicoes` tem 259.400 linhas gravadas e 259.418 na construção só de desenvolvimento; `autores_de_proposicao`, 562.967 e 563.654. As outras 17 tabelas saem iguais. | A D-030 diz que os arquivos de proposições de 2025–2026 "não são lidos nem para datar pedidos de coautoria" e que 687 linhas "ficam com data cedo demais". Na base gravada eles são lidos e as 687 saem. `docs/notas/lacuna-2-legislativo.md` publica os números da outra construção. A direção é conservadora. |
| 9 | Menor | **As tabelas de desenvolvimento em disco trazem colunas com o estado de 2025–2026.** São colunas de auditoria, que a visão não entrega. | E8: 19.905 de 259.400 proposições têm `ultimo_andamento_em` de 2025 em diante, com `situacao_na_captura` e `ultimo_despacho` ao lado. 52 frentes e 18 órgãos também. Só contei datas; não li os textos. | `ultimo_despacho` pode trazer resultado de votação do período lacrado, e `carregar_desenvolvimento` o lê sem alarme. O teste "desenvolvimento não contém nada do período lacrado" só olha a coluna que decide o lado. |
| 10 | Menor | **Sete votações saem da avaliação por erro de digitação no texto oficial.** As "diferença grande" que sobraram têm votos iguais aos da segunda fonte, voto a voto. | Seção 4 de `docs/notas/segunda-fonte.md`; confirmei: as 7 casam por "votos e hora". São 2.902 votos. | A regra é objetiva e não olha o desfecho. Mas, com duas fontes de acordo, o que está errado é o texto. Custo pequeno; registrar. |
| 11 | Menor | **Frases que os dados não sustentam.** | (a) `docs/base.md`, linha 73: o limite foi elevado "depois de a medida do desenvolvimento dar 0,66%". Foi depois de dar 1,52%; o texto é gerado com o número atual. (b) D-013: "19 de 2.544 no desenvolvimento e 2 de 603 na prova"; o protocolo diz 14 de 2.560 e 2 de 605. (c) D-006: "603 votações". | A frase (a) inverte o motivo da ressalva sobre a D-027. |
| 12 | Menor | **`objeto_auditado` é entregue pela visão como histórico.** O protocolo diz que ele "serve de régua e nunca entra". | `tempo.colunas_visiveis("objeto_auditado")` devolve 11 colunas; `visao.tabela("objeto_auditado")` devolve 2.545 linhas para a última votação de 2024. | O contrato marca as colunas como "resultado", o que permite uso como histórico. Protocolo e contrato dizem coisas diferentes. |
| 13 | Menor | **O id da votação revela a ordem dentro do dia em H1.** | Em 292 grupos de mesmo dia e mesmo prefixo com 3 ou mais votações, a ordem do sufixo é a ordem do dia em 97,9%. | A D-044 proíbe derivar variável do id. É regra escrita, sem teste. |

### Comandos

Rodar na raiz do repositório. Salvar o preâmbulo como `/tmp/pre.py` e cada bloco como outro arquivo em `/tmp`; executar com `PYTHONPATH=.:/tmp .venv/bin/python /tmp/bloco.py`. Para o commit alvo: `git archive d685ab3 | tar -x -C /tmp/r2`, ligar `dados/bruto` e `dados/canonico` por link em `/tmp/r2/dados/` e rodar de lá.

```python
# pre.py
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
from lab import canonico as K, contratos, lacre, tempo, vazamento, qualidade, segunda_fonte as SF
B = Path("dados/bruto/2026-12-28")
D = lacre.carregar_desenvolvimento("dados/canonico/2026-12-28")
v, r, vt, P = D["votacoes"], D["resultados"], D["votos"], D["proposicoes"]
base = tempo.Base(D)
```

```python
# E1 (na cópia de d685ab3): a visão entrega o encerramento da própria votação
from pre import *
el = r[r.elegivel].set_index("id_votacao"); sn = vt[vt.escolha.notna()]
n = sn.groupby("id_votacao").size(); linhas = []
for t in v[v.id_votacao.isin(el.index)].itertuples():
    f = {}
    for h in ("H1", "H2"):
        V = base.visao(t.id_votacao, h)
        f[h] = pd.concat([e.get("publico_em", pd.Series(dtype="datetime64[s]")) for e in (V.registros_previos_da_votacao(), V.objeto_previo_da_votacao(), V.objetos_possiveis_da_votacao())]).max()
    linhas.append((t.id_votacao, t.aberta_em, f["H1"], f["H2"]))
x = pd.DataFrame(linhas, columns=["id", "aberta", "h1", "h2"]).set_index("id").join(el[["publico_em", "aprovacao"]]).assign(n=n)
print("H1:", int(x.h1.notna().sum()), "H2:", int(x.h2.notna().sum()), "de", len(x), "| igual ao encerramento:", int((x.h2 == x.publico_em).sum()))
x["dur"] = (x.h2 - x.aberta).dt.total_seconds() / 60
print("Spearman(duração, votantes Sim/Não):", round(x.dur.rank().corr(x.n.rank()), 3))
print(x.groupby(pd.qcut(x.dur, 5)).agg(aprovacao=("aprovacao", lambda s: round(s.astype(float).mean(), 2)), votantes=("n", "mean")).round(2))
f = lambda V: V.registros_previos_da_votacao().get("publico_em", pd.Series(dtype="datetime64[s]")).max()
print("conferir aprova:", [vazamento.conferir(D, i, "H1", f) for i in ("2080470-78", "2283436-69")])
# d685ab3: H1: 2317 H2: 2546 de 2546 | igual: 2546 | Spearman 0.464 | aprovação 0.28, 0.36, 0.46, 0.52, 0.61 | [True, True]
# d53a173: H1: 0 H2: 0 (a última linha de qcut falha por falta de dado)
```

```python
# E2: catálogo
from pre import *
print([n for n in contratos.COM_DATA_PUBLICA if {"id_votacao", "tipo_proposicao"} <= set(tempo.colunas_visiveis(n))])
try: base.visao("2080470-78", "H2").tabela("votacoes")
except KeyError as e: print("KeyError:", e)
cat = lambda V: V._base.votacoes
T = {"nominais no dia do alvo": lambda V: int((cat(V).data == V.alvo["data"]).sum()),
     "hora de abertura do alvo": lambda V: cat(V).set_index("id_votacao").loc[V.alvo["id_votacao"], "aberta_em"],
     "dias futuros com votação": lambda V: cat(V).loc[cat(V).data > V.alvo["data"], "data"].nunique()}
for nome, f in T.items(): print(nome, "| passa em H1:", vazamento.conferir(D, "2080470-78", "H1", f), "| valor:", f(base.visao("2080470-78", "H1")))
# []  |  KeyError  |  as três passam: 11, 2021-12-16 19:07:22, 196
```

```python
# E3: votações nominais que só a segunda fonte tem (2019-2024; as linhas de 2025+ são descartadas pela data)
from pre import *
vb = K.ler_anual(B, "votacoes"); vo = K.ler_anual(B, "votacoesVotos", [*SF.COLUNAS_DE_VOTOS, "deputado_nome"])
c = SF.construir(B, vb, vo)["casamento"]; usados = set(zip(c.sistema, c["item"]))
so = [f for f in SF.ler_jsonl(B / SF.ARQUIVO) if "erro" not in f and (f["sistema"], f["item"]) not in usados]
for f in so:
    perto = vb[(vb.siglaOrgao == "PLEN") & ((pd.to_datetime(vb.dataHoraRegistro) - pd.Timestamp(f["fim"])).dt.total_seconds().between(-60, 900))]
    print(f["data"], f["item"], f["titulo"][:60], "| Sim+Não:", f["sim"] + f["nao"], "| votos:", len(f["votos"]), "| registro nos arquivos:", perto.id.tolist())
print(len(so), "| parada 1: (17+%d)/(2560+%d) = %.2f%%" % (len(so), len(so), 100 * (17 + len(so)) / (2560 + len(so))))
e = pd.concat([K.ler_csv(B / f"eventos-{a}.csv", ["id", "descricaoTipo"]) for a in range(2019, 2025)])
d = set(e[e.descricaoTipo == "Sessão Deliberativa"].id.astype(int)); print("sessões deliberativas:", len(d), "| não varridas:", len(d - set(SF.eventos_a_coletar(B))))
# painel 8927, 8997, 9486, 9639, 9653, 9920, 11860, 12387 | Sim+Não: 234, 102, 387, 440, 426, 250, 235, 238 | 8 | 0.97% | 821 | 316
```

```python
# E4: redação final pública antes do voto; hora 00:01; data declarada contra registro digitado
from pre import *
vv = v.merge(r[["id_votacao", "publico_em", "descricao"]], on="id_votacao")
rdf = P[(P.tipo == "RDF") & P.id_principal.notna()][["id_proposicao", "id_principal", "publico_em", "apresentada_em"]].rename(columns={"publico_em": "rdf_em", "id_proposicao": "id_rdf"})
k = vv.merge(rdf, left_on="id_proposicao", right_on="id_principal"); k = k[(k.rdf_em >= k.data) & (k.rdf_em < k.aberta_em)]
print("votações que veem em H2 uma RDF do dia para a sua proposição:", k.id_votacao.nunique(), "| citam 'redação final':", int(k.descricao.str.contains("reda..o final", case=False).sum()))
t = k.sort_values("aberta_em").iloc[0]; V = base.visao(t.id_votacao, "H2")
print(t.id_votacao, "corte", V.instante, "| RDF na visão:", V.tabela("proposicoes").query("id_proposicao == @t.id_rdf")[["tipo", "publico_em"]].to_dict("records"), "|", t.descricao[:40])
u = vv.groupby(["id_proposicao", "data"]).agg(abre=("aberta_em", "min"), fecha=("publico_em", "max")).reset_index().merge(rdf, left_on="id_proposicao", right_on="id_principal")
u = u[(u.rdf_em >= u.data) & (u.rdf_em < u.data + pd.Timedelta(days=1))]
print("dias-proposição com RDF no dia:", len(u), "| antes de abrir a 1ª nominal:", int((u.rdf_em < u.abre).sum()), "| antes de fechar a última:", int((u.rdf_em < u.fecha).sum()))
a = P.apresentada_em; m = (a.dt.hour == 0) & (a.dt.minute <= 1) & (a != a.dt.normalize())
print("apresentada_em às 00:01:", int(m.sum()), P[m].tipo.value_counts().head(2).to_dict(), "| publico_em igual:", int((P.publico_em[m] == a[m]).sum()))
rp = D["registros_previos"]; ap = rp[(rp.tipo == "apresentacao") & rp.id_proposicao.notna()].merge(P[["id_proposicao", "publico_em"]].rename(columns={"publico_em": "prop_em"}), on="id_proposicao").merge(v[["id_votacao", "aberta_em"]], on="id_votacao")
d = (ap.registrado_em - ap.prop_em).dt.total_seconds() / 60
print("registro digitado - publico_em da proposição: mediana %.0f min; proposição antes em %d de %d" % (d.median(), (d > 0).sum(), len(d)))
print("H2: registro escondido e proposição já visível:", int(((ap.registrado_em >= ap.aberta_em) & (ap.prop_em < ap.aberta_em)).sum()), "de", int((ap.registrado_em >= ap.aberta_em).sum()))
# 78 | 0   |   2179189-45 corte 16:09:52, RDF 14:00:00, "Rejeitado o Requerimento"   |   60 | 18 | 31   |   436 {'RDF': 430} | 12   |   253 min; 1595 de 1623   |   61 de 62
```

```python
# E5: em H1, existir a entrega "da própria votação" depende do que aconteceu no dia
from pre import *
el = r[r.elegivel].set_index("id_votacao"); L = []
for i in el.index:
    V = base.visao(i, "H1"); L.append((i, (V.registros_previos_da_votacao().tipo == "apresentacao").any(), len(V.objeto_previo_da_votacao()) > 0, len(V.objetos_possiveis_da_votacao()) > 0))
x = pd.DataFrame(L, columns=["id", "apresentacao", "objeto_previo", "objetos_possiveis"]).set_index("id").assign(aprov=el.aprovacao.astype(float))
for c in ("apresentacao", "objeto_previo", "objetos_possiveis"): print(c, x.groupby(c).aprov.agg(["mean", "size"]).round(3).to_dict("index"))
# apresentacao: 0.357 (515) contra 0.470 (2031) | objeto_previo: 0.915 (129) contra 0.415 (2417) | objetos_possiveis: 0.392 (2173) contra 0.722 (373)
```

```python
# E6: lacre, em repositório de teste (não lê a prova)
import subprocess, ast, tempfile
from pathlib import Path
from lab import lacre
R = Path(tempfile.mkdtemp()); git = lambda *a: subprocess.run(["git", *a], cwd=R, check=True, capture_output=True, text=True).stdout.strip()
git("init", "-q"); git("config", "user.email", "t@exemplo.invalid"); git("config", "user.name", "t")
(R / ".gitignore").write_text(Path(".gitignore").read_text())
for p in ("lab", "docs", "modelos"): (R / p).mkdir()
(R / "lab/metodo.py").write_text("P = 1\n"); (R / "modelos/m.py").write_text("L = 0.5\n")
def commit(m): git("add", "-A"); git("commit", "-q", "-m", m); return git("rev-parse", "HEAD")
def registrar(c): (R / lacre.REGISTRO_DE_ABERTURA).write_text(f"commit do método congelado: `{c}`\n"); commit("abertura")
c1 = commit("método"); registrar(c1)
(R / "lab/dados").mkdir(); (R / "lab/dados/pesos.py").write_text("P = 2\n")
print("a) código novo em lab/dados/ (ignorado pelo Git):", lacre.commit_congelado(R) == c1)
(R / "modelos/m.py").write_text("L = 0.37\n"); commit("ajuste fora de lab/")
print("b) método fora de lab/ alterado e commitado:", lacre.commit_congelado(R) == c1)
(R / "lab/metodo.py").write_text("P = 3\n"); c2 = commit("método 2"); registrar(c2)
print("c) registro reescrito depois de mudar o método:", lacre.commit_congelado(R) == c2)
PRO = {"incluir_prova", "abrir_prova", "tabelas_para_auditoria_estrutural", "ler_anual", "ler_csv", "sem_voto_individual", "read_csv", "anos_de_leitura"}
def acusa(cod):
    a = ast.parse(cod); usados = {n.attr for n in ast.walk(a) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(a) if isinstance(n, ast.Name)} | {k.arg for n in ast.walk(a) if isinstance(n, ast.Call) for k in n.keywords}
    return bool(PRO & usados) or any("bruto" in t.split("/") or t.endswith(".csv") for t in {n.value for n in ast.walk(a) if isinstance(n, ast.Constant) and isinstance(n.value, str)})
for cod in ("canonico.construir(pasta, True)", "segunda_fonte.ler_jsonl(arquivo, True)", "objetos.construir(pasta, base, True)", "pd.read_json(pasta / 'segunda-fonte.jsonl', lines=True)", "canonico.construir(pasta, incluir_prova=True)"): print("d) teste acusa:", acusa(cod), "|", cod)
# a) True  b) True  c) True  |  d) False, False, False, False, True
```

**E7.** Em cópia de `d685ab3` sem a base real (os testes que dependem dela são pulados). Trocar um trecho, rodar `pytest -q` nos arquivos indicados, desfazer. De 45 trocas, 36 são pegas, entre elas as 7 da revisão 1. Três das que escapam não contam: poupar `eventos_de_mandato`, `presencas` ou `sessoes` no veneno não muda nada, porque as trapaças dessas tabelas são pegas pelas linhas apagadas. As seis que contam:

| Arquivo | Trecho | Troca | Testes rodados | Resultado |
| --- | --- | --- | --- | --- |
| `canonico.py` | `por_votacao = segunda_fonte.aplicar_horarios(por_votacao, correcoes)` | `pass` | `test_canonico`, `test_tempo`, `test_segunda_fonte` | 116 passam |
| `canonico.py` | <code>&#124; set(casamento.loc[casamento["duplicada_de"].notna(), "id_votacao"])</code> | apagar | os mesmos | 116 passam |
| `canonico.py` | `& (previos["registrado_em"] <= previos["publico_em"])` | apagar | os mesmos | 116 passam |
| `segunda_fonte.py` | `elif _contagem(c["por_id"]) != placar:` | `elif False:` | `test_segunda_fonte`, `test_canonico` | 55 passam |
| `segunda_fonte.py` | `elif c["sem_id"]:` | `elif False:` | os mesmos | 55 passam |
| `tempo.py` | `return da_votacao[da_votacao["conhecido_em"] < self.instante]` | `return da_votacao` | `test_tempo`, `test_canonico`, `test_objetos` | 152 passam |

```python
# E8: base gravada contra a construção só de desenvolvimento; colunas de auditoria com data de 2025-2026 (só contagem)
from pre import *
T = K.construir(B)  # padrão: não abre arquivo anual de 2025 em diante
for n in D:
    if len(D[n]) != len(T[n]): print(n, "gravada:", len(D[n]), "| construir(bruto):", len(T[n]))
L = pd.Timestamp("2025-01-01")
print("proposicoes com ultimo_andamento_em >= 2025:", int((P.ultimo_andamento_em >= L).sum()), "| frentes:", int((D["frentes"].ultimo_andamento_em >= L).sum()), "| orgaos extintos em 2025+:", int((D["orgaos"].extinto_em >= L).sum()))
# proposicoes 259400 | 259418   autores_de_proposicao 562967 | 563654   |   19905 | 52 | 18
```

## 2. Situação dos 18 achados da revisão 1

| Nº | Situação | Evidência |
| --- | --- | --- |
| 1 | Resolvido em parte | As votações sem voto individual são contadas, e 16 foram recuperadas. Refiz a conta: 17 de 2.560 = 0,66%. Falta contar as 8 que só a segunda fonte tem (achado 3). |
| 2 | Resolvido | O alvo de H1 só tem `id_votacao`, `data`, `ano`, `id_proposicao` e `tipo_proposicao`. Pôr horário e ordem de volta em H1 quebra `test_alvo_por_horizonte`. Sobram a via do catálogo (achado 2) e o sufixo do id (achado 13). |
| 3 | Resolvido | `fim` não está em `visao.tabela("sessoes")`. Entregar coluna de auditoria quebra `test_visao_nao_entrega_coluna_de_auditoria`. |
| 4 | Resolvido em parte | `datas_adiantadas` existe, dá lista vazia na base real e desligá-lo quebra um teste. Só compara datas dentro da mesma linha: não viu o achado 1 nem vê o 4. |
| 5 | Resolvido em parte | O veneno adultera todas as colunas e apaga metade das linhas; as 20 trapaças do teste são pegas. Não cobre linhas, `data` nem `aberta_em` do catálogo (achado 2). Em `d685ab3` também não adiava `publico_em`; `d53a173` adia. |
| 6 | Resolvido em parte | As 7 trocas da revisão 1 agora quebram teste. Seis trocas novas passam (achado 7). |
| 7 | Resolvido em parte | Registro fora do Git, commit inexistente e `lab/` alterado são barrados (testes). `construir` e `ler_anual` não leem a prova por padrão. Três furos novos e as lacunas do teste de alarme estão no achado 6. |
| 8 | Resolvido | O PSB tem 275 linhas próprias desde fev/2024, 59 vazias, e nenhuma herda. A regra só atinge o PSB: 44 linhas, 458 votos. Fazer a linha vazia herdar quebra teste. |
| 9 | Resolvido | 6 votações marcadas "votos repetidos". Entre as elegíveis, nenhum par tem os mesmos votos, nem ignorando a hora. |
| 10 | Resolvido | Zero voto de votação não elegível no histórico completo. Tirar o filtro quebra teste. |
| 11 | Resolvido, por leitura | `__main__.base` sai com código 2 antes de regravar documento quando um arquivo difere do manifesto. Não executei. |
| 12 | Não resolvido | Entre descrições com "Requerimento de Urgência", o tipo é `REQ` em 0 de 24 em 2019 e em 28 de 59 em 2024. |
| 13 | Resolvido | A D-012 e `docs/base.md` dizem que o indício mistura objetos e que a decisão é por cautela. |
| 14 | Resolvido | `orientacao_por_partido` tem 831 linhas de partido sem voto na votação. `construir_orientacoes` não recebe votos. |
| 15 | Resolvido | `capturado_em` está em 164 de 164 arquivos do manifesto. |
| 16 | Resolvido | `_iguais` com NaN dá verdadeiro. Uma função honesta que devolve vetor numpy com NaN é aprovada. |
| 17 | Resolvido | O `Makefile` exige Python 3.12 ou mais novo. |
| 18 | Resolvido, por leitura | `lacre.abrir_prova` devolve os dois lados juntos. |

## 3. O que tentei derrubar e resistiu

| O que testei | Resultado |
| --- | --- |
| Votos da base contra a segunda fonte, fora as trocadas | 1.021.862 iguais, 0 diferentes, 0 só na base. Só na segunda fonte: 5.036, todos obstrução |
| As 83 grafias de nome escritas no código | Todas aparecem em 2019–2024. Todos os ids existem nos votos, com a mesma UF. Os deputados dessas grafias somam 111.013 votos conferidos sem nenhuma diferença. Nenhuma votação com nome sem id ou com dois nomes no mesmo id. A eliminação automática acha mais 2 nomes, coerentes com o cadastro |
| Casamento entre votação da base e da segunda fonte | 2.571 de 2.574 com grau certo. Nas 2.538 com voto e não trocadas, o sinal que não foi usado para casar (os votos) confirma em 100% |
| As 22 trocas de votos | Em todas, o placar é único no dia e o registro vem de 0,5 a 11,2 minutos depois do fim. Zero votante fora do universo em exercício, em 8.650 |
| Regra de troca depende de lista de ids | Não há lista. As condições são grau certo, sem registro duplicado, todo nome com id e contagem igual ao texto |
| A troca "conserta" a parada 1 por construção | Só nas 22, e cada uma tem o sinal de hora, que é independente. Os 7 textos com erro de digitação seguem contados como divergência |
| Orientação: arquivos contra segunda fonte | 2.532 de 2.560 votações idênticas. 25 trocadas. Nenhuma não trocada diverge em mais de 5 bancadas. Não há caso entre 4 e 5: o limite não decide nada em 2019–2024 |
| Sigla do partido nos votos da segunda fonte | Todas caem em siglas já existentes. No mesmo dia, igual à dos arquivos em 12.973 de 12.975 |
| Horário de abertura da segunda fonte | As 483 votações sem hora própria foram corrigidas; nenhuma ficou com abertura igual ao último voto. No painel, onde dá para comparar, o início antecede o primeiro voto em 31 s na mediana; vem depois em 14 de 2.077 (7 por mais de 60 s). Abertura depois do encerramento: zero. Abre antes de a anterior encerrar: 3,1% nas corrigidas e 2,8% nas demais |
| Votos sem `votado_em` (13.686) | A visão não entrega a coluna. O encerramento usa o fim da segunda fonte. A assinatura sem hora não cria falso repetido |
| Nada da própria votação público antes da abertura | Zero linha, nas 8 tabelas com `id_votacao` |
| Prefixo que a visão entrega | Em todas as 18 tabelas, o número de linhas é o esperado para a última votação de 2024 |
| Função honesta acusada pelo teste | 4 funções (todas as tabelas, entregas da própria votação, orientação em H3, vetor com NaN), 2 votações, 3 horizontes: todas aprovadas, nos dois commits |
| Partido do autor é o da época | Entre autores que mudaram de partido: 99,5% igual ao da data, 0,2% igual ao último |
| Ementa inicial alterada depois | De 5.423 ementas que citam lei, nenhuma cita número posterior ao último do ano da apresentação |
| Entrada em órgão antes de o órgão existir | 35 de 21.702. Antes do primeiro exercício do deputado: 11 |
| Tema visível | Nunca: `publico_em` é o fim do dia da captura |
| Tabelas do núcleo refeitas sem a prova | As 9 saem iguais às gravadas |

## 4. O que olhei do período lacrado

- Não abri à mão nenhum CSV de 2025–2026 nem linha de 2025 em diante do `segunda-fonte.jsonl`. Usei `ler_anual` e `ler_jsonl` com o padrão, que descartam esse período.
- Não rodei `python -m lab base`, `capturar`, `tabelas_para_auditoria_estrutural` nem nada com `incluir_prova=True`.
- Não calculei taxa de Sim, concordância, casamento, troca nem regra nesse período.
- Rodei `canonico.construir(bruto)` com o padrão. Ele lê inteiro o histórico de mandato, que tem eventos de 2025–2026, e os corta. Não olhei essas linhas.
- Contei, nas tabelas de desenvolvimento, quantas linhas têm data de 2025 em diante em três colunas de auditoria (achado 9). Não li os textos ao lado.
- Li `lab/referencia/bancadas.csv`, que tem 5 nomes de bloco que só existem em 2025–2026.
- Li números estruturais já publicados: em `docs/base.md` (contagens da prova, situação da reconciliação), em `relatorios/base.json` (605 votações, 2 divergentes, 0,49%, 5 sem voto individual) e em `docs/notas/segunda-fonte.md` (610 votações extraídas, 608 com grau certo e 2 com provável).
- Li o código de `exploracao/*.py` sem executar.
- Rodei os testes do projeto (161 passam nos cinco arquivos do meu alvo).

## 5. O que não consegui verificar

- **Hora de início das sessões remotas.** Nas 467 votações do portal não há hora de voto para comparar. Um indício a favor de cautela: nelas o registro de abertura antecede o corte em 15 minutos na mediana, contra 4 minutos nas demais.
- **Quantas votações nominais existem em sessões nunca varridas** (316 sessões deliberativas) **e na prova.** Exige rede ou ler o período lacrado.
- **Os furos do lacre no repositório real.** Testei em repositório de teste com o `.gitignore` do projeto e o `commit_congelado` real.
- **`make base` com arquivo alterado.** Só li o código.
- **Qual relógio vale para documento acessório:** a hora declarada ou o registro digitado. A fonte não diz quando a linha apareceu no portal.
- **Ementa trocada sem o marcador, designação lançada com data retroativa e adesão a frente sem registro no diário.** A fonte não guarda histórico.
- **As 83 grafias, uma a uma, contra o cadastro oficial.** Conferi pelo acordo dos votos, não pelo nome.
- **As trocas de E7 contra os testes da base real.** As cópias não tinham a base montada.
- **Se a correção do achado 1 cobre tudo.** Conferi as cinco entregas e a trapaça por trás da visão; não procurei outra coluna com o mesmo efeito em `objetos.py`.
