# Reprodução da base em máquina limpa

28/12/2026. Uma sessão separada, em outra máquina, só com o repositório, rodou `make base` e relatou saída, tamanhos, hashes e tempos. Ela não editou nada e não abriu conteúdo de arquivo de dados. O coordenador não participou da execução.

| Tentativa | Commit | Ponto de partida | Resultado | Tempo |
| --- | --- | --- | --- | --- |
| 1 | `b213fc1` | Máquina vazia | **Não reproduziu.** Saída 2: 163 de 164 arquivos conferem; `segunda-fonte.jsonl` saiu com 3.315 linhas em vez de 3.320 | 40 min 39 s |
| 2 | `e0484f9` | A mesma máquina, com os downloads e a página contaminada no cache | Reproduziu. O coletor pediu de novo 1 página; o arquivo saiu com o hash do manifesto | 8 min |
| 3 | `e0484f9` | Clone novo, sem dados nem ambiente Python | **Reproduziu.** Saída 0 em uma execução; nenhum arquivo versionado mudou; 344 testes, nenhum pulado | 44 min 14 s |
| 4 | `cbff383` | Clone novo, sem dados nem ambiente Python, depois das correções da quarta revisão | **Reproduziu.** Saída 0 em uma execução; nenhuma página pedida de novo; nenhum arquivo versionado mudou; 391 testes, nenhum pulado | 52 min 56 s |
| 5 | `a6066db` | 29/12/2026. Clone novo, sem dados nem ambiente Python; arquivos brutos vindos da release `captura-2026-12-28`, e não da Câmara | **Reproduziu.** 164 de 164 arquivos conferem com o manifesto; `make base` com saída 0 e nenhum arquivo versionado alterado; 782 testes, nenhum pulado; o ensaio do programa da prova deu as mesmas medidas da máquina do coordenador | 77 min: 2 min de download, 21 de base, 18 de testes, 35 de ensaio |

## O que falhou na primeira tentativa

O portal devolveu vazia a página da sessão 85597 (38.958 bytes, nenhum item; na coleta original, 564.854 bytes e 5 itens). O coletor aceitou a resposta e gravou o arquivo sem as cinco votações. A causa foi localizada só por comparação estrutural entre as duas máquinas: contagem de linhas, páginas com erro e resumo das chaves por bloco. A correção está na D-059.

A coleta original não tinha o mesmo defeito: nenhuma das 639 sessões com votação nominal nos arquivos tem página vazia no cache.

## Alcance

- A terceira e a quarta tentativas foram feitas no mesmo dia da captura, três e cinco horas depois. Quando a Câmara regenerar os arquivos, o esperado é saída 2, e a reprodução passa a depender da cópia guardada dos dados brutos, que está na release `captura-2026-12-28` desde 29/12/2026 (D-068). Reproduzir a partir da release foi testado na quinta tentativa.
- Na terceira e na quarta tentativas nenhuma página precisou ser pedida de novo. Quem exercitou a correção em caso real foi a segunda.
- Uma execução bem-sucedida não mede com que frequência o portal responde vazio. A captura diária registra esse número no manifesto (`paginas_refeitas`, `respostas_instaveis`).
- Continua sem detecção uma resposta vazia passageira em sessão que os arquivos não ligam a votação nominal (sessões do Congresso e votações que só a segunda fonte tem).

## Quinta tentativa: dependências novas, dados da release e programa da prova

- **Por que outra tentativa:** a etapa de modelos acrescentou o scikit-learn às dependências, e a instalação do zero não tinha sido testada. Desde 29/12/2026 a Câmara já não entrega os arquivos de 2026 como estavam na captura de referência.
- **Ambiente:** `make ambiente` em 9,6 s; as versões instaladas são as de `requirements.txt` (Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scikit-learn 1.10.0, scipy 1.18.1).
- **Dados:** os 164 anexos da release (2.353.483.211 bytes) baixados pela API do GitHub em 136 s. `make base` não baixou nada de novo da Câmara e deu 0,702% e 0,821% na parada 1, como na referência.
- **Ensaio:** 35 minutos, pico de 4,4 GiB de memória. O resumo SHA-256 de horizontes, vereditos e conferência com o desenvolvimento é `d4dc8b79f57ba08a34a01db9929d8a1a4240ecbedf4fd554126131ab5e4fd2af` nas duas máquinas.
- **Limites:** não há comando versionado que traga os arquivos da release; a sessão usou `gh api`, anexo por anexo. A prova não foi aberta: a sessão só rodou o programa com `--ensaio`.
