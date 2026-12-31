"""Qual objeto foi votado em cada votação nominal do Plenário (lacuna 1).

Uma votação decide sobre um objeto: texto-base, substitutivo, emenda,
destaque, requerimento, redação final, parecer, recurso. A base só sabia a
proposição afetada. Este módulo acrescenta três tabelas:

- `objetos_possiveis`  o que a fonte lista como objeto possível de cada
                       votação, com o instante em que cada um passou a existir;
- `objeto_previo`      a melhor identificação do objeto usando SÓ o que era
                       público antes de a votação abrir. Pode virar variável;
- `objeto_auditado`    a melhor identificação usando também o texto oficial do
                       resultado. É campo de resultado: serve para medir a
                       tabela anterior e para curadoria, nunca como entrada.

Datas. Nas três tabelas `publico_em` é o encerramento da votação: só então a
ligação entre o objeto e a votação vira histórico público. Para a votação que
se prevê valem `objetos_possiveis.conhecido_em` e `objeto_previo.evidencia_em`:
a linha é entrada legítima quando essa data é anterior ao corte.

Regras de leitura dos arquivos brutos, por causa de vazamento:

- de `votacoesObjetos` nunca se lê a coluna `descricao` (é o texto do resultado);
- de `proposicoes` nunca se leem as colunas `ultimoStatus_*` (situação atual,
  posterior a tudo) nem a ementa.

A identificação é toda por regra determinística. Nenhuma votação é rotulada
por modelo de linguagem nem à mão. Método, medidas e limites estão em
`docs/notas/lacuna-1-objetos.md`; `python -m lab.objetos` reproduz os números.

Vocabulário de `classe_do_objeto` (fechado):

    texto_principal              projeto, MPV ou PEC no texto original
    substitutivo                 substitutivo, subemenda substitutiva global, PLV,
                                 emenda aglutinativa global
    emenda                       emenda ou grupo de emendas votado diretamente
    destaque_de_emenda           emenda (ou parte dela) votada por destaque (art. 161, II)
    destaque_de_texto            parte do texto votada em separado (art. 161, I e V)
    destaque_de_preferencia      preferência entre textos (art. 161, IV)
    destaque_nao_especificado    é destaque; a espécie não foi determinada
    requerimento_de_urgencia     requerimento de urgência
    requerimento_procedimental   retirada de pauta, adiamento, encerramento de
                                 discussão, interstício, votação parcelada,
                                 admissibilidade de destaques simples...
    requerimento_nao_especificado é requerimento; a espécie não foi determinada
    redacao_final                redação final
    parecer                      parecer (pressupostos de MPV, admissibilidade, CCJ)
    recurso                      recurso
    outro                        identificado, mas fora das classes acima
    nao_identificado             nada permitiu identificar
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd

from . import canonico, contratos

C = contratos.Coluna

# --------------------------------------------------------------------------
# Vocabulário
# --------------------------------------------------------------------------

GRUPO_DA_CLASSE = {
    "texto_principal": "texto_base",
    "substitutivo": "texto_base",
    "emenda": "emenda",
    "destaque_de_emenda": "emenda",
    "destaque_de_texto": "destaque",
    "destaque_de_preferencia": "destaque",
    "destaque_nao_especificado": "destaque",
    "requerimento_de_urgencia": "requerimento",
    "requerimento_procedimental": "requerimento",
    "requerimento_nao_especificado": "requerimento",
    "redacao_final": "outro",
    "parecer": "outro",
    "recurso": "outro",
    "outro": "outro",
    "nao_identificado": "nao_identificado",
}
CLASSES = tuple(GRUPO_DA_CLASSE)
GRUPOS = ("texto_base", "emenda", "destaque", "requerimento", "outro", "nao_identificado")

# Classes que dizem "é deste grupo, mas não sei a espécie".
NAO_ESPECIFICADAS = ("destaque_nao_especificado", "requerimento_nao_especificado")

CONFIANCAS = ("alta", "media", "baixa", "nenhuma")

# Método de `objeto_previo` -> confiança. O critério é a natureza da evidência,
# e não o acerto medido; o acerto de cada método está em docs/notas/lacuna-1-objetos.md.
CONFIANCA_DO_METODO = {
    # a proposição afetada é o próprio requerimento e a espécie dele está no cadastro
    "proposicao_afetada": "alta",
    # o id da votação aponta para um requerimento: ela foi registrada na tramitação dele.
    # Só é usado com `usar_prefixo_do_id=True` (decisão pendente do coordenador)
    "proposicao_do_registro": "alta",
    # o registro de abertura nomeia o item e nenhuma outra votação nominal o usou antes
    "abertura_do_item": "alta",
    # o registro abre a fase de votação do texto e a votação começou em até 10 minutos
    "abertura_de_fase_recente": "media",
    # o registro de abertura diz "Continuação da votação"
    "abertura_continuacao": "media",
    # sem abertura, proposição nunca votada, nenhum requerimento de obstrução e um
    # requerimento de urgência apresentado nos 30 dias anteriores
    "sem_abertura_com_urgencia_recente": "media",
    # a proposição afetada é requerimento, mas a espécie não está no cadastro
    "proposicao_afetada_sem_especie": "baixa",
    # o registro abre a fase de votação do texto, mas a votação só começou depois de 10 minutos
    "abertura_de_fase_antiga": "baixa",
    # o mesmo, com o requerimento de urgência apresentado há mais de 30 dias
    "sem_abertura_com_urgencia_antiga": "baixa",
    # o registro de abertura já serviu a uma votação nominal anterior
    "abertura_ja_usada": "baixa",
    # nenhum registro de abertura lançado antes do primeiro voto
    "sem_abertura": "baixa",
    # sem abertura, no meio da votação de destaques e emendas da mesma proposição
    "sem_abertura_em_fase_de_votacao": "nenhuma",
    # há registro de abertura, mas a regra não o entende
    "abertura_nao_lida": "nenhuma",
}

ESPERA_RECENTE = pd.Timedelta(minutes=10)
URGENCIA_RECENTE = pd.Timedelta(days=30)

# Sigla do objeto na fonte, por espécie de emenda citada no texto.
_SIGLAS_DE_EMENDA = {
    "plenario": ("EMP",),
    "comissao": ("EMC",),
    "senado": ("EMS",),
    "aglutinativa": ("EMA",),
    "redacao": ("ERD",),
    "": ("EMP", "EMC", "EMS", "EMA", "ERD"),
}
_SIGLAS_DE_OBSTRUCAO = ("RPD", "RPDR")
_SIGLAS_DE_SUBSTITUTIVO = ("SBT", "SSP", "PLV")
_PARECER_COM_SUBSTITUTIVO = re.compile(r"substitutiv|projeto de lei de conversao|\bplv\b")

# --------------------------------------------------------------------------
# Leitura de texto
# --------------------------------------------------------------------------


class Leitura(NamedTuple):
    """O que uma frase oficial diz sobre o objeto."""

    classe: str = "nao_identificado"
    subtipo: str = ""
    generico: bool = False  # abre a fase de votação sem nomear o texto ("Votação em turno único.")
    continuacao: bool = False  # começa por "Continuação da votação"
    numero_emenda: int | None = None
    numero_destaque: int | None = None
    requerimento: tuple[int, int] | None = None  # (número, ano)


def normalizar(texto: object) -> str:
    """Minúsculas, sem acento, espaços simples. "nº" vira "no"; "n°" vira "n"."""
    if not isinstance(texto, str):
        return ""
    return re.sub(r"\s+", " ", canonico.sem_acento(texto).lower()).strip()


_SUBTIPOS_DE_REQUERIMENTO = (
    # pedido de votação nominal de outro requerimento: vem antes, porque cita a espécie do outro
    ("votacao_nominal", r"solicita (?:a )?votacao nominal|processo nominal|^votacao nominal d"),
    ("urgencia", r"urgencia"),
    ("admissibilidade_de_destaques", r"admissibilidade d[eoa]s? destaques?"),
    ("retirada_de_pauta", r"retirada d[ea] pauta|retirada da ordem do dia|retirada de materia"),
    ("adiamento_da_discussao", r"adiamento d[ea] discussao"),
    ("adiamento_da_votacao", r"adiamento d[ea] votacao"),
    ("encerramento_da_discussao", r"encerramento d[ea] discussao"),
    ("quebra_de_intersticio", r"intersticio"),
    ("votacao_parcelada", r"parcelad|artigo por artigo|por partes|por titulos|por capitulos|por grupos? de artigos"),
    ("preferencia", r"preferenc"),
    ("ordem_da_pauta", r"inversao d[ea] pauta|apreciada na seguinte ordem|inclusao .{0,40}ordem do dia|inclusao na pauta"),
)

_DESTAQUE = re.compile(r"\bdtqs?\b|\bdestaques?\b|\bdestques?\b|\bdetaques?\b|\bdvs\b")
_RESSALVA = re.compile(r",? ?ressalvad[oa]s?(?: [oa]s?)? (?:destaques?|destques?|dtqs?)(?: simples)?")
_NUMERO_DE_DESTAQUE = re.compile(r"\b(?:dtq|destaque)\W{0,2}(?:n[oa.]?\W{0,2})?0*(\d{1,3})\b")
_PALAVRAS_DE_EMENDA = r"de|do|da|plenario|plenaio|comissao|redacao|senado|federal|aglutinativa|supressiva|modificativa|aditiva|substitutiva|global|relator|numero|n[oa.]?s?"
_NUMERO_DE_EMENDA = re.compile(rf"\bemenda((?: (?:{_PALAVRAS_DE_EMENDA}))*)\W{{0,3}}0*(\d{{1,4}})\b")
_NUMERO_DE_REQUERIMENTO = re.compile(r"\b(?:requerimento|req)\W{0,2}(?:n[oa.]?\W{0,2})?(\d{1,2}\.?\d{0,3})\s*(?:/|,? de )\s*(\d{2,4})\b")
_NAO_E_EMENDA = re.compile(r"propostas? de emenda a constituicao|emendas? constituciona(?:l|is)|emenda a constituicao")
_DISPOSITIVO = re.compile(r"\b(?:arts?|artigos?|incisos?|paragrafos?|expressao|expressoes|alineas?|capitulo|itens|item|dispositivos?|caput|secao|anexo|termo|texto|trecho|titulo|palavra)\b|§")
_INICIO = r"^(?:continuacao da )?(?:votacao(?: secreta)?[ ,]*)?(?:(?:em globo|em turno unico|em primeiro turno|em segundo turno|quanto ao merito|preliminar)[ ,]*)*"
_SUBSTITUTIVO = re.compile(r"sub\w*menda substitutiva|emendas? aglutinativa(?: substitutiva)?(?: de plenario)? global|emendas? aglutinativa substitutiva|substitutivo|na forma d[oa] (?:projeto de lei de conversao|plv|emenda aglutinativa)")
_COMECA_POR_EMENDA = re.compile(_INICIO + r"(?:d?[ao]s? |de parte d[ao] )?(?:sub)?emendas?\b")
_COMECA_POR_EMA = re.compile(_INICIO + r"(?:d?[ao] )?ema \d+")
_COMECA_POR_SUBSTITUTIVO = re.compile(_INICIO + r"(?:d?[ao]s? )?(?:sub\w*menda substitutiva|emendas? aglutinativa(?: substitutiva)?(?: de plenario)? global|emendas? aglutinativa substitutiva)")
_EMENDA_QUE_SUBSTITUI_TUDO = re.compile(r"emendas? aglutinativa(?: substitutiva)?(?: de plenario)? global|emendas? aglutinativa substitutiva")
_COMECA_POR_PARECER = re.compile(_INICIO + r"(?:d?[oa]s? )?parecer(?:es)?\b")
_COMECA_POR_RECURSO = re.compile(_INICIO + r"(?:d?[oa]s? )?recursos?\b")
_PROJETO = re.compile(r"projeto de (?:lei|decreto|resolucao|complementar)|propostas? de emenda a constituicao|medida provisoria|minuta de proposicao|\b(?:pec|pl|plp|plv|mpv?|pdl|pdc|prc|msc)\b")
_SO_A_FASE = re.compile(r"^(?:continuacao da )?votacao(?: secreta)?[ ,]*(?:quanto ao merito[ ,]*)?(?:em (?:turno unico|primeiro turno|segundo turno))?\.?$")


def _subtipo_de_requerimento(frase: str) -> str:
    for nome, padrao in _SUBTIPOS_DE_REQUERIMENTO:
        if re.search(padrao, frase):
            return nome
    return ""


def _especie_de_emenda(frase: str) -> str:
    if re.search(r"emendas? aglutinativa|\bema\b", frase):
        return "aglutinativa"
    if re.search(r"emendas? d[eo] redacao", frase):
        return "redacao"
    if re.search(r"emendas?[^.;]{0,40} do senado|senado federal", frase):
        return "senado"
    if re.search(r"emendas? d[eo] plena", frase):
        return "plenario"
    if re.search(r"emendas? d[ea] comissao", frase):
        return "comissao"
    return ""


def _numero_de_emenda(frase: str) -> int | None:
    """Número da emenda, quando a frase cita exatamente uma."""
    numeros = {int(n) for _, n in _NUMERO_DE_EMENDA.findall(_NAO_E_EMENDA.sub(" ", frase))}
    return numeros.pop() if len(numeros) == 1 else None


def ler_frase(frase: str) -> Leitura:
    """Classifica uma frase já normalizada que nomeia o que se vota.

    A ordem das regras importa: a primeira que casa decide.
    """
    if not frase:
        return Leitura()
    continuacao = frase.startswith("continuacao")
    destaque = _NUMERO_DE_DESTAQUE.search(frase)
    numero_destaque = int(destaque.group(1)) if destaque else None
    sem_ressalva = _RESSALVA.sub("", frase)

    def achado(classe: str, subtipo: str = "", **mais) -> Leitura:
        return Leitura(classe=classe, subtipo=subtipo, continuacao=continuacao, **mais)

    if _COMECA_POR_RECURSO.match(frase):
        return achado("recurso")
    if re.search(r"admissibilidade d[eoa]s? destaques?", frase):
        return achado("requerimento_procedimental", "admissibilidade_de_destaques")
    if _DESTAQUE.search(sem_ressalva):
        if re.search(r"preferenc|161, ?iv\b", frase):
            return achado("destaque_de_preferencia", numero_destaque=numero_destaque)
        if re.search(r"161, ?ii\b", frase):
            classe = "destaque_de_emenda"
        elif re.search(r"161, ?(?:i|v)\b", frase):
            classe = "destaque_de_texto"
        else:
            # sem o inciso do art. 161: vale o que a frase nomeia primeiro
            corpo = _NAO_E_EMENDA.sub(" ", re.sub(r"^.{0,12}\bdtq\s*\d+", "", sem_ressalva))
            emenda, dispositivo = re.search(r"\bemendas?\b", corpo), _DISPOSITIVO.search(corpo)
            if emenda and (not dispositivo or emenda.start() < dispositivo.start()):
                classe = "destaque_de_emenda"
            elif dispositivo or re.search(r"votacao em separado|supress|suprimi", corpo):
                classe = "destaque_de_texto"
            else:
                classe = "destaque_nao_especificado"
        if classe == "destaque_de_emenda":
            return achado(classe, _especie_de_emenda(frase), numero_emenda=_numero_de_emenda(frase), numero_destaque=numero_destaque)
        return achado(classe, numero_destaque=numero_destaque)
    if re.search(r"\brequerimentos?\b|\breq\b|\bconsulta\b", frase):
        subtipo = _subtipo_de_requerimento(frase)
        numero = _NUMERO_DE_REQUERIMENTO.search(frase)
        requerimento = (int(numero.group(1).replace(".", "")), int(numero.group(2))) if numero else None
        if subtipo == "urgencia":
            return achado("requerimento_de_urgencia", requerimento=requerimento)
        return achado("requerimento_procedimental" if subtipo else "requerimento_nao_especificado", subtipo, requerimento=requerimento)
    if re.search(r"\bpreferenc", frase):
        return achado("destaque_de_preferencia")
    if re.search(r"votacao parcelada", frase):
        return achado("requerimento_procedimental", "votacao_parcelada")
    if re.search(r"\bquorum\b", frase):
        return achado("outro", "quorum")
    if re.search(r"redacao final", frase):
        return achado("redacao_final")
    if re.search(r"admissibilidade d[ae]s? emendas?", frase):
        return achado("outro", "admissibilidade_de_emendas")
    if _COMECA_POR_PARECER.match(frase) or re.match(r"^votacao preliminar", frase):
        return achado("parecer", "preliminar" if re.search(r"preliminar|pressupostos", frase) else ("admissibilidade" if "admissibilidade" in frase else ""))
    if _COMECA_POR_SUBSTITUTIVO.match(frase) or _EMENDA_QUE_SUBSTITUI_TUDO.search(frase):
        return achado("substitutivo")
    if _COMECA_POR_EMENDA.match(_NAO_E_EMENDA.sub("proposta", frase)) or _COMECA_POR_EMA.match(frase):
        return achado("emenda", _especie_de_emenda(frase), numero_emenda=_numero_de_emenda(frase))
    if _SUBSTITUTIVO.search(frase):
        return achado("substitutivo")
    if re.search(r"\b(?:sub)?emendas?\b", _NAO_E_EMENDA.sub(" ", frase)):
        return achado("emenda", _especie_de_emenda(frase), numero_emenda=_numero_de_emenda(frase))
    if re.search(r"\brecursos?\b", frase):
        return achado("recurso")
    if _PROJETO.search(frase):
        return achado("texto_principal")
    if _SO_A_FASE.match(frase):
        return achado("texto_principal", generico=True)
    if _DISPOSITIVO.search(frase):
        # parte do texto votada à parte, com o resto ressalvado, ainda é o texto-base
        return achado("texto_principal", "parcial") if re.search(r"ressalvad|com parecer", frase) else achado("destaque_de_texto")
    return Leitura(continuacao=continuacao)


def ler_abertura(texto: object) -> Leitura:
    """Lê o registro de abertura ("Votação do DTQ 3: PT: Emenda de Plenário nº 2 (art. 161, II)")."""
    return ler_frase(normalizar(texto))


_PLACAR = re.compile(r"\b(?:sim|nao)\s*[:;]?\s*\d+")
_DESFECHO = re.compile(r"\b(?:aprovad[oa]s?|rejeitad[oa]s?|aprovacao|rejeicao)\b")
_QUALIFICADOR = re.compile(r"^(?:(?:por unanimidade|em primeiro turno|em segundo turno|em apreciacao preliminar|em turno unico)[ ,]*)+")


def ler_descricao(texto: object) -> Leitura:
    """Lê o texto oficial do resultado ("Rejeitada a Emenda de Plenário nº 20. Sim: 115; não: 251").

    As palavras de desfecho saem antes da classificação. Mesmo assim o que
    esta função devolve é campo de resultado: a redação muda com o desfecho.
    """
    descricao = normalizar(texto)
    if not descricao:
        return Leitura()
    placar = _PLACAR.search(descricao)
    frase = descricao[: placar.start()] if placar else descricao
    if re.search(r"\b(?:mantid[oa]s?|suprimid[oa]s?)\b", frase):
        destaque = _NUMERO_DE_DESTAQUE.search(frase)
        numero_destaque = int(destaque.group(1)) if destaque else None
        if re.search(r"\bemendas?\b", frase):  # "Mantido o texto aprovado pela Câmara. Rejeitada a Emenda."
            return Leitura("emenda", "senado" if re.search(r"senado|camara", frase) else "", numero_destaque=numero_destaque)
        return Leitura("destaque_de_texto", numero_destaque=numero_destaque)
    frase = re.sub(r"\s+", " ", _DESFECHO.sub(" ", frase)).strip(" ,.;:")
    frase = _QUALIFICADOR.sub("", frase)
    frase = re.sub(r"^(?:o|a|os|as) ", "", frase)
    return ler_frase(frase)._replace(continuacao=False, generico=False)


def natureza_da_abertura(leitura: Leitura) -> str:
    """'fase' quando o registro abre a votação do texto; 'item' quando nomeia um item; '' se não foi lido.

    A diferença importa porque entre a abertura da fase e a votação do texto
    costumam ser votados requerimentos que não ganham registro próprio.
    """
    if leitura.classe == "nao_identificado":
        return ""
    return "fase" if leitura.classe in ("texto_principal", "substitutivo", "parecer") else "item"


def prefixo_do_id(id_votacao: pd.Series) -> pd.Series:
    """Proposição em cuja tramitação a votação foi registrada: a parte do id antes do hífen."""
    return pd.to_numeric(id_votacao.astype("string").str.split("-").str[0], errors="coerce").astype("Int64")


# Espécie do requerimento no cadastro de proposições -> (classe, subtipo).
def classe_da_especie(especie: object) -> tuple[str, str]:
    e = normalizar(especie)
    if not e:
        return ("requerimento_nao_especificado", "")
    if "urgencia" in e:
        return ("requerimento_de_urgencia", "")
    subtipo = _subtipo_de_requerimento(e)
    if subtipo:
        return ("requerimento_procedimental", subtipo)
    return ("requerimento_nao_especificado", "")


# --------------------------------------------------------------------------
# Leitura dos arquivos brutos
# --------------------------------------------------------------------------

# `descricao` fica de fora de propósito: é o texto do resultado da votação.
_COLUNAS_DE_OBJETOS = ["idVotacao", "proposicao_id", "proposicao_siglaTipo", "proposicao_numero", "proposicao_ano", "proposicao_titulo"]
# `ultimoStatus_*` fica de fora de propósito: é a situação atual da proposição.
_COLUNAS_DE_PROPOSICOES = ["id", "siglaTipo", "numero", "ano", "descricaoTipo", "dataApresentacao"]


def _conhecido_em(apresentacao: pd.Series, ano: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Instante a partir do qual a existência do documento era pública, e de onde ele veio.

    Convenção conservadora:
    - apresentação com hora: vale o instante;
    - apresentação só com o dia (hora 00:00:00): vale a 0h do dia seguinte;
    - sem apresentação, com o ano da proposição: vale a 0h de 1º de janeiro do ano seguinte;
    - sem nada: fica vazio, e quem usa decide (em `objetos_possiveis`, o encerramento da votação).
    """
    instante = canonico._instante(apresentacao)
    # 00:00 e 00:01 são marcadores de "sem hora" na fonte, não horários reais.
    so_o_dia = instante.notna() & ((instante - instante.dt.normalize()) < pd.Timedelta(minutes=2))
    conhecido = instante.where(~so_o_dia, instante.dt.normalize() + pd.Timedelta(days=1))
    ano = pd.to_numeric(ano, errors="coerce").astype("Float64")
    com_ano = (conhecido.isna() & ano.between(1900, 2100).fillna(False)).to_numpy(dtype=bool)
    virada = pd.to_datetime((ano.where(com_ano) + 1).astype("Int64").astype("string") + "-01-01", errors="coerce").astype("datetime64[s]")
    conhecido = conhecido.where(~com_ano, virada)
    origem = np.select([(instante.notna() & ~so_o_dia).to_numpy(dtype=bool), so_o_dia.to_numpy(dtype=bool), com_ano], ["hora", "dia", "ano"], default="sem data")
    return conhecido.astype("datetime64[s]"), pd.Series(origem, index=apresentacao.index, dtype="string")


def ler_proposicoes(pasta_bruta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    """Cadastro de proposições, só com o que nasce com o documento: tipo, número, ano e apresentação."""
    bruto = canonico.ler_anual(Path(pasta_bruta), "proposicoes", _COLUNAS_DE_PROPOSICOES, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    conhecido, origem = _conhecido_em(bruto["dataApresentacao"], bruto["ano"])
    proposicoes = pd.DataFrame(
        {
            "id_proposicao": canonico._inteiro(bruto["id"]),
            "sigla": bruto["siglaTipo"].astype("string"),
            "especie": bruto["descricaoTipo"].astype("string"),
            "numero": canonico._inteiro(bruto["numero"]),
            "ano": canonico._inteiro(bruto["ano"]),
            "apresentado_em": canonico._instante(bruto["dataApresentacao"]),
            "conhecido_em": conhecido,
            "origem_da_data": origem,
        }
    )
    return proposicoes.dropna(subset=["id_proposicao"]).drop_duplicates("id_proposicao").reset_index(drop=True)


def ler_objetos_brutos(pasta_bruta: Path, *, incluir_prova: bool = False, incluir_posterior: bool = False) -> pd.DataFrame:
    bruto = canonico.ler_anual(Path(pasta_bruta), "votacoesObjetos", _COLUNAS_DE_OBJETOS, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    return bruto.drop_duplicates(["idVotacao", "proposicao_id"]).reset_index(drop=True)


# --------------------------------------------------------------------------
# Tabela 1: objetos possíveis
# --------------------------------------------------------------------------


def objetos_datados(votacoes: pd.DataFrame, encerrada_em: pd.Series, objetos_brutos: pd.DataFrame, proposicoes: pd.DataFrame) -> pd.DataFrame:
    """Todos os objetos que a fonte lista para as votações da base, cada um com a sua data.

    A lista da fonte é uma fotografia do dia da captura: traz também o que foi
    apresentado depois de a votação encerrar. Essas linhas vêm marcadas em
    `depois_do_encerramento` e não entram em `objetos_possiveis`.

    Objeto fora do cadastro lido só tem o ano. Em geral é anterior a 2019 e conta como
    conhecido no encerramento. Se o ano é do lacre em diante e posterior ao da votação, o
    cadastro que falta é o de um ano que não foi aberto: o objeto também veio depois.
    """
    o = objetos_brutos[objetos_brutos["idVotacao"].isin(votacoes["id_votacao"])]
    o = pd.DataFrame(
        {
            "id_votacao": o["idVotacao"].astype("string"),
            "id_objeto": canonico._inteiro(o["proposicao_id"]),
            "tipo_objeto": o["proposicao_siglaTipo"].astype("string"),
            "numero": canonico._inteiro(o["proposicao_numero"]),
            "ano": canonico._inteiro(o["proposicao_ano"]).replace(0, pd.NA),
            "titulo": o["proposicao_titulo"].astype("string"),
        }
    ).dropna(subset=["id_objeto"])
    o = o.merge(votacoes[["id_votacao", "data"]], on="id_votacao", how="left")
    o["publico_em"] = o["id_votacao"].map(encerrada_em).astype("datetime64[s]")
    o = o.merge(proposicoes[["id_proposicao", "especie", "apresentado_em", "conhecido_em", "origem_da_data"]], left_on="id_objeto", right_on="id_proposicao", how="left").drop(columns="id_proposicao")
    # objeto fora do cadastro lido (anterior a 2019 ou de ano lacrado): resta o ano que vem na própria lista
    fora = o["origem_da_data"].isna()
    conhecido, origem = _conhecido_em(pd.Series(pd.NA, index=o.index[fora], dtype="string"), o.loc[fora, "ano"])
    o.loc[fora, "conhecido_em"] = conhecido
    o.loc[fora, "origem_da_data"] = origem
    de_ano_lacrado = fora & ((o["ano"] >= int(contratos.LACRE_INICIO[:4])) & (o["ano"] > o["data"].dt.year)).fillna(False).astype(bool)
    o["depois_do_encerramento"] = (o["apresentado_em"] > o["publico_em"]).fillna(False) | de_ano_lacrado
    # Sem data nenhuma, ou com data que a convenção empurra para depois do
    # encerramento (só o dia, no dia da sessão): o objeto conta como conhecido
    # quando a votação encerra. Nunca serve de evidência prévia para ela.
    o["conhecido_em"] = o["conhecido_em"].fillna(o["publico_em"])
    o["conhecido_em"] = o["conhecido_em"].where(o["conhecido_em"] <= o["publico_em"], o["publico_em"]).astype("datetime64[s]")
    return o


def montar_objetos_possiveis(votacoes: pd.DataFrame, encerrada_em: pd.Series, objetos_brutos: pd.DataFrame, proposicoes: pd.DataFrame) -> pd.DataFrame:
    o = objetos_datados(votacoes, encerrada_em, objetos_brutos, proposicoes)
    o = o[~o["depois_do_encerramento"]]
    return o[OBJETOS_POSSIVEIS.nomes()].sort_values(["publico_em", "id_votacao", "id_objeto"], kind="stable").reset_index(drop=True)


# --------------------------------------------------------------------------
# Ligação entre o que o texto cita e os objetos possíveis
# --------------------------------------------------------------------------


class Ligacao(NamedTuple):
    id_objeto: object = pd.NA
    tipo_objeto: object = pd.NA
    numero_objeto: object = pd.NA
    id_destaque: object = pd.NA
    numero_destaque: object = pd.NA
    n_candidatos: int = 0
    conhecido_em: object = pd.NaT  # maior instante entre os objetos ligados


def _unico(candidatos: pd.DataFrame) -> tuple[object, object, object, int]:
    if len(candidatos) == 1:
        linha = candidatos.iloc[0]
        return int(linha["id_objeto"]), linha["tipo_objeto"], linha["conhecido_em"], 1
    return pd.NA, pd.NA, pd.NaT, len(candidatos)


def ligar(classe: str, leitura: Leitura, objetos: pd.DataFrame | None) -> Ligacao:
    """Liga a leitura do texto a um objeto possível, pelo tipo e pelo número.

    Só liga quando há exatamente um candidato. `objetos` são os objetos
    possíveis da votação que quem chama considera visíveis.
    """
    numero_objeto = leitura.numero_emenda if leitura.numero_emenda is not None else pd.NA
    numero_destaque = leitura.numero_destaque if leitura.numero_destaque is not None else pd.NA
    if objetos is None or objetos.empty:
        return Ligacao(numero_objeto=numero_objeto, numero_destaque=numero_destaque)
    instantes = []
    id_destaque = pd.NA
    if leitura.numero_destaque is not None and GRUPO_DA_CLASSE[classe] in ("destaque", "emenda"):
        id_destaque, _, quando, _ = _unico(objetos[(objetos["tipo_objeto"] == "DTQ") & (objetos["numero"] == leitura.numero_destaque)])
        instantes.append(quando)
    id_objeto, tipo_objeto, n = pd.NA, pd.NA, 0
    if classe in ("emenda", "destaque_de_emenda") and leitura.numero_emenda is not None:
        siglas = _SIGLAS_DE_EMENDA.get(leitura.subtipo, _SIGLAS_DE_EMENDA[""])
        id_objeto, tipo_objeto, quando, n = _unico(objetos[objetos["tipo_objeto"].isin(siglas) & (objetos["numero"] == leitura.numero_emenda)])
        instantes.append(quando)
    elif classe in ("destaque_de_texto", "destaque_de_preferencia", "destaque_nao_especificado") and not pd.isna(id_destaque):
        id_objeto, tipo_objeto, n = id_destaque, "DTQ", 1
    elif classe == "redacao_final":
        id_objeto, tipo_objeto, quando, n = _unico(objetos[objetos["tipo_objeto"] == "RDF"])
        instantes.append(quando)
    elif classe.startswith("requerimento") and leitura.requerimento is not None:
        numero, ano = leitura.requerimento
        ano = ano + 2000 if ano < 100 else ano
        id_objeto, tipo_objeto, quando, n = _unico(objetos[(objetos["tipo_objeto"] == "REQ") & (objetos["numero"] == numero) & (objetos["ano"] == ano)])
        instantes.append(quando)
    instantes = [i for i in instantes if not pd.isna(i)]
    return Ligacao(id_objeto, tipo_objeto, numero_objeto, id_destaque, numero_destaque, n, max(instantes) if instantes else pd.NaT)


def _por_votacao(objetos: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {id_votacao: grupo for id_votacao, grupo in objetos.groupby("id_votacao", sort=False)}


# --------------------------------------------------------------------------
# Tabela 2: objeto prévio
# --------------------------------------------------------------------------


def _contexto_previo(votacoes: pd.DataFrame, registros_previos: pd.DataFrame, objetos_possiveis: pd.DataFrame, proposicoes: pd.DataFrame, usar_prefixo_do_id: bool = False) -> pd.DataFrame:
    """Para cada votação, tudo que as regras consultam, já filtrado pelo que era público antes de ela abrir.

    Três fontes, e só elas:
    - o registro de abertura da própria votação, se lançado antes do primeiro voto;
    - o catálogo das votações que abriram antes, e os registros delas quando
      elas já tinham encerrado;
    - o cadastro da proposição afetada, os objetos possíveis já apresentados e o
      registro da última apresentação, se lançado antes do primeiro voto.
    """
    v = votacoes[["id_votacao", "data", "aberta_em", "id_proposicao", "tipo_proposicao"]].copy()
    v["aberta_em"] = v["aberta_em"].astype("datetime64[s]")
    # votação sem proposição afetada não compartilha histórico com nenhuma outra
    v["chave_proposicao"] = v["id_proposicao"].astype("Int64").astype("string").fillna("sem:" + v["id_votacao"].astype("string"))

    abertura = registros_previos.loc[registros_previos["tipo"] == "abertura", ["id_votacao", "registrado_em", "publico_em", "texto"]]
    abertura = abertura.rename(columns={"registrado_em": "abertura_em", "publico_em": "registro_publico_em", "texto": "abertura_texto"})
    v = v.merge(abertura, on="id_votacao", how="left")
    # registro lançado do primeiro voto em diante não existe para a previsão
    tardio = ~(v["abertura_em"] < v["aberta_em"])
    v.loc[tardio, ["abertura_em", "abertura_texto"]] = [pd.NaT, pd.NA]
    v["abertura_em"] = v["abertura_em"].astype("datetime64[s]")
    v["leitura"] = [ler_abertura(t) for t in v["abertura_texto"]]
    v["natureza"] = [natureza_da_abertura(l) for l in v["leitura"]]

    # Pares (votação, votação anterior da mesma proposição): só entram anteriores que abriram antes.
    lado = v[["id_votacao", "chave_proposicao", "data", "aberta_em", "abertura_em", "registro_publico_em", "natureza", "leitura"]]
    pares = lado.merge(lado, on="chave_proposicao", suffixes=("", "_ant"))
    pares = pares[pares["aberta_em_ant"] < pares["aberta_em"]]
    # a anterior, já encerrada, carrega o mesmo registro de abertura: ele já foi usado
    usou = (pares["abertura_em_ant"] == pares["abertura_em"]) & (pares["registro_publico_em_ant"] < pares["aberta_em"])
    # fase de votação já aberta no dia: uma anterior do mesmo dia, já encerrada, teve abertura própria de texto, emenda ou destaque
    em_fase = (pares["data_ant"] == pares["data"]) & (pares["registro_publico_em_ant"] < pares["aberta_em"]) & pares["natureza_ant"].isin(["item", "fase"])
    em_fase &= np.array([GRUPO_DA_CLASSE[l.classe] in ("texto_base", "emenda", "destaque") and not l.continuacao for l in pares["leitura_ant"]], dtype=bool)
    pares = pares.assign(usou=usou.fillna(False), em_fase=em_fase.fillna(False))
    por_votacao = pares.groupby("id_votacao").agg(anteriores=("usou", "size"), usos_da_abertura=("usou", "sum"), em_fase=("em_fase", "any"))
    v = v.merge(por_votacao, left_on="id_votacao", right_index=True, how="left")
    v[["anteriores", "usos_da_abertura"]] = v[["anteriores", "usos_da_abertura"]].fillna(0).astype(int)
    v["em_fase"] = v["em_fase"].fillna(False).astype(bool)

    # Cadastro da proposição afetada.
    cadastro = proposicoes[["id_proposicao", "especie", "conhecido_em"]].rename(columns={"especie": "especie_da_proposicao", "conhecido_em": "proposicao_conhecida_em"})
    v = v.merge(cadastro, on="id_proposicao", how="left")
    # Proposição em cuja tramitação a votação foi registrada (prefixo do id), se o uso estiver ligado.
    v["id_do_registro"] = prefixo_do_id(v["id_votacao"]) if usar_prefixo_do_id else pd.array([pd.NA] * len(v), dtype="Int64")
    registro = proposicoes[["id_proposicao", "sigla", "especie", "conhecido_em"]].rename(columns={"id_proposicao": "id_do_registro", "sigla": "sigla_do_registro", "especie": "especie_do_registro", "conhecido_em": "registro_conhecido_em"})
    v = v.merge(registro, on="id_do_registro", how="left")
    # quando o prefixo é a própria proposição afetada, a sigla dela vale mesmo fora do cadastro
    v["sigla_do_registro"] = v["sigla_do_registro"].fillna(v["tipo_proposicao"].where(v["id_do_registro"] == v["id_proposicao"]))

    # Objetos possíveis já apresentados: requerimentos de urgência e de obstrução.
    o = objetos_possiveis.merge(v[["id_votacao", "aberta_em"]], on="id_votacao")
    o = o[o["conhecido_em"] < o["aberta_em"]]
    urgencia = o[(o["tipo_objeto"] == "REQ") & o["especie"].fillna("").str.contains("Urgência")].sort_values(["conhecido_em", "id_objeto"])
    ultima = urgencia.groupby("id_votacao").agg(n_urgencia=("id_objeto", "size"), id_urgencia=("id_objeto", "last"), urgencia_em=("conhecido_em", "last"))
    obstrucao = o[o["tipo_objeto"].isin(_SIGLAS_DE_OBSTRUCAO)].groupby("id_votacao").size().rename("n_obstrucao")
    v = v.merge(ultima, left_on="id_votacao", right_index=True, how="left").merge(obstrucao, left_on="id_votacao", right_index=True, how="left")
    v[["n_urgencia", "n_obstrucao"]] = v[["n_urgencia", "n_obstrucao"]].fillna(0).astype(int)

    # Sinal de que o texto em votação é um substitutivo: já existe substitutivo,
    # subemenda substitutiva ou PLV entre os objetos, ou o último parecer apresentado fala em um.
    com_substitutivo = set(o.loc[o["tipo_objeto"].isin(_SIGLAS_DE_SUBSTITUTIVO), "id_votacao"])
    parecer = registros_previos.loc[registros_previos["tipo"] == "apresentacao", ["id_votacao", "registrado_em", "texto"]].merge(v[["id_votacao", "aberta_em"]], on="id_votacao")
    parecer = parecer[parecer["registrado_em"] < parecer["aberta_em"]]
    com_substitutivo |= set(parecer.loc[[bool(_PARECER_COM_SUBSTITUTIVO.search(normalizar(t))) for t in parecer["texto"]], "id_votacao"])
    v["indica_substitutivo"] = v["id_votacao"].isin(com_substitutivo)
    return v


def _e(valor: object, sigla: str) -> bool:
    """Comparação que tolera vazio (NA não tem valor lógico)."""
    return isinstance(valor, str) and valor == sigla


def _decidir_previo(c) -> tuple[str, str, str]:
    """(classe, subtipo, método) de uma votação, dado o contexto dela. As regras, em ordem."""
    # 1. A proposição afetada é o próprio requerimento.
    if _e(c.tipo_proposicao, "REQ"):
        if isinstance(c.especie_da_proposicao, str) and c.proposicao_conhecida_em < c.aberta_em:
            return (*classe_da_especie(c.especie_da_proposicao), "proposicao_afetada")
        return ("requerimento_nao_especificado", "", "proposicao_afetada_sem_especie")
    # 1b. (opcional) O id da votação aponta para um requerimento: ela foi registrada na tramitação dele.
    if _e(c.sigla_do_registro, "REQ") and isinstance(c.especie_do_registro, str) and c.registro_conhecido_em < c.aberta_em:
        return (*classe_da_especie(c.especie_do_registro), "proposicao_do_registro")
    leitura: Leitura = c.leitura
    # 2. Há registro de abertura lançado antes do primeiro voto.
    if not pd.isna(c.abertura_em):
        if c.natureza == "":
            return ("nao_identificado", "", "abertura_nao_lida")
        if leitura.continuacao:
            # a votação do texto foi retomada: o que se vota em seguida, sem registro próprio, é requerimento
            return ("requerimento_procedimental", "", "abertura_continuacao")
        if c.usos_da_abertura > 0 and leitura.classe != "parecer":
            return ("requerimento_procedimental", "", "abertura_ja_usada")
        if c.natureza == "item":
            return (leitura.classe, leitura.subtipo, "abertura_do_item")
        recente = (c.aberta_em - c.abertura_em) <= ESPERA_RECENTE
        classe = leitura.classe
        if leitura.generico and c.indica_substitutivo:
            # "Votação em turno único." não diz qual texto; o que já foi apresentado diz
            classe = "substitutivo"
        return (classe, leitura.subtipo, "abertura_de_fase_recente" if recente else "abertura_de_fase_antiga")
    # 3. Não há registro de abertura visível.
    if c.em_fase:
        return ("nao_identificado", "", "sem_abertura_em_fase_de_votacao")
    # (com o prefixo ligado e apontando para a própria matéria, não pode ser requerimento de urgência)
    if c.anteriores == 0 and c.n_urgencia > 0 and c.n_obstrucao == 0 and not isinstance(c.sigla_do_registro, str):
        recente = (c.aberta_em - c.urgencia_em) <= URGENCIA_RECENTE
        return ("requerimento_de_urgencia", "", "sem_abertura_com_urgencia_recente" if recente else "sem_abertura_com_urgencia_antiga")
    return ("requerimento_procedimental", "", "sem_abertura")


def montar_objeto_previo(votacoes: pd.DataFrame, registros_previos: pd.DataFrame, objetos_possiveis: pd.DataFrame, proposicoes: pd.DataFrame, usar_prefixo_do_id: bool = False) -> pd.DataFrame:
    """Identifica o objeto de cada votação só com o que era público antes de ela abrir.

    A assinatura é a garantia: não entram `resultados`, `votos`, orientações
    nem nada derivado do texto do resultado. Devolve as colunas do contrato,
    menos `publico_em`, que é o encerramento da votação e é posto por `construir`.

    `evidencia_em` é o maior horário entre as evidências usadas. Quando a regra
    depende do estado no instante da abertura (o registro existe ou não, já foi
    usado ou não, quanto tempo passou), vale o último segundo antes do primeiro
    voto. Só a regra da proposição afetada dispensa esse estado, e por isso só
    ela pode ser conhecida na véspera.

    `usar_prefixo_do_id` liga uma regra a mais: quando a parte do id da votação
    antes do hífen é um requerimento, a votação foi registrada na tramitação
    dele, e ele é o objeto. Fica desligada por padrão porque o id não está na
    lista do que a premissa dá (protocolo, seção 3); ligá-la é decisão do
    coordenador. A nota da lacuna 1 mede as duas variantes.
    """
    contexto = _contexto_previo(votacoes, registros_previos, objetos_possiveis, proposicoes, usar_prefixo_do_id)
    visiveis = objetos_possiveis.merge(contexto[["id_votacao", "aberta_em"]], on="id_votacao")
    visiveis = _por_votacao(visiveis[visiveis["conhecido_em"] < visiveis["aberta_em"]])
    linhas = []
    for c in contexto.itertuples(index=False):
        classe, subtipo, metodo = _decidir_previo(c)
        ultimo_segundo = c.aberta_em - pd.Timedelta(seconds=1)
        ligacao, texto, evidencia_em = Ligacao(), pd.NA, ultimo_segundo
        if metodo == "proposicao_afetada":
            ligacao = Ligacao(id_objeto=int(c.id_proposicao), tipo_objeto="REQ", n_candidatos=1)
            evidencia_em = c.proposicao_conhecida_em
        elif metodo == "proposicao_do_registro":
            ligacao = Ligacao(id_objeto=int(c.id_do_registro), tipo_objeto="REQ", n_candidatos=1)
            evidencia_em = c.registro_conhecido_em
        elif metodo == "proposicao_afetada_sem_especie":
            # só a premissa foi usada: vale em todos os horizontes
            evidencia_em = c.data - pd.Timedelta(seconds=1)
        elif metodo in ("abertura_do_item", "abertura_de_fase_recente", "abertura_de_fase_antiga"):
            ligacao = ligar(classe, c.leitura, visiveis.get(c.id_votacao))
            if classe == "texto_principal" and not pd.isna(c.id_proposicao):
                # o texto original é a própria proposição afetada
                ligacao = ligacao._replace(id_objeto=int(c.id_proposicao), tipo_objeto=c.tipo_proposicao, n_candidatos=1)
        elif metodo.startswith("sem_abertura_com_urgencia"):
            ligacao = Ligacao(id_objeto=int(c.id_urgencia), tipo_objeto="REQ", n_candidatos=int(c.n_urgencia))
        if metodo.startswith("abertura"):
            texto = c.abertura_texto
        linhas.append(
            {
                "id_votacao": c.id_votacao,
                "data": c.data,
                "evidencia_em": evidencia_em,
                "classe_do_objeto": classe,
                "grupo_do_objeto": GRUPO_DA_CLASSE[classe],
                "subtipo": subtipo,
                "id_objeto": ligacao.id_objeto,
                "tipo_objeto": ligacao.tipo_objeto,
                "numero_objeto": ligacao.numero_objeto,
                "id_destaque": ligacao.id_destaque,
                "numero_destaque": ligacao.numero_destaque,
                "metodo": metodo,
                "confianca": CONFIANCA_DO_METODO[metodo],
                "n_candidatos": ligacao.n_candidatos,
                "texto_da_evidencia": texto,
            }
        )
    return _tipar(pd.DataFrame(linhas, columns=[n for n in OBJETO_PREVIO.nomes() if n != "publico_em"]))


# --------------------------------------------------------------------------
# Tabela 3: objeto auditado
# --------------------------------------------------------------------------


def _conciliar(descricao: Leitura, abertura: Leitura) -> tuple[str, str, bool, bool]:
    """Junta o que o resultado diz com o que a abertura diz: (classe, subtipo, a abertura acrescentou algo, conflito).

    O texto do resultado manda. A abertura só entra para especificar o que o
    resultado deixa em aberto ("Rejeitado o Requerimento.", "Rejeitado o
    destaque.", "Rejeitada a Emenda nº 2" votada por destaque).
    """
    d, a = descricao.classe, abertura.classe
    if a == "nao_identificado" or abertura.generico:
        return d, descricao.subtipo, False, False
    if d == "nao_identificado":
        return a, abertura.subtipo, True, False
    if d == a:
        return d, descricao.subtipo or abertura.subtipo, bool(abertura.subtipo and not descricao.subtipo), False
    mesma_emenda = descricao.numero_emenda is None or abertura.numero_emenda is None or descricao.numero_emenda == abertura.numero_emenda
    if d == "emenda" and a == "destaque_de_emenda":
        return (a, abertura.subtipo or descricao.subtipo, True, False) if mesma_emenda else (d, descricao.subtipo, False, True)
    if d == "destaque_nao_especificado" and GRUPO_DA_CLASSE[a] == "destaque":
        return a, abertura.subtipo, True, False
    if d == "destaque_nao_especificado" and a == "destaque_de_emenda":
        return a, abertura.subtipo, True, False
    if d == "requerimento_nao_especificado" and GRUPO_DA_CLASSE[a] == "requerimento":
        return a, abertura.subtipo, True, False
    if GRUPO_DA_CLASSE[d] == GRUPO_DA_CLASSE[a]:
        # mesma família, espécies diferentes: vale o resultado, sem acusar conflito
        return d, descricao.subtipo, False, False
    return d, descricao.subtipo, False, True


def montar_objeto_auditado(votacoes: pd.DataFrame, registros_previos: pd.DataFrame, objetos_possiveis: pd.DataFrame, proposicoes: pd.DataFrame, resultados: pd.DataFrame) -> pd.DataFrame:
    """Identifica o objeto usando tudo: texto do resultado, registro de abertura (de qualquer horário) e cadastro.

    Não usa as inferências indiretas de `objeto_previo` (ausência de abertura,
    urgência pendente, abertura já usada), para continuar servindo de régua.
    """
    v = votacoes[["id_votacao", "data", "id_proposicao", "tipo_proposicao"]].merge(resultados[["id_votacao", "publico_em", "descricao"]], on="id_votacao", how="left")
    abertura = registros_previos.loc[registros_previos["tipo"] == "abertura", ["id_votacao", "texto"]].rename(columns={"texto": "abertura_texto"})
    v = v.merge(abertura, on="id_votacao", how="left")
    # Proposição em cuja tramitação a votação foi registrada: o prefixo do id.
    v["id_do_registro"] = prefixo_do_id(v["id_votacao"])
    registro = proposicoes[["id_proposicao", "sigla", "especie"]].rename(columns={"id_proposicao": "id_do_registro", "sigla": "sigla_do_registro", "especie": "especie_do_registro"})
    v = v.merge(registro, on="id_do_registro", how="left")
    v["sigla_do_registro"] = v["sigla_do_registro"].fillna(v["tipo_proposicao"].where(v["id_do_registro"] == v["id_proposicao"]))
    objetos = _por_votacao(objetos_possiveis)
    linhas = []
    for c in v.itertuples(index=False):
        descricao, abertura = ler_descricao(c.descricao), ler_abertura(c.abertura_texto)
        classe, subtipo, especificou, conflito = _conciliar(descricao, abertura)
        metodo = "descricao+abertura" if especificou and descricao.classe != "nao_identificado" else ("abertura" if especificou else "descricao")
        ligacao = Ligacao()
        if classe == "requerimento_nao_especificado" and isinstance(c.sigla_do_registro, str):
            if _e(c.sigla_do_registro, "REQ"):
                # registrada na tramitação de um requerimento: a espécie está no cadastro dele
                classe_cadastro, subtipo_cadastro = classe_da_especie(c.especie_do_registro)
                if classe_cadastro != classe:
                    classe, subtipo, metodo, especificou = classe_cadastro, subtipo_cadastro, "descricao+proposicao", True
            else:
                # Registrada na tramitação da própria matéria. Requerimento de urgência
                # tem tramitação própria; o que se vota aqui é requerimento sobre o
                # andamento da matéria (retirada de pauta, adiamento, encerramento...).
                classe, metodo, especificou = "requerimento_procedimental", "descricao+tramitacao_da_materia", True
        if GRUPO_DA_CLASSE[classe] == "requerimento" and _e(c.sigla_do_registro, "REQ"):
            ligacao = Ligacao(id_objeto=int(c.id_do_registro), tipo_objeto="REQ", n_candidatos=1)
        elif classe == "texto_principal" and not pd.isna(c.id_proposicao):
            ligacao = Ligacao(id_objeto=int(c.id_proposicao), tipo_objeto=c.tipo_proposicao, n_candidatos=1)
        else:
            # números: os do resultado valem; a abertura completa o que faltar
            leitura = Leitura(
                classe,
                subtipo,
                numero_emenda=descricao.numero_emenda if descricao.numero_emenda is not None else (abertura.numero_emenda if not conflito else None),
                numero_destaque=descricao.numero_destaque if descricao.numero_destaque is not None else (abertura.numero_destaque if not conflito else None),
                requerimento=descricao.requerimento or (abertura.requerimento if not conflito else None),
            )
            ligacao = ligar(classe, leitura, objetos.get(c.id_votacao))
        if classe == "nao_identificado":
            metodo, confianca = "nenhum", "nenhuma"
        elif conflito or classe in NAO_ESPECIFICADAS:
            confianca = "baixa"
        elif especificou:
            confianca = "media"
        else:
            confianca = "alta"
        linhas.append(
            {
                "id_votacao": c.id_votacao,
                "data": c.data,
                "publico_em": c.publico_em,
                "classe_do_objeto": classe,
                "grupo_do_objeto": GRUPO_DA_CLASSE[classe],
                "subtipo": subtipo,
                "id_objeto": ligacao.id_objeto,
                "tipo_objeto": ligacao.tipo_objeto,
                "numero_objeto": ligacao.numero_objeto,
                "id_destaque": ligacao.id_destaque,
                "numero_destaque": ligacao.numero_destaque,
                "metodo": metodo,
                "confianca": confianca,
                "conflito_com_a_abertura": conflito,
                "n_candidatos": ligacao.n_candidatos,
            }
        )
    return _tipar(pd.DataFrame(linhas, columns=OBJETO_AUDITADO.nomes()))


# --------------------------------------------------------------------------
# Contratos
# --------------------------------------------------------------------------

_VOCABULARIO = "Vocabulário fechado, em `lab.objetos.CLASSES`."

OBJETOS_POSSIVEIS = contratos.Tabela(
    nome="objetos_possiveis",
    grao="Um objeto que a fonte lista como possível para uma votação nominal do Plenário e que já existia quando ela encerrou.",
    chave=("id_votacao", "id_objeto"),
    publico_em="encerrada_em da votação: só então a ligação entre o objeto e a votação é conhecida de todos. Para a própria votação que se prevê, vale `conhecido_em` anterior ao corte.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoesObjetos.idVotacao", "Identificador oficial da votação."),
        C("id_objeto", "inteiro", "chave", "votacoesObjetos.proposicao_id", "Identificador oficial do objeto (emenda, destaque, requerimento, parecer...)."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("conhecido_em", "data e hora", "entrada", "regra sobre proposicoes.dataApresentacao", "Instante a partir do qual a existência do objeto era pública. Apresentação com hora: o instante. Só com o dia: 0h do dia seguinte. Só com o ano: 1º de janeiro do ano seguinte. Sem data: o encerramento da votação."),
        C("apresentado_em", "data e hora", "entrada", "proposicoes.dataApresentacao", "Apresentação como veio na fonte; vazio quando o objeto não está no cadastro lido."),
        C("origem_da_data", "texto", "auditoria", "derivado", "hora, dia, ano ou sem data: de onde veio `conhecido_em`."),
        C("tipo_objeto", "texto", "entrada", "votacoesObjetos.proposicao_siglaTipo", "Sigla do tipo do objeto (EMP, DTQ, RPD, REQ, PRLP...)."),
        C("especie", "texto", "entrada", "proposicoes.descricaoTipo", "Espécie por extenso (Destaque de Emenda, Requerimento de Retirada de Pauta...)."),
        C("numero", "inteiro", "entrada", "votacoesObjetos.proposicao_numero", "Número do objeto dentro do tipo."),
        C("ano", "inteiro", "entrada", "votacoesObjetos.proposicao_ano", "Ano do objeto; vazio quando a fonte traz zero."),
        C("titulo", "texto", "entrada", "votacoesObjetos.proposicao_titulo", "Título como a fonte escreve ('EMP 5 => MPV 946/2020')."),
    ),
)

OBJETO_PREVIO = contratos.Tabela(
    nome="objeto_previo",
    grao="Uma votação nominal do Plenário: a identificação do objeto só com informação pública antes de ela abrir.",
    chave=("id_votacao",),
    publico_em="encerrada_em da votação: só então a ligação entre o objeto e a votação é histórico público. Para a própria votação que se prevê, a visão entrega a linha quando `evidencia_em` é anterior ao corte.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoes.id", "Identificador oficial da votação."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("evidencia_em", "data e hora", "entrada", "derivado", "Maior horário entre as evidências usadas. Regra que depende do estado na abertura: último segundo antes do primeiro voto. Regra da proposição afetada: a apresentação do requerimento."),
        C("classe_do_objeto", "texto", "entrada", "regra sobre registros prévios e objetos possíveis", "Classe do objeto. " + _VOCABULARIO),
        C("grupo_do_objeto", "texto", "entrada", "derivado de classe_do_objeto", "texto_base, emenda, destaque, requerimento, outro ou nao_identificado."),
        C("subtipo", "texto", "entrada", "regra sobre o texto", "Espécie do requerimento ou da emenda, quando o texto a diz; vazio nos demais casos."),
        C("id_objeto", "inteiro", "entrada", "ligação com objetos_possiveis", "Objeto votado, quando a ligação tem um só candidato já apresentado."),
        C("tipo_objeto", "texto", "entrada", "objetos_possiveis.tipo_objeto", "Sigla do objeto ligado."),
        C("numero_objeto", "inteiro", "entrada", "regra sobre o texto", "Número da emenda citado no registro de abertura."),
        C("id_destaque", "inteiro", "entrada", "ligação com objetos_possiveis", "Destaque (DTQ) que levou o objeto a voto, quando ligado."),
        C("numero_destaque", "inteiro", "entrada", "regra sobre o texto", "Número do destaque citado no registro de abertura."),
        C("metodo", "texto", "entrada", "derivado", "Regra que decidiu. Lista em `lab.objetos.CONFIANCA_DO_METODO`."),
        C("confianca", "texto", "entrada", "derivado de metodo", "alta, media, baixa ou nenhuma, pela natureza da evidência."),
        C("n_candidatos", "inteiro", "auditoria", "derivado", "Quantos objetos possíveis casaram com o tipo e o número citados."),
        C("texto_da_evidencia", "texto", "auditoria", "registros_previos.texto", "Registro de abertura usado, para conferência."),
    ),
)

OBJETO_AUDITADO = contratos.Tabela(
    nome="objeto_auditado",
    grao="Uma votação nominal do Plenário: a identificação do objeto com tudo, inclusive o texto oficial do resultado.",
    chave=("id_votacao",),
    publico_em="encerrada_em da votação. É campo de resultado: nunca entra na previsão da própria votação.",
    lado_do_lacre="data",
    colunas=(
        C("id_votacao", "texto", "chave", "votacoes.id", "Identificador oficial da votação."),
        C("data", "data", "chave", "votacoes.data", "Dia da sessão."),
        C("publico_em", "data e hora", "chave", "derivado", "encerrada_em da votação."),
        C("classe_do_objeto", "texto", "resultado", "regra sobre resultados.descricao e o registro de abertura", "Classe do objeto. " + _VOCABULARIO),
        C("grupo_do_objeto", "texto", "resultado", "derivado de classe_do_objeto", "texto_base, emenda, destaque, requerimento, outro ou nao_identificado."),
        C("subtipo", "texto", "resultado", "regra sobre os textos", "Espécie do requerimento ou da emenda, quando algum texto a diz."),
        C("id_objeto", "inteiro", "resultado", "ligação com objetos_possiveis", "Objeto votado, quando a ligação tem um só candidato."),
        C("tipo_objeto", "texto", "resultado", "objetos_possiveis.tipo_objeto", "Sigla do objeto ligado."),
        C("numero_objeto", "inteiro", "resultado", "regra sobre os textos", "Número da emenda citado."),
        C("id_destaque", "inteiro", "resultado", "ligação com objetos_possiveis", "Destaque (DTQ) que levou o objeto a voto, quando ligado."),
        C("numero_destaque", "inteiro", "resultado", "regra sobre os textos", "Número do destaque citado."),
        C("metodo", "texto", "auditoria", "derivado", "descricao, descricao+abertura, descricao+proposicao (espécie do requerimento em cuja tramitação a votação foi registrada), descricao+tramitacao_da_materia (requerimento votado na tramitação da própria matéria), abertura ou nenhum."),
        C("confianca", "texto", "auditoria", "derivado", "alta: o resultado nomeia a classe. media: abertura ou cadastro especificaram o que o resultado deixou em aberto. baixa: espécie não especificada, ou abertura e resultado se contradizem."),
        C("conflito_com_a_abertura", "booleano", "auditoria", "derivado", "O registro de abertura nomeia um objeto de outra família. Quase sempre é registro de abertura que ficou de uma votação anterior."),
        C("n_candidatos", "inteiro", "auditoria", "derivado", "Quantos objetos possíveis casaram com o tipo e o número citados."),
    ),
)

TABELAS: tuple[contratos.Tabela, ...] = (OBJETOS_POSSIVEIS, OBJETO_PREVIO, OBJETO_AUDITADO)

_TIPOS = {"texto": "string", "inteiro": "Int64", "data": "datetime64[s]", "data e hora": "datetime64[s]", "booleano": "bool"}


def _tipar(tabela: pd.DataFrame) -> pd.DataFrame:
    """Dá a cada coluna o tipo do contrato (a tabela pode vir sem `publico_em`)."""
    tipo_de = {c.nome: _TIPOS[c.tipo] for t in TABELAS for c in t.colunas}
    for coluna in tabela.columns:
        tabela[coluna] = tabela[coluna].astype(tipo_de[coluna])
    return tabela


# --------------------------------------------------------------------------
# Tudo junto
# --------------------------------------------------------------------------


def construir(pasta_bruta: Path, base: dict[str, pd.DataFrame], *, incluir_prova: bool = False, incluir_posterior: bool = False, usar_prefixo_do_id: bool = False) -> dict[str, pd.DataFrame]:
    """Monta as três tabelas a partir dos arquivos brutos e das tabelas canônicas já prontas.

    `incluir_prova` é repassado a toda leitura de arquivo bruto e é de uso
    exclusivo de `lab.lacre`. `base` deve cobrir o mesmo período.
    """
    votacoes, registros, resultados = base["votacoes"], base["registros_previos"], base["resultados"]
    encerrada_em = resultados.set_index("id_votacao")["publico_em"]
    proposicoes = ler_proposicoes(pasta_bruta, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior)
    if "proposicoes" in base:
        # A tabela de proposições estima quando cada uma foi de fato cadastrada (há documento,
        # como a redação final, lançado dias depois da data que declara). Vale a data mais tardia.
        cadastro = base["proposicoes"].drop_duplicates("id_proposicao").set_index("id_proposicao")["publico_em"]
        tardio = proposicoes["id_proposicao"].map(cadastro).astype("datetime64[s]")
        proposicoes["conhecido_em"] = proposicoes["conhecido_em"].where(~(tardio > proposicoes["conhecido_em"]), tardio).astype("datetime64[s]")
    possiveis = montar_objetos_possiveis(votacoes, encerrada_em, ler_objetos_brutos(pasta_bruta, incluir_prova=incluir_prova, incluir_posterior=incluir_posterior), proposicoes)
    # daqui para baixo, a função do objeto prévio não recebe nada que venha do resultado
    previo = montar_objeto_previo(votacoes, registros, possiveis, proposicoes, usar_prefixo_do_id)
    previo.insert(2, "publico_em", previo["id_votacao"].map(encerrada_em).astype("datetime64[s]"))
    auditado = montar_objeto_auditado(votacoes, registros, possiveis, proposicoes, resultados)
    saida = {"objetos_possiveis": possiveis, "objeto_previo": previo, "objeto_auditado": auditado}
    for contrato in TABELAS:
        ordem = [c for c in ("publico_em", *contrato.chave)]
        saida[contrato.nome] = saida[contrato.nome][contrato.nomes()].sort_values(ordem, kind="stable").reset_index(drop=True)
    return saida


# --------------------------------------------------------------------------
# O que a visão "até o corte" deve entregar da própria votação
# --------------------------------------------------------------------------
#
# Nas duas tabelas de entrada, `publico_em` é o encerramento da votação: só
# então a ligação com ela vira histórico. Para a votação que se prevê valem
# as duas funções abaixo, que são a referência para os métodos que `lab.tempo`
# precisa ganhar (como já existe `registros_previos_da_votacao`).


def previo_visivel(objeto_previo: pd.DataFrame, id_votacao: str, instante: pd.Timestamp) -> pd.DataFrame:
    """A linha de `objeto_previo` da própria votação, se toda a evidência dela é anterior ao corte."""
    da_votacao = objeto_previo[objeto_previo["id_votacao"] == id_votacao]
    return da_votacao[da_votacao["evidencia_em"] < pd.Timestamp(instante)]


def possiveis_visiveis(objetos_possiveis: pd.DataFrame, id_votacao: str, instante: pd.Timestamp) -> pd.DataFrame:
    """Os objetos possíveis da própria votação que já existiam antes do corte."""
    da_votacao = objetos_possiveis[objetos_possiveis["id_votacao"] == id_votacao]
    return da_votacao[da_votacao["conhecido_em"] < pd.Timestamp(instante)]


# --------------------------------------------------------------------------
# Medidas
# --------------------------------------------------------------------------


def comparar(previo: pd.DataFrame, auditado: pd.DataFrame) -> pd.DataFrame:
    """Junta as duas identificações e diz, votação a votação, como elas se relacionam.

    `relacao`:
    - igual                    mesma classe;
    - nao_verificavel          mesma família, e o auditado não sabe a espécie
                               ("Rejeitado o Requerimento."): não dá para dizer
                               se o prévio acertou a espécie;
    - outra_especie            mesma família, espécies diferentes e conhecidas;
    - diferente                famílias diferentes;
    - previo_nao_identificado  o prévio não identificou.
    """
    m = previo.merge(auditado, on=["id_votacao", "data"], suffixes=("_previo", "_auditado"), validate="one_to_one")
    p, a = m["classe_do_objeto_previo"], m["classe_do_objeto_auditado"]
    mesmo_grupo = m["grupo_do_objeto_previo"] == m["grupo_do_objeto_auditado"]
    m["relacao"] = np.select(
        [p == "nao_identificado", p == a, mesmo_grupo & a.isin(NAO_ESPECIFICADAS), mesmo_grupo],
        ["previo_nao_identificado", "igual", "nao_verificavel", "outra_especie"],
        default="diferente",
    )
    m["mesmo_grupo"] = mesmo_grupo & (p != "nao_identificado")
    return m


def _taxa(parte: int, todo: int) -> float | None:
    return round(parte / todo, 4) if todo else None


def _resumo_de_relacoes(m: pd.DataFrame) -> dict:
    n = len(m)
    contagem = m["relacao"].value_counts()
    identificadas = n - int(contagem.get("previo_nao_identificado", 0))
    return {
        "votacoes": n,
        "identificadas": identificadas,
        "mesmo_grupo": int(m["mesmo_grupo"].sum()),
        "acerto_de_grupo": _taxa(int(m["mesmo_grupo"].sum()), identificadas),
        "classe_igual": int(contagem.get("igual", 0)),
        "classe_nao_verificavel": int(contagem.get("nao_verificavel", 0)),
        "classe_outra_especie": int(contagem.get("outra_especie", 0)),
        "grupo_diferente": int(contagem.get("diferente", 0)),
        # acerto de classe só entre as que o auditado permite verificar
        "acerto_de_classe_verificavel": _taxa(int(contagem.get("igual", 0)), identificadas - int(contagem.get("nao_verificavel", 0))),
    }


def estrutura(previo: pd.DataFrame, votacoes: pd.DataFrame) -> dict:
    """Contagens de `objeto_previo` que não olham para nenhum resultado.

    É a única medida deste módulo que pode ser aplicada ao período lacrado.
    """
    v = previo.merge(votacoes[["id_votacao", "data", "aberta_em"]], on=["id_votacao", "data"], validate="one_to_one")
    identificada = v["classe_do_objeto"] != "nao_identificado"
    na_vespera = identificada & (v["evidencia_em"] < v["data"])
    na_abertura = identificada & (v["evidencia_em"] < v["aberta_em"])
    return {
        "votacoes": len(v),
        "identificadas_na_abertura": int(na_abertura.sum()),
        "cobertura_na_abertura": _taxa(int(na_abertura.sum()), len(v)),
        "identificadas_na_vespera": int(na_vespera.sum()),
        "cobertura_na_vespera": _taxa(int(na_vespera.sum()), len(v)),
        "com_objeto_ligado": int(v["id_objeto"].notna().sum()),
        "por_metodo": {k: int(n) for k, n in v["metodo"].value_counts().items()},
        "por_confianca": {k: int(n) for k, n in v["confianca"].value_counts().items()},
        "por_classe": {k: int(n) for k, n in v["classe_do_objeto"].value_counts().items()},
        "por_classe_na_vespera": {k: int(n) for k, n in v.loc[na_vespera, "classe_do_objeto"].value_counts().items()},
        "por_ano": {int(ano): {"votacoes": len(g), "cobertura_na_abertura": _taxa(int((g["classe_do_objeto"] != "nao_identificado").sum()), len(g))} for ano, g in v.groupby(v["data"].dt.year)},
    }


def _exigir_desenvolvimento(tabela: pd.DataFrame) -> None:
    if (tabela["data"] >= pd.Timestamp(contratos.LACRE_INICIO)).any():
        raise ValueError("medida que olha para o resultado não roda no período lacrado")


def medidas(base: dict[str, pd.DataFrame], novas: dict[str, pd.DataFrame], objetos_brutos: pd.DataFrame | None = None, proposicoes: pd.DataFrame | None = None) -> dict:
    """Todas as medidas da nota `docs/notas/lacuna-1-objetos.md`. Só aceita o período de desenvolvimento.

    `objetos_brutos` e `proposicoes` são opcionais: servem só para contar os
    objetos que ficaram fora de `objetos_possiveis`.
    """
    previo, auditado, possiveis = novas["objeto_previo"], novas["objeto_auditado"], novas["objetos_possiveis"]
    for tabela in (previo, auditado, possiveis):
        _exigir_desenvolvimento(tabela)
    votacoes, resultados = base["votacoes"], base["resultados"]
    m = comparar(previo, auditado).merge(resultados[["id_votacao", "aprovacao", "elegivel"]], on="id_votacao", validate="one_to_one")
    m["ano"] = m["data"].dt.year

    def por(coluna: str) -> dict:
        return {str(chave): _resumo_de_relacoes(grupo) for chave, grupo in m.groupby(coluna, sort=True)}

    def aprovacao(coluna: str) -> dict:
        com = m[m["aprovacao"].notna()]
        return {str(k): {"votacoes": len(g), "taxa_de_aprovacao": _taxa(int(g["aprovacao"].sum()), len(g))} for k, g in com.groupby(coluna, sort=True)}

    def cobertura_por_classe_auditada() -> dict:
        saida = {}
        for classe, g in m.groupby("classe_do_objeto_auditado", sort=True):
            saida[str(classe)] = {
                "votacoes": len(g),
                "previo_identificou": int((g["relacao"] != "previo_nao_identificado").sum()),
                "previo_no_mesmo_grupo": int(g["mesmo_grupo"].sum()),
                "previo_com_a_mesma_classe": int((g["relacao"] == "igual").sum()),
                "cobertura_de_grupo": _taxa(int(g["mesmo_grupo"].sum()), len(g)),
                "cobertura_de_classe": _taxa(int((g["relacao"] == "igual").sum()), len(g)),
                "visivel_na_vespera": int((g["mesmo_grupo"] & (g["evidencia_em"] < g["data"])).sum()),
            }
        return saida

    def aprovacao_conforme_o_acerto() -> dict:
        """Dentro de cada classe auditada, a taxa de aprovação quando o prévio acertou a família e quando não.

        Se o prévio lesse o desfecho, acertar ou errar andaria junto com aprovar ou rejeitar.
        """
        com = m[m["aprovacao"].notna()]
        saida = {}
        for classe, g in com.groupby("classe_do_objeto_auditado", sort=True):
            certo, errado = g[g["mesmo_grupo"]], g[~g["mesmo_grupo"]]
            saida[str(classe)] = {
                "acertou": len(certo), "aprovacao_quando_acertou": _taxa(int(certo["aprovacao"].sum()), len(certo)),
                "nao_acertou": len(errado), "aprovacao_quando_nao_acertou": _taxa(int(errado["aprovacao"].sum()), len(errado)),
            }
        return saida

    def matriz(linhas: str, colunas: str) -> dict:
        tabela = pd.crosstab(m[linhas], m[colunas])
        return {str(l): {str(c): int(n) for c, n in linha.items() if n} for l, linha in tabela.iterrows()}

    os_dois = m[m["id_objeto_previo"].notna() & m["id_objeto_auditado"].notna()]
    datas = None if objetos_brutos is None or proposicoes is None else objetos_datados(votacoes, resultados.set_index("id_votacao")["publico_em"], objetos_brutos, proposicoes)
    abertura = base["registros_previos"]
    abertura = abertura[abertura["tipo"] == "abertura"].merge(votacoes[["id_votacao", "aberta_em"]], on="id_votacao")
    return {
        "periodo": [str(m["data"].min().date()), str(m["data"].max().date())],
        "linhas": {nome: len(tabela) for nome, tabela in novas.items()},
        "objetos_possiveis": {
            "votacoes_com_objeto": int(possiveis["id_votacao"].nunique()),
            "origem_da_data": {k: int(n) for k, n in possiveis["origem_da_data"].value_counts().items()},
            "descartados_por_serem_posteriores_ao_encerramento": None if datas is None else int(datas["depois_do_encerramento"].sum()),
            "ja_conhecidos_na_abertura": int((possiveis.merge(votacoes[["id_votacao", "aberta_em"]], on="id_votacao").eval("conhecido_em < aberta_em")).sum()),
        },
        "registro_de_abertura": {
            "votacoes_com_registro": int(abertura["id_votacao"].nunique()),
            "lancado_antes_do_primeiro_voto": int((abertura["registrado_em"] < abertura["aberta_em"]).sum()),
            "lancado_do_primeiro_voto_em_diante": int((abertura["registrado_em"] >= abertura["aberta_em"]).sum()),
        },
        "estrutura": estrutura(previo, votacoes),
        "geral": _resumo_de_relacoes(m),
        "so_elegiveis": _resumo_de_relacoes(m[m["elegivel"].astype(bool)]),
        "por_ano": por("ano"),
        "por_metodo": por("metodo_previo"),
        "por_confianca": por("confianca_previo"),
        "por_classe_previa": por("classe_do_objeto_previo"),
        "por_classe_auditada": cobertura_por_classe_auditada(),
        "matriz_de_grupos": matriz("grupo_do_objeto_previo", "grupo_do_objeto_auditado"),
        "matriz_de_classes": matriz("classe_do_objeto_previo", "classe_do_objeto_auditado"),
        "ligacao_com_objeto": {
            "previo_com_objeto": int(m["id_objeto_previo"].notna().sum()),
            "auditado_com_objeto": int(m["id_objeto_auditado"].notna().sum()),
            "os_dois_com_objeto": len(os_dois),
            "mesmo_objeto": int((os_dois["id_objeto_previo"] == os_dois["id_objeto_auditado"]).sum()),
        },
        "auditado": {
            "por_classe": {k: int(n) for k, n in auditado["classe_do_objeto"].value_counts().items()},
            "por_metodo": {k: int(n) for k, n in auditado["metodo"].value_counts().items()},
            "por_confianca": {k: int(n) for k, n in auditado["confianca"].value_counts().items()},
            "conflitos_com_a_abertura": int(auditado["conflito_com_a_abertura"].sum()),
        },
        "aprovacao_por_classe_previa": aprovacao("classe_do_objeto_previo"),
        "aprovacao_por_classe_auditada": aprovacao("classe_do_objeto_auditado"),
        "aprovacao_por_grupo_previo": aprovacao("grupo_do_objeto_previo"),
        "aprovacao_por_grupo_auditado": aprovacao("grupo_do_objeto_auditado"),
        "aprovacao_por_metodo": aprovacao("metodo_previo"),
        "aprovacao_conforme_o_acerto_do_previo": aprovacao_conforme_o_acerto(),
    }


# --------------------------------------------------------------------------
# Amostra para conferência humana
# --------------------------------------------------------------------------

COLUNAS_DA_AMOSTRA = (
    "id_votacao", "data", "ano", "aberta_em", "proposicao_afetada", "estrato",
    "abertura_registrada_em", "abertura_antes_do_primeiro_voto", "texto_da_abertura", "apresentacao_registrada_em", "texto_da_ultima_apresentacao",
    "previo_classe", "previo_subtipo", "previo_objeto", "previo_metodo", "previo_confianca",
    "auditado_classe", "auditado_subtipo", "auditado_objeto", "auditado_metodo", "auditado_confianca",
    "descricao_oficial", "link_da_tramitacao", "link_da_sessao", "link_da_votacao_na_api",
    "conferido_por", "objeto_correto", "observacao",
)


def amostra_para_curadoria(base: dict[str, pd.DataFrame], novas: dict[str, pd.DataFrame], tamanho: int = 150, semente: int = 20261228) -> pd.DataFrame:
    """Amostra estratificada por ano e por classe auditada, para uma pessoa conferir.

    Cada ano recebe a mesma cota. Dentro do ano, as classes auditadas se
    revezam (uma votação de cada, em rodízio) até a cota fechar, de modo que
    classe rara também apareça. As três últimas colunas saem vazias: quem
    confere é que preenche.
    """
    previo, auditado, possiveis = novas["objeto_previo"], novas["objeto_auditado"], novas["objetos_possiveis"]
    _exigir_desenvolvimento(auditado)
    sorteio = np.random.RandomState(semente)
    anos = sorted(auditado["data"].dt.year.unique())
    cota = {ano: tamanho // len(anos) + (1 if i < tamanho % len(anos) else 0) for i, ano in enumerate(anos)}
    escolhidas = []
    for ano in anos:
        do_ano = auditado[auditado["data"].dt.year == ano].sort_values("id_votacao")
        filas = {classe: list(sorteio.permutation(g["id_votacao"].to_numpy())) for classe, g in do_ano.groupby("classe_do_objeto", sort=True)}
        while len([e for e in escolhidas if e[0] == ano]) < cota[ano] and any(filas.values()):
            for classe in sorted(filas):
                if filas[classe] and len([e for e in escolhidas if e[0] == ano]) < cota[ano]:
                    escolhidas.append((ano, classe, filas[classe].pop(0)))
    amostra = pd.DataFrame(escolhidas, columns=["ano", "estrato_classe", "id_votacao"])

    votacoes, resultados, registros = base["votacoes"], base["resultados"], base["registros_previos"]
    titulo = possiveis.drop_duplicates("id_objeto").set_index("id_objeto")["titulo"]

    def objeto(tabela: pd.DataFrame) -> pd.Series:
        ids = tabela.set_index("id_votacao")["id_objeto"]
        return ids.map(lambda i: "" if pd.isna(i) else f"{titulo.get(i, '')} (id {int(i)})".strip())

    a = amostra.merge(votacoes[["id_votacao", "data", "aberta_em", "id_proposicao", "tipo_proposicao", "id_evento"]], on="id_votacao")
    a = a.merge(resultados[["id_votacao", "descricao"]], on="id_votacao")
    for tipo, prefixo in (("abertura", "abertura"), ("apresentacao", "apresentacao")):
        r = registros[registros["tipo"] == tipo].set_index("id_votacao")
        a[f"{prefixo}_registrada_em"] = pd.Series(r["registrado_em"].reindex(a["id_votacao"]).to_numpy(), index=a.index).astype("datetime64[s]")
        a[f"texto_{prefixo}"] = pd.Series(r["texto"].reindex(a["id_votacao"]).to_numpy(), index=a.index).astype("string")
    p, q = previo.set_index("id_votacao"), auditado.set_index("id_votacao")
    objeto_previo, objeto_auditado = objeto(previo), objeto(auditado)
    saida = pd.DataFrame(
        {
            "id_votacao": a["id_votacao"],
            "data": a["data"].dt.strftime("%Y-%m-%d"),
            "ano": a["ano"],
            "aberta_em": a["aberta_em"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "proposicao_afetada": a["tipo_proposicao"].fillna("") + " (id " + a["id_proposicao"].astype("string").fillna("") + ")",
            "estrato": a["ano"].astype(str) + " / " + a["estrato_classe"],
            "abertura_registrada_em": a["abertura_registrada_em"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "abertura_antes_do_primeiro_voto": (a["abertura_registrada_em"] < a["aberta_em"]).map({True: "sim", False: "não"}).where(a["abertura_registrada_em"].notna(), ""),
            "texto_da_abertura": a["texto_abertura"],
            "apresentacao_registrada_em": a["apresentacao_registrada_em"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            "texto_da_ultima_apresentacao": a["texto_apresentacao"].str.slice(0, 400),
            "previo_classe": a["id_votacao"].map(p["classe_do_objeto"]),
            "previo_subtipo": a["id_votacao"].map(p["subtipo"]),
            "previo_objeto": a["id_votacao"].map(objeto_previo),
            "previo_metodo": a["id_votacao"].map(p["metodo"]),
            "previo_confianca": a["id_votacao"].map(p["confianca"]),
            "auditado_classe": a["id_votacao"].map(q["classe_do_objeto"]),
            "auditado_subtipo": a["id_votacao"].map(q["subtipo"]),
            "auditado_objeto": a["id_votacao"].map(objeto_auditado),
            "auditado_metodo": a["id_votacao"].map(q["metodo"]),
            "auditado_confianca": a["id_votacao"].map(q["confianca"]),
            "descricao_oficial": a["descricao"],
            "link_da_tramitacao": "https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=" + a["id_proposicao"].astype("string"),
            "link_da_sessao": "https://www.camara.leg.br/evento-legislativo/" + a["id_evento"].astype("string"),
            "link_da_votacao_na_api": "https://dadosabertos.camara.leg.br/api/v2/votacoes/" + a["id_votacao"],
            "conferido_por": "",
            "objeto_correto": "",
            "observacao": "",
        }
    )
    for coluna in saida.columns:
        if saida[coluna].dtype != object and not pd.api.types.is_integer_dtype(saida[coluna].dtype):
            saida[coluna] = saida[coluna].astype("string")
        if not pd.api.types.is_integer_dtype(saida[coluna].dtype):
            saida[coluna] = saida[coluna].fillna("").map(lambda t: re.sub(r"\s+", " ", t).strip() if isinstance(t, str) else t)
    return saida[list(COLUNAS_DA_AMOSTRA)].sort_values(["ano", "data", "aberta_em", "id_votacao"]).reset_index(drop=True)


# --------------------------------------------------------------------------
# Linha de comando: reproduz as medidas da nota e a amostra de curadoria
# --------------------------------------------------------------------------


TABELAS_QUE_ENTRAM = ("votacoes", "resultados", "registros_previos")


def base_de_desenvolvimento(pasta_canonica: Path) -> dict[str, pd.DataFrame]:
    """Lê do período de desenvolvimento só as três tabelas canônicas que este módulo usa. O nome da pasta é o da captura."""
    from . import lacre  # importação tardia: `lacre` usa `canonico`, que usa este módulo

    lacre.exigir_captura_de_desenvolvimento(Path(pasta_canonica).resolve().name)
    return lacre.exigir_desenvolvimento({nome: pd.read_parquet(Path(pasta_canonica) / "desenvolvimento" / f"{nome}.parquet") for nome in TABELAS_QUE_ENTRAM})


def _principal(argumentos: list[str]) -> int:
    """`python -m lab.objetos <pasta bruta> <pasta canônica> [amostra.csv]`

    Lê só o período de desenvolvimento, monta as três tabelas em memória,
    imprime as medidas em JSON e, se pedido, grava a amostra de curadoria.
    """
    if len(argumentos) not in (2, 3):
        print(_principal.__doc__)
        return 2
    pasta_bruta, pasta_canonica = Path(argumentos[0]), Path(argumentos[1])
    base = base_de_desenvolvimento(pasta_canonica)
    novas = construir(pasta_bruta, base)
    com_prefixo = construir(pasta_bruta, base, usar_prefixo_do_id=True)
    saida = {
        "padrao": medidas(base, novas, ler_objetos_brutos(pasta_bruta), ler_proposicoes(pasta_bruta)),
        # variante que depende de decisão do coordenador: o prefixo do id da votação como evidência
        "com_prefixo_do_id": medidas(base, com_prefixo),
    }
    print(json.dumps(saida, ensure_ascii=False, indent=1))
    if len(argumentos) == 3:
        destino = Path(argumentos[2])
        destino.parent.mkdir(parents=True, exist_ok=True)
        amostra_para_curadoria(base, novas).to_csv(destino, index=False, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(_principal(sys.argv[1:]))
