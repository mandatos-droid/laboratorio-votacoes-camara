"""O alvo de participação: as regras P1 a P5, as previsões delas e a medida (protocolo 2.0, seção 4.1).

    python -m lab participacao    ->    relatorios/regras-de-participacao.json

A linha é cada deputado em exercício no corte de cada votação elegível. O desfecho é 1 se ele registrou
Sim ou Não, e 0 em qualquer outro caso: Abstenção, Obstrução, Artigo 17 ou nenhum registro. As formas e
os nomes são os do bloco "Alvo de participação" de `lab/contrato_do_laboratorio.py`.

As regras só leem a tabela de variáveis, que `lab/variaveis.py` faz pela visão de cada votação. O
desfecho entra por `rodada.desfechos`, em dois pontos: nas votações de treino, para contar os grupos; e
nas de teste, em `rodar`, depois de todas as previsões existirem.

Para medir, a tabela é levada à forma do voto (`na_forma_do_voto`), e valem as funções de `lab/medidas.py`
sem mudança. Por isso os nomes das medidas são os do voto; `COMO_LER` diz o que eles querem dizer aqui.

Leituras que o contrato não fecha, feitas aqui antes de qualquer medida em dado real:

- **Faixa.** Inclui o limite de baixo e exclui o de cima; a última inclui o 1. O valor é arredondado na
  nona casa antes de escolher a faixa, como na regra 8, para quem está no limite cair do lado certo.
- **Valor que o contrato dos modelos não prevê** em uma das três variáveis é erro, e não grupo novo.
- **Obstrução em H3.** O protocolo pede que as linhas em que o partido orientou Obstrução sejam lidas à
  parte. Elas saem em `partido_em_obstrucao`, por regra, e não valem para o ganho.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from . import ciclo, medidas, placar_das_regras, rodada, variaveis
from .ciclo import LINHA
from .contrato_do_laboratorio import (
    DESCIDA_DA_PARTICIPACAO,
    FAIXAS_DA_P2,
    FAIXAS_DA_P3,
    NOME_DA_REGRA_DE_PARTICIPACAO,
    P_REGISTRA,
    PASTA_DAS_REGRAS_DE_PARTICIPACAO,
    REGRAS_DE_PARTICIPACAO_POR_HORIZONTE,
)
from .contrato_dos_modelos import PASTA_DAS_VARIAVEIS
from .previsao import PASTA_DAS_PREVISOES, RODADAS, SEM_SINAL, VOTOS_DO_ALVO, Rodada
from .tempo import HORIZONTES, Base

COLUNAS = tuple(P_REGISTRA if c == "p_sim" else c for c in rodada.COLUNAS)
REGISTROU, NAO_REGISTROU, PRIMEIRA_DO_DIA = "registrou", "nao_registrou", "primeira_do_dia"
SEM_HISTORICO = "sem_historico"
OBSTRUCAO = "obstrucao"
# O que cada valor das variáveis quer dizer para as regras. Os valores são os do contrato dos modelos.
ULTIMA_DO_DIA = {"Sim": REGISTROU, "Não": REGISTROU, "outro": NAO_REGISTROU, "sem_voto": NAO_REGISTROU, "nenhuma": PRIMEIRA_DO_DIA}
ORIENTACAO = {"Sim": "sim_ou_nao", "Não": "sim_ou_nao", "Obstrução": OBSTRUCAO, "Liberado": "liberado", "nenhuma": "nenhuma"}
VARIAVEIS_DAS_REGRAS = {"H1": ("dep_participacao",), "H2": ("dep_participacao", "dep_ultimo_voto_no_dia"), "H3": ("dep_participacao", "dep_ultimo_voto_no_dia", "orientacao_do_partido")}
COMO_LER = "as medidas têm os nomes das do voto: `votos` são linhas (deputado em exercício em uma votação), `taxa_de_sim` é a taxa de registro, e `sim` é ter registrado Sim ou Não"


def nome_da_regra(numero: int) -> str:
    return NOME_DA_REGRA_DE_PARTICIPACAO.format(numero=numero)


# ---------------------------------------------------------------------------------------
# Grupos
# ---------------------------------------------------------------------------------------


def _em_faixas(valores: pd.Series, faixas: int, sem_valor: str | None) -> np.ndarray:
    """O rótulo da faixa de cada parcela, em `faixas` iguais de 0 a 1; `sem_valor` onde ela não existe."""
    p = valores.to_numpy(dtype="float64")
    ausente = np.isnan(p)
    if ((p < 0) | (p > 1)).any():
        raise ValueError(f"{valores.name}: há parcela fora de 0 a 1")
    casa = lambda n: f"{n / faixas:.1f}".replace(".", ",")
    rotulos = np.array([f"participação {casa(n)} a {casa(n + 1)}" for n in range(faixas)] + [sem_valor], dtype=object)
    numero = np.minimum(np.floor(np.round(np.where(ausente, 0, p) * faixas, 9)), faixas - 1).astype(int)
    return rotulos[np.where(ausente, faixas, numero)]


def _traduzir(valores: pd.Series, traducao: dict[str, str]) -> np.ndarray:
    saida = valores.astype(object).map(traducao)
    if saida.isna().any():
        raise ValueError(f"{valores.name}: valor fora do contrato: {sorted(map(str, valores[saida.isna()].unique()))}")
    return saida.to_numpy(dtype=object)


def grupos(tabela: pd.DataFrame, horizonte: str) -> pd.DataFrame:
    """O grupo de cada linha em cada regra do horizonte, uma coluna por número. `SEM_SINAL` onde a regra não responde."""
    historico = tabela["dep_participacao"]
    colunas = {1: np.full(len(tabela), "todos", dtype=object), 2: _em_faixas(historico, FAIXAS_DA_P2, SEM_SINAL)}
    if horizonte != "H1":
        ultima = _traduzir(tabela["dep_ultimo_voto_no_dia"], ULTIMA_DO_DIA)
        faixas_da_p3 = _em_faixas(historico, FAIXAS_DA_P3, SEM_HISTORICO)
        colunas[3] = np.where(ultima == PRIMEIRA_DO_DIA, SEM_SINAL, ultima + " | " + faixas_da_p3)
    if horizonte == "H3":
        colunas[4] = _traduzir(tabela["orientacao_do_partido"], ORIENTACAO) + " | " + ultima
        colunas[5] = colunas[4] + " | " + faixas_da_p3
    return pd.DataFrame({n: colunas[n] for n in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[horizonte]}, index=tabela.index, dtype=object)


# ---------------------------------------------------------------------------------------
# Contagem no treino e previsão
# ---------------------------------------------------------------------------------------


def linhas_do_periodo(base: Base, tabela: pd.DataFrame, periodo: tuple[str, str], horizonte: str) -> pd.DataFrame:
    """As linhas da tabela de variáveis nas votações elegíveis do período, em ordem, só com o que as regras leem."""
    ids = rodada.votacoes_do_periodo(base, periodo)
    if not ids:
        raise ValueError(f"não há votação elegível de {periodo[0]} a {periodo[1]}")
    linhas = tabela.loc[tabela["id_votacao"].isin(ids), [*LINHA, *VARIAVEIS_DAS_REGRAS[horizonte]]]
    faltam = set(ids) - set(linhas["id_votacao"])
    if faltam:
        raise ValueError(f"{horizonte}, de {periodo[0]} a {periodo[1]}: {len(faltam)} votação(ões) sem variáveis")
    return linhas.sort_values(LINHA).reset_index(drop=True)


def votos_das_linhas(base: Base, linhas: pd.DataFrame) -> pd.Series:
    """O voto de cada linha, como está na tabela de votos, na mesma ordem. Vazio em quem não tem linha de voto."""
    votos = rodada.desfechos(base, linhas["id_votacao"].unique()).astype({"id_deputado": "int64"})
    return linhas[LINHA].merge(votos, on=LINHA, how="left", validate="one_to_one")["voto"]


def registrou(voto: pd.Series) -> np.ndarray:
    """O desfecho: 1 em Sim ou Não, 0 em todo o resto, inclusive em quem não tem voto."""
    return voto.isin(VOTOS_DO_ALVO).to_numpy().astype(int)


def contar(dos_grupos: pd.DataFrame, desfecho: np.ndarray) -> pd.DataFrame:
    """Registros e não registros de cada grupo no treino, na forma de `rodada.contar_grupos`: `sim` é ter registrado."""
    partes = {}
    for numero in dos_grupos:
        conta = pd.Series(desfecho).groupby(dos_grupos[numero].to_numpy(dtype=object)).agg(["sum", "size"])  # a linha sem sinal fica fora
        partes[numero] = pd.DataFrame({"sim": conta["sum"], "nao": conta["size"] - conta["sum"]})
    contagem = pd.concat(partes, names=["regra", "grupo"])
    contagem["p_sim"] = (contagem["sim"] + 1) / (contagem["sim"] + contagem["nao"] + 2)
    return contagem


def prever(base: Base, tabela: pd.DataFrame, r: Rodada, horizonte: str) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    """Conta os grupos no treino e prevê o teste. Não lê o desfecho de votação de teste nenhuma.

    Devolve as linhas do teste (votação e deputado) e, para cada regra e nas mesmas linhas, a
    probabilidade, o grupo e a regra que de fato respondeu.
    """
    if pd.Timestamp(r.treino[1]) >= pd.Timestamp(r.teste[0]):
        raise ValueError("o treino tem de terminar antes do primeiro dia do teste")
    treino, teste = (linhas_do_periodo(base, tabela, periodo, horizonte) for periodo in (r.treino, r.teste))
    contagem = contar(grupos(treino, horizonte), registrou(votos_das_linhas(base, treino)))
    descida = {n: DESCIDA_DA_PARTICIPACAO[n] for n in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[horizonte]}
    respostas = rodada.descer(grupos(teste, horizonte), contagem, descida)
    return teste[LINHA], {nome_da_regra(n): t.rename(columns={"p_sim": P_REGISTRA}).astype({"grupo": "str", "regra_que_valeu": "int64"}) for n, t in respostas.items()}


def rodar(base: Base, tabela: pd.DataFrame, r: Rodada, horizonte: str, do_voto: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """As previsões de cada regra P, com desfecho e recortes. `do_voto` são as da regra 1 do voto, de onde vêm os recortes.

    As linhas das variáveis, as das previsões do voto e as votações de teste têm de ser as mesmas, e o voto
    das previsões tem de ser o da base.
    """
    linhas, respostas = prever(base, tabela, r, horizonte)
    do_voto = do_voto.sort_values(LINHA).reset_index(drop=True)
    if not all(np.array_equal(linhas[c].to_numpy(), do_voto[c].to_numpy()) for c in LINHA):
        raise ValueError(f"rodada {r.numero}, {horizonte}: as variáveis e as previsões do voto não têm as mesmas linhas")
    # Só daqui em diante há desfecho de teste: todas as previsões já existem.
    if not votos_das_linhas(base, linhas).fillna("").astype(object).equals(do_voto["voto"].fillna("").astype(object)):
        raise ValueError(f"rodada {r.numero}, {horizonte}: o voto das previsões gravadas não é o da base; rode `make regras`")
    saida = {}
    for nome, resposta in respostas.items():
        montada = ciclo.montar_previsoes(nome, resposta[P_REGISTRA].to_numpy(), do_voto).rename(columns={"p_sim": P_REGISTRA})
        saida[nome] = montada.assign(grupo=resposta["grupo"], regra_que_valeu=resposta["regra_que_valeu"])
    return saida


# ---------------------------------------------------------------------------------------
# Medida
# ---------------------------------------------------------------------------------------


def na_forma_do_voto(previsoes: pd.DataFrame) -> pd.DataFrame:
    """A tabela como `lab/medidas.py` a espera: `p_sim` é a probabilidade de registrar, e `voto` é "Sim" em quem registrou."""
    return previsoes.rename(columns={P_REGISTRA: "p_sim"}).assign(voto=np.where(registrou(previsoes["voto"]) == 1, "Sim", "Não"))


def na_forma_da_participacao(previsoes: pd.DataFrame, voto: pd.Series) -> pd.DataFrame:
    """O caminho de volta, para gravar: `voto` é o da tabela de votos, linha a linha."""
    return previsoes.rename(columns={"p_sim": P_REGISTRA}).assign(voto=voto.to_numpy())[list(COLUNAS)]


def resumo(tabela: pd.DataFrame) -> dict:
    """`medidas.resumo` sem divergência, placar e votações disputadas, que não têm sentido aqui. Recebe a forma do voto."""
    alvo = medidas.alvo_voto(tabela)
    if len(alvo) != len(tabela):
        raise ValueError("a tabela não está na forma do voto: há linha sem Sim ou Não")
    return {
        "metodo": str(tabela["metodo"].iloc[0]),
        "horizonte": str(tabela["horizonte"].iloc[0]),
        "linhas": len(tabela),
        "geral": medidas.medir(tabela),
        "curva_de_calibracao": medidas.curva_de_calibracao(alvo["p_sim"], alvo["sim"]),
        "recortes": medidas.recortes(tabela),
        "reamostragem": {"unidade": "dia", "reamostragens": medidas.REAMOSTRAGENS, "semente": medidas.SEMENTE},
    }


def medir_horizonte(base: Base, tabela: pd.DataFrame, r: Rodada, horizonte: str, do_voto: pd.DataFrame) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Medidas de cada regra P e a comparação de cada uma com a melhor, como em `placar_das_regras.medir_horizonte`."""
    previsoes = rodar(base, tabela, r, horizonte, do_voto)
    tabelas = {nome: na_forma_do_voto(t) for nome, t in previsoes.items()}
    perdas = {nome: ciclo._log_loss(t) for nome, t in tabelas.items()}
    melhor = min(perdas, key=lambda nome: (perdas[nome], nome))
    uma = tabelas[melhor]
    saida = {
        "treino": list(r.treino),
        "teste": list(r.teste),
        "votacoes_de_teste": int(uma["id_votacao"].nunique()),
        "linhas_de_teste": len(uma),
        "taxa_de_registro": round(float((uma["voto"] == "Sim").mean()), medidas.CASAS),
        "melhor_regra": melhor,
        "regras": {},
    }
    em_obstrucao = None
    if horizonte == "H3":  # pela variável, e não pelo grupo da previsão: quem desceu de regra tem outro grupo
        em_obstrucao = _traduzir(linhas_do_periodo(base, tabela, r.teste, horizonte)["orientacao_do_partido"], ORIENTACAO) == OBSTRUCAO
    for nome, dela in tabelas.items():
        medida = resumo(dela)
        resposta = dela["regra_que_valeu"].value_counts().sort_index()
        medida["quem_respondeu"] = {nome_da_regra(int(numero)): int(n) for numero, n in resposta.items()}
        if nome != melhor:
            # A comparação é pareada por dia de votação: com um dia só não há intervalo.
            medida["contra_a_melhor"] = medidas.comparar(dela, tabelas[melhor]) if dela["dia"].nunique() >= 2 else None
        if em_obstrucao is not None:
            medida["partido_em_obstrucao"] = {"vale_para_o_ganho": False, "medidas": medidas.medir(dela[em_obstrucao]) if em_obstrucao.any() else None}
        saida["regras"][nome] = medida
    return saida, previsoes


def medir(captura: str, raiz: Path | str = ".", rodadas: Sequence[Rodada] = RODADAS, horizontes: Sequence[str] = HORIZONTES) -> dict:
    """Mede as regras P nas rodadas e horizontes e grava as previsões. Recusa captura de 2027 em diante."""
    raiz = Path(raiz)
    base = Base(placar_das_regras.tabelas_de_desenvolvimento(captura, raiz / "dados/canonico"))
    pasta = raiz / PASTA_DAS_PREVISOES
    saida: dict = {"alvo": "participacao", "captura": captura, "como_ler": COMO_LER, "rodadas": {f"rodada-{r.numero}": {} for r in rodadas}}
    for horizonte in horizontes:  # por fora, para ler a tabela de variáveis uma vez só
        tabela = ciclo.conferir_variaveis(variaveis.ler(captura, horizonte, raiz / PASTA_DAS_VARIAVEIS), horizonte)
        for r in rodadas:
            do_voto = rodada.ler(captura, r.numero, horizonte, "regra-1", pasta)
            saida["rodadas"][f"rodada-{r.numero}"][horizonte], previsoes = medir_horizonte(base, tabela, r, horizonte, do_voto)
            for previsao in previsoes.values():
                gravar(previsao, _captura(captura), r.numero, pasta)
    return saida


# ---------------------------------------------------------------------------------------
# Disco, e o que o laboratório confere
# ---------------------------------------------------------------------------------------


def _captura(captura: str) -> str:
    """As previsões das regras P ficam em uma pasta própria, dentro da pasta da captura."""
    return f"{captura}/{PASTA_DAS_REGRAS_DE_PARTICIPACAO}"


def caminho(captura: str, rodada_: int, horizonte: str, metodo: str, pasta: Path | str = PASTA_DAS_PREVISOES) -> Path:
    return rodada.caminho(_captura(captura), rodada_, horizonte, metodo, pasta)


def gravar(previsoes: pd.DataFrame, captura: str, rodada_: int, pasta: Path | str = PASTA_DAS_PREVISOES) -> Path:
    """Grava as previsões de um método em um horizonte, em `<pasta>/<captura>/rodada-<r>/<horizonte>/<metodo>.parquet`."""
    if list(previsoes.columns) != list(COLUNAS):
        raise ValueError(f"colunas fora do contrato: {list(previsoes.columns)}")
    (horizonte,), (metodo,) = (previsoes[c].unique() for c in ("horizonte", "metodo"))
    destino = rodada.caminho(captura, rodada_, horizonte, metodo, pasta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    previsoes.reset_index(drop=True).to_parquet(destino, index=False)
    return destino


def ler_regras(captura: str, r: Rodada, horizonte: str, pasta: Path | str = PASTA_DAS_PREVISOES) -> dict[str, pd.DataFrame]:
    """As previsões gravadas de cada regra P do horizonte, conferidas: mesmas linhas e votos, na mesma ordem."""
    nomes = [nome_da_regra(n) for n in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[horizonte]]
    tabelas = {nome: rodada.ler(_captura(captura), r.numero, horizonte, nome, pasta).sort_values(LINHA).reset_index(drop=True) for nome in nomes}
    primeira = tabelas[nomes[0]][[*LINHA, "voto"]]
    for nome, tabela in tabelas.items():
        if not tabela[[*LINHA, "voto"]].equals(primeira):
            raise ValueError(f"rodada {r.numero}, {horizonte}: {nome} não tem as mesmas linhas e votos de {nomes[0]}")
    return tabelas


def conferir_com_as_variaveis(base: Base, tabela: pd.DataFrame, r: Rodada, horizonte: str, gravadas: dict[str, pd.DataFrame]) -> None:
    """Refaz as regras P com as variáveis de agora: as gravadas têm de ser iguais, linha a linha.

    É o que prende as três variáveis das regras P ao que foi medido, inclusive na rodada 3.
    """
    linhas, respostas = prever(base, tabela, r, horizonte)
    for nome, resposta in respostas.items():
        gravada = gravadas[nome]
        iguais = all(np.array_equal(linhas[c].to_numpy(), gravada[c].to_numpy()) for c in LINHA) and np.array_equal(resposta[P_REGISTRA].to_numpy(), gravada[P_REGISTRA].to_numpy())
        if not iguais:
            raise ValueError(f"rodada {r.numero}, {horizonte}: {nome}, refeita com as variáveis, não é a gravada; rode `make participacao`")
