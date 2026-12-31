# Coleta ao vivo das sessões: proposta de desenho

**Situação:** proposta do coordenador, de 31/12/2026. Nada aqui está construído. Precisa da aprovação do responsável antes de fevereiro de 2027 (protocolo 2.0, seção 7).

## 1. O que falta e por que importa

O horizonte H3 prevê o voto depois de conhecidas as orientações das bancadas. A fonte não diz a que horas cada orientação foi dada. Por isso o experimento **supõe** que elas eram públicas antes do voto. É o primeiro limite declarado no [relatório](../relatorio.md), e é no H3 que está o único resultado positivo.

A coleta ao vivo troca a suposição por medida: em dia de sessão, consulta as páginas oficiais a intervalos curtos e anota quando cada orientação apareceu.

```mermaid
flowchart LR
  A[Sessão do Plenário aberta] --> B[Consulta a cada minuto]
  B --> C{Mudou algo?}
  C -- não --> D[Anota só que consultou]
  C -- sim --> E[Anota o que apareceu e entre quais consultas]
  D --> B
  E --> B
  E --> F[Branch capturas, pasta ao-vivo]
```

## 2. O que a coleta registra

| Registro | Conteúdo | Para que serve |
| --- | --- | --- |
| Consulta | Instante da consulta (relógio da máquina e cabeçalho `Date` da resposta), endereço, código da resposta | Provar que a coleta estava viva. Sem isso, "não vi orientação" e "não olhei" seriam iguais |
| Votação vista | Identificador, sessão, primeira consulta em que apareceu, estado (aberta ou encerrada) | Saber quando a votação passou a existir na fonte |
| Orientação vista | Votação, bancada, orientação, **última consulta sem ela** e **primeira consulta com ela** | O dado que falta: a orientação apareceu entre esses dois instantes |
| Registro de abertura visto | Votação, texto do registro que diz o que será votado, última consulta sem ele e primeira consulta com ele | O dado que falta para H2: a que horas a fonte passa a dizer qual é o objeto da votação. Acrescentado em 31/12/2026, depois da revisão do ciclo 3 (D-097) |
| Mudança de orientação | O mesmo, para orientação que muda de valor | Orientação trocada durante a votação |

- **Por que o registro de abertura entra.** Em H2 o método sabe o que está sendo votado (texto-base, emenda, destaque, requerimento), e a revisão do ciclo 3 mostrou que é daí que vem o ganho das árvores nesse horizonte. A base supõe que esse registro estava público no primeiro voto, pelo relógio da fonte, com folga de segundos a minutos. Só a coleta ao vivo pode conferir.
- Guarda-se a mudança, não cada resposta inteira. O volume fica pequeno.
- A hora de cada voto não precisa ser coletada ao vivo: os arquivos oficiais já a trazem, depois.
- **O que se poderá afirmar:** "a orientação do partido X na votação Y apareceu na fonte entre 16h02 e 16h03". **O que não se poderá:** quando ela foi dita no Plenário. A fonte pode atrasar. O atraso da fonte é medido, o do microfone não.

## 3. O que ainda não sei

| Dúvida | Como se resolve |
| --- | --- |
| Qual endereço mostra as orientações durante a votação: a API de Dados Abertos (`/votacoes/{id}/orientacoes`), a página da sessão no portal ou o painel da Secretaria-Geral da Mesa | Só dá para saber com sessão aberta. Na primeira sessão com votação nominal, a coleta consulta os três e guarda tudo. Depois fica o melhor |
| De quanto em quanto tempo a fonte se atualiza | Mesma sessão de teste |
| Se a Câmara limita consultas frequentes | Uma consulta por endereço por minuto é pouco. Se houver bloqueio, a coleta registra e alonga o intervalo |

A Câmara está em recesso até 01/02/2027. Antes disso só é possível testar o leitor das páginas com páginas de sessões antigas.

## 4. Onde a coleta roda

A tarefa agendada de hoje (a captura diária) não serve como está: o intervalo mínimo dela é de uma hora.

| Opção | Como é | A favor | Contra |
| --- | --- | --- | --- |
| **A. GitHub Actions, no próprio repositório (recomendada)** | Um fluxo agendado começa de manhã nos dias úteis e fica em laço, consultando a cada minuto enquanto houver sessão. Grava no branch `capturas` | Cadência exata. Sem custo em repositório público. Tudo versionado. Não gasta tokens | Pede um arquivo de fluxo no branch principal e permissão de escrita para ele. Cada tarefa dura no máximo 6 horas, então são duas ou três por dia. O início agendado pode atrasar alguns minutos |
| B. Tarefa agendada do Claude, de hora em hora | Cada disparo fica em laço por 55 minutos | Não pede nada novo | Gasta tokens o dia todo. Há buraco entre um disparo e outro. Depende de a sessão durar uma hora inteira |
| C. Máquina do responsável | Um agendador local | Controle total | Depende de uma máquina ligada |

Com a opção A, a captura diária das 5h47 ganha uma conferência: se ontem houve votação nominal e não há registro de coleta ao vivo, ela avisa.

## 5. O lacre

- Tudo que a coleta ao vivo guarda é de 2027: é do lado lacrado.
- Fica no branch `capturas`, em pasta própria (`registro/ao-vivo/`), fora do branch de trabalho.
- Nenhuma regra, variável ou modelo lê essa pasta. Um teste acusa o módulo que tentar.
- A coleta não calcula nada sobre votos. Não mede acerto, não compara com previsão.

## 6. Para que o dado será usado

| Uso | Quando | Regra |
| --- | --- | --- |
| Medir a suposição de H3: que parcela dos votos foi dada depois de a orientação do partido estar na fonte | Na segunda prova | A leitura é declarada no registro de abertura, antes de abrir |
| Ler o resultado de H3 em dois recortes: orientação vista antes do voto, e as demais | Na segunda prova | Recorte declarado antes; não muda o veredito |
| Definir um horizonte novo, só com orientações vistas antes da abertura | Depois da segunda prova | Hipótese de um ciclo futuro |

O método que vai à segunda prova não muda por causa da coleta. Ela serve para dizer o quanto do resultado de H3 depende da suposição.

## 7. Como falha, e o que acontece

| Falha | O que fica registrado | Consequência |
| --- | --- | --- |
| A coleta não rodou em um dia de sessão | Nenhuma consulta naquele dia | As votações do dia ficam sem hora de orientação. Não se inventa |
| A fonte ficou fora do ar por alguns minutos | Consultas com erro | O intervalo em que a orientação apareceu fica mais largo |
| A orientação já estava lá na primeira consulta | "Vista pela primeira vez" sem "última consulta sem ela" | Só se sabe que apareceu antes daquele instante |
| A fonte só publica orientações depois de encerrada a votação | Todas as orientações aparecem depois do último voto | A suposição de H3 não pode ser conferida por esta fonte. É resultado, e é publicado |

## 8. O que eu preciso que você decida

1. Onde roda: A, B ou C.
2. Se eu posso criar o arquivo de fluxo no branch principal e pedir a permissão de escrita (só na opção A).
3. Data de início: 01/02/2027, com a primeira semana como teste dos três endereços.

## 9. Trabalho, se aprovado

| Passo | Quem | Quando |
| --- | --- | --- |
| Leitor das páginas e formato do registro, testados com páginas antigas | Um construtor | Janeiro |
| Revisão independente: o que a coleta afirma e o que não pode afirmar | Um revisor | Janeiro |
| Primeira sessão: três endereços em paralelo | Coleta | Primeira votação nominal de fevereiro |
| Escolha do endereço e do intervalo, com os números da primeira semana | Coordenador, para sua aprovação | Fevereiro |
