"""Medidas das previsões (protocolo, seções 7 e 8).

Funções puras: recebem previsões já com desfecho e recortes e devolvem números.
Nada aqui lê disco nem a base. As formas e os nomes vêm de `lab/previsao.py`.

Quatro escolhas que o protocolo não fecha, feitas aqui:

- **Empate de probabilidade.** Regra simples emite poucas probabilidades distintas, e
  a fronteira de uma faixa quase sempre cai no meio de um bloco de votos empatados.
  O bloco é repartido entre as faixas na proporção que cabe a cada uma, e cada pedaço
  leva a frequência de Sim do bloco inteiro. Assim as dez faixas têm exatamente a
  mesma quantidade de votos (que pode ser fracionária) e o resultado não depende da
  ordem das linhas. Sem empate e com total múltiplo de dez, é a conta usual.
- **Probabilidade de exatamente 0,5** conta como previsão de Sim na acurácia.
- **Recorte** é reamostrado só com os dias em que ele tem voto. Com menos de dois dias
  não há intervalo.
- **Intervalo do placar** é a aproximação normal da Poisson-binomial, com correção de
  continuidade. Ela supõe votos independentes, e eles não são: deputados do mesmo
  partido erram juntos. A cobertura medida é um diagnóstico dessa suposição, e não uma
  garantia do intervalo.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pandas as pd

from .previsao import (
    COLUNAS_DA_PREVISAO,
    COLUNAS_DE_RECORTE,
    FAIXAS_DE_CALIBRACAO,
    REAMOSTRAGENS,
    SEMENTE,
    VOTOS_DO_ALVO,
)

# Limiares do veredito (protocolo, seção 8; decisão D-020).
REDUCAO_MINIMA_RELEVANTE = 0.05  # do log loss, em fração do log loss da referência
PIORA_TOLERADA_DA_CALIBRACAO = 0.01  # no erro de calibração, em valor absoluto
VENCE_COM_RELEVANCIA = "vence com relevância"
VENCE_SEM_RELEVANCIA = "vence sem relevância"
NAO_VENCE = "não vence"

CORTE_DA_ACURACIA = 0.5
RECORTES = tuple(c for c in COLUNAS_DE_RECORTE if c != "dia")
DISPUTADA_EM_DECIMOS = (4, 6)  # 40% a 60% de Sim, com os dois extremos dentro
TOPO_DA_DIVERGENCIA = {"1_pct": 0.01, "10_pct": 0.10}  # cortes do topo da ordem, além dos N primeiros
CASAS_DO_EMPATE = 12  # probabilidades de divergir iguais até aqui contam como empatadas na ordenação
Z_95 = 1.959963984540054  # quantil 97,5% da normal
PERCENTIS = (2.5, 97.5)
CASAS = 6
# Teto de células de probabilidade na reamostragem do erro de calibração. Múltiplo de
# FAIXAS_DE_CALIBRACAO, para que as fronteiras das faixas coincidam com as das células.
CELULAS_DE_CALIBRACAO = 500
VAZIO = "(vazio)"
_FOLGA = 1e-12  # ruído de ponto flutuante na comparação com os limiares


class ErroDeMedida(ValueError):
    """A tabela recebida não permite a medida pedida."""


# ---------------------------------------------------------------------------------------
# Entrada
# ---------------------------------------------------------------------------------------


def _exigir_probabilidade(p: np.ndarray) -> None:
    ruins = ~((p > 0) & (p < 1))  # pega também NaN
    if ruins.any():
        raise ErroDeMedida(f"p_sim tem de estar estritamente entre 0 e 1; {int(ruins.sum())} valor(es) fora, o primeiro é {p[ruins][0]}")


def _par(p_sim, sim) -> tuple[np.ndarray, np.ndarray]:
    p, y = np.asarray(p_sim, dtype="float64"), np.asarray(sim, dtype="float64")
    if p.ndim != 1 or p.shape != y.shape:
        raise ErroDeMedida(f"probabilidades e desfechos têm tamanhos diferentes: {p.shape} e {y.shape}")
    if not len(p):
        raise ErroDeMedida("nenhum voto para medir")
    _exigir_probabilidade(p)
    if not ((y == 0) | (y == 1)).all():
        raise ErroDeMedida("o desfecho tem de ser 1 (Sim) ou 0 (Não)")
    return p, y


def _vazia(coluna: pd.Series) -> pd.Series:
    return coluna.isna() | (coluna == "")


def _conferir(previsoes: pd.DataFrame) -> None:
    """Uma tabela é um método em um horizonte, com uma linha por votação e deputado."""
    exigidas = [*COLUNAS_DA_PREVISAO, "voto", *COLUNAS_DE_RECORTE]
    faltam = [c for c in exigidas if c not in previsoes]
    # a origem da orientação só existe em H3
    if faltam == ["origem_da_orientacao"] and not (previsoes["horizonte"] == "H3").any():
        faltam = []
    if faltam:
        raise ErroDeMedida(f"faltam colunas na tabela de previsões: {', '.join(faltam)}")
    if previsoes.empty:
        raise ErroDeMedida("tabela de previsões vazia")
    for coluna in ("metodo", "horizonte"):
        if previsoes[coluna].nunique(dropna=False) != 1:
            raise ErroDeMedida(f"a tabela mistura valores de `{coluna}`: {sorted(map(str, previsoes[coluna].unique()))}; meça um de cada vez")
    for coluna in ("id_votacao", "id_deputado", "dia"):
        if previsoes[coluna].isna().any():
            raise ErroDeMedida(f"há linha sem `{coluna}`")
    repetidas = int(previsoes.duplicated(["id_votacao", "id_deputado"]).sum())
    if repetidas:
        raise ErroDeMedida(f"{repetidas} linha(s) repetem votação e deputado")
    _exigir_probabilidade(previsoes["p_sim"].to_numpy(dtype="float64"))


def _so_alvo(previsoes: pd.DataFrame) -> pd.DataFrame:
    votos = previsoes[previsoes["voto"].isin(VOTOS_DO_ALVO)]
    if votos.empty:
        raise ErroDeMedida("nenhum voto Sim ou Não para medir")
    return votos.assign(sim=(votos["voto"] == "Sim").astype("float64"))


def alvo_voto(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Só as linhas com voto Sim ou Não, com a coluna `sim` (1 = Sim, 0 = Não).

    A probabilidade é conferida em todas as linhas, inclusive nas que saem.
    """
    _conferir(previsoes)
    return _so_alvo(previsoes)


# ---------------------------------------------------------------------------------------
# Medidas por voto
# ---------------------------------------------------------------------------------------


def _perdas_log(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.where(y == 1, np.log(p), np.log1p(-p))


def _acertos(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return ((p >= CORTE_DA_ACURACIA) == (y == 1)).astype("float64")


def log_loss(p_sim, sim) -> float:
    """Média de -log da probabilidade dada ao que aconteceu (logaritmo natural)."""
    return float(_perdas_log(*_par(p_sim, sim)).mean())


def brier(p_sim, sim) -> float:
    p, y = _par(p_sim, sim)
    return float(((p - y) ** 2).mean())


def acuracia(p_sim, sim) -> float:
    return float(_acertos(*_par(p_sim, sim)).mean())


# ---------------------------------------------------------------------------------------
# Calibração
# ---------------------------------------------------------------------------------------


def _faixas(n: np.ndarray, soma_p: np.ndarray, soma_y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Soma de p e de Sim em cada faixa.

    Recebe votos, soma de p e soma de Sim por probabilidade distinta, em ordem crescente.
    As faixas são fatias iguais do total acumulado; interpolar o acumulado é o que reparte
    o bloco empatado na proporção que cabe a cada faixa.
    """
    x = np.concatenate(([0.0], np.cumsum(n)))
    fronteiras = np.linspace(0.0, x[-1], FAIXAS_DE_CALIBRACAO + 1)
    por_faixa = [np.diff(np.interp(fronteiras, x, np.concatenate(([0.0], np.cumsum(s))))) for s in (soma_p, soma_y)]
    return por_faixa[0], por_faixa[1]


def _erro_das_faixas(n: np.ndarray, soma_p: np.ndarray, soma_y: np.ndarray) -> float:
    fp, fy = _faixas(n, soma_p, soma_y)
    # todas as faixas têm o mesmo peso, então a média das distâncias é a soma sobre o total
    return float(np.abs(fp - fy).sum() / n.sum())


def _por_probabilidade(p: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    distintas, qual, n = np.unique(p, return_inverse=True, return_counts=True)
    return qual, n.astype("float64"), distintas * n, np.bincount(qual, weights=y)


def erro_de_calibracao(p_sim, sim) -> float:
    """Média, em dez faixas de mesmo tamanho, de |p média - frequência de Sim|."""
    return _erro_das_faixas(*_por_probabilidade(*_par(p_sim, sim))[1:])


def curva_de_calibracao(p_sim, sim) -> list[dict]:
    """Por faixa, da menor probabilidade para a maior: votos, p média e frequência de Sim.

    `n` é o total dividido por dez e pode ser fracionário (ver empates, no topo).
    """
    _, n, soma_p, soma_y = _por_probabilidade(*_par(p_sim, sim))
    fp, fy = _faixas(n, soma_p, soma_y)
    tamanho = n.sum() / FAIXAS_DE_CALIBRACAO
    return [
        {"faixa": i + 1, "n": _r(tamanho), "p_media": _r(a / tamanho), "frequencia": _r(b / tamanho)}
        for i, (a, b) in enumerate(zip(fp, fy))
    ]  # fmt: skip


# ---------------------------------------------------------------------------------------
# Reamostragem de dias
# ---------------------------------------------------------------------------------------


@lru_cache(maxsize=4)
def _sorteios(dias: int) -> np.ndarray:
    """Quantas vezes cada dia sai em cada reamostragem (reamostragens x dias).

    Sortear `dias` dias com reposição é uma multinomial. Com a semente fixa, o mesmo
    número de dias dá sempre o mesmo sorteio, e é isso que torna pareada a comparação.
    """
    sorteio = np.random.default_rng(SEMENTE).multinomial(dias, np.full(dias, 1 / dias), size=REAMOSTRAGENS).astype("float64")
    sorteio.flags.writeable = False
    return sorteio


def _codigo_do_dia(dia) -> tuple[np.ndarray, int]:
    codigo, distintos = pd.factorize(pd.Series(dia), sort=True)  # ordenado: não depende da ordem das linhas
    return codigo, len(distintos)


def intervalos_por_dia(valores: dict[str, np.ndarray], dia) -> dict[str, tuple[float, float] | None]:
    """Intervalo de 95% da média de cada valor, reamostrando dias inteiros.

    A média é razão de duas somas (valor e quantidade de linhas). As somas por dia são
    feitas uma vez; cada reamostragem só soma dias. O custo por reamostragem depende do
    número de dias, e não do número de votos.
    """
    codigo, dias = _codigo_do_dia(dia)
    if dias < 2:
        return {nome: None for nome in valores}
    sorteio = _sorteios(dias)
    linhas = sorteio @ np.bincount(codigo, minlength=dias)
    somas = np.column_stack([np.bincount(codigo, weights=v, minlength=dias) for v in valores.values()])
    limites = np.percentile(sorteio @ somas / linhas[:, None], PERCENTIS, axis=0)
    return {nome: (float(limites[0, i]), float(limites[1, i])) for i, nome in enumerate(valores)}


def intervalo_do_erro_de_calibracao(p_sim, sim, dia) -> tuple[float, float] | None:
    """Intervalo de 95% do erro de calibração, reamostrando dias inteiros.

    O erro não é uma soma por dia: as fronteiras das faixas mudam a cada reamostragem.
    Guardam-se, por dia e probabilidade distinta, votos e Sim, e as faixas são refeitas
    em cada reamostragem. Até CELULAS_DE_CALIBRACAO probabilidades distintas (toda regra
    simples) a conta é exata. Acima disso, probabilidades vizinhas são juntadas em células
    de tamanho parecido, sem partir empate, e dentro da célula os votos são tratados como
    empatados: a aproximação só afeta as células cortadas por uma fronteira de faixa.

    O erro é média de distâncias, nunca negativo, e o ruído da reamostragem o empurra
    para cima. Em método bem calibrado, ou recorte pequeno, o intervalo pode ficar todo
    acima da estimativa. Ele não entra no veredito.
    """
    p, y = _par(p_sim, sim)
    codigo, dias = _codigo_do_dia(dia)
    if dias < 2:
        return None
    qual, n, _, _ = _por_probabilidade(p, y)
    if len(n) > CELULAS_DE_CALIBRACAO:
        antes = np.cumsum(n) - n
        celula = np.floor(antes * CELULAS_DE_CALIBRACAO / n.sum()).astype("int64")
        qual = np.unique(celula, return_inverse=True)[1][qual]
    celulas = int(qual.max()) + 1
    lugar, sorteio = codigo * celulas + qual, _sorteios(dias)
    votos, soma_p, soma_y = (
        sorteio @ np.bincount(lugar, weights=v, minlength=dias * celulas).reshape(dias, celulas) for v in (None, p, y)
    )
    erros = [_erro_das_faixas(a, b, c) for a, b, c in zip(votos, soma_p, soma_y)]
    baixo, alto = np.percentile(erros, PERCENTIS)
    return float(baixo), float(alto)


# ---------------------------------------------------------------------------------------
# Saída
# ---------------------------------------------------------------------------------------


def _r(valor) -> float | None:
    """Arredonda para o JSON. As casas cortadas são onde a ordem das somas aparece."""
    if valor is None or not math.isfinite(valor):
        return None
    return round(float(valor), CASAS) + 0.0  # + 0.0 troca -0.0 por 0.0


def _com_intervalo(valor: float, intervalo: tuple[float, float] | None) -> dict:
    return {"valor": _r(valor), "intervalo": None if intervalo is None else [_r(intervalo[0]), _r(intervalo[1])]}


def _medir(votos: pd.DataFrame) -> dict:
    p, y = votos["p_sim"].to_numpy(dtype="float64"), votos["sim"].to_numpy()
    valores = {"log_loss": _perdas_log(p, y), "brier": (p - y) ** 2, "acuracia": _acertos(p, y)}
    intervalos = intervalos_por_dia(valores, votos["dia"])
    return {
        "votos": len(votos),
        "votacoes": int(votos["id_votacao"].nunique()),
        "dias": int(votos["dia"].nunique()),
        "taxa_de_sim": _r(y.mean()),
        **{nome: _com_intervalo(v.mean(), intervalos[nome]) for nome, v in valores.items()},
        "erro_de_calibracao": _com_intervalo(erro_de_calibracao(p, y), intervalo_do_erro_de_calibracao(p, y, votos["dia"])),
    }


def medir(previsoes: pd.DataFrame) -> dict:
    """Log loss, Brier, acurácia e erro de calibração do alvo voto, com intervalo de 95%."""
    return _medir(alvo_voto(previsoes))


# ---------------------------------------------------------------------------------------
# Recortes
# ---------------------------------------------------------------------------------------


def _rotulo(valor) -> str:
    if isinstance(valor, (float, np.floating)) and float(valor).is_integer():
        valor = int(valor)  # ano que virou 2021.0 por causa de uma linha vazia
    return str(valor)


def _recortes(votos: pd.DataFrame) -> dict:
    saida: dict = {}
    for coluna in RECORTES:
        if coluna not in votos or _vazia(votos[coluna]).all():
            saida[coluna] = None  # o recorte não existe neste horizonte
            continue
        rotulos = votos[coluna].astype(object).mask(_vazia(votos[coluna]), VAZIO).map(_rotulo)
        saida[coluna] = {rotulo: _medir(g) for rotulo, g in votos.groupby(rotulos, sort=True)}
    return saida


def recortes(previsoes: pd.DataFrame) -> dict:
    """A mesma medida em cada valor de ano, partido, tipo de proposição e origem da orientação.

    Linha sem valor no recorte aparece como "(vazio)". Recorte sem valor em linha
    nenhuma (origem da orientação fora de H3) sai como None.
    """
    return _recortes(alvo_voto(previsoes))


def _disputadas(votos: pd.DataFrame) -> dict:
    por_votacao = votos.groupby("id_votacao")["sim"]
    n_sim, n = por_votacao.transform("sum"), por_votacao.transform("size")
    minimo, maximo = DISPUTADA_EM_DECIMOS
    dentro = votos[(10 * n_sim >= minimo * n) & (10 * n_sim <= maximo * n)]  # em inteiros: o extremo é exato
    return {"descritivo": True, "entra_no_veredito": False, "medidas": _medir(dentro) if len(dentro) else None}


def disputadas(previsoes: pd.DataFrame) -> dict:
    """Votações com 40% a 60% de Sim entre os votos Sim e Não.

    O grupo é definido pelo próprio resultado: serve para entender o erro e fica fora do
    veredito.
    """
    return _disputadas(alvo_voto(previsoes))


# ---------------------------------------------------------------------------------------
# Divergência
# ---------------------------------------------------------------------------------------


def _proporcao_no_topo(p_divergir: np.ndarray, divergiu: np.ndarray, quantos: float) -> float | None:
    """Proporção de divergências entre os `quantos` votos de maior probabilidade prevista de divergir.

    `quantos` pode ser fracionário. O bloco de votos empatados que atravessa o corte entra só
    na parte que cabe, com a frequência do bloco inteiro: o resultado não depende da ordem das
    linhas, e regra simples emite poucas probabilidades distintas.
    """
    if quantos <= 0:
        return None
    # empate é empate na conta, não no último bit: `1 - 0.9` e `0.1` diferem em ponto flutuante
    _, bloco = np.unique(np.round(p_divergir, CASAS_DO_EMPATE), return_inverse=True)
    n, soma = np.bincount(bloco)[::-1], np.bincount(bloco, weights=divergiu)[::-1]  # maior probabilidade primeiro
    antes = np.concatenate(([0.0], np.cumsum(n)[:-1]))
    cabe = np.clip(quantos - antes, 0.0, n)
    return float((cabe * soma / n).sum() / quantos)


def _ordenacao_da_divergencia(p_divergir: np.ndarray, divergiu: np.ndarray) -> dict:
    """Quem o método aponta como provável dissidente diverge de fato? (protocolo, seção 7)

    Três cortes do topo da ordem: os N primeiros, com N igual ao número de divergências que
    ocorreram, e as frações de `TOPO_DA_DIVERGENCIA`. Cada proporção se compara com a
    `taxa_de_divergencia`. Sem intervalo e fora do veredito.
    """
    divergencias = int(divergiu.sum())
    saida = {"descritivo": True, "entra_no_veredito": False, "divergencias": divergencias}
    saida["proporcao_nos_n_primeiros"] = _r(_proporcao_no_topo(p_divergir, divergiu, divergencias))
    for nome, fracao in TOPO_DA_DIVERGENCIA.items():
        saida[f"proporcao_no_topo_de_{nome}"] = _r(_proporcao_no_topo(p_divergir, divergiu, fracao * len(divergiu)))
    return saida


def _divergencia(votos: pd.DataFrame) -> dict | None:
    if "orientacao" not in votos:
        return None
    votos = votos[votos["orientacao"].isin(VOTOS_DO_ALVO)]
    if votos.empty:
        return None
    p = votos["p_sim"].to_numpy(dtype="float64")
    p_divergir = np.where(votos["orientacao"] == "Sim", 1 - p, p)
    divergiu = (votos["voto"].astype(object) != votos["orientacao"].astype(object)).to_numpy(dtype="float64")
    valores = {"log_loss": _perdas_log(p_divergir, divergiu), "brier": (p_divergir - divergiu) ** 2}
    intervalos = intervalos_por_dia(valores, votos["dia"])
    return {
        "votos": len(votos),
        "dias": int(votos["dia"].nunique()),
        "taxa_de_divergencia": _r(divergiu.mean()),
        "probabilidade_media_de_divergir": _r(p_divergir.mean()),
        **{nome: _com_intervalo(v.mean(), intervalos[nome]) for nome, v in valores.items()},
        "ordenacao": _ordenacao_da_divergencia(p_divergir, divergiu),
    }


def divergencia(previsoes: pd.DataFrame) -> dict | None:
    """O evento "votou diferente da orientação", entre todos os votos com orientação Sim ou Não.

    Usa a coluna `orientacao`; sem ela, ou sem nenhuma orientação Sim ou Não, devolve None.
    Trocar o evento "Sim" por "divergiu" só troca o nome dos dois lados: log loss e Brier
    são iguais aos do voto nessas mesmas linhas. O que a medida acrescenta é o conjunto de
    linhas e a comparação entre a taxa de divergência prevista e a observada. `ordenacao`
    é descritiva: a proporção de divergências no topo da ordem de probabilidade de divergir.
    """
    return _divergencia(alvo_voto(previsoes))


# ---------------------------------------------------------------------------------------
# Placar
# ---------------------------------------------------------------------------------------


def placar_por_votacao(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por votação: votos, Sim real, Sim esperado, intervalo de 95% e erro absoluto."""
    return _placar_por_votacao(alvo_voto(previsoes))


def _placar_por_votacao(votos: pd.DataFrame) -> pd.DataFrame:
    p = votos["p_sim"]
    t = (
        votos.assign(variancia=p * (1 - p))
        .groupby("id_votacao", sort=True)
        .agg(dia=("dia", "first"), votos=("sim", "size"), sim_real=("sim", "sum"), sim_esperado=("p_sim", "sum"), variancia=("variancia", "sum"))
        .reset_index()
    )
    margem = Z_95 * np.sqrt(t.pop("variancia")) + 0.5  # 0,5: o placar é inteiro
    t["minimo"] = (t["sim_esperado"] - margem).clip(lower=0)
    t["maximo"] = np.minimum(t["sim_esperado"] + margem, t["votos"])
    t["erro_absoluto"] = (t["sim_real"] - t["sim_esperado"]).abs()
    t["coberto"] = t["sim_real"].between(t["minimo"], t["maximo"])
    return t


def _placar(votos: pd.DataFrame) -> dict:
    t = _placar_por_votacao(votos)
    valores = {"erro_absoluto_medio": t["erro_absoluto"].to_numpy(), "cobertura_do_intervalo_de_95": t["coberto"].to_numpy(dtype="float64")}
    intervalos = intervalos_por_dia(valores, t["dia"])
    return {
        "votacoes": len(t),
        "votos_por_votacao": _r(t["votos"].mean()),
        **{nome: _com_intervalo(v.mean(), intervalos[nome]) for nome, v in valores.items()},
        "largura_media_do_intervalo": _r((t["maximo"] - t["minimo"]).mean()),
        "supoe_votos_independentes": True,
    }


def placar(previsoes: pd.DataFrame) -> dict:
    """Erro absoluto médio do número de Sim e cobertura do intervalo. Cada votação pesa igual."""
    return _placar(alvo_voto(previsoes))


# ---------------------------------------------------------------------------------------
# Comparação e veredito
# ---------------------------------------------------------------------------------------


def veredito(intervalo: tuple[float, float], reducao: float, piora_da_calibracao: float) -> str:
    """Veredito da seção 8.

    `intervalo`: da diferença de log loss, método menos referência (negativo favorece o método).
    `reducao`: queda do log loss em fração do log loss da referência.
    `piora_da_calibracao`: erro de calibração do método menos o da referência.
    """
    if not intervalo[1] < 0:
        return NAO_VENCE
    relevante = reducao >= REDUCAO_MINIMA_RELEVANTE - _FOLGA
    calibrado = piora_da_calibracao <= PIORA_TOLERADA_DA_CALIBRACAO + _FOLGA
    return VENCE_COM_RELEVANCIA if relevante and calibrado else VENCE_SEM_RELEVANCIA


def comparar(metodo: pd.DataFrame, referencia: pd.DataFrame) -> dict:
    """Método contra referência nas mesmas linhas, com o veredito da seção 8.

    As duas tabelas têm de cobrir as mesmas linhas (`id_votacao`, `id_deputado`), votos
    fora do alvo inclusive, no mesmo horizonte e com o mesmo desfecho. O intervalo é
    pareado: em cada reamostragem os dois métodos são medidos nos mesmos dias. O veredito
    usa os valores sem arredondar.
    """
    for tabela in (metodo, referencia):
        _conferir(tabela)
    nomes = [str(t["metodo"].iloc[0]) for t in (metodo, referencia)]
    horizontes = [str(t["horizonte"].iloc[0]) for t in (metodo, referencia)]
    if horizontes[0] != horizontes[1]:
        raise ErroDeMedida(f"os métodos são de horizontes diferentes: {horizontes[0]} e {horizontes[1]}")

    chave = ["id_votacao", "id_deputado"]
    colunas = [*chave, "dia", "voto", "p_sim"]
    juntas = metodo[colunas].merge(referencia[colunas], on=chave, how="outer", suffixes=("", "_ref"), indicator="lado")
    so_metodo, so_referencia = (int((juntas["lado"] == lado).sum()) for lado in ("left_only", "right_only"))
    if so_metodo or so_referencia:
        raise ErroDeMedida(f"os métodos não cobrem as mesmas linhas: {so_metodo} só em {nomes[0]} e {so_referencia} só em {nomes[1]}")
    for coluna in ("voto", "dia"):
        a, b = (juntas[c].astype(object).mask(_vazia(juntas[c]), "") for c in (coluna, f"{coluna}_ref"))
        if (a != b).any():
            raise ErroDeMedida(f"as duas tabelas discordam em `{coluna}` em {int((a != b).sum())} linha(s)")

    votos = _so_alvo(juntas)
    y = votos["sim"].to_numpy()
    p, p_ref = (votos[c].to_numpy(dtype="float64") for c in ("p_sim", "p_sim_ref"))
    perda, perda_ref = _perdas_log(p, y), _perdas_log(p_ref, y)
    diferenca = perda - perda_ref
    intervalo = intervalos_por_dia({"d": diferenca}, votos["dia"])["d"]
    if intervalo is None:
        raise ErroDeMedida("a comparação precisa de pelo menos dois dias de votação")
    reducao = -diferenca.mean() / perda_ref.mean()
    erro, erro_ref = erro_de_calibracao(p, y), erro_de_calibracao(p_ref, y)
    return {
        "metodo": nomes[0],
        "referencia": nomes[1],
        "horizonte": horizontes[0],
        "votos": len(votos),
        "dias": int(votos["dia"].nunique()),
        "log_loss": {"metodo": _r(perda.mean()), "referencia": _r(perda_ref.mean())},
        "diferenca_de_log_loss": _com_intervalo(diferenca.mean(), intervalo),
        "reducao_percentual": _r(100 * reducao),
        "erro_de_calibracao": {"metodo": _r(erro), "referencia": _r(erro_ref)},
        "diferenca_do_erro_de_calibracao": _r(erro - erro_ref),
        "veredito": veredito(intervalo, reducao, erro - erro_ref),
    }


# ---------------------------------------------------------------------------------------
# Resumo
# ---------------------------------------------------------------------------------------


def resumo(previsoes: pd.DataFrame) -> dict:
    """Todas as medidas de um método em um horizonte, prontas para JSON."""
    votos = alvo_voto(previsoes)
    return {
        "metodo": str(votos["metodo"].iloc[0]),
        "horizonte": str(votos["horizonte"].iloc[0]),
        "linhas": len(previsoes),
        "linhas_fora_do_alvo": len(previsoes) - len(votos),
        "geral": _medir(votos),
        "curva_de_calibracao": curva_de_calibracao(votos["p_sim"], votos["sim"]),
        "recortes": _recortes(votos),
        "votacoes_disputadas": _disputadas(votos),
        "divergencia": _divergencia(votos),
        "placar": _placar(votos),
        "reamostragem": {"unidade": "dia", "reamostragens": REAMOSTRAGENS, "semente": SEMENTE},
    }
