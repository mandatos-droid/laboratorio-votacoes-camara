"""Contratos de dados da base.

Cada tabela canônica declara aqui o seu grão, a sua chave, a regra que diz
quando cada linha se tornou pública e, coluna a coluna, de onde o dado vem e
como pode ser usado. O dicionário de dados em `docs/` é gerado a partir deste
arquivo; os testes conferem que as tabelas gravadas obedecem a ele.

Usos possíveis de uma coluna:

- chave      identifica a linha ou liga tabelas;
- premissa   é dado pela condição da previsão ("a votação acontece e o objeto
             é conhecido") e vale em todos os horizontes;
- abertura   só é conhecido quando a votação abre: vale em H2 e H3, não em H1;
- entrada    pode virar variável, desde que a linha já fosse pública no corte;
- alvo       é o que se quer prever;
- resultado  descreve o desfecho de uma votação. Só fica visível depois de a
             votação encerrar, portanto nunca entra na previsão dela mesma;
- auditoria  serve para conferir a base. Não entra em modelo, e a visão
             "até o corte" não entrega a coluna.
"""
from __future__ import annotations

from dataclasses import dataclass

# Período da segunda prova lacrada (protocolo 2.0, seções 2 e 7): do primeiro dia
# até a véspera do fim. A legislatura 58, que começa dentro dele, é desse lado.
# O que vem depois é dado novo, da captura diária.
LACRE_INICIO = "2027-01-01"
LACRE_FIM = "2028-01-01"  # exclusivo

# Primeiro e último dia da primeira prova, aberta em 30/12/2026 (D-083). Desde a
# D-086 é desenvolvimento: o teste da rodada 3.
PRIMEIRA_PROVA = ("2025-01-01", "2026-12-31")

LADOS = ("desenvolvimento", "prova", "posterior")


def lado(data: str) -> str:
    """Lado do lacre de uma data em texto ISO, com ou sem hora."""
    return "desenvolvimento" if data < LACRE_INICIO else "prova" if data < LACRE_FIM else "posterior"

USOS = ("chave", "premissa", "abertura", "entrada", "alvo", "resultado", "auditoria")


@dataclass(frozen=True)
class Coluna:
    nome: str
    tipo: str
    uso: str
    origem: str
    descricao: str


@dataclass(frozen=True)
class Tabela:
    nome: str
    grao: str
    chave: tuple[str, ...]
    publico_em: str  # regra, em texto, de quando a linha se torna pública
    lado_do_lacre: str  # coluna de data que decide desenvolvimento, prova ou posterior
    colunas: tuple[Coluna, ...]

    def nomes(self) -> list[str]:
        return [c.nome for c in self.colunas]


C = Coluna

VOTACOES = Tabela(
    nome="votacoes",
    grao="Uma votação nominal do Plenário (órgão PLEN com pelo menos um voto individual registrado).",
    chave=("id_votacao",),
    publico_em="Não se aplica: a tabela é o catálogo do que se quer prever. Só traz o que a premissa dá e os instantes de corte.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoes.id", "Identificador oficial da votação."),
        C("data", "data", "premissa", "votacoes.data", "Dia da sessão. Uma sessão que passa da meia-noite mantém a data em que começou. É a unidade do corte entre treino e teste."),
        C("ano", "inteiro", "premissa", "derivado de data", "Ano da sessão."),
        C("id_evento", "inteiro", "abertura", "votacoes.idEvento", "Sessão em que a votação ocorreu. Só é conhecida no dia."),
        C("aberta_em", "data e hora", "abertura", "menor votacoesVotos.dataHoraVoto", "Instante do primeiro voto registrado. É o corte dos horizontes H2 e H3."),
        C("ordem_no_dia", "inteiro", "abertura", "derivado de aberta_em", "Posição da votação na sequência do dia, pela ordem de abertura."),
        C("id_proposicao", "inteiro", "premissa", "votacoesProposicoes.proposicao_id", "Proposição afetada. Quando há mais de uma, fica a que coincide com o prefixo do id da votação; senão, a de menor id."),
        C("tipo_proposicao", "texto", "premissa", "votacoesProposicoes.proposicao_siglaTipo", "Sigla do tipo da proposição afetada (PL, MPV, PEC, PLP, REQ...)."),
        C("n_proposicoes", "inteiro", "auditoria", "contagem em votacoesProposicoes", "Quantas proposições a fonte associa à votação."),
    ),
)

RESULTADOS = Tabela(
    nome="resultados",
    grao="Uma votação nominal do Plenário.",
    chave=("id_votacao",),
    publico_em="encerrada_em: o maior entre o registro oficial do resultado e o último voto.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoes.id", "Identificador oficial da votação."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "Igual a encerrada_em."),
        C("registrada_em", "data e hora", "auditoria", "votacoes.dataHoraRegistro", "Quando a Câmara registrou o resultado."),
        C("ultimo_voto_em", "data e hora", "auditoria", "maior votacoesVotos.dataHoraVoto", "Instante do último voto registrado."),
        C("aprovacao", "inteiro", "resultado", "votacoes.aprovacao", "1 aprovado, 0 rejeitado, vazio quando a fonte não informa."),
        C("descricao", "texto", "resultado", "votacoes.descricao", "Texto oficial do resultado. Traz o desfecho e, muitas vezes, o placar."),
        C("classe_pela_descricao", "texto", "resultado", "regra sobre descricao", "Classe grossa do objeto, lida do texto do resultado. Suspeita de vazamento: a redação muda conforme o desfecho (decisão D-012)."),
        C("sim_oficial", "inteiro", "resultado", "votacoes.votosSim", "Votos Sim segundo o arquivo de votações."),
        C("nao_oficial", "inteiro", "resultado", "votacoes.votosNao", "Votos Não segundo o arquivo de votações."),
        C("outros_oficial", "inteiro", "resultado", "votacoes.votosOutros", "Demais votos segundo o arquivo de votações."),
        C("sim_na_descricao", "inteiro", "auditoria", "regra sobre descricao", "Votos Sim escritos no texto do resultado, quando há."),
        C("nao_na_descricao", "inteiro", "auditoria", "regra sobre descricao", "Votos Não escritos no texto do resultado, quando há."),
        C("total_na_descricao", "inteiro", "auditoria", "regra sobre descricao", "Total escrito no texto do resultado, quando há."),
        C("n_sim", "inteiro", "resultado", "contagem em votos", "Votos Sim contados nos votos individuais."),
        C("n_nao", "inteiro", "resultado", "contagem em votos", "Votos Não contados nos votos individuais."),
        C("n_abstencao", "inteiro", "resultado", "contagem em votos", "Abstenções contadas."),
        C("n_obstrucao", "inteiro", "resultado", "contagem em votos", "Obstruções contadas."),
        C("n_artigo17", "inteiro", "resultado", "contagem em votos", "Registros 'Artigo 17' (presidente da sessão)."),
        C("n_sem_valor", "inteiro", "resultado", "contagem em votos", "Linhas de voto com o campo de voto vazio."),
        C("reconciliacao", "texto", "auditoria", "regra sobre as contagens", "confere, diferença pequena (até 5 votos), diferença grande, sem placar no texto, sem voto aberto ou votos repetidos (idênticos aos de outra votação)."),
        C("elegivel", "booleano", "auditoria", "regra sobre reconciliacao", "Falso quando não há voto aberto, a diferença é grande ou os votos repetem os de outra votação. Votação não elegível fica fora da avaliação, e a visão não entrega nada dela."),
    ),
)

REGISTROS_PREVIOS = Tabela(
    nome="registros_previos",
    grao="Um registro oficial ligado à votação e anterior a ela: a abertura da votação ou a última apresentação na proposição.",
    chave=("id_votacao", "tipo"),
    publico_em="encerrada_em da votação: só então a ligação entre o registro e a votação é conhecida de todos. Para a própria votação que se prevê, a visão entrega à parte os registros com `registrado_em` anterior ao corte.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoes.id", "Identificador oficial da votação."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("tipo", "texto", "chave", "derivado", "'abertura' ou 'apresentacao'."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("registrado_em", "data e hora", "entrada", "ultimaAberturaVotacao_dataHoraRegistro ou ultimaApresentacaoProposicao_dataHoraRegistro", "Horário do próprio registro. Pode ser anos anterior à votação."),
        C("texto", "texto", "entrada", "ultimaAberturaVotacao_descricao ou ultimaApresentacaoProposicao_descricao", "Texto do registro. Descreve o que entra em votação ou o último documento apresentado."),
        C("id_proposicao", "inteiro", "entrada", "ultimaApresentacaoProposicao_idProposicao", "Proposição a que o registro de apresentação se refere."),
    ),
)

VOTOS = Tabela(
    nome="votos",
    grao="Um deputado em uma votação nominal do Plenário.",
    chave=("id_votacao", "id_deputado"),
    publico_em="encerrada_em da votação. O voto individual só conta como público quando a votação termina.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoesVotos.idVotacao", "Identificador oficial da votação."),
        C("id_deputado", "inteiro", "chave", "votacoesVotos.deputado_id", "Identificador oficial do deputado."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("votado_em", "data e hora", "auditoria", "votacoesVotos.dataHoraVoto", "Instante em que o voto foi registrado."),
        C("voto_bruto", "texto", "auditoria", "votacoesVotos.voto", "Valor original, sem alteração."),
        C("voto", "texto", "alvo", "regra sobre voto_bruto", "Sim, Não, Abstenção, Obstrução, Artigo 17 ou (vazio)."),
        C("escolha", "texto", "alvo", "regra sobre voto", "Sim ou Não; vazio nos demais casos. É o alvo principal."),
        C("partido_bruto", "texto", "auditoria", "votacoesVotos.deputado_siglaPartido", "Sigla do partido como veio na linha do voto."),
        C("partido", "texto", "entrada", "regra sobre partido_bruto", "Sigla padronizada do partido no momento do voto."),
        C("uf", "texto", "entrada", "votacoesVotos.deputado_siglaUf", "Unidade da federação do deputado."),
        C("legislatura", "inteiro", "entrada", "votacoesVotos.deputado_idLegislatura", "Legislatura do mandato."),
        C("fonte", "texto", "auditoria", "derivado", "'dados abertos' ou 'segunda fonte' (páginas do site da Câmara)."),
    ),
)

ORIENTACOES = Tabela(
    nome="orientacoes",
    grao="Uma bancada em uma votação nominal do Plenário.",
    chave=("id_votacao", "bancada_bruta"),
    publico_em="encerrada_em da votação, por convenção: a fonte não informa a hora da orientação. A orientação da própria votação só é entregue no horizonte H3.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoesOrientacoes.idVotacao", "Identificador oficial da votação."),
        C("bancada_bruta", "texto", "chave", "votacoesOrientacoes.siglaBancada", "Nome da bancada como veio. Nomes de bloco vêm truncados na fonte."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("tipo_bancada", "texto", "entrada", "tabela de referência de bancadas", "partido, federacao, bloco, governo, maioria, minoria, oposicao ou desconhecida."),
        C("orientacao_bruta", "texto", "auditoria", "votacoesOrientacoes.orientacao", "Valor original."),
        C("orientacao", "texto", "entrada", "regra sobre orientacao_bruta", "Sim, Não, Obstrução ou Liberado; vazio quando a bancada aparece sem orientar."),
    ),
)

ORIENTACAO_POR_PARTIDO = Tabela(
    nome="orientacao_por_partido",
    grao="Um partido coberto por alguma linha de orientação (própria, de federação ou de bloco) em uma votação nominal do Plenário. Partido sem linha nenhuma não aparece.",
    chave=("id_votacao", "partido"),
    publico_em="O mesmo de orientacoes.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "derivado", "Identificador oficial da votação."),
        C("partido", "texto", "chave", "linhas de orientação e tabela de bancadas", "Sigla padronizada do partido."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("orientacao", "texto", "entrada", "orientacoes, pela regra de precedência", "Orientação que vale para o partido: linha do próprio partido, depois federação, depois bloco. Linha própria vazia vale como 'não orientou' e não herda do bloco."),
        C("via", "texto", "entrada", "derivado", "De onde veio a linha que vale: direta, federacao, bloco_pelo_nome ou bloco_por_documento."),
        C("bancada_bruta", "texto", "auditoria", "orientacoes.bancada_bruta", "Linha de orientação que foi usada."),
    ),
)

EVENTOS_DE_MANDATO = Tabela(
    nome="eventos_de_mandato",
    grao="Um evento no histórico de um deputado: posse, afastamento, retorno, troca de partido.",
    chave=("id_deputado", "sequencia"),
    publico_em="A data e hora do próprio evento (modo de informação pública reconstruída).",
    lado_do_lacre="quando",
    colunas=(
        C("id_deputado", "inteiro", "chave", "API /deputados/{id}/historico", "Identificador oficial do deputado."),
        C("sequencia", "inteiro", "chave", "derivado", "Ordem do evento no histórico do deputado, por data e hora."),
        C("quando", "data e hora", "chave", "dataHora", "Data e hora do evento."),
        C("publico_em", "data e hora", "chave", "derivado", "Igual a quando."),
        C("legislatura", "inteiro", "entrada", "idLegislatura", "Legislatura do evento."),
        C("situacao", "texto", "entrada", "situacao", "Exercício, Licença, Afastado, SUPLENCIA, CONVOCADO, VACANCIA, FIM_MANDATO; vazio em eventos que só mudam nome ou partido."),
        C("condicao", "texto", "entrada", "condicaoEleitoral", "Titular ou Suplente."),
        C("partido", "texto", "entrada", "regra sobre siglaPartido", "Sigla padronizada do partido no evento."),
        C("uf", "texto", "entrada", "siglaUf", "Unidade da federação."),
        C("descricao", "texto", "auditoria", "descricaoStatus", "Texto oficial do evento."),
    ),
)

SESSOES = Tabela(
    nome="sessoes",
    grao="Uma sessão do Plenário em que houve votação nominal.",
    chave=("id_evento",),
    publico_em="O início da sessão.",
    lado_do_lacre="inicio",
    colunas=(
        C("id_evento", "inteiro", "chave", "eventos.id", "Identificador oficial do evento."),
        C("inicio", "data e hora", "entrada", "eventos.dataHoraInicio", "Início da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "Igual a inicio."),
        C("fim", "data e hora", "auditoria", "eventos.dataHoraFim", "Fim da sessão. Só é conhecido depois; não é entrada."),
        C("tipo", "texto", "entrada", "eventos.descricaoTipo", "Tipo da sessão (deliberativa, extraordinária...)."),
    ),
)

PRESENCAS = Tabela(
    nome="presencas",
    grao="Um deputado presente em uma sessão do Plenário em que houve votação nominal.",
    chave=("id_evento", "id_deputado"),
    publico_em="O fim da sessão, por convenção: a fonte não informa a hora em que cada presença foi registrada. Sem fim registrado, vale o encerramento da última votação da sessão.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_evento", "inteiro", "chave", "eventosPresencaDeputados.idEvento", "Identificador oficial do evento."),
        C("id_deputado", "inteiro", "chave", "eventosPresencaDeputados.idDeputado", "Identificador oficial do deputado."),
        C("publico_em", "data e hora", "chave", "derivado", "Fim da sessão."),
    ),
)

TABELAS = (
    VOTACOES,
    RESULTADOS,
    REGISTROS_PREVIOS,
    VOTOS,
    ORIENTACOES,
    ORIENTACAO_POR_PARTIDO,
    EVENTOS_DE_MANDATO,
    SESSOES,
    PRESENCAS,
)

POR_NOME = {t.nome: t for t in TABELAS}
NUCLEO = tuple(t.nome for t in TABELAS)

# Tabelas que existem só para medir a base. A visão "até o corte" não as entrega,
# nem como histórico.
SO_REGUA = ("objeto_auditado",)


def registrar(novas: tuple[Tabela, ...]) -> None:
    """Acrescenta contratos de outros módulos da base (proposições, órgãos, frentes...).

    É chamado uma vez, em `lab/__init__.py`. Assim `TABELAS`, `POR_NOME` e
    `COM_DATA_PUBLICA` sempre trazem todas as tabelas, sem importação circular.
    """
    global TABELAS, POR_NOME, COM_DATA_PUBLICA
    ja = {t.nome for t in TABELAS}
    TABELAS = TABELAS + tuple(t for t in novas if t.nome not in ja)
    POR_NOME = {t.nome: t for t in TABELAS}
    COM_DATA_PUBLICA = tuple(t.nome for t in TABELAS if t.nome != "votacoes")

# Tabelas que a visão "até o corte" entrega. `votacoes` fica de fora porque é
# o catálogo do que se prevê, e não informação sobre o desfecho.
COM_DATA_PUBLICA = tuple(t.nome for t in TABELAS if t.nome != "votacoes")
