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

import re
import subprocess
from pathlib import Path

import pandas as pd

from . import canonico, contratos

REGISTRO_DE_ABERTURA = "docs/abertura-da-prova.md"
CODIGO_DO_METODO = "lab"
# O que pode mudar entre o congelamento e a abertura sem ser mudança de método.
FORA_DO_METODO = (REGISTRO_DE_ABERTURA, "docs", "relatorios", "registro", "manifestos", "README.md")

# Módulos que constroem a base e por isso podem ler arquivo bruto. Todo o
# resto (regras, modelos, avaliação) só recebe tabelas de desenvolvimento.
MODULOS_DA_BASE = ("canonico.py", "coleta.py", "lacre.py", "__main__.py", "fontes.py", "legislativo.py", "objetos.py", "registro.py", "incremental.py", "segunda_fonte.py")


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
    relatório produzem (lista em `FORA_DO_METODO`).
    """
    raiz = Path(raiz)
    registro = raiz / REGISTRO_DE_ABERTURA
    if not registro.exists():
        raise ProvaLacrada(f"a prova está lacrada: não existe {REGISTRO_DE_ABERTURA}")
    if _git(raiz, "ls-files", "--error-unmatch", REGISTRO_DE_ABERTURA).returncode != 0:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} não está versionado no Git")
    if _git(raiz, "status", "--porcelain", "--", REGISTRO_DE_ABERTURA).stdout.strip():
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} tem alteração que ainda não foi para um commit")
    historico = _git(raiz, "log", "--format=%H", "--", REGISTRO_DE_ABERTURA).stdout.split()
    if len(historico) != 1:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} foi alterado depois de criado ({len(historico)} commits): a prova só abre uma vez")
    achado = re.search(r"commit do método congelado:\s*`?([0-9a-f]{40})`?", registro.read_text(encoding="utf-8"))
    if not achado:
        raise ProvaLacrada(f"{REGISTRO_DE_ABERTURA} não traz o commit do método congelado")
    commit = achado.group(1)
    if _git(raiz, "merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        raise ProvaLacrada(f"o commit {commit} não está no histórico deste repositório")
    excecoes = [f":(exclude){caminho}" for caminho in FORA_DO_METODO]
    mudou = _git(raiz, "diff", "--name-only", commit, "HEAD", "--", ".", *excecoes).stdout.split()
    if mudou:
        raise ProvaLacrada(f"o método mudou depois do commit congelado {commit[:10]}: {', '.join(mudou[:5])}")
    pendente = _git(raiz, "status", "--porcelain", "--", ".", *excecoes).stdout.strip()
    if pendente:
        raise ProvaLacrada("há alteração no método que não foi para um commit")
    escondido = [linha for linha in _git(raiz, "status", "--porcelain", "--ignored", "--", CODIGO_DO_METODO).stdout.splitlines() if linha.startswith("!!") and "__pycache__" not in linha]
    if escondido:
        raise ProvaLacrada(f"há arquivo ignorado pelo Git dentro de {CODIGO_DO_METODO}/: {escondido[0][3:]}")
    return commit


def abrir_prova(pasta_bruta: Path, raiz: Path = Path(".")) -> dict[str, pd.DataFrame]:
    """Abre a prova: devolve as tabelas com todos os anos, 2019 a 2026.

    Vêm os dois lados juntos porque as variáveis de 2025-2026 dependem do
    histórico anterior. Exige o registro de abertura válido.
    """
    commit_congelado(raiz)
    return canonico.construir(Path(pasta_bruta), incluir_prova=True)


def tabelas_para_auditoria_estrutural(pasta_bruta: Path) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    """Monta, em memória, (desenvolvimento, prova). Uso exclusivo de `python -m lab base` e da captura.

    O desenvolvimento é sempre o da construção padrão, que não abre nenhum
    arquivo do período lacrado: é essa a base que regras e modelos usam, e é a
    que vai para o disco e para o livro de capturas. A construção completa só
    fornece o lado da prova.
    """
    desenvolvimento = canonico.construir(Path(pasta_bruta))
    _, prova = canonico.separar(canonico.construir(Path(pasta_bruta), incluir_prova=True))
    return desenvolvimento, prova
