# Segunda fonte dos votos individuais

Relatório para o coordenador. Dados de 2019–2024, captura de 28/12/2026. Código: `lab/segunda_fonte.py`. Testes: `testes/test_segunda_fonte.py`.

## 1. Resultado

A segunda fonte virou parte da base. São páginas do site da Câmara, fora dos arquivos de Dados Abertos. Foram varridas todas as sessões com votação nominal, e as correções saem de regra, sem lista de ids.

| Medida, 2019–2024 | Valor |
| --- | --- |
| Votações da base que casam com grau certo | **2.544 de 2.544** |
| Votos iguais nas duas fontes, fora as trocadas | **1.021.862 de 1.021.862**, em 2.538 votações |
| Votações sem voto recuperadas | **16**, todas com contagem igual ao placar do texto |
| Votações com votos de outra, corrigidas | **6**, todas com contagem igual ao placar do texto |
| Obstruções que faltavam | **5.036**, em 92 votações de 2020 e 2021 |
| Votações em que `aberta_em` erra por mais de 2 minutos | **472** |
| Votações, fora as trocadas, com a orientação de outra | **3** |
| **Parada 1** | **0,70% (18 de 2.563)**; na primeira medida, 1,52% |
| Votações da Câmara que só a segunda fonte tem | 10: 2 entram na base, 1 com quórum fica fora, 7 sem quórum |

Arquivo atual, com todos os eventos do Plenário: `dados/bruto/2026-12-28/segunda-fonte.jsonl.novo`, 57.929.166 bytes, 3.320 votações.

`sha256: ada487e6f257789c46d69c7e8edf3f0de7c44834155039c9599d7663a8de04fb`

Ele contém, sem mudança, todas as linhas do arquivo anterior (`1916e940…`) e mais 145.

## 2. O que cada fonte respondeu

| Fonte | Resposta | Serve? |
| --- | --- | --- |
| Portal, por sessão: `/presenca-comissoes/votacao-portal?reuniao=56263` | 200. Lista as votações da sessão: `<option value="8936"> PL Nº 2788/2019 - SUBSTITUTIVO DA CCJ (Nominal)`. Nas sessões virtuais traz início, fim, placar e votos | **Sim.** Índice de tudo e fonte dos votos nas sessões virtuais |
| Painel: `/internet/votacao/mostraVotacao.asp?ideVotacao=8936` | 200. "Lista de Votantes" da Secretaria-Geral da Mesa: `Início da votação: 25/06/2019 20:13`, `Sim: 328`, `Não: 62`, partido, UF e voto | **Sim.** Fonte principal. Número sem votação devolve 200 com a página vazia |
| SitCamaraWS por id: `/SitCamaraWS/Proposicoes.asmx/ObterVotacaoProposicaoPorID?idProposicao=2201532` | 200, XML com `ideCadastro`, partido, UF e voto | **Só para conferir.** Traz todas as datas juntas, inclusive o período lacrado |
| SitCamaraWS por sigla: `...ObterVotacaoProposicao?tipo=PL&numero=2788&ano=2019` | 200, mesmo conteúdo. Para o PL 5977/2019, 404: `A proposicao nao possui dados de votacao de plenario.` | Mesmo limite. Por id, o mesmo caso dá 400: `Numero da proposicao invalido` |
| `/presenca-comparecimento/votacao-portal?reuniao=56263` | 404, "Página não encontrada" | Não. O caminho certo é `presenca-comissoes` |
| API v2 `/votacoes/{id}/votos` | `{"dados":[],...}` nas 16 | Não |
| API v2 `/proposicoes/{id}/votacoes` e `/eventos/{id}/votacoes` | 200. Listam as votações, sem votos | Não |
| Arquivos anuais em XML e JSON (2019, 2020, 2021 e 2024) | 200. Nenhuma das 16 aparece. A busca foi validada com ids conhecidos em 2019 (XML e JSON) e 2024 (JSON) | Não. Têm a mesma falta do CSV |

Nenhum host foi bloqueado pela rede. Algumas conexões caíram no meio e foram repetidas.

## 3. As 16 votações sem votos

Todas casam com grau **certo**: placar igual ao do texto e registro logo depois do fim da votação. Nenhum nome ficou sem id.

| Id | Data | Fonte e nº | Sim–Não no texto | Sim–Não recuperado | Registros | Ids e votos no SitCamaraWS |
| --- | --- | --- | --- | --- | --- | --- |
| 2201532-47 | 25/06/2019 | painel 8936 | 328–62 | 328–62 | 393 | iguais |
| 2216788-10 | 04/09/2019 | painel 9090 | 330–98 | 330–98 | 429 | iguais |
| 2208720-38 | 15/10/2019 | painel 9185 | 14–248 | 14–248 | 320 | iguais |
| 2197504-81 | 19/11/2019 | painel 9247 | 387–7 | 387–7 | 399 | iguais |
| 2227917-39 | 04/12/2019 | painel 9288 | 49–230 | 49–230 | 280 | iguais |
| 2229504-35 | 26/08/2020 | portal 33378 | 53–384 | 53–384 | 438 | não cobre |
| 2261121-95 | 10/12/2020 | portal 35594 | 96–264 | 96–264 | 361 | não cobre |
| 2205645-95 | 14/12/2020 | portal 35727 | 41–361 | 41–361 | 402 | não cobre |
| 2270800-75 | 25/02/2021 | portal 38956 | 146–319 | 146–319 | 479 | não cobre |
| 2270800-88 | 26/02/2021 | portal 38994 | 178–302 | 178–302 | 484 | não cobre |
| 257161-385 | 13/05/2021 | painel 9614 | 321–129 | 321–129 | 453 | não cobre |
| 2268416-42 | 26/05/2021 | painel 9696 | 124–251 | 124–251 | 376 | iguais |
| 2270902-52 | 08/06/2021 | painel 9743 | 326–76 | 326–76 | 404 | iguais |
| 2285889-98 | 06/10/2021 | painel 10202 | 266–109 | 266–109 | 376 | iguais |
| 2452037-91 | 18/09/2024 | painel 12392 | 292–167 | 292–167 | 461 | iguais |
| 2194861-88 | 12/12/2024 | painel 12649 | 205–91 | 205–91 | 298 | iguais |

São 6.353 registros. "Registros" inclui abstenção, obstrução e Artigo 17.

### As "gêmeas"

**Confirmado.** As 12 votações sem voto que têm gêmea na base são registro duplicado: cada par corresponde a uma única votação oficial. Não há voto a recuperar.

| Sem voto | Na base | Painel ou portal |
| --- | --- | --- |
| 2186621-100 | 2186621-101 | 8950 |
| 2242322-6 | 2242322-7 | 30369 |
| 609753-114 | 609753-117 | 11277 |
| 2196833-368 | 2372099-6 | 11540 |
| 2387035-21, 2224999-63, 602764-117 | 2309053-157 | 11717 |
| 2344909-63, 2344909-64 | 2344909-65 | 11828 |
| 2424952-8 | 2424952-9 | 12104 |
| 2352476-158 | 2448947-5 | 12292 |
| 347421-215 | 2481282-8 | 12682 |

As três linhas do painel 11717 ficam com grau provável, porque o registro saiu 19 minutos depois do fim. Não são trocadas.

As duas eleições (2372858-4, CNJ, e 2377258-4, CNMP) aparecem no painel com quem votou, sem o voto. São secretas. O mesmo vale para `2312515-18`, que está na base com 348 votos vazios: é a votação de Antonio Anastasia (PDL 1118/2021).

## 4. Os 13 casos de diferença grande

**Seis tinham os votos de outra votação.** A dona é a que a base já trata como tal.

| Id com votos errados | Dona dos votos | Placar no texto | Na base | Recuperado |
| --- | --- | --- | --- | --- |
| 2165194-100 | 2165194-103 | 71–224 | 343–6 | 71–224 |
| 2271124-70 | 2269911-61 | 276–155 | 122–271 | 276–155 |
| 2313735-59 | 2313735-55 | 261–132 | 262–141 | 261–132 |
| 2313735-62 | 2313735-55 | 242–116 | 262–141 | 242–116 |
| 2318737-57 | 2319129-70 | 33–370 | 175–235 | 33–370 |
| 2399598-70 | 2269745-90 | 35–375 | 315–87 | 35–375 |

Os votos recuperados das seis são iguais, id por id, aos do SitCamaraWS. São 2.297 registros.

**Sete têm votos certos e texto errado.** Os 2.902 votos da base são iguais aos da segunda fonte.

| Id | Texto | Votos e segunda fonte | Sinal de digitação |
| --- | --- | --- | --- |
| 2249946-53 | 395–89, total 477 | 395–82 | 395+82 = 477 |
| 2256130-40 | 71–379, total 451 | 71–389 | Texto coerente entre si; decide a segunda fonte |
| 2274204-97 | 188–295, total 415 | 118–295 | 118+295+2 = 415 |
| 2270789-103 | 133–139, total 275 | 133–319 | 139 no lugar de 319 |
| 2279744-57 | 277–177, total 400 | 277–117 | 277+117+6 = 400 |
| 2313781-74 | 107–208, total 326 | 107–218 | 107+218+1 = 326 |
| 2345378-38 | 327–27, total 354 | 337–27 | Texto coerente entre si; decide a segunda fonte |

Os sete casam com grau **certo** por votos e hora. A regra não os troca, porque a segunda fonte também não bate com o texto.

As 9 "diferenças pequenas" estão no mesmo caso: votos certos, texto errado.

## 5. Os 10 grupos de votos idênticos

- **5 grupos são a mesma votação registrada duas vezes.** Uma linha basta: `2417025-45`/`2420577-7`, `2414224-6`/`259094-181`, `2315020-6`/`508965-161`, `2447901-6`/`2399598-108` e `531331-317`/`2293985-5`.
- **5 grupos são votos copiados para a votação errada.** São os seis casos da seção 4. Com os votos certos, voltam a ser votações distintas.
- **Há um 11º par, que a assinatura atual não vê:** `2229308-64`/`2229308-65`, de 14/04/2020. É uma votação só (portal 28910), com os mesmos deputados e votos. A hora difere porque a base repete nela a hora do registro.

## 6. A segunda fonte é confiável?

**Concorda em tudo que as duas têm.** Fora as 6 trocadas, os 1.021.862 votos da base existem na segunda fonte com o mesmo valor. O que a segunda fonte tem a mais são só obstruções. O controle de 50 votações da primeira etapa (semente 20261228) deu o mesmo: 20.158 de 20.158.

**Não é medição independente.** Concordância total indica que as duas publicações saem do mesmo registro eletrônico. O teste mostra que a segunda fonte publica os mesmos votos. Não mostra que o registro original está certo. A conferência à parte continua sendo o placar do texto.

Na primeira etapa, em 242 votações, os ids obtidos pelo nome e os votos também foram iguais aos do SitCamaraWS.

### Horário de abertura

| Ano | `aberta_em` difere do início em mais de 2 min | Todos os votos com a mesma hora | Votação trocada |
| --- | --- | --- | --- |
| 2019 | 1 | 0 | 1 |
| 2020 | 372 | 373 | 0 |
| 2021 | 95 | 94 | 1 |
| 2022 | 3 | 0 | 3 |
| 2023 | 0 | 0 | 0 |
| 2024 | 1 | 0 | 1 |
| **Total** | **472** | **467** | **6** |

- Em 467 votações, de 31/03/2020 a 18/03/2021, a base repete em todos os votos a hora do registro do resultado. A abertura fica atrasada em 12 minutos na mediana, e em até 2 horas.
- Fora essas e as trocadas, nenhuma votação difere em mais de 2 minutos. Por isso a correção só mexe onde os votos não têm hora própria.

### Obstruções

Faltam 4.168 em 66 votações de 2020 e 868 em 26 de 2021, entre 14/04/2020 e 18/03/2021. Sim e Não não mudam. Quem obstruiu aparecia como sem voto, o que distorce o alvo de participação nesse período.

### Orientações

Em 50.924 pares de votação e bancada, 50.857 são iguais. As 67 divergências estão em 6 votações:

| Votação | Bancadas divergentes | A da base bate com a maioria da bancada | A da segunda fonte bate | Trocada? |
| --- | --- | --- | --- | --- |
| 2256130-44 | 21 de 28 | 8 de 24 | 22 de 22 | Sim |
| 2260971-103 | 26 de 27 | 1 de 22 | 21 de 23 | Sim |
| 2253778-117 | 14 de 28 | 16 de 24 | 19 de 19 | Sim |
| 2242888-115 | 3 de 25 | 20 de 21 | 23 de 23 | Não |
| 2242583-25 | 2 de 2 | 2 de 2 | sem orientação | Não |
| 2253778-118 | 1 de 28 | 23 de 24 | 24 de 24 | Não |

A regra troca quando mais de 5 bancadas divergem e a orientação da base é idêntica à de outra votação do dia. O limite de 5 é o mesmo já usado para votos. Foi fixado depois de ver estes seis casos, então vale como escolha de 2019–2024.

## 7. O que só a segunda fonte tem

A coleta partia das sessões que os arquivos já ligavam a votação nominal. Agora parte de todo evento em que o Plenário pode ter votado: sessão de qualquer tipo, evento realizado no Plenário e sessão de qualquer votação do Plenário.

| 2019–2024 | Antes | Agora |
| --- | --- | --- |
| Eventos varridos | 505 | **1.905** |
| Votações nominais no arquivo | 2.565 | **2.691** |
| Sessões com alguma votação nominal | 505 | 551 |

As 126 votações novas são quase todas de outra natureza:

| Natureza | Votações sem par na base | O que são |
| --- | --- | --- |
| Congresso Nacional | 113 | Vetos, PLN e PRN, votados em sessão conjunta. Não são votações da Câmara |
| Eleição | 11 | Mesa Diretora, CNJ, CNMP e TCU. Voto secreto |
| **Câmara** | **10** | Tabela abaixo |

| Data | Item | Votação | Sim–Não | Com quórum? | Situação |
| --- | --- | --- | --- | --- | --- |
| 19/05/2021 | 9639 | MPV 1031/2021, redação final | 297–143 | Sim | **Entra na base** como `2270789-108` |
| 20/05/2021 | 9653 | MPV 1018/2020, redação final | 313–113 | Sim | **Entra na base** como `2267811-81` |
| 20/04/2021 | 9486 | PL 5595/2020, admissibilidade dos destaques | 123–264 | Sim | Sem registro nos arquivos |
| 22/05/2019 | 8835 | MPV 870/2019, processo nominal | 100–105 | Não | Sem efeito |
| 17/06/2019 | 8927 | PL 1292/1995, adiamento da votação | 5–229 | Não | Sem efeito |
| 06/08/2019 | 8997 | PEC 6/2019, adiamento da votação | 87–15 | Não | Sem efeito |
| 06/10/2020 | 34282 | MPV 993/2020, retirada de pauta | 9–213 | Não | Sem efeito |
| 15/07/2021 | 9920 | REQ 1528/2021, não realizar sessões | 207–43 | Não | Sem efeito |
| 22/11/2023 | 11860 | PL 4035/2023, destaque 1 | 186–49 | Não | Sem efeito |
| 11/09/2024 | 12387 | PL 1847/2024, emenda de redação | 186–52 | Não | Sem efeito |

As 8835 e 34282 não apareciam na revisão: vieram da varredura nova.

### As sete sem quórum são votações que não valeram

- **Falta quórum em todas.** O total, sem contar obstrução, vai de 117 a 255. O mínimo é 257.
- **A sessão acaba ali.** Em seis ela encerra de 0 a 4 minutos depois do fim da votação. A exceção é a 34282, em que encerra 49 minutos depois. Em nenhuma há outra votação nominal ou registro depois.
- **A matéria pode voltar.** A emenda de redação do PL 1847/2024 foi votada de novo no dia seguinte, com 231–54.

A causa é inferência a partir desses sinais. A fonte não escreve "sem quórum".

**`tem_quorum` não usa Sim mais Não ≥ 257, como pedido.** Usa Sim, Não, abstenção e quem preside, que é o "Total Quorum" do painel. Com esse critério, nenhuma votação casada da base fica abaixo de 257, e o menor valor é exatamente 257. Só com Sim mais Não, dez votações válidas seriam marcadas como sem quórum. As 10 da tabela dão o mesmo resultado pelos dois critérios.

### Quando uma sobra entra na base

Precisa de tudo isto:

1. Um único registro do Plenário sem voto e sem placar que coincida em três sinais: abertura a até 2 minutos do início, resultado registrado logo depois do fim e mesma proposição. O registro também só pode servir a uma sobra.
2. Quórum.
3. Todos os nomes com id.
4. Contagem da lista igual ao placar da própria página.

O item 4 é mais fraco que nas 16 anteriores, porque aqui o texto não traz placar. Por isso as duas ficam como "sem placar no texto", e não como "confere". Em compensação, o texto de ambas diz "Aprovada a Redação Final" e o título no painel é "REDAÇÃO FINAL".

Testei só os dois sinais de hora em 2.571 votações já casadas. Eles apontaram uma única votação em 425 casos e acertaram 420. A exigência de proposição igual e de par único existe por causa dos 5 erros.

### Parada 1

| Leitura, 2019–2024 | Divergem | Taxa |
| --- | --- | --- |
| Primeira medida, sem a segunda fonte | 39 de 2.560 | 1,52% |
| Só a base | 17 de 2.562 | 0,66% |
| **Base e as com quórum que faltam** | **18 de 2.563** | **0,70%** |
| Base e todas | 25 de 2.570 | 0,97% |

- **Recomendo a segunda leitura da base, 0,70%.** Votação sem quórum não produz resultado, então não há placar oficial de que divergir. As três leituras devem ser publicadas.
- As 17 são 7 textos com erro grande, 9 com erro pequeno e a votação secreta `2312515-18`. Em 16 delas o erro é do texto.
- O responsável decidiu manter o limite de 3%. Todas as leituras ficam também abaixo de 1%.

## 8. As regras

**Casamento.** Compara a votação da base com as da segunda fonte no mesmo dia, por três sinais: placar do texto, hora do registro (de 1 minuto antes a 15 depois do fim) e votos Sim e Não de cada deputado.

| Grau | Condição | Votações da base |
| --- | --- | --- |
| certo | placar e hora | 2.458 |
| certo | votos e hora | 71 |
| certo | placar e votos | 15 |
| provável | um sinal só | 0 (3 entre as sem voto) |
| sem par | nenhuma candidata, ou mais de uma | 0 |

Placar e hora têm precedência. É isso que revela a votação com os votos de outra.

**Troca.** Exige grau certo, todos os nomes com id e contagem recuperada igual ao placar do texto. Além disso, a fonte primária não tem voto nenhum, ou difere do texto em mais de 5 votos (`canonico.DIFERENCA_GRANDE`). A regra chega sozinha às 16 e às 6.

**Registro duplicado.** Dois ids que casam com a mesma votação oficial são um registro só. Vale o que tem votos que conferem; no empate, o de menor id. Na base são 6 pares: os 5 da seção 5 e o 11º.

**Lacre.** Cada linha do JSONL começa pela data. Com `incluir_prova=False`, a linha de 2025 em diante é descartada por esse prefixo, sem ser interpretada.

## 9. O que editar para integrar

A integração anterior já está no repositório. `construir_votacoes_e_votos` não muda: as duas votações novas entram por `votos_a_trocar`. Falta o patch da parada 1, que passou em `git apply --check`:

```diff
--- a/lab/__main__.py
+++ b/lab/__main__.py
@@ -97,2 +97,4 @@
     da_prova = pd.to_datetime(sem_voto["data"]) >= pd.Timestamp(contratos.LACRE_INICIO)
+    sobras = segunda_fonte.sobras(bruto, incluir_prova=True)
+    sobra_da_prova = sobras["data"] >= contratos.LACRE_INICIO
     medidas = {
@@ -100,4 +102,4 @@
         "arquivos": {nome: {"bytes": meta["bytes"], "sha256": meta["sha256"]} for nome, meta in sorted(arquivos.items())},
-        "desenvolvimento": qualidade.estrutural(desenvolvimento, desenvolvimento["eventos_de_mandato"], sem_voto[~da_prova]),
-        "prova": qualidade.estrutural(prova, todos_os_eventos, sem_voto[da_prova]),
+        "desenvolvimento": qualidade.estrutural(desenvolvimento, desenvolvimento["eventos_de_mandato"], sem_voto[~da_prova], sobras[~sobra_da_prova]),
+        "prova": qualidade.estrutural(prova, todos_os_eventos, sem_voto[da_prova], sobras[sobra_da_prova]),
         "comportamento": qualidade.comportamento(desenvolvimento),
--- a/lab/qualidade.py
+++ b/lab/qualidade.py
@@ -14,3 +14,3 @@
 
-from . import tempo
+from . import segunda_fonte, tempo
 
@@ -48,3 +48,3 @@
 
-def estrutural(tabelas: dict[str, pd.DataFrame], eventos_para_universo: pd.DataFrame, sem_voto: pd.DataFrame | None = None) -> dict:
+def estrutural(tabelas: dict[str, pd.DataFrame], eventos_para_universo: pd.DataFrame, sem_voto: pd.DataFrame | None = None, sobras: pd.DataFrame | None = None) -> dict:
     """Medidas que não dependem do sentido do voto.
@@ -53,2 +53,3 @@
     individual na fonte (saída de `canonico.sem_voto_individual`, já do lado certo do lacre).
+    `sobras`: votações nominais que só a segunda fonte tem (saída de `segunda_fonte.sobras`, idem).
     """
@@ -107,3 +108,10 @@
     }
-    m["reconciliacao"]["pct_que_diverge_contando_perdidas"] = _pct(len(divergem) + len(perdidas), len(re_) + len(perdidas))
+    # Votações nominais que os arquivos omitem por inteiro e só a segunda fonte tem. As com quórum
+    # valeram e contam na parada; as sem quórum não produziram resultado e ficam só à vista.
+    so_la = {"fora_com_quorum": 0, "fora_sem_quorum": 0} if sobras is None else segunda_fonte.contagem_das_sobras(sobras)
+    m["reconciliacao"]["so_na_segunda_fonte"] = so_la
+    faltam = len(perdidas) + so_la["fora_com_quorum"]
+    todas = faltam + so_la["fora_sem_quorum"]
+    m["reconciliacao"]["pct_que_diverge_contando_perdidas"] = _pct(len(divergem) + faltam, len(re_) + faltam)
+    m["reconciliacao"]["pct_que_diverge_contando_todas"] = _pct(len(divergem) + todas, len(re_) + todas)
     # Parada 1, leitura literal: a contagem de votos difere do placar oficial. Uma votação
```

Testado em uma cópia, só com 2019–2024: 2.562 votações, nenhuma chave repetida, `pct_que_diverge_contando_perdidas` em 0,702 e `pct_que_diverge_contando_todas` em 0,973.

Falta também:

1. **Trocar o arquivo.** `segunda-fonte.jsonl.novo` passa a `segunda-fonte.jsonl`. O manifesto e o livro de capturas precisam do hash novo.
2. **Amostra de curadoria e números publicados.** Duas votações a mais mudam o sorteio e as contagens.
3. **`lab/relatorio.py`**, se quiser mostrar as três leituras em `docs/base.md`.

## 10. Coleta

- **2.496 eventos:** 1.905 de 2019–2024 e 591 de 2025–2026. O cache tem 5.812 páginas e 793 MB, fora do Git.
- **Tempo:** a primeira varredura levou cerca de 15 minutos; a ampliação, mais 10. Do cache, 17 segundos.
- **Determinismo:** o sha256 só depende do conteúdo extraído. Três páginas baixadas de novo vieram idênticas byte a byte.
- **11 páginas sem votação**, 9 delas de 2019–2024: são eleições, em que o painel não mostra resultado.
- **Captura nova:** hoje cada captura baixa tudo outra vez. Copiar o cache das sessões antigas economiza quase todo o tempo, mas deixa de ver retificações nelas.

## 11. Limitações

- **Hora do voto:** a segunda fonte não a informa. No painel, início e fim vêm só com o minuto.
- **Nome para id:** as páginas não trazem id. O módulo usa o nome nos arquivos da Câmara, a UF e a legislatura, 83 grafias escritas no código e, para o resto, eliminação automática. Sem as 83, a eliminação chega sozinha a 54 delas e não discorda de nenhuma.
- **As 83 grafias saíram de 2019–2024.** Na prova, um nome novo que a eliminação não resolva impede a troca daquela votação. Aparece em `casamento.nomes_sem_id`, sem palpite.
- **Lacunas na numeração do painel.** Entre o primeiro e o último número de 2019–2024 (8658 a 12690), 210 não aparecem em nenhuma sessão varrida. Podem ser votações canceladas ou de evento que os arquivos não têm. Não verifiquei: a consulta número a número foi barrada pela trava de permissão do ambiente. Por isso a medida cobre todos os eventos conhecidos, mas não prova que não exista outra votação.
- **Congresso ou Câmara** sai do título: veto, PLN, PRN ou CN. O portal marca as duas casas como "PLEN". Nenhum título das votações coletadas na etapa anterior casa com essa regra.
- **Partido:** o painel traz o do dia da votação. Em poucos casos difere da base, sobretudo em semanas de troca de partido.

## 12. Período lacrado

Baixei e extraí as páginas de 2025–2026 às cegas. Só vi contagens:

| 2025–2026 | Quantidade |
| --- | --- |
| Eventos varridos | 591 |
| Votações nominais no arquivo | 629 |
| Casam com grau certo | 609, já com a recuperada |
| Casam com grau provável | 2 |
| Só na segunda fonte: Congresso | 12 |
| Só na segunda fonte: eleição | 2 |
| Só na segunda fonte: Câmara | 6 |
| … das 6, recuperada para a base | 1 |
| … com quórum, fora da base | 2 |
| … sem quórum | 3 |

Também vi, durante a coleta, o número da sessão, o do item e o tipo do erro das páginas que o interpretador não leu: 8 na primeira tentativa, das quais 2 continuam sem votação. Não vi título, placar nem voto delas.

Para listar os eventos, o código lê ali só tipo, local, data e id.

### O que vi antes de o filtro existir

O SitCamaraWS devolve todas as datas juntas. Ao inspecionar respostas antes de o filtro existir, vi na tela data, hora e título de 10 votações de setembro de 2025 da PEC 3/2021. Vi também o resumo de uma votação de 16/07/2025 do PL 2159/2021, com o placar. Não vi voto individual, não contei nada e nada disso entrou no código. Apaguei esses XML.

## 13. Como reproduzir

```python
from pathlib import Path
from lab import canonico, segunda_fonte as sf

pasta = Path("dados/bruto/2026-12-28")
print(sf.coletar(pasta, sf.eventos_a_coletar(pasta, incluir_prova=True), nome="segunda-fonte.jsonl.novo"))
# daqui em diante, com o arquivo novo já no lugar do antigo
votacoes = canonico.ler_anual(pasta, "votacoes")
votos = canonico.ler_anual(pasta, "votacoesVotos", [*sf.COLUNAS_DE_VOTOS, "deputado_nome"])
correcoes = sf.construir(pasta, votacoes, votos)
print(correcoes["casamento"].groupby(["grau", "acao", "motivo"]).size())
print(sf.contagem_das_sobras(correcoes["so_na_segunda_fonte"]))
```
