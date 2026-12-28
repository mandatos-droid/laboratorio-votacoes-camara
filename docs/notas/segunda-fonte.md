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
| **Parada 1** | **0,66% (17 de 2.560)**; antes, 1,52% |

Arquivo: `dados/bruto/2026-12-28/segunda-fonte.jsonl`, 55.679.791 bytes, 3.175 votações.

`sha256: 1916e9401e8ca665db0df6a547616316cacd4aed00f6b19c6328907cb0529761`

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

## 7. Parada 1

| Situação | Divergem | Taxa |
| --- | --- | --- |
| Antes | 39 de 2.560 | 1,52% |
| **Depois das correções** | **17 de 2.560** | **0,66%** |

- As 17 são 7 textos com erro grande, 9 com erro pequeno e a votação secreta `2312515-18`.
- Em 16 das 17, o placar da segunda fonte é igual aos votos da base: o erro é do texto. Contar isso como conferido exigiria mudar a regra depois de ver o número. Não recomendo.
- **A D-027 elevou o limite para 3% por falta de dado na fonte.** O dado existe, e o limite de 1% volta a ser cumprido em 2019–2024. Sugiro levar ao responsável a volta ao 1%.
- A justificativa da D-027 diz que o problema não era rótulo errado. Em 6 votações era.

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

O patch abaixo passou em `git apply --check` sobre o commit `cabdd1c`. Testei em uma cópia: 2.560 votações, nenhuma chave repetida, nenhuma abertura vazia, parada 1 em 0,664%.

```diff
--- a/lab/canonico.py
+++ b/lab/canonico.py
@@ -177,3 +177,7 @@
     v = ler_anual(pasta, "votacoes", None, incluir_prova)
-    votos = ler_anual(pasta, "votacoesVotos", ["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"], incluir_prova)
+    votos = ler_anual(pasta, "votacoesVotos", ["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_nome", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"], incluir_prova)
+    from . import segunda_fonte  # importação tardia: o módulo usa este
+
+    correcoes = segunda_fonte.construir(pasta, v, votos, incluir_prova)
+    votos = segunda_fonte.aplicar_votos(votos, correcoes)
 
@@ -186,2 +190,3 @@
     por_votacao = votos.groupby("idVotacao")["votado_em"].agg(aberta_em="min", ultimo_voto_em="max")
+    por_votacao = segunda_fonte.aplicar_horarios(por_votacao, correcoes)
     nominais = nominais.merge(por_votacao, left_on="id", right_index=True, how="left")
@@ -234,2 +239,3 @@
             "legislatura": _inteiro(votos["deputado_idLegislatura"]),
+            "fonte": votos["fonte"],
         }
@@ -272,3 +278,4 @@
     ordem = resultados.sort_values(["_assinatura", "_pior", "id_votacao"])
-    repetidas = ordem[ordem.duplicated("_assinatura", keep="first")]["id_votacao"]
+    casamento = correcoes["casamento"]
+    repetidas = set(ordem[ordem.duplicated("_assinatura", keep="first")]["id_votacao"]) | set(casamento.loc[casamento["duplicada_de"].notna(), "id_votacao"])
     resultados.loc[resultados["id_votacao"].isin(repetidas) & (resultados["reconciliacao"] != "sem voto aberto"), "reconciliacao"] = "votos repetidos"
@@ -304,3 +311,3 @@
 
-    return {"votacoes": votacoes, "resultados": resultados, "votos": tabela_votos, "registros_previos": previos}
+    return {"votacoes": votacoes, "resultados": resultados, "votos": tabela_votos, "registros_previos": previos, "correcoes": correcoes}
 
@@ -318,3 +325,3 @@
 
-def construir_orientacoes(pasta: Path, votacoes: pd.DataFrame, resultados: pd.DataFrame, partidos_conhecidos: set[str], referencia: pd.DataFrame | None = None, incluir_prova: bool = False) -> dict[str, pd.DataFrame]:
+def construir_orientacoes(pasta: Path, votacoes: pd.DataFrame, resultados: pd.DataFrame, partidos_conhecidos: set[str], correcoes: dict[str, pd.DataFrame], referencia: pd.DataFrame | None = None, incluir_prova: bool = False) -> dict[str, pd.DataFrame]:
     """Linhas de orientação e a orientação que vale para cada partido.
@@ -327,2 +334,5 @@
     bruto = ler_anual(pasta, "votacoesOrientacoes", ["idVotacao", "siglaBancada", "orientacao"], incluir_prova)
+    from . import segunda_fonte
+
+    bruto = segunda_fonte.aplicar_orientacoes(bruto, correcoes)
     bruto = bruto[bruto["idVotacao"].isin(votacoes["id_votacao"])].copy()
@@ -447,3 +457,3 @@
     partidos = set(tabelas["eventos_de_mandato"]["partido"].dropna()) | set(tabelas["votos"]["partido"].dropna())
-    tabelas.update(construir_orientacoes(pasta_bruta, tabelas["votacoes"], tabelas["resultados"], partidos, incluir_prova=incluir_prova))
+    tabelas.update(construir_orientacoes(pasta_bruta, tabelas["votacoes"], tabelas["resultados"], partidos, tabelas.pop("correcoes"), incluir_prova=incluir_prova))
     tabelas.update(construir_sessoes_e_presencas(pasta_bruta, tabelas["votacoes"], tabelas["resultados"], incluir_prova))
--- a/lab/contratos.py
+++ b/lab/contratos.py
@@ -142,2 +142,3 @@
         C("legislatura", "inteiro", "entrada", "votacoesVotos.deputado_idLegislatura", "Legislatura do mandato."),
+        C("fonte", "texto", "auditoria", "derivado", "'dados abertos' ou 'segunda fonte' (páginas do site da Câmara)."),
     ),
--- a/lab/qualidade.py
+++ b/lab/qualidade.py
@@ -75,2 +75,5 @@
     bate_arquivo = (re_["sim_oficial"] == re_["n_sim"]) & (re_["nao_oficial"] == re_["n_nao"])
+    # Votação trocada pela segunda fonte: o placar do arquivo foi derivado dos votos antigos.
+    trocadas = vt.groupby("id_votacao")["fonte"].agg(lambda f: bool((f == "segunda fonte").all()))
+    bate_arquivo = bate_arquivo | re_["id_votacao"].map(trocadas).astype(bool)
     tem_texto = re_["sim_na_descricao"].notna()
@@ -94,2 +97,3 @@
     sem_voto = pd.DataFrame({"id_votacao": [], "tem_gemea": [], "eleicao": []}) if sem_voto is None else sem_voto
+    sem_voto = sem_voto[~sem_voto["id_votacao"].isin(vo["id_votacao"])]  # as recuperadas já estão na base
     perdidas = sem_voto[~sem_voto["tem_gemea"].astype(bool) & ~sem_voto["eleicao"].astype(bool)]
--- a/testes/test_base_real.py
+++ b/testes/test_base_real.py
@@ -69,3 +69,3 @@
     votos = real["votos"][real["votos"]["id_votacao"].isin(elegiveis)]
-    linha = votos["id_deputado"].astype(str) + "|" + votos["votado_em"].astype(str) + "|" + votos["voto"].astype(str)
+    linha = votos["id_deputado"].astype(str) + "|" + votos["votado_em"].astype(str).fillna("") + "|" + votos["voto"].astype(str)
     assinatura = votos.assign(l=linha).sort_values(["id_votacao", "l"]).groupby("id_votacao")["l"].agg("\n".join)
```

Falta, fora do patch:

1. **`lab/__main__.py`, `base`**, depois de `coletar_historicos`:

   ```python
   arquivos[segunda_fonte.ARQUIVO] = segunda_fonte.coletar(bruto, segunda_fonte.eventos_a_coletar(bruto, incluir_prova=True))
   ```

   Usar `eventos_a_coletar`, e não a lista de `votacoes["id_evento"]`. São 639 sessões, e não 635: em 4 delas a única votação nominal é uma das que faltam. Sem elas perdem-se 3 das 16.
2. **`lab/incremental.py`, `capturar`**: a mesma linha, com o id da captura nova. O manifesto precisa ser refeito para incluir o arquivo.
3. **Testes com pasta de mentira** (`testes/conftest.py`, `testes/test_objetos.py`, `testes/test_incremental.py`): gravar um `segunda-fonte.jsonl` vazio. `construir` falha de propósito se o arquivo não existe.
4. **`docs/curadoria/objetos-amostra.csv`**: com 16 votações a mais, o sorteio das 150 muda e `test_real_amostra_de_curadoria_e_a_que_o_codigo_gera` falha. Se a conferência humana já começou, congele a amostra atual em vez de sortear de novo.
5. **Decisões e documentos**: registrar a segunda fonte e as regras da seção 8, e levar a D-027 ao responsável.

Na cópia, com o patch e o item 3 aplicado só ao `conftest.py`, passaram os testes de `test_tempo`, `test_base_real`, `test_canonico`, `test_registro` e `test_segunda_fonte` (161). Os de `test_objetos` e `test_incremental` ainda dependem dos itens 2 a 4.

## 10. Coleta

- **639 sessões:** 505 de 2019–2024 e 134 de 2025–2026. Cache de 3.814 páginas e 667 MB, fora do Git.
- **Tempo:** cerca de 15 minutos com 4 conexões, aproveitando as páginas da primeira etapa. Do cache, 16 segundos.
- **Determinismo:** refeito do cache com as sessões em outra ordem, o sha256 é o mesmo. Três páginas baixadas de novo vieram idênticas byte a byte.
- **Uma página sem votação:** sessão 65385, item 134 do painel, de 2019–2024. Nenhuma votação da base depende dela.
- **Captura nova:** hoje cada captura baixa tudo outra vez. Copiar o cache das sessões antigas economiza quase todo o tempo, mas deixa de ver retificações nelas. É decisão do coordenador.

## 11. Limitações

- **Hora do voto:** a segunda fonte não a informa. No painel, início e fim vêm só com o minuto.
- **Nome para id:** as páginas não trazem id. O módulo usa o nome nos arquivos da Câmara, a UF e a legislatura, 83 grafias escritas no código e, para o resto, eliminação automática. Sem as 83, a eliminação chega sozinha a 54 delas e não discorda de nenhuma.
- **As 83 grafias saíram de 2019–2024.** Na prova, um nome novo que a eliminação não resolva impede a troca daquela votação. Aparece em `casamento.nomes_sem_id`, sem palpite.
- **Partido:** o painel traz o do dia da votação. Em poucos casos difere da base, sobretudo em semanas de troca de partido.

## 12. Período lacrado

Baixei e extraí as páginas de 2025–2026 às cegas. Só vi estes números: 134 sessões, 610 votações extraídas, nenhuma página com erro, 608 votações casadas com grau certo e 2 com grau provável. Não medi troca, obstrução, horário nem divergência desse período.

Para listar as sessões, o código lê ali o texto do resultado, só para saber se há placar.

### O que vi antes de o filtro existir

O SitCamaraWS devolve todas as datas juntas. Ao inspecionar respostas antes de o filtro existir, vi na tela data, hora e título de 10 votações de setembro de 2025 da PEC 3/2021. Vi também o resumo de uma votação de 16/07/2025 do PL 2159/2021, com o placar. Não vi voto individual, não contei nada e nada disso entrou no código. Apaguei esses XML.

## 13. Como reproduzir

```python
from pathlib import Path
from lab import canonico, segunda_fonte as sf

pasta = Path("dados/bruto/2026-12-28")
print(sf.coletar(pasta, sf.eventos_a_coletar(pasta, incluir_prova=True)))
votacoes = canonico.ler_anual(pasta, "votacoes")
votos = canonico.ler_anual(pasta, "votacoesVotos", [*sf.COLUNAS_DE_VOTOS, "deputado_nome"])
correcoes = sf.construir(pasta, votacoes, votos)
print(correcoes["casamento"].groupby(["grau", "acao", "motivo"]).size())
```
