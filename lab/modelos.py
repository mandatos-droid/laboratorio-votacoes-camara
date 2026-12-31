"""Os dois candidatos do ciclo 1 de modelagem (`docs/ciclos/ciclo-1.md`).

    ModeloRegras    regressão logística sobre o logit das probabilidades das regras simples
    ModeloArvores   árvores com gradiente sobre todas as variáveis do horizonte

Os dois cumprem `contrato_dos_modelos.Modelo`: recebem uma tabela e devolvem a
probabilidade de Sim. Não sabem de rodada, de horizonte nem de desfecho de teste; quem
separa treino e teste é `lab/ciclo.py`. Coluna que não é variável do contrato (ou regra,
no caso do `ModeloRegras`) é recusada, para que um desfecho não entre por engano.

Os parâmetros estão fixados no registro do ciclo e não são escolhidos aqui. Sem argumentos,
os dois são os do ciclo 1; o laboratório (`lab/laboratorio.py`) passa os do registro de cada
ciclo pelo construtor. O que o registro não menciona fica no padrão do scikit-learn, na
versão de `requirements.txt`.
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from .contrato_dos_modelos import LIMITE_INFERIOR_DA_PROBABILIDADE, SEMENTE_DOS_MODELOS, VARIAVEIS

# --- parâmetros do ciclo 1 (docs/ciclos/ciclo-1.md, "Candidatos") ------------------------
C_DA_REGRESSAO = 1.0  # regularização L2
TAXA_DE_APRENDIZADO = 0.1
ARVORES = 200
FOLHAS = 31
MINIMO_POR_FOLHA = 50
PARADA_ANTECIPADA = False

# Não é parâmetro do modelo: é o teto de passos do otimizador. Se for atingido, o ajuste
# não convergiu e o programa para, em vez de devolver um modelo pela metade.
MAXIMO_DE_PASSOS = 1000

AUSENTE_EM_TEXTO = "ausente"  # como o contrato escreve a categórica sem valor
TIPOS = {v.nome: v.tipo for v in VARIAVEIS}
_REGRA = re.compile(r"regra-\d+")


def _cortar(p: np.ndarray) -> np.ndarray:
    return np.clip(p, LIMITE_INFERIOR_DA_PROBABILIDADE, 1 - LIMITE_INFERIOR_DA_PROBABILIDADE)


def _desfecho(sim: np.ndarray, linhas: int) -> np.ndarray:
    y = np.asarray(sim, dtype="float64")
    if y.shape != (linhas,):
        raise ValueError(f"desfecho e variáveis têm tamanhos diferentes: {y.shape} e {linhas}")
    if set(np.unique(y)) != {0.0, 1.0}:
        raise ValueError("o treino precisa de votos Sim (1) e Não (0), e só deles")
    return y.astype("int64")


class _ComColunas:
    """Guarda as colunas do ajuste e exige as mesmas na previsão, em qualquer ordem."""

    colunas: tuple[str, ...] | None = None

    def _fixar(self, tabela: pd.DataFrame) -> None:
        self._recusar_estranhas(tabela.columns)
        self.colunas = tuple(sorted(tabela.columns))  # a ordem não depende de como a tabela chegou

    def _conferir(self, tabela: pd.DataFrame) -> None:
        if self.colunas is None:
            raise RuntimeError(f"{self.nome}: ajuste antes de prever")
        if tuple(sorted(tabela.columns)) != self.colunas:
            raise ValueError(f"{self.nome}: colunas diferentes das do ajuste: {sorted(set(tabela.columns) ^ set(self.colunas))}")


class ModeloRegras(_ComColunas):
    """Regressão logística sobre as regras do horizonte.

    Recebe uma coluna por regra (`regra-1`, `regra-2`...), com a probabilidade que ela dá
    a cada voto, e usa o logit de cada uma. Quem garante que essa probabilidade não foi
    contada com o próprio voto é `lab/ciclo.py`.
    """

    nome = "modelo-regras"

    def __init__(self, c: float = C_DA_REGRESSAO) -> None:
        self.c = c

    @staticmethod
    def _recusar_estranhas(colunas) -> None:
        estranhas = [c for c in colunas if not _REGRA.fullmatch(str(c))]
        if estranhas or not len(colunas):
            raise ValueError(f"modelo-regras só recebe probabilidades de regras; recebeu {estranhas}")

    def _logitos(self, tabela: pd.DataFrame) -> np.ndarray:
        p = tabela[list(self.colunas)].to_numpy(dtype="float64")
        if not ((p > 0) & (p < 1)).all():  # pega também NaN
            raise ValueError("a probabilidade de uma regra tem de estar estritamente entre 0 e 1")
        return np.log(p) - np.log1p(-p)

    def ajustar(self, variaveis: pd.DataFrame, sim: np.ndarray) -> None:
        self._fixar(variaveis)
        x, y = self._logitos(variaveis), _desfecho(sim, len(variaveis))
        # Desde a versão 1.10 o scikit-learn recebe `alpha` = 1/C; `C` está em extinção.
        modelo = LogisticRegression(alpha=1 / self.c, l1_ratio=0.0, solver="lbfgs", max_iter=MAXIMO_DE_PASSOS, random_state=SEMENTE_DOS_MODELOS)
        with threadpool_limits(1):  # a soma em paralelo muda a última casa conforme a máquina
            modelo.fit(x, y)
        if int(np.max(modelo.n_iter_)) >= MAXIMO_DE_PASSOS:
            raise RuntimeError("modelo-regras: a regressão não convergiu")
        self._modelo = modelo

    def prever(self, variaveis: pd.DataFrame) -> np.ndarray:
        self._conferir(variaveis)
        with threadpool_limits(1):
            return _cortar(self._modelo.predict_proba(self._logitos(variaveis))[:, 1])

    def coeficientes(self) -> dict[str, float]:
        """Peso do logit de cada regra e a constante."""
        return {**dict(zip(self.colunas, map(float, self._modelo.coef_[0]))), "constante": float(self._modelo.intercept_[0])}


class ModeloArvores(_ComColunas):
    """Árvores com gradiente sobre as variáveis do contrato.

    Numérica sem valor segue como NaN, que a árvore trata por conta própria. Categórica vira
    código aprendido no treino, em ordem alfabética, e é dividida como categoria, e não como
    número. O texto "ausente" e a categoria que o treino não viu são a mesma coisa: ausente.
    """

    nome = "modelo-arvores"

    def __init__(self, taxa_de_aprendizado: float = TAXA_DE_APRENDIZADO, arvores: int = ARVORES, folhas: int = FOLHAS, minimo_por_folha: int = MINIMO_POR_FOLHA) -> None:
        self.taxa_de_aprendizado, self.arvores, self.folhas, self.minimo_por_folha = taxa_de_aprendizado, arvores, folhas, minimo_por_folha

    @staticmethod
    def _recusar_estranhas(colunas) -> None:
        estranhas = [c for c in colunas if c not in TIPOS]
        if estranhas or not len(colunas):
            raise ValueError(f"modelo-arvores só recebe variáveis do contrato; recebeu {estranhas}")

    def _matriz(self, tabela: pd.DataFrame) -> np.ndarray:
        x = np.empty((len(tabela), len(self.colunas)), dtype="float64")
        for i, coluna in enumerate(self.colunas):
            if coluna in self.categorias:
                x[:, i] = tabela[coluna].astype(object).map(self.categorias[coluna]).to_numpy(dtype="float64")
            else:
                x[:, i] = tabela[coluna].to_numpy(dtype="float64", na_value=np.nan)
        return x

    def ajustar(self, variaveis: pd.DataFrame, sim: np.ndarray) -> None:
        self._fixar(variaveis)
        self.categorias = {}
        for coluna in self.colunas:
            if TIPOS[coluna] == "categoria":
                vistas = sorted(set(variaveis[coluna].dropna().astype(str)) - {AUSENTE_EM_TEXTO})
                self.categorias[coluna] = {categoria: codigo for codigo, categoria in enumerate(vistas)}
        modelo = HistGradientBoostingClassifier(
            learning_rate=self.taxa_de_aprendizado,
            max_iter=self.arvores,
            max_leaf_nodes=self.folhas,
            min_samples_leaf=self.minimo_por_folha,
            early_stopping=PARADA_ANTECIPADA,
            categorical_features=[c in self.categorias for c in self.colunas],
            random_state=SEMENTE_DOS_MODELOS,
        )
        self._modelo = modelo.fit(self._matriz(variaveis), _desfecho(sim, len(variaveis)))

    def prever(self, variaveis: pd.DataFrame) -> np.ndarray:
        self._conferir(variaveis)
        return _cortar(self._modelo.predict_proba(self._matriz(variaveis))[:, 1])


CANDIDATOS = {1: (ModeloRegras, ModeloArvores)}  # por ciclo, na ordem do registro
