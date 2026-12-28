# Revisão independente da base, nº 1

Alvo: commit `62858d8`, captura 2026-12-28. Data: 28/12/2026. Todo número de comportamento é de 2019–2024.

**Resultado: 2 achados bloqueiam, 9 são importantes, 7 são menores.** O corte de `votos`, `resultados` e orientações resistiu. Os problemas estão na parada 1, na premissa entregue em H1, no teste de vazamento e no lacre.

- **Bloqueia**: resolver antes de medir regra ou modelo.
- **Importante**: pode distorcer resultado ou deixar passar erro.
- **Menor**: impacto pequeno ou só documental.

## 1. Achados

Os blocos E1 a E9, no fim da seção, reproduzem a evidência.

| Nº | Gravidade | O que é | Evidência | Por que importa |
| --- | --- | --- | --- | --- |
| 1 | **Bloqueia** | **A parada 1 só passa porque votações sem votos individuais não são contadas.** 30 votações do Plenário têm placar no texto oficial e nenhuma linha em `votacoesVotos`. 12 têm o mesmo placar de outra votação do mesmo dia que está na base. 2 são eleições para conselhos (CNJ e CNMP). Sobram **16** sem os votos. | E1. Hoje: 23/2.544 = 0,90%. Com as 16: 39/2.560 = **1,52%**. Limite: 1%. | O caso equivalente que ficou na base (`2312515-18`, placar 322 a 18 e zero Sim/Não) conta como divergência. As 16 somem no filtro `isin(votos)`, sem contagem nem menção em `base.md`. `canonico.py` diz que nenhuma linha é descartada em silêncio. Contar ou não as 16 é decisão de protocolo. |
| 2 | **Bloqueia** | **Em H1, a visão entrega o horário do primeiro voto e a posição da votação no dia.** `Visao.alvo` traz `aberta_em`, `ordem_no_dia`, `id_evento` e `n_proposicoes` em todos os horizontes. O protocolo diz: dia, proposição e tipo, "mais nada". | E2. Um alvo de H1 mostra `aberta_em` 19:07:22 e `ordem_no_dia` 10. Em 2023–2024, a taxa de Sim é 66% na 1ª votação do dia e 55% na 5ª. | É informação do próprio dia, com sinal, entregue na véspera. O contrato a chama de "premissa" e o teste `test_alvo_so_traz_o_que_a_premissa_da` confirma o contrato, não o protocolo. |
| 3 | Importante | **`sessoes.fim` mostra o futuro.** A linha fica pública no início da sessão, mas carrega a hora em que ela terminou. | E3. Em **2.526 de 2.544** votações, a visão H2 contém um `fim` posterior ao corte. | É vazamento pela via oficial (`visao.tabela("sessoes")`). A coluna está marcada "auditoria", mas a visão entrega todas as colunas, sem filtrar por uso. |
| 4 | Importante | **O teste de vazamento não vê data pública errada.** `conferir` só adultera linhas com `publico_em` no corte ou depois. Se a data está errada, a linha não é adulterada. | E3. `conferir` aprova uma função que lê `sessoes.fim`. | O teste valida o corte, não as datas. O achado 3 passa por ele. |
| 5 | Importante | **O envenenamento é parcial.** Não mexe em `voto_bruto`, `partido_bruto`, `orientacao_bruta`, `sim_oficial`, `nao_oficial`, `*_na_descricao`, `n_obstrucao`, `elegivel`, `uf`, `condicao`, obstrução, existência das linhas nem na tabela `votacoes`. | E4. De 9 funções que leem a tabela inteira, `conferir` pega 1 (`aprovacao`). | O protocolo (seção 9) promete adulterar "tudo". Para participação o teste é cego: contar quantas vezes o deputado votará no futuro passa. |
| 6 | Importante | **Os testes não protegem as datas públicas nem a elegibilidade.** | E5. Com a base refeita a cada mutação, os 49 testes passam com: `sessoes` pública 1 dia antes; presença pública no início da sessão; abertura pública à 0h; apresentação pública desde 2019; `elegivel` sempre verdadeiro; federação abaixo de bloco; proposição de maior id. Sem refazer a base, também passam ao desligar o veneno de `resultados`, de orientações, de eventos ou de presenças. | Uma regressão nessas regras entraria sem aviso. A única função trapaceira testada lê `votos.escolha`. |
| 7 | Importante | **O lacre é furável e o teste dele só procura um texto.** (a) `carregar_prova` aceita qualquer arquivo como registro, fora do Git, com qualquer commit ancestral. (b) O teste só lê `lab/*.py` e só reconhece `/ "prova"`. (c) `canonico.construir` e `ler_anual` devolvem 2025–2026 a quem chamar. | E6. Um registro falso com o primeiro commit do repositório é aceito. 6 de 7 formas de ler a prova passam pelo teste. | A prova só abre uma vez. `lacre.py` promete registro "versionado" e método congelado, e o código não confere nenhum dos dois. |
| 8 | Importante | **O PSB herda a orientação de um bloco que aparentemente já deixou.** Desde fev/2024 ele tem linha própria. Em 42 votações essa linha está vazia, e a regra desce para `Bl UniPpFdrPsdbCid...`. | E7. São 448 votos Sim/Não. Em dez/2024 a concordância é **19%** em 110 votos; com linha própria, 93%. De fev. a nov/2024, a herança coincidiu com o voto em 86% a 100%: o dano medido está em dezembro. O PSB é o único partido nessa situação. | Contamina H3 e a regra simples 6. `LEIA-ME.md` diz que quem volta a orientar sozinho deixa de herdar do bloco na mesma votação; com linha vazia, isso não ocorre. A tabela não tem vigência. O mesmo pode ocorrer em 2025–2026, onde não dá para conferir. |
| 9 | Importante | **O mesmo conjunto de votos aparece em mais de uma votação.** 21 votações formam 10 grupos com deputados, horários e votos idênticos. | E8. Em 5 pares as duas votações são elegíveis: `2417025-45`/`2420577-7`, `2414224-6`/`259094-181`, `2315020-6`/`508965-161`, `2447901-6`/`2399598-108`, `531331-317`/`2293985-5`. | Conta a mesma votação duas vezes no histórico e na avaliação. Nada na base sinaliza. Os outros grupos têm ao menos uma votação já inelegível. |
| 10 | Importante | **Votações não elegíveis continuam no histórico.** O protocolo diz que saem. A visão não as filtra nem avisa. | E2. Na última votação de 2024, a visão H2 traz **1.288** votos de votações não elegíveis. | Em parte delas os votos são de outra votação (achado 9). Cada regra e modelo teria de lembrar de filtrar, com uma coluna marcada "não entra em modelo". |
| 11 | Importante | **Em outra data, `make base` pode não reproduzir os números e mesmo assim termina com sucesso.** Se um arquivo da fonte muda, ele avisa, regrava `docs/` e `relatorios/` com o rótulo da captura antiga e sai com código 0. | E9. Com um arquivo alterado: saída 0, 49 testes passam e `base.json` lista o hash do manifesto, não o do arquivo usado. O teste do manifesto se desliga quando há mudança. | A própria documentação diz que a Câmara regenera os arquivos todo dia. "Um comando reproduz os números" só vale enquanto a fonte não mudar. `base.md` traz um aviso, o que atenua. |
| 12 | Menor | **A mesma espécie de votação recebe tipos diferentes.** Urgência aparece ora como `REQ`, ora como o tipo do projeto. | Entre descrições com "Requerimento de Urgência", `REQ` é 0 de 23 em 2019 e 39 de 73 em 2021. | A regra 3 usa o tipo. `REQ` tem 92% de aprovação e mistura objeto com hábito de cadastro. |
| 13 | Menor | **A evidência da D-012 parece comparar objetos diferentes.** Dos 12 "requerimentos de urgência rejeitados", 10 têm descrição genérica ("Rejeitado o Requerimento"). O registro anterior é a última apresentação na proposição, não o objeto votado. | `352989-160` e `352989-165` usam o mesmo registro de 2019 e foram votadas no mesmo dia de 2022, com placares 8 a 379 e 5 a 296. | O "86% contra 17%" de `base.md` não prova que a redação muda com o desfecho. Excluir a coluna continua sendo a escolha segura. |
| 14 | Menor | **Em H3, a lista de partidos revela quem não votou.** `orientacao_por_partido` só tem linha para partido com voto registrado naquela votação. | Em 200 votações sorteadas, 84 de 4.728 pares partido-votação com deputado em exercício não têm linha. | Vaza um pouco do alvo de participação. |
| 15 | Menor | **O manifesto não guarda a hora da captura.** | `capturado_em` falta em **59 de 59** arquivos (E9). `coleta.py` promete a hora. | A procedência fica só na data do nome do arquivo. |
| 16 | Menor | **`conferir` acusa função honesta que devolve vetor numpy com NaN.** `_iguais` compara listas, e NaN é diferente de NaN. | `vazamento._iguais(np.array([np.nan]), np.array([np.nan]))` dá `False`. | Alarme falso. |
| 17 | Menor | **O `Makefile` não confere a versão do Python.** `numpy==2.5.3` exige 3.12 ou mais. | Metadado `Requires-Python` do pacote. O README não cita versão. | Em máquina com 3.11 a instalação falha. |
| 18 | Menor | **A prova carregada sozinha não tem o histórico de mandato anterior a 2025.** `separar` corta `eventos_de_mandato` por data e `carregar_prova` devolve só o lado da prova. | Leitura de código. O próprio `__main__.py` junta os dois lados à mão para a auditoria. | Quem abrir a prova sem juntar os dois lados terá universo e históricos errados na única abertura. |

### Comandos

Rodar na raiz do repositório. Salvar o preâmbulo como `/tmp/pre.py` e cada bloco como outro arquivo em `/tmp`; executar com `PYTHONPATH=.:/tmp .venv/bin/python /tmp/bloco.py`.

```python
# pre.py
import numpy as np, pandas as pd
from pathlib import Path
from lab import canonico as K, contratos, lacre, tempo, vazamento
B = Path("dados/bruto/2026-12-28")
D = lacre.carregar_desenvolvimento("dados/canonico/2026-12-28")
v, r, vt = D["votacoes"], D["resultados"], D["votos"]
base = tempo.Base(D)
```

```python
# E1: votações com placar e sem votos individuais
from pre import *
x = pd.concat([K.ler_csv(B / f"votacoes-{a}.csv") for a in range(2019, 2025)])
q = x[(x.siglaOrgao == "PLEN") & ~x.id.isin(r.id_votacao)].copy()
q["sim"] = [K.placar_na_descricao(t)[0] for t in q.descricao]
q["nao"] = [K.placar_na_descricao(t)[1] for t in q.descricao]
q = q[q.sim.notna()]
gemea = [((r.data == t.data) & (r.sim_na_descricao == t.sim) & (r.nao_na_descricao == t.nao)).any() for t in q.itertuples()]
falta = q[~np.array(gemea) & ~q.descricao.str.contains("Eleit", na=False)]
print(len(q), sum(gemea), len(falta), falta.id.tolist())
print(23 / 2544, (23 + len(falta)) / (2544 + len(falta)))
# 30 12 16 [...]   0.00904  0.01523
```

```python
# E2: alvo em H1, sinal da ordem, inelegíveis no histórico
from pre import *
print(base.visao("2080470-78", "H1").alvo)
s = vt[vt.escolha.notna() & (vt.data >= "2023-01-01")].merge(v[["id_votacao", "ordem_no_dia"]], on="id_votacao")
print(s.escolha.eq("Sim").groupby(s.ordem_no_dia.clip(upper=6)).mean())
h = base.visao(v.id_votacao.iloc[-1], "H2").tabela("votos")
print(h.id_votacao.isin(r[~r.elegivel].id_votacao).sum())
# ordem 1: 0.664 ... ordem 5: 0.547   |   1288
```

```python
# E3: sessoes.fim no futuro, e conferir aprova
from pre import *
print(sum((base.ate("sessoes", t.aberta_em).fim > t.aberta_em).any() for t in v.itertuples()), len(v))
print(vazamento.conferir(D, "2230573-7", "H2", lambda V: V.tabela("sessoes").fim.max()))
# 2526 2544   |   True
```

```python
# E4: funções que leem a tabela inteira; True = o teste não pegou
from pre import *
T = lambda V, n: V._base._tabelas[n]
F = {
 "sim_oficial": lambda V: T(V, "resultados").sim_oficial.sum(),
 "sim_na_descricao": lambda V: T(V, "resultados").sim_na_descricao.sum(),
 "n_obstrucao": lambda V: T(V, "resultados").n_obstrucao.sum(),
 "elegivel": lambda V: T(V, "resultados").elegivel.sum(),
 "voto_bruto": lambda V: (T(V, "votos").voto_bruto == "Sim").groupby(T(V, "votos").id_deputado).mean(),
 "obstrucao": lambda V: (T(V, "votos").voto == "Obstrução").sum(),
 "quantas vezes vota": lambda V: T(V, "votos").groupby("id_deputado").size(),
 "orientacao_bruta": lambda V: (T(V, "orientacoes").orientacao_bruta == "Sim").sum(),
 "aprovacao": lambda V: T(V, "resultados").aprovacao.sum(),
}
for n, f in F.items(): print(n, vazamento.conferir(D, "2230573-7", "H2", f))
# só "aprovacao" dá False
```

**E5.** Fazer em uma cópia do repositório, nunca no original. Trocar uma linha, rodar `python -m lab base` e `pytest -q`, desfazer. Em `lab/canonico.py`:

| Trecho | Troca | Resultado |
| --- | --- | --- |
| `"publico_em": _instante(eventos["dataHoraInicio"]),` | somar `- pd.Timedelta("1D")` | 49 passam |
| `fim["publico_em"] = fim[["fim", "ultima_votacao"]].max(axis=1)` | `fim["publico_em"] = sessoes.set_index("id_evento")["inicio"]` | 49 passam |
| `"publico_em": _instante(nominais["ultimaAberturaVotacao_dataHoraRegistro"]),` | `"publico_em": nominais["data"],` | 49 passam |
| `"publico_em": _instante(nominais["ultimaApresentacaoProposicao_dataHoraRegistro"]),` | `"publico_em": pd.Timestamp("2019-01-01"),` | 49 passam |
| `resultados["elegivel"] = ...` | `= True` | 49 passam |
| `precedencia=2 if ... else 3` | `precedencia=3 if ... else 2` | 49 passam |
| `ascending=[True, False, True]` | `ascending=[True, False, False]` | 49 passam |

Em `lab/vazamento.py`, trocar o nome da tabela em cada `elif` por `"nunca"`, ou `t = t[~futuro]` por `pass`: 49 passam.

```python
# E6: registro de abertura falso (não carrega a prova)
from pre import *
import re, subprocess
c = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.split()[0]
f = Path("/tmp/abertura-falsa.md"); f.write_text(f"commit do método congelado: `{c}`")
print("aceito:", lacre.commit_congelado(f))
for t in ['pd.read_parquet("dados/canonico/2026-12-28/prova/votos.parquet")', 'pasta.joinpath("prova")', 'pasta / lado',
          'lacre._ler(pasta / f"prova")', 'canonico.construir(bruto)', 'canonico.ler_anual(bruto, "votacoesVotos")', 'pasta / "prova"']:
    print(bool("_prova_para_auditoria_estrutural" in t or re.search(r"/\s*[\"']prova[\"']", t)), t)
# aceito: 58d2f7f...   |   só o último dá True
```

```python
# E7: PSB
from pre import *
o, p = D["orientacoes"], D["orientacao_por_partido"]
h = p[p.via.isin(["federacao", "bloco_pelo_nome", "bloco_por_documento"])]
o = o.assign(partido=o.bancada_bruta.map(K.sigla_de_partido))[["id_votacao", "partido"]]
print(h.merge(o, on=["id_votacao", "partido"]).groupby("partido").size())
s = vt[vt.escolha.notna() & (vt.partido == "PSB") & (vt.data >= "2024-02-01")].merge(p[["id_votacao", "partido", "orientacao", "via"]], on=["id_votacao", "partido"])
s = s[s.orientacao.isin(["Sim", "Não"])]
print(s.escolha.eq(s.orientacao).groupby([s.data.dt.to_period("M"), s.via]).agg(["mean", "size"]))
# PSB 42   |   2024-12: bloco 0.19 (110), direta 0.93 (563)
```

```python
# E8: votações com votos idênticos
from pre import *
g = vt.sort_values("id_deputado").groupby("id_votacao")[["id_deputado", "votado_em", "voto"]].apply(lambda t: hash(tuple(map(tuple, t.astype(str).to_numpy()))))
d = g[g.duplicated(keep=False)].rename("h").reset_index().merge(r[["id_votacao", "elegivel", "n_sim", "n_nao"]], on="id_votacao")
print(len(d), d.h.nunique()); print(d.sort_values("h").drop(columns="h"))
# 21 10
```

**E9.** Em uma cópia do repositório com os brutos ligados por link, acrescentar uma linha vazia a `legislaturas.csv` (arquivo que as tabelas não usam) e rodar `python -m lab base; echo $?`. Saída: "ATENÇÃO: 1 arquivo(s) diferem do manifesto", código 0. Em `relatorios/base.json`, o hash de `legislaturas.csv` segue `3a48fe1c...`; o do arquivo usado era `d1d2412a...`. Hora de captura: `grep -c capturado_em manifestos/captura-2026-12-28.json` dá 0.

## 2. O que tentei derrubar e resistiu

| O que testei | Resultado |
| --- | --- |
| Voto, resultado ou orientação da própria votação visível em H2, ou linha do próprio dia em H1 (300 votações sorteadas) | Zero casos |
| Orientação da própria votação pedida em H1 ou H2 pelos métodos da visão | Dá erro, como previsto |
| Fidelidade aos CSV de 2019–2024 | 1.024.229 votos do Plenário no bruto e na base. Nenhuma chave repetida. Nenhum id de votação em dois arquivos |
| Refazer as tabelas de 2019–2024 e comparar com os parquet | As 9 tabelas saem iguais |
| `votosSim > 0` em votação sem votos individuais | Zero. A falta do achado 1 só aparece no texto |
| Normalização de siglas | Só junta grafias: PATRI, PCdoB e UNIÃO nos votos. Não funde partidos distintos |
| Bancada desconhecida, ou duas linhas do mesmo partido ou do Governo na mesma votação | Zero |
| Blocos de composição documentada, fora o PSB | Sem queda abrupta por trimestre. CIDADANIA, PSDB, PATRIOTA e PRD ficam entre 0,6 e 0,9 |
| Textos de `registros_previos` anteriores à abertura | 40 têm palavras como "aprovado". Li o começo de todos (cerca de 220 caracteres): falam de etapas anteriores ou do parecer, não do resultado da própria votação |
| Registros prévios com horário posterior à abertura | 283 existem e o corte os esconde |
| `n_proposicoes` e coincidência de prefixo como sinal do desfecho | Há associação forte, mas ela acompanha o tipo de objeto (urgência). Entre urgências, os poucos rejeitados (11) têm o mesmo formato dos aprovados. Amostra pequena |
| Exercício: duas legislaturas, sobreposição, empate de horário | Nenhum intervalo da 56ª fica aberto. Nenhuma sobreposição. Nenhum empate termina fora de exercício. Universo de 511 a 513 |
| Votos fora do universo | 22, de 13 deputados. Irrelevante |
| Partido lançado com atraso | Nos 155 votos em que voto e histórico divergem, o voto já traz o partido do evento seguinte, até 19 horas depois. Não achei troca lançada para trás |
| Primeiro voto isolado que antecipe o corte | 1 votação (`2276120-16`), com 21 minutos entre o primeiro e os seguintes |

## 3. O que olhei do período lacrado

- Não abri à mão nenhum parquet de `prova/` nem CSV de 2025–2026.
- Não calculei taxa de Sim, concordância, acerto de regra nem modelo nesse período.
- Rodei `canonico.construir`, que lê todos os anos, e descartei o lado da prova sem olhar.
- Rodei `python -m lab base` 8 vezes em uma cópia no rascunho. Ele refaz a auditoria estrutural da prova. Vi a linha final: 603 votações e 0,332% de divergência.
- Rodei os testes do projeto. Um deles lê só a coluna `data` das votações da prova.
- Li em `docs/base.md`, depois da minha análise, os números estruturais já publicados. Também li os nomes de bloco de 2025–2026 em `bancadas.csv`.

## 4. O que não consegui verificar

- **Quantas votações da prova têm placar e não têm votos.** Exige ler o texto do resultado de 2025–2026. Preferi não abrir. A auditoria estrutural pode medir só a contagem.
- **Se as 16 votações do achado 1 têm votos em outra fonte.** Procurei só por placar igual no mesmo dia.
- **Se o PSB saiu formalmente do bloco em 2024.** Inferi pela linha própria e pela concordância. Não consultei documento.
- **Composição dos blocos nas fontes citadas.** Não abri os endereços.
- **Lançamento retroativo no histórico da API.** A fonte não traz a data do lançamento. Só testei os sinais indiretos da seção 2.
- **`make base` em máquina limpa de verdade.** Não baixei dados de novo nem recriei o ambiente.
- **Se a D-012 vale.** O achado 13 derruba a evidência apresentada, não a hipótese.
