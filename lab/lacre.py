"""Lacre da prova: o período 2025-2026 fica em pasta separada.

Código de variável, de regra simples e de modelo só carrega o lado de
desenvolvimento. A prova só é carregada depois de existir, versionado, o
registro de abertura com o commit do método congelado (regra 3 do experimento).

A única leitura da prova antes disso é a auditoria estrutural da base
(contagens, chaves, reconciliação, cobertura), feita por `lab.qualidade`.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pandas as pd

from . import contratos

REGISTRO_DE_ABERTURA = Path("docs/abertura-da-prova.md")


class ProvaLacrada(Exception):
    """Tentativa de ler a prova sem o registro de abertura."""


def _ler(pasta: Path) -> dict[str, pd.DataFrame]:
    return {t.nome: pd.read_parquet(pasta / f"{t.nome}.parquet") for t in contratos.TABELAS}


def carregar_desenvolvimento(pasta_canonica: Path) -> dict[str, pd.DataFrame]:
    """Tabelas canônicas do período de desenvolvimento (até 31/12/2024)."""
    return _ler(Path(pasta_canonica) / "desenvolvimento")


def commit_congelado(registro: Path = REGISTRO_DE_ABERTURA) -> str:
    """Lê do registro de abertura o commit do método congelado e confere que ele existe no histórico."""
    if not registro.exists():
        raise ProvaLacrada(f"a prova está lacrada: não existe {registro}")
    achado = re.search(r"commit do método congelado:\s*`?([0-9a-f]{40})`?", registro.read_text(encoding="utf-8"))
    if not achado:
        raise ProvaLacrada(f"{registro} não traz o commit do método congelado")
    commit = achado.group(1)
    confere = subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], capture_output=True)
    if confere.returncode != 0:
        raise ProvaLacrada(f"o commit {commit} não está no histórico deste repositório")
    return commit


def carregar_prova(pasta_canonica: Path, registro: Path = REGISTRO_DE_ABERTURA) -> dict[str, pd.DataFrame]:
    """Tabelas canônicas da prova. Exige o registro de abertura."""
    commit_congelado(registro)
    return _ler(Path(pasta_canonica) / "prova")


def _prova_para_auditoria_estrutural(pasta_canonica: Path) -> dict[str, pd.DataFrame]:
    """Uso exclusivo de `lab.qualidade.estrutural`. Um teste confere que ninguém mais chama."""
    return _ler(Path(pasta_canonica) / "prova")
