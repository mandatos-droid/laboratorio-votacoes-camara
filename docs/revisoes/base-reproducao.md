# Reprodução da base em máquina limpa

28/12/2026. Uma sessão separada, em outra máquina, só com o repositório, rodou `make base` e relatou saída, tamanhos, hashes e tempos. Ela não editou nada e não abriu conteúdo de arquivo de dados. O coordenador não participou da execução.

| Tentativa | Commit | Ponto de partida | Resultado | Tempo |
| --- | --- | --- | --- | --- |
| 1 | `b213fc1` | Máquina vazia | **Não reproduziu.** Saída 2: 163 de 164 arquivos conferem; `segunda-fonte.jsonl` saiu com 3.315 linhas em vez de 3.320 | 40 min 39 s |
| 2 | `e0484f9` | A mesma máquina, com os downloads e a página contaminada no cache | Reproduziu. O coletor pediu de novo 1 página; o arquivo saiu com o hash do manifesto | 8 min |
| 3 | `e0484f9` | Clone novo, sem dados nem ambiente Python | **Reproduziu.** Saída 0 em uma execução; nenhum arquivo versionado mudou; 344 testes, nenhum pulado | 44 min 14 s |
| 4 | `cbff383` | Clone novo, sem dados nem ambiente Python, depois das correções da quarta revisão | **Reproduziu.** Saída 0 em uma execução; nenhuma página pedida de novo; nenhum arquivo versionado mudou; 391 testes, nenhum pulado | 52 min 56 s |

## O que falhou na primeira tentativa

O portal devolveu vazia a página da sessão 85597 (38.958 bytes, nenhum item; na coleta original, 564.854 bytes e 5 itens). O coletor aceitou a resposta e gravou o arquivo sem as cinco votações. A causa foi localizada só por comparação estrutural entre as duas máquinas: contagem de linhas, páginas com erro e resumo das chaves por bloco. A correção está na D-059.

A coleta original não tinha o mesmo defeito: nenhuma das 639 sessões com votação nominal nos arquivos tem página vazia no cache.

## Alcance

- A terceira e a quarta tentativas foram feitas no mesmo dia da captura, três e cinco horas depois. Quando a Câmara regenerar os arquivos, o esperado é saída 2, e a reprodução passa a depender da cópia guardada dos dados brutos, que está na release `captura-2026-12-28` desde 29/12/2026 (D-068). Reproduzir a partir da release ainda não foi testado em máquina limpa.
- Na terceira e na quarta tentativas nenhuma página precisou ser pedida de novo. Quem exercitou a correção em caso real foi a segunda.
- Uma execução bem-sucedida não mede com que frequência o portal responde vazio. A captura diária registra esse número no manifesto (`paginas_refeitas`, `respostas_instaveis`).
- Continua sem detecção uma resposta vazia passageira em sessão que os arquivos não ligam a votação nominal (sessões do Congresso e votações que só a segunda fonte tem).
