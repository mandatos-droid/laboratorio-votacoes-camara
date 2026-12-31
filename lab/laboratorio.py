"""O laboratório: roda um ciclo registrado em `ciclos/ciclo-<n>.toml` (protocolo 2.0, seção 3).

    python -m lab laboratorio <n>           ->  relatorios/ciclo-<n>.json e duas linhas no livro
    python -m lab laboratorio --fechar <n>  ->  a linha do fim que faltou a uma execução com resultado
    python -m lab laboratorio --campeao     ->  refaz só o campeão e confere com o publicado

As formas e os nomes são os de `lab/contrato_do_laboratorio.py`; o formato do arquivo de ciclo
está explicado em `ciclos/LEIAME.md`. O ciclo 1 é de antes e fica em `lab/ciclo.py`, de onde
vêm o corte do treino, a forma das previsões e as conferências.

Ordem de uma execução: ler o registro e conferir o Git, o livro e os resultados; criar a pasta de
previsões do ciclo, que é a trava; escrever o início no livro; só então ler dado; em cada horizonte
e rodada, refazer o campeão e conferi-lo com o publicado, conferir as variáveis, ajustar os
candidatos, prever e medir; gravar as previsões em pasta provisória, depois o resultado; dar às
previsões o nome final; escrever o fim no livro.

O desfecho do teste vem nas previsões das regras e só é usado para medir. Os modelos recebem as
entradas do teste sem ele (`Etapa.entradas_do_teste`).

O que vai ao livro: tudo que acontece depois da linha de início, inclusive erro, Ctrl-C e sinal.
Recusa anterior a ela (registro inválido ou fora de commit, código alterado, livro ilegível,
ciclo já medido, trava de outra execução) não vai: nada foi lido e nada foi medido.

As recusas são um alarme contra o engano, e não um cofre. Quem quiser enganá-las consegue: com
`git update-index --assume-unchanged` no código, apagando a pasta do ciclo em `dados`, ou
reescrevendo o ramo remoto. No uso normal, uma segunda medida deixa rastro.

Leituras que o contrato não fecha, feitas aqui:

- **Sem valor.** Nulo, texto vazio e "ausente" são a mesma coisa, escrita "ausente"
  (`rotulos`). O recorte pode pedir "ausente" pelo nome. Em `separado_por`, "ausente" não é um
  valor da variável: nunca ganha modelo próprio e fica com o geral.
- **Grupo com um voto só.** Valor com votos bastantes, mas todos Sim ou todos Não no treino, não
  tem o que ajustar. Fica com o modelo geral, e o resultado diz quais foram.
- **Valor do recorte que não existe** em linha nenhuma das variáveis do horizonte é erro, e não
  recorte vazio.
- **Recorte com menos de dois dias** em uma rodada não tem intervalo, e sem voto não tem medida
  nenhuma. O que não existe sai nulo, e o veredito é `SEM_VEREDITO`, como em todo recorte com
  menos de `MINIMO_DE_DIAS`.
- **Outro registro.** O SHA-256 do registro é comparado com o das execuções do livro e também com o
  das marcas das execuções que falharam em `dados`, que outro clone pode ter deixado.

O alvo de participação (protocolo 2.0, seção 4.1). As regras P e a conversão são de `lab/participacao.py`.
Aqui dentro as previsões andam na forma do voto: `p_sim` é a probabilidade de registrar, e `voto` é
"Sim" em quem registrou e "Não" em quem não registrou. Assim a medida é uma só. O que muda:

- o treino são todas as linhas do período, e o desfecho é o registro;
- as regras são as P. Na família "regras", elas são contadas na primeira metade do treino;
- não há campeão. A referência é a melhor regra P, e o que fala do campeão sai nulo no resultado;
- em toda etapa, as regras P gravadas são conferidas com o relatório delas e refeitas com as variáveis;
- a conferência das variáveis continua a ser a das árvores do ciclo 1, no alvo do voto;
- ao gravar, as previsões voltam à forma própria: `p_registra`, e o voto da tabela de votos.

O alvo do placar (protocolo 2.0, seção 4.2). Registro, trava, livro e resultado são os daqui. O percurso,
os métodos de intervalo e a medida são de `lab/placar.py`, que `rodar` chama. O candidato do placar só
traz `nome`, `familia` e `parametros`: os outros campos, o recorte e as descrições são recusa.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time
import tomllib
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import MISSING, dataclass, field, fields
from datetime import datetime, timezone
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from . import ciclo, coleta, medidas, modelos, participacao, placar, placar_das_regras, prova, regras, rodada, variaveis
from .ciclo import LINHA, CicloRecusado
from .contrato_do_laboratorio import (
    ALVOS,
    CAMPEOES,
    CAMPOS_DO_FIM,
    CAMPOS_DO_INICIO,
    CODIGO_DO_LABORATORIO,
    COMPARACOES_ANTES_DO_LABORATORIO,
    CONFERENCIA_DAS_VARIAVEIS,
    CONFERENCIA_DO_CAMPEAO,
    FAIXAS_DOS_PARAMETROS,
    FAMILIAS,
    FAMILIAS_DO_PLACAR,
    LIVRO_DE_EXECUCOES,
    MARCA_DA_EXECUCAO,
    MAXIMO_DE_CANDIDATOS,
    MEDIDAS_DA_PARTICIPACAO,
    METODO_INDEPENDENTE,
    METODO_SEM_MODELO,
    MINIMO_DE_DIAS,
    MINIMO_POR_FAIXA_ACEITO,
    PARAMETROS,
    PARAMETROS_DO_PLACAR,
    PASTA_DA_EXECUCAO_QUE_FALHOU,
    PASTA_DAS_PREVISOES_DO_CICLO,
    PASTA_DOS_CICLOS,
    PRIMEIRO_CICLO,
    REGRAS_DE_PARTICIPACAO_POR_HORIZONTE,
    RESULTADO_DO_CICLO,
    SEM_VEREDITO,
    SITUACOES,
    TODAS,
    TREINOS,
    USOS_DA_RODADA_3_ANTES_DO_LABORATORIO,
    Candidato,
    Ciclo,
    Recorte,
    _ARVORES_DO_CICLO_1,
)
from .contrato_dos_modelos import PASTA_DAS_VARIAVEIS, VARIAVEIS, VARIAVEIS_POR_HORIZONTE
from .previsao import ARQUIVO_DAS_MEDIDAS, COLUNAS_DE_RECORTE, PASTA_DAS_PREVISOES, REGRAS_POR_HORIZONTE, RODADAS, VOTOS_DO_ALVO, Rodada
from .tempo import HORIZONTES, Base

CONCLUIDA, FALHOU = SITUACOES
VOTO, PARTICIPACAO, PLACAR = ALVOS
AUSENTE = modelos.AUSENTE_EM_TEXTO
OUTROS = "(outros)"
MINIMO_NA_DESCRICAO = 200  # valor com menos votos do que isto é descrito dentro de OUTROS
CATEGORICAS = {v.nome for v in VARIAVEIS if v.tipo == "categoria"}
PARAMETROS_INTEIROS = ("arvores", "folhas", "minimo_por_folha")
REGRAS_DO_ALVO = {VOTO: REGRAS_POR_HORIZONTE, PARTICIPACAO: REGRAS_DE_PARTICIPACAO_POR_HORIZONTE}
CAMPOS_DO_CANDIDATO_DO_PLACAR = {"nome", "familia", "parametros"}
SINAIS = (signal.SIGTERM, signal.SIGHUP)
PROVISORIA = "provisoria"  # subpasta das previsões enquanto o resultado não está gravado
CODIGO_CARREGAVEL = (".py", ".pyc", ".so")  # o que o Python carregaria da raiz ou de `lab`
LIMITE_DA_RODADA_3 = "a rodada 3 não tem número publicado das árvores neste horizonte: nela, as variáveis só ficam identificadas pelo SHA-256 em arquivos_lidos"
SEM_ARVORES = "nenhum candidato lê as variáveis para prever: elas não foram conferidas, só identificadas pelo SHA-256 em arquivos_lidos"
LIMITE_NA_PARTICIPACAO = "as árvores do ciclo 1 só são conferidas nas rodadas 1 e 2; na rodada 3, só as variáveis das regras P foram conferidas, refazendo-as, e as outras só ficam identificadas pelo SHA-256 em arquivos_lidos"
SEM_ARVORES_NA_PARTICIPACAO = "nenhum candidato é de árvores: só as variáveis das regras P foram conferidas, refazendo-as nas três rodadas; as outras só ficam identificadas pelo SHA-256 em arquivos_lidos"
SEM_CAMPEAO = "não se aplica: não há campeão de participação, e a referência é a melhor regra P"
_NOME = re.compile(r"[a-z0-9-]+")


class CampeaoNaoReproduzido(RuntimeError):
    """Um método já medido, refeito, não dá o número publicado: o programa ou os dados não são os daquela medida."""


class Interrompida(BaseException):
    """O processo recebeu um sinal para terminar. Não é `Exception`, para ninguém no caminho a engolir."""


class ModeloRegrasP(modelos.ModeloRegras):
    """A regressão de `ModeloRegras`, com as probabilidades das regras P no lugar das do voto."""

    @staticmethod
    def _recusar_estranhas(colunas) -> None:
        das_regras = {participacao.nome_da_regra(n) for numeros in REGRAS_DE_PARTICIPACAO_POR_HORIZONTE.values() for n in numeros}
        estranhas = [c for c in colunas if c not in das_regras]
        if estranhas or not len(colunas):
            raise ValueError(f"a regressão da participação só recebe probabilidades de regras P; recebeu {estranhas}")


MODELOS = {
    (VOTO, "regras"): modelos.ModeloRegras,
    (VOTO, "arvores"): modelos.ModeloArvores,
    (PARTICIPACAO, "regras"): ModeloRegrasP,
    (PARTICIPACAO, "arvores"): modelos.ModeloArvores,
}


def nome_da_regra(numero: int, alvo: str) -> str:
    return participacao.nome_da_regra(numero) if alvo == PARTICIPACAO else f"regra-{numero}"


# ---------------------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------------------


def caminho_do_registro(numero: int) -> str:
    return f"{PASTA_DOS_CICLOS}/ciclo-{numero}.toml"


def _ler_bytes(numero: int, raiz: Path | str) -> bytes:
    arquivo = Path(raiz) / caminho_do_registro(numero)
    if not arquivo.is_file():
        raise CicloRecusado(f"{caminho_do_registro(numero)} não existe: o ciclo é escrito antes de ser medido")
    return arquivo.read_bytes()


def _ler_toml(numero: int, conteudo: bytes) -> dict:
    try:
        return tomllib.loads(conteudo.decode("utf-8"))
    except (ValueError, RecursionError) as erro:  # inclui o texto que não é UTF-8 e o inteiro grande demais para o Python
        raise CicloRecusado(f"{caminho_do_registro(numero)} não é um TOML válido: {erro}") from erro


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise CicloRecusado(mensagem)


def _conferir_chaves(dado: object, classe: type, onde: str) -> None:
    """Só os campos da classe do contrato, e todos os que não têm padrão."""
    obrigatorias = {c.name for c in fields(classe) if c.default is MISSING and c.default_factory is MISSING}
    _exigir_chaves(dado, {c.name for c in fields(classe)}, obrigatorias, onde)


def _exigir_chaves(dado: object, aceitas: set[str], obrigatorias: set[str], onde: str) -> None:
    _exigir(isinstance(dado, dict), f"{onde}: tem de ser uma tabela")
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


def _descrita(nome: object, horizontes: Sequence[str]) -> str:
    """Basta existir em um horizonte do ciclo: `medir` só a descreve onde ela existe."""
    onde_existe = [h for h in horizontes if nome in VARIAVEIS_POR_HORIZONTE[h]]
    return _categorica(nome, onde_existe or horizontes, "descricoes")


def _existentes(familia: str, horizonte: str, alvo: str) -> tuple:
    return REGRAS_DO_ALVO[alvo][horizonte] if familia == "regras" else VARIAVEIS_POR_HORIZONTE[horizonte]


def entradas_do_horizonte(candidato: Candidato, horizonte: str, alvo: str = VOTO) -> tuple:
    """As entradas que valem no horizonte: as da lista que existem nele, menos as de `sem`."""
    existentes = _existentes(candidato.familia, horizonte, alvo)
    pedidas = existentes if candidato.entradas == TODAS else candidato.entradas
    return tuple(e for e in existentes if e in pedidas and e not in candidato.sem)


def _parametros(dado: object, familia: str, onde: str) -> dict:
    _exigir(isinstance(dado, dict), f"{onde}: parametros tem de ser uma tabela")
    _exigir(set(dado) == set(PARAMETROS[familia]), f"{onde}: parametros tem de trazer exatamente {', '.join(PARAMETROS[familia])}; veio {', '.join(sorted(dado)) or 'nada'}")
    for nome, valor in dado.items():
        menor, maior = FAIXAS_DOS_PARAMETROS[nome]
        numero = isinstance(valor, (int, float)) and not isinstance(valor, bool)
        # a comparação recusa também infinito e NaN, e não estoura com inteiro enorme
        _exigir(numero and menor <= valor <= maior, f"{onde}: o parâmetro {nome} tem de ser um número de {menor:g} a {maior:g}")
        _exigir(nome not in PARAMETROS_INTEIROS or _inteiro(valor), f"{onde}: o parâmetro {nome} tem de ser inteiro")
    return dict(dado)


def _nome(nome: object, onde: str) -> str:
    _exigir(isinstance(nome, str) and bool(_NOME.fullmatch(nome)), f"{onde}: o nome {nome!r} só pode ter letras minúsculas, números e hífen")
    _exigir(nome not in {c.nome for c in CAMPEOES.values()}, f"{onde}: {nome} é o nome do campeão")
    return nome


def _candidato_do_placar(dado: object, posicao: int) -> Candidato:
    """Um método de intervalo. Os campos dos outros alvos não existem aqui: vir um deles é recusa."""
    _exigir_chaves(dado, CAMPOS_DO_CANDIDATO_DO_PLACAR, CAMPOS_DO_CANDIDATO_DO_PLACAR, f"candidato {posicao}, no alvo do placar")
    nome, familia, parametros = _nome(dado["nome"], f"candidato {posicao}"), dado["familia"], dado["parametros"]
    onde = f"candidato {nome}"
    _exigir(nome not in (METODO_INDEPENDENTE, METODO_SEM_MODELO), f"{onde}: é o nome de uma referência")
    _exigir(familia in FAMILIAS_DO_PLACAR, f"{onde}: família {familia!r} desconhecida no alvo do placar; valem {', '.join(FAMILIAS_DO_PLACAR)}")
    pedidos = PARAMETROS_DO_PLACAR[familia]
    _exigir(isinstance(parametros, dict) and set(parametros) == set(pedidos), f"{onde}: parametros tem de trazer exatamente {', '.join(pedidos) or 'nada'}")
    menor, maior = MINIMO_POR_FAIXA_ACEITO
    for parametro, valor in parametros.items():
        _exigir(_inteiro(valor) and menor <= valor <= maior, f"{onde}: o parâmetro {parametro} tem de ser um inteiro de {menor} a {maior}")
    return Candidato(nome, familia, (), dict(parametros))


def _candidato(dado: object, horizontes: Sequence[str], recorte: Recorte | None, posicao: int, alvo: str) -> Candidato:
    if alvo == PLACAR:
        return _candidato_do_placar(dado, posicao)
    onde = f"candidato {posicao}"
    _conferir_chaves(dado, Candidato, onde)
    nome = _nome(dado["nome"], onde)
    _exigir(alvo != PARTICIPACAO or nome not in {nome_da_regra(n, alvo) for h in HORIZONTES for n in REGRAS_DO_ALVO[alvo][h]}, f"{onde}: {nome} é o nome de uma regra P")
    onde = f"candidato {nome}"
    familia = dado["familia"]
    _exigir(familia in FAMILIAS, f"{onde}: família {familia!r} desconhecida; valem {', '.join(FAMILIAS)}")
    parametros = _parametros(dado["parametros"], familia, onde)

    conhecidas = {e for h in HORIZONTES for e in _existentes(familia, h, alvo)}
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
    vazios = [h for h in horizontes if not entradas_do_horizonte(candidato, h, alvo)]
    _exigir(not vazios, f"{onde}: não sobra entrada nenhuma em {', '.join(vazios)}")
    return candidato


def _o_que_o_define(candidato: Candidato, horizontes: Sequence[str], alvo: str) -> tuple:
    """Tudo do candidato, menos o nome. Dois iguais nisto são o mesmo candidato."""
    entradas = tuple(entradas_do_horizonte(candidato, h, alvo) for h in horizontes)
    return candidato.familia, entradas, tuple(sorted(candidato.parametros.items())), candidato.treino, candidato.separado_por, candidato.minimo_por_grupo


def ler_registro(numero: int, raiz: Path | str = ".") -> Ciclo:
    """`ciclos/ciclo-<n>.toml` na forma do contrato. Qualquer coisa fora dele é `CicloRecusado`."""
    _exigir(numero >= PRIMEIRO_CICLO, f"os ciclos do laboratório começam no {PRIMEIRO_CICLO}")
    return interpretar_registro(numero, _ler_toml(numero, _ler_bytes(numero, raiz)))


def interpretar_registro(numero: int, dado: dict) -> Ciclo:
    _conferir_chaves(dado, Ciclo, caminho_do_registro(numero))
    _exigir(_inteiro(dado["numero"]) and dado["numero"] == numero, f"o arquivo é o do ciclo {numero}, mas traz numero = {dado['numero']!r}")
    pergunta, espera, ressalvas = (_texto(dado[campo], campo) for campo in ("pergunta", "o_que_se_espera", "ressalvas"))
    _exigir(dado["alvo"] in ALVOS, f"alvo {dado['alvo']!r} desconhecido; vale {', '.join(ALVOS)}")
    horizontes = _lista(dado["horizontes"], "horizontes")
    _exigir(set(horizontes) <= set(HORIZONTES), f"horizontes: valem {', '.join(HORIZONTES)}")
    a_mais = [campo for campo in ("recorte", "descricoes") if dado["alvo"] == PLACAR and campo in dado]
    _exigir(not a_mais, f"{' e '.join(a_mais)}: não existe no alvo do placar")
    recorte = None
    if "recorte" in dado:
        _conferir_chaves(dado["recorte"], Recorte, "recorte")
        valores = _lista(dado["recorte"]["valores"], "recorte.valores")
        _exigir(all(isinstance(v, str) and v for v in valores), "recorte.valores: só textos não vazios")
        recorte = Recorte(_categorica(dado["recorte"]["variavel"], horizontes, "recorte.variavel"), valores)
    descricoes = tuple(_descrita(v, horizontes) for v in _lista(dado.get("descricoes", []), "descricoes", vazia=True))
    _exigir(isinstance(dado["candidatos"], list) and 1 <= len(dado["candidatos"]) <= MAXIMO_DE_CANDIDATOS, f"candidatos: de 1 a {MAXIMO_DE_CANDIDATOS}")
    candidatos = tuple(_candidato(c, horizontes, recorte, i, dado["alvo"]) for i, c in enumerate(dado["candidatos"], 1))
    _exigir(len({c.nome for c in candidatos}) == len(candidatos), "candidatos: há nome repetido")
    vistos: dict[tuple, str] = {}
    for c in candidatos:
        igual = vistos.setdefault(_o_que_o_define(c, horizontes, dado["alvo"]), c.nome)
        _exigir(igual == c.nome, f"candidatos: {igual} e {c.nome} são o mesmo candidato com dois nomes")
    return Ciclo(numero, pergunta, espera, ressalvas, dado["alvo"], horizontes, candidatos, recorte, descricoes)


def _git(raiz: Path | str, *argumentos: str) -> bytes | None:
    """A saída do comando, sem tocar nos bytes; None se ele falhou."""
    feito = subprocess.run(["git", *argumentos], cwd=raiz, capture_output=True)
    return feito.stdout if feito.returncode == 0 else None


def conferir_registro(numero: int, raiz: Path | str = ".", conteudo: bytes | None = None) -> dict:
    """Recusa registro ou código fora de commit. Devolve o commit em uso, o hash do registro e o commit dele.

    `conteudo` são os bytes já lidos do registro: é deles o hash, e são eles que têm de estar em `HEAD`.
    """
    arquivo = caminho_do_registro(numero)
    conteudo = _ler_bytes(numero, raiz) if conteudo is None else conteudo
    _exigir(_git(raiz, "ls-files", "--error-unmatch", arquivo) is not None, f"{arquivo} não está versionado")
    _exigir(not _pendentes(raiz, arquivo), f"{arquivo} tem alteração fora de commit")
    _exigir(_git(raiz, "show", f"HEAD:./{arquivo}") == conteudo, f"{arquivo} não é o que está no commit em uso")
    # `--full-history` mostra também a mudança feita e desfeita em um ramo que depois foi juntado.
    commits = (_git(raiz, "log", "--full-history", "--format=%H", "--", arquivo) or b"").decode().split()
    _exigir(len(commits) == 1, f"{arquivo} foi tocado por {len(commits)} commits; o registro não muda: mudou, é outro ciclo")
    raso = Path(raiz) / (_git(raiz, "rev-parse", "--git-path", "shallow") or b"").decode().strip()
    _exigir(not raso.is_file() or commits[0] not in raso.read_text(encoding="utf-8").split(), f"o clone é raso e não mostra a história de {arquivo}: clone o repositório inteiro")
    _exigir(bool((_git(raiz, "branch", "-r", "--contains", commits[0]) or b"").strip()), f"o commit do registro, {commits[0][:10]}, não está em ramo remoto nenhum: publique-o antes de rodar")
    pendentes = _pendentes(raiz, *CODIGO_DO_LABORATORIO)
    _exigir(not pendentes, f"há alteração fora de commit no que decide os números: {', '.join(pendentes)}")
    soltos = _codigo_nao_rastreado(raiz)
    _exigir(not soltos, f"há código não rastreado, que o Python pode carregar no lugar do que está em commit: {', '.join(soltos)}")
    return {
        "commit": _git(raiz, "rev-parse", "HEAD").decode().strip(),
        "sha256": hashlib.sha256(conteudo).hexdigest(),
        "commit_do_registro": commits[0],
    }


def _codigo_nao_rastreado(raiz: Path | str) -> list[str]:
    """Arquivo de código que o Git não rastreia, mesmo ignorado: solto na raiz, pacote na raiz ou dentro de `lab`."""
    onde = (":(glob)*", ":(glob)*/__init__.py", "lab")
    saida = _git(raiz, "ls-files", "-z", "--others", "--", *onde)
    _exigir(saida is not None, "o Git não listou os arquivos não rastreados")
    nomes = [n for n in saida.decode("utf-8", "surrogateescape").split("\0") if n.endswith(CODIGO_CARREGAVEL)]
    return sorted(n for n in nomes if "__pycache__" not in Path(n).parts)


def _pendentes(raiz: Path | str, *caminhos: str) -> list[str]:
    saida = _git(raiz, "status", "--porcelain", "--", *caminhos)
    _exigir(saida is not None, "o Git não respondeu: isto é um repositório?")
    return sorted(linha[3:] for linha in saida.decode("utf-8", "replace").splitlines())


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


def prever_regras(base: Base, r: Rodada, horizonte: str, numeros: Iterable[int]) -> pd.DataFrame:
    """As regras do voto pedidas, e as da descida delas, contadas no treino de `r`. Prevê o teste de `r`, sem desfecho."""
    a_contar = regras_a_contar(numeros, horizonte)
    return rodada.prever(base, r, horizonte, [regra for regra in regras.REGRAS if regra.numero in a_contar])


@dataclass(frozen=True)
class Treino:
    """As linhas de treino de uma família, na ordem (votação, deputado). No alvo do voto, só as de voto Sim ou Não."""

    linhas: pd.DataFrame  # LINHA
    entradas: pd.DataFrame  # uma coluna por entrada possível
    sim: np.ndarray  # na participação, 1 é ter registrado
    ajuste: dict  # o que dizer delas no resultado


@dataclass(frozen=True)
class Etapa:
    """O que os métodos de uma rodada e de um horizonte têm em comum. O caro é feito uma vez, quando pedido."""

    base: Base
    r: Rodada
    horizonte: str
    das_regras: dict[str, pd.DataFrame]  # previsões gravadas das regras do alvo, todas nas mesmas linhas e ordem, na forma do voto
    variaveis: pd.DataFrame | None  # a tabela do horizonte; None quando nenhum método precisa dela
    numeros: tuple[int, ...]  # regras de que algum método precisa
    alvo: str = VOTO
    votos_do_teste: pd.Series | None = None  # só na participação: o voto da tabela de votos, para gravar
    regras_nas_metades: pd.DataFrame | None = None  # só no placar, que também as usa: `prever_regras` nas metades do treino, já feito

    @property
    def regra_1(self) -> pd.DataFrame:
        return self.das_regras[nome_da_regra(1, self.alvo)]

    def para_gravar(self, previsoes: pd.DataFrame) -> pd.DataFrame:
        return previsoes if self.alvo == VOTO else participacao.na_forma_da_participacao(previsoes, self.votos_do_teste)

    @cached_property
    def variaveis_do_teste(self) -> pd.DataFrame:
        return ciclo._linhas_do_teste(self.variaveis, self.regra_1, self.horizonte)

    @cached_property
    def _treino_das_arvores(self) -> Treino:
        """As mesmas linhas de `ciclo.ajustar_arvores`, na mesma ordem. Na participação, também quem não votou Sim nem Não."""
        ids = rodada.votacoes_do_periodo(self.base, self.r.treino)
        do_periodo = self.variaveis[self.variaveis["id_votacao"].isin(ids)]
        sem_variaveis = set(ids) - set(do_periodo["id_votacao"])
        if sem_variaveis:
            raise ValueError(f"rodada {self.r.numero}, {self.horizonte}: {len(sem_variaveis)} votação(ões) de treino sem variáveis")
        votos = rodada.desfechos(self.base, ids).astype({"id_deputado": "int64"})
        so_do_alvo = self.alvo == VOTO
        if so_do_alvo:
            votos = votos[votos["voto"].isin(VOTOS_DO_ALVO)]
        treino = do_periodo.merge(votos, on=LINHA, how="inner" if so_do_alvo else "left", validate="one_to_one").sort_values(LINHA).reset_index(drop=True)
        ajuste = {"ajustado_em": list(self.r.treino), "linhas_do_periodo": len(do_periodo)}
        return Treino(treino[LINHA], treino[list(VARIAVEIS_POR_HORIZONTE[self.horizonte])], _sim(treino["voto"]) if so_do_alvo else participacao.registrou(treino["voto"]), ajuste)

    @cached_property
    def _treino_das_regras(self) -> Treino:
        """As mesmas linhas de `ciclo.ajustar_regras`: regras contadas na primeira metade, linhas da segunda."""
        metades = ciclo.partir_treino(self.base, self.r)
        if self.alvo == PARTICIPACAO:
            linhas, respostas = participacao.prever(self.base, self.variaveis, metades, self.horizonte)
            entradas = pd.DataFrame({nome: t[participacao.P_REGISTRA] for nome, t in respostas.items()})
            ajuste = {"regras_contadas_em": list(metades.treino), "ajustado_em": list(metades.teste), "linhas_do_periodo": len(linhas)}
            return Treino(linhas, entradas, participacao.registrou(participacao.votos_das_linhas(self.base, linhas)), ajuste)
        sem_desfecho = prever_regras(self.base, metades, self.horizonte, self.numeros) if self.regras_nas_metades is None else self.regras_nas_metades
        previsoes = rodada.juntar_desfecho(self.base, sem_desfecho)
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


def _colunas(candidato: Candidato, horizonte: str, alvo: str = VOTO) -> list[str]:
    entradas = entradas_do_horizonte(candidato, horizonte, alvo)
    return [nome_da_regra(n, alvo) for n in entradas] if candidato.familia == "regras" else list(entradas)


def _novo(candidato: Candidato, alvo: str = VOTO):
    return MODELOS[alvo, candidato.familia](**candidato.parametros)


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
    treino, colunas = etapa.treino(candidato.familia), _colunas(candidato, etapa.horizonte, etapa.alvo)
    usar = np.ones(len(treino.sim), dtype=bool)
    if candidato.treino == "recorte":
        usar = np.isin(etapa.categoria_no_treino(candidato.familia, recorte.variavel), recorte.valores)
        if not usar.any():
            raise ValueError(f"rodada {etapa.r.numero}, {etapa.horizonte}: {candidato.nome} não tem linha de treino no recorte")
    entradas, sim = treino.entradas.loc[usar, colunas], treino.sim[usar]
    ajustado = Ajustado(_novo(candidato, etapa.alvo), {})
    ajustado.geral.ajustar(entradas, sim)
    grupos = None
    if candidato.separado_por:
        valores = etapa.categoria_no_treino(candidato.familia, candidato.separado_por)[usar]
        votos = {valor: int((valores == valor).sum()) for valor in sorted(set(valores))}
        bastam = [v for v, n in votos.items() if n >= candidato.minimo_por_grupo and v != AUSENTE]
        de_um_lado_so = [v for v in bastam if len(set(sim[valores == v])) < 2]
        for valor in (v for v in bastam if v not in de_um_lado_so):
            ajustado.proprios[valor] = _novo(candidato, etapa.alvo)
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
    entradas = etapa.entradas_do_teste(candidato.familia)[_colunas(candidato, etapa.horizonte, etapa.alvo)]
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


def descrever(valores: np.ndarray, regra: pd.DataFrame, campeao: pd.DataFrame | None, candidatos: dict[str, pd.DataFrame], agrupar: bool) -> dict:
    """Por valor de uma variável, no teste inteiro: votos, log loss e parcela da diferença entre campeão e regra.

    As tabelas têm as mesmas linhas, na mesma ordem de `valores`. A contribuição de um valor é a soma,
    nos votos dele, da perda do campeão menos a da regra, dividida pela mesma soma no teste inteiro.
    As contribuições somam 1; negativa quer dizer que ali a diferença é para o lado contrário do total.
    Com total perto de zero elas ficam enormes, e quem se lê é `contribuicao_em_log_loss`: a mesma soma
    dividida pelos votos do teste inteiro. As dos valores somam a diferença total de log loss.

    Sem campeão, o que fala dele e da diferença sai nulo.
    """
    contam = regra["voto"].isin(VOTOS_DO_ALVO).to_numpy()
    sim = _sim(regra.loc[contam, "voto"])
    perda = {nome: medidas._perdas_log(t.loc[contam, "p_sim"].to_numpy(dtype="float64"), sim) for nome, t in {"regra": regra, "campeao": campeao, **{f"candidato {n}": c for n, c in candidatos.items()}}.items() if t is not None}
    diferenca = None if campeao is None else perda["campeao"] - perda["regra"]
    valores = pd.Series(valores[contam], dtype=object)
    votos = valores.value_counts()
    agrupados = sorted(votos.index[votos < MINIMO_NA_DESCRICAO]) if agrupar else []
    valores = valores.mask(valores.isin(agrupados), OUTROS)
    total, por_valor = None if diferenca is None else float(diferenca.sum()), {}
    for valor in sorted(set(valores)):
        do_valor = (valores == valor).to_numpy()
        por_valor[valor] = {
            "votos": int(do_valor.sum()),
            "parcela_dos_votos": _arredondar(do_valor.mean()),
            "log_loss_da_melhor_regra": _arredondar(perda["regra"][do_valor].mean()),
            "log_loss_do_campeao": None if campeao is None else _arredondar(perda["campeao"][do_valor].mean()),
            "log_loss_dos_candidatos": {nome: _arredondar(perda[f"candidato {nome}"][do_valor].mean()) for nome in candidatos},
            "contribuicao_para_a_diferenca": _arredondar(diferenca[do_valor].sum() / total) if total else None,
            "contribuicao_em_log_loss": None if diferenca is None else _arredondar(diferenca[do_valor].sum() / len(diferenca)),
        }
    return {
        "onde": "teste inteiro",
        "vale_para_o_ganho": False,
        "melhor_regra": str(regra["metodo"].iloc[0]),
        "campeao": None if campeao is None else str(campeao["metodo"].iloc[0]),
        "diferenca_total_de_log_loss": None if diferenca is None else _arredondar(diferenca.mean()),
        "agrupados_em_outros": agrupados,
        "valores": por_valor,
    }


@dataclass(frozen=True)
class Onde:
    """As linhas do teste em que o ciclo é medido e o que há nelas."""

    linhas: np.ndarray  # uma marca por linha da regra 1
    votos: int  # na participação, linhas
    dias: int  # com voto Sim ou Não; na participação, com linha
    votacoes: int


def onde_e_medido(etapa: Etapa, recorte: Recorte | None) -> Onde:
    """Conta antes de qualquer ajuste: é daqui que se sabe se a rodada pode ter veredito."""
    linhas = np.ones(len(etapa.regra_1), dtype=bool)
    if recorte:
        linhas = np.isin(etapa.categoria_no_teste(recorte.variavel), recorte.valores)
    votos = etapa.regra_1[linhas & etapa.regra_1["voto"].isin(VOTOS_DO_ALVO).to_numpy()]
    return Onde(linhas, len(votos), int(votos["dia"].nunique()), int(votos["id_votacao"].nunique()))


def comparar(metodo: pd.DataFrame, referencia: pd.DataFrame, dias: int) -> dict | None:
    """`medidas.comparar`, com `SEM_VEREDITO` abaixo do mínimo de dias. Com menos de dois não há intervalo, nem comparação."""
    if dias < 2:
        return None
    comparacao = medidas.comparar(metodo, referencia)
    return comparacao if dias >= MINIMO_DE_DIAS else {**comparacao, "veredito": SEM_VEREDITO}


def medir(etapa: Etapa, registro: Ciclo, onde: Onde, campeao: tuple[pd.DataFrame, dict] | None, candidatos: dict[str, tuple[pd.DataFrame, dict]]) -> dict:
    """As medidas de uma rodada e horizonte. As previsões chegam prontas, todas nas linhas da regra 1. Sem campeão, só as regras concorrem."""
    do_campeao = CAMPEOES[registro.alvo, etapa.horizonte].nome if campeao else None
    concorrentes = {**etapa.das_regras, **({do_campeao: campeao[0]} if campeao else {})}
    no_recorte = {nome: tabela[onde.linhas] for nome, tabela in concorrentes.items()}
    das_regras = lambda perdas: melhor({nome: perdas[nome] for nome in etapa.das_regras})
    perdas_no_inteiro = _perdas(concorrentes)
    referencia_no_inteiro = melhor(perdas_no_inteiro)
    dias_no_inteiro = onde_e_medido(etapa, None).dias
    # Recorte sem voto nenhum nesta rodada: não há perda, referência nem medida.
    perdas = _perdas(no_recorte) if onde.votos else {}
    referencia, melhor_regra = (melhor(perdas), das_regras(perdas)) if perdas else (None, None)
    resumo = participacao.resumo if registro.alvo == PARTICIPACAO else medidas.resumo
    resumir = lambda tabela: resumo(tabela) if onde.votos else None
    contra = lambda tabela, nome: comparar(tabela, no_recorte[nome], onde.dias) if nome else None

    medidos = {}
    for nome, (previsoes, usado) in candidatos.items():
        dele = previsoes[onde.linhas]
        comparacao = contra(dele, referencia)
        medidos[nome] = {
            "metodo": str(previsoes["metodo"].iloc[0]),
            "ajuste": usado,
            "medidas": resumir(dele),
            "comparacao": comparacao,
            "veredito": comparacao["veredito"] if comparacao else SEM_VEREDITO,
            "contra_o_campeao": contra(dele, do_campeao),
            "contra_a_melhor_regra": contra(dele, melhor_regra),
            "no_teste_inteiro": {
                "vale_para_o_ganho": False,
                "log_loss": _arredondar(ciclo._log_loss(previsoes)),
                "referencia": _citar(perdas_no_inteiro, referencia_no_inteiro),
                "comparacao": comparar(previsoes, concorrentes[referencia_no_inteiro], dias_no_inteiro),
            },
        }
    variaveis_descritas = dict.fromkeys([*([registro.recorte.variavel] if registro.recorte else []), *(v for v in registro.descricoes if v in VARIAVEIS_POR_HORIZONTE[etapa.horizonte])])
    return {
        "treino": list(etapa.r.treino),
        "teste": list(etapa.r.teste),
        "votacoes_de_teste": int(etapa.regra_1["id_votacao"].nunique()),
        "onde_e_medido": {
            "recorte": {"variavel": registro.recorte.variavel, "valores": list(registro.recorte.valores)} if registro.recorte else None,
            "votos": onde.votos,
            "dias": onde.dias,
            "votacoes": onde.votacoes,
            "minimo_de_dias": MINIMO_DE_DIAS,
            "tem_veredito": onde.dias >= MINIMO_DE_DIAS,
        },
        "concorrentes_a_referencia": {nome: _arredondar(perda) for nome, perda in perdas.items()},
        "referencia": _citar(perdas, referencia) if perdas else None,
        "campeao": {"metodo": do_campeao, "log_loss": _arredondar(perdas[do_campeao]) if perdas else None, "ajuste": campeao[1], "medidas": resumir(no_recorte[do_campeao]), "log_loss_no_teste_inteiro": _arredondar(perdas_no_inteiro[do_campeao])} if campeao else None,
        "candidatos": medidos,
        "descricoes": {
            variavel: descrever(
                etapa.categoria_no_teste(variavel),
                concorrentes[das_regras(perdas_no_inteiro)],
                campeao[0] if campeao else None,
                {nome: previsoes for nome, (previsoes, _) in candidatos.items()},
                agrupar=not (registro.recorte and variavel == registro.recorte.variavel),
            )
            for variavel in variaveis_descritas
        },
    }


# ---------------------------------------------------------------------------------------
# Conferência com o que já foi publicado
# ---------------------------------------------------------------------------------------


def _publicado(dado: dict, arquivo: str, rodada_: int, horizonte: str, metodo: str) -> float:
    """O log loss de um método em um arquivo publicado: o do ciclo 1, por rodada, ou o de uma prova, de uma rodada só."""
    if "rodadas" in dado:
        candidatos = dado["rodadas"][f"rodada-{rodada_}"][horizonte]["candidatos"]
        if metodo not in candidatos:
            raise CampeaoNaoReproduzido(f"{arquivo}, rodada {rodada_}, {horizonte}: não há {metodo} entre os publicados")
        return candidatos[metodo]["log_loss"]
    modelo = dado["horizontes"][horizonte]["modelo"]
    if modelo["metodo"] != metodo:
        raise CampeaoNaoReproduzido(f"{arquivo}, {horizonte}: o método publicado é {modelo['metodo']}, e o campeão é {metodo}")
    return modelo["log_loss"]


def ler_publicados(arquivos: dict[int, str], metodo_por_horizonte: dict[str, str], raiz: Path | str = ".") -> dict[tuple[int, str], dict]:
    """O log loss publicado de um método em cada horizonte, por rodada."""
    publicados = {}
    for numero, arquivo in arquivos.items():
        dado = json.loads((Path(raiz) / arquivo).read_text(encoding="utf-8"))
        for horizonte, metodo in metodo_por_horizonte.items():
            publicados[numero, horizonte] = {"arquivo": arquivo, "metodo": metodo, "publicado": _publicado(dado, arquivo, numero, horizonte, metodo)}
    return publicados


def publicados_do_campeao(alvo: str, horizontes: Sequence[str], raiz: Path | str = ".") -> dict[tuple[int, str], dict]:
    return ler_publicados(CONFERENCIA_DO_CAMPEAO, {h: CAMPEOES[alvo, h].nome for h in horizontes}, raiz)


def publicados_das_arvores(horizontes: Sequence[str], raiz: Path | str = ".") -> dict[tuple[int, str], dict]:
    """As árvores do ciclo 1, que leem todas as variáveis do horizonte: é com elas que as variáveis se conferem."""
    return ler_publicados(CONFERENCIA_DAS_VARIAVEIS, {h: _ARVORES_DO_CICLO_1.nome for h in horizontes}, raiz)


def comparar_com_o_publicado(etapa: Etapa, previsoes: pd.DataFrame, publicados: dict[tuple[int, str], dict]) -> dict | None:
    """O log loss obtido no teste inteiro ao lado do publicado. None na rodada que não tem publicado."""
    publicado = publicados.get((etapa.r.numero, etapa.horizonte))
    if publicado is None:
        return None
    obtido = _arredondar(ciclo._log_loss(previsoes))
    return {**publicado, "obtido": obtido, "igual": obtido == publicado["publicado"]}


def _exigir_igual(conferido: dict, etapa: Etapa, o_que_falhou: str) -> dict:
    if not conferido["igual"]:
        raise CampeaoNaoReproduzido(f"rodada {etapa.r.numero}, {etapa.horizonte}: {o_que_falhou}: o log loss de {conferido['metodo']} é {conferido['obtido']}, e o publicado em {conferido['arquivo']} é {conferido['publicado']}")
    return conferido


# ---------------------------------------------------------------------------------------
# Percurso
# ---------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Fonte:
    """De onde vêm os dados, todos abaixo de `raiz`. Só desenvolvimento."""

    captura: str
    raiz: Path
    lidos: dict[str, str] = field(default_factory=dict)  # SHA-256 de cada arquivo lido de `dados`, pelo caminho

    def _anotar(self, *arquivos: Path) -> None:
        for arquivo in arquivos:
            self.lidos[arquivo.relative_to(self.raiz).as_posix()] = coleta.sha256_do_arquivo(arquivo)

    @cached_property
    def base(self) -> Base:
        self._anotar(*sorted((self.raiz / "dados/canonico" / self.captura / "desenvolvimento").glob("*.parquet")))
        return Base(placar_das_regras.tabelas_de_desenvolvimento(self.captura, self.raiz / "dados/canonico"))

    @cached_property
    def medido(self) -> dict:
        medido = json.loads((self.raiz / ARQUIVO_DAS_MEDIDAS).read_text(encoding="utf-8"))
        if medido["captura"] != self.captura:
            raise CicloRecusado(f"as regras foram medidas na captura {medido['captura']}, e o ciclo pede {self.captura}")
        return medido

    @cached_property
    def participacao_medida(self) -> dict:
        arquivo = self.raiz / MEDIDAS_DA_PARTICIPACAO
        if not arquivo.is_file():
            raise CicloRecusado(f"{MEDIDAS_DA_PARTICIPACAO} não existe: rode `make participacao` antes")
        medido = json.loads(arquivo.read_text(encoding="utf-8"))
        if medido["captura"] != self.captura:
            raise CicloRecusado(f"as regras P foram medidas na captura {medido['captura']}, e o ciclo pede {self.captura}")
        return medido

    @property
    def previsoes(self) -> Path:
        return self.raiz / PASTA_DAS_PREVISOES

    def variaveis(self, horizonte: str) -> pd.DataFrame:
        self._anotar(variaveis.caminho(self.captura, horizonte, self.raiz / PASTA_DAS_VARIAVEIS))
        return ciclo.conferir_variaveis(variaveis.ler(self.captura, horizonte, self.raiz / PASTA_DAS_VARIAVEIS), horizonte)

    def etapa(self, r: Rodada, horizonte: str, tabela: pd.DataFrame | None, metodos: Iterable[Candidato], alvo: str = VOTO) -> Etapa:
        """Junta e confere: as regras gravadas são as do relatório e as das votações de teste."""
        if alvo == PARTICIPACAO:
            return self._etapa_da_participacao(r, horizonte, tabela)
        self._anotar(*(rodada.caminho(self.captura, r.numero, horizonte, f"regra-{n}", self.previsoes) for n in REGRAS_POR_HORIZONTE[horizonte]))
        das_regras = ciclo.ler_regras(self.captura, r, horizonte, self.previsoes)
        if set(das_regras["regra-1"]["id_votacao"]) != set(rodada.votacoes_do_periodo(self.base, r.teste)):
            raise ValueError(f"rodada {r.numero}, {horizonte}: as previsões das regras não são das votações de teste")
        ciclo.referencia(self.medido["rodadas"][f"rodada-{r.numero}"][horizonte], das_regras)
        numeros = {n for c in metodos if c.familia == "regras" for n in entradas_do_horizonte(c, horizonte)}
        return Etapa(self.base, r, horizonte, das_regras, tabela, tuple(sorted(numeros)))

    def _etapa_da_participacao(self, r: Rodada, horizonte: str, tabela: pd.DataFrame) -> Etapa:
        """As regras P gravadas são as do relatório, as das votações de teste e as que saem das variáveis de agora."""
        numeros = REGRAS_DE_PARTICIPACAO_POR_HORIZONTE[horizonte]
        medido = self.participacao_medida["rodadas"][f"rodada-{r.numero}"][horizonte]
        self._anotar(*(participacao.caminho(self.captura, r.numero, horizonte, participacao.nome_da_regra(n), self.previsoes) for n in numeros))
        gravadas = participacao.ler_regras(self.captura, r, horizonte, self.previsoes)
        primeira = gravadas[participacao.nome_da_regra(1)]
        if set(primeira["id_votacao"]) != set(rodada.votacoes_do_periodo(self.base, r.teste)):
            raise ValueError(f"rodada {r.numero}, {horizonte}: as previsões das regras P não são das votações de teste")
        das_regras = {nome: participacao.na_forma_do_voto(t) for nome, t in gravadas.items()}
        try:
            ciclo.referencia(medido, das_regras)
        except ValueError as erro:  # a conferência é a do voto; só o comando que refaz as previsões é outro
            raise ValueError(f"rodada {r.numero}, {horizonte}: {erro}".replace("make regras", "make participacao")) from erro
        participacao.conferir_com_as_variaveis(self.base, tabela, r, horizonte, gravadas)
        return Etapa(self.base, r, horizonte, das_regras, tabela, numeros, PARTICIPACAO, primeira["voto"])


def _conferir_valores(tabela: pd.DataFrame, recorte: Recorte | None, horizonte: str) -> None:
    if recorte:
        faltam = sorted(set(recorte.valores) - set(rotulos(pd.Series(tabela[recorte.variavel].unique()))))
        if faltam:
            raise ValueError(f"{horizonte}: {recorte.variavel} nunca tem o valor {', '.join(faltam)}")


def rodar(registro: Ciclo, fonte: Fonte, rodadas: Sequence[Rodada] = RODADAS) -> tuple[dict, list[tuple[int, pd.DataFrame]]]:
    """Todas as rodadas e horizontes do ciclo. Devolve as medidas e as previsões, sem gravar nada."""
    if registro.alvo == PLACAR:
        return placar.rodar(registro, fonte, rodadas)
    tem_campeao = registro.alvo == VOTO
    publicados = publicados_do_campeao(registro.alvo, registro.horizontes, fonte.raiz) if tem_campeao else {}
    das_arvores = publicados_das_arvores(registro.horizontes, fonte.raiz)
    tem_arvores = any(c.familia == "arvores" for c in registro.candidatos)
    por_rodada: dict = {f"rodada-{r.numero}": {} for r in rodadas}
    dos_campeoes: dict = {}
    das_variaveis: dict = {}
    previsoes = []
    for horizonte in registro.horizontes:  # por fora, para ler a tabela de variáveis uma vez só
        campeao, tabela = CAMPEOES[registro.alvo, horizonte] if tem_campeao else None, fonte.variaveis(horizonte)
        pelo_campeao = campeao == _ARVORES_DO_CICLO_1  # ele já lê todas as variáveis: não se refaz duas vezes
        com_arvores, sem_arvores = (LIMITE_DA_RODADA_3, SEM_ARVORES) if tem_campeao else (LIMITE_NA_PARTICIPACAO, SEM_ARVORES_NA_PARTICIPACAO)
        limite = None if pelo_campeao else com_arvores if tem_arvores else sem_arvores
        das_variaveis[horizonte] = {"pelo_campeao": pelo_campeao, "limite": limite, "rodadas": {}}
        _conferir_valores(tabela, registro.recorte, horizonte)
        for r in rodadas:
            nome = f"rodada-{r.numero}"
            etapa = fonte.etapa(r, horizonte, tabela, (*([campeao] if campeao else []), *registro.candidatos), registro.alvo)
            onde = onde_e_medido(etapa, registro.recorte)
            do_campeao = prever(etapa, campeao, campeao.nome) if campeao else None
            conferido = comparar_com_o_publicado(etapa, do_campeao[0], publicados) if campeao else None
            if conferido:
                dos_campeoes.setdefault(nome, {})[horizonte] = _exigir_igual(conferido, etapa, "o campeão não se repete")
            if pelo_campeao and conferido:
                das_variaveis[horizonte]["rodadas"][nome] = conferido
            elif tem_arvores and not pelo_campeao and (r.numero, horizonte) in das_arvores:
                # O número publicado é do alvo do voto, qualquer que seja o alvo do ciclo.
                do_voto = etapa if registro.alvo == VOTO else fonte.etapa(r, horizonte, tabela, (_ARVORES_DO_CICLO_1,))
                refeitas, _ = prever(do_voto, _ARVORES_DO_CICLO_1, _ARVORES_DO_CICLO_1.nome)
                conferidas = comparar_com_o_publicado(etapa, refeitas, das_arvores)
                das_variaveis[horizonte]["rodadas"][nome] = _exigir_igual(conferidas, etapa, "as variáveis não são as do ciclo 1")
            dos_candidatos = {c.nome: prever(etapa, c, f"ciclo-{registro.numero}-{c.nome}", registro.recorte) for c in registro.candidatos}
            por_rodada[nome][horizonte] = medir(etapa, registro, onde, do_campeao, dos_candidatos)
            previsoes += [(r.numero, etapa.para_gravar(t)) for t, _ in (*([do_campeao] if do_campeao else []), *dos_candidatos.values())]
    saida = {
        "conferencia_do_campeao": dos_campeoes if tem_campeao else SEM_CAMPEAO,
        "conferencia_das_variaveis": das_variaveis,
        "arquivos_lidos": dict(fonte.lidos),
        "rodadas": por_rodada,
        "ganho_do_ciclo": ciclo.ganho_do_ciclo(por_rodada),  # `SEM_VEREDITO` não está entre os que vencem
    }
    if registro.alvo == PARTICIPACAO:
        saida["como_ler"] = participacao.COMO_LER
    return saida, previsoes


def conferir_campeoes(captura: str, horizontes: Sequence[str] = HORIZONTES, raiz: Path | str = ".", rodadas: Sequence[Rodada] = RODADAS, alvo: str = "voto", com_variaveis: bool = False) -> Iterator[dict]:
    """Refaz o campeão de cada horizonte nas rodadas e o compara com o publicado. Não grava nada.

    `com_variaveis` refaz também as árvores do ciclo 1, nas rodadas em que têm publicado, onde o
    campeão não são elas. Só refaz método já medido.
    """
    fonte = Fonte(captura, Path(raiz))
    do_campeao, das_arvores = publicados_do_campeao(alvo, horizontes, raiz), publicados_das_arvores(horizontes, raiz)
    for horizonte in horizontes:
        campeao = CAMPEOES[alvo, horizonte]
        metodos = [(campeao, do_campeao, rodadas)]
        if com_variaveis and campeao != _ARVORES_DO_CICLO_1:
            metodos.append((_ARVORES_DO_CICLO_1, das_arvores, [r for r in rodadas if (r.numero, horizonte) in das_arvores]))
        tabela = fonte.variaveis(horizonte) if any(metodo.familia == "arvores" for metodo, *_ in metodos) else None
        for metodo, publicados, em in metodos:
            for r in em:
                relogio = time.monotonic()
                etapa = fonte.etapa(r, horizonte, tabela, (metodo,))
                previsoes, _ = prever(etapa, metodo, metodo.nome)
                das_regras = _perdas(etapa.das_regras)
                conferido = comparar_com_o_publicado(etapa, previsoes, publicados)
                yield {
                    "rodada": r.numero,
                    "horizonte": horizonte,
                    "metodo": metodo.nome,
                    "obtido": _arredondar(ciclo._log_loss(previsoes)),
                    "publicado": conferido and conferido["publicado"],
                    "igual": conferido and conferido["igual"],
                    "melhor_regra": _citar(das_regras, melhor(das_regras)),
                    "segundos": round(time.monotonic() - relogio, 1),
                }


# ---------------------------------------------------------------------------------------
# Livro de execuções
# ---------------------------------------------------------------------------------------


def _conferir_linha(texto: str, posicao: int) -> dict:
    onde = f"{LIVRO_DE_EXECUCOES}, linha {posicao}"
    try:
        linha = json.loads(texto)
    except ValueError as erro:
        raise CicloRecusado(f"{onde}: ilegível: {erro}") from erro
    _exigir(isinstance(linha, dict) and linha.get("evento") in ("inicio", "fim"), f"{onde}: não é um início nem um fim")
    faltam = [c for c in (CAMPOS_DO_INICIO if linha["evento"] == "inicio" else CAMPOS_DO_FIM) if c not in linha]
    _exigir(not faltam, f"{onde}: falta {', '.join(faltam)}")
    _exigir(_inteiro(linha["ciclo"]) and isinstance(linha["execucao"], str), f"{onde}: ciclo ou execução em forma errada")
    _exigir(linha["evento"] == "inicio" or linha["situacao"] in SITUACOES, f"{onde}: situação desconhecida")
    return linha


def ler_livro_de_execucoes(raiz: Path | str = ".") -> list[dict]:
    """As linhas do livro, na ordem. Livro que ainda não existe é livro vazio; linha fora do contrato é recusa.

    Só `\\n` separa linhas: outros separadores podem vir dentro de uma mensagem de erro.
    """
    arquivo = Path(raiz) / LIVRO_DE_EXECUCOES
    if not arquivo.exists():
        return []
    try:
        *linhas, resto = arquivo.read_bytes().decode("utf-8").split("\n")
    except UnicodeDecodeError as erro:
        raise CicloRecusado(f"{LIVRO_DE_EXECUCOES} é ilegível: {erro}") from erro
    _exigir(not resto, f"{LIVRO_DE_EXECUCOES} não termina em fim de linha: a última escrita ficou pela metade")
    return [_conferir_linha(linha, i) for i, linha in enumerate(linhas, 1)]


def ciclos_concluidos(livro: Iterable[dict]) -> list[int]:
    return sorted({linha["ciclo"] for linha in livro if linha["evento"] == "fim" and linha["situacao"] == CONCLUIDA})


def _numeros_dos_resultados(nomes: Iterable[str]) -> set[int]:
    achados = (re.fullmatch(r"ciclo-([1-9]\d*)\.json", nome) for nome in nomes)
    return {int(a[1]) for a in achados if a and int(a[1]) >= PRIMEIRO_CICLO}


def conferir_historia(numero: int, sha256: str, livro: Sequence[dict], raiz: Path) -> list[int]:
    """Recusa se o ciclo já foi medido ou se o livro, os resultados e o commit contam histórias diferentes.

    Devolve os ciclos concluídos antes deste.
    """
    resultado, pasta = RESULTADO_DO_CICLO.format(numero=numero), raiz / Path(LIVRO_DE_EXECUCOES).parent
    concluidos = ciclos_concluidos(livro)
    _exigir(not (raiz / resultado).exists(), f"o ciclo {numero} já foi medido: {resultado} existe")
    _exigir(numero not in concluidos, f"o ciclo {numero} já foi medido: {LIVRO_DE_EXECUCOES} traz uma execução concluída dele")

    em_commit = _git(raiz, "ls-tree", "--name-only", "-z", "HEAD", f"./{Path(LIVRO_DE_EXECUCOES).parent}/")
    _exigir(em_commit is not None, "o Git não listou os resultados em commit")
    nomes = {Path(n).name for n in em_commit.decode("utf-8", "replace").split("\0") if n}
    if Path(LIVRO_DE_EXECUCOES).name in nomes:
        do_commit, arquivo = _git(raiz, "show", f"HEAD:./{LIVRO_DE_EXECUCOES}"), raiz / LIVRO_DE_EXECUCOES
        no_disco = arquivo.read_bytes() if arquivo.exists() else b""
        _exigir(do_commit is not None and no_disco.startswith(do_commit), f"{LIVRO_DE_EXECUCOES} em disco não começa pelo que está em commit: o livro só cresce")
    no_disco = _numeros_dos_resultados(a.name for a in pasta.glob("ciclo-*.json"))
    sumidos = sorted(_numeros_dos_resultados(nomes) - no_disco)
    _exigir(not sumidos, f"há resultado em commit que não está no disco: ciclo {', '.join(map(str, sumidos))}")
    diferem = sorted(no_disco ^ set(concluidos))
    _exigir(not diferem, f"o livro e os resultados não batem: ciclo {', '.join(map(str, diferem))}. Se o resultado existe e falta a linha do fim, rode `python -m lab laboratorio --fechar <n>`")
    outros = {linha["execucao"] for linha in livro if linha["ciclo"] == numero and linha["sha256_do_registro"] != sha256}
    _exigir(not outros, f"o registro do ciclo {numero} mudou desde a execução {', '.join(sorted(outros))}: mudou, é outro ciclo")
    return concluidos


def _comparacoes(dado: dict) -> int:
    """Candidatos vezes horizontes, pelo registro do ciclo."""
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


def _sem_interrupcao():
    return _tratar_sinais((signal.SIGINT, *SINAIS), signal.SIG_IGN)


def _gravar_json(dado: dict, destino: Path) -> None:
    """Na forma de `placar_das_regras.gravar`, ao lado, e troca o nome no fim: está sempre inteiro."""
    parcial = destino.with_name(destino.name + ".parcial")
    try:
        _gravar_no_disco(dado, parcial)
        os.replace(parcial, destino)
    finally:
        parcial.unlink(missing_ok=True)


def _gravar_no_disco(dado: dict, arquivo: Path) -> None:
    placar_das_regras.gravar(dado, arquivo)
    with open(arquivo, "rb") as aberto:
        os.fsync(aberto.fileno())


def _gravar_resultado(saida: dict, destino: Path) -> None:
    """Inteiro ou nada, e nunca por cima: se `destino` já existe, `FileExistsError`."""
    parcial = destino.with_name(f"{destino.name}.{os.getpid()}.parcial")
    try:
        _gravar_no_disco(saida, parcial)
        os.link(parcial, destino)
    finally:
        parcial.unlink(missing_ok=True)


# ---------------------------------------------------------------------------------------
# Pasta do ciclo: a trava e o rastro, comuns a todos os clones ligados aos mesmos `dados`
# ---------------------------------------------------------------------------------------


def _pasta_do_ciclo(numero: int, captura: str, raiz: Path) -> Path:
    return raiz / PASTA_DAS_PREVISOES / captura / PASTA_DAS_PREVISOES_DO_CICLO.format(numero=numero)


def _ler_marca(pasta: Path) -> dict | None:
    try:
        marca = json.loads((pasta / MARCA_DA_EXECUCAO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return marca if isinstance(marca, dict) else None


def _travar(pasta: Path, marca: dict) -> None:
    """Cria a pasta do ciclo com a marca. Se ela já existe, outra execução mediu ou está medindo o ciclo."""
    numero = marca["ciclo"]
    falhou = pasta.with_name(PASTA_DA_EXECUCAO_QUE_FALHOU.format(numero=numero, execucao=marca["execucao"]))
    _exigir(not falhou.exists(), f"já houve uma execução {marca['execucao']}: rode de novo daqui a um segundo")
    for anterior in sorted(pasta.parent.glob(PASTA_DA_EXECUCAO_QUE_FALHOU.format(numero=numero, execucao="*"))):
        dela = _ler_marca(anterior)
        _exigir(dela is not None, f"{anterior} não tem marca legível: não se sabe com que registro ela rodou")
        _exigir(dela.get("sha256_do_registro") == marca["sha256_do_registro"], f"o registro do ciclo {numero} mudou desde a execução {dela.get('execucao')}, que falhou em {dela.get('clone')}: mudou, é outro ciclo")
    pasta.parent.mkdir(parents=True, exist_ok=True)
    with _sem_interrupcao():
        try:
            os.mkdir(pasta)
        except FileExistsError:
            dela = _ler_marca(pasta)
            quem = "sem marca legível" if dela is None else ", ".join(f"{campo}: {valor}" for campo, valor in dela.items())
            raise CicloRecusado(f"o ciclo {numero} já foi medido, está sendo medido ou foi morto no meio: {pasta} existe ({quem}). Ver ciclos/LEIAME.md, \"Se a execução falhar\"") from None
        _gravar_json(marca, pasta / MARCA_DA_EXECUCAO)


def _promover(pasta: Path) -> None:
    """Dá às previsões o nome final. Pode ser repetida: só move o que ainda está na provisória."""
    provisoria = pasta / PROVISORIA
    if provisoria.is_dir():
        for da_rodada in sorted(provisoria.iterdir()):
            os.rename(da_rodada, pasta / da_rodada.name)
        provisoria.rmdir()


def _guardar_falha(pasta: Path, marca: dict, erro: dict) -> None:
    """Apaga as previsões, anota o erro na marca e muda o nome da pasta: o ciclo pode ser repetido."""
    if (pasta / PROVISORIA).exists():
        shutil.rmtree(pasta / PROVISORIA)
    _gravar_json({**marca, "erro": erro}, pasta / MARCA_DA_EXECUCAO)
    os.rename(pasta, pasta.with_name(PASTA_DA_EXECUCAO_QUE_FALHOU.format(numero=marca["ciclo"], execucao=marca["execucao"])))


def _e_o_resultado_de(execucao: str, arquivo: Path) -> bool:
    """Se o resultado no disco foi gravado por esta execução. Existir não basta: pode ser de outra."""
    try:
        return json.loads(arquivo.read_text(encoding="utf-8")).get("execucao") == execucao
    except (OSError, ValueError, AttributeError):
        return False


# ---------------------------------------------------------------------------------------
# Execução
# ---------------------------------------------------------------------------------------


def executar(numero: int, captura: str, raiz: Path | str = ".", rodadas: Sequence[Rodada] = RODADAS) -> dict:
    """Roda o ciclo, grava o resultado e deixa no livro o início e o fim. `rodadas` existe para os testes."""
    raiz, resultado = Path(raiz), RESULTADO_DO_CICLO.format(numero=numero)
    # O que está daqui até a linha de início recusa sem ler dado e não vai ao livro.
    _exigir(numero >= PRIMEIRO_CICLO, f"os ciclos do laboratório começam no {PRIMEIRO_CICLO}")
    lido = _ler_bytes(numero, raiz)  # uma leitura só: o ciclo, o hash e o resultado saem dos mesmos bytes
    conteudo = _ler_toml(numero, lido)
    registro, procedencia = interpretar_registro(numero, conteudo), conferir_registro(numero, raiz, lido)
    livro = ler_livro_de_execucoes(raiz)
    antes = conferir_historia(numero, procedencia["sha256"], livro, raiz)
    comparacoes = COMPARACOES_ANTES_DO_LABORATORIO + _comparacoes(conteudo) + sum(_comparacoes(_ler_toml(n, _ler_bytes(n, raiz))) for n in antes)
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
    pasta = _pasta_do_ciclo(numero, captura, raiz)
    marca = {campo: identidade[campo] for campo in ("execucao", "ciclo", "commit", "sha256_do_registro")}
    marca |= {"quando": quando.isoformat(timespec="seconds"), "clone": str(raiz.resolve())}
    iniciada = False

    def anotar(evento: str, campos: Sequence[str], momento: datetime, **mais) -> None:
        linha = {**identidade, "evento": evento, "quando": momento.isoformat(timespec="seconds"), **mais}
        _escrever_no_livro({campo: linha[campo] for campo in campos}, raiz)

    def encerrar(erro: BaseException | None) -> None:
        # Interrompida logo depois de gravar o resultado, a execução terminou: não falhou.
        pronto = _e_o_resultado_de(identidade["execucao"], raiz / resultado)
        falha = None if pronto else {"tipo": type(erro).__name__, "mensagem": str(erro)}
        try:
            _promover(pasta) if pronto else _guardar_falha(pasta, marca, falha)
        finally:  # a linha do fim sai mesmo que a pasta não possa ser arrumada
            if iniciada:
                anotar(
                    "fim",
                    CAMPOS_DO_FIM,
                    _agora(),
                    situacao=CONCLUIDA if pronto else FALHOU,
                    duracao_em_segundos=round(time.monotonic() - relogio, 1),
                    erro=falha,
                    resultado=resultado if pronto else None,
                    sha256_do_resultado=coleta.sha256_do_arquivo(raiz / resultado) if pronto else None,
                )

    with _tratar_sinais(SINAIS, _interromper):
        _travar(pasta, marca)
        falha = None
        try:
            with _sem_interrupcao():
                anotar("inicio", CAMPOS_DO_INICIO, quando)
                iniciada = True
            medido, previsoes = rodar(registro, Fonte(captura, raiz), rodadas)
            saida = {
                "ciclo": numero,
                "captura": captura,
                "execucao": identidade["execucao"],
                "commit": procedencia["commit"],
                "registro": {"arquivo": caminho_do_registro(numero), "sha256": procedencia["sha256"], "commit_do_registro": procedencia["commit_do_registro"], "conteudo": conteudo},
                "versoes": identidade["versoes"],
                "usos_anteriores_da_rodada_3": USOS_DA_RODADA_3_ANTES_DO_LABORATORIO + len(antes),
                "comparacoes_ate_aqui": comparacoes,
                "comparacoes_do_ciclo_1_nessa_conta": COMPARACOES_ANTES_DO_LABORATORIO,
                "ln2": _arredondar(ciclo.LN_2),
                **medido,
            }
            # As previsões trazem o voto: só ganham o nome final depois de o resultado existir.
            gravar = {VOTO: rodada.gravar, PARTICIPACAO: participacao.gravar, PLACAR: placar.gravar}[registro.alvo]
            for numero_da_rodada, tabela in previsoes:
                gravar(tabela, PROVISORIA, numero_da_rodada, pasta)
            _gravar_resultado(saida, raiz / resultado)
        except BaseException as erro:
            falha = erro
            raise
        finally:
            with _sem_interrupcao():
                encerrar(falha)
    return saida


def fechar(numero: int, raiz: Path | str = ".") -> dict:
    """Escreve a linha do fim de uma execução que gravou o resultado e morreu antes de anotá-lo. Não mede nada."""
    raiz, resultado = Path(raiz), RESULTADO_DO_CICLO.format(numero=numero)
    _exigir(numero >= PRIMEIRO_CICLO, f"os ciclos do laboratório começam no {PRIMEIRO_CICLO}")
    _exigir((raiz / resultado).is_file(), f"{resultado} não existe: não há execução a fechar. Se ela falhou, o ciclo é rodado de novo")
    livro = ler_livro_de_execucoes(raiz)
    _exigir(numero not in ciclos_concluidos(livro), f"o ciclo {numero} já tem execução concluída no livro")
    com_fim = {linha["execucao"] for linha in livro if linha["evento"] == "fim"}
    abertas = [linha for linha in livro if linha["ciclo"] == numero and linha["evento"] == "inicio" and linha["execucao"] not in com_fim]
    dona = next((linha for linha in abertas if _e_o_resultado_de(linha["execucao"], raiz / resultado)), None)
    _exigir(dona is not None, f"{resultado} não é de nenhuma execução do ciclo {numero} que esteja no livro com início e sem fim")
    fim = {
        **{campo: dona[campo] for campo in CAMPOS_DO_INICIO},
        "evento": "fim",
        "quando": _agora().isoformat(timespec="seconds"),
        "situacao": CONCLUIDA,
        "duracao_em_segundos": None,  # não se sabe: a hora é a do fechamento
        "erro": None,
        "resultado": resultado,
        "sha256_do_resultado": coleta.sha256_do_arquivo(raiz / resultado),
        "fechada_depois": True,
    }
    pasta = _pasta_do_ciclo(numero, dona["captura"], raiz)
    with _sem_interrupcao():
        if (_ler_marca(pasta) or {}).get("execucao") == dona["execucao"]:
            _promover(pasta)
        _escrever_no_livro(fim, raiz)
    return fim
