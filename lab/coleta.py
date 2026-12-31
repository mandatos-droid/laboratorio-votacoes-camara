"""Coleta: baixa os arquivos públicos, guarda o original e escreve o manifesto.

Regras:
- o arquivo bruto é gravado uma vez e nunca é alterado;
- cada captura tem um manifesto com URL, hora da captura, tamanho e SHA-256;
- o manifesto é versionado no Git; os dados não.

A Câmara regenera todos os arquivos anuais diariamente, inclusive os de anos
antigos. Por isso os números publicados ficam presos a uma captura: quem
reproduz em outra data compara os hashes com o manifesto e fica sabendo
exatamente quais arquivos mudaram na fonte.
"""
from __future__ import annotations

import hashlib
import json
import os
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from . import fontes

AGENTE = "laboratorio-votacoes-camara (pesquisa; dados abertos)"
TENTATIVAS = 6


class ArquivoAusente(RuntimeError):
    """A fonte respondeu que o arquivo não existe (404)."""


def agora_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _gravado_em(caminho: Path) -> str:
    """Hora em que o arquivo bruto foi gravado. Como ele nunca é alterado, é a hora da captura."""
    return datetime.fromtimestamp(caminho.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_do_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def _abrir(url: str, aceitar: str | None = None):
    cabecalhos = {"User-Agent": AGENTE}
    if aceitar:
        cabecalhos["Accept"] = aceitar
    pedido = urllib.request.Request(url, headers=cabecalhos)
    return urllib.request.urlopen(pedido, timeout=120, context=ssl.create_default_context())


def baixar(url: str, destino: Path, aceitar: str | None = None) -> dict:
    """Baixa `url` para `destino` (gravação atômica) e devolve os metadados."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    ultimo_erro: Exception | None = None
    for tentativa in range(TENTATIVAS):
        parcial = destino.with_suffix(destino.suffix + ".parcial")
        try:
            with _abrir(url, aceitar) as resposta, open(parcial, "wb") as f:
                esperado = resposta.headers.get("Content-Length")
                h = hashlib.sha256()
                tamanho = 0
                for bloco in iter(lambda: resposta.read(1 << 20), b""):
                    f.write(bloco)
                    h.update(bloco)
                    tamanho += len(bloco)
                if esperado is not None and int(esperado) != tamanho:
                    raise IOError(f"download truncado: {tamanho} de {esperado} bytes")
                meta = {
                    "url": url,
                    "capturado_em": agora_utc(),
                    "bytes": tamanho,
                    "sha256": h.hexdigest(),
                    "ultima_modificacao_na_fonte": resposta.headers.get("Last-Modified"),
                }
            os.replace(parcial, destino)
            os.chmod(destino, 0o444)
            return meta
        except (urllib.error.URLError, OSError, ssl.SSLError) as erro:
            ultimo_erro = erro
            if isinstance(erro, urllib.error.HTTPError) and erro.code == 404:
                raise ArquivoAusente(f"falha ao baixar {url}: {erro}") from erro
            time.sleep(min(2 ** tentativa, 30))
    raise RuntimeError(f"falha ao baixar {url}: {ultimo_erro}")


def coletar_arquivos(pasta: Path, paralelos: int = 4, itens: list[tuple[str, str]] | None = None) -> dict[str, dict]:
    """Baixa todos os CSV do catálogo. Arquivo já presente não é baixado de novo.

    Arquivo do ano ou da legislatura que acaba de começar pode ainda não existir
    na fonte: fica fora do resultado. A falta de qualquer outro é erro.
    """
    itens = fontes.lista_de_arquivos() if itens is None else itens
    pasta.mkdir(parents=True, exist_ok=True)

    def um(item: tuple[str, str]) -> tuple[str, dict | None]:
        nome, url = item
        destino = pasta / nome
        if destino.exists():
            return nome, {"url": url, "capturado_em": _gravado_em(destino), "bytes": destino.stat().st_size, "sha256": sha256_do_arquivo(destino)}
        try:
            return nome, baixar(url, destino)
        except ArquivoAusente:
            if not fontes.pode_faltar(nome):
                raise
            return nome, None

    with ThreadPoolExecutor(paralelos) as fila:
        return {nome: meta for nome, meta in fila.map(um, itens) if meta is not None}


def ausentes(itens: list[tuple[str, str]], arquivos: dict[str, dict]) -> dict[str, dict]:
    """O que o catálogo pediu e a fonte ainda não tinha, para o manifesto."""
    return {nome: {"url": url, "verificado_em": agora_utc()} for nome, url in itens if nome not in arquivos}


def coletar_historicos(ids: list[int], destino: Path, paralelos: int = 4) -> dict:
    """Baixa o histórico de exercício e partido de cada deputado (API).

    Grava um único arquivo JSONL, uma linha por deputado, em ordem de id, para
    que a captura tenha um hash só.
    """
    if destino.exists():
        return {"url": fontes.url_historico("{id}"), "capturado_em": _gravado_em(destino), "bytes": destino.stat().st_size, "sha256": sha256_do_arquivo(destino), "deputados": sum(1 for _ in open(destino, "rb"))}
    temporaria = destino.parent / "historico-por-deputado"
    temporaria.mkdir(parents=True, exist_ok=True)

    def um(id_deputado: int) -> None:
        alvo = temporaria / f"{id_deputado}.json"
        if not alvo.exists():
            baixar(fontes.url_historico(id_deputado), alvo, aceitar="application/json")

    with ThreadPoolExecutor(paralelos) as fila:
        list(fila.map(um, ids))

    inicio = agora_utc()
    parcial = destino.with_suffix(".parcial")
    with open(parcial, "w", encoding="utf-8") as saida:
        for id_deputado in sorted(ids):
            dados = json.loads((temporaria / f"{id_deputado}.json").read_text(encoding="utf-8"))["dados"]
            saida.write(json.dumps({"id": id_deputado, "historico": dados}, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(parcial, destino)
    os.chmod(destino, 0o444)
    return {
        "url": fontes.url_historico("{id}"),
        "capturado_em": inicio,
        "bytes": destino.stat().st_size,
        "sha256": sha256_do_arquivo(destino),
        "deputados": len(ids),
    }


def gravar_manifesto(caminho: Path, captura: str, arquivos: dict[str, dict], ausentes_na_fonte: dict[str, dict] | None = None) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conteudo = {"captura": captura, "fonte": "Dados Abertos da Câmara dos Deputados", "arquivos": dict(sorted(arquivos.items()))}
    if ausentes_na_fonte:
        conteudo["ausentes_na_fonte"] = ausentes_na_fonte
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def comparar_com_manifesto(manifesto: Path, pasta: Path) -> list[str]:
    """Lista os arquivos cujo hash local difere do manifesto versionado."""
    registrado = json.loads(manifesto.read_text(encoding="utf-8"))["arquivos"]
    diferentes = []
    for nome, meta in registrado.items():
        local = pasta / nome
        if not local.exists() or sha256_do_arquivo(local) != meta["sha256"]:
            diferentes.append(nome)
    return diferentes
