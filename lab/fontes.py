"""Catálogo das fontes públicas usadas pela base.

Tudo vem do portal Dados Abertos da Câmara dos Deputados. Os arquivos anuais são
a fonte histórica (decisão D-001); a API entra só onde não há arquivo: o
histórico de exercício e de partido de cada deputado.

Anos e legislaturas dependem da captura, e não do relógio da máquina: refazer
hoje a base de uma captura antiga tem de dar o mesmo resultado. Quem trabalha
com uma captura chama `definir_captura` antes de qualquer outra coisa. Sem a
chamada vale o estado da captura de referência (2019 a 2026; 56 e 57).
"""
from __future__ import annotations

import re
from datetime import date

ARQUIVOS = "https://dadosabertos.camara.leg.br/arquivos"
API = "https://dadosabertos.camara.leg.br/api/v2"

ANO_INICIAL = 2019  # decisão D-002: legislaturas 56 e 57
_PRIMEIRA_LEGISLATURA = 56
_ANO_FINAL_MINIMO, _LEGISLATURA_FINAL_MINIMA = 2026, 57

# Ajustados por `definir_captura`. Use sempre como `fontes.ANO_FINAL` e
# `fontes.LEGISLATURAS`, na hora da chamada: valor copiado na importação fica velho.
ANO_FINAL = _ANO_FINAL_MINIMO
LEGISLATURAS = tuple(range(_PRIMEIRA_LEGISLATURA, _LEGISLATURA_FINAL_MINIMA + 1))

# Conjuntos com um arquivo por ano.
ANUAIS = (
    "votacoes",
    "votacoesVotos",
    "votacoesOrientacoes",
    "votacoesObjetos",
    "votacoesProposicoes",
    "eventos",
    "eventosPresencaDeputados",
)

# Conjuntos com um arquivo único.
UNICOS = ("deputados", "legislaturas")


def legislatura_do_dia(dia: str) -> int:
    """Legislatura em curso no dia (AAAA-MM-DD). Cada uma dura 4 anos, a partir de 01/02/2019 (a 56ª).

    É a regra, e não o arquivo `legislaturas.csv`, porque o catálogo precisa
    dela antes de haver arquivo baixado. Dia anterior a 2019 conta como da 56ª.
    """
    d = date.fromisoformat(dia)
    return max(_PRIMEIRA_LEGISLATURA, _PRIMEIRA_LEGISLATURA + (d.year - 2019 - (d.month < 2)) // 4)


def inicio_da_legislatura(legislatura: int) -> str:
    return f"{2019 + 4 * (legislatura - _PRIMEIRA_LEGISLATURA)}-02-01"


def legislatura_nova(legislatura: int) -> bool:
    """Posterior às da captura de referência."""
    return legislatura > _LEGISLATURA_FINAL_MINIMA


def _periodo(captura: str) -> tuple[int, tuple[int, ...]]:
    """(ano final, legislaturas) que valem para uma captura."""
    dia = captura[:10]
    ultima = max(_LEGISLATURA_FINAL_MINIMA, legislatura_do_dia(dia))
    return max(_ANO_FINAL_MINIMO, int(dia[:4])), tuple(range(_PRIMEIRA_LEGISLATURA, ultima + 1))


def definir_captura(captura: str) -> None:
    """Ajusta `ANO_FINAL` e `LEGISLATURAS` ao dia da captura (AAAA-MM-DD, com ou sem sufixo)."""
    global ANO_FINAL, LEGISLATURAS
    ANO_FINAL, LEGISLATURAS = _periodo(captura)


def conferir_captura(captura: str) -> None:
    """Recusa seguir com anos e legislaturas de outra captura: as linhas do ano novo sumiriam em silêncio.

    Aceita o nome da captura ou o da pasta bruta, que começa pela data.
    """
    if not re.match(r"\d{4}-\d{2}-\d{2}", captura):
        raise ValueError(f"o nome precisa começar pela data da captura (AAAA-MM-DD): {captura}")
    if (ANO_FINAL, LEGISLATURAS) != _periodo(captura):
        raise RuntimeError(f"anos até {ANO_FINAL} e legislaturas {LEGISLATURAS} não são os da captura {captura}: chame fontes.definir_captura antes")


def pode_faltar(nome: str) -> bool:
    """O arquivo pode ainda não existir na fonte: é do ano ou da legislatura que acaba de começar.

    Só o ano e a legislatura mais novos, e só a partir de 2027 e da 58ª: a
    falta de qualquer outro arquivo é erro.
    """
    ano, legislatura = re.search(r"-(\d{4})\.csv$", nome), re.search(r"-L(\d+)\.csv$", nome)
    if ano:
        return _ANO_FINAL_MINIMO < int(ano.group(1)) == ANO_FINAL
    return bool(legislatura) and legislatura_nova(int(legislatura.group(1))) and int(legislatura.group(1)) == max(LEGISLATURAS)


def anos() -> range:
    return range(ANO_INICIAL, ANO_FINAL + 1)


def url_anual(conjunto: str, ano: int) -> str:
    return f"{ARQUIVOS}/{conjunto}/csv/{conjunto}-{ano}.csv"


def url_unico(conjunto: str) -> str:
    return f"{ARQUIVOS}/{conjunto}/csv/{conjunto}.csv"


def url_historico(id_deputado: int | str) -> str:
    return f"{API}/deputados/{id_deputado}/historico"


def lista_de_arquivos() -> list[tuple[str, str]]:
    """Pares (nome do arquivo local, URL) de todos os arquivos CSV da base."""
    itens = [(f"{c}.csv", url_unico(c)) for c in UNICOS]
    for conjunto in ANUAIS:
        for ano in anos():
            itens.append((f"{conjunto}-{ano}.csv", url_anual(conjunto, ano)))
    return itens
