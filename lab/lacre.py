"""Lacre da prova: o período 2025-2026 só é montado em dois momentos.

1. Na auditoria estrutural da base (contagens, chaves, reconciliação,
   cobertura), feita em memória por `python -m lab base`. As tabelas da prova
   não são gravadas em disco.
2. Na abertura da prova, uma única vez, depois de existir no Git o registro
   de abertura com o commit do método congelado (regra 3 do experimento).

O lacre é disciplina com alarme, não cofre: os arquivos brutos de 2025-2026
estão no disco e quem escrever código para lê-los consegue. O que o projeto
garante é que nenhum caminho normal chega lá: `canonico.construir` não lê o
período lacrado por padrão, e um teste acusa qualquer módulo fora da
construção da base que tente.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pandas as pd

from . import canonico, contratos, fontes

REGISTRO_DE_ABERTURA = "docs/abertura-da-prova.md"
MARCA_DE_ABERTURA = "relatorios/prova-aberta.json"  # escrita e posta em commit por `lab/prova.py`, antes da leitura
CODIGO_DO_METODO = "lab"
# O que pode mudar entre o congelamento e a abertura sem ser mudança de método.
FORA_DO_METODO = (REGISTRO_DE_ABERTURA, "docs", "relatorios", "registro", "manifestos", "README.md")
# Documentos que dizem o que é medido e como: mudar um deles depois do congelamento é mudar o método.
DOCUMENTOS_DO_METODO = ("docs/protocolo.md", "docs/ciclos")

# Módulos que constroem a base e por isso podem ler arquivo bruto. Todo o
# resto (regras, modelos, avaliação) só recebe tabelas de desenvolvimento.
MODULOS_DA_BASE = ("canonico.py", "coleta.py", "lacre.py", "__main__.py", "fontes.py", "legislativo.py", "objetos.py", "registro.py", "incremental.py", "segunda_fonte.py", "exploracao.py", "prova.py")


class ProvaLacrada(Exception):
    """Tentativa de ler a prova sem um registro de abertura válido."""


def _git(raiz: Path, *argumentos: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *argumentos], cwd=raiz, capture_output=True, text=True)


def carregar_desenvolvimento(pasta_canonica: Path) -> dict[str, pd.DataFrame]:
    """Tabelas canônicas do período de desenvolvimento (até 31/12/2024)."""
    pasta = Path(pasta_canonica) / "desenvolvimento"
    return {t.nome: pd.read_parquet(pasta / f"{t.nome}.parquet") for t in contratos.TABELAS}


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
    """
    raiz = Path(raiz)
    registro = raiz / REGISTRO_DE_ABERTURA
    if not registro.exists():
        raise ProvaLacrada(f"a prova está lacrada: não existe {REGISTRO_DE_ABERTURA}")
    if _git(raiz, "ls-files", "--error-unmatch", REGISTRO_DE_ABERTURA).returncode != 0:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} não está versionado no Git")
    if _git(raiz, "status", "--porcelain", "--", REGISTRO_DE_ABERTURA).stdout.strip():
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} tem alteração que ainda não foi para um commit")
    # O `git log` de um arquivo esconde o ramo que uma mescla descartou; `--full-history` o mostra. As
    # mesclas em si ficam fora da segunda busca, porque trazer o registro de um ramo não é reescrevê-lo;
    # a que altera o registro ao mesclar aparece na primeira.
    buscas = ((), ("--full-history", "--no-merges"))
    historico = {c for opcoes in buscas for c in _git(raiz, "log", *opcoes, "--format=%H", "--", REGISTRO_DE_ABERTURA).stdout.split()}
    if len(historico) != 1:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} foi alterado depois de criado ({len(historico)} commits): a prova só abre uma vez")
    achado = re.search(r"commit do método congelado:\s*`?([0-9a-f]{40})`?", registro.read_text(encoding="utf-8"))
    if not achado:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} não traz o commit do método congelado")
    commit = achado.group(1)
    if _git(raiz, "merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        raise ProvaLacrada(f"o commit {commit} não está no histórico deste repositório")
    excecoes = [f":(exclude){caminho}" for caminho in FORA_DO_METODO]
    alcances = ((".", *excecoes), DOCUMENTOS_DO_METODO)
    mudou = [nome for alcance in alcances for nome in _git(raiz, "diff", "--name-only", commit, "HEAD", "--", *alcance).stdout.split()]
    if mudou:
        raise ProvaLacrada(f"o método mudou depois do commit congelado {commit[:10]}: {', '.join(mudou[:5])}")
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


def abrir_prova(pasta_bruta: Path, raiz: Path = Path(".")) -> dict[str, pd.DataFrame]:
    """Abre a prova: devolve as tabelas com todos os anos, 2019 a 2026.

    Vêm os dois lados juntos porque as variáveis de 2025-2026 dependem do
    histórico anterior. Exige o registro de abertura válido e
    `fontes.definir_captura` com a captura da pasta (`canonico.construir`
    confere). Nada de 2027 em diante nem da legislatura 58 é lido: a prova é a
    mesma em qualquer captura, salvo correção da própria fonte.

    Exige também que a marca de abertura já esteja no commit atual, com o mesmo
    commit congelado: ninguém lê o período lacrado sem que isso fique no Git.
    """
    commit = commit_congelado(raiz)
    marca = _git(Path(raiz), "show", f"HEAD:{MARCA_DE_ABERTURA}")
    if marca.returncode != 0 or json.loads(marca.stdout)["commit_congelado"] != commit:
        raise ProvaLacrada(f"a abertura não está anotada em commit ({MARCA_DE_ABERTURA}): a prova se abre por `make prova`")
    return canonico.construir(Path(pasta_bruta), incluir_prova=True)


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

    O desenvolvimento é sempre o da construção padrão, que não abre nenhum
    arquivo do período lacrado: é essa a base que regras e modelos usam, e é a
    que vai para o disco e para o livro de capturas. Pelo mesmo motivo a prova
    é a que `abrir_prova` monta, sem ler nada de 2027 em diante nem da
    legislatura nova: dado novo não a altera. O lado posterior vem da construção completa, porque quase
    toda votação de 2027 é sobre proposição de 2025 ou 2026.
    """
    pasta = Path(pasta_bruta)
    fontes.conferir_captura(pasta.name)
    desenvolvimento = canonico.construir(pasta)
    _, prova, posterior = canonico.separar(canonico.construir(pasta, incluir_prova=True, incluir_posterior=True))
    if contratos.lado(f"{fontes.ANO_FINAL}-01-01") == "posterior":  # a construção completa leu arquivo posterior
        _, prova, _ = canonico.separar(canonico.construir(pasta, incluir_prova=True))
    return desenvolvimento, prova, _sem_repetir(posterior, (desenvolvimento, prova))
