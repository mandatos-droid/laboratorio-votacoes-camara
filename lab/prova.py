"""Abre a prova lacrada, uma única vez, e mede o método congelado (protocolo, seções 5 e 8).

    python -m lab prova            ->  relatorios/prova.json
    python -m lab prova --ensaio   ->  relatorios/prova-ensaio.json

Os dois comandos percorrem a mesma função, `executar`. Só muda a rodada e de onde vêm as
tabelas: a prova usa `lacre.abrir_prova`; o ensaio lê as tabelas de desenvolvimento do
disco, treina em 2019-2022 e testa em 2023-2024, e pode ser repetido à vontade. É ele que
mostra que o programa chega ao fim antes de a prova ser gasta.

Ordem da abertura: conferir o que pode ser conferido sem abrir nada; gravar
`relatorios/prova-aberta.json`; só então ler o período lacrado. Daí em diante a prova conta
como aberta, mesmo que o programa falhe. Se falhar antes de gravar o resultado, o mesmo
comando pode ser repetido, com o mesmo commit congelado: a conta é a mesma, e cada
tentativa fica anotada. Com `relatorios/prova.json` gravado, não há como repetir.

O ajuste, a partição do treino e a forma das previsões são os de `lab/ciclo.py`; as regras,
os de `lab/placar_das_regras.py`; as medidas e o veredito, os de `lab/medidas.py`. Aqui não
há nenhum parâmetro de método além da rodada e de qual modelo vai a cada horizonte.
"""

from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import time
from collections.abc import Callable, Sequence
from datetime import date, datetime, timedelta
from importlib import metadata
from pathlib import Path

import pandas as pd

from . import canonico, ciclo, contratos, fontes, lacre, medidas, modelos, placar_das_regras, registro, rodada, variaveis
from . import legislativo, objetos  # noqa: F401  (ao serem importados, registram os contratos das tabelas deles)
from .previsao import PASTA_DAS_PREVISOES, RODADAS, Rodada
from .tempo import HORIZONTES, Base


def _vespera(dia: str) -> str:
    return (date.fromisoformat(dia) - timedelta(days=1)).isoformat()


# A rodada da prova só existe aqui. `LACRE_FIM` é exclusivo; os períodos da rodada incluem as duas pontas.
RODADA_DA_PROVA = Rodada(3, ("2019-01-01", _vespera(contratos.LACRE_INICIO)), (contratos.LACRE_INICIO, _vespera(contratos.LACRE_FIM)))
RODADA_DO_ENSAIO = RODADAS[1]

# O que vai à prova em cada horizonte (decisão D-072).
MODELO_POR_HORIZONTE = {
    "H1": modelos.ModeloRegras.nome,
    "H2": modelos.ModeloRegras.nome,
    "H3": modelos.ModeloArvores.nome,
}

RESULTADO = "relatorios/prova.json"
RESULTADO_DO_ENSAIO = "relatorios/prova-ensaio.json"
ABERTURA = "relatorios/prova-aberta.json"
DEPENDENCIAS = Path(__file__).parents[1] / "requirements.txt"


# ---------------------------------------------------------------------------------------
# Um horizonte
# ---------------------------------------------------------------------------------------


def _absoluto(previsoes: pd.DataFrame) -> dict:
    return ciclo._absoluto(ciclo._log_loss(previsoes))


def _prever(base: Base, r: Rodada, horizonte: str, das_regras: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """Ajusta o modelo do horizonte só com o treino e prevê o teste, nas linhas das regras."""
    nome, regra_1 = MODELO_POR_HORIZONTE[horizonte], das_regras["regra-1"]
    if nome == modelos.ModeloRegras.nome:
        modelo, ajuste = ciclo.ajustar_regras(base, r, horizonte)
        entrada = pd.DataFrame({regra: tabela["p_sim"] for regra, tabela in das_regras.items() if regra in ciclo.ENTRADAS_DO_MODELO_REGRAS})
    else:
        tabela = ciclo.conferir_variaveis(variaveis.construir(base, horizonte), horizonte)
        modelo, ajuste = ciclo.ajustar_arvores(base, r, horizonte, tabela)
        entrada = ciclo._linhas_do_teste(tabela, regra_1, horizonte)
    return ciclo.montar_previsoes(nome, modelo.prever(entrada), regra_1), ajuste


def rodar_horizonte(base: Base, r: Rodada, horizonte: str) -> tuple[dict, dict[str, pd.DataFrame]]:
    """Regras, modelo, medidas e comparações de um horizonte. Devolve também as previsões, por método."""
    medido, previsoes = placar_das_regras.medir_horizonte(base, r, horizonte)
    das_regras = {nome: t.sort_values(ciclo.LINHA).reset_index(drop=True) for nome, t in previsoes.groupby("metodo", sort=True)}
    del previsoes
    melhor = ciclo.referencia(medido, das_regras)  # refaz a conta: a de menor log loss neste mesmo teste
    do_modelo, ajuste = _prever(base, r, horizonte, das_regras)
    nome = MODELO_POR_HORIZONTE[horizonte]
    contra = {regra: medidas.comparar(do_modelo, tabela) for regra, tabela in das_regras.items()}
    por_metodo = {**das_regras, nome: do_modelo}
    return {
        "treino": list(r.treino),
        "teste": list(r.teste),
        "votacoes_de_teste": medido["votacoes_de_teste"],
        "log_loss_absoluto": {metodo: _absoluto(tabela) for metodo, tabela in por_metodo.items()},
        "referencia": {"metodo": melhor, **_absoluto(das_regras[melhor])},
        "regras": medido["regras"],
        "modelo": {"metodo": nome, "ajuste": ajuste, **_absoluto(do_modelo), "medidas": medidas.resumo(do_modelo)},
        "comparacao": contra[melhor],
        "contra_cada_regra": contra,
        "veredito": contra[melhor]["veredito"],
    }, por_metodo


# ---------------------------------------------------------------------------------------
# Conferência estrutural
# ---------------------------------------------------------------------------------------


def conferir_desenvolvimento(tabelas: dict[str, pd.DataFrame], gravadas: dict[str, pd.DataFrame]) -> dict:
    """Quantas unidades de até 2024 diferem entre as tabelas em uso e o desenvolvimento gravado.

    Diferença não é erro (decisão D-053): a construção que lê 2025-2026 pode mudar linha
    antiga, como a autoria de uma proposição. É dado do relatório.
    """
    ate_2024, _, _ = canonico.separar(tabelas)
    em_uso, no_disco = (registro.impressoes(t)[["tabela", "unidade", "impressao"]] for t in (ate_2024, gravadas))
    juntas = em_uso.merge(no_disco, on=["tabela", "unidade"], how="outer", suffixes=("_em_uso", "_no_disco"), indicator="lado")
    saida = {}
    for nome in sorted({*tabelas, *gravadas}):
        da_tabela = juntas[juntas["tabela"] == nome]
        nas_duas = da_tabela[da_tabela["lado"] == "both"]
        conta = {
            "so_na_base_em_uso": int((da_tabela["lado"] == "left_only").sum()),
            "so_no_desenvolvimento_gravado": int((da_tabela["lado"] == "right_only").sum()),
            "com_conteudo_diferente": int((nas_duas["impressao_em_uso"] != nas_duas["impressao_no_disco"]).sum()),
        }
        saida[nome] = {"unidades": len(da_tabela), "diferem": sum(conta.values()), **conta}
    return {"por_tabela": saida, "unidades_que_diferem": sum(t["diferem"] for t in saida.values())}


# ---------------------------------------------------------------------------------------
# Percurso único: prova e ensaio
# ---------------------------------------------------------------------------------------


def _gravar_previsoes(por_metodo: dict[str, pd.DataFrame], pasta: Path) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    for metodo, tabela in por_metodo.items():
        tabela[list(rodada.COLUNAS)].to_parquet(pasta / f"{metodo}.parquet", index=False)


def executar(
    r: Rodada,
    origem: Callable[[], dict[str, pd.DataFrame]],
    gravadas: dict[str, pd.DataFrame],
    pasta_das_previsoes: Path,
    horizontes: Sequence[str] = HORIZONTES,
) -> dict:
    """O caminho inteiro sobre as tabelas que `origem` entrega. A prova e o ensaio passam por aqui."""
    tabelas = origem()
    conferencia = conferir_desenvolvimento(tabelas, gravadas)
    base = Base(tabelas)
    del tabelas
    saida: dict = {"conferencia_do_desenvolvimento": conferencia, "horizontes": {}, "ln2": round(ciclo.LN_2, medidas.CASAS)}
    for horizonte in horizontes:
        saida["horizontes"][horizonte], por_metodo = rodar_horizonte(base, r, horizonte)
        _gravar_previsoes(por_metodo, pasta_das_previsoes / horizonte)
        del por_metodo
    saida["vereditos"] = {horizonte: medido["veredito"] for horizonte, medido in saida["horizontes"].items()}
    return saida


# ---------------------------------------------------------------------------------------
# Procedência
# ---------------------------------------------------------------------------------------


def _git(raiz: Path, *argumentos: str) -> str:
    return subprocess.run(["git", *argumentos], cwd=raiz, capture_output=True, text=True).stdout


def _agora() -> datetime:
    return datetime.now(registro.FUSO)


def versoes() -> dict:
    """Python e as dependências de `requirements.txt`, como estão instaladas."""
    instaladas = {}
    for nome in re.findall(r"^([\w.-]+)==", DEPENDENCIAS.read_text(encoding="utf-8"), re.MULTILINE):
        try:
            instaladas[nome] = metadata.version(nome)
        except metadata.PackageNotFoundError:
            instaladas[nome] = None
    return {"python": platform.python_version(), "dependencias": instaladas}


def _procedencia(captura: str, raiz: Path) -> dict:
    """De que código e de que ambiente saem os números. Lida no começo: o que mudar durante a execução não vale para ela."""
    pendentes = _git(raiz, "status", "--porcelain", "--", *ciclo.CODIGO_DO_CICLO).splitlines()
    return {
        "captura": captura,
        "commit": _git(raiz, "rev-parse", "HEAD").strip() or None,
        "alteracoes_fora_do_commit": sorted(linha[3:] for linha in pendentes),
        "versoes": versoes(),
    }


def _tempo(inicio: datetime, relogio: float) -> dict:
    return {"inicio": inicio.isoformat(timespec="seconds"), "segundos": round(time.monotonic() - relogio, 1)}


# ---------------------------------------------------------------------------------------
# Os dois comandos
# ---------------------------------------------------------------------------------------


def _desenvolvimento(captura: str, raiz: Path) -> dict[str, pd.DataFrame]:
    return placar_das_regras.tabelas_de_desenvolvimento(captura, raiz / "dados/canonico")


def ensaiar(captura: str, raiz: Path | str = ".") -> Path:
    """O caminho da prova sobre o desenvolvimento gravado. Não abre nada e pode ser repetido."""
    raiz, inicio, relogio = Path(raiz), _agora(), time.monotonic()
    procedencia, gravadas = _procedencia(captura, raiz), _desenvolvimento(captura, raiz)
    if (canonico.lado_de(gravadas["votacoes"]["data"]) != "desenvolvimento").any():
        raise lacre.ProvaLacrada("há votação de fora do desenvolvimento nas tabelas do ensaio")
    saida = executar(RODADA_DO_ENSAIO, lambda: gravadas, gravadas, raiz / PASTA_DAS_PREVISOES / captura / "prova-ensaio")
    saida = {**procedencia, "modo": "ensaio", "abertura": None, "execucao": _tempo(inicio, relogio), **saida}
    return placar_das_regras.gravar(saida, raiz / RESULTADO_DO_ENSAIO)


def _anotar_abertura(captura: str, commit: str, raiz: Path, inicio: datetime) -> dict:
    """Grava `relatorios/prova-aberta.json`. Repetição depois de falha acrescenta uma tentativa e não apaga a primeira."""
    arquivo = raiz / ABERTURA
    abertura = {
        "captura": captura,
        "commit_congelado": commit,
        "registro": lacre.REGISTRO_DE_ABERTURA,
        "sha256_do_registro": hashlib.sha256((raiz / lacre.REGISTRO_DE_ABERTURA).read_bytes()).hexdigest(),
    }
    tentativas = []
    if arquivo.exists():
        anterior = json.loads(arquivo.read_text(encoding="utf-8"))
        tentativas = anterior.pop("tentativas")
        if anterior != abertura:
            raise lacre.ProvaLacrada(f"a prova já foi aberta em {tentativas[0]} com outro método, registro ou captura ({ABERTURA})")
    abertura["tentativas"] = [*tentativas, inicio.isoformat(timespec="seconds")]
    placar_das_regras.gravar(abertura, arquivo)
    return abertura


def abrir(captura: str, raiz: Path | str = ".") -> Path:
    """Abre a prova e grava `relatorios/prova.json`. Só acontece uma vez, e não há como forçar."""
    raiz, inicio, relogio = Path(raiz), _agora(), time.monotonic()
    if (raiz / RESULTADO).exists() or _git(raiz, "log", "--all", "--format=%H", "--", RESULTADO).strip():
        raise lacre.ProvaLacrada(f"a prova já foi aberta: {RESULTADO} existe, no disco ou no histórico do Git")
    commit = lacre.commit_congelado(raiz)
    # O que pode falhar sem abrir a prova falha aqui, antes de ela contar como aberta.
    bruto = raiz / "dados/bruto" / captura
    if not bruto.is_dir():
        raise FileNotFoundError(f"sem arquivos brutos em {bruto}: rode `make base` antes")
    fontes.definir_captura(captura)
    procedencia, gravadas = _procedencia(captura, raiz), _desenvolvimento(captura, raiz)
    abertura = _anotar_abertura(captura, commit, raiz, inicio)
    saida = executar(RODADA_DA_PROVA, lambda: lacre.abrir_prova(bruto, raiz), gravadas, raiz / PASTA_DAS_PREVISOES / captura / "prova")
    saida = {**procedencia, "modo": "prova", "abertura": abertura, "execucao": _tempo(inicio, relogio), **saida}
    return placar_das_regras.gravar(saida, raiz / RESULTADO)
