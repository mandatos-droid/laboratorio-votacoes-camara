# Virada de ano: 2027, legislatura 58 e fim do período lacrado

Data: 28/12/2026. Parte do commit `b213fc1`. Fecha, no código, a pendência D-045 e os achados 5 e 6 da revisão 3. Testes: `testes/test_virada_de_ano.py`. A seção 7 registra o que mudou depois da revisão 4 e prevalece sobre as anteriores.

## 1. Situação

- Uma captura de 2027 baixa os arquivos do ano, põe as votações no lado **posterior** e as registra no livro.
- A prova continua sendo 2025–2026. Dado de 2027 não a altera.
- Na captura de referência nada mudou: tabelas, relatório, documentos e livro saem idênticos (seção 4).
- Do período lacrado, só a impressão digital vai para o registro. O conteúdo deixou de ser gravado.
- **Achado no caminho:** ligar a legislatura 58 faria a base de 2023 conhecer o futuro. Está corrigido (seção 3, item 1).

| Lado | Período | Lacrado? | O que vai para `registro/` |
| --- | --- | --- | --- |
| desenvolvimento | até 31/12/2024 | não | impressão digital e conteúdo do que mudou |
| prova | 2025 e 2026 | **sim** | só impressão digital |
| posterior | 2027 em diante | não | impressão digital e conteúdo, em `conteudo/<captura>/posterior/` |

## 2. O que mudou, arquivo por arquivo

| Arquivo | Mudança |
| --- | --- |
| `lab/fontes.py` | `definir_captura` ajusta `ANO_FINAL` e `LEGISLATURAS`. `conferir_captura` recusa trabalhar com o estado de outra captura. `pode_faltar` diz que arquivo pode ainda não existir. Regra de datas das legislaturas |
| `lab/contratos.py` | `LACRE_FIM = "2027-01-01"` (exclusivo), `LADOS` e `lado(data)` |
| `lab/canonico.py` | `incluir_posterior`, só por nome, em toda a construção. `separar` devolve três lados. `juntar` une lados. Filtro de eventos da legislatura nova com data impossível |
| `lab/lacre.py` | `tabelas_para_auditoria_estrutural` devolve (desenvolvimento, prova, posterior) |
| `lab/legislativo.py` | `ARQUIVOS` virou `arquivos()`. O arquivo de membros da legislatura que acaba de começar pode faltar |
| `lab/objetos.py` | Repassa `incluir_posterior` |
| `lab/segunda_fonte.py` | `eventos_a_coletar`, `construir` e `ler_jsonl` com três lados. `legislatura_do_dia` conhece a 58ª |
| `lab/coleta.py` | `ArquivoAusente` separa o 404 das outras falhas. O manifesto ganha `ausentes_na_fonte` quando há ausência |
| `lab/incremental.py` | Ausência de arquivo novo não derruba a captura. Transição de 60 dias no histórico dos deputados |
| `lab/registro.py` | Terceiro lado, sufixo `@posterior`, conteúdo da prova não gravado, campo `so_impressao_digital` na ficha. `recuperar_versao` e `modo_estrito` aceitam o posterior |
| `lab/__main__.py` | `base` e `capturar` chamam `definir_captura` primeiro. `capturar` mostra quantas unidades diferem do livro. `base` não busca hoje o que o manifesto diz que não existia no dia da captura |
| `testes/` | Arquivo novo com 20 testes. Os antigos foram ajustados às assinaturas novas e à regra de não gravar conteúdo da prova |

## 3. Decisões tomadas dentro do desenho

1. **Evento da legislatura 58 com data falsa fica fora.** A fonte já traz, para 325 deputados, "Partido no início da legislatura" da 58ª com data de 01/02/2023 e o partido de agora. Exemplo: um deputado que em 2023 era do União aparece como PP em 01/02/2023. Sem filtro, a captura de 01/02/2027 alterava 325 unidades do desenvolvimento, e a base de 2023 saberia quem seria reeleito. Saem dois tipos de evento da 58ª em diante: o registro "no início da legislatura" datado de antes do início, e qualquer evento datado de antes do ano em que ela começa. Um aviso mostra quantos saíram. As legislaturas 56 e 57 não mudam.
2. **`separar` devolve três lados.** Uma segunda função deixaria dois jeitos de dividir a base.
3. **A prova do livro é a que `abrir_prova` monta.** Em 2027 há três construções: a padrão, a que inclui a prova e a completa. A completa só fornece o posterior. Sem isso, uma proposição de janeiro de 2027 poderia mudar a data estimada de uma de dezembro de 2026. Custo: uma construção a mais, cerca de 1 minuto.
4. **O posterior vem da construção completa.** Boa parte das votações de 2027 deve ser sobre proposição de 2025 e 2026. Sem os arquivos desses anos, o objeto ficaria sem data. Consequência: `construir(incluir_posterior=True)` sozinho não abre 2025–2026, mas **não** reproduz o posterior do livro.
5. **Para o modo estrito com 2027:** usar as tabelas de `tabelas_para_auditoria_estrutural`, unidas por `canonico.juntar(desenvolvimento, posterior)`.
6. **Linha que já está em um lado anterior não se repete no posterior.** Um pedido de coautoria de 2027 em projeto de 2024 punha a mesma assinatura nos dois lados. Fica a mais antiga.
7. **Só o ano e a legislatura mais novos podem faltar.** A falta de outro arquivo, ou de um que a captura anterior tinha, continua sendo erro.
8. **Legislatura pela regra de 4 anos**, e não por `legislaturas.csv`: o catálogo precisa dela antes de haver arquivo baixado.
9. **Transição de 60 dias (acréscimo ao desenho).** No começo de uma legislatura, o histórico de quem é só da anterior também é baixado todo dia. Sem isso, se o cadastro da Câmara demorar a mudar, posse e fim de mandato só apareceriam na varredura seguinte, até 6 dias depois.

## 4. Evidência do critério de aceite

Rodado em uma cópia do repositório, sem rede, com o código final:

```
$ python -m lab base --captura 2026-12-28
[1/5] coleta da captura 2026-12-28
      todos os arquivos conferem com o manifesto
...
pronto: 2562 votações no desenvolvimento, 606 na prova
diferem do placar oficial: 0.702% no desenvolvimento e 0.821% na prova (limite: 3%)
[código de saída 0]
$ python -m lab capturar --captura 2026-12-28
captura 2026-12-28 já estava registrada: 56211 unidades; mudanças: {'nova': 56211, 'alterada': 0, 'removida': 0}
unidades que diferem do livro: 0
$ git status --short -- docs relatorios registro manifestos
(vazio)
```

- As 19 tabelas de desenvolvimento são iguais, byte a byte, às que estavam em disco.
- Impressões digitais antes e depois: 42.235 unidades da construção padrão e 55.953 da que inclui a prova, todas idênticas.
- Suíte completa: **329 testes passam** (309 anteriores e 20 novos).
- Mutação: sete regras novas foram desligadas, uma por vez, e os testes acusaram as sete. Uma delas (a prova vir da construção completa) passava na primeira rodada; o teste foi reforçado.

## 5. O que as capturas de 2027 vão fazer

Ensaiado com os arquivos reais de 28/12/2026, fingindo que a fonte ainda não tinha nada de 2027.

**01/01/2027**

1. Ano final 2027; legislaturas 56 e 57.
2. O catálogo pede os 10 arquivos anuais de 2027. Os que derem 404 vão para `ausentes_na_fonte`, e a captura segue.
3. Monta os três lados. O posterior pode vir quase vazio.
4. **O livro registra 1.495 órgãos removidos e 1.495 novos.** São órgãos sem data na fonte, que valem pela data da captura: passam de `@prova` para `@posterior`. Acontece uma vez só, ocupa 55 KB e não muda o modo estrito, porque a data pública deles já é a de cada captura.
5. A primeira captura com este código acende `codigo_mudou`. O aviso é esperado: as tabelas de referência não mudaram.

**01/02/2027**

1. Legislaturas 56, 57 e 58. O catálogo passa a pedir `orgaosDeputados-L58.csv`, que pode faltar.
2. Entram eventos de mandato, frentes e membros de órgão da 58ª, só no lado posterior (seção 7).
3. O histórico dos deputados da 57ª e da 58ª é baixado todo dia por 60 dias.
4. No ensaio, sem dado novo: zero unidades alteradas.

## 6. O que ainda pode quebrar

- **Resposta da fonte para arquivo inexistente.** O código espera 404. Não testei contra a fonte. Se vier 403, a captura falha com erro; se vier uma página com código 200, ela entra como se fosse o arquivo e a leitura falha.
- **Formato novo.** Rótulo de voto novo na segunda fonte vira erro na linha, e coluna que mude de nome derruba a leitura.
- **Blocos e federações da legislatura 58.** `lab/referencia/bancadas.csv` precisa das bancadas novas. Até lá elas saem como `desconhecida` e não cobrem partido.
- **Registro "no início da legislatura" da 58ª.** Se a fonte nunca corrigir a data, ele fica sempre fora. O partido vem então do evento de posse.
- **Conteúdo do desenvolvimento e do posterior tem colunas de retrato** (situação, último despacho). Um projeto de 2023 que mude no registro leva para o repositório o andamento dele em 2025–2026. Já era assim (D-054) e não foi alterado; merece decisão, à luz da D-047.
- **Textos que ficaram velhos,** fora do meu alcance: `docs/notas/lacuna-3-registro.md` (tabela da seção 2 e item 7 da lista final), a D-045 em `docs/decisoes.md` e a descrição de `frentes` no dicionário, que cita só as legislaturas 56 e 57 e não pôde mudar por causa do critério de aceite.
- **Relatório da base.** `python -m lab base` em captura de 2027 mede só desenvolvimento e prova; do posterior mostra a contagem de votações e não grava tabela em disco. *Nota de 31/12/2026: desde o protocolo 2.1 o comando `python -m lab base` recusa captura de 2027 em diante (D-091). Em 2027 quem roda é a captura diária, `make capturar`.*

## 7. Depois da revisão 4 (achados 2, 6 e 7)

### A legislatura 58 não altera mais o desenvolvimento nem a prova

O filtro da D-058 só cobria eventos de mandato. A regra agora é uma, com uma segunda para o lado posterior:

1. **Quem monta o desenvolvimento ou a prova não lê o que é de 2027 em diante.** Já valia para os arquivos anuais (`canonico.anos_de_leitura`). Passa a valer para as fontes que não são divididas por ano: arquivo de membros de órgão, frentes e histórico de mandato (`canonico.legislaturas_de_leitura` e o corte por data em `construir_eventos_de_mandato`). Não importa a data que a fonte escreve na linha.
2. **No lado posterior, linha da legislatura nova com data anterior a ela vale a partir do início dela.** A data da fonte continua na coluna própria (`inicio`, `criada_em`). Evento que também está no arquivo de uma legislatura anterior fica com a versão antiga.

| Caminho apontado | Por que fecha |
| --- | --- |
| (a) membro de órgão da 58ª com início antigo | o arquivo `L58` não é aberto; no posterior, a entrada vale a partir de 01/02/2027 |
| (b) frente da 58ª com criação antiga | a linha não é lida, nem a lista de integrantes dela; no posterior, idem |
| (c) autor que só assume em 2027 | a posse não é lida, e a assinatura fica onde estava |
| (d) sigla que nasce em 2027 | os partidos conhecidos saem só dos eventos e votos dos lados pedidos. Isso também tira 2025–2026 da classificação do desenvolvimento |

A data também conta, e não só a legislatura: suplente que assume em janeiro de 2027, ainda na 57ª, cairia no caso (c).

### Estado da captura

`canonico.construir` e `legislativo.construir` chamam `fontes.conferir_captura` no começo. `abrir_prova` passa por `canonico.construir`. Antes de abrir a prova em uma captura de 2027 é preciso chamar `fontes.definir_captura`.

### Testes

Cada uma das 11 regras que podiam ser desligadas sem ninguém notar tem teste, e a que travava na rede (`conferir_captura` em `incremental.capturar`) falha na hora.

### O que continua em aberto

- **Assinatura acrescentada em 2027 a projeto antigo.** Se um deputado que nunca exerceu mandato na 56ª nem na 57ª assumir em 2027 e pedir coautoria em projeto de até 2024, a assinatura entra no desenvolvimento com a data do projeto. Antes a posse a adiava, mas a mesma regra apagava a assinatura de quem já estava lá (há 1.895, de 88 pessoas). Uma captura sozinha não separa os dois casos. O livro de capturas separa: o grupo de proposições dela aparece como alterado, e o modo estrito passa a datá-lo do dia da captura.
- **Correção da própria fonte.** Fim de participação lançado no arquivo da 57ª, andamento novo no diário de uma frente antiga ou data de órgão alterada no cadastro continuam mudando as tabelas. Não vêm marcados como da legislatura nova.
- **`construir(incluir_posterior=True)` sozinho** lê tudo, e as linhas antigas dele podem diferir. O desenvolvimento é sempre o da construção padrão.
