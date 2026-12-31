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

Arquivo atual, com todos os eventos do Plenário: `dados/bruto/2026-12-28/segunda-fonte.jsonl`, 57.929.166 bytes, 3.320 votações.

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

As integrações das etapas anteriores já estão no repositório. Falta distinguir "a fonte mudou" (saída 2) de "a coleta foi instável" (saída 4). O patch para `lab/__main__.py` passou em `git apply --check` sobre `b224270`:

```diff
--- a/lab/__main__.py
+++ b/lab/__main__.py
@@ -7,4 +7,5 @@
 from datetime import date, datetime
 from pathlib import Path
+from typing import NoReturn
 
 import pandas as pd
@@ -35,5 +36,8 @@
     """Captura do dia: coleta (incremental quando dá), manifesto e registro de quando cada dado foi visto."""
     fontes.definir_captura(captura)
-    resumo = incremental.capturar(captura, ids_de_deputados, pasta_bruta=DADOS / "bruto", pasta_manifestos=MANIFESTOS, pasta_registro=REGISTRO, catalogo=todos_os_arquivos())
+    try:
+        resumo = incremental.capturar(captura, ids_de_deputados, pasta_bruta=DADOS / "bruto", pasta_manifestos=MANIFESTOS, pasta_registro=REGISTRO, catalogo=todos_os_arquivos())
+    except segunda_fonte.ColetaInstavel as erro:
+        coleta_instavel(str(erro))
     situacao = "já estava registrada" if resumo["ja_registrada"] else "registrada"
     print(f"captura {captura} {situacao}: {resumo['unidades']} unidades; mudanças: {resumo['mudancas']}")
@@ -64,4 +68,11 @@
 
 
+def coleta_instavel(motivo: str) -> NoReturn:
+    """Sai com código próprio (4): a fonte não mudou, o portal é que não respondeu direito."""
+    print(f"ERRO DE COLETA, e não mudança na fonte: {motivo}")
+    print("Nada foi publicado. O que já foi baixado e conferido fica em cache: rode o mesmo comando de novo.")
+    raise SystemExit(4)
+
+
 def base(captura: str) -> dict:
     fontes.definir_captura(captura)
@@ -78,7 +89,16 @@
     arquivos["deputados-historico.jsonl"] = coleta.coletar_historicos(ids_de_deputados(bruto), bruto / "deputados-historico.jsonl")
     # Segunda fonte de votos: páginas do site da Câmara, reduzidas a um arquivo normalizado.
-    arquivos[segunda_fonte.ARQUIVO] = segunda_fonte.coletar(bruto, segunda_fonte.eventos_a_coletar(bruto, incluir_prova=True, incluir_posterior=True))
+    try:
+        meta = segunda_fonte.coletar(bruto, segunda_fonte.eventos_a_coletar(bruto, incluir_prova=True, incluir_posterior=True))
+    except segunda_fonte.ColetaInstavel as erro:
+        coleta_instavel(str(erro))
+    if meta["paginas_refeitas"]:
+        print(f"      segunda fonte: {meta['paginas_refeitas']} página(s) pedidas de novo por resposta instável do portal")
+    arquivos[segunda_fonte.ARQUIVO] = meta
     if manifesto.exists():
         mudaram = coleta.comparar_com_manifesto(manifesto, bruto)
+        if segunda_fonte.ARQUIVO in mudaram and meta["respostas_instaveis"]:
+            (bruto / segunda_fonte.ARQUIVO).unlink()  # difere por falha do portal: a próxima execução refaz do cache
+            coleta_instavel(f"{meta['respostas_instaveis']} página(s) da segunda fonte não se firmaram")
         if mudaram:
             # A Câmara regenera os arquivos todo dia. Se algum mudou, esta captura não pode
```

Este é o patch da D-059. A quarta revisão mudou depois as mensagens e o que cada comando tolera: ver "Mudanças da quarta revisão", na seção 10.

Simulei os três casos sem rede: falha da coleta e resposta que não se firma saem com 4; arquivo diferente sem instabilidade sai com 2.

Dois efeitos a lembrar:

- `segunda_fonte.py` entra na impressão digital do código da base. A próxima captura vai avisar que o código mudou, embora o conteúdo do arquivo seja o mesmo.
- Em captura nova, com o manifesto ainda por gravar, resposta instável não interrompe: fica no manifesto em `respostas_instaveis`. Convém o texto da tarefa agendada olhar esse campo.

## 10. Coleta

- **2.496 eventos:** 1.905 de 2019–2024 e 591 de 2025–2026. O cache tem 5.812 páginas e 793 MB, fora do Git.
- **Tempo:** a primeira varredura levou cerca de 15 minutos; a ampliação, mais 10. Do cache, 17 segundos.
- **Determinismo:** o sha256 só depende do conteúdo extraído. Três páginas baixadas de novo vieram idênticas byte a byte.
- **11 páginas sem votação**, 9 delas de 2019–2024: são eleições, em que o painel não mostra resultado.
- **Pedidos a mais desde a quarta revisão:** a confirmação das páginas vazias pede de novo cerca de 1.614 sessões. Uma captura nova passa de 5.812 para cerca de 7.440 pedidos.
- **Captura nova:** hoje cada captura baixa tudo outra vez. Copiar o cache das sessões antigas economiza quase todo o tempo, mas deixa de ver retificações nelas.

### Respostas instáveis do portal

Em uma máquina limpa, o portal respondeu "vazia" para o evento 85597, que tem 5 votações. O coletor aceitou, e o arquivo saiu com 3.315 linhas em vez de 3.320. Agora nenhuma página entra no cache sem conferência.

**O que é uma página vazia íntegra.** Vai até `</html>`, não tem a lista de votações e traz uma única caixa de mensagem, com o texto "Não existem votações.". As 1.614 páginas vazias do cache são assim, e são idênticas byte a byte. Por isso a página vazia não basta por si: ela só vale confirmada por outra resposta.

| Página | Quando é aceita | Se não se firmar em 5 respostas |
| --- | --- | --- |
| Qualquer sessão com lista | Só se o número e a data da página são os da sessão pedida | Nunca entra: vale a linha seguinte, conforme a sessão |
| Sessão com votação nominal nos arquivos | Só com votação nominal na lista | `base`: a coleta falha, nomeia os eventos e não grava o arquivo. `capturar`: linha com erro "sessão sem a votação esperada", até 5 sessões |
| Sessão com menos votações que os arquivos ou que a captura anterior | Quando a lista chega ao mínimo | Entra a resposta mais completa, com um aviso que traz os números |
| Sessão sem votação nominal nos arquivos | Vazia íntegra, confirmada por outra resposta | Linha com erro "resposta instável" |
| Votação listada pela sessão | Só inteira e com a tabela de votos | `base`: falha, se os arquivos têm votação nominal na sessão. Nos demais casos, linha "resposta instável" |
| Eleição listada pela sessão | Também sem resultado, se a resposta se repetir | Linha "resposta instável" |

O manifesto ganha `paginas_refeitas` e `respostas_instaveis`. O primeiro vem vazio para arquivo coletado antes desta mudança.

**A coleta original não perdeu nada que os arquivos conheçam.** Eventos com votação nominal nos arquivos cuja página em cache está sem votação nominal: 0 de 505 em 2019–2024 e 0 de 134 em 2025–2026. Há 22 eventos (14 e 8) com registro do Plenário sem voto nem placar e página vazia. Baixei de novo os 14 de 2019–2024, e todos vieram idênticos: 55071, 55680, 58167, 58311, 58431, 59344, 59426, 67104, 67277, 67349, 67569, 67607, 67877 e 72511.

**As 11 "página sem votação" são eleições**, 9 linhas em 2019–2024 e 2 em 2025–2026. São 10 páginas distintas, porque a do item 136 está em duas sessões. Têm numeração própria e baixa (129 a 198) e o painel não as conhece: a resposta é idêntica à de um número que não existe, 3.609 bytes, cortada depois do cabeçalho. As três que baixei de novo vieram iguais.

**Prova com as páginas reais.** Em uma cópia do cache, o arquivo refeito tem o mesmo sha256 do manifesto, com 11 downloads para confirmar as eleições. Na segunda vez, nenhum. Com a página do 85597 trocada por uma vazia, a coleta a pediu de novo e chegou ao mesmo sha256.

**Sobre a resposta do 85597.** Não vi o conteúdo da resposta do 85597. Ela tinha 120 bytes a mais que a vazia normal. Os arquivos têm votação nominal nesse evento, e isso basta para recusá-la.

### Mudanças da quarta revisão

**Sessão que o portal nunca mostra (achado 3).** Em `capturar`, ela vira linha de erro e aviso, e a captura segue. Acima de `LIMITE_DE_SESSOES_SEM_VOTACAO` (5), a captura falha e diz que o layout pode ter mudado; aí a coleta para de esperar pelas outras páginas. Na referência são 0 de 639, por isso o limite é pequeno, mas o 5 é escolha, não medida. Em `base` a falha continua total. Erro de rede ou 404 em uma sessão segue as mesmas regras, em vez de derrubar a coleta.

**Página errada, mas inteira (achado 4).** A página traz o número da sessão em um campo do formulário. Ele e a data são comparados com o pedido e com `eventos`. No cache da referência, 882 de 882 páginas com lista trazem o número certo, e as 693 sessões com votação nominal têm a data dos arquivos. A página vazia não traz número: nela essa conferência não é possível.

**Por que há sessões com menos votações que os arquivos.** São registros duplicados nos arquivos, e não falta do portal. A revisão contou 6 sessões entre as 635 com voto individual. Contando também as que só têm placar no texto, são 14 entre 639: 10 até 2024 e 4 em 2025–2026.

| Sessões | Causa |
| --- | --- |
| 59569, 62738, 64697, 71724, 72067 e 73863 (as 6 da revisão) | Dois ids com os mesmos votos e o mesmo placar, registrados com 0,3 a 9,6 minutos de diferença |
| 68884, 73902, 75369, 77333, 79236, 81002 e 81344 | O mesmo, mas o segundo id não tem voto, só o placar repetido |
| 70334 (três a menos) | Três ids registrados no mesmo segundo, sem voto, e o placar deles repete o de outro registro da sessão |

Nas 13 primeiras, `casamento.duplicada_de` já apontava o par. A conta de mínimo da sessão junta registros com o mesmo placar. Com ela, nenhuma das 639 sessões fica abaixo, sem lista de exceções. O preço: duas votações diferentes com placar igual na mesma sessão contam uma, e a falta de uma delas não é vista. Isso reduz a conta em 1 sessão em que o portal lista tantas votações quantos são os registros.

**Vazio em sessão que os arquivos não conhecem (achado 5).** São 54 sessões, com 145 votações. O vazio é confirmado por uma segunda resposta, pedida depois de todas as primeiras. Se a sessão tinha votação na captura anterior, são pedidas as 5 respostas e o vazio que persistir vira aviso. Em máquina sem o bruto anterior, a comparação usa `sessoes_so_do_portal`, que cada manifesto passa a guardar (só id e contagem). O manifesto de 28/12/2026 não tem esse campo: na primeira captura feita em outra máquina, só a confirmação vale.

**O que fica à vista.** `capturar` imprime páginas refeitas, respostas instáveis, sessões perdidas e cada aviso. O manifesto do dia guarda tudo em `segunda-fonte.jsonl`. Os avisos só têm ids, datas e contagens.

**Um erro que apareceu no caminho.** Uma linha de "resposta instável" em coleta com alguma votação derrubava a ordenação com `TypeError`. O teste antigo só cobria coleta sem votação nenhuma.

**Conferência.** Em cópia do cache, com o cache original no papel do portal, o arquivo refeito tem o mesmo sha256, com as páginas em cache e sem elas, e nenhum aviso.

**O que ainda escapa.** Duas respostas vazias falsas seguidas, em sessão que os arquivos não conhecem e que não estava na captura anterior. E a página de uma votação do painel não traz o próprio número, então página trocada ali não é percebida na coleta; o casamento por placar, hora e votos é que a deixaria sem par.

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
print(sf.coletar(pasta, sf.eventos_a_coletar(pasta, incluir_prova=True, incluir_posterior=True)))
votacoes = canonico.ler_anual(pasta, "votacoes")
votos = canonico.ler_anual(pasta, "votacoesVotos", [*sf.COLUNAS_DE_VOTOS, "deputado_nome"])
correcoes = sf.construir(pasta, votacoes, votos)
print(correcoes["casamento"].groupby(["grau", "acao", "motivo"]).size())
print(sf.contagem_das_sobras(correcoes["so_na_segunda_fonte"]))
```
