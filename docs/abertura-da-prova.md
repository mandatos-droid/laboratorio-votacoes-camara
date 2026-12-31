# Abertura da prova lacrada

Registro de abertura (protocolo, seção 5). Este arquivo entra no repositório em um único commit, depois da aprovação do responsável, e nunca mais é editado.

## O que será aberto

- **Período:** votações nominais do Plenário de 01/01/2025 a 28/12/2026, o dia da captura de referência. A base tem 606 votações em 133 dias nesse período; entram na medida as elegíveis.
- **Treino:** 2019–2024.
- **Dados:** captura `2026-12-28`, 164 arquivos, guardados na release `captura-2026-12-28`. SHA-256 do manifesto: `28502f83f4f98e47c62c5b35c4ffcb4bdffb07da7e65544d4a6793231b21d0b5`.
- **Protocolo:** versão 1.10.
- **Método:** commit do método congelado: `74fc9dbdf0021fdb8eb1d89fcfb31ef1f3af6d08`

## O que vai à prova

| Horizonte | Modelo congelado | Régua | No desenvolvimento (rodada 2) |
| --- | --- | --- | --- |
| H1, véspera | `modelo-regras` | Melhor entre as regras 1, 2, 3 e 7 | Não venceu (0,670 contra 0,663 da regra 3) |
| H2, abertura | `modelo-regras` | Melhor entre as regras 1, 2, 3, 4 e 7 | Não venceu (0,636 contra 0,657 da regra 7; intervalo inclui zero) |
| H3, depois das orientações | `modelo-arvores` | Melhor entre as regras 1 a 8 | Venceu com relevância (0,242 contra 0,287 da regra 8; redução de 15,8%) |

A melhor regra de cada horizonte é a de menor log loss na própria prova, o que favorece as regras. O veredito é o da seção 8 do protocolo. H1 e H2 vão para constar: nenhum modelo venceu as regras nesses horizontes.

## Declarado antes de abrir

1. **O veredito de H3 é o geral.** O relatório traz também H3 por origem da orientação e por ano. Em 2025, 60,5% dos votos não têm orientação do partido, contra 1,8% a 6,8% por ano em 2019–2024, porque a fonte traz as linhas dos blocos sem valor (D-075). As regras 6 e 8 descem para regras mais fracas na maior parte desses votos.
2. **Medida descritiva de ordenação da divergência**, fora do veredito (protocolo, seção 7). No desenvolvimento: no 1% do topo, 91,9% divergem com o modelo de árvores e 81,9% com a regra 8, contra 9,6% de taxa geral. Ela só cobre votos com orientação.
3. **Ressalvas que acompanham o resultado:** a variável de afinidade mudou depois do registro do ciclo 1 (D-071); as regras 7 e 8 entraram depois de vistos resultados do desenvolvimento e só endurecem a régua (D-065, D-072); o limite da parada 1 foi elevado de 1% para 3% depois de visto o número (D-027).
4. **O que já foi visto do período lacrado:** só estrutura, listada na seção 5 do protocolo.
5. **Regra de falha depois da abertura:** seção 8.1 do protocolo, casos A a D aprovados pelo responsável (D-077).
6. **Caso E, aprovado junto com este registro.** Se houver um segundo defeito de código, ou um defeito no próprio lacre, não há segunda correção: publica-se que a prova foi aberta e não produziu resultado válido, e qualquer número obtido depois sai como contaminado (D-079).

## Roteiro da abertura

Quem opera é o coordenador, nesta sessão. Cada passo fica anotado em `docs/decisoes.md` depois de feito.

1. No diretório do projeto, no commit deste registro, com `git status` limpo. `git fetch --all`. Conferir que os únicos arquivos ignorados são `.venv/`, `dados/` e caches.
2. Conferir o registro sem abrir nada: `lacre.commit_congelado()` devolve o hash citado acima, e `lacre.ensaio_do_congelado()` aceita o ensaio.
3. Conferir que não há nenhum processo `lab prova` vivo. Só uma execução por vez, sempre.
4. `make prova`, em processo que sobrevive ao fim da sessão. Cerca de 40 a 55 minutos e 5 GB de memória.
5. Assim que o commit da marca de abertura aparecer, `git push`, de outro terminal. Outro `git push` depois de qualquer falha anotada.
6. Ao terminar, o programa põe o resultado e a marca em um commit. `git push` antes de qualquer leitura do resultado.
7. Se falhar: ninguém olha previsão nem medida. Confirmar que o processo morreu, registrar em `docs/decisoes.md` e seguir a seção 8.1. Se ficar uma trava do Git (`.git/index.lock`) sem Git rodando, apagá-la. Depois de um segundo registro, o relatório do revisor não muda mais.

## Aprovação

Aprovado pelo responsável em 30/12/2026, por escrito, na sessão do coordenador: "Aprovo o registro de abertura, pode rodar a prova".
