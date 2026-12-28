"""Contrato temporal: horizontes, corte e a visão "até o corte".

Regra única: uma linha só existe para a previsão se `publico_em` for
estritamente anterior ao instante de corte. Código de variável e de modelo
recebe uma `Visao`, nunca as tabelas inteiras.

Horizontes (protocolo, seção 3):

- H1, véspera: corte à 0h do dia da sessão.
- H2, abertura: corte no instante do primeiro voto da votação.
- H3, com orientação: o corte de H2 mais a orientação das bancadas para a
  própria votação.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import contratos

HORIZONTES = ("H1", "H2", "H3")

# Nessas entregas a coluna `publico_em` não vai junto: para a própria votação ela é o
# encerramento, que ainda não aconteceu (e a duração de uma votação diz algo do desfecho).
# Tabelas de que a visão entrega, à parte, linhas da PRÓPRIA votação: a orientação (só
# em H3) e o que já estava registrado sobre ela antes do corte. A coluna ao lado é o
# relógio que decide se a linha da própria votação já existia.
PROPRIAS = {"orientacoes": None, "orientacao_por_partido": None, "registros_previos": "registrado_em", "objeto_previo": "evidencia_em", "objetos_possiveis": "conhecido_em"}

# O que a visão diz sobre a própria votação, por horizonte (protocolo, seção 3).
# Em H1 só a premissa: dia, proposição afetada e tipo dela. O que só se conhece
# quando a votação abre (sessão, horário, posição no dia) entra em H2 e H3.
_USOS_DO_ALVO = {"H1": ("chave", "premissa"), "H2": ("chave", "premissa", "abertura"), "H3": ("chave", "premissa", "abertura")}


def colunas_do_alvo(horizonte: str) -> list[str]:
    return [c.nome for c in contratos.VOTACOES.colunas if c.uso in _USOS_DO_ALVO[horizonte]]


def colunas_visiveis(nome: str) -> list[str]:
    """Colunas que a visão entrega: todas, menos as de auditoria."""
    return [c.nome for c in contratos.POR_NOME[nome].colunas if c.uso != "auditoria"]


class ErroDeHorizonte(Exception):
    """Pedido de informação que o horizonte não permite."""


def instante_de_corte(data: pd.Timestamp, aberta_em: pd.Timestamp, horizonte: str) -> pd.Timestamp:
    if horizonte not in HORIZONTES:
        raise ErroDeHorizonte(f"horizonte desconhecido: {horizonte}")
    if horizonte == "H1":
        # 0h do dia da sessão. Se algum voto tiver horário anterior a isso, vale o dia do voto.
        return min(pd.Timestamp(data).normalize(), pd.Timestamp(aberta_em).normalize())
    return pd.Timestamp(aberta_em)


def intervalos_de_exercicio(eventos: pd.DataFrame) -> pd.DataFrame:
    """Transforma eventos de mandato em intervalos [inicio, fim) de exercício.

    Um intervalo começa em um evento com situação "Exercício" e termina no
    evento seguinte, do mesmo deputado e da mesma legislatura, que traga outra
    situação. Eventos sem situação (troca de nome ou partido) não mudam o estado.
    Intervalo ainda aberto fica com `fim` vazio.
    """
    com_estado = eventos[eventos["situacao"].notna()].sort_values(["id_deputado", "legislatura", "quando", "sequencia"])
    em_exercicio = (com_estado["situacao"].astype(object) == "Exercício").to_numpy(dtype=bool)
    deputado = com_estado["id_deputado"].to_numpy()
    legislatura = com_estado["legislatura"].to_numpy(dtype="int64")
    # Um trecho novo começa quando muda o deputado, a legislatura ou o estado.
    mudou = np.ones(len(com_estado), dtype=bool)
    mudou[1:] = (deputado[1:] != deputado[:-1]) | (legislatura[1:] != legislatura[:-1]) | (em_exercicio[1:] != em_exercicio[:-1])
    com_estado = com_estado.assign(em_exercicio=em_exercicio, trecho=np.cumsum(mudou))
    trechos = com_estado.groupby(["id_deputado", "legislatura", "trecho"], as_index=False).agg(inicio=("quando", "min"), em_exercicio=("em_exercicio", "first"), condicao=("condicao", "first"))
    trechos["fim"] = trechos.groupby(["id_deputado", "legislatura"])["inicio"].shift(-1)
    intervalos = trechos[trechos["em_exercicio"]]
    return intervalos[["id_deputado", "legislatura", "inicio", "fim", "condicao"]].reset_index(drop=True)


def em_exercicio_em(intervalos: pd.DataFrame, instante: pd.Timestamp) -> np.ndarray:
    """Ids dos deputados em exercício no instante dado."""
    instante = pd.Timestamp(instante)
    dentro = (intervalos["inicio"] < instante) & (intervalos["fim"].isna() | (intervalos["fim"] >= instante))
    return np.unique(intervalos.loc[dentro, "id_deputado"].to_numpy())


def partido_em(eventos: pd.DataFrame) -> pd.Series:
    """Último partido conhecido de cada deputado, dados os eventos recebidos."""
    com_partido = eventos[eventos["partido"].notna()].sort_values(["id_deputado", "quando", "sequencia"])
    return com_partido.groupby("id_deputado")["partido"].last()


@dataclass(frozen=True)
class Visao:
    """O que era público no instante de corte de uma votação, em um horizonte."""

    alvo: dict  # o que a premissa dá sobre a votação a prever
    horizonte: str
    instante: pd.Timestamp
    _base: "Base"

    def tabela(self, nome: str) -> pd.DataFrame:
        """Linhas da tabela com `publico_em` estritamente anterior ao corte."""
        return self._base.ate(nome, self.instante)

    def orientacoes_da_votacao(self) -> pd.DataFrame:
        """Orientações das bancadas para a própria votação. Só existe em H3."""
        if self.horizonte != "H3":
            raise ErroDeHorizonte("a orientação da própria votação só entra no horizonte H3")
        return self._base.da_votacao("orientacoes", self.alvo["id_votacao"]).drop(columns="publico_em")

    def orientacao_por_partido_da_votacao(self) -> pd.DataFrame:
        if self.horizonte != "H3":
            raise ErroDeHorizonte("a orientação da própria votação só entra no horizonte H3")
        return self._base.da_votacao("orientacao_por_partido", self.alvo["id_votacao"]).drop(columns="publico_em")

    def registros_previos_da_votacao(self) -> pd.DataFrame:
        """Registros oficiais da própria votação lançados antes do corte (abertura, última apresentação).

        Vale em todos os horizontes: em H1 só aparecem os lançados antes do dia.
        """
        da_votacao = self._base.da_votacao("registros_previos", self.alvo["id_votacao"])
        return da_votacao[da_votacao["registrado_em"] < self.instante].drop(columns="publico_em")

    def objeto_previo_da_votacao(self) -> pd.DataFrame:
        """O objeto da própria votação, identificado só com registros anteriores ao corte.

        Vem vazio quando a evidência usada na identificação não é toda anterior ao corte.
        """
        da_votacao = self._base.da_votacao("objeto_previo", self.alvo["id_votacao"])
        return da_votacao[da_votacao["evidencia_em"] < self.instante].drop(columns="publico_em")

    def objetos_possiveis_da_votacao(self) -> pd.DataFrame:
        """Objetos possíveis da própria votação que já existiam antes do corte."""
        da_votacao = self._base.da_votacao("objetos_possiveis", self.alvo["id_votacao"])
        return da_votacao[da_votacao["conhecido_em"] < self.instante].drop(columns="publico_em")

    def em_exercicio(self) -> np.ndarray:
        """Deputados em exercício no corte, segundo os eventos já públicos."""
        return em_exercicio_em(intervalos_de_exercicio(self.tabela("eventos_de_mandato")), self.instante)


class Base:
    """Tabelas canônicas ordenadas por `publico_em`, com acesso só por corte.

    Duas coisas saem na construção, para que nenhuma regra ou modelo precise
    lembrar delas: as colunas de auditoria e tudo que pertence a votação não
    elegível (protocolo, seção 2).
    """

    def __init__(self, tabelas: dict[str, pd.DataFrame]):
        self._tabelas: dict[str, pd.DataFrame] = {}
        self._relogio: dict[str, np.ndarray] = {}
        # O que a visão entrega sobre a PRÓPRIA votação (orientação em H3, registros
        # prévios) não pode depender de ela ser elegível: isso só se sabe depois do voto.
        self._proprias: dict[str, pd.DataFrame] = {}
        resultados = tabelas["resultados"]
        fora = set(resultados.loc[~resultados["elegivel"].astype(bool), "id_votacao"])
        for nome in contratos.COM_DATA_PUBLICA:
            tabela = tabelas[nome]
            if tabela["publico_em"].isna().any():
                raise ValueError(f"{nome}: há linha sem publico_em")
            if nome in PROPRIAS:
                self._proprias[nome] = tabela[colunas_visiveis(nome)].sort_values("publico_em", kind="stable").reset_index(drop=True)
            if "id_votacao" in tabela.columns and fora:
                tabela = tabela[~tabela["id_votacao"].isin(fora)]
            tabela = tabela[colunas_visiveis(nome)].sort_values("publico_em", kind="stable").reset_index(drop=True)
            self._tabelas[nome] = tabela
            self._relogio[nome] = tabela["publico_em"].to_numpy(dtype="datetime64[s]")
        self.votacoes = tabelas["votacoes"].sort_values(["data", "aberta_em", "id_votacao"]).reset_index(drop=True)
        self._por_id = self.votacoes.set_index("id_votacao")
        self._indice_da_votacao: dict[str, dict] = {}

    def ate(self, nome: str, instante: pd.Timestamp) -> pd.DataFrame:
        """Prefixo da tabela: tudo que ficou público antes de `instante` (estrito)."""
        if nome not in self._tabelas:
            raise KeyError(f"tabela sem data pública ou inexistente: {nome}")
        corte = np.datetime64(pd.Timestamp(instante), "s")
        quantas = int(np.searchsorted(self._relogio[nome], corte, side="left"))
        return self._tabelas[nome].iloc[:quantas]

    def da_votacao(self, nome: str, id_votacao: str) -> pd.DataFrame:
        """Linhas da própria votação, seja ela elegível ou não."""
        if nome not in self._indice_da_votacao:
            self._indice_da_votacao[nome] = self._proprias[nome].groupby("id_votacao", sort=False).indices
        posicoes = self._indice_da_votacao[nome].get(id_votacao, np.array([], dtype=int))
        return self._proprias[nome].iloc[posicoes]

    def visao(self, id_votacao: str, horizonte: str) -> Visao:
        linha = self._por_id.loc[id_votacao]
        instante = instante_de_corte(linha["data"], linha["aberta_em"], horizonte)
        alvo = {"id_votacao": id_votacao, **{c: linha[c] for c in colunas_do_alvo(horizonte) if c != "id_votacao"}}
        return Visao(alvo=alvo, horizonte=horizonte, instante=instante, _base=self)
