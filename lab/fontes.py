"""Catálogo das fontes públicas usadas pela base.

Tudo vem do portal Dados Abertos da Câmara dos Deputados. Os arquivos anuais são
a fonte histórica (decisão D-001); a API entra só onde não há arquivo: o
histórico de exercício e de partido de cada deputado.
"""
from __future__ import annotations

ARQUIVOS = "https://dadosabertos.camara.leg.br/arquivos"
API = "https://dadosabertos.camara.leg.br/api/v2"

ANO_INICIAL = 2019  # decisão D-002: legislaturas 56 e 57
ANO_FINAL = 2026
LEGISLATURAS = (56, 57)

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
