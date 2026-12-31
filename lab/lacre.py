"""Lacre da prova: as votações de 2027, segunda prova, só são montadas para auditoria.

A primeira prova (2025-2026) foi aberta uma única vez, em 30/12/2026, e o seu
período é hoje desenvolvimento (D-083 e D-086). A segunda é o ano de 2027, com a
legislatura 58 (protocolo 2.0, seções 2, 6 e 7):

1. Na auditoria estrutural da base e na captura diária
   (`tabelas_para_auditoria_estrutural`), 2027 é montado em memória. Não vai
   para `dados/canonico`; o livro de capturas guarda o que mudou.
2. A abertura ainda não existe: `abrir_prova` recusa sempre. O programa da
   segunda prova será construído e revisto antes de julho de 2027.

O resto deste módulo é a conferência do registro da primeira abertura, mantida
como foi usada para servir de ponto de partida à segunda. Ela exige no Git o
registro de abertura com o commit do método congelado (regra 3 do experimento).
Se um defeito de código impedir o programa de terminar depois de aberta a
prova, uma única correção é aceita, por um segundo registro (`correcao`;
protocolo, seção 8.1, caso B).

O lacre é disciplina com alarme, não cofre: os arquivos brutos de 2027
estarão no disco e quem escrever código para lê-los consegue. O que o projeto
garante é que nenhum caminho normal chega lá: `canonico.construir` não lê o
período lacrado por padrão, e um teste acusa qualquer módulo fora da
construção da base que tente.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

import pandas as pd

from . import canonico, contratos, fontes

REGISTRO_DE_ABERTURA = "docs/abertura-da-prova.md"
REGISTRO_DA_CORRECAO = "docs/abertura-da-prova-correcao.md"
MARCA_DE_ABERTURA = "relatorios/prova-aberta.json"  # escrita e posta em commit por `lab/prova.py`, antes da leitura
RESULTADO_DA_PROVA = "relatorios/prova.json"
RESULTADO_DO_ENSAIO = "relatorios/prova-ensaio.json"
CODIGO_DO_METODO = "lab"
# O que pode mudar entre o congelamento e a abertura sem ser mudança de método.
FORA_DO_METODO = (REGISTRO_DE_ABERTURA, "docs", "relatorios", "registro", "manifestos", "README.md")
# Documentos que dizem o que é medido e como: mudar um deles depois do congelamento é mudar o método.
DOCUMENTOS_DO_METODO = ("docs/protocolo.md", "docs/ciclos")
# O que uma correção não pode tocar: o próprio lacre, que é quem a confere, e os documentos do método.
INTOCADO_PELA_CORRECAO = ("lab/lacre.py", *DOCUMENTOS_DO_METODO)
PASTA_DAS_REVISOES = "docs/revisoes/"
# O que o ensaio do commit corrigido tem de repetir do ensaio do commit congelado.
MEDIDAS_DO_ENSAIO = ("horizontes", "vereditos", "ln2")

# Módulos que constroem a base e por isso podem ler arquivo bruto. Todo o
# resto (regras, modelos, avaliação) só recebe tabelas de desenvolvimento.
MODULOS_DA_BASE = ("canonico.py", "coleta.py", "lacre.py", "__main__.py", "fontes.py", "legislativo.py", "objetos.py", "registro.py", "incremental.py", "segunda_fonte.py", "exploracao.py", "prova.py")


class ProvaLacrada(Exception):
    """Tentativa de ler a prova sem um registro de abertura válido."""


def _git(raiz: Path, *argumentos: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *argumentos], cwd=raiz, capture_output=True, text=True)


def exigir_captura_de_desenvolvimento(captura: str) -> str:
    """Devolve o nome da captura, ou recusa se ela não for anterior ao lacre (protocolo 2.0, seção 7).

    A fonte regrava os arquivos todo dia: uma captura de 2027 traz, em linha de ano anterior e com data
    de ano anterior, o que aconteceu em 2027. `exigir_desenvolvimento` só confere a data da linha e não
    vê isso. Vale para o uso de laboratório; a captura diária não passa por aqui.
    """
    dia = captura[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dia):
        raise ProvaLacrada(f"o nome precisa começar pela data da captura (AAAA-MM-DD), e veio {captura!r}: sem ela não dá para saber se é anterior ao lacre")
    if dia >= contratos.LACRE_INICIO:
        raise ProvaLacrada(f"a captura {captura} é de {contratos.LACRE_INICIO} em diante: ela traz, em linhas de anos anteriores, o que aconteceu no período lacrado. O laboratório só usa captura anterior (docs/protocolo-2.md, seção 7)")
    return captura


def exigir_desenvolvimento(tabelas: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Devolve as mesmas tabelas, ou recusa se alguma tiver linha de fora do desenvolvimento.

    É a trava de quem carrega as tabelas para regra, variável, modelo ou medida. Só olha a data das
    linhas; a da captura é conferida por `exigir_captura_de_desenvolvimento`.
    """
    fora = [nome for nome, tabela in tabelas.items() if (canonico.lado_de(tabela[contratos.POR_NOME[nome].lado_do_lacre]) != "desenvolvimento").any()]
    if fora:
        raise ProvaLacrada(f"há linha de fora do desenvolvimento ({contratos.LACRE_INICIO} em diante) em: {', '.join(sorted(fora))}")
    return tabelas


def carregar_desenvolvimento(pasta_canonica: Path) -> dict[str, pd.DataFrame]:
    """Tabelas canônicas do período de desenvolvimento (até 31/12/2026). O nome da pasta é o da captura."""
    exigir_captura_de_desenvolvimento(Path(pasta_canonica).resolve().name)
    pasta = Path(pasta_canonica) / "desenvolvimento"
    return exigir_desenvolvimento({t.nome: pd.read_parquet(pasta / f"{t.nome}.parquet") for t in contratos.TABELAS})


def commits_com(raiz: Path, arquivo: str) -> list[str]:
    """Commits que mexeram no arquivo, em tudo que o repositório conhece: ramos, remotos, etiquetas e `reflog`."""
    if _git(raiz, "rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        raise ProvaLacrada("o histórico do Git está incompleto e pode esconder uma abertura anterior: rode `git fetch --unshallow`")
    busca = _git(raiz, "log", "--all", "--reflog", "--full-history", "--format=%H", "--", arquivo)
    if busca.returncode != 0:
        raise ProvaLacrada(f"não consegui ler o histórico do Git: {busca.stderr.strip()}")
    return busca.stdout.split()


def _ler_registro(raiz: Path, caminho: str, so_uma_vez: str) -> str:
    """Texto de um registro que está no Git, sem alteração pendente, e que entrou em um único commit."""
    if _git(raiz, "ls-files", "--error-unmatch", caminho).returncode != 0:
        raise ProvaLacrada(f"{caminho} não está versionado no Git")
    if _git(raiz, "status", "--porcelain", "--", caminho).stdout.strip():
        raise ProvaLacrada(f"{caminho} tem alteração que ainda não foi para um commit")
    # O `git log` de um arquivo esconde o ramo que uma mescla descartou; `--full-history` o mostra. As
    # mesclas em si ficam fora da segunda busca, porque trazer o registro de um ramo não é reescrevê-lo;
    # a que altera o registro ao mesclar aparece na primeira.
    buscas = ((), ("--full-history", "--no-merges"))
    historico = {c for opcoes in buscas for c in _git(raiz, "log", *opcoes, "--format=%H", "--", caminho).stdout.split()}
    if len(historico) != 1:
        raise ProvaLacrada(f"{caminho} foi alterado depois de criado ({len(historico)} commits): {so_uma_vez}")
    return (raiz / caminho).read_text(encoding="utf-8")


def _commit_original(raiz: Path) -> str:
    """O commit congelado que o primeiro registro cita, sem olhar ainda se o método mudou."""
    if not (raiz / REGISTRO_DE_ABERTURA).exists():
        raise ProvaLacrada(f"a prova está lacrada: não existe {REGISTRO_DE_ABERTURA}")
    achado = re.search(r"commit do método congelado:\s*`?([0-9a-f]{40})`?", _ler_registro(raiz, REGISTRO_DE_ABERTURA, "a prova só abre uma vez"))
    if not achado:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} não traz o commit do método congelado")
    commit = achado.group(1)
    if _git(raiz, "merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        raise ProvaLacrada(f"o commit {commit} não está no histórico deste repositório")
    return commit


def _alcances_do_metodo() -> tuple[tuple[str, ...], ...]:
    """Os dois conjuntos de caminhos do Git que, juntos, são o método: tudo menos as exceções, e os documentos."""
    return (".", *(f":(exclude){caminho}" for caminho in FORA_DO_METODO)), DOCUMENTOS_DO_METODO


def _diferenca(raiz: Path, de: str, ate: str, alcances: tuple[tuple[str, ...], ...]) -> list[str]:
    """Arquivos que diferem entre dois commits. `-z` dá o nome certo, e `--no-renames`, os dois lados de um renomeado."""
    achados = (_git(raiz, "diff", "--name-only", "--no-renames", "-z", de, ate, "--", *alcance).stdout.split("\0") for alcance in alcances)
    return sorted({nome for nomes in achados for nome in nomes if nome})


def _json_do_commit(raiz: Path, commit: str, caminho: str) -> dict:
    """O arquivo JSON como está no commit. Recusa se não existir ou não puder ser lido."""
    visto = _git(raiz, "show", f"{commit}:{caminho}")
    if visto.returncode != 0:
        raise ProvaLacrada(f"não existe {caminho} no commit {commit[:10]}")
    try:
        return json.loads(visto.stdout)
    except json.JSONDecodeError as erro:
        raise ProvaLacrada(f"{caminho} está ilegível no commit {commit[:10]}") from erro


def _conferir_tentativas(raiz: Path, congelado: str, corrigido: str) -> None:
    """A correção só existe depois de uma tentativa do método congelado, anotada em commit, e de nenhuma que terminou.

    Serve a tentativa com `falha` e também a que ficou sem desfecho: processo morto não anota nada. As
    feitas já sob o commit corrigido não contam como a que falhou. Qualquer uma com `fim` impede a
    correção, mesmo que outra tenha falhado depois: o resultado já foi visto.
    """
    marca = _json_do_commit(raiz, "HEAD", MARCA_DE_ABERTURA)
    if marca.get("commit_congelado") != congelado:
        raise ProvaLacrada(f"correção recusada: {MARCA_DE_ABERTURA} é de outro commit congelado")
    tentativas = marca.get("tentativas", [])
    if any("fim" in tentativa for tentativa in tentativas):
        raise ProvaLacrada(f"correção recusada: {MARCA_DE_ABERTURA} anota uma tentativa que chegou ao fim, e um resultado não se corrige")
    if all(tentativa.get("metodo") == corrigido for tentativa in tentativas):
        raise ProvaLacrada(f"correção recusada: não há em {MARCA_DE_ABERTURA}, em commit, nenhuma tentativa do método congelado")


def ensaio_do_congelado(raiz: Path, congelado: str) -> dict:
    """O ensaio que está no commit congelado. Recusa se ele não tiver saído do próprio método congelado.

    É com ele que uma correção se compara. Sem ele, ou com um de outro código, nenhuma correção poderia
    ser aceita, e o commit congelado não muda mais: por isso `prova.abrir` o confere antes de abrir.
    """
    ensaio = _json_do_commit(raiz, congelado, RESULTADO_DO_ENSAIO)
    recusa = f"o ensaio do commit congelado {congelado[:10]} não serve ({RESULTADO_DO_ENSAIO})"
    if ensaio.get("modo") != "ensaio":
        raise ProvaLacrada(f"{recusa}: não é de um ensaio")
    if ensaio.get("alteracoes_fora_do_commit") != []:
        raise ProvaLacrada(f"{recusa}: saiu de código com alteração fora do commit")
    faltam = [campo for campo in MEDIDAS_DO_ENSAIO if campo not in ensaio]
    if faltam:
        raise ProvaLacrada(f"{recusa}: não traz {', '.join(faltam)}")
    commit = str(ensaio.get("commit"))
    if not re.fullmatch("[0-9a-f]{40}", commit) or _git(raiz, "merge-base", "--is-ancestor", commit, congelado).returncode != 0:
        raise ProvaLacrada(f"{recusa}: saiu do commit {commit[:10]}, que não está no histórico do congelado")
    mudou = _diferenca(raiz, commit, congelado, _alcances_do_metodo())
    if mudou:
        raise ProvaLacrada(f"{recusa}: saiu do commit {commit[:10]}, de outro método: {', '.join(mudou[:5])}")
    return ensaio


def _conferir_ensaio(raiz: Path, congelado: str, corrigido: str) -> None:
    """O ensaio tem de ter saído do commit corrigido, sem nada pendente, com as mesmas medidas do congelado."""
    novo = _json_do_commit(raiz, "HEAD", RESULTADO_DO_ENSAIO)
    if novo.get("modo") != "ensaio":
        raise ProvaLacrada(f"correção recusada: {RESULTADO_DO_ENSAIO} não é de um ensaio")
    if novo.get("commit") != corrigido:
        raise ProvaLacrada(f"correção recusada: {RESULTADO_DO_ENSAIO} não saiu do commit corrigido {corrigido[:10]}")
    if novo.get("alteracoes_fora_do_commit") != []:
        raise ProvaLacrada(f"correção recusada: {RESULTADO_DO_ENSAIO} saiu de código com alteração fora do commit")
    antigo = ensaio_do_congelado(raiz, congelado)
    diferem = [campo for campo in MEDIDAS_DO_ENSAIO if campo not in novo or novo[campo] != antigo[campo]]
    if diferem:
        raise ProvaLacrada(f"correção recusada: o ensaio do commit corrigido não repete o do congelado; difere em: {', '.join(diferem)}")


def _relatorio_do_revisor(raiz: Path, texto: str) -> str:
    """O caminho do relatório que o segundo registro cita, conferido: em `docs/revisoes/` e em commit, sem alteração."""
    achado = re.search(r"relatório do revisor:[ \t]*`?([^\s`]+)`?", texto)
    if not achado:
        raise ProvaLacrada(f"{REGISTRO_DA_CORRECAO} não traz o relatório do revisor")
    caminho = achado.group(1)
    if not caminho.startswith(PASTA_DAS_REVISOES) or ".." in PurePosixPath(caminho).parts:
        raise ProvaLacrada(f"o relatório do revisor tem de estar em {PASTA_DAS_REVISOES}, e {REGISTRO_DA_CORRECAO} cita {caminho}")
    if _git(raiz, "cat-file", "-t", f"HEAD:{caminho}").stdout.strip() != "blob":
        raise ProvaLacrada(f"o relatório do revisor, {caminho}, não está versionado no commit atual")
    if _git(raiz, "status", "--porcelain", "--", f":(literal){caminho}").stdout.strip():
        raise ProvaLacrada(f"o relatório do revisor, {caminho}, tem alteração que ainda não foi para um commit")
    return caminho


def correcao(raiz: Path = Path(".")) -> dict | None:
    """Confere o registro da correção e diz o que foi corrigido. Sem esse registro, devolve `None`.

    É o caso B da seção 8.1 do protocolo: um defeito de código impediu o programa de terminar depois de
    aberta a prova. Exige, nesta ordem: o registro está no Git e entrou em um único commit; cita o commit
    congelado do primeiro registro e um commit corrigido, que descende dele e está no histórico atual; cita
    o relatório do revisor, que está no Git; a correção muda algum arquivo do método e nada de
    `INTOCADO_PELA_CORRECAO`; não há resultado da prova; houve tentativa com o método congelado e nenhuma
    chegou ao fim; o ensaio do commit corrigido repete o do congelado.

    Não julga se a correção é mínima, se muda o método nem o que diz o relatório: isso cabe ao revisor.
    """
    raiz = Path(raiz)
    registro = raiz / REGISTRO_DA_CORRECAO
    if not registro.exists():
        return None
    congelado = _commit_original(raiz)
    texto = _ler_registro(raiz, REGISTRO_DA_CORRECAO, "só é aceita uma correção")
    original = re.search(r"corrige o commit do método congelado:\s*`?([0-9a-f]{40})`?", texto)
    if not original:
        raise ProvaLacrada(f"{REGISTRO_DA_CORRECAO} não diz qual commit do método congelado corrige")
    if original.group(1) != congelado:
        raise ProvaLacrada(f"{REGISTRO_DA_CORRECAO} corrige o commit {original.group(1)[:10]}, e o congelado em {REGISTRO_DE_ABERTURA} é {congelado[:10]}")
    novo = re.search(r"commit do método corrigido:\s*`?([0-9a-f]{40})`?", texto)
    if not novo:
        raise ProvaLacrada(f"{REGISTRO_DA_CORRECAO} não traz o commit do método corrigido")
    corrigido = novo.group(1)
    if _git(raiz, "merge-base", "--is-ancestor", corrigido, "HEAD").returncode != 0:
        raise ProvaLacrada(f"o commit corrigido {corrigido} não está no histórico deste repositório")
    if _git(raiz, "merge-base", "--is-ancestor", congelado, corrigido).returncode != 0:
        raise ProvaLacrada(f"o commit corrigido {corrigido[:10]} não descende do congelado {congelado[:10]}")
    relatorio = _relatorio_do_revisor(raiz, texto)
    do_metodo = _diferenca(raiz, congelado, corrigido, _alcances_do_metodo())
    intocado = _diferenca(raiz, congelado, corrigido, (INTOCADO_PELA_CORRECAO,))
    if "lab/lacre.py" in intocado:
        raise ProvaLacrada("correção recusada: ela muda lab/lacre.py, que é quem confere a correção")
    if intocado:
        raise ProvaLacrada(f"correção recusada: o protocolo e os registros dos ciclos não podem mudar: {', '.join(intocado[:5])}")
    if not do_metodo:
        raise ProvaLacrada(f"correção recusada: nada do método mudou entre {congelado[:10]} e {corrigido[:10]}")
    if (raiz / RESULTADO_DA_PROVA).exists() or commits_com(raiz, RESULTADO_DA_PROVA):
        raise ProvaLacrada(f"correção recusada: {RESULTADO_DA_PROVA} existe, no disco ou no histórico do Git, e um resultado não se corrige")
    _conferir_tentativas(raiz, congelado, corrigido)
    _conferir_ensaio(raiz, congelado, corrigido)
    return {
        "registro": REGISTRO_DA_CORRECAO,
        "sha256_do_registro": hashlib.sha256(registro.read_bytes()).hexdigest(),
        "commit_corrigido": corrigido,
        "arquivos_corrigidos": do_metodo,
        "relatorio_do_revisor": relatorio,
        "sha256_do_relatorio_do_revisor": hashlib.sha256((raiz / relatorio).read_bytes()).hexdigest(),
    }


def commit_congelado(raiz: Path = Path(".")) -> str:
    """Confere o registro de abertura e devolve o commit do método congelado.

    Exige, nesta ordem: o registro existe; está versionado e sem alteração
    pendente; entrou no repositório em um único commit (reescrever o registro
    para reabrir a prova é recusado); cita um commit que é ancestral do atual;
    nada do método mudou entre esse commit e o atual; não há arquivo por
    commitar nem arquivo ignorado dentro de `lab/`.

    "Método" é tudo que está versionado, menos o que a própria abertura e o
    relatório produzem (lista em `FORA_DO_METODO`). O protocolo e os registros
    dos ciclos ficam em `docs/`, mas são método (`DOCUMENTOS_DO_METODO`).

    Com uma correção válida (`correcao`), o método é o do commit corrigido, e é
    entre ele e o atual que nada pode ter mudado. O commit devolvido continua
    sendo o congelado original.
    """
    raiz = Path(raiz)
    commit = _commit_original(raiz)
    corrigida = correcao(raiz)
    vigente, qual = (corrigida["commit_corrigido"], "corrigido") if corrigida else (commit, "congelado")
    alcances = _alcances_do_metodo()
    mudou = [nome for alcance in alcances for nome in _git(raiz, "diff", "--name-only", vigente, "HEAD", "--", *alcance).stdout.split()]
    if mudou:
        raise ProvaLacrada(f"o método mudou depois do commit {qual} {vigente[:10]}: {', '.join(mudou[:5])}")
    # `--untracked-files=all` vale mesmo que a configuração do Git mande esconder arquivo novo
    if any(_git(raiz, "status", "--porcelain", "--untracked-files=all", "--", *alcance).stdout.strip() for alcance in alcances):
        raise ProvaLacrada("há alteração no método que não foi para um commit")
    marcados = [linha[2:] for linha in _git(raiz, "ls-files", "-v").stdout.splitlines() if not linha.startswith("H ")]
    if marcados:
        raise ProvaLacrada(f"há arquivo marcado para o Git não olhar (assume-unchanged ou skip-worktree): {marcados[0]}")
    escondido = [linha for linha in _git(raiz, "status", "--porcelain", "--ignored", "--", CODIGO_DO_METODO).stdout.splitlines() if linha.startswith("!!") and "__pycache__" not in linha]
    if escondido:
        raise ProvaLacrada(f"há arquivo ignorado pelo Git dentro de {CODIGO_DO_METODO}/: {escondido[0][3:]}")
    return commit


def conferir_marca(raiz: Path = Path(".")) -> None:
    """Exige a marca de abertura no commit atual, com o mesmo commit congelado e a mesma correção, se houver.

    Era a última conferência antes da leitura da primeira prova: ninguém lê o
    período lacrado sem que isso fique no Git. Hoje nenhum caminho a chama; a
    abertura da segunda prova vai precisar dela.
    """
    commit = commit_congelado(raiz)
    marca = _git(Path(raiz), "show", f"HEAD:{MARCA_DE_ABERTURA}")
    anotada = json.loads(marca.stdout) if marca.returncode == 0 else {}
    if anotada.get("commit_congelado") != commit:
        raise ProvaLacrada(f"a abertura não está anotada em commit ({MARCA_DE_ABERTURA}): a prova se abre por `make prova`")
    if anotada.get("correcao") != correcao(raiz):
        raise ProvaLacrada(f"a correção não está anotada em commit ({MARCA_DE_ABERTURA}): a prova se abre por `make prova`")


def abrir_prova(pasta_bruta: Path, raiz: Path = Path(".")) -> dict[str, pd.DataFrame]:
    """Recusa sempre, sem ler nada: a segunda prova ainda não tem programa de abertura."""
    raise ProvaLacrada("a segunda prova (2027) está lacrada e ainda não tem programa de abertura: ele será construído e revisto antes de julho de 2027 (docs/protocolo-2.md, seção 6)")


def _sem_repetir(tabelas: dict[str, pd.DataFrame], anteriores: tuple[dict[str, pd.DataFrame], ...]) -> dict[str, pd.DataFrame]:
    """Tira as linhas cuja chave já está em um lado anterior.

    Cada lado vem de uma construção com arquivos diferentes, e a data pública de
    uma mesma assinatura ou proposição pode cair em lados diferentes. Fica a do
    lado mais antigo, que não muda com o dado novo.
    """
    saida = {}
    for nome, tabela in tabelas.items():
        chave = list(contratos.POR_NOME[nome].chave)
        if len(tabela):
            ja = pd.concat([lado[nome][chave] for lado in anteriores], ignore_index=True)
            repetida = tabela[chave].merge(ja.drop_duplicates(), on=chave, how="left", indicator=True)["_merge"] == "both"
            tabela = tabela[~repetida.to_numpy()].reset_index(drop=True)
        saida[nome] = tabela
    return saida


def tabelas_para_auditoria_estrutural(pasta_bruta: Path) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Monta, em memória, (desenvolvimento, prova, posterior). Uso exclusivo de `python -m lab base` e da captura.

    O desenvolvimento (até 2026) é sempre o da construção padrão, que não abre
    nenhum arquivo do período lacrado nem da legislatura 58: é essa a base que
    regras e modelos usam, e é a que vai para o disco e para o livro de capturas.
    A prova (2027) é montada sem ler nada de 2028 em diante: dado novo não a
    altera. O lado posterior (2028 em diante) vem da construção completa. O que já
    está em um lado anterior não se repete no seguinte.
    """
    pasta = Path(pasta_bruta)
    fontes.conferir_captura(pasta.name)
    desenvolvimento = canonico.construir(pasta)
    _, prova, posterior = canonico.separar(canonico.construir(pasta, incluir_prova=True, incluir_posterior=True))
    if contratos.lado(f"{fontes.ANO_FINAL}-01-01") == "posterior":  # a construção completa leu arquivo posterior
        _, prova, _ = canonico.separar(canonico.construir(pasta, incluir_prova=True))
    prova = _sem_repetir(prova, (desenvolvimento,))
    return desenvolvimento, prova, _sem_repetir(posterior, (desenvolvimento, prova))
