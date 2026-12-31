"""Coleta incremental: decide o que uma captura nova baixa e o que reaproveita.

Regras, por arquivo, na ordem em que são testadas:

1. frio: sem o arquivo da captura anterior nesta máquina (ou com o hash
   diferente do manifesto), baixa;
2. varredura completa: a cada 7 capturas, contando a completa, baixa tudo;
3. arquivo único, ou dos dois anos mais recentes: baixa sempre;
4. arquivo de ano mais antigo: pergunta o tamanho à fonte (HEAD) e só baixa se
   ele mudou ou se a fonte não respondeu.

O histórico (API) segue a mesma ideia por deputado: quem é da legislatura
corrente ou posterior é sempre baixado; os demais, só a frio ou na varredura.
Nos primeiros 60 dias de uma legislatura, quem é só da anterior também é: é
quando saem o fim do mandato e a posse, e o cadastro pode demorar a mudar.

Tamanho igual não prova conteúdo igual. Uma troca que preserve o tamanho só é
vista na varredura seguinte; até lá o sistema trabalha com a versão antiga e o
`visto_de` da nova fica mais tarde, nunca mais cedo.

`capturar` faz a captura inteira: coleta, manifesto e registro bitemporal. Não
mexe em `dados/canonico/`, em `relatorios/` nem em `docs/`: os números
publicados continuam presos à captura deles.

Arquivo do ano ou da legislatura que acaba de começar pode ainda não existir na
fonte (404 em janeiro). Isso não derruba a captura: a ausência fica escrita no
manifesto, em `ausentes_na_fonte`, e a captura seguinte tenta de novo. Arquivo
que já tinha sido baixado e some continua sendo erro.

Na segunda fonte (páginas do portal), sessão que continua sem a votação que os
arquivos registram vira linha de erro e aviso, e a captura segue: um caso
permanente não pode parar o livro. Acima de
`segunda_fonte.LIMITE_DE_SESSOES_SEM_VOTACAO` sessões assim, a captura falha.

O manifesto diz, por arquivo, se ele foi baixado ou reaproveitado e de qual
captura. `capturado_em` de um arquivo reaproveitado continua sendo o do
download original.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import ssl
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import canonico, coleta, fontes, lacre, registro

CAPTURAS_POR_VARREDURA = 7
HISTORICO = "deputados-historico.jsonl"
POR_DEPUTADO = "historico-por-deputado"
TRANSICAO_DE_LEGISLATURA = timedelta(days=60)
BAIXAR, REAPROVEITAR = "baixar", "reaproveitar"


@dataclass(frozen=True)
class Passo:
    arquivo: str
    url: str
    acao: str
    motivo: str


@dataclass(frozen=True)
class Plano:
    captura: str
    anterior: str | None  # captura de onde vem o que for reaproveitado
    varredura: bool
    passos: tuple[Passo, ...]
    avisos: tuple[str, ...]


# --------------------------------------------------------------------------
# Fonte
# --------------------------------------------------------------------------


def tamanho_na_fonte(url: str) -> int | None:
    """`Content-Length` por HEAD. `None` se a fonte não responder; -1 se o arquivo não existir (404)."""
    for tentativa in range(coleta.TENTATIVAS):
        try:
            pedido = urllib.request.Request(url, method="HEAD", headers={"User-Agent": coleta.AGENTE})
            with urllib.request.urlopen(pedido, timeout=60, context=ssl.create_default_context()) as resposta:
                tamanho = resposta.headers.get("Content-Length")
                return int(tamanho) if tamanho is not None else None
        except urllib.error.HTTPError as erro:
            if erro.code == 404:
                return -1
        except OSError:
            pass
        time.sleep(min(2**tentativa, 30))
    return None


def _ano_do_arquivo(nome: str) -> int | None:
    achado = re.search(r"-(\d{4})\.csv$", nome)
    return int(achado.group(1)) if achado else None


# --------------------------------------------------------------------------
# Manifestos
# --------------------------------------------------------------------------


def ler_manifestos(pasta: Path) -> list[dict]:
    return [json.loads(c.read_text(encoding="utf-8")) for c in sorted(Path(pasta).glob("captura-*.json"), key=lambda c: c.stem)]


def _foi_completa(manifesto: dict) -> bool:
    """Tudo veio da fonte. Manifesto anterior a este módulo não tem `origem`: era sempre completo."""
    return all(m.get("origem", "baixado") == "baixado" for m in manifesto["arquivos"].values())


def varredura_vencida(manifestos: list[dict]) -> bool:
    """Verdadeiro se nenhuma das últimas 6 capturas baixou tudo."""
    return not any(_foi_completa(m) for m in manifestos[-(CAPTURAS_POR_VARREDURA - 1):])


def comparar_manifestos(anterior: dict, novo: dict) -> dict:
    """O que mudou na fonte entre duas capturas, só entre os arquivos baixados na nova.

    `mudou_com_mesmo_tamanho` mede quanto a regra do tamanho deixa passar.
    """
    a, n = anterior["arquivos"], novo["arquivos"]
    baixados = [nome for nome in n if nome in a and n[nome].get("origem", "baixado") == "baixado"]
    mudou = [nome for nome in baixados if n[nome]["sha256"] != a[nome]["sha256"]]
    return {
        "comparados": len(baixados),
        "mudou": sorted(mudou),
        "mudou_com_mesmo_tamanho": sorted(nome for nome in mudou if n[nome]["bytes"] == a[nome]["bytes"]),
        "novos": sorted(set(n) - set(a)),
        "sumiram": sorted(set(a) - set(n)),
    }


# --------------------------------------------------------------------------
# Plano
# --------------------------------------------------------------------------


def planejar(
    captura: str,
    manifestos: list[dict],
    pasta_bruta: Path,
    tamanho: Callable[[str], int | None] = tamanho_na_fonte,
    catalogo: list[tuple[str, str]] | None = None,
    paralelos: int = 4,
) -> Plano:
    """Decide, arquivo a arquivo. `pasta_bruta` é a que contém uma pasta por captura."""
    manifestos = [m for m in manifestos if m["captura"] < captura]
    catalogo = list(fontes.lista_de_arquivos() if catalogo is None else catalogo)
    ano = int(captura[:4])
    avisos = []

    # O catálogo termina em ANO_FINAL. Na virada do ano, o que falta é procurado
    # na fonte: um dia sem captura não se recupera.
    if ano > fontes.ANO_FINAL:
        avisos.append(f"o catálogo termina em {fontes.ANO_FINAL}; as tabelas não leem {ano} até `fontes.ANO_FINAL` ser atualizado")
        conhecidos = {nome for nome, _ in catalogo}
        for conjunto in fontes.ANUAIS:
            for extra in range(fontes.ANO_FINAL + 1, ano + 1):
                nome, url = f"{conjunto}-{extra}.csv", fontes.url_anual(conjunto, extra)
                if nome in conhecidos:
                    continue
                if (tamanho(url) or 0) > 0:
                    catalogo.append((nome, url))
                else:
                    avisos.append(f"{nome} ainda não existe na fonte ou não respondeu")

    anterior = manifestos[-1] if manifestos else None
    registrados = anterior["arquivos"] if anterior else {}
    pasta_anterior = Path(pasta_bruta) / anterior["captura"] if anterior else None
    varredura = anterior is None or varredura_vencida(manifestos)

    def decidir(item: tuple[str, str]) -> Passo:
        nome, url = item
        meta = registrados.get(nome)
        if meta is None:
            return Passo(nome, url, BAIXAR, "frio: arquivo sem captura anterior")
        local = pasta_anterior / nome
        if not local.exists():
            return Passo(nome, url, BAIXAR, "frio: a captura anterior não está nesta máquina")
        if varredura:
            return Passo(nome, url, BAIXAR, "varredura completa")
        ano_do_arquivo = _ano_do_arquivo(nome)
        if ano_do_arquivo is None:
            return Passo(nome, url, BAIXAR, "arquivo único: sempre")
        if ano_do_arquivo >= ano - 1:
            return Passo(nome, url, BAIXAR, "ano corrente ou anterior: sempre")
        agora = tamanho(url)
        if agora is None:
            return Passo(nome, url, BAIXAR, "ano antigo: a fonte não informou o tamanho")
        if agora != meta["bytes"]:
            return Passo(nome, url, BAIXAR, f"ano antigo: o tamanho mudou de {meta['bytes']} para {agora}")
        if coleta.sha256_do_arquivo(local) != meta["sha256"]:
            return Passo(nome, url, BAIXAR, "frio: o arquivo local não confere com o manifesto")
        return Passo(nome, url, REAPROVEITAR, "ano antigo: mesmo tamanho na fonte")

    with ThreadPoolExecutor(paralelos) as fila:
        passos = tuple(fila.map(decidir, catalogo))
    return Plano(captura, anterior["captura"] if anterior else None, varredura, passos, tuple(avisos))


# --------------------------------------------------------------------------
# Execução
# --------------------------------------------------------------------------


def _ligar_ou_copiar(origem: Path, destino: Path) -> None:
    """Reaproveita sem gastar disco. O bruto é só leitura, então o vínculo é seguro."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(origem, destino)
    except OSError:
        parcial = destino.with_name(destino.name + ".parcial")
        shutil.copy2(origem, parcial)
        os.replace(parcial, destino)


def _baixado_antes(destino: Path, url: str) -> dict:
    """Metadados de arquivo que esta mesma captura já tinha baixado antes de ser interrompida."""
    gravado = datetime.fromtimestamp(destino.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"url": url, "capturado_em": gravado, "bytes": destino.stat().st_size, "sha256": coleta.sha256_do_arquivo(destino), "retomado": True}


def _reaproveitado(meta: dict, anterior: str) -> dict:
    return {**{k: v for k, v in meta.items() if k != "retomado"}, "origem": "reaproveitado", "de_captura": meta.get("de_captura", anterior)}


def executar(plano: Plano, manifesto_anterior: dict | None, pasta_bruta: Path, baixar: Callable[..., dict] = coleta.baixar, paralelos: int = 4) -> dict[str, dict]:
    """Baixa ou reaproveita cada arquivo do plano e devolve as entradas do manifesto.

    Arquivo novo que a fonte ainda não tem (`fontes.pode_faltar`) fica fora do resultado.
    """
    ja_visto = manifesto_anterior["arquivos"] if manifesto_anterior else {}
    nova = Path(pasta_bruta) / plano.captura
    nova.mkdir(parents=True, exist_ok=True)

    def _veio_da_anterior(destino: Path) -> bool:
        antigo = Path(pasta_bruta) / (plano.anterior or "") / destino.name
        return plano.anterior is not None and antigo.exists() and antigo.stat().st_mtime_ns == destino.stat().st_mtime_ns

    def um(passo: Passo) -> tuple[str, dict | None]:
        destino = nova / passo.arquivo
        if passo.acao == REAPROVEITAR:
            meta = manifesto_anterior["arquivos"][passo.arquivo]
            if destino.exists() and coleta.sha256_do_arquivo(destino) != meta["sha256"]:
                return passo.arquivo, {**_baixado_antes(destino, passo.url), "origem": "baixado", "motivo": passo.motivo}
            if not destino.exists():
                _ligar_ou_copiar(Path(pasta_bruta) / plano.anterior / passo.arquivo, destino)
            return passo.arquivo, {**_reaproveitado(meta, plano.anterior), "motivo": passo.motivo}
        if destino.exists() and _veio_da_anterior(destino):
            destino.unlink()  # sobra de uma execução interrompida que tinha planejado reaproveitar
        try:
            meta = _baixado_antes(destino, passo.url) if destino.exists() else baixar(passo.url, destino)
        except coleta.ArquivoAusente:
            if passo.arquivo in ja_visto or not fontes.pode_faltar(passo.arquivo):
                raise
            return passo.arquivo, None
        return passo.arquivo, {**meta, "origem": "baixado", "motivo": passo.motivo}

    with ThreadPoolExecutor(paralelos) as fila:
        return {nome: meta for nome, meta in fila.map(um, plano.passos) if meta is not None}


def legislatura_em(pasta_da_captura: Path, dia: str) -> int:
    """Legislatura em curso no dia dado, pelo arquivo oficial de legislaturas."""
    tabela = canonico.ler_csv(Path(pasta_da_captura) / "legislaturas.csv", ["idLegislatura", "dataInicio", "dataFim"])
    em_curso = tabela[(tabela["dataInicio"] <= dia) & (tabela["dataFim"] >= dia)]
    if len(em_curso) != 1:
        raise RuntimeError(f"{len(em_curso)} legislaturas em curso em {dia}, segundo a fonte")
    return int(em_curso["idLegislatura"].iloc[0])


def deputados_desde(pasta_da_captura: Path, legislatura: int) -> set[int]:
    """Deputados cuja última legislatura é a dada ou posterior."""
    cadastro = canonico.ler_csv(Path(pasta_da_captura) / "deputados.csv", ["uri", "idLegislaturaFinal"])
    atuais = cadastro[cadastro["idLegislaturaFinal"].astype(int) >= legislatura]
    return set(atuais["uri"].str.rsplit("/", n=1).str[-1].astype(int))


def coletar_historicos(plano: Plano, ids: list[int], pasta_bruta: Path, baixar: Callable[..., dict] = coleta.baixar, paralelos: int = 4) -> dict:
    """Histórico por deputado: baixa os atuais, reaproveita os demais e monta o JSONL da captura."""
    nova = Path(pasta_bruta) / plano.captura
    destino = nova / HISTORICO
    por_deputado = nova / POR_DEPUTADO
    por_deputado.mkdir(parents=True, exist_ok=True)
    antiga = Path(pasta_bruta) / plano.anterior / POR_DEPUTADO if plano.anterior else None
    referencia = date.fromisoformat(plano.captura[:10]) - TRANSICAO_DE_LEGISLATURA
    atuais = deputados_desde(nova, legislatura_em(nova, referencia.isoformat()))

    reaproveitados = [] if plano.varredura or antiga is None else [i for i in ids if i not in atuais and (antiga / f"{i}.json").exists()]
    for id_deputado in reaproveitados:
        if not (por_deputado / f"{id_deputado}.json").exists():
            _ligar_ou_copiar(antiga / f"{id_deputado}.json", por_deputado / f"{id_deputado}.json")

    def um(id_deputado: int) -> None:
        alvo = por_deputado / f"{id_deputado}.json"
        if not alvo.exists():
            baixar(fontes.url_historico(id_deputado), alvo, aceitar="application/json")

    with ThreadPoolExecutor(paralelos) as fila:
        list(fila.map(um, ids))

    ja_montado = destino.exists()
    meta = coleta.coletar_historicos(ids, destino)  # só monta: todos os arquivos já estão na pasta
    if ja_montado:
        meta = {**_baixado_antes(destino, fontes.url_historico("{id}")), "deputados": len(ids)}
    n = len(reaproveitados)
    meta = {**meta, "origem": "misto" if n else "baixado", "deputados_baixados": len(ids) - n, "deputados_reaproveitados": n}
    return {**meta, "de_captura": plano.anterior} if n else meta


def coletar(
    captura: str,
    ids_de_deputados: Callable[[Path], list[int]],
    pasta_bruta: Path = Path("dados/bruto"),
    pasta_manifestos: Path = Path("manifestos"),
    tamanho: Callable[[str], int | None] = tamanho_na_fonte,
    baixar: Callable[..., dict] = coleta.baixar,
    catalogo: list[tuple[str, str]] | None = None,
) -> dict:
    """Faz uma captura nova e grava o manifesto. Captura que já tem manifesto não é refeita."""
    manifestos = ler_manifestos(pasta_manifestos)
    if manifestos and captura <= manifestos[-1]["captura"]:
        raise RuntimeError(f"a captura {captura} não é posterior à última ({manifestos[-1]['captura']})")
    plano = planejar(captura, manifestos, pasta_bruta, tamanho, catalogo)
    anterior = manifestos[-1] if manifestos else None
    arquivos = executar(plano, anterior, pasta_bruta, baixar)
    ausentes = coleta.ausentes([(p.arquivo, p.url) for p in plano.passos], arquivos)
    arquivos[HISTORICO] = coletar_historicos(plano, ids_de_deputados(Path(pasta_bruta) / captura), pasta_bruta, baixar)

    manifesto = {"captura": captura, "fonte": "Dados Abertos da Câmara dos Deputados", "varredura_completa": False, "avisos": list(plano.avisos), "arquivos": dict(sorted(arquivos.items()))}
    if ausentes:
        manifesto["ausentes_na_fonte"] = ausentes
    manifesto["varredura_completa"] = _foi_completa(manifesto)
    if anterior:
        manifesto["mudancas_na_fonte"] = {"desde": anterior["captura"], **comparar_manifestos(anterior, manifesto)}
    destino = Path(pasta_manifestos) / f"captura-{captura}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    parcial.write_text(json.dumps(manifesto, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(parcial, destino)
    return manifesto


def votacoes_na_captura_anterior(captura: str, pasta_bruta: Path, pasta_manifestos: Path) -> dict[int, int]:
    """{evento: votações} que a segunda fonte trazia na captura anterior mais recente que a tem.

    Em máquina que não guarda o bruto anterior, sobra o que o manifesto diz: só as
    sessões que os arquivos não conhecem, que são as que nada mais confere.
    """
    from . import segunda_fonte

    for manifesto in reversed(ler_manifestos(pasta_manifestos)):
        meta = manifesto["arquivos"].get(segunda_fonte.ARQUIVO)
        if manifesto["captura"] >= captura or meta is None:
            continue
        local = Path(pasta_bruta) / manifesto["captura"] / segunda_fonte.ARQUIVO
        if local.exists():
            return segunda_fonte.votacoes_por_sessao(local)
        if "sessoes_so_do_portal" in meta:
            return {int(e): n for e, n in meta["sessoes_so_do_portal"].items()}
    return {}


def capturar(
    captura: str,
    ids_de_deputados: Callable[[Path], list[int]],
    pasta_bruta: Path = Path("dados/bruto"),
    pasta_manifestos: Path = Path("manifestos"),
    pasta_registro: Path = Path("registro"),
    segunda: Callable[[Path], dict] | None = None,
    **fonte,
) -> dict:
    """Coleta, manifesto e registro de uma captura. Pode ser repetida sem efeito.

    Se a captura já tem manifesto (execução interrompida, ou a primeira de
    todas), não coleta de novo: confere o bruto local e só registra.
    Exige `fontes.definir_captura(captura)` antes. O resumo traz, em
    `segunda_fonte`, a entrada dela no manifesto, com os avisos da coleta.
    """
    fontes.conferir_captura(captura)
    manifesto = Path(pasta_manifestos) / f"captura-{captura}.json"
    if manifesto.exists():
        conteudo = json.loads(manifesto.read_text(encoding="utf-8"))
        diferentes = coleta.comparar_com_manifesto(manifesto, Path(pasta_bruta) / captura)
        if diferentes:
            raise RuntimeError(f"a captura {captura} já tem manifesto, mas {len(diferentes)} arquivo(s) locais faltam ou diferem dele: {', '.join(diferentes[:5])}")
    else:
        conteudo = coletar(captura, ids_de_deputados, pasta_bruta, pasta_manifestos, **fonte)
    # Segunda fonte de votos (páginas do site da Câmara): depende dos arquivos já baixados,
    # porque é deles que sai a lista de sessões. Entra no manifesto como mais um arquivo.
    from . import segunda_fonte

    if segunda_fonte.ARQUIVO not in conteudo["arquivos"]:
        bruto = Path(pasta_bruta) / captura
        coletar_segunda = segunda or (
            lambda pasta: segunda_fonte.coletar(
                pasta,
                segunda_fonte.eventos_a_coletar(pasta, incluir_prova=True, incluir_posterior=True),
                tolerar=segunda_fonte.LIMITE_DE_SESSOES_SEM_VOTACAO,
                anteriores=votacoes_na_captura_anterior(captura, pasta_bruta, pasta_manifestos),
            )
        )
        conteudo["arquivos"][segunda_fonte.ARQUIVO] = coletar_segunda(bruto)
        conteudo["arquivos"] = dict(sorted(conteudo["arquivos"].items()))
        manifesto.write_text(json.dumps(conteudo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    desenvolvimento, prova, posterior = lacre.tabelas_para_auditoria_estrutural(Path(pasta_bruta) / captura)
    instante, _ = registro.instante_da_captura(conteudo)
    resumo = registro.registrar(captura, instante, desenvolvimento, prova, posterior, pasta_registro)
    return {**resumo, "segunda_fonte": conteudo["arquivos"][segunda_fonte.ARQUIVO]}
