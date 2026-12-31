"""O laboratório: roda um ciclo registrado em `ciclos/ciclo-<n>.toml` (protocolo 2.0, seção 3).

    python -m lab laboratorio <n>         ->  relatorios/ciclo-<n>.json e duas linhas no livro
    python -m lab laboratorio --campeao   ->  refaz só o campeão e confere com o publicado

As formas e os nomes são os de `lab/contrato_do_laboratorio.py`; o formato do arquivo de ciclo
está explicado em `ciclos/LEIAME.md`. O ciclo 1 é de antes e fica em `lab/ciclo.py`, de onde
vêm o corte do treino, a forma das previsões e as conferências.

Ordem de uma execução: ler o registro e conferir o Git; escrever o início no livro; só então
ler dado; em cada horizonte e rodada, refazer o campeão e conferi-lo com o publicado, ajustar
os candidatos, prever e medir; gravar as previsões, depois o resultado; escrever o fim no livro.

O desfecho do teste vem nas previsões das regras e só é usado para medir. Os modelos recebem as
entradas do teste sem ele (`Etapa.entradas_do_teste`).

O que vai ao livro: tudo que acontece depois da linha de início, inclusive erro, Ctrl-C e sinal.
Recusa anterior a ela (registro inválido ou fora de commit, código alterado, livro ilegível,
ciclo já medido) não vai: nada foi lido e nada foi medido.

Leituras que o contrato não fecha, feitas aqui:

- **Sem valor.** Nulo, texto vazio e "ausente" são a mesma coisa, escrita "ausente"
  (`rotulos`). O recorte pode pedir "ausente" pelo nome. Em `separado_por`, "ausente" não é um
  valor da variável: nunca ganha modelo próprio e fica com o geral.
- **Grupo com um voto só.** Valor com votos bastantes, mas todos Sim ou todos Não no treino, não
  tem o que ajustar. Fica com o modelo geral, e o resultado diz quais foram.
- **Valor do recorte que não existe** em linha nenhuma das variáveis do horizonte é erro, e não
  recorte vazio.
- **Ciclo já medido** é o que tem resultado no disco ou execução concluída no livro.
"""

from __future__ import annotations

import json
import math
import os
import re
import signal
import threading
import time
import tomllib
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import MISSING, dataclass, fields
from datetime import datetime, timezone
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from . import ciclo, coleta, medidas, modelos, placar_das_regras, prova, regras, rodada, variaveis
from .ciclo import LINHA, CicloRecusado
from .contrato_do_laboratorio import (
    ALVOS,
    CAMPEOES,
    CAMPOS_DO_FIM,
    CAMPOS_DO_INICIO,
    CODIGO_DO_LABORATORIO,
    CONFERENCIA_DO_CAMPEAO,
    FAMILIAS,
    LIVRO_DE_EXECUCOES,
    MAXIMO_DE_CANDIDATOS,
    PARAMETROS,
    PASTA_DAS_PREVISOES_DO_CICLO,
    PASTA_DOS_CICLOS,
    PRIMEIRO_CICLO,
    RESULTADO_DO_CICLO,
    SITUACOES,
    TODAS,
    TREINOS,
    USOS_DA_RODADA_3_ANTES_DO_LABORATORIO,
    Candidato,
    Ciclo,
    Recorte,
)
from .contrato_dos_modelos import PASTA_DAS_VARIAVEIS, VARIAVEIS, VARIAVEIS_POR_HORIZONTE
from .previsao import ARQUIVO_DAS_MEDIDAS, COLUNAS_DE_RECORTE, PASTA_DAS_PREVISOES, REGRAS_POR_HORIZONTE, RODADAS, VOTOS_DO_ALVO, Rodada
from .tempo import HORIZONTES, Base

CONCLUIDA, FALHOU = SITUACOES
AUSENTE = modelos.AUSENTE_EM_TEXTO
OUTROS = "(outros)"
MINIMO_NA_DESCRICAO = 200  # valor com menos votos do que isto é descrito dentro de OUTROS
CATEGORICAS = {v.nome for v in VARIAVEIS if v.tipo == "categoria"}
PARAMETROS_INTEIROS = ("arvores", "folhas", "minimo_por_folha")
MODELOS = {"regras": modelos.ModeloRegras, "arvores": modelos.ModeloArvores}
SINAIS = (signal.SIGTERM, signal.SIGHUP)
_NOME = re.compile(r"[a-z0-9-]+")


class CampeaoNaoReproduzido(RuntimeError):
    """O campeão refeito não dá o número publicado: o programa não mede o que a primeira prova mediu."""


class Interrompida(BaseException):
    """O processo recebeu um sinal para terminar. Não é `Exception`, para ninguém no caminho a engolir."""


# ---------------------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------------------


def caminho_do_registro(numero: int) -> str:
    return f"{PASTA_DOS_CICLOS}/ciclo-{numero}.toml"


def _ler_toml(numero: int, raiz: Path | str) -> dict:
    arquivo = Path(raiz) / caminho_do_registro(numero)
    if not arquivo.is_file():
        raise CicloRecusado(f"{caminho_do_registro(numero)} não existe: o ciclo é escrito antes de ser medido")
    try:
        return tomllib.loads(arquivo.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as erro:
        raise CicloRecusado(f"{caminho_do_registro(numero)} não é um TOML válido: {erro}") from erro


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise CicloRecusado(mensagem)


def _conferir_chaves(dado: object, classe: type, onde: str) -> None:
    """Só os campos da classe do contrato, e todos os que não têm padrão."""
    _exigir(isinstance(dado, dict), f"{onde}: tem de ser uma tabela")
    aceitas = {c.name for c in fields(classe)}
    obrigatorias = {c.name for c in fields(classe) if c.default is MISSING and c.default_factory is MISSING}
    estranhas, faltam = sorted(set(dado) - aceitas), sorted(obrigatorias - set(dado))
    _exigir(not estranhas, f"{onde}: chave desconhecida: {', '.join(estranhas)}")
    _exigir(not faltam, f"{onde}: falta {', '.join(faltam)}")


def _inteiro(valor: object) -> bool:
    return isinstance(valor, int) and not isinstance(valor, bool)


def _texto(valor: object, onde: str) -> str:
    _exigir(isinstance(valor, str) and bool(valor.strip()), f"{onde}: tem de ser um texto não vazio")
    return valor


def _lista(valor: object, onde: str, vazia: bool = False) -> tuple:
    _exigir(isinstance(valor, list), f"{onde}: tem de ser uma lista")
    _exigir(vazia or bool(valor), f"{onde}: a lista está vazia")
    _exigir(all(isinstance(v, str) or _inteiro(v) for v in valor), f"{onde}: só textos ou números inteiros")
    _exigir(len(set(valor)) == len(valor), f"{onde}: há valor repetido")
    return tuple(valor)


def _categorica(nome: object, horizontes: Sequence[str], onde: str) -> str:
    _exigir(isinstance(nome, str) and nome in CATEGORICAS, f"{onde}: {nome!r} não é uma variável categórica do contrato")
    faltam = [h for h in horizontes if nome not in VARIAVEIS_POR_HORIZONTE[h]]
    _exigir(not faltam, f"{onde}: {nome} não existe em {', '.join(faltam)}")
    return nome


def _existentes(familia: str, horizonte: str) -> tuple:
    return REGRAS_POR_HORIZONTE[horizonte] if familia == "regras" else VARIAVEIS_POR_HORIZONTE[horizonte]


def entradas_do_horizonte(candidato: Candidato, horizonte: str) -> tuple:
    """As entradas que valem no horizonte: as da lista que existem nele, menos as de `sem`."""
    existentes = _existentes(candidato.familia, horizonte)
    pedidas = existentes if candidato.entradas == TODAS else candidato.entradas
    return tuple(e for e in existentes if e in pedidas and e not in candidato.sem)


def _parametros(dado: object, familia: str, onde: str) -> dict:
    _exigir(isinstance(dado, dict), f"{onde}: parametros tem de ser uma tabela")
    _exigir(set(dado) == set(PARAMETROS[familia]), f"{onde}: parametros tem de trazer exatamente {', '.join(PARAMETROS[familia])}; veio {', '.join(sorted(dado)) or 'nada'}")
    for nome, valor in dado.items():
        numero = isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor)
        _exigir(numero and valor > 0, f"{onde}: o parâmetro {nome} tem de ser um número positivo")
        _exigir(nome not in PARAMETROS_INTEIROS or _inteiro(valor), f"{onde}: o parâmetro {nome} tem de ser inteiro")
    _exigir(dado.get("folhas", 2) >= 2, f"{onde}: o parâmetro folhas tem de ser pelo menos 2")
    return dict(dado)


def _candidato(dado: object, horizontes: Sequence[str], recorte: Recorte | None, posicao: int) -> Candidato:
    onde = f"candidato {posicao}"
    _conferir_chaves(dado, Candidato, onde)
    nome = dado["nome"]
    _exigir(isinstance(nome, str) and bool(_NOME.fullmatch(nome)), f"{onde}: o nome {nome!r} só pode ter letras minúsculas, números e hífen")
    _exigir(nome not in {c.nome for c in CAMPEOES.values()}, f"{onde}: {nome} é o nome do campeão")
    onde = f"candidato {nome}"
    familia = dado["familia"]
    _exigir(familia in FAMILIAS, f"{onde}: família {familia!r} desconhecida; valem {', '.join(FAMILIAS)}")
    parametros = _parametros(dado["parametros"], familia, onde)

    conhecidas = {e for h in HORIZONTES for e in _existentes(familia, h)}
    entradas = dado["entradas"]
    if entradas != TODAS:
        entradas = _lista(entradas, f"{onde}: entradas")
    sem = _lista(dado.get("sem", []), f"{onde}: sem", vazia=True)
    for campo, lista in (("entradas", () if entradas == TODAS else entradas), ("sem", sem)):
        estranhas = [str(e) for e in lista if e not in conhecidas]
        _exigir(not estranhas, f"{onde}: {campo} traz o que não existe em horizonte nenhum: {', '.join(estranhas)}")
    a_toa = [str(e) for e in sem if entradas != TODAS and e not in entradas]
    _exigir(not a_toa, f"{onde}: sem tira o que não está em entradas: {', '.join(a_toa)}")

    treino = dado.get("treino", TREINOS[0])
    _exigir(treino in TREINOS, f"{onde}: treino {treino!r} desconhecido; valem {', '.join(TREINOS)}")
    _exigir(treino != "recorte" or recorte is not None, f"{onde}: treino no recorte, mas o ciclo não tem recorte")
    separado_por, minimo = dado.get("separado_por", ""), dado.get("minimo_por_grupo", 0)
    _exigir(_inteiro(minimo) and minimo >= 0, f"{onde}: minimo_por_grupo tem de ser um inteiro não negativo")
    if separado_por != "":
        _categorica(separado_por, horizontes, f"{onde}: separado_por")
        _exigir(minimo > 0, f"{onde}: separado_por pede minimo_por_grupo maior que zero")
    else:
        _exigir(minimo == 0, f"{onde}: minimo_por_grupo sem separado_por")

    candidato = Candidato(nome, familia, entradas, parametros, sem, treino, separado_por, minimo)
    vazios = [h for h in horizontes if not entradas_do_horizonte(candidato, h)]
    _exigir(not vazios, f"{onde}: não sobra entrada nenhuma em {', '.join(vazios)}")
    return candidato


def ler_registro(numero: int, raiz: Path | str = ".") -> Ciclo:
    """`ciclos/ciclo-<n>.toml` na forma do contrato. Qualquer coisa fora dele é `CicloRecusado`."""
    _exigir(numero >= PRIMEIRO_CICLO, f"os ciclos do laboratório começam no {PRIMEIRO_CICLO}")
    dado = _ler_toml(numero, raiz)
    _conferir_chaves(dado, Ciclo, caminho_do_registro(numero))
    _exigir(_inteiro(dado["numero"]) and dado["numero"] == numero, f"o arquivo é o do ciclo {numero}, mas traz numero = {dado['numero']!r}")
    pergunta, espera = (_texto(dado[campo], campo) for campo in ("pergunta", "o_que_se_espera"))
    _exigir(dado["alvo"] in ALVOS, f"alvo {dado['alvo']!r} desconhecido; vale {', '.join(ALVOS)}")
    horizontes = _lista(dado["horizontes"], "horizontes")
    _exigir(set(horizontes) <= set(HORIZONTES), f"horizontes: valem {', '.join(HORIZONTES)}")
    recorte = None
    if "recorte" in dado:
        _conferir_chaves(dado["recorte"], Recorte, "recorte")
        valores = _lista(dado["recorte"]["valores"], "recorte.valores")
        _exigir(all(isinstance(v, str) and v for v in valores), "recorte.valores: só textos não vazios")
        recorte = Recorte(_categorica(dado["recorte"]["variavel"], horizontes, "recorte.variavel"), valores)
    descricoes = tuple(_categorica(v, horizontes, "descricoes") for v in _lista(dado.get("descricoes", []), "descricoes", vazia=True))
    _exigir(isinstance(dado["candidatos"], list) and 1 <= len(dado["candidatos"]) <= MAXIMO_DE_CANDIDATOS, f"candidatos: de 1 a {MAXIMO_DE_CANDIDATOS}")
    candidatos = tuple(_candidato(c, horizontes, recorte, i) for i, c in enumerate(dado["candidatos"], 1))
    _exigir(len({c.nome for c in candidatos}) == len(candidatos), "candidatos: há nome repetido")
    return Ciclo(numero, pergunta, espera, dado["alvo"], horizontes, candidatos, recorte, descricoes)


def conferir_registro(numero: int, raiz: Path | str = ".") -> dict:
    """Recusa registro ou código fora de commit. Devolve o commit em uso, o hash do registro e o commit dele."""
    arquivo = caminho_do_registro(numero)
    _exigir((Path(raiz) / arquivo).is_file(), f"{arquivo} não existe: o ciclo é escrito antes de ser medido")
    _exigir(ciclo._git(raiz, "ls-files", "--error-unmatch", arquivo).returncode == 0, f"{arquivo} não está versionado")
    _exigir(not _pendentes(raiz, arquivo), f"{arquivo} tem alteração fora de commit")
    # `--full-history` mostra também a mudança feita e desfeita em um ramo que depois foi juntado.
    commits = ciclo._git(raiz, "log", "--full-history", "--format=%H", "--", arquivo).stdout.split()
    _exigir(len(commits) == 1, f"{arquivo} foi tocado por {len(commits)} commits; o registro não muda: mudou, é outro ciclo")
    raso = Path(raiz) / ciclo._git(raiz, "rev-parse", "--git-path", "shallow").stdout.strip()
    _exigir(not raso.is_file() or commits[0] not in raso.read_text(encoding="utf-8").split(), f"o clone é raso e não mostra a história de {arquivo}: clone o repositório inteiro")
    pendentes = _pendentes(raiz, *CODIGO_DO_LABORATORIO)
    _exigir(not pendentes, f"há alteração fora de commit no que decide os números: {', '.join(pendentes)}")
    return {
        "commit": ciclo._git(raiz, "rev-parse", "HEAD").stdout.strip(),
        "sha256": coleta.sha256_do_arquivo(Path(raiz) / arquivo),
        "commit_do_registro": commits[0],
    }


def _pendentes(raiz: Path | str, *caminhos: str) -> list[str]:
    saida = ciclo._git(raiz, "status", "--porcelain", "--", *caminhos)
    _exigir(saida.returncode == 0, f"o Git não respondeu: {saida.stderr.strip()}")
    return sorted(linha[3:] for linha in saida.stdout.splitlines())


# ---------------------------------------------------------------------------------------
# Uma etapa: uma rodada em um horizonte
# ---------------------------------------------------------------------------------------


def rotulos(coluna: pd.Series) -> np.ndarray:
    """O valor de uma categórica em texto. Nulo, texto vazio e "ausente" saem todos como "ausente"."""
    valores = coluna.astype(object)
    return valores.mask(valores.isna() | (valores == ""), AUSENTE).astype(str).to_numpy(dtype=object)


def regras_a_contar(numeros: Iterable[int], horizonte: str) -> tuple[int, ...]:
    """As regras pedidas e aquelas para as quais elas descem, até a regra 1."""
    descida, todas = rodada.descida_em(horizonte), set()
    for numero in (1, *numeros):
        while numero is not None:
            todas.add(numero)
            numero = descida[numero]
    return tuple(sorted(todas))


@dataclass(frozen=True)
class Treino:
    """As linhas de treino de uma família, na ordem (votação, deputado), só com voto Sim ou Não."""

    linhas: pd.DataFrame  # LINHA
    entradas: pd.DataFrame  # uma coluna por entrada possível
    sim: np.ndarray
    ajuste: dict  # o que dizer delas no resultado


@dataclass(frozen=True)
class Etapa:
    """O que os métodos de uma rodada e de um horizonte têm em comum. O caro é feito uma vez, quando pedido."""

    base: Base
    r: Rodada
    horizonte: str
    das_regras: dict[str, pd.DataFrame]  # previsões gravadas por `make regras`, todas nas mesmas linhas e ordem
    variaveis: pd.DataFrame | None  # a tabela do horizonte; None quando nenhum método precisa dela
    numeros: tuple[int, ...]  # regras de que algum método precisa

    @property
    def regra_1(self) -> pd.DataFrame:
        return self.das_regras["regra-1"]

    @cached_property
    def variaveis_do_teste(self) -> pd.DataFrame:
        return ciclo._linhas_do_teste(self.variaveis, self.regra_1, self.horizonte)

    @cached_property
    def _treino_das_arvores(self) -> Treino:
        """As mesmas linhas de `ciclo.ajustar_arvores`, na mesma ordem."""
        ids = rodada.votacoes_do_periodo(self.base, self.r.treino)
        do_periodo = self.variaveis[self.variaveis["id_votacao"].isin(ids)]
        sem_variaveis = set(ids) - set(do_periodo["id_votacao"])
        if sem_variaveis:
            raise ValueError(f"rodada {self.r.numero}, {self.horizonte}: {len(sem_variaveis)} votação(ões) de treino sem variáveis")
        votos = rodada.desfechos(self.base, ids).astype({"id_deputado": "int64"})
        votos = votos[votos["voto"].isin(VOTOS_DO_ALVO)]
        treino = do_periodo.merge(votos, on=LINHA, how="inner", validate="one_to_one").sort_values(LINHA).reset_index(drop=True)
        ajuste = {"ajustado_em": list(self.r.treino), "linhas_do_periodo": len(do_periodo)}
        return Treino(treino[LINHA], treino[list(VARIAVEIS_POR_HORIZONTE[self.horizonte])], _sim(treino["voto"]), ajuste)

    @cached_property
    def _treino_das_regras(self) -> Treino:
        """As mesmas linhas de `ciclo.ajustar_regras`: regras contadas na primeira metade, linhas da segunda."""
        metades = ciclo.partir_treino(self.base, self.r)
        numeros = regras_a_contar(self.numeros, self.horizonte)
        previsoes = rodada.juntar_desfecho(self.base, rodada.prever(self.base, metades, self.horizonte, [regra for regra in regras.REGRAS if regra.numero in numeros]))
        linhas = int((previsoes["metodo"] == "regra-1").sum())
        previsoes = previsoes[previsoes["voto"].isin(VOTOS_DO_ALVO)]
        larga = ciclo._alargar(previsoes)
        voto = previsoes[previsoes["metodo"] == "regra-1"].set_index(LINHA)["voto"].reindex(larga.index)
        ajuste = {"regras_contadas_em": list(metades.treino), "ajustado_em": list(metades.teste), "linhas_do_periodo": linhas}
        return Treino(larga.index.to_frame(index=False)[LINHA], larga.reset_index(drop=True), _sim(voto), ajuste)

    def treino(self, familia: str) -> Treino:
        return self._treino_das_regras if familia == "regras" else self._treino_das_arvores

    def entradas_do_teste(self, familia: str) -> pd.DataFrame:
        """Nas linhas do teste e na ordem delas, sem desfecho."""
        if familia == "regras":
            return pd.DataFrame({nome: tabela["p_sim"] for nome, tabela in self.das_regras.items()})
        return self.variaveis_do_teste

    def categoria_no_treino(self, familia: str, variavel: str) -> np.ndarray:
        """O valor da categórica em cada linha de treino, pela tabela de variáveis."""
        linhas = self.treino(familia).linhas
        juntas = linhas.merge(self.variaveis[[*LINHA, variavel]], on=LINHA, how="left", validate="one_to_one", indicator="lado")
        faltam = int((juntas["lado"] != "both").sum())
        if faltam:
            raise ValueError(f"rodada {self.r.numero}, {self.horizonte}: {faltam} linha(s) de treino sem variáveis")
        return rotulos(juntas[variavel])

    def categoria_no_teste(self, variavel: str) -> np.ndarray:
        """O valor em cada linha do teste. Se as previsões também o trazem, os dois têm de ser iguais."""
        valores = rotulos(self.variaveis_do_teste[variavel])
        if variavel in COLUNAS_DE_RECORTE:
            diferem = int((valores != rotulos(self.regra_1[variavel])).sum())
            if diferem:
                raise ValueError(f"rodada {self.r.numero}, {self.horizonte}: {variavel} difere entre as variáveis e as previsões em {diferem} linha(s) do teste")
        return valores


def _sim(voto: pd.Series) -> np.ndarray:
    return (voto == "Sim").to_numpy().astype(int)


def _colunas(candidato: Candidato, horizonte: str) -> list[str]:
    entradas = entradas_do_horizonte(candidato, horizonte)
    return [f"regra-{n}" for n in entradas] if candidato.familia == "regras" else list(entradas)


def _novo(candidato: Candidato):
    return MODELOS[candidato.familia](**candidato.parametros)


@dataclass
class Ajustado:
    """Um candidato ajustado: o modelo geral e, se ele separa, os dos valores que têm o seu."""

    geral: modelos.ModeloRegras | modelos.ModeloArvores
    proprios: dict[str, modelos.ModeloRegras | modelos.ModeloArvores]

    def prever(self, entradas: pd.DataFrame, valores: np.ndarray | None = None) -> np.ndarray:
        """Cada linha pelo modelo do valor dela, se houver; senão, pelo geral."""
        p = self.geral.prever(entradas)
        for valor, modelo in self.proprios.items():
            do_valor = valores == valor
            if do_valor.any():
                p[do_valor] = modelo.prever(entradas[do_valor])
        return p


def ajustar(etapa: Etapa, candidato: Candidato, recorte: Recorte | None = None) -> tuple[Ajustado, dict]:
    """Ajusta um candidato só com o treino da rodada. Devolve também o que foi usado."""
    treino, colunas = etapa.treino(candidato.familia), _colunas(candidato, etapa.horizonte)
    usar = np.ones(len(treino.sim), dtype=bool)
    if candidato.treino == "recorte":
        usar = np.isin(etapa.categoria_no_treino(candidato.familia, recorte.variavel), recorte.valores)
        if not usar.any():
            raise ValueError(f"rodada {etapa.r.numero}, {etapa.horizonte}: {candidato.nome} não tem linha de treino no recorte")
    entradas, sim = treino.entradas.loc[usar, colunas], treino.sim[usar]
    ajustado = Ajustado(_novo(candidato), {})
    ajustado.geral.ajustar(entradas, sim)
    grupos = None
    if candidato.separado_por:
        valores = etapa.categoria_no_treino(candidato.familia, candidato.separado_por)[usar]
        votos = {valor: int((valores == valor).sum()) for valor in sorted(set(valores))}
        bastam = [v for v, n in votos.items() if n >= candidato.minimo_por_grupo and v != AUSENTE]
        de_um_lado_so = [v for v in bastam if len(set(sim[valores == v])) < 2]
        for valor in (v for v in bastam if v not in de_um_lado_so):
            ajustado.proprios[valor] = _novo(candidato)
            ajustado.proprios[valor].ajustar(entradas[valores == valor], sim[valores == valor])
        grupos = {
            "separado_por": candidato.separado_por,
            "minimo_por_grupo": candidato.minimo_por_grupo,
            "com_modelo_proprio": {v: n for v, n in votos.items() if v in ajustado.proprios},
            "no_modelo_geral": {v: n for v, n in votos.items() if v not in ajustado.proprios},
            "no_geral_por_so_ter_um_dos_votos": de_um_lado_so,
        }
    usado = {
        "familia": candidato.familia,
        "parametros": candidato.parametros,
        "entradas": colunas,
        "treino": candidato.treino,
        **treino.ajuste,
        "votacoes": int(treino.linhas.loc[usar, "id_votacao"].nunique()),
        "votos": len(sim),
        "grupos": grupos,
    }
    if candidato.familia == "regras":
        arredondar = lambda modelo: {nome: round(valor, medidas.CASAS) for nome, valor in modelo.coeficientes().items()}
        usado["coeficientes"] = {"geral": arredondar(ajustado.geral), "por_valor": {v: arredondar(m) for v, m in ajustado.proprios.items()}}
    return ajustado, usado


def prever(etapa: Etapa, candidato: Candidato, metodo: str, recorte: Recorte | None = None) -> tuple[pd.DataFrame, dict]:
    """Ajusta e prevê o teste. A previsão tem a forma das regras e traz o desfecho, juntado depois."""
    ajustado, usado = ajustar(etapa, candidato, recorte)
    entradas = etapa.entradas_do_teste(candidato.familia)[_colunas(candidato, etapa.horizonte)]
    valores = etapa.categoria_no_teste(candidato.separado_por) if candidato.separado_por else None
    return ciclo.montar_previsoes(metodo, ajustado.prever(entradas, valores), etapa.regra_1), usado


# ---------------------------------------------------------------------------------------
# Medida
# ---------------------------------------------------------------------------------------


def _arredondar(valor: float) -> float:
    return round(float(valor), medidas.CASAS)


def melhor(perdas: dict[str, float]) -> str:
    """O método de menor log loss. No empate, o primeiro em ordem alfabética."""
    return min(perdas, key=lambda nome: (perdas[nome], nome))


def _perdas(tabelas: dict[str, pd.DataFrame]) -> dict[str, float]:
    return {nome: ciclo._log_loss(tabela) for nome, tabela in tabelas.items()}


def _citar(perdas: dict[str, float], nome: str) -> dict:
    return {"metodo": nome, "log_loss": _arredondar(perdas[nome])}


def descrever(valores: np.ndarray, regra: pd.DataFrame, campeao: pd.DataFrame, candidatos: dict[str, pd.DataFrame], agrupar: bool) -> dict:
    """Por valor de uma variável, no teste inteiro: votos, log loss e parcela da diferença entre campeão e regra.

    As tabelas têm as mesmas linhas, na mesma ordem de `valores`. A contribuição de um valor é a soma,
    nos votos dele, da perda do campeão menos a da regra, dividida pela mesma soma no teste inteiro.
    As contribuições somam 1; negativa quer dizer que ali a diferença é para o lado contrário do total.
    """
    contam = regra["voto"].isin(VOTOS_DO_ALVO).to_numpy()
    sim = _sim(regra.loc[contam, "voto"])
    perda = {nome: medidas._perdas_log(t.loc[contam, "p_sim"].to_numpy(dtype="float64"), sim) for nome, t in {"regra": regra, "campeao": campeao, **{f"candidato {n}": c for n, c in candidatos.items()}}.items()}
    diferenca = perda["campeao"] - perda["regra"]
    valores = pd.Series(valores[contam], dtype=object)
    votos = valores.value_counts()
    agrupados = sorted(votos.index[votos < MINIMO_NA_DESCRICAO]) if agrupar else []
    valores = valores.mask(valores.isin(agrupados), OUTROS)
    total, por_valor = float(diferenca.sum()), {}
    for valor in sorted(set(valores)):
        do_valor = (valores == valor).to_numpy()
        por_valor[valor] = {
            "votos": int(do_valor.sum()),
            "parcela_dos_votos": _arredondar(do_valor.mean()),
            "log_loss_da_melhor_regra": _arredondar(perda["regra"][do_valor].mean()),
            "log_loss_do_campeao": _arredondar(perda["campeao"][do_valor].mean()),
            "log_loss_dos_candidatos": {nome: _arredondar(perda[f"candidato {nome}"][do_valor].mean()) for nome in candidatos},
            "contribuicao_para_a_diferenca": _arredondar(diferenca[do_valor].sum() / total) if total else None,
        }
    return {
        "melhor_regra": str(regra["metodo"].iloc[0]),
        "campeao": str(campeao["metodo"].iloc[0]),
        "diferenca_total_de_log_loss": _arredondar(diferenca.mean()),
        "agrupados_em_outros": agrupados,
        "valores": por_valor,
    }


def medir(etapa: Etapa, registro: Ciclo, campeao: tuple[pd.DataFrame, dict], candidatos: dict[str, tuple[pd.DataFrame, dict]]) -> dict:
    """As medidas de uma rodada e horizonte. As previsões chegam prontas, todas nas linhas da regra 1."""
    do_campeao = CAMPEOES[registro.alvo, etapa.horizonte].nome
    concorrentes = {**etapa.das_regras, do_campeao: campeao[0]}
    dentro = np.ones(len(etapa.regra_1), dtype=bool)
    if registro.recorte:
        dentro = np.isin(etapa.categoria_no_teste(registro.recorte.variavel), registro.recorte.valores)
        if not etapa.regra_1.loc[dentro, "voto"].isin(VOTOS_DO_ALVO).any():
            raise ValueError(f"rodada {etapa.r.numero}, {etapa.horizonte}: o recorte não tem voto Sim ou Não no teste")
    no_recorte = {nome: tabela[dentro] for nome, tabela in concorrentes.items()}
    perdas, perdas_no_inteiro = _perdas(no_recorte), _perdas(concorrentes)
    referencia, referencia_no_inteiro = melhor(perdas), melhor(perdas_no_inteiro)
    das_regras = lambda todas: melhor({nome: todas[nome] for nome in etapa.das_regras})
    votos = no_recorte["regra-1"][no_recorte["regra-1"]["voto"].isin(VOTOS_DO_ALVO)]

    medidos = {}
    for nome, (previsoes, usado) in candidatos.items():
        dele = previsoes[dentro]
        comparacao = medidas.comparar(dele, no_recorte[referencia])
        medidos[nome] = {
            "metodo": str(previsoes["metodo"].iloc[0]),
            "ajuste": usado,
            "medidas": medidas.resumo(dele),
            "comparacao": comparacao,
            "veredito": comparacao["veredito"],
            "contra_o_campeao": medidas.comparar(dele, no_recorte[do_campeao]),
            "contra_a_melhor_regra": medidas.comparar(dele, no_recorte[das_regras(perdas)]),
            "no_teste_inteiro": {
                "vale_para_o_ganho": False,
                "log_loss": _arredondar(ciclo._log_loss(previsoes)),
                "referencia": _citar(perdas_no_inteiro, referencia_no_inteiro),
                "comparacao": medidas.comparar(previsoes, concorrentes[referencia_no_inteiro]),
            },
        }
    variaveis_descritas = dict.fromkeys([*([registro.recorte.variavel] if registro.recorte else []), *registro.descricoes])
    return {
        "treino": list(etapa.r.treino),
        "teste": list(etapa.r.teste),
        "votacoes_de_teste": int(etapa.regra_1["id_votacao"].nunique()),
        "onde_e_medido": {
            "recorte": {"variavel": registro.recorte.variavel, "valores": list(registro.recorte.valores)} if registro.recorte else None,
            "votos": len(votos),
            "dias": int(votos["dia"].nunique()),
            "votacoes": int(votos["id_votacao"].nunique()),
        },
        "concorrentes_a_referencia": {nome: _arredondar(perda) for nome, perda in perdas.items()},
        "referencia": _citar(perdas, referencia),
        "campeao": {**_citar(perdas, do_campeao), "ajuste": campeao[1], "medidas": medidas.resumo(no_recorte[do_campeao]), "log_loss_no_teste_inteiro": _arredondar(perdas_no_inteiro[do_campeao])},
        "candidatos": medidos,
        "descricoes": {
            variavel: descrever(
                etapa.categoria_no_teste(variavel),
                concorrentes[das_regras(perdas_no_inteiro)],
                campeao[0],
                {nome: previsoes for nome, (previsoes, _) in candidatos.items()},
                agrupar=not (registro.recorte and variavel == registro.recorte.variavel),
            )
            for variavel in variaveis_descritas
        },
    }


# ---------------------------------------------------------------------------------------
# Campeão
# ---------------------------------------------------------------------------------------


def ler_publicados(alvo: str, horizontes: Sequence[str], raiz: Path | str = ".") -> dict[tuple[int, str], dict]:
    """O log loss publicado do campeão, por rodada e horizonte. Recusa se o método publicado não for o campeão."""
    publicados = {}
    for numero, arquivo in CONFERENCIA_DO_CAMPEAO.items():
        dado = json.loads((Path(raiz) / arquivo).read_text(encoding="utf-8"))
        for horizonte in horizontes:
            modelo, campeao = dado["horizontes"][horizonte]["modelo"], CAMPEOES[alvo, horizonte].nome
            if modelo["metodo"] != campeao:
                raise CampeaoNaoReproduzido(f"{arquivo}, {horizonte}: o método publicado é {modelo['metodo']}, e o campeão é {campeao}")
            publicados[numero, horizonte] = {"arquivo": arquivo, "publicado": modelo["log_loss"]}
    return publicados


def comparar_com_o_publicado(etapa: Etapa, previsoes: pd.DataFrame, publicados: dict[tuple[int, str], dict]) -> dict | None:
    """O log loss do campeão no teste inteiro ao lado do publicado. None na rodada que não tem publicado."""
    publicado = publicados.get((etapa.r.numero, etapa.horizonte))
    if publicado is None:
        return None
    obtido = _arredondar(ciclo._log_loss(previsoes))
    return {**publicado, "obtido": obtido, "igual": obtido == publicado["publicado"]}


# ---------------------------------------------------------------------------------------
# Percurso
# ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Fonte:
    """De onde vêm os dados, todos abaixo de `raiz`. Só desenvolvimento."""

    captura: str
    raiz: Path

    @cached_property
    def base(self) -> Base:
        return Base(placar_das_regras.tabelas_de_desenvolvimento(self.captura, self.raiz / "dados/canonico"))

    @cached_property
    def medido(self) -> dict:
        medido = json.loads((self.raiz / ARQUIVO_DAS_MEDIDAS).read_text(encoding="utf-8"))
        if medido["captura"] != self.captura:
            raise CicloRecusado(f"as regras foram medidas na captura {medido['captura']}, e o ciclo pede {self.captura}")
        return medido

    @property
    def previsoes(self) -> Path:
        return self.raiz / PASTA_DAS_PREVISOES

    def variaveis(self, horizonte: str) -> pd.DataFrame:
        return ciclo.conferir_variaveis(variaveis.ler(self.captura, horizonte, self.raiz / PASTA_DAS_VARIAVEIS), horizonte)

    def etapa(self, r: Rodada, horizonte: str, tabela: pd.DataFrame | None, metodos: Iterable[Candidato]) -> Etapa:
        """Junta e confere: as regras gravadas são as do relatório e as das votações de teste."""
        das_regras = ciclo.ler_regras(self.captura, r, horizonte, self.previsoes)
        if set(das_regras["regra-1"]["id_votacao"]) != set(rodada.votacoes_do_periodo(self.base, r.teste)):
            raise ValueError(f"rodada {r.numero}, {horizonte}: as previsões das regras não são das votações de teste")
        ciclo.referencia(self.medido["rodadas"][f"rodada-{r.numero}"][horizonte], das_regras)
        numeros = {n for c in metodos if c.familia == "regras" for n in entradas_do_horizonte(c, horizonte)}
        return Etapa(self.base, r, horizonte, das_regras, tabela, tuple(sorted(numeros)))


def _conferir_valores(tabela: pd.DataFrame, recorte: Recorte | None, horizonte: str) -> None:
    if recorte:
        faltam = sorted(set(recorte.valores) - set(rotulos(pd.Series(tabela[recorte.variavel].unique()))))
        if faltam:
            raise ValueError(f"{horizonte}: {recorte.variavel} nunca tem o valor {', '.join(faltam)}")


def rodar(registro: Ciclo, fonte: Fonte, rodadas: Sequence[Rodada] = RODADAS) -> tuple[dict, list[tuple[int, pd.DataFrame]]]:
    """Todas as rodadas e horizontes do ciclo. Devolve as medidas e as previsões, sem gravar nada."""
    publicados = ler_publicados(registro.alvo, registro.horizontes, fonte.raiz)
    por_rodada: dict = {f"rodada-{r.numero}": {} for r in rodadas}
    conferencia: dict = {}
    previsoes = []
    for horizonte in registro.horizontes:  # por fora, para ler a tabela de variáveis uma vez só
        campeao, tabela = CAMPEOES[registro.alvo, horizonte], fonte.variaveis(horizonte)
        _conferir_valores(tabela, registro.recorte, horizonte)
        for r in rodadas:
            etapa = fonte.etapa(r, horizonte, tabela, (campeao, *registro.candidatos))
            do_campeao = prever(etapa, campeao, campeao.nome)
            conferido = comparar_com_o_publicado(etapa, do_campeao[0], publicados)
            if conferido:
                if not conferido["igual"]:
                    raise CampeaoNaoReproduzido(f"rodada {r.numero}, {horizonte}: o log loss de {campeao.nome} é {conferido['obtido']}, e o publicado em {conferido['arquivo']} é {conferido['publicado']}")
                conferencia.setdefault(f"rodada-{r.numero}", {})[horizonte] = conferido
            dos_candidatos = {c.nome: prever(etapa, c, f"ciclo-{registro.numero}-{c.nome}", registro.recorte) for c in registro.candidatos}
            por_rodada[f"rodada-{r.numero}"][horizonte] = medir(etapa, registro, do_campeao, dos_candidatos)
            previsoes += [(r.numero, t) for t, _ in (do_campeao, *dos_candidatos.values())]
    saida = {"conferencia_do_campeao": conferencia, "rodadas": por_rodada, "ganho_do_ciclo": ciclo.ganho_do_ciclo(por_rodada)}
    return saida, previsoes


def conferir_campeoes(captura: str, horizontes: Sequence[str] = HORIZONTES, raiz: Path | str = ".", rodadas: Sequence[Rodada] = RODADAS, alvo: str = "voto") -> Iterator[dict]:
    """Refaz o campeão de cada horizonte nas rodadas e o compara com o publicado. Não grava nada."""
    fonte = Fonte(captura, Path(raiz))
    publicados = ler_publicados(alvo, horizontes, raiz)
    for horizonte in horizontes:
        campeao = CAMPEOES[alvo, horizonte]
        tabela = fonte.variaveis(horizonte) if campeao.familia == "arvores" else None
        for r in rodadas:
            relogio = time.monotonic()
            etapa = fonte.etapa(r, horizonte, tabela, (campeao,))
            previsoes, _ = prever(etapa, campeao, campeao.nome)
            das_regras = _perdas(etapa.das_regras)
            conferido = comparar_com_o_publicado(etapa, previsoes, publicados)
            yield {
                "rodada": r.numero,
                "horizonte": horizonte,
                "metodo": campeao.nome,
                "obtido": _arredondar(ciclo._log_loss(previsoes)),
                "publicado": conferido and conferido["publicado"],
                "igual": conferido and conferido["igual"],
                "melhor_regra": _citar(das_regras, melhor(das_regras)),
                "segundos": round(time.monotonic() - relogio, 1),
            }


# ---------------------------------------------------------------------------------------
# Livro de execuções
# ---------------------------------------------------------------------------------------


def ler_livro(raiz: Path | str = ".") -> list[dict]:
    """As linhas do livro, na ordem. Livro que ainda não existe é livro vazio; linha ilegível é recusa."""
    arquivo = Path(raiz) / LIVRO_DE_EXECUCOES
    if not arquivo.exists():
        return []
    texto = arquivo.read_text(encoding="utf-8")
    try:
        linhas = [json.loads(linha) for linha in texto.splitlines()]
    except json.JSONDecodeError as erro:
        raise CicloRecusado(f"{LIVRO_DE_EXECUCOES} tem linha ilegível: {erro}") from erro
    _exigir(not texto or texto.endswith("\n"), f"{LIVRO_DE_EXECUCOES} não termina em fim de linha: a última escrita ficou pela metade")
    return linhas


def ciclos_concluidos(livro: Iterable[dict]) -> list[int]:
    return sorted({linha["ciclo"] for linha in livro if linha["evento"] == "fim" and linha["situacao"] == CONCLUIDA})


def _comparacoes(numero: int, raiz: Path | str) -> int:
    """Candidatos vezes horizontes, pelo registro do ciclo."""
    dado = _ler_toml(numero, raiz)
    return len(dado["candidatos"]) * len(dado["horizontes"])


def _escrever_no_livro(linha: dict, raiz: Path) -> None:
    """Acrescenta uma linha e só volta com ela no disco. Nada do que já estava é tocado."""
    arquivo = raiz / LIVRO_DE_EXECUCOES
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with open(arquivo, "a", encoding="utf-8") as livro:
        livro.write(json.dumps(linha, ensure_ascii=False) + "\n")
        livro.flush()
        os.fsync(livro.fileno())


@contextmanager
def _tratar_sinais(sinais: Sequence[signal.Signals], tratador: Callable | signal.Handlers) -> Iterator[None]:
    """Troca o tratador dos sinais e o devolve no fim. Sinal já ignorado fica como está, ou o `nohup` deixaria de valer."""
    na_principal = threading.current_thread() is threading.main_thread()  # só ela pode instalar tratador
    anteriores = {s: signal.getsignal(s) for s in sinais if na_principal and signal.getsignal(s) not in (signal.SIG_IGN, None)}
    try:
        for sinal in anteriores:
            signal.signal(sinal, tratador)
        yield
    finally:
        for sinal, anterior in anteriores.items():
            signal.signal(sinal, anterior)


def _interromper(numero: int, _) -> None:
    for sinal in SINAIS:  # só o primeiro conta: os seguintes não interrompem a anotação
        signal.signal(sinal, signal.SIG_IGN)
    raise Interrompida(signal.Signals(numero).name)


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _gravar_resultado(saida: dict, destino: Path) -> None:
    """Na forma de `placar_das_regras.gravar`, ao lado, e troca o nome no fim: ou não existe, ou está inteiro."""
    parcial = destino.with_name(destino.name + ".parcial")
    try:
        placar_das_regras.gravar(saida, parcial)
        with open(parcial, "rb") as arquivo:
            os.fsync(arquivo.fileno())
        os.replace(parcial, destino)
    finally:
        parcial.unlink(missing_ok=True)


def executar(numero: int, captura: str, raiz: Path | str = ".", rodadas: Sequence[Rodada] = RODADAS) -> dict:
    """Roda o ciclo, grava o resultado e deixa no livro o início e o fim. `rodadas` existe para os testes."""
    raiz, resultado = Path(raiz), RESULTADO_DO_CICLO.format(numero=numero)
    # O que está daqui até a linha de início recusa sem ler dado e não vai ao livro.
    registro, procedencia = ler_registro(numero, raiz), conferir_registro(numero, raiz)
    livro = ler_livro(raiz)
    antes = ciclos_concluidos(livro)
    _exigir(not (raiz / resultado).exists(), f"o ciclo {numero} já foi medido: {resultado} existe")
    _exigir(numero not in antes, f"o ciclo {numero} já foi medido: {LIVRO_DE_EXECUCOES} traz uma execução concluída dele")
    comparacoes = sum(_comparacoes(n, raiz) for n in (*antes, numero))
    quando, relogio = _agora(), time.monotonic()
    identidade = {
        "execucao": f"ciclo-{numero}-{quando:%Y%m%dT%H%M%SZ}",
        "ciclo": numero,
        "commit": procedencia["commit"],
        "sha256_do_registro": procedencia["sha256"],
        "captura": captura,
        "versoes": prova.versoes(),
    }
    _exigir(identidade["execucao"] not in {linha["execucao"] for linha in livro}, f"já há uma execução {identidade['execucao']} no livro")

    def anotar(evento: str, campos: Sequence[str], momento: datetime, **mais) -> None:
        linha = {**identidade, "evento": evento, "quando": momento.isoformat(timespec="seconds"), **mais}
        with _tratar_sinais((signal.SIGINT, *SINAIS), signal.SIG_IGN):
            _escrever_no_livro({campo: linha[campo] for campo in campos}, raiz)

    def anotar_fim(erro: BaseException | None) -> None:
        # Interrompida logo depois de o resultado existir, a execução terminou: não falhou.
        pronto = (raiz / resultado).exists()
        anotar(
            "fim",
            CAMPOS_DO_FIM,
            _agora(),
            situacao=CONCLUIDA if pronto else FALHOU,
            duracao_em_segundos=round(time.monotonic() - relogio, 1),
            erro=None if pronto else {"tipo": type(erro).__name__, "mensagem": str(erro)},
            resultado=resultado if pronto else None,
            sha256_do_resultado=coleta.sha256_do_arquivo(raiz / resultado) if pronto else None,
        )

    with _tratar_sinais(SINAIS, _interromper):
        anotar("inicio", CAMPOS_DO_INICIO, quando)
        try:
            medido, previsoes = rodar(registro, Fonte(captura, raiz), rodadas)
            saida = {
                "ciclo": numero,
                "captura": captura,
                "execucao": identidade["execucao"],
                "commit": procedencia["commit"],
                "registro": {"arquivo": caminho_do_registro(numero), "sha256": procedencia["sha256"], "commit_do_registro": procedencia["commit_do_registro"], "conteudo": _ler_toml(numero, raiz)},
                "versoes": identidade["versoes"],
                "usos_anteriores_da_rodada_3": USOS_DA_RODADA_3_ANTES_DO_LABORATORIO + len(antes),
                "comparacoes_ate_aqui": comparacoes,
                "ln2": _arredondar(ciclo.LN_2),
                **medido,
            }
            # As previsões trazem o voto: só vão para o disco com todas as rodadas e horizontes prontos.
            for numero_da_rodada, tabela in previsoes:
                rodada.gravar(tabela, PASTA_DAS_PREVISOES_DO_CICLO.format(numero=numero), numero_da_rodada, raiz / PASTA_DAS_PREVISOES / captura)
            _gravar_resultado(saida, raiz / resultado)
        except BaseException as erro:
            anotar_fim(erro)
            raise
        anotar_fim(None)
    return saida
