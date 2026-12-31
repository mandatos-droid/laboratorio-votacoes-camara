# Lacuna 2: inventário e tabelas legislativas

Relatório para o coordenador. Captura de 28/12/2026.

## Resumo

- Sete tabelas novas em `lab/legislativo.py`, com 32 testes. `construir` leva 18 s só com o desenvolvimento e 22 s com tudo.
- Toda proposição afetada por votação de 2019–2024 está na base e tem primeiro signatário.
- **Tema não pode ser datado.** Fica público só na captura, ou seja, nenhuma votação passada o enxerga.
- **A ementa da fonte vaza o andamento.** Em 45% das proposições afetadas ela traz também a ementa do texto novo. A entrada é `ementa_inicial`, cortada antes do marcador.
- Há três decisões para você no fim.

## Tabelas

| Tabela | Desenvolvimento | Com a prova\* | Pública a partir de | Risco residual |
| --- | --- | --- | --- | --- |
| `proposicoes` | 259.418 | 430.184 | Apresentação; sem hora, fim do dia; cadastro tardio, data estimada; anterior a 2019, o fato que a trouxe | Baixo |
| `autores_de_proposicao` | 563.654 | 797.093 | A da proposição, adiada para coautor tardio | Baixo no primeiro signatário, médio nos coautores |
| `temas_de_proposicao` | 106.737 | 178.078 | Captura | Nenhum como está; alto se a regra for afrouxada |
| `orgaos` | 2.335 | 3.907 | Criação, fim do dia | Baixo; nome e sigla são os de hoje |
| `membros_de_orgao` | 40.634 | 52.807 | Entrada e saída como eventos, fim do dia | Médio: a fonte não diz quando o registro foi feito |
| `frentes` | 634 | 672 | Criação, fim do dia | Baixo |
| `membros_de_frente` | 122.164 | 140.882 | O maior entre criação, último andamento da frente e posse do deputado | Médio: quem saiu não aparece |

\* Contagem feita com as votações do desenvolvimento. Com as votações de 2025–2026, entram mais algumas proposições antigas. Não montei a base da prova para medir.

## Evidência de cada regra

### Proposições

- **Fim do dia.** 9,5% das linhas do desenvolvimento não têm hora; nas MPV são 41%.
- **Cadastro tardio.** Os ids são sequenciais, e a mediana das 51 vizinhas de id estima o cadastro. Em 4,1% das linhas ele vem mais de 1 dia depois da data declarada. Exemplo: o PDL 692/2019 declara 07/11/2019, com vizinhas de março de 2020.
- **O estimador não contradiz as votações.** Em 2.541 votações, nenhuma abriu antes do cadastro estimado da proposição afetada.
- **Proposições anteriores a 2019.** Só estão na base porque foram votadas (447) ou renumeradas (499). Seguindo a lição da revisão, só ficam públicas no encerramento da primeira votação ligada a elas ou no fim do ano da nova numeração, o que vier antes.
- **`NOVA EMENTA`.** Está em 725 proposições do desenvolvimento. Em 33 linhas sobra ementa vazia, porque a fonte só guarda a nova.
- **Risco:** ementa trocada sem o marcador não é detectável.

### Autores

- **O partido é o da época.** Entre autores que mudaram de partido depois, 99,6% das linhas trazem a sigla da época e 0,2%, a atual.
- **A lista é a de hoje.** 34 assinaturas são de deputados que ainda não tinham assumido quando a proposição foi apresentada. É prova de coautoria tardia.
- **Os pedidos de coautoria pegam quase todas:** 31 das 34 estão em proposição com pedido de inclusão ou retirada de assinatura. As outras são adiadas para a posse. No desenvolvimento, 17.473 linhas são adiadas por pedido.
- **Limite dessa prova:** ela só alcança quem tomou posse depois. Não mede coautor tardio que já estava em exercício e sem pedido localizado.
- **Risco:** quem retirou a assinatura some da fonte.

### Temas

| Idade da proposição na captura | Com tema | Proposições |
| --- | --- | --- |
| 4 a 7 dias | 16% | 461 |
| 8 a 10 dias | 88% | 113 |
| 11 a 14 dias | 99% | 88 |
| 22 a 30 dias | 100% | 197 |
| Mais de 2 anos | 99,9% | 31.513 |

- Só PL, PLP, PEC e PDL. A classificação hoje leva cerca de duas semanas.
- Isso mede dezembro de 2026. Não prova o prazo de 2019 nem diz se o tema foi refeito.
- **Usar tema como entrada com a data da apresentação é vazamento.** Com "apresentação + 30 dias" o risco cai, mas continua sendo suposição.

### Órgãos e membros

- **Partido em `orgaosDeputados` é o de hoje:** 99,0% batem com o atual e 1,0% com o da época. Está como auditoria.
- **Entrada e saída são linhas separadas.** `legislativo.membros_em(eventos)` devolve quem ocupa cada cargo, dados os eventos já públicos.
- **Linhas estranhas:** 69 entradas repetidas na fonte (fica a que termina mais tarde) e 27 com fim antes do início (entram e saem no mesmo instante).
- **Órgãos sem criação:** 1.495 não têm sinal nenhum de data, quase todos comissões de MPV. Só ficam públicos na captura, e por isso não aparecem no desenvolvimento.
- **Risco:** se a Câmara lançou uma designação com data anterior ao lançamento, a fonte não mostra.

### Frentes

- **Não há data de adesão.** Início e fim existem no arquivo e estão 100% vazios.
- **A criação não basta.** 150 integrantes só tomaram posse depois de a frente ser criada, e os diários registram "novas adesões" meses depois. Em 58% das frentes o diário tem andamento posterior à criação.
- **Custo da regra:** metade dos integrantes aparece até 75 dias depois da criação; um quarto, 638 dias ou mais.

## Cobertura das votações de 2019–2024

São 2.541 votações com proposição afetada e 700 proposições distintas.

| Medida | Valor |
| --- | --- |
| Proposições afetadas presentes na base | 100% |
| Com primeiro signatário | 100% |
| Com tema | 78% (as sem tema são quase todas REQ) |
| Votações com proposição afetada que tem tema | 94% |
| Votações em que a proposição já é visível em H1 | 88% |
| Votações em que a proposição já é visível em H2 | 96% |

Das 300 votações sem proposição visível em H1, 267 são de proposição anterior a 2019 e 33 são de proposição apresentada no próprio dia.

54 ids citados em votação não estão em arquivo nenhum de 1994 a 2026. Os que conferi são declarações de voto (DVT), e os quatro testados na API dão 404. Nenhum é proposição afetada. `construir` emite um aviso com a contagem.

## Para integrar

1. **`lab/contratos.py`**: `legislativo` importa `contratos`, então `contratos` não pode importá-lo no topo. Sugiro mover os sete contratos para `contratos.py` e somá-los a `TABELAS`. `COM_DATA_PUBLICA` já os inclui.
2. **`lab/canonico.py`**: em `construir`, antes do laço dos contratos, `tabelas.update(legislativo.construir(pasta_bruta, tabelas, incluir_prova))`, com a importação dentro da função.
3. **`lab/fontes.py`**: `lista_de_arquivos()` deve incluir `legislativo.ARQUIVOS` (104 arquivos).
4. **`manifestos/captura-2026-12-28.json`**: acrescentar esses arquivos. Hoje a comparação só olha os já registrados e não acusaria mudança neles.
5. **`lab/lacre.py`**: acrescentar `legislativo.py` a `MODULOS_DA_BASE`.
6. **`testes/conftest.py`**: a pasta bruta precisa ter a data no nome (`tmp_path / "2026-12-28"`), porque a data da captura sai daí. Faltam também os arquivos novos na base sintética; `testes/test_legislativo.py` tem um modelo.
7. **`lab/__main__.py`**: nada obrigatório. O dicionário sai dos contratos.
8. **`lab/vazamento.py`**: incluir as tabelas novas no teste por envenenamento quando alguma variável as usar.

## Decisões para o coordenador

1. **Assinaturas que só 2025–2026 revelam como tardias.** Sem ler os arquivos da prova, 687 linhas de autor (52 proposições, 1 delas afetada) ficam com data cedo demais: o pedido de coautoria é de 2025 ou 2026. Pela mesma razão, 18 proposições do fim de dezembro de 2024 mudam de data. Por isso, o desenvolvimento gravado por `lacre.tabelas_para_auditoria_estrutural` fica um pouco diferente do de `canonico.construir`. Recomendo autorizar a leitura de `proposicoes-2025` e `proposicoes-2026` só para datar: não há voto neles. Até lá, use só o primeiro signatário.
2. **Proposição antiga na sua primeira votação.** Em H1, 267 votações não enxergam ementa nem autor da proposição. A alternativa é incluir **todas** as proposições de 1994 a 2018 (cerca de 497 mil linhas). Aí a presença da linha deixa de revelar a votação e a data de apresentação volta a valer. Recomendo essa opção se ementa ou autor virarem variável.
3. **Tema.** Se quiser usá-lo, a opção menos ruim é "apresentação + 30 dias", registrada como suposição em `docs/decisoes.md`. Afetaria pouco: 15% das votações têm proposição com menos de 30 dias.

## Suposições

- **S1.** Data sem hora vale até 23:59:59 do dia.
- **S2.** Ids de proposição são dados em sequência. Sustentada pelo teste das votações, não documentada pela Câmara.
- **S3.** O último andamento do pedido de coautoria não é anterior à inclusão da assinatura.
- **S4.** O último andamento do diário da frente não é anterior à última adesão.
- **S5.** `proponente` = 0 é assinatura de apoio. Vem do texto do portal, que não descreve o campo.
- **S6.** `dataInicio` e `dataFim` de comissão são as datas em que o fato ficou público.

## O que falta

- Os andamentos (`/proposicoes/{id}/tramitacoes`) dariam data a urgência, apensação, relator e despacho às comissões. O despacho seria um substituto datado do tema. São 700 chamadas para as proposições afetadas do desenvolvimento.
- A ligação entre o requerimento de urgência e o projeto (`id_principal`) está como auditoria, porque muda com a apensação. São 141 proposições afetadas do tipo REQ.

## Arquivos baixados

75 arquivos (712 MB), com `lab.coleta.baixar`, em `dados/bruto/2026-12-28/`: `proposicoes-AAAA.csv`, `proposicoesAutores-AAAA.csv` e `proposicoesTemas-AAAA.csv`, de 1994 a 2018. Nenhum arquivo existente foi alterado.
