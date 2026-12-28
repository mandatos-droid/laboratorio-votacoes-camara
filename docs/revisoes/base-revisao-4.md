# Revisão independente da base — revisor 4

Data: 28/12/2026. Alvo: as mudanças entre `b213fc1` e `e0484f9` (virada de ano e coletor da segunda fonte).

**Veredito:** a separação das linhas em três lados resistiu, mas a captura diária ainda pode publicar em `registro/` texto com o desfecho de votações de 2025–2026 (achado 1). Isso precisa ser corrigido antes da próxima captura.

**Contagem: 1 bloqueia, 5 importantes, 5 menores.**

- **Bloqueia**: resolver antes da próxima captura diária.
- **Importante**: pode distorcer a base, parar a captura ou deixar passar erro.
- **Menor**: impacto pequeno ou situação improvável.

## 1. Achados

Os códigos R1 a R10 estão na seção 5. Todos usam dados sintéticos.

| Nº | Gravidade | Arquivo e linha | O que é | Como reproduzir | O que proponho |
| --- | --- | --- | --- | --- | --- |
| 1 | **Bloqueia** | `lab/registro.py:408-418` | **O registro grava o desfecho de 2025–2026 junto com projetos de até 2024.** Quando uma unidade de `proposicoes` muda, vão para o Parquet todas as colunas, inclusive as de auditoria: `ultimo_despacho`, `situacao_na_captura`, `ultimo_andamento_em`, `ementa`. São o estado de hoje. A linha é do desenvolvimento, mas o texto é do período da prova | R1: o Parquet traz "aprovado em 20/08/2025. Sim: 300; nao: 100", e a ficha diz `so_impressao_digital: ["prova"]`. Na base real, 19.905 de 259.418 proposições do desenvolvimento têm último andamento em 2025–2026 (contei datas, não li texto). A unidade tem até 100 proposições: a mudança de uma leva as vizinhas | Não gravar em `conteudo/` as colunas de uso `auditoria` das tabelas legislativas. Elas já estão fora da impressão digital, então a conferência de `recuperar_versao` continua valendo. Testar que nenhuma coluna de auditoria sai |
| 2 | Importante | `lab/legislativo.py:56`, `402`, `504`; `lab/canonico.py:496` | **O filtro da D-058 só cobre eventos de mandato. A legislatura 58 ainda altera a visão de 2024 por quatro caminhos:** (a) membro de órgão em `orgaosDeputados-L58` com início antigo; (b) frente da 58ª com criação antiga; (c) autor sem exercício na 56ª ou na 57ª que assume em 2027: a assinatura dele some do desenvolvimento; (d) sigla que só aparece em evento de 2027 muda `tipo_bancada` e a orientação por partido de 2024 | R2: membros 4 → 5, frentes 1 → 2, assinaturas 2 → 1, orientação por partido 27 → 28. O caso (c) é possível com dado real: há 1.895 assinaturas, de 88 pessoas, sem exercício na base de desenvolvimento. O (a) tem precedente fraco: 53 linhas da 57ª começam antes dela, todas já presentes no arquivo da 56ª. O (b) não ocorreu na 57ª. O (d) hoje não teria efeito, porque nenhuma bancada está `desconhecida` | Aplicar a mesma regra de data a órgãos e frentes; linha repetida entre arquivos fica com a da legislatura antiga. Não deixar exercício da 58ª adiar assinatura de até 2024. Calcular os partidos conhecidos só com eventos dos lados pedidos |
| 3 | Importante | `lab/segunda_fonte.py:548`, `598`, `654`, `660` | **Uma única sessão que o portal não mostre para a captura diária por tempo indeterminado.** Se os arquivos dizem que houve votação nominal e a página não a traz, a coleta inteira falha e nada vai para o livro. Serve qualquer motivo permanente: página retirada, votação sem rótulo "(nominal)", placar escrito em votação que não foi nominal, mudança de layout | R3: o livro fica só com a captura anterior, e o manifesto sem a segunda fonte. A mensagem manda "rodar de novo", o que não resolve caso permanente. Não aconteceu em 28/12/2026 | Em `capturar`, registrar a sessão como erro visível e seguir. Se muitas falharem, parar e dizer que o layout pode ter mudado. A falha total continua certa em `base` |
| 4 | Importante | `lab/segunda_fonte.py:598-607` | **Resposta errada, mas inteira, é aceita e fica no cache.** (a) Lista parcial: basta uma votação nominal, mesmo que os arquivos tenham várias. (b) Página de outra sessão: nem o evento nem a data são conferidos | R4: 1 de 2 votações aceita, com 0 páginas refeitas e 0 instáveis. Uma página de 01/02/2018 entra como a sessão de 25/06/2019, e é essa data que decide o lado do lacre. Na coleta de referência, 693 de 693 sessões têm a data dos arquivos; 6 de 635 têm uma votação a menos, todas até 2024. Não verifiquei a causa; registro duplicado é uma explicação possível | Comparar a data com a de `eventos` e a quantidade com a dos arquivos. Diferença pede nova resposta; se persistir, vira aviso |
| 5 | Importante | `lab/segunda_fonte.py:597`; `lab/__main__.py:35` | **Falha em sessão que os arquivos não conhecem passa em silêncio.** (a) A página vazia padrão é aceita na primeira resposta. É o mesmo tipo de falha que motivou a D-059, justamente nas sessões que a D-055 quis cobrir. (b) `capturar` não olha nem mostra `respostas_instaveis`: grava o arquivo com linhas de erro e registra | R5: vazio falso aceito com um pedido só. Na referência são 46 sessões com 126 votações no desenvolvimento, e 8 com 19 na prova. O livro pode mostrar "removida" e depois "nova" sem a fonte ter mudado | Pedir confirmação do vazio também nessas sessões, ou avisar quando sessão que tinha votação na captura anterior vier vazia. Mostrar em `capturar` as respostas instáveis e guardá-las na ficha |
| 6 | Importante | `testes/` | **Regras novas sem teste.** Fiz 35 mutações, uma por vez: 23 foram acusadas, 11 passaram e 1 não terminou | Ver a seção 2 | Um teste para cada uma. Prioridade: `abrir_prova` não ler 2027 e a prova não ir para o disco |
| 7 | Menor | `lab/canonico.py:487` | **Só dois lugares conferem o estado global.** `canonico.construir(..., incluir_posterior=True)` em captura de 2027, sem `definir_captura`, devolve zero votação de 2027 sem avisar. O mesmo vale para `abrir_prova`, `eventos_a_coletar` e `coletar`, que não conferem | R6: sem a chamada, 4 votações; com ela, 5 | Chamar `conferir_captura` no começo de `canonico.construir` |
| 8 | Menor | `lab/contratos.py:229` | **Presença de sessão da prova pode ir para o posterior.** O lado das presenças vem do fim da sessão, e não do início. Sessão de 31/12/2026 que termine em 01/01/2027 tem a lista de presença gravada | R7: `posterior/presencas.parquet` com a sessão de 31/12/2026. Exige sessão na virada do ano, que é improvável. No desenvolvimento, 39 de 504 sessões ficam públicas em outro dia | Decidir o lado pelo início da sessão, como em `sessoes` |
| 9 | Menor | `lab/lacre.py:132-135` | **Há linha que não entra em lado nenhum.** Proposição datada de dezembro de 2026 que esteja no arquivo de 2027 é da prova pela data, mas a prova não abre esse arquivo | R8: ausente nos três lados, sem aviso. Entre 2020 e 2026, cada arquivo anual tem de 25 a 3.215 proposições com data do ano anterior | Contar e avisar. Não pôr na prova, que não pode mudar com dado novo |
| 10 | Menor | `lab/lacre.py:119` | **Não há caminho para o lado posterior sem receber a prova.** A nota da virada manda usar `tabelas_para_auditoria_estrutural`, que devolve os três lados | Leitura do código | Função que devolva só desenvolvimento e posterior |
| 11 | Menor | `lab/segunda_fonte.py:431`, `645` | **Dois limites do coletor.** (a) Um 404 em uma sessão derruba a coleta com `ArquivoAusente`, sem a saída 4 nem o nome do evento. (b) Se o portal puser um texto variável em cada página, a comparação entre páginas vazias se desliga sem aviso | R9 e R10 | Tratar erro de rede por sessão. Comparar o texto visível, e não os bytes, e avisar quando não houver maioria |

### Sobre o achado 1

- A nota da virada de ano já aponta o risco e pede decisão. A revisão 2 (achado 9) tratou das mesmas colunas no disco local. O que muda é o destino: um repositório público, por um processo diário e automático.
- **Ainda não vazou.** O branch `capturas` só tem a captura de 28/12/2026, que não guarda conteúdo.
- O lado posterior grava as mesmas colunas. A correção deve valer para os dois.

## 2. Regras desligadas em cópia

Fiz 35 mutações, uma por cópia, e rodei nove arquivos de teste em cada: **23 acusadas, 11 passaram e 1 não terminou**. As 11 também passaram em `test_base_real.py`.

**Passaram, isto é, não têm proteção:**

| Regra desligada | Risco |
| --- | --- |
| `abrir_prova` não lê 2027 em diante | A prova mudaria com dado novo |
| `base` não grava a prova em disco (fiz gravar em `prova2`) | Conteúdo lacrado em disco |
| `base` chama `definir_captura` | `conferir_captura` acusaria depois do download |
| `base` não busca o que o manifesto diz que faltava | Refazer uma captura antiga traria arquivo novo |
| 01/01/2027 00:00 é posterior em `lado_de` | Votação desse instante cairia na prova. Em `lado` a regra tem teste |
| Registro "no início da legislatura" da 58ª, datado de janeiro de 2027, fica fora | Metade da D-058 |
| Falta do arquivo da legislatura 57 é erro na leitura | Membros sumiriam em silêncio |
| Placar no texto faz a sessão contar como esperada | Sessão sem voto nos arquivos voltaria a aceitar vazio |
| Página de votação do portal precisa estar inteira | Página cortada entraria no cache |
| Saída 4 separada da saída 2 (duas mutações) | "Coleta instável" viraria "fonte mudou" |

**Não terminou:** sem `conferir_captura` em `incremental.capturar`, o teste ficou parado, provavelmente tentando a rede, e eu o interrompi. Convém o teste passar um `baixar` falso.

**Acusadas:** fim do lacre, fronteira em `lado`, linha sem data, `conferir_captura` (inteira e em `lacre`), evento da 58ª anterior ao ano, origem da prova, repetição entre lados (duas), `_conferir_lado`, conteúdo da prova no registro, corte do histórico de mandato, transição de 60 dias, arquivo da 58ª ausente, arquivo que some, sufixo do posterior e sete do coletor.

## 3. O que tentei e não quebrou

- **Linhas da prova em `registro/`.** Captura nova, repetida e modo estrito: nenhuma linha do lado `prova` é gravada. `_conferir_lado` recusa linha trocada de lado. O livro mostra da prova só o identificador da unidade, a contagem de linhas e a impressão digital. O problema do achado 1 está nas colunas, não nas linhas.
- **Fronteira.** 31/12/2026 23:59 é prova; 01/01/2027 00:00 é posterior, em `lado` e em `lado_de`. A base não tem fuso. Linha sem data conta como prova.
- **Construção padrão.** Não abre arquivo anual de 2025 em diante, nem com `incluir_posterior=True`.
- **Dado de 2027 na prova e no desenvolvimento.** Com arquivos anuais de 2027, as impressões digitais dos dois lados não mudam.
- **`juntar` e sufixos.** Sem chave repetida entre desenvolvimento e posterior; `@prova` e `@posterior` não se misturam.
- **Temas.** O lado vem da data da proposição, e não da captura. Tema de projeto de 2025 não vira posterior em 2027.
- **Estado entre testes.** A fixture automática restaura o estado antes e depois de cada teste.
- **Laço no coletor.** Não há: são no máximo 5 respostas por página. Se o portal inteiro falhar, porém, são cerca de 30 segundos de espera por página, sem desistência antecipada.
- **Mudança de layout.** Página desconhecida é recusada, e não lida como vazia. O preço é o achado 3.
- **Cache antigo.** Página vazia deixada por execução anterior é conferida de novo.

## 4. O que olhei do período lacrado e o que não verifiquei

- **Olhei:** nomes de arquivo, quantidade de linhas, datas, ids de evento, quais votações têm voto e a contagem de votações por sessão. `_sessoes_com_nominal` passa a descrição por uma expressão regular para saber se há placar; não imprimi nem guardei texto ou valor.
- **Não olhei:** sentido de voto, orientação, resultado ou despacho. Não gravei tabela da prova.
- **Não verifiquei:**
  - o comportamento atual do portal: não fiz coleta;
  - como a Câmara vai preencher os arquivos da legislatura 58: os casos do achado 2 são possibilidades demonstradas em dado sintético;
  - se as 88 pessoas do achado 2 voltam em 2027;
  - a causa das 6 sessões com uma votação a menos.

## 5. Como reproduzir

Salvar como `testes/test_demo.py` em uma **cópia** do repositório e rodar `python -W ignore -m pytest -q -s testes/test_demo.py`.

```python
import json
import pandas as pd
import pytest
import test_legislativo as tl
from conftest import _csv, _votacao
from test_segunda_fonte import SESSAO_VAZIA, lista, pagina_do_painel, portal
from test_virada_de_ano import FEVEREIRO, JANEIRO, REFERENCIA, _arquivos_de_2027, bruto_2027, camara
from lab import __main__ as principal
from lab import canonico, fontes, incremental, lacre, registro, tempo
from lab import segunda_fonte as sf


def test_r1_despacho_da_prova_no_registro(camara):
    def gravar(ementa):
        p = tl._prop(100, "2024-01-10T10:00:00", ano="2024", ementa=ementa, status="2025-08-20T20:00:00")
        p["ultimoStatus_despacho"] = "SINTETICO: aprovado em 20/08/2025. Sim: 300; nao: 100"
        tl._csv(camara.pasta / "proposicoes-2024.csv", [p, tl._prop(50, "2024-01-11T10:00:00", tipo="REQ", ano="2024")])
    gravar("Altera a lei."); camara.capturar(REFERENCIA)
    gravar("Altera a lei X."); print(camara.capturar("2026-12-29")["so_impressao_digital"])
    print(pd.read_parquet(camara.projeto / "registro/conteudo/2026-12-29/proposicoes.parquet")["ultimo_despacho"].tolist())


def test_r2_legislatura_58_muda_a_visao_de_2024(bruto):
    tl._csv(bruto / "proposicoesAutores-2024.csv", [tl._autor(100, 1, 1), tl._autor(100, 2, 9)])
    pasta = bruto.rename(bruto.parent / FEVEREIRO); fontes.definir_captura(FEVEREIRO)
    antes = canonico.construir(pasta)
    tl._csv(pasta / "orgaosDeputados-L58.csv", [tl._membro(1, "CCJC", 2, "2024-02-01")])
    f = pd.read_csv(pasta / "frentes.csv", sep=";", dtype=str, encoding="utf-8-sig")
    nova = f.assign(id="99", idLegislatura="58", dataCriacao="2024-02-01")
    pd.concat([f, nova]).to_csv(pasta / "frentes.csv", sep=";", index=False, encoding="utf-8-sig")
    posse = {"dataHora": "2027-02-01T10:00", "idLegislatura": 58, "situacao": "Exercício", "condicaoEleitoral": "Titular", "siglaPartido": "Bloco Novo...", "siglaUf": "SP", "descricaoStatus": "Posse"}
    with open(pasta / "deputados-historico.jsonl", "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps({"id": 9, "historico": [posse]}) + "\n")
    depois = canonico.construir(pasta)
    a, d = (tempo.Base(t).visao("100-1", "H1") for t in (antes, depois))
    for nome in ("membros_de_orgao", "frentes", "autores_de_proposicao"):
        print(nome, len(a.tabela(nome)), "->", len(d.tabela(nome)))
    print("orientacao_por_partido", len(antes["orientacao_por_partido"]), "->", len(depois["orientacao_por_partido"]))


def test_r3_uma_sessao_para_a_captura(camara):
    camara.capturar(REFERENCIA); _arquivos_de_2027(camara.pasta)
    fontes.definir_captura(JANEIRO); camara.dia = JANEIRO
    def segunda(pasta): raise sf.ColetaInstavel("evento 20")
    catalogo = [(n, u) for n, u in principal.todos_os_arquivos() if (camara.pasta / n).exists() or fontes.pode_faltar(n)]
    p = camara.projeto
    with pytest.raises(sf.ColetaInstavel):
        incremental.capturar(JANEIRO, lambda _: sorted(camara.historico), p / "bruto", p / "manifestos", p / "registro", segunda=segunda, tamanho=camara.tamanho, baixar=camara.baixar, catalogo=catalogo)
    print(registro.ler_livro(p / "registro").attrs["capturas"], sf.ARQUIVO in camara.manifesto(JANEIRO)["arquivos"])


def test_r4_lista_parcial(portal):
    pd.DataFrame([(i, "PLEN", "7", "Aprovado.") for i in ("a", "a2")], columns=["id", "siglaOrgao", "idEvento", "descricao"]).to_csv(portal.pasta / "votacoes-2019.csv", sep=";", index=False)
    pd.DataFrame({"idVotacao": ["a", "a2"]}).to_csv(portal.pasta / "votacoesVotos-2019.csv", sep=";", index=False)
    portal.respostas = {sf.url_portal(7): [lista((11, "PL Nº 1/2019 - A (Nominal)"))], sf.url_painel(11): [pagina_do_painel()]}
    print(portal.coletar(7))


def test_r4_pagina_de_outra_sessao(portal):
    outra = lista((99, "PL Nº 9/2018 - Z (Nominal)")).replace("25/06/2019", "01/02/2018")
    portal.respostas = {sf.url_portal(7): [outra], sf.url_painel(99): [pagina_do_painel("01/02/2018")]}
    portal.coletar(7); print([(l["data"], l["evento"], l["item"]) for l in portal.linhas()])


def test_r5_vazio_falso(portal):
    portal.respostas = {sf.url_portal(8): [SESSAO_VAZIA, lista((11, "PL (Nominal)"))]}
    print(portal.coletar(8)["votacoes"], len(portal.pedidos))


def test_r6_estado_errado(bruto_2027):
    for captura in (REFERENCIA, JANEIRO):
        fontes.definir_captura(captura)
        print(captura, len(canonico.construir(bruto_2027, incluir_posterior=True)["votacoes"]))


def test_r7_presenca_da_prova(camara):
    camara.capturar(REFERENCIA)
    _csv(camara.pasta / "eventos-2025.csv", [{"id": "11", "dataHoraInicio": "2026-12-31T22:00:00", "dataHoraFim": "2027-01-01T00:20:00", "descricaoTipo": "Sessao"}])
    _csv(camara.pasta / "votacoes-2025.csv", [_votacao("100-9", "2026-12-31", "2026-12-31T23:59:30", evento="11")])
    camara.capturar(JANEIRO); print(camara.guardados(JANEIRO))


def test_r8_linha_sem_lado(bruto_2027):
    tl._csv(bruto_2027 / "proposicoes-2027.csv", [tl._prop(400, "2027-01-04T09:00:00", ano="2027"), tl._prop(401, "2026-12-31T18:00:00", ano="2027")])
    print([401 in set(t["proposicoes"]["id_proposicao"]) for t in lacre.tabelas_para_auditoria_estrutural(bruto_2027)])


def test_r9_404_em_uma_sessao(portal, monkeypatch):
    def baixar(url, destino): raise sf.coleta.ArquivoAusente(url)
    monkeypatch.setattr(sf.coleta, "baixar", baixar)
    with pytest.raises(sf.coleta.ArquivoAusente): portal.coletar(8)


def test_r10_vazias_com_texto_variavel(portal):
    portal.respostas = {sf.url_portal(e): [SESSAO_VAZIA.replace("<html>", f"<html><!-- {e} -->")] for e in range(8, 12)}
    portal.respostas[sf.url_portal(12)] = [SESSAO_VAZIA.replace("<html>", "<html><p>muito diferente</p>"), lista((11, "PL (Nominal)"))]
    print(portal.coletar(8, 9, 10, 11, 12)["votacoes"], len(portal.pedidos))  # 0 votações, 5 pedidos: nada foi repetido
```

As contagens da base real saem de `dados/canonico/2026-12-28/desenvolvimento`: `ultimo_andamento_em >= 2025-01-01` em `proposicoes`; assinaturas de proposição apresentada desde 01/02/2019 cujo `id_deputado` não tem evento "Exercício". As de sessão saem da data e do id do evento em cada linha de `segunda-fonte.jsonl`, comparados com `votacoes` e `eventos`.
