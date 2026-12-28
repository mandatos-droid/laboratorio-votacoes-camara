# Inventário de fontes

Tudo que o portal [Dados Abertos da Câmara](https://dadosabertos.camara.leg.br/swagger/api.html?tab=staticfiles) oferece, medido em 28/12/2026.

**Como foi levantado:** a lista de arquivos está no HTML da própria página de downloads; a de recursos da API, no JSON por trás dela (`/api/v2/api-docs`). Cada arquivo anual foi testado de 1930 a 2028, em CSV. Linhas são registros lidos por um leitor de CSV, não quebras de linha.

**Situação:** ✅ na base · 🆕 entra com `lab/legislativo.py` · ➖ não usado.

## 1. O que vale para todos os arquivos

- A Câmara regenera os arquivos todo dia. Eles trazem **o estado de hoje**, não o da época.
- Horários em hora de Brasília, sem fuso. `T00:00:00` quase sempre quer dizer "sem hora".
- O mesmo conjunto existe em csv, xlsx, ods, json e xml.
- O ano do nome do arquivo de proposições é o **ano da numeração**. Só nas proposições sem numeração anual (`ano` = 0) ele é o da apresentação. O portal diz que é sempre o da apresentação, e isso não confere: 4.334 proposições de 2019–2026 foram apresentadas antes do ano do seu arquivo e 1.001, depois.

## 2. Arquivos usados ou que entram agora

| Conjunto | Grão | Anos | Linhas 2019–2026 | Chave | Situação |
| --- | --- | --- | --- | --- | --- |
| `votacoes` | Votação em qualquer órgão | 1935–2026, com falhas até 1987 | 72.327 | `id` | ✅ |
| `votacoesVotos` | Voto de um deputado | 2001–2026 | 1.294.876 | `idVotacao`, `deputado_id` | ✅ |
| `votacoesOrientacoes` | Orientação de uma bancada | 2003–2026 | 69.648 | `idVotacao`, `siglaBancada` | ✅ |
| `votacoesProposicoes` | Proposição afetada por uma votação | 1974–2026, com falhas até 1987 | 54.794 | `idVotacao`, `proposicao_id` | ✅ |
| `votacoesObjetos` | Objeto possível de uma votação | 1935–2026, com falhas até 1987 | 439.842 | `idVotacao`, `proposicao_id` | 🆕 só para achar proposições |
| `eventos` | Reunião ou sessão | 1991–2026 | 20.531 | `id` | ✅ |
| `eventosPresencaDeputados` | Deputado presente em evento | 1991–2026 | 820.763 | `idEvento`, `idDeputado` | ✅ |
| `deputados` | Deputado de qualquer época | único | 7.891 | `uri` | ✅ |
| `legislaturas` | Legislatura | único | 58 | `idLegislatura` | ✅ |
| `proposicoes` | Proposição | 1934–2026, sem 1936–1944 | 429.717 | `id` | 🆕 |
| `proposicoesAutores` | Assinatura em proposição | 1934–2026, sem 1936–1944 | 799.382 | `idProposicao`, `ordemAssinatura` | 🆕 |
| `proposicoesTemas` | Tema de proposição | 1945–2026 | 177.996 | `uriProposicao`, `codTema` | 🆕 |
| `orgaos` | Órgão | único | 3.899 | `uri` | 🆕 |
| `orgaosDeputados` | Período de um deputado em um cargo | legislaturas 51–58 | L56: 14.519; L57: 13.440 | `uriOrgao`, `uriDeputado`, `cargo`, `dataInicio` (repete em 69 entradas) | 🆕 L56 e L57 |
| `frentes` | Frente parlamentar | único, desde 2003 | 1.443 no total | `id` | 🆕 |
| `frentesDeputados` | Integrante de frente | único | 262.274 no total | `id`, `deputado_.id` (há repetição) | 🆕 |

### Campos de data e limitações medidas

| Conjunto | Datas e o que significam | Limitações |
| --- | --- | --- |
| `votacoes` | `data`: dia da sessão. `dataHoraRegistro`: registro do resultado. `ultimaAbertura...` e `ultimaApresentacao...`: registros ligados à votação | `descricao` traz o desfecho |
| `votacoesVotos` | `dataHoraVoto`: instante do voto | Há votação com placar no texto e nenhum voto ([base](base.md)) |
| `votacoesOrientacoes` | Nenhuma | Não informa a hora da orientação |
| `votacoesObjetos` | `data`: dia da votação | **Lista de hoje:** traz proposições apresentadas depois de a votação abrir (505 ligações com votação nominal do Plenário). Não serve de entrada |
| `eventos` | `dataHoraInicio`, `dataHoraFim` | O fim falta em parte dos eventos |
| `eventosPresencaDeputados` | `dataHoraInicio` | É o início do evento, igual para todos os presentes. Não é a hora da presença |
| `proposicoes` | `dataApresentacao`: data declarada. `ultimoStatus_dataHora`: último andamento | Sem hora em 41% das MPV e em 7% do total. Situação, regime, relator e despacho são os de hoje. A ementa é reescrita: 45% das proposições afetadas de 2019–2024 trazem "NOVA EMENTA" |
| `proposicoesAutores` | **Nenhuma** | Lista de hoje: inclui coautor que entrou depois e omite quem saiu |
| `proposicoesTemas` | **Nenhuma** | Só cobre PL, PLP, PEC, PDL, PRC, MPV, RIC, INC e SIT, e parte das MSC. Não cobre REQ, emenda nem parecer |
| `orgaos` | `dataInicio`: criação. `dataInstalacao`: última instalação. `dataFim`: extinção | Criação ausente em 38% (todas as comissões de MPV). Nas permanentes, a instalação é a de 2026 |
| `orgaosDeputados` | `dataInicio`, `dataFim`, sem hora | Partido é o de hoje. 27 linhas com fim antes do início, a maioria no MERCOSUL |
| `frentes` | `dataCriacao`: registro da frente. `situacao`: diário em texto livre, com datas | Coordenador é o de hoje |
| `frentesDeputados` | `dataInicio` e `dataFim` existem e estão **100% vazios** | Sem data de adesão nem de saída. Nas legislaturas 52 e 53 só há o coordenador |

## 3. Arquivos não usados

| Conjunto | Grão | Anos | Linhas | Datas | Interesse para o projeto |
| --- | --- | --- | --- | --- | --- |
| `eventosOrgaos` | Órgão que realizou um evento | 1991–2026 | 2.420 em 2024 | nenhuma | Baixo |
| `eventosRequerimentos` | Requerimento que originou um evento | 1997–2026, sem 1998–2000 | 1.509 em 2024 | nenhuma | Baixo |
| `legislaturasMesas` | Cargo na Mesa | único, desde 1999 | 177 | início e fim | Já coberto por `orgaosDeputados` |
| `grupos` | Grupo de cooperação com outro país | único | 118 | data do último status | Baixo |
| `gruposMembros` | Membro de grupo | único | 7.006 | início e fim | Baixo |
| `gruposHistorico` | Estado de um grupo | único | 408 | apresentação e publicação do ofício | Baixo |
| `deputadosOcupacoes` | Ocupação declarada | único | 38.319 | só anos | Médio: perfil do deputado; não diz quando foi declarada |
| `deputadosProfissoes` | Profissão declarada | único | 12.994 | `dataHora`, vazia em parte das linhas | Médio, com a mesma ressalva |
| `tecadTermos` | Termo do vocabulário da Câmara | único | 82.000 | nenhuma | Baixo; ajudaria a ler as palavras-chave |
| `tecadCategorias` | Categoria do vocabulário | único | 79 | nenhuma | Baixo |
| `funcionarios` | Servidor | único | não contadas (3,5 MB) | não examinadas | Nenhum; dado pessoal, não foi baixado |
| `licitacoes`, `...Pedidos`, `...Itens`, `...Propostas`, `...Contratos` | Compras da Câmara | 1999–2026, sem 2000 | não contadas (85 MB) | não examinadas | Nenhum |
| Cota parlamentar (`camara.leg.br/cotas/Ano-AAAA`) | Despesa de gabinete | 2008–2026 | não contadas | data do documento e mês | Baixo; outro padrão de nomes |

## 4. API

A API tem 78 caminhos de consulta. Os que só repetem os arquivos não estão detalhados. Estes trazem algo que **nenhum arquivo traz**:

| Recurso | O que acrescenta | Datas | Situação |
| --- | --- | --- | --- |
| `/deputados/{id}/historico` | Mudanças de exercício, partido e nome | `dataHora` | ✅ |
| `/proposicoes/{id}/tramitacoes` | **Todos os andamentos**, com regime, situação, órgão e despacho da época | `dataHora`, às vezes sem hora | ➖ **a maior oportunidade**: dataria urgência, apensação, relator e despacho às comissões |
| `/proposicoes/{id}/relacionadas` | Proposições ligadas | `dataApresentacao` da ligada | ➖ |
| `/legislaturas/{id}/lideres` | Líderes e vice-líderes por bancada | início e fim, sem hora | ➖ útil para distinguir líder de liderado |
| `/partidos/{id}/lideres` | O mesmo, por partido | início e fim | ➖ veio vazio no teste com o PT |
| `/blocos`, `/blocos/{id}/partidos` | Blocos e federações | nenhuma na listagem | ➖ composição de hoje (decisão D-016) |
| `/deputados/{id}/discursos` | Discursos, com transcrição | início do discurso | ➖ posição declarada antes do voto |
| `/deputados/{id}/mandatosExternos` | Cargos eletivos anteriores | só anos | ➖ |
| `/eventos/{id}/pauta` | Itens de pauta de uma reunião | não testado | ➖ |
| `/referencias/...` | Tabelas de códigos | nenhuma | ➖ |

- `/proposicoes/{id}/temas` devolve código, tema e relevância. **Também não traz data.**
- `/frentes/{id}/membros` devolve início e fim vazios, como o arquivo.

## 5. O que nenhuma fonte da Câmara informa

- A data em que um tema foi atribuído a uma proposição, ou refeito.
- A data em que cada coautor assinou.
- A data em que um deputado entrou ou saiu de uma frente. Só há o texto do diário, sem o nome na maioria dos casos.
- A hora em que cada orientação foi dada e em que cada presença foi marcada.
