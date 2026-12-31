"""Tabelas legislativas: proposições, autores, temas, órgãos e frentes.

Mesmo padrão do resto da base: cada tabela tem contrato e cada linha tem
`publico_em`, o instante a partir do qual ela conta como pública. Quando a
fonte não data a informação, vale a data mais tardia defensável, e a convenção
está escrita no contrato. A evidência medida está em
`docs/notas/lacuna-2-legislativo.md`.

Dois cuidados que valem para todas as tabelas daqui:

1. A Câmara publica o estado de hoje, não o da época. Situação, relator,
   coordenador, partido em comissão e semelhantes são retratos da captura.
   Ficam com uso `auditoria`, que a visão "até o corte" não entrega. Não podem
   ter uso `resultado`: a visão entrega coluna de resultado assim que a linha
   fica pública.
2. A existência de uma linha também informa. Proposição anterior a 2019 só está
   aqui porque foi votada ou renumerada; por isso a linha só fica pública
   quando esse fato ficou.
"""
from __future__ import annotations

import re
import warnings
from pathlib import Path

import pandas as pd

from . import canonico, contratos, fontes
from .contratos import Coluna as C
from .contratos import Tabela

# --------------------------------------------------------------------------
# Arquivos brutos
# --------------------------------------------------------------------------

# A proposição mais antiga ligada a votação nominal de 2019-2026 é de 1994.
ANO_MAIS_ANTIGO = 1994
CONJUNTOS_DE_PROPOSICAO = ("proposicoes", "proposicoesAutores", "proposicoesTemas")


def anos_de_proposicao(incluir_prova: bool, *, incluir_posterior: bool = False) -> list[int]:
    return [*range(ANO_MAIS_ANTIGO, fontes.ANO_INICIAL), *canonico.anos_de_leitura(incluir_prova, incluir_posterior=incluir_posterior)]


def arquivos() -> list[tuple[str, str]]:
    """Pares (nome, URL) dos arquivos deste módulo, para os anos e legislaturas da captura em uso."""
    return [
        *((f"{conjunto}-{ano}.csv", fontes.url_anual(conjunto, ano)) for conjunto in CONJUNTOS_DE_PROPOSICAO for ano in range(ANO_MAIS_ANTIGO, fontes.ANO_FINAL + 1)),
        ("orgaos.csv", fontes.url_unico("orgaos")),
        *((f"orgaosDeputados-L{leg}.csv", f"{fontes.ARQUIVOS}/orgaosDeputados/csv/orgaosDeputados-L{leg}.csv") for leg in fontes.LEGISLATURAS),
        ("frentes.csv", fontes.url_unico("frentes")),
        ("frentesDeputados.csv", fontes.url_unico("frentesDeputados")),
    ]


def _membros_de_orgao_brutos(pasta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    """Um arquivo por legislatura. Só o da que acaba de começar pode faltar."""
    caminhos = {leg: pasta / f"orgaosDeputados-L{leg}.csv" for leg in canonico.legislaturas_de_leitura(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)}
    return pd.concat([canonico.ler_csv(c).assign(legislatura=leg) for leg, c in caminhos.items() if c.exists() or not fontes.pode_faltar(c.name)], ignore_index=True)


def _nao_antes_da_legislatura(quando: pd.Series, legislatura: pd.Series) -> pd.Series:
    """Adia para o início da legislatura nova a data anterior a ela.

    Linha que só existe por causa da 58ª em diante não era pública antes, mesmo
    que a fonte a date de 2024. As legislaturas 56 e 57 ficam como estão.
    """
    novas = {leg: pd.Timestamp(fontes.inicio_da_legislatura(leg)) for leg in fontes.LEGISLATURAS if fontes.legislatura_nova(leg)}
    inicio = pd.to_datetime(legislatura.map(novas)).astype("datetime64[s]")
    return quando.where(~(quando < inicio), inicio)

# --------------------------------------------------------------------------
# Contratos
# --------------------------------------------------------------------------

PROPOSICOES = Tabela(
    nome="proposicoes",
    grao="Uma proposição apresentada de 2019 em diante, ou mais antiga que foi renumerada de 2019 em diante ou está ligada a votação nominal do Plenário (afetada, objeto possível ou citada em registro prévio).",
    chave=("id_proposicao",),
    publico_em="Data e hora de apresentação. Sem hora na fonte, o fim do dia. Se a ordem dos identificadores mostra cadastro mais de 1 dia depois da data declarada, vale o cadastro estimado. Proposição anterior a 2019 só está aqui porque foi votada ou renumerada: vale o que vier antes, o encerramento da primeira votação ligada a ela ou o fim do ano da nova numeração.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_proposicao", "inteiro", "chave", "proposicoes.id", "Identificador oficial da proposição."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("universo", "texto", "auditoria", "derivado", "completo (apresentada de 2019 em diante: estão todas), renumerada ou referenciada (mais antiga, presente só porque foi renumerada ou votada). Contagem de proposições só vale no universo completo."),
        C("tipo", "texto", "entrada", "proposicoes.siglaTipo", "Sigla do tipo (PL, PEC, REQ, EMP...)."),
        C("apresentada_em", "data e hora", "entrada", "proposicoes.dataApresentacao", "Data declarada da apresentação. Meia-noite quer dizer que a fonte não informa a hora."),
        C("ementa_inicial", "texto", "entrada", "regra sobre ementa", "Ementa até o marcador 'NOVA EMENTA'. Vazia quando a fonte só guarda a ementa nova."),
        C("ementa", "texto", "auditoria", "proposicoes.ementa", "Ementa como está na captura. Pode trazer a ementa do texto aprovado: vaza o andamento."),
        C("numero", "inteiro", "auditoria", "proposicoes.numero", "Número. Muda quando a proposição é renumerada."),
        C("ano", "inteiro", "auditoria", "proposicoes.ano", "Ano da numeração. Zero nos tipos sem numeração anual."),
        C("palavras_chave", "texto", "auditoria", "proposicoes.keywords", "Indexação feita pela Câmara depois da apresentação, sem data."),
        C("id_principal", "inteiro", "auditoria", "proposicoes.uriPropPrincipal", "Proposição principal na captura. Muda com a apensação e a fonte não diz quando."),
        C("situacao_na_captura", "texto", "auditoria", "proposicoes.ultimoStatus_descricaoSituacao", "Situação na captura. Traz o desfecho."),
        C("regime_na_captura", "texto", "auditoria", "proposicoes.ultimoStatus_regime", "Regime de tramitação na captura. A urgência é decidida em votação."),
        C("ultimo_andamento_em", "data e hora", "auditoria", "proposicoes.ultimoStatus_dataHora", "Data do último andamento na captura."),
        C("ultimo_despacho", "texto", "auditoria", "proposicoes.ultimoStatus_despacho", "Texto do último andamento na captura. Traz o desfecho."),
        C("url_inteiro_teor", "texto", "auditoria", "proposicoes.urlInteiroTeor", "Endereço do texto. O arquivo por trás dele pode ter sido trocado."),
        C("atraso_estimado_dias", "número", "auditoria", "derivado da ordem dos ids", "Cadastro estimado menos data declarada, em dias."),
    ),
)

AUTORES = Tabela(
    nome="autores_de_proposicao",
    grao="Uma assinatura de autoria em uma proposição da tabela proposicoes.",
    chave=("id_proposicao", "ordem_assinatura"),
    publico_em="A mesma da proposição, com dois adiamentos. Coautor de proposição que teve pedido de inclusão ou retirada de assinatura: último andamento do último pedido. Deputado que ainda não tinha assumido: o seu primeiro exercício.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_proposicao", "inteiro", "chave", "proposicoesAutores.idProposicao", "Identificador oficial da proposição."),
        C("ordem_assinatura", "inteiro", "chave", "proposicoesAutores.ordemAssinatura", "Posição da assinatura."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("id_deputado", "inteiro", "chave", "proposicoesAutores.idDeputadoAutor", "Deputado autor. Vazio quando o autor não é deputado."),
        C("primeiro_signatario", "booleano", "entrada", "ordemAssinatura = 1", "A fonte trata todo signatário como autor; este é o que encabeça a proposição."),
        C("proponente", "booleano", "entrada", "proposicoesAutores.proponente", "Verdadeiro para proponente, falso para quem só apoiou."),
        C("tipo_autor", "texto", "entrada", "proposicoesAutores.tipoAutor", "Deputado(a), Senador(a), Órgão do Poder Executivo, comissão..."),
        C("nome_autor", "texto", "entrada", "proposicoesAutores.nomeAutor", "Nome do autor na fonte."),
        C("partido_bruto", "texto", "auditoria", "proposicoesAutores.siglaPartidoAutor", "Sigla como veio da fonte."),
        C("partido", "texto", "entrada", "partido_bruto padronizado", "Partido do autor quando assinou (é o da época, não o atual)."),
        C("uf", "texto", "entrada", "proposicoesAutores.siglaUFAutor", "Unidade da federação do autor."),
        C("motivo_da_data", "texto", "auditoria", "derivado", "proposição, pedido de coautoria ou primeiro exercício."),
    ),
)

TEMAS = Tabela(
    nome="temas_de_proposicao",
    grao="Uma área temática atribuída a uma proposição da tabela proposicoes.",
    chave=("id_proposicao", "cod_tema"),
    publico_em="O fim do dia da captura. A classificação é feita depois da apresentação e a fonte não diz quando nem se foi refeita. Na prática, nenhuma votação já ocorrida enxerga tema.",
    lado_do_lacre="proposicao_publica_em",
    colunas=(
        C("id_proposicao", "inteiro", "chave", "proposicoesTemas.uriProposicao", "Identificador oficial da proposição."),
        C("cod_tema", "inteiro", "chave", "proposicoesTemas.codTema", "Código do tema."),
        C("publico_em", "data e hora", "chave", "data da captura", "Ver a regra da tabela."),
        C("proposicao_publica_em", "data e hora", "auditoria", "proposicoes.publico_em", "Data pública da proposição. Só decide o lado do lacre; não é a data do tema."),
        C("tema", "texto", "entrada", "proposicoesTemas.tema", "Nome do tema."),
        C("relevancia", "inteiro", "auditoria", "proposicoesTemas.relevancia", "Campo da fonte sem documentação; é zero em 98% das linhas."),
    ),
)

ORGAOS = Tabela(
    nome="orgaos",
    grao="Um órgão da Câmara ou do Congresso: comissão, subcomissão, CPI, conselho, Mesa, Plenário...",
    chave=("id_orgao",),
    publico_em="Fim do dia de criação. Sem data de criação, o fim do dia do primeiro sinal de existência (instalação ou primeiro membro). Sem sinal nenhum, o fim do dia da captura.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_orgao", "inteiro", "chave", "orgaos.uri", "Identificador oficial do órgão."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("sigla", "texto", "entrada", "orgaos.sigla", "Sigla."),
        C("nome", "texto", "entrada", "orgaos.nome", "Nome completo."),
        C("tipo", "texto", "entrada", "orgaos.tipoOrgao", "Comissão Permanente, Comissão Especial, CPI..."),
        C("casa", "texto", "entrada", "orgaos.casa", "Câmara dos Deputados ou Congresso Nacional."),
        C("criado_em", "data", "auditoria", "orgaos.dataInicio", "Data de criação, quando a fonte informa."),
        C("instalado_em", "data", "auditoria", "orgaos.dataInstalacao", "Data da última instalação. Nas permanentes é a do ano da captura."),
        C("extinto_em", "data", "auditoria", "orgaos.dataFim", "Data de extinção. Só se conhece depois."),
        C("situacao_na_captura", "texto", "auditoria", "orgaos.descricaoSituacao", "Situação na captura."),
        C("origem_da_data", "texto", "auditoria", "derivado", "criação, primeiro sinal ou captura."),
        C("no_cadastro", "booleano", "auditoria", "derivado", "Falso quando o órgão só aparece na lista de membros."),
    ),
)

MEMBROS_DE_ORGAO = Tabela(
    nome="membros_de_orgao",
    grao="Uma entrada ou uma saída de um deputado em um cargo de um órgão.",
    chave=("id_orgao", "id_deputado", "cargo", "inicio", "evento"),
    publico_em="Fim do dia da entrada ou da saída: a fonte não traz hora. A linha de entrada não informa que houve saída, nem quando.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_orgao", "inteiro", "chave", "orgaosDeputados.uriOrgao", "Identificador oficial do órgão."),
        C("id_deputado", "inteiro", "chave", "orgaosDeputados.uriDeputado", "Identificador oficial do deputado."),
        C("cargo", "texto", "chave", "orgaosDeputados.cargo", "Titular, Suplente, Presidente, Relator..."),
        C("inicio", "data", "chave", "orgaosDeputados.dataInicio", "Dia da entrada. Liga a saída à sua entrada."),
        C("evento", "texto", "chave", "derivado", "entrada ou saida."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("sigla_orgao", "texto", "entrada", "orgaosDeputados.siglaOrgao", "Sigla do órgão."),
        C("partido_na_captura", "texto", "auditoria", "orgaosDeputados.siglaPartido", "Partido do deputado na captura, e não o da época. O da época sai de eventos_de_mandato."),
        C("linhas_na_fonte", "inteiro", "auditoria", "contagem", "Quantas linhas da fonte têm a mesma chave de entrada."),
        C("datas_invertidas", "booleano", "auditoria", "derivado", "Verdadeiro quando a fonte traz fim anterior ao início. Entrada e saída ficam públicas no mesmo instante."),
    ),
)

FRENTES = Tabela(
    nome="frentes",
    grao="Uma frente parlamentar registrada a partir da legislatura 56. Frente que só existe na fonte por causa de legislatura nova, da 58ª em diante, não é pública antes do início dela.",
    chave=("id_frente",),
    publico_em="Fim do dia de criação da frente.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_frente", "inteiro", "chave", "frentes.id", "Identificador oficial da frente."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("titulo", "texto", "entrada", "frentes.titulo", "Nome da frente."),
        C("criada_em", "data", "entrada", "frentes.dataCriacao", "Dia do registro da frente."),
        C("legislatura", "inteiro", "entrada", "frentes.idLegislatura", "Legislatura em que foi registrada."),
        C("id_coordenador_na_captura", "inteiro", "auditoria", "frentes.coordenador_id", "Coordenador na captura. Muda ao longo da legislatura."),
        C("historico", "texto", "auditoria", "frentes.situacao", "Diário de andamentos em texto livre, com fatos posteriores à criação."),
        C("ultimo_andamento_em", "data", "auditoria", "regra sobre historico", "Maior data escrita no diário."),
    ),
)

MEMBROS_DE_FRENTE = Tabela(
    nome="membros_de_frente",
    grao="Um deputado na lista de integrantes de uma frente da tabela frentes.",
    chave=("id_frente", "id_deputado"),
    publico_em="Fim do maior destes dias: criação da frente, último andamento do diário da frente, primeiro exercício do deputado na legislatura. A fonte não data adesão nem saída, e a lista é a da captura.",
    lado_do_lacre="publico_em",
    colunas=(
        C("id_frente", "inteiro", "chave", "frentesDeputados.id", "Identificador oficial da frente."),
        C("id_deputado", "inteiro", "chave", "frentesDeputados.deputado_.id", "Identificador oficial do deputado."),
        C("publico_em", "data e hora", "chave", "derivado", "Ver a regra da tabela."),
        C("titulo_na_captura", "texto", "auditoria", "frentesDeputados.deputado_.titulo", "Membro ou Coordenador, na captura."),
        C("frente_criada_em", "data", "auditoria", "frentes.dataCriacao", "Dia do registro da frente: a data mais cedo possível para a adesão."),
        C("motivo_da_data", "texto", "auditoria", "derivado", "criação da frente, andamento da frente ou primeiro exercício."),
    ),
)

TABELAS: tuple[Tabela, ...] = (PROPOSICOES, AUTORES, TEMAS, ORGAOS, MEMBROS_DE_ORGAO, FRENTES, MEMBROS_DE_FRENTE)

# --------------------------------------------------------------------------
# Datas
# --------------------------------------------------------------------------

_ULTIMO_SEGUNDO = pd.Timedelta(hours=23, minutes=59, seconds=59)
INICIO_DO_UNIVERSO = pd.Timestamp(f"{fontes.ANO_INICIAL}-01-01")
JANELA_DE_VIZINHOS = 51
ATRASO_TOLERADO = pd.Timedelta(days=1)


def fim_do_dia(serie: pd.Series) -> pd.Series:
    """Último segundo do dia: a convenção para data sem hora."""
    return (serie.dt.normalize() + _ULTIMO_SEGUNDO).astype("datetime64[s]")


def data_da_captura(pasta_bruta: Path) -> pd.Timestamp:
    """Fim do dia da captura, lido do nome da pasta (AAAA-MM-DD)."""
    nome = Path(pasta_bruta).name
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", nome):
        raise ValueError(f"a pasta bruta precisa ter a data da captura no nome (AAAA-MM-DD): {nome}")
    return pd.Timestamp(nome) + _ULTIMO_SEGUNDO


def cadastro_estimado(ids: pd.Series, apresentadas: pd.Series) -> pd.Series:
    """Estima quando cada proposição foi cadastrada, pela data das vizinhas de id.

    A Câmara numera os ids em sequência. Se as proposições de id próximo são de
    março e esta declara novembro do ano anterior, ela foi cadastrada em março.
    Com menos de meia janela de vizinhas não há estimativa.
    """
    ordem = pd.DataFrame({"id": ids.astype("int64"), "quando": apresentadas.astype("datetime64[s]")}).sort_values("id", kind="stable")
    meio = ordem["quando"].astype("int64").rolling(JANELA_DE_VIZINHOS, center=True, min_periods=JANELA_DE_VIZINHOS // 2 + 1).median()
    estimado = pd.Series(pd.to_datetime(meio.round(), unit="s"), index=ordem.index).astype("datetime64[s]")
    return estimado.reindex(ids.index)


_DATA_NO_TEXTO = re.compile(r"(?<!\d)(\d{1,2})[/.](\d{1,2})[/.](\d{4}|\d{2})(?!\d)")


def ultima_data_no_texto(texto: object, limite: pd.Timestamp) -> pd.Timestamp:
    """Maior data (dia/mês/ano) escrita em um texto, ignorando datas impossíveis ou posteriores a `limite`."""
    if not isinstance(texto, str):
        return pd.NaT
    datas = []
    for dia, mes, ano in _DATA_NO_TEXTO.findall(texto):
        data = pd.to_datetime(f"{int(ano) + 2000 if len(ano) == 2 else ano}-{int(mes):02d}-{int(dia):02d}", errors="coerce", format="%Y-%m-%d")
        if pd.notna(data) and data <= limite:
            datas.append(data)
    return max(datas) if datas else pd.NaT


_NOVA_EMENTA = re.compile(r"nova\s+ementa", re.IGNORECASE)


def ementa_inicial(ementa: object) -> object:
    """Texto anterior ao marcador 'NOVA EMENTA'.

    Quando nada vem depois do marcador, ele só avisa que o texto inteiro já é o
    novo; a ementa original se perdeu e o valor fica vazio.
    """
    if not isinstance(ementa, str):
        return pd.NA
    achado = _NOVA_EMENTA.search(ementa)
    if not achado:
        return ementa.strip() or pd.NA
    if not re.search(r"\w", ementa[achado.end():]):
        return pd.NA
    return ementa[: achado.start()].strip(" \r\n\t_([-") or pd.NA


# --------------------------------------------------------------------------
# Leitura
# --------------------------------------------------------------------------


def _id_da_uri(serie: pd.Series) -> pd.Series:
    return canonico._inteiro(serie.astype("string").str.rsplit("/", n=1).str[-1])


def _ler_por_ano(pasta: Path, conjunto: str, colunas: list[str], anos) -> pd.DataFrame:
    partes = []
    for ano in anos:
        caminho = pasta / f"{conjunto}-{ano}.csv"
        if caminho.exists():
            partes.append(canonico.ler_csv(caminho, colunas).assign(ano_do_arquivo=ano))
    if not partes:
        raise FileNotFoundError(f"nenhum arquivo {conjunto}-AAAA.csv em {pasta}")
    return pd.concat(partes, ignore_index=True)


def _primeiro_encerramento(pasta: Path, base: dict[str, pd.DataFrame], *, incluir_prova: bool, incluir_posterior: bool) -> pd.Series:
    """Proposições ligadas a votação nominal do Plenário, com o encerramento da primeira votação que as cita."""
    encerrada = base["resultados"].set_index("id_votacao")["publico_em"]
    objetos = canonico.ler_anual(pasta, "votacoesObjetos", ["idVotacao", "proposicao_id"], incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    ligacoes = pd.concat(
        [
            base["votacoes"][["id_votacao", "id_proposicao"]],
            base["registros_previos"][["id_votacao", "id_proposicao"]],
            pd.DataFrame({"id_votacao": objetos["idVotacao"], "id_proposicao": canonico._inteiro(objetos["proposicao_id"])}),
        ],
        ignore_index=True,
    )
    ligacoes["encerrada"] = ligacoes["id_votacao"].map(encerrada)
    return ligacoes.dropna().groupby("id_proposicao")["encerrada"].min()


# --------------------------------------------------------------------------
# Proposições, autores e temas
# --------------------------------------------------------------------------

_COLUNAS_DE_PROPOSICAO = ["id", "siglaTipo", "numero", "ano", "descricaoTipo", "ementa", "keywords", "dataApresentacao", "uriPropPrincipal", "urlInteiroTeor", "ultimoStatus_dataHora", "ultimoStatus_regime", "ultimoStatus_descricaoSituacao", "ultimoStatus_despacho"]


def construir_proposicoes(bruto: pd.DataFrame, primeiro_encerramento: pd.Series) -> pd.DataFrame:
    p = bruto.copy()
    p["id_proposicao"] = canonico._inteiro(p["id"])
    p["apresentada_em"] = canonico._instante(p["dataApresentacao"])
    if p["apresentada_em"].isna().any():
        raise ValueError(f"proposições sem data de apresentação: {int(p['apresentada_em'].isna().sum())}")
    p["cadastro"] = cadastro_estimado(p["id_proposicao"], p["apresentada_em"])
    p["encerramento"] = p["id_proposicao"].map(primeiro_encerramento).astype("datetime64[s]")

    p["recente"] = p["apresentada_em"] >= INICIO_DO_UNIVERSO
    p["renumerada"] = ~p["recente"] & (p["ano_do_arquivo"] >= fontes.ANO_INICIAL)
    p = p[p["recente"] | p["renumerada"] | p["encerramento"].notna()].copy()

    # 00:00 e 00:01 são marcadores de "sem hora" na fonte. Redação final (RDF) é escrita
    # depois da deliberação e a hora que declara não é confiável: vale sempre o fim do dia.
    sem_hora = ((p["apresentada_em"] - p["apresentada_em"].dt.normalize()) < pd.Timedelta(minutes=2)) | (p["siglaTipo"] == "RDF")
    declarada = p["apresentada_em"].where(~sem_hora, fim_do_dia(p["apresentada_em"]))
    atraso = p["cadastro"] - p["apresentada_em"]
    com_cadastro = pd.concat([declarada, p["cadastro"]], axis=1).max(axis=1)
    publico = declarada.where(~(atraso > ATRASO_TOLERADO), com_cadastro)
    # Proposição antiga: a linha existe porque houve votação ou renumeração, e só fica pública com o fato.
    fim_do_ano = (pd.to_datetime(p["ano_do_arquivo"].astype(str) + "-12-31") + _ULTIMO_SEGUNDO).where(p["renumerada"])
    fato = pd.concat([p["encerramento"], fim_do_ano], axis=1).min(axis=1)
    p["publico_em"] = publico.where(p["recente"], pd.concat([publico, fato], axis=1).max(axis=1)).astype("datetime64[s]")
    p["atraso_estimado_dias"] = (atraso.dt.total_seconds() / 86400).round(2)

    p["universo"] = "completo"
    p.loc[p["renumerada"], "universo"] = "renumerada"
    p.loc[~p["recente"] & ~p["renumerada"], "universo"] = "referenciada"

    return pd.DataFrame(
        {
            "id_proposicao": p["id_proposicao"],
            "publico_em": p["publico_em"],
            "universo": p["universo"],
            "tipo": p["siglaTipo"],
            "apresentada_em": p["apresentada_em"],
            "ementa_inicial": p["ementa"].map(ementa_inicial),
            "ementa": p["ementa"],
            "numero": canonico._inteiro(p["numero"]),
            "ano": canonico._inteiro(p["ano"]),
            "palavras_chave": p["keywords"],
            "id_principal": _id_da_uri(p["uriPropPrincipal"]),
            "situacao_na_captura": p["ultimoStatus_descricaoSituacao"],
            "regime_na_captura": p["ultimoStatus_regime"],
            "ultimo_andamento_em": canonico._instante(p["ultimoStatus_dataHora"]),
            "ultimo_despacho": p["ultimoStatus_despacho"],
            "url_inteiro_teor": p["urlInteiroTeor"],
            "atraso_estimado_dias": p["atraso_estimado_dias"],
        }
    )


_PEDIDO_DE_COAUTORIA = r"co-?autor|subscri|subscrev|inclus[ãa]o d[aeo].{0,20}assinatura"


def pedidos_de_coautoria(bruto: pd.DataFrame) -> pd.Series:
    """Por proposição, o último andamento do último pedido de inclusão ou retirada de assinatura."""
    pedido = bruto["descricaoTipo"].str.contains("Assinatura em Proposição", case=False, na=False) | bruto["ementa"].str.contains(_PEDIDO_DE_COAUTORIA, case=False, na=False)
    r = bruto[(bruto["siglaTipo"] == "REQ") & pedido & bruto["uriPropPrincipal"].notna()]
    quando = pd.concat([canonico._instante(r["dataApresentacao"]), canonico._instante(r["ultimoStatus_dataHora"])], axis=1).max(axis=1)
    return fim_do_dia(quando).groupby(_id_da_uri(r["uriPropPrincipal"])).max()


def construir_autores(bruto: pd.DataFrame, proposicoes: pd.DataFrame, pedidos: pd.Series, primeiro_exercicio: pd.Series) -> pd.DataFrame:
    a = bruto.assign(id_proposicao=canonico._inteiro(bruto["idProposicao"]))
    a = a.merge(proposicoes[["id_proposicao", "publico_em", "apresentada_em"]], on="id_proposicao")
    a["ordem"] = canonico._inteiro(a["ordemAssinatura"])
    a["id_deputado"] = canonico._inteiro(a["idDeputadoAutor"])
    primeiro = (a["ordem"] == 1).astype(bool)
    a["motivo"] = "proposição"

    if len(pedidos):
        pedido = pd.to_datetime(a["id_proposicao"].map(pedidos), errors="coerce").astype("datetime64[s]").where(~primeiro)
    else:  # nenhuma proposição da base tem pedido de coautoria
        pedido = pd.Series(pd.NaT, index=a.index, dtype="datetime64[s]")
    adiar = pedido > a["publico_em"]
    a.loc[adiar, "motivo"] = "pedido de coautoria"
    a["publico_em"] = a["publico_em"].where(~adiar, pedido)

    # O histórico de exercício só cobre as legislaturas da base; antes delas a comparação não faz sentido.
    posse = fim_do_dia(pd.to_datetime(a["id_deputado"].map(primeiro_exercicio), errors="coerce").astype("datetime64[s]"))
    adiar = (a["apresentada_em"] >= pd.Timestamp(f"{fontes.ANO_INICIAL}-02-01")) & (posse.dt.normalize() > a["publico_em"].dt.normalize())
    a.loc[adiar, "motivo"] = "primeiro exercício"
    a["publico_em"] = a["publico_em"].where(~adiar, posse).astype("datetime64[s]")

    return pd.DataFrame(
        {
            "id_proposicao": a["id_proposicao"],
            "ordem_assinatura": a["ordem"],
            "publico_em": a["publico_em"],
            "id_deputado": a["id_deputado"],
            "primeiro_signatario": primeiro,
            "proponente": a["proponente"] == "1",
            "tipo_autor": a["tipoAutor"],
            "nome_autor": a["nomeAutor"],
            "partido_bruto": a["siglaPartidoAutor"],
            "partido": a["siglaPartidoAutor"].map(canonico.sigla_de_partido),
            "uf": a["siglaUFAutor"],
            "motivo_da_data": a["motivo"],
        }
    )


def construir_temas(bruto: pd.DataFrame, proposicoes: pd.DataFrame, captura: pd.Timestamp) -> pd.DataFrame:
    t = bruto.assign(id_proposicao=_id_da_uri(bruto["uriProposicao"]), cod_tema=canonico._inteiro(bruto["codTema"]), relevancia=canonico._inteiro(bruto["relevancia"]))
    t = t.merge(proposicoes[["id_proposicao", "publico_em"]].rename(columns={"publico_em": "proposicao_publica_em"}), on="id_proposicao")
    t = t.sort_values(["id_proposicao", "cod_tema", "relevancia"], ascending=[True, True, False]).drop_duplicates(["id_proposicao", "cod_tema"])
    t["publico_em"] = pd.Series(captura, index=t.index, dtype="datetime64[s]")
    return t[TEMAS.nomes()]


# --------------------------------------------------------------------------
# Órgãos e membros
# --------------------------------------------------------------------------


def construir_membros_de_orgao(bruto: pd.DataFrame) -> pd.DataFrame:
    m = pd.DataFrame(
        {
            "id_orgao": _id_da_uri(bruto["uriOrgao"]),
            "id_deputado": _id_da_uri(bruto["uriDeputado"]),
            "cargo": bruto["cargo"],
            "inicio": canonico._instante(bruto["dataInicio"]),
            "fim": canonico._instante(bruto["dataFim"]),
            "sigla_orgao": bruto["siglaOrgao"],
            "partido_na_captura": bruto["siglaPartido"].map(canonico.sigla_de_partido),
            "legislatura": bruto["legislatura"],
        }
    )
    # Cada legislatura nova é tratada à parte: o arquivo dela não muda a contagem nem o fim de uma entrada que já existia.
    m["nova"] = m["legislatura"].where(m["legislatura"].map(fontes.legislatura_nova), 0)
    chave = ["id_orgao", "id_deputado", "cargo", "inicio", "nova"]
    m["linhas_na_fonte"] = m.groupby(chave)["cargo"].transform("size").astype("Int64")
    # A mesma entrada repetida: fica a que termina mais tarde; em aberto conta como a mais tardia.
    m = m.assign(aberta=m["fim"].isna()).sort_values([*chave, "aberta", "fim", "partido_na_captura"]).drop_duplicates(chave, keep="last")
    m["datas_invertidas"] = m["fim"] < m["inicio"]
    entrada = m.assign(evento="entrada", publico_em=fim_do_dia(_nao_antes_da_legislatura(m["inicio"], m["legislatura"])))
    saida = m[m["fim"].notna()].assign(evento="saida")
    saida["publico_em"] = fim_do_dia(_nao_antes_da_legislatura(saida[["inicio", "fim"]].max(axis=1), saida["legislatura"]))
    # O mesmo evento em dois arquivos: fica o da legislatura mais antiga.
    eventos = pd.concat([entrada, saida], ignore_index=True).sort_values("nova", kind="stable")
    return eventos.drop_duplicates(list(MEMBROS_DE_ORGAO.chave))[MEMBROS_DE_ORGAO.nomes()]


def membros_em(eventos: pd.DataFrame) -> pd.DataFrame:
    """Quem ocupa cada cargo, dados os eventos já públicos (a tabela que a visão entrega)."""
    chave = ["id_orgao", "id_deputado", "cargo", "inicio"]
    sairam = eventos.loc[eventos["evento"] == "saida", chave].assign(saiu=True)
    dentro = eventos[eventos["evento"] == "entrada"].merge(sairam, on=chave, how="left")
    return dentro[dentro["saiu"].isna()].drop(columns=["saiu", "evento"]).reset_index(drop=True)


def construir_orgaos(cadastro: pd.DataFrame, bruto_de_membros: pd.DataFrame, captura: pd.Timestamp) -> pd.DataFrame:
    do_cadastro = pd.DataFrame(
        {
            "id_orgao": _id_da_uri(cadastro["uri"]),
            "sigla": cadastro["sigla"],
            "nome": cadastro["nome"],
            "tipo": cadastro["tipoOrgao"],
            "casa": cadastro["casa"],
            "criado_em": canonico._instante(cadastro["dataInicio"]),
            "instalado_em": canonico._instante(cadastro["dataInstalacao"]),
            "extinto_em": canonico._instante(cadastro["dataFim"]),
            "situacao_na_captura": cadastro["descricaoSituacao"],
            "no_cadastro": True,
        }
    )
    dos_membros = pd.DataFrame({"id_orgao": _id_da_uri(bruto_de_membros["uriOrgao"]), "sigla": bruto_de_membros["siglaOrgao"], "nome": bruto_de_membros["nomeOrgao"], "inicio": _nao_antes_da_legislatura(canonico._instante(bruto_de_membros["dataInicio"]), bruto_de_membros["legislatura"])})
    primeiro_membro = dos_membros.groupby("id_orgao")["inicio"].min()
    so_nos_membros = dos_membros[~dos_membros["id_orgao"].isin(do_cadastro["id_orgao"])].drop_duplicates("id_orgao")
    so_nos_membros = so_nos_membros.drop(columns="inicio").assign(no_cadastro=False).reindex(columns=do_cadastro.columns)
    o = pd.concat([do_cadastro, so_nos_membros.astype(do_cadastro.dtypes.to_dict())], ignore_index=True)

    sinal = pd.concat([o["instalado_em"], o["id_orgao"].map(primeiro_membro).astype("datetime64[s]")], axis=1).min(axis=1)
    quando = o["criado_em"].fillna(sinal)
    o["origem_da_data"] = "criação"
    o.loc[o["criado_em"].isna(), "origem_da_data"] = "primeiro sinal"
    o.loc[quando.isna(), "origem_da_data"] = "captura"
    o["publico_em"] = fim_do_dia(quando.fillna(captura))
    return o[ORGAOS.nomes()]


# --------------------------------------------------------------------------
# Frentes e membros
# --------------------------------------------------------------------------


def construir_frentes(bruto: pd.DataFrame, captura: pd.Timestamp, legislaturas: list[int]) -> pd.DataFrame:
    legislatura = canonico._inteiro(bruto["idLegislatura"])
    f = bruto[legislatura.isin(legislaturas)]
    criada = canonico._instante(f["dataCriacao"])
    return pd.DataFrame(
        {
            "id_frente": canonico._inteiro(f["id"]),
            "publico_em": fim_do_dia(_nao_antes_da_legislatura(criada, legislatura.loc[f.index])),
            "titulo": f["titulo"],
            "criada_em": criada,
            "legislatura": canonico._inteiro(f["idLegislatura"]),
            "id_coordenador_na_captura": canonico._inteiro(f["coordenador_id"]),
            "historico": f["situacao"],
            "ultimo_andamento_em": pd.Series([ultima_data_no_texto(t, captura) for t in f["situacao"]], index=f.index, dtype="datetime64[s]"),
        }
    ).reset_index(drop=True)


def construir_membros_de_frente(bruto: pd.DataFrame, frentes: pd.DataFrame, exercicio_na_legislatura: pd.DataFrame) -> pd.DataFrame:
    m = pd.DataFrame({"id_frente": canonico._inteiro(bruto["id"]), "id_deputado": canonico._inteiro(bruto["deputado_.id"]), "titulo_na_captura": bruto["deputado_.titulo"]})
    m = m[m["id_deputado"].notna()].merge(frentes[["id_frente", "publico_em", "criada_em", "ultimo_andamento_em", "legislatura"]], on="id_frente")
    m = m.merge(exercicio_na_legislatura, on=["id_deputado", "legislatura"], how="left")
    # "Coordenador" vem antes de "Membro" na ordem alfabética: no par repetido fica o coordenador.
    m = m.sort_values(["id_frente", "id_deputado", "titulo_na_captura"]).drop_duplicates(["id_frente", "id_deputado"])
    datas = pd.DataFrame({"criação da frente": m["criada_em"], "andamento da frente": m["ultimo_andamento_em"], "primeiro exercício": m["primeiro_exercicio"].dt.normalize()})
    maior = datas.max(axis=1)
    m["motivo_da_data"] = "criação da frente"
    for motivo in ("primeiro exercício", "andamento da frente"):
        m.loc[(datas[motivo] == maior) & (maior > datas["criação da frente"]), "motivo_da_data"] = motivo
    m["publico_em"] = pd.concat([fim_do_dia(maior), m["publico_em"]], axis=1).max(axis=1)  # nunca antes da própria frente
    return m.rename(columns={"criada_em": "frente_criada_em"})[MEMBROS_DE_FRENTE.nomes()]


# --------------------------------------------------------------------------
# Tudo junto
# --------------------------------------------------------------------------


def construir(pasta_bruta: Path, base: dict[str, pd.DataFrame], *, incluir_prova: bool = False, incluir_posterior: bool = False) -> dict[str, pd.DataFrame]:
    """Monta as tabelas legislativas.

    `base` é a saída de `canonico.construir` com os mesmos parâmetros (usa
    `votacoes`, `resultados` e `registros_previos`). Por padrão nenhum arquivo
    anual de 2027 em diante é aberto e a saída só traz o desenvolvimento;
    `incluir_prova` é de uso exclusivo de `lab.lacre`. A pasta bruta precisa ter
    a data da captura no nome, e `fontes.definir_captura` tem de estar nela.
    """
    pasta = Path(pasta_bruta)
    captura = data_da_captura(pasta)
    fontes.conferir_captura(pasta.name)

    encerramento = _primeiro_encerramento(pasta, base, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    bruto = _ler_por_ano(pasta, "proposicoes", _COLUNAS_DE_PROPOSICAO, anos_de_proposicao(incluir_prova, incluir_posterior=incluir_posterior))
    proposicoes = construir_proposicoes(bruto, encerramento)
    ausentes = set(encerramento.index) - set(proposicoes["id_proposicao"])
    if ausentes:
        warnings.warn(f"{len(ausentes)} proposição(ões) ligada(s) a votação não estão nos arquivos lidos", stacklevel=2)
    pedidos = pedidos_de_coautoria(bruto)
    anos_com_linha = sorted(bruto.loc[proposicoes.index, "ano_do_arquivo"].unique())
    del bruto

    # Um primeiro exercício em 2025 prova que a assinatura em projeto de 2019 é tardia.
    # O de 2027 em diante só conta para quem pede esse lado: a posse de quem já assinava
    # em 2024 não pode tirar a assinatura do desenvolvimento.
    mandato = canonico.construir_eventos_de_mandato(pasta / "deputados-historico.jsonl", incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    mandato = mandato[mandato["situacao"].fillna("") == "Exercício"]
    primeiro_exercicio = mandato.groupby("id_deputado")["quando"].min()
    na_legislatura = mandato.groupby(["id_deputado", "legislatura"], as_index=False)["quando"].min().rename(columns={"quando": "primeiro_exercicio"})
    na_legislatura["id_deputado"] = na_legislatura["id_deputado"].astype("Int64")

    autores = _ler_por_ano(pasta, "proposicoesAutores", ["idProposicao", "idDeputadoAutor", "tipoAutor", "nomeAutor", "siglaPartidoAutor", "siglaUFAutor", "ordemAssinatura", "proponente"], anos_com_linha)
    temas = _ler_por_ano(pasta, "proposicoesTemas", ["uriProposicao", "codTema", "tema", "relevancia"], anos_com_linha)
    bruto_de_membros = _membros_de_orgao_brutos(pasta, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    frentes = construir_frentes(canonico.ler_csv(pasta / "frentes.csv"), captura, canonico.legislaturas_de_leitura(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior))

    tabelas = {
        "proposicoes": proposicoes,
        "autores_de_proposicao": construir_autores(autores, proposicoes, pedidos, primeiro_exercicio),
        "temas_de_proposicao": construir_temas(temas, proposicoes, captura),
        "orgaos": construir_orgaos(canonico.ler_csv(pasta / "orgaos.csv"), bruto_de_membros, captura),
        "membros_de_orgao": construir_membros_de_orgao(bruto_de_membros),
        "frentes": frentes,
        "membros_de_frente": construir_membros_de_frente(canonico.ler_csv(pasta / "frentesDeputados.csv", ["id", "deputado_.id", "deputado_.titulo"]), frentes, na_legislatura),
    }

    lados = canonico.lados_incluidos(incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    saida = {}
    for contrato in TABELAS:
        tabela = tabelas[contrato.nome][contrato.nomes()].copy()
        if tabela["publico_em"].isna().any():
            raise ValueError(f"{contrato.nome}: há linha sem publico_em")
        tabela = tabela[canonico.lado_de(tabela[contrato.lado_do_lacre]).isin(lados)].copy()
        for coluna in contrato.colunas:
            if coluna.tipo == "texto":
                tabela[coluna.nome] = tabela[coluna.nome].astype("string")
        saida[contrato.nome] = tabela.sort_values(["publico_em", *contrato.chave], kind="stable").reset_index(drop=True)
    return saida
