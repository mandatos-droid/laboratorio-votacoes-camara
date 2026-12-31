"""O programa da primeira prova lacrada, aberta em 30/12/2026 (protocolo, seções 5 e 8).

    python -m lab prova             ->  recusa: a primeira prova já foi aberta (relatorios/prova.json)
    python -m lab prova --ensaio    ->  relatorios/prova-ensaio.json
    python -m lab prova --conferir  ->  relatorios/prova-conferencia.json

O período dela, 2025-2026, é hoje desenvolvimento: a rodada 3 (D-086). `--conferir` refaz a
conta sobre as tabelas de desenvolvimento e diz se cada medida é a publicada em
`relatorios/prova.json`, que não muda. O programa que abrirá a segunda prova (2027) ainda não
existe, e `abrir` e `lacre.abrir_prova` recusam sempre. O que segue descreve a abertura como foi
feita, pelo que hoje se chama `abrir_como_na_primeira`.

Todos os comandos percorrem a mesma função, `executar`. Só muda a rodada e de onde vêm as
tabelas: a prova usava `lacre.abrir_prova`; o ensaio lê as tabelas de desenvolvimento do
disco, treina em 2019-2022 e testa em 2023-2024, e pode ser repetido à vontade. É ele que
mostrou que o programa chega ao fim antes de a prova ser gasta.

Ordem da abertura: conferir o que pode ser conferido sem abrir nada, inclusive o ensaio do
commit congelado, os arquivos brutos contra o manifesto e as bibliotecas contra
`requirements.txt`; gravar a marca, `relatorios/prova-aberta.json`, e pô-la em um commit só
dela; só então ler o período lacrado. Daí em diante a prova conta como aberta, mesmo que o
programa falhe. Se falhar antes de gravar o resultado, o mesmo comando pode ser repetido, com
o mesmo commit congelado, os mesmos dados e as mesmas versões: a conta é a mesma, e cada
tentativa fica anotada. No fim, `relatorios/prova.json` e a marca, com o hash dele, vão para
um commit só dos dois. Com o resultado gravado, não há como repetir.

Se o que falhou foi o código, uma única correção é aceita, por um segundo registro que
`lacre.correcao` confere (protocolo, seção 8.1, caso B). O mesmo comando roda então com o
método corrigido, e o resultado sai marcado como abertura em duas etapas.

A marca é procurada no disco e em todo o histórico que o repositório conhece: ramos locais e
remotos, etiquetas e o diário de referências (`reflog`). Apagar o arquivo ou trocar de ramo
não a esconde. É proteção contra descuido, não contra má-fé: quem controla a máquina pode
apagar o histórico ou escrever outro programa. O que protege fora dela é o `git push`, que
este programa não faz.

O ajuste, a partição do treino e a forma das previsões são os de `lab/ciclo.py`; as regras,
os de `lab/placar_das_regras.py`; as medidas e o veredito, os de `lab/medidas.py`. Aqui não
há nenhum parâmetro de método além da rodada e de qual modelo vai a cada horizonte.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import signal
import subprocess
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime
from importlib import metadata
from pathlib import Path

import pandas as pd

from . import canonico, ciclo, coleta, fontes, lacre, medidas, modelos, placar_das_regras, registro, rodada, variaveis
from . import legislativo, objetos  # noqa: F401  (ao serem importados, registram os contratos das tabelas deles)
from .previsao import PASTA_DAS_PREVISOES, RODADAS, Rodada
from .tempo import HORIZONTES, Base


RODADA_DA_PROVA = RODADAS[2]  # treino 2019-2024, teste 2025-2026: a primeira prova é a rodada 3
RODADA_DO_ENSAIO = RODADAS[1]

# O que vai à prova em cada horizonte (decisão D-072).
MODELO_POR_HORIZONTE = {
    "H1": modelos.ModeloRegras.nome,
    "H2": modelos.ModeloRegras.nome,
    "H3": modelos.ModeloArvores.nome,
}

RESULTADO = lacre.RESULTADO_DA_PROVA
RESULTADO_DO_ENSAIO = lacre.RESULTADO_DO_ENSAIO
RESULTADO_DA_CONFERENCIA = "relatorios/prova-conferencia.json"
MAXIMO_DE_DIFERENCAS = 50  # quantas a conferência mostra de cada bloco; a contagem é sempre a inteira
ABERTURA = lacre.MARCA_DE_ABERTURA
MANIFESTOS = "manifestos"
SINAIS = (signal.SIGTERM, signal.SIGHUP)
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


# O que regras, variáveis e modelos leem de cada tabela, pela `Base`. Tabela ausente daqui não é
# lida. `test_prova.py` adultera todo o resto e confere que nenhuma previsão muda.
LIDO_PELO_METODO = {
    "votacoes": ("id_votacao", "data", "ano", "aberta_em", "ordem_no_dia", "id_proposicao", "tipo_proposicao"),
    "resultados": ("id_votacao", "publico_em", "elegivel"),
    "votos": ("id_votacao", "id_deputado", "publico_em", "voto", "escolha", "partido"),
    "orientacoes": ("id_votacao", "bancada_bruta", "data", "publico_em", "tipo_bancada", "orientacao"),
    "orientacao_por_partido": ("id_votacao", "partido", "publico_em", "orientacao", "via"),
    "eventos_de_mandato": ("id_deputado", "quando", "publico_em", "legislatura", "situacao", "partido"),
    "autores_de_proposicao": ("id_proposicao", "publico_em", "primeiro_signatario", "tipo_autor", "partido"),
    "objeto_previo": ("id_votacao", "publico_em", "evidencia_em", "grupo_do_objeto"),
}


def _so_o_lido(tabelas: dict[str, pd.DataFrame], votadas: set) -> dict[str, pd.DataFrame]:
    """As mesmas tabelas, só com as linhas e as colunas que o método lê.

    De autoria, só o primeiro signatário das proposições `votadas`. Dos eventos de mandato, a
    `sequencia` só serve para ordenar os do mesmo instante: entra a posição, não o número.
    """
    saida = {nome: tabelas[nome][list(colunas)] for nome, colunas in LIDO_PELO_METODO.items()}
    autores = saida["autores_de_proposicao"]
    saida["autores_de_proposicao"] = autores[autores["primeiro_signatario"].astype(bool) & autores["id_proposicao"].isin(votadas)]
    posicao = tabelas["eventos_de_mandato"].sort_values("sequencia").groupby(["id_deputado", "quando"]).cumcount()
    saida["eventos_de_mandato"] = saida["eventos_de_mandato"].assign(posicao_no_instante=posicao)  # casa pelo índice
    return saida


def _diferencas(em_uso: dict[str, pd.DataFrame], gravadas: dict[str, pd.DataFrame]) -> dict[str, dict]:
    """Por tabela, quantas unidades do livro de capturas diferem entre as duas bases."""
    lados = (registro.impressoes(t)[["tabela", "unidade", "impressao"]] for t in (em_uso, gravadas))
    juntas = next(lados).merge(next(lados), on=["tabela", "unidade"], how="outer", suffixes=("_em_uso", "_no_disco"), indicator="lado")
    saida = {}
    for nome in sorted({*em_uso, *gravadas}):
        da_tabela = juntas[juntas["tabela"] == nome]
        nas_duas = da_tabela[da_tabela["lado"] == "both"]
        conta = {
            "so_na_base_em_uso": int((da_tabela["lado"] == "left_only").sum()),
            "so_no_desenvolvimento_gravado": int((da_tabela["lado"] == "right_only").sum()),
            "com_conteudo_diferente": int((nas_duas["impressao_em_uso"] != nas_duas["impressao_no_disco"]).sum()),
        }
        saida[nome] = {"unidades": len(da_tabela), "diferem": sum(conta.values()), **conta}
    return saida


def conferir_desenvolvimento(tabelas: dict[str, pd.DataFrame], gravadas: dict[str, pd.DataFrame]) -> dict:
    """Quantas unidades do desenvolvimento diferem entre as tabelas em uso e o desenvolvimento gravado.

    Diferença não é erro (decisão D-053): a construção que lê o período lacrado pode mudar linha
    antiga, como a autoria de uma proposição. É dado do relatório. `no_que_o_metodo_le` refaz a
    conta só com as linhas e as colunas de `LIDO_PELO_METODO`: é ela que diz se a diferença pode
    mudar alguma previsão. No ensaio e em `conferir` as duas bases são a mesma, e o zero não prova nada.
    """
    em_uso, _, _ = canonico.separar(tabelas)
    por_tabela = _diferencas(em_uso, gravadas)
    votadas = {*tabelas["votacoes"]["id_proposicao"].dropna(), *gravadas["votacoes"]["id_proposicao"].dropna()}
    do_metodo = _diferencas(_so_o_lido(em_uso, votadas), _so_o_lido(gravadas, votadas))
    return {
        "por_tabela": por_tabela,
        "unidades_que_diferem": sum(t["diferem"] for t in por_tabela.values()),
        "no_que_o_metodo_le": {"por_tabela": do_metodo, "unidades_que_diferem": sum(t["diferem"] for t in do_metodo.values())},
        "atinge_o_que_o_metodo_le": any(t["diferem"] for t in do_metodo.values()),
        "erro": None,
    }


def _conferir_sem_parar(tabelas: dict[str, pd.DataFrame], gravadas: dict[str, pd.DataFrame]) -> dict:
    """A conferência só informa: um erro dentro dela vai para o relatório e não derruba a prova já aberta."""
    try:
        return conferir_desenvolvimento(tabelas, gravadas)
    except Exception as erro:
        return {"atinge_o_que_o_metodo_le": None, "erro": f"{type(erro).__name__}: {erro}"}


# ---------------------------------------------------------------------------------------
# Percurso único: prova e ensaio
# ---------------------------------------------------------------------------------------


def _gravar(saida: dict, destino: Path) -> Path:
    """Grava ao lado e troca o nome no fim: `destino` ou não existe, ou está inteiro."""
    conteudo = json.dumps(saida, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    try:
        with open(parcial, "w", encoding="utf-8") as arquivo:
            arquivo.write(conteudo)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(parcial, destino)
    finally:
        parcial.unlink(missing_ok=True)
    return destino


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
    """O caminho inteiro sobre as tabelas que `origem` entrega. A prova e o ensaio passam por aqui.

    As previsões, que trazem o voto, só vão para o disco depois de todos os horizontes
    terminarem: uma falha em H3 não deixa H1 e H2 à vista, sem medida publicada.
    """
    tabelas = origem()
    conferencia = _conferir_sem_parar(tabelas, gravadas)
    base = Base(tabelas)
    del tabelas
    saida: dict = {"conferencia_do_desenvolvimento": conferencia, "horizontes": {}, "ln2": round(ciclo.LN_2, medidas.CASAS)}
    previsoes = {}
    for horizonte in horizontes:
        saida["horizontes"][horizonte], previsoes[horizonte] = rodar_horizonte(base, r, horizonte)
    for horizonte, por_metodo in previsoes.items():
        _gravar_previsoes(por_metodo, pasta_das_previsoes / horizonte)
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


def _conferir_dados(captura: str, commit: str, raiz: Path) -> str:
    """Recusa se os arquivos brutos não forem os do manifesto do commit congelado. Devolve o hash do manifesto.

    Compara o hash de cada arquivo inteiro, como `make base`. Não interpreta conteúdo nenhum.
    """
    manifesto, bruto = Path(MANIFESTOS) / f"captura-{captura}.json", raiz / "dados/bruto" / captura
    if not bruto.is_dir():
        raise FileNotFoundError(f"sem arquivos brutos em {bruto}: rode `make base` antes")
    versionado = subprocess.run(["git", "show", f"{commit}:{manifesto.as_posix()}"], cwd=raiz, capture_output=True)
    if versionado.returncode != 0 or not (raiz / manifesto).exists() or (raiz / manifesto).read_bytes() != versionado.stdout:
        raise lacre.ProvaLacrada(f"{manifesto} não é o do commit congelado {commit[:10]}")
    registrados = json.loads(versionado.stdout)["arquivos"]
    a_mais = {a.name for a in bruto.iterdir() if a.is_file()} - set(registrados)
    diferem = sorted({*coleta.comparar_com_manifesto(raiz / manifesto, bruto), *a_mais})
    if diferem:
        raise lacre.ProvaLacrada(f"{len(diferem)} arquivo(s) de {bruto} não conferem com {manifesto}: {', '.join(diferem[:5])}")
    return hashlib.sha256(versionado.stdout).hexdigest()


def _conferir_versoes() -> dict:
    """Recusa se alguma biblioteca instalada não for a de `requirements.txt`."""
    pedidas, em_uso = dict(re.findall(r"^([\w.-]+)==(\S+)", DEPENDENCIAS.read_text(encoding="utf-8"), re.MULTILINE)), versoes()
    diferem = [f"{nome} {em_uso['dependencias'][nome]} em vez de {versao}" for nome, versao in pedidas.items() if em_uso["dependencias"][nome] != versao]
    if diferem:
        raise lacre.ProvaLacrada(f"bibliotecas diferentes das de {DEPENDENCIAS.name}: {', '.join(diferem[:5])}")
    return em_uso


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
    previsoes = raiz / PASTA_DAS_PREVISOES / captura / "prova-ensaio"
    saida = executar(RODADA_DO_ENSAIO, lambda: gravadas, gravadas, previsoes)
    saida = {**procedencia, "modo": "ensaio", "abertura": None, "abertura_em_duas_etapas": False, "execucao": _tempo(inicio, relogio), "previsoes": _previsoes_no_disco(previsoes), **saida}
    return _gravar(saida, raiz / RESULTADO_DO_ENSAIO)


def _folhas(valor: object, caminho: str = "") -> Iterator[tuple[str, str]]:
    """Cada valor de um JSON, com o caminho até ele e o texto exato. Lista ou objeto vazio conta como valor."""
    filhos = valor.items() if isinstance(valor, dict) else enumerate(valor) if isinstance(valor, list) else ()
    if not valor or not isinstance(valor, (dict, list)):
        yield caminho, json.dumps(valor, ensure_ascii=False)
    for chave, filho in filhos:
        nome = str(chave).replace("/", "~1")  # a barra só separa níveis
        yield from _folhas(filho, f"{caminho}/{nome}" if caminho else nome)


def _comparar(publicado: object, refeito: object) -> dict:
    """Valor a valor, sem tolerância. O que falta em um dos lados aparece como `None`."""
    antes, agora = dict(_folhas(publicado)), dict(_folhas(refeito))
    diferem = [c for c in sorted({*antes, *agora}) if antes.get(c) != agora.get(c)]
    ler = lambda texto: None if texto is None else json.loads(texto)
    return {
        "iguais": not diferem,
        "valores_comparados": len({*antes, *agora}),
        "valores_que_diferem": len(diferem),
        "diferencas": [{"caminho": c, "na_prova": ler(antes.get(c)), "na_conferencia": ler(agora.get(c))} for c in diferem[:MAXIMO_DE_DIFERENCAS]],
    }


def comparar_com_a_prova(prova: dict, refeita: dict) -> dict:
    """Por horizonte, se todas as medidas e o veredito são os publicados; à parte, o `ln2`."""
    refeita = json.loads(json.dumps(refeita, ensure_ascii=False))  # a mesma forma de quem foi lido do disco
    do_horizonte = lambda saida, h: {"medidas": saida["horizontes"].get(h), "veredito": saida["vereditos"].get(h)}
    por_horizonte = {h: _comparar(do_horizonte(prova, h), do_horizonte(refeita, h)) for h in sorted({*prova["horizontes"], *refeita["horizontes"]})}
    ln2 = _comparar(prova["ln2"], refeita["ln2"])
    return {"iguais": ln2["iguais"] and all(c["iguais"] for c in por_horizonte.values()), "por_horizonte": por_horizonte, "ln2": ln2}


def conferir(captura: str, raiz: Path | str = ".") -> Path:
    """Refaz a primeira prova como rodada 3, sobre o desenvolvimento gravado, e a compara com a publicada.

    Não abre nada, não muda `relatorios/prova.json` e pode ser repetido.

    Compara, valor a valor e sem tolerância, as medidas de `horizontes`, os `vereditos` e o `ln2`. Não
    compara as previsões, nem `conferencia_do_desenvolvimento`, `versoes` e `abertura`. Os SHA-256 das
    previsões, em `previsoes`, diferem dos de `relatorios/prova.json` sem que a conta tenha mudado: a
    coluna `dia` é gravada em segundos na prova, que montou as tabelas em memória, e em milissegundos
    aqui, que as lê do disco. A revisão da troca dos períodos conferiu os 20 arquivos valor a valor, e
    são iguais (`docs/revisoes/troca-dos-periodos-revisao.md`, achado 7).
    """
    raiz, inicio, relogio = Path(raiz), _agora(), time.monotonic()
    publicada = json.loads((raiz / RESULTADO).read_text(encoding="utf-8"))
    procedencia, gravadas = _procedencia(captura, raiz), _desenvolvimento(captura, raiz)
    previsoes = raiz / PASTA_DAS_PREVISOES / captura / "prova-conferencia"
    refeita = executar(RODADA_DA_PROVA, lambda: gravadas, gravadas, previsoes)
    saida = {**procedencia, "modo": "conferência", "sha256_da_prova": coleta.sha256_do_arquivo(raiz / RESULTADO), "execucao": _tempo(inicio, relogio), "previsoes": _previsoes_no_disco(previsoes), **comparar_com_a_prova(publicada, refeita)}
    return _gravar(saida, raiz / RESULTADO_DA_CONFERENCIA)


def _marcas_conhecidas(raiz: Path) -> list[dict]:
    """Toda versão da marca de abertura, a do disco e as do histórico."""
    textos = [(raiz / ABERTURA).read_text(encoding="utf-8")] if (raiz / ABERTURA).exists() else []
    vistas = (lacre._git(raiz, "show", f"{commit}:{ABERTURA}") for commit in lacre.commits_com(raiz, ABERTURA))
    textos += [vista.stdout for vista in vistas if vista.returncode == 0]  # falha no commit que apagou o arquivo
    try:
        return [json.loads(texto) for texto in textos]
    except json.JSONDecodeError as erro:
        raise lacre.ProvaLacrada(f"há uma marca de abertura ilegível em {ABERTURA}: a prova já foi aberta e é preciso ver o que houve") from erro


class ResultadoForaDoGit(Exception):
    """A prova terminou e o resultado está no disco, mas não foi para um commit."""


class Interrompida(BaseException):
    """O processo recebeu um sinal para terminar. Não é `Exception`, para ninguém no caminho a engolir."""


@contextmanager
def _sinais_como_excecao() -> Iterator[None]:
    """`SIGTERM` e `SIGHUP` viram exceção, para a falha ser anotada como a de um Ctrl-C.

    Só o primeiro sinal conta: os seguintes não interrompem a anotação. Sinal que já estava
    ignorado continua ignorado, ou o `nohup` deixaria de proteger o processo.
    """

    def interromper(numero, _):
        for sinal in anteriores:
            signal.signal(sinal, signal.SIG_IGN)
        raise Interrompida(signal.Signals(numero).name)

    na_principal = threading.current_thread() is threading.main_thread()  # só ela pode instalar tratador
    anteriores = {s: signal.getsignal(s) for s in SINAIS if na_principal and signal.getsignal(s) not in (signal.SIG_IGN, None)}
    try:
        for sinal in anteriores:
            signal.signal(sinal, interromper)
        yield
    finally:
        for sinal, tratador in anteriores.items():
            signal.signal(sinal, tratador)


def _por_em_commit(raiz: Path, mensagem: str, *arquivos: str) -> None:
    """Põe os arquivos em um commit só deles, sem levar junto o que mais estiver preparado."""
    for comando in (("add", "--", *arquivos), ("commit", "-q", "--only", "-m", mensagem, "--", *arquivos)):
        feito = lacre._git(raiz, *comando)
        if feito.returncode != 0:
            raise lacre.ProvaLacrada(f"não consegui pôr {' e '.join(arquivos)} em commit: {(feito.stderr or feito.stdout).strip()}")


def _previsoes_no_disco(pasta: Path) -> dict[str, dict[str, str]]:
    """Por horizonte, os arquivos de previsão que existem e o SHA-256 de cada um."""
    return {h.name: {a.name: coleta.sha256_do_arquivo(a) for a in sorted(h.iterdir())} for h in sorted(pasta.glob("*")) if h.is_dir()}


def _campos_que_diferem(marca: dict, identidade: dict) -> list[str]:
    """Campos em que a marca anterior impede esta tentativa.

    Só a `correcao` pode mudar entre tentativas, e só de nenhuma para uma. Marca sem o campo é
    de antes de ele existir, e vale como nenhuma.
    """
    diferem = {campo for campo in identidade if campo != "correcao" and marca.get(campo) != identidade[campo]}
    if marca.get("correcao") is not None and marca["correcao"] != identidade["correcao"]:
        diferem.add("correcao")
    return sorted(diferem)


def _anotar_abertura(identidade: dict, raiz: Path, inicio: datetime, previsoes: Path) -> dict:
    """Grava a marca de abertura e a põe em commit. Repetição depois de falha acrescenta uma tentativa às anteriores.

    `identidade` é o que não pode mudar entre tentativas, salvo a correção que passa a existir
    (`_campos_que_diferem`). Se o commit falhar, a marca volta a ser a que era: nada foi lido, e
    a prova não conta como aberta.
    """
    arquivo, tentativas = raiz / ABERTURA, []
    for marca in _marcas_conhecidas(raiz):
        diferem = _campos_que_diferem(marca, identidade)
        if diferem:
            raise lacre.ProvaLacrada(f"a prova já foi aberta em {marca['tentativas'][0]['inicio']} com outro método, registro, dado ou ambiente; difere em: {', '.join(diferem)} ({ABERTURA})")
        # vale a que sabe mais: a do disco pode ter o desfecho que não chegou a um commit, e a do histórico, mais tentativas
        tentativas = max(tentativas, marca["tentativas"], key=lambda t: (len(t), sum("fim" in uma for uma in t), sum("falha" in uma for uma in t)))
    corrigida = identidade["correcao"]
    tentativa = {
        "inicio": inicio.isoformat(timespec="seconds"),
        "metodo": corrigida["commit_corrigido"] if corrigida else identidade["commit_congelado"],
        "previsoes_que_ja_existiam": _previsoes_no_disco(previsoes),
    }
    abertura = {**identidade, "tentativas": [*tentativas, tentativa]}
    anterior = arquivo.read_bytes() if arquivo.exists() else None
    try:
        _gravar(abertura, arquivo)
        _por_em_commit(raiz, f"Abre a prova lacrada: tentativa {len(abertura['tentativas'])}", ABERTURA)
    except BaseException:
        lacre._git(raiz, "reset", "-q", "--", ABERTURA)
        arquivo.unlink(missing_ok=True)
        if anterior is not None:
            arquivo.write_bytes(anterior)
        raise
    return abertura


def _anotar_falha(abertura: dict, erro: BaseException, raiz: Path, previsoes: Path) -> None:
    """Acrescenta à marca o que a tentativa que falhou deixou no disco. Nunca esconde o erro original.

    Só o tipo do erro: a mensagem poderia trazer dado do período lacrado para o repositório público.
    Sem conseguir listar as previsões, a falha é anotada com `None` no lugar da lista.
    """
    try:
        no_disco = _previsoes_no_disco(previsoes)
    except Exception as outro:
        no_disco = None
        erro.add_note(f"não consegui listar as previsões que ficaram em {previsoes}: {outro}")
    abertura["tentativas"][-1]["falha"] = {"erro": type(erro).__name__, "previsoes_no_disco": no_disco}
    try:
        _gravar(abertura, raiz / ABERTURA)
        _por_em_commit(raiz, f"Prova lacrada: a tentativa {len(abertura['tentativas'])} falhou", ABERTURA)
    except (OSError, lacre.ProvaLacrada) as outro:
        erro.add_note(f"a falha não ficou anotada em commit em {ABERTURA}: {outro}")


def _instrucao_do_commit() -> str:
    return f"a prova terminou e {RESULTADO} está no disco, mas não em commit. Não apague nem repita: rode `git add -- {ABERTURA} {RESULTADO}` e `git commit --only -m 'Prova lacrada: resultado' -- {ABERTURA} {RESULTADO}`"


def _anotar_fim(abertura: dict, previsoes: dict, raiz: Path) -> None:
    """Anota na marca que a tentativa chegou ao fim, com os hashes, e põe a marca e o resultado em um commit só deles.

    Vem depois de o resultado existir: o que falhar aqui não é falha da prova e não se anota como tal.
    """
    try:
        abertura["tentativas"][-1]["fim"] = {"sha256_do_resultado": coleta.sha256_do_arquivo(raiz / RESULTADO), "previsoes": previsoes}
        _gravar(abertura, raiz / ABERTURA)
        _por_em_commit(raiz, "Prova lacrada: resultado", ABERTURA, RESULTADO)
    except Exception as erro:
        raise ResultadoForaDoGit(f"{_instrucao_do_commit()} ({erro})") from erro
    except BaseException as erro:  # Ctrl-C ou sinal
        erro.add_note(_instrucao_do_commit())
        raise


def abrir(captura: str, raiz: Path | str = ".") -> Path:
    """Recusa sempre, sem ler, gravar nem pôr nada em commit, enquanto a segunda prova não tiver programa."""
    raise lacre.ProvaLacrada("a primeira prova já foi aberta, em 30/12/2026, e não se repete; a segunda (2027) está lacrada e ainda não tem programa de abertura (docs/protocolo-2.md, seção 6)")


def abrir_como_na_primeira(captura: str, raiz: Path | str = ".") -> Path:
    """O programa que abriu a primeira prova e gravou `relatorios/prova.json`, em 30/12/2026.

    Nenhum comando o chama. Fica como ponto de partida do programa da segunda prova, e os testes do
    registro, da marca e da correção o exercitam. Mesmo chamado, para em `lacre.abrir_prova`.
    """
    with _sinais_como_excecao():
        return _abrir(captura, raiz)


def _abrir(captura: str, raiz: Path | str) -> Path:
    raiz, inicio, relogio = Path(raiz), _agora(), time.monotonic()
    if (raiz / RESULTADO).exists() or lacre.commits_com(raiz, RESULTADO):
        raise lacre.ProvaLacrada(f"a prova já foi aberta: {RESULTADO} existe, no disco ou no histórico do Git")
    commit = lacre.commit_congelado(raiz)
    # O que pode falhar sem abrir a prova falha aqui, antes de ela contar como aberta.
    lacre.ensaio_do_congelado(raiz, commit)
    identidade = {
        "captura": captura,
        "commit_congelado": commit,
        "registro": lacre.REGISTRO_DE_ABERTURA,
        "sha256_do_registro": hashlib.sha256((raiz / lacre.REGISTRO_DE_ABERTURA).read_bytes()).hexdigest(),
        "sha256_do_manifesto": _conferir_dados(captura, commit, raiz),
        "versoes": _conferir_versoes(),
        "correcao": lacre.correcao(raiz),
    }
    fontes.definir_captura(captura)
    gravadas = _desenvolvimento(captura, raiz)
    bruto, previsoes = raiz / "dados/bruto" / captura, raiz / PASTA_DAS_PREVISOES / captura / "prova"
    abertura = _anotar_abertura(identidade, raiz, inicio, previsoes)
    try:
        procedencia = _procedencia(captura, raiz)  # o commit é o da marca, que vem depois do congelado
        saida = executar(RODADA_DA_PROVA, lambda: lacre.abrir_prova(bruto, raiz), gravadas, previsoes)
        saida["previsoes"] = _previsoes_no_disco(previsoes)
        saida = {**procedencia, "modo": "prova", "abertura": abertura, "abertura_em_duas_etapas": abertura["correcao"] is not None, "execucao": _tempo(inicio, relogio), **saida}
        destino = _gravar(saida, raiz / RESULTADO)
    except BaseException as erro:
        if (raiz / RESULTADO).exists():  # interrompida logo depois da gravação: terminou, não falhou
            erro.add_note(_instrucao_do_commit())
        else:
            _anotar_falha(abertura, erro, raiz, previsoes)
        raise
    _anotar_fim(abertura, saida["previsoes"], raiz)
    return destino
