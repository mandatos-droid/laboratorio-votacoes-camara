"""Roda um ciclo de modelagem: ajusta no treino, prevê o teste, mede e compara com as regras.

    python -m lab ciclo 1    ->    relatorios/ciclo-1.json

O que o ciclo faz está em `docs/ciclos/ciclo-<n>.md`, escrito antes de qualquer medida.
Sem esse registro versionado, ou com o resultado já gravado, o programa não roda. Em cada rodada e horizonte:

    modelo-arvores   ajusta com as variáveis das votações de treino e prevê as de teste
    modelo-regras    parte o treino pelo dia do meio, conta as regras na primeira metade,
                     ajusta a regressão na segunda e prevê o teste com as regras contadas
                     no treino inteiro, que são as previsões já gravadas por `make regras`

O desfecho entra em dois pontos. No treino, por `rodada.desfechos` e
`rodada.juntar_desfecho`, para ajustar. No teste, copiado das previsões da regra 1 depois
de a previsão do modelo existir, para medir. Nenhum modelo recebe o segundo.

Três leituras que o registro não fecha, feitas aqui:

- **Dia do meio.** É a mediana dos dias distintos que têm votação no treino, e não a data
  do meio do calendário nem a votação do meio. Com número ímpar de dias, o do meio fica na
  primeira metade. Um dia nunca é dividido.
- **"Vence em todas as rodadas"** é o mesmo candidato vencendo em cada uma. Eram duas no
  ciclo 1 e são três desde o protocolo 2.0 (seção 3).
- **Distância para 0,693** é ln 2 menos o log loss: positiva quando o método é melhor que
  dizer 50% para todo mundo.
"""

from __future__ import annotations

import json
import math
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from . import lacre, medidas, modelos, placar_das_regras, regras, rodada
from .contrato_dos_modelos import CHAVE, REGRAS_DO_MODELO_REGRAS, VARIAVEIS_POR_HORIZONTE
from .previsao import ARQUIVO_DAS_MEDIDAS, COLUNAS_DE_RECORTE, PASTA_DAS_PREVISOES, REGRAS_POR_HORIZONTE, RODADAS, VOTOS_DO_ALVO, Rodada
from .tempo import HORIZONTES, Base

LINHA = ["id_votacao", "id_deputado"]
ENTRADAS_DO_MODELO_REGRAS = tuple(f"regra-{n}" for n in REGRAS_DO_MODELO_REGRAS)
VENCE = (medidas.VENCE_COM_RELEVANCIA, medidas.VENCE_SEM_RELEVANCIA)
LN_2 = math.log(2)
TOLERANCIA = 1.5 * 10**-medidas.CASAS  # os números de `relatorios/regras.json` vêm arredondados
# O que decide os números do ciclo. Alteração aqui, fora de commit, é anotada no resultado.
CODIGO_DO_CICLO = ("lab", "requirements.txt", ARQUIVO_DAS_MEDIDAS)


class CicloRecusado(RuntimeError):
    """O ciclo não pode rodar como está pedido."""


# ---------------------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------------------


def _git(raiz: Path | str, *argumentos: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *argumentos], cwd=raiz, capture_output=True, text=True)


def recusar_ja_medido(numero: int, raiz: Path | str = ".") -> None:
    """Um ciclo é medido uma vez: recusa se o resultado existe no disco ou em qualquer ponto do histórico do Git."""
    resultado = f"relatorios/ciclo-{numero}.json"
    try:
        existe = (Path(raiz) / resultado).exists() or bool(lacre.commits_com(Path(raiz), resultado))
    except lacre.ProvaLacrada as erro:  # histórico incompleto ou ilegível
        raise CicloRecusado(f"não dá para saber se já foi medido: {erro}") from erro
    if existe:
        fim = "o resultado é do primeiro experimento e não se refaz" if numero == 1 else "o resultado não se refaz"
        raise CicloRecusado(f"o ciclo {numero} já foi medido ({resultado} existe, no disco ou no histórico do Git); {fim}")


def conferir_registro(numero: int, raiz: Path | str = ".") -> dict:
    """Recusa o ciclo já medido ou sem registro versionado. Devolve o registro, o commit e o que está fora dele."""
    registro = f"docs/ciclos/ciclo-{numero}.md"
    if not (Path(raiz) / registro).is_file():
        raise CicloRecusado(f"{registro} não existe: o ciclo é escrito antes de ser medido")
    if _git(raiz, "ls-files", "--error-unmatch", registro).returncode != 0:
        raise CicloRecusado(f"{registro} não está versionado")
    if _git(raiz, "status", "--porcelain", "--", registro).stdout.strip():
        raise CicloRecusado(f"{registro} foi alterado e a alteração não está em commit")
    recusar_ja_medido(numero, raiz)
    if numero not in modelos.CANDIDATOS:
        raise CicloRecusado(f"o ciclo {numero} não tem candidatos em lab/modelos.py")
    commit = _git(raiz, "rev-parse", "HEAD")
    if commit.returncode != 0:
        raise CicloRecusado("não há commit: o resultado não teria a que código se referir")
    pendentes = _git(raiz, "status", "--porcelain", "--", *CODIGO_DO_CICLO).stdout.splitlines()
    return {"registro": registro, "commit": commit.stdout.strip(), "alteracoes_fora_do_commit": sorted(linha[3:] for linha in pendentes)}


# ---------------------------------------------------------------------------------------
# Regras: referência e entrada do modelo-regras
# ---------------------------------------------------------------------------------------


def _alargar(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por (votação, deputado) e uma coluna por regra, com a probabilidade dela."""
    larga = previsoes.pivot(index=LINHA, columns="metodo", values="p_sim").sort_index()
    larga.columns.name = None
    if larga.isna().any(axis=None):
        raise ValueError("as regras não cobrem as mesmas linhas")
    return larga


def ler_regras(captura: str, r: Rodada, horizonte: str, pasta: Path | str = PASTA_DAS_PREVISOES) -> dict[str, pd.DataFrame]:
    """As previsões gravadas de cada regra do horizonte, conferidas: mesmas linhas, na mesma ordem."""
    nomes = [f"regra-{n}" for n in REGRAS_POR_HORIZONTE[horizonte]]
    tabelas = {nome: rodada.ler(captura, r.numero, horizonte, nome, pasta).sort_values(LINHA).reset_index(drop=True) for nome in nomes}
    primeira = tabelas[nomes[0]][[*LINHA, "voto"]]
    for nome, tabela in tabelas.items():
        if not tabela[[*LINHA, "voto"]].equals(primeira):
            raise ValueError(f"rodada {r.numero}, {horizonte}: {nome} não tem as mesmas linhas e votos de {nomes[0]}")
    return tabelas


def _log_loss(previsoes: pd.DataFrame) -> float:
    alvo = medidas.alvo_voto(previsoes)
    return medidas.log_loss(alvo["p_sim"], alvo["sim"])


def referencia(medido: dict, tabelas: dict[str, pd.DataFrame]) -> str:
    """A melhor regra segundo `relatorios/regras.json`, conferida contra as previsões gravadas.

    Refaz o log loss de cada regra. Para se ele diferir do publicado (as previsões em disco
    são de outra execução) ou se a apontada não for a de menor log loss.
    """
    perdas = {nome: _log_loss(tabela) for nome, tabela in tabelas.items()}
    if set(perdas) != set(medido["regras"]):
        raise ValueError(f"as regras medidas não são as do horizonte: {sorted(medido['regras'])}")
    for nome, perda in perdas.items():
        publicado = medido["regras"][nome]["geral"]["log_loss"]["valor"]
        if abs(perda - publicado) > TOLERANCIA:
            raise ValueError(f"{nome}: log loss {perda:.6f} nas previsões gravadas e {publicado} no relatório; rode `make regras`")
    melhor = min(perdas, key=lambda nome: (perdas[nome], nome))
    if medido["melhor_regra"] != melhor:
        raise ValueError(f"o relatório aponta {medido['melhor_regra']}, mas a de menor log loss é {melhor}")
    return melhor


# ---------------------------------------------------------------------------------------
# Ajuste, só com o treino
# ---------------------------------------------------------------------------------------


def partir_treino(base: Base, r: Rodada) -> Rodada:
    """As duas metades do treino, na forma de uma rodada: contar as regras em uma, prever a outra."""
    ids = rodada.votacoes_do_periodo(base, r.treino)
    catalogo = base.ate("votacoes", pd.Timestamp("2200-01-01"))
    dias = sorted(catalogo.loc[catalogo["id_votacao"].isin(ids), "data"].unique())
    if len(dias) < 2:
        raise ValueError(f"rodada {r.numero}: o treino tem {len(dias)} dia(s) de votação e não pode ser partido")
    meio, seguinte = (pd.Timestamp(d).date().isoformat() for d in dias[(len(dias) - 1) // 2 :][:2])
    return Rodada(r.numero, (r.treino[0], meio), (seguinte, r.treino[1]))


def ajustar_regras(base: Base, r: Rodada, horizonte: str) -> tuple[modelos.ModeloRegras, dict]:
    """Conta as regras na primeira metade do treino e ajusta a regressão na segunda."""
    metades = partir_treino(base, r)
    do_horizonte = [regra for regra in regras.REGRAS if regra.numero in REGRAS_POR_HORIZONTE[horizonte] and regra.numero in REGRAS_DO_MODELO_REGRAS]
    previsoes = rodada.juntar_desfecho(base, rodada.prever(base, metades, horizonte, do_horizonte))
    previsoes = previsoes[previsoes["voto"].isin(VOTOS_DO_ALVO)]
    entrada = _alargar(previsoes)
    voto = previsoes[previsoes["metodo"] == "regra-1"].set_index(LINHA)["voto"].reindex(entrada.index)
    modelo = modelos.ModeloRegras()
    modelo.ajustar(entrada.reset_index(drop=True), (voto == "Sim").to_numpy().astype(int))
    return modelo, {
        "regras_contadas_em": list(metades.treino),
        "regressao_ajustada_em": list(metades.teste),
        "votacoes": int(entrada.index.get_level_values("id_votacao").nunique()),
        "votos": len(entrada),
        "coeficientes": {nome: round(valor, medidas.CASAS) for nome, valor in modelo.coeficientes().items()},
    }


def conferir_variaveis(tabela: pd.DataFrame, horizonte: str) -> pd.DataFrame:
    """Só a chave, o dia e as variáveis do horizonte, sem linha repetida. Coluna a mais é recusada."""
    esperadas = {*CHAVE, "dia", *VARIAVEIS_POR_HORIZONTE[horizonte]}
    if set(tabela.columns) != esperadas:
        raise ValueError(f"variáveis de {horizonte} fora do contrato: {sorted(set(tabela.columns) ^ esperadas)}")
    if not (tabela["horizonte"] == horizonte).all():
        raise ValueError(f"a tabela de {horizonte} tem linha de outro horizonte")
    if tabela.duplicated(LINHA).any():
        raise ValueError(f"variáveis de {horizonte}: há linha repetida")
    return tabela


def ajustar_arvores(base: Base, r: Rodada, horizonte: str, tabela: pd.DataFrame) -> tuple[modelos.ModeloArvores, dict]:
    """Ajusta com as linhas do treino em que o voto foi Sim ou Não."""
    ids = rodada.votacoes_do_periodo(base, r.treino)
    sem_variaveis = set(ids) - set(tabela["id_votacao"])
    if sem_variaveis:
        raise ValueError(f"rodada {r.numero}, {horizonte}: {len(sem_variaveis)} votação(ões) de treino sem variáveis")
    votos = rodada.desfechos(base, ids).astype({"id_deputado": "int64"})
    votos = votos[votos["voto"].isin(VOTOS_DO_ALVO)]
    # A ordem das linhas é fixada porque o ajuste sorteia linhas para montar as faixas.
    treino = tabela[tabela["id_votacao"].isin(ids)].merge(votos, on=LINHA, how="inner", validate="one_to_one").sort_values(LINHA)
    modelo = modelos.ModeloArvores()
    modelo.ajustar(treino[list(VARIAVEIS_POR_HORIZONTE[horizonte])], (treino["voto"] == "Sim").to_numpy().astype(int))
    return modelo, {"ajustado_em": list(r.treino), "votacoes": int(treino["id_votacao"].nunique()), "votos": len(treino)}


# ---------------------------------------------------------------------------------------
# Previsão do teste
# ---------------------------------------------------------------------------------------


def montar_previsoes(nome: str, p_sim: np.ndarray, regra_1: pd.DataFrame) -> pd.DataFrame:
    """A previsão do modelo na forma das regras; o desfecho e os recortes são os da regra 1."""
    copiadas = [*LINHA, "horizonte", "voto", *COLUNAS_DE_RECORTE, "orientacao"]
    return regra_1[copiadas].assign(metodo=nome, p_sim=p_sim, grupo="", regra_que_valeu=0)[list(rodada.COLUNAS)]


def _linhas_do_teste(tabela: pd.DataFrame, regra_1: pd.DataFrame, horizonte: str) -> pd.DataFrame:
    """As variáveis das votações de teste, nas linhas e na ordem das regras, sem mais coluna nenhuma."""
    teste = tabela[tabela["id_votacao"].isin(regra_1["id_votacao"].unique())].sort_values(LINHA).reset_index(drop=True)
    if len(teste) != len(regra_1) or not all(np.array_equal(teste[c].to_numpy(), regra_1[c].to_numpy()) for c in LINHA):
        raise ValueError(f"{horizonte}: as variáveis do teste não cobrem exatamente as linhas das regras")
    return teste[list(VARIAVEIS_POR_HORIZONTE[horizonte])]


# ---------------------------------------------------------------------------------------
# Ciclo
# ---------------------------------------------------------------------------------------


def _absoluto(perda: float) -> dict:
    return {"log_loss": round(perda, medidas.CASAS), "distancia_para_ln2": round(LN_2 - perda, medidas.CASAS)}


def rodar_horizonte(base: Base, captura: str, r: Rodada, horizonte: str, medido: dict, variaveis: pd.DataFrame, pasta: Path | str = PASTA_DAS_PREVISOES) -> dict:
    """Os dois candidatos em uma rodada e um horizonte. Grava as previsões e devolve as medidas."""
    das_regras = ler_regras(captura, r, horizonte, pasta)
    regra_1 = das_regras["regra-1"]
    if set(regra_1["id_votacao"]) != set(rodada.votacoes_do_periodo(base, r.teste)):
        raise ValueError(f"rodada {r.numero}, {horizonte}: as previsões das regras não são das votações de teste")
    melhor = referencia(medido, das_regras)
    entradas = {
        modelos.ModeloRegras.nome: pd.DataFrame({nome: tabela["p_sim"] for nome, tabela in das_regras.items() if nome in ENTRADAS_DO_MODELO_REGRAS}),
        modelos.ModeloArvores.nome: _linhas_do_teste(variaveis, regra_1, horizonte),
    }
    ajustados = {
        modelos.ModeloRegras.nome: ajustar_regras(base, r, horizonte),
        modelos.ModeloArvores.nome: ajustar_arvores(base, r, horizonte, variaveis),
    }
    saida = {
        "treino": list(r.treino),
        "teste": list(r.teste),
        "votacoes_de_teste": int(regra_1["id_votacao"].nunique()),
        "referencia": {"metodo": melhor, **_absoluto(_log_loss(das_regras[melhor]))},
        "candidatos": {},
    }
    for nome, (modelo, ajuste) in ajustados.items():
        previsoes = montar_previsoes(nome, modelo.prever(entradas[nome]), regra_1)
        rodada.gravar(previsoes, captura, r.numero, pasta)
        comparacao = medidas.comparar(previsoes, das_regras[melhor])
        saida["candidatos"][nome] = {
            "ajuste": ajuste,
            **_absoluto(_log_loss(previsoes)),
            "medidas": medidas.resumo(previsoes),
            "comparacao": comparacao,
            "veredito": comparacao["veredito"],
        }
    return saida


def ganho_do_ciclo(rodadas: dict) -> dict:
    """Há ganho se o mesmo candidato vence a referência em todas as rodadas de algum horizonte.

    "Vence" vale com ou sem relevância (`docs/ciclos/ciclo-1.md`, "O que conta como ganho").
    Faltando uma das rodadas do protocolo, não há ganho.
    """
    vereditos: dict[str, dict[str, dict[str, str]]] = {}
    for nome_da_rodada, horizontes in rodadas.items():
        for horizonte, medido in horizontes.items():
            for candidato, dele in medido["candidatos"].items():
                vereditos.setdefault(horizonte, {}).setdefault(candidato, {})[nome_da_rodada] = dele["veredito"]
    por_horizonte = {}
    for horizonte, candidatos in vereditos.items():
        vencem = sorted(c for c, v in candidatos.items() if len(v) == len(RODADAS) and all(x in VENCE for x in v.values()))
        por_horizonte[horizonte] = {"ganho": bool(vencem), "vencem_em_todas_as_rodadas": vencem, "vereditos": candidatos}
    return {"ganho": any(h["ganho"] for h in por_horizonte.values()), "por_horizonte": por_horizonte}


def _ler_variaveis(captura: str, horizonte: str) -> pd.DataFrame:
    from . import variaveis

    return variaveis.ler(captura, horizonte)


def rodar(
    base: Base,
    captura: str,
    numero: int = 1,
    *,
    rodadas: Sequence[Rodada] = RODADAS,
    horizontes: Sequence[str] = HORIZONTES,
    ler_variaveis: Callable[[str, str], pd.DataFrame] = _ler_variaveis,
    pasta_das_previsoes: Path | str = PASTA_DAS_PREVISOES,
    medidas_das_regras: Path | str = ARQUIVO_DAS_MEDIDAS,
    raiz: Path | str = ".",
) -> dict:
    """Roda o ciclo inteiro. Os argumentos nomeados existem para os testes."""
    registro = conferir_registro(numero, raiz)
    medido = json.loads(Path(medidas_das_regras).read_text(encoding="utf-8"))
    if medido["captura"] != captura:
        raise CicloRecusado(f"as regras foram medidas na captura {medido['captura']}, e o ciclo pede {captura}")
    saida: dict = {"captura": captura, "ciclo": numero, **registro, "ln2": round(LN_2, medidas.CASAS), "rodadas": {f"rodada-{r.numero}": {} for r in rodadas}}
    for horizonte in horizontes:  # por fora, para ler a tabela de variáveis uma vez só
        variaveis = conferir_variaveis(ler_variaveis(captura, horizonte), horizonte)
        for r in rodadas:
            nome = f"rodada-{r.numero}"
            saida["rodadas"][nome][horizonte] = rodar_horizonte(base, captura, r, horizonte, medido["rodadas"][nome][horizonte], variaveis, pasta_das_previsoes)
        del variaveis
    saida["ganho_do_ciclo"] = ganho_do_ciclo(saida["rodadas"])
    return saida


def gravar(saida: dict, destino: Path | str | None = None) -> Path:
    """Grava `relatorios/ciclo-<n>.json`, na mesma forma estável de `relatorios/regras.json`."""
    return placar_das_regras.gravar(saida, destino or f"relatorios/ciclo-{saida['ciclo']}.json")
