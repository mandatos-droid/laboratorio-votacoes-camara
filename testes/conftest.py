"""Base sintética mínima, escrita no formato dos arquivos da Câmara."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lab import canonico, fontes

CAPTURA_REAL = Path("dados/canonico")


def _csv(caminho: Path, linhas: list[dict]) -> None:
    pd.DataFrame(linhas).to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


def _votacao(id_, data, registro, orgao="PLEN", evento="10", descricao="Aprovado o Projeto. Sim: 2; não: 1; total: 3.", aprovacao="1", sim="2", nao="1"):
    return {
        "id": id_, "uri": "", "data": data, "dataHoraRegistro": registro, "idOrgao": "180", "uriOrgao": "", "siglaOrgao": orgao, "idEvento": evento, "uriEvento": "",
        "aprovacao": aprovacao, "votosSim": sim, "votosNao": nao, "votosOutros": "0", "descricao": descricao,
        "ultimaAberturaVotacao_dataHoraRegistro": f"{data}T09:59:00", "ultimaAberturaVotacao_descricao": "Votação em turno único.",
        "ultimaApresentacaoProposicao_dataHoraRegistro": "2024-01-10T10:00:00", "ultimaApresentacaoProposicao_descricao": "Parecer do relator.", "ultimaApresentacaoProposicao_idProposicao": "100", "ultimaApresentacaoProposicao_uriProposicao": "",
    }


def _voto(votacao, hora, voto, deputado, partido):
    return {"idVotacao": votacao, "uriVotacao": "", "dataHoraVoto": hora, "voto": voto, "deputado_id": str(deputado), "deputado_uri": "", "deputado_nome": f"Dep {deputado}", "deputado_siglaPartido": partido, "deputado_uriPartido": "", "deputado_siglaUf": "SP", "deputado_idLegislatura": "57", "deputado_urlFoto": ""}


@pytest.fixture(autouse=True)
def _captura_padrao():
    """`fontes.definir_captura` muda o estado do módulo: cada teste começa e termina no de referência."""
    fontes.definir_captura("2026-12-28")
    yield
    fontes.definir_captura("2026-12-28")


@pytest.fixture()
def bruto(tmp_path_factory) -> Path:
    """Cinco votações nominais (duas no mesmo dia de 2024, duas com defeito no dia seguinte, uma em 2025), uma simbólica, uma de comissão e uma nominal sem voto individual. Tudo é desenvolvimento."""
    tmp_path = tmp_path_factory.mktemp("captura") / "2026-12-28"  # a pasta bruta leva a data da captura
    tmp_path.mkdir()
    _csv(tmp_path / "votacoes-2024.csv", [
        _votacao("100-1", "2024-03-05", "2024-03-05T10:30:00"),
        _votacao("100-2", "2024-03-05", "2024-03-05T11:30:00", descricao="Rejeitado o Requerimento. Sim: 1; não: 2; total: 3.", aprovacao="0", sim="1", nao="2"),
        _votacao("100-3", "2024-03-05", "2024-03-05T12:00:00"),  # simbólica: sem votos individuais
        _votacao("200-1", "2024-03-05", "2024-03-05T09:00:00", orgao="CCJC"),
        # 100-4: o texto oficial diz 50 a 30, mas só há 3 votos individuais (diferença grande)
        _votacao("100-4", "2024-03-06", "2024-03-06T10:30:00", evento="12", descricao="Mantido o texto. Sim: 50; não: 30; total: 80.", aprovacao=None, sim="2", nao="1"),
        # 100-5: votos idênticos aos de 100-1 (mesmos deputados, horários e votos)
        _votacao("100-5", "2024-03-06", "2024-03-06T11:30:00", evento="12"),
        # 100-6: nominal segundo o texto, sem nenhum voto individual na fonte
        _votacao("100-6", "2024-03-06", "2024-03-06T12:30:00", evento="12", descricao="Rejeitado o Requerimento. Sim: 7; não: 9; total: 16."),
    ])
    _csv(tmp_path / "votacoes-2025.csv", [_votacao("100-9", "2025-02-11", "2025-02-11T10:30:00", evento="11")])
    _csv(tmp_path / "votacoesVotos-2024.csv", [
        _voto("100-1", "2024-03-05T10:00:00", "Sim", 1, "PT"), _voto("100-1", "2024-03-05T10:10:00", "Sim", 2, "PSDB"), _voto("100-1", "2024-03-05T10:20:00", "Não", 3, "PL"),
        _voto("100-2", "2024-03-05T11:00:00", "Sim", 1, "PT"), _voto("100-2", "2024-03-05T11:10:00", "Não", 2, "PSDB"), _voto("100-2", "2024-03-05T11:35:00", "Não", 3, "PL"), _voto("100-2", "2024-03-05T11:12:00", "Obstrução", 4, "PATRI"),
        _voto("200-1", "2024-03-05T08:50:00", "Sim", 1, "PT"),
        _voto("100-4", "2024-03-06T10:00:00", "Sim", 1, "PT"), _voto("100-4", "2024-03-06T10:10:00", "Sim", 2, "MDB"), _voto("100-4", "2024-03-06T10:20:00", "Não", 3, "PL"),
        _voto("100-5", "2024-03-05T10:00:00", "Sim", 1, "PT"), _voto("100-5", "2024-03-05T10:10:00", "Sim", 2, "PSDB"), _voto("100-5", "2024-03-05T10:20:00", "Não", 3, "PL"),
    ])
    _csv(tmp_path / "votacoesVotos-2025.csv", [_voto("100-9", "2025-02-11T10:00:00", "Sim", 1, "PT"), _voto("100-9", "2025-02-11T10:05:00", "Sim", 2, "PSDB"), _voto("100-9", "2025-02-11T10:06:00", "Não", 3, "PL")])
    ori = lambda v, b, o: {"idVotacao": v, "uriVotacao": "", "siglaOrgao": "PLEN", "descricao": "", "siglaBancada": b, "uriBancada": "", "orientacao": o}
    _csv(tmp_path / "votacoesOrientacoes-2024.csv", [
        ori("100-1", "Fdr PT-PCdoB-PV", "Sim"), ori("100-1", "Bl UniPpFdrPsdbCid...", "Não"), ori("100-1", "Fdr PSDB-CIDADANIA", "Sim"), ori("100-1", "PL", "Não"), ori("100-1", "Governo", "Sim"),
        ori("100-2", "PT", "Sim"), ori("100-2", "Fdr PT-PCdoB-PV", "Não"), ori("100-2", "PSDB", None), ori("100-2", "Bl UniPpFdrPsdbCid...", "Não"), ori("100-2", "Bloco Novo...", "Sim"),
    ])
    _csv(tmp_path / "votacoesOrientacoes-2025.csv", [ori("100-9", "PL", "Não")])
    prop = lambda v, p, t: {"idVotacao": v, "uriVotacao": "", "data": "", "descricao": "", "proposicao_id": p, "proposicao_uri": "", "proposicao_titulo": "", "proposicao_ementa": "", "proposicao_codTipo": "", "proposicao_siglaTipo": t, "proposicao_numero": "1", "proposicao_ano": "2024"}
    _csv(tmp_path / "votacoesProposicoes-2024.csv", [prop("100-1", "100", "PL"), prop("100-2", "50", "REQ"), prop("100-2", "100", "PL")])
    # 100-9: nenhuma proposição coincide com o prefixo do id; vale a de menor id
    _csv(tmp_path / "votacoesProposicoes-2025.csv", [prop("100-9", "300", "PEC"), prop("100-9", "200", "MPV")])
    _csv(tmp_path / "eventos-2024.csv", [
        {"id": "10", "dataHoraInicio": "2024-03-05T09:55:00", "dataHoraFim": "2024-03-05T13:00:00", "descricaoTipo": "Sessão Deliberativa"},
        {"id": "12", "dataHoraInicio": "2024-03-06T09:55:00", "dataHoraFim": "2024-03-06T13:00:00", "descricaoTipo": "Sessão Deliberativa"},
    ])
    _csv(tmp_path / "eventos-2025.csv", [{"id": "11", "dataHoraInicio": "2025-02-11T09:55:00", "dataHoraFim": None, "descricaoTipo": "Sessão Deliberativa"}])
    _csv(tmp_path / "eventosPresencaDeputados-2024.csv", [{"idEvento": "10", "idDeputado": str(d)} for d in (1, 2, 3)])
    _csv(tmp_path / "eventosPresencaDeputados-2025.csv", [{"idEvento": "11", "idDeputado": "1"}])
    ev = lambda quando, situacao, partido, descricao="": {"dataHora": quando, "idLegislatura": 57, "situacao": situacao, "condicaoEleitoral": "Titular" if situacao else None, "siglaPartido": partido, "siglaUf": "SP", "descricaoStatus": descricao}
    historico = {
        1: [ev("2023-02-01T12:00", "Exercício", "PT")],
        2: [ev("2023-02-01T12:00", "Exercício", "PSDB"), ev("2024-03-05T10:40", None, "MDB", "Alteração de partido")],
        3: [ev("2023-02-01T12:00", "Exercício", "PL"), ev("2024-06-01T00:00", "Licença", "PL"), ev("2024-09-01T00:00", "Exercício", "PL")],
        4: [ev("2024-03-01T00:00", "Exercício", "PATRIOTA"), ev("2024-03-05T11:20", "Licença", "PATRIOTA")],
    }
    with open(tmp_path / "deputados-historico.jsonl", "w", encoding="utf-8") as f:
        for id_, eventos in historico.items():
            f.write(json.dumps({"id": id_, "historico": eventos}, ensure_ascii=False) + "\n")
    _legislativo_minimo(tmp_path)
    (tmp_path / "segunda-fonte.jsonl").write_text("", encoding="utf-8")  # segunda fonte sem nada a corrigir
    return tmp_path


def _legislativo_minimo(pasta: Path) -> None:
    """Arquivos de proposições, órgãos e frentes para as proposições das votações sintéticas."""
    import test_legislativo as tl

    tl._csv(pasta / "proposicoes-2024.csv", [tl._prop(100, "2024-01-10T10:00:00", ano="2024"), tl._prop(50, "2024-01-11T10:00:00", tipo="REQ", ano="2024")])
    tl._csv(pasta / "proposicoes-2025.csv", [tl._prop(200, "2025-01-10T10:00:00", tipo="MPV", ano="2025"), tl._prop(300, "2025-01-11T10:00:00", tipo="PEC", ano="2025")])
    tl._csv(pasta / "proposicoesAutores-2024.csv", [tl._autor(100, 1, 1), tl._autor(100, 2, 2, "PSDB", proponente="0")])
    tl._csv(pasta / "proposicoesAutores-2025.csv", [tl._autor(200, 1, 1)])
    tl._csv(pasta / "proposicoesTemas-2024.csv", [tl._tema(100, 40)])
    tl._csv(pasta / "proposicoesTemas-2025.csv", [tl._tema(200, 40)])
    objeto = lambda v, p, tipo, ano: {"idVotacao": v, "proposicao_id": p, "proposicao_siglaTipo": tipo, "proposicao_numero": "1", "proposicao_ano": ano, "proposicao_titulo": f"{tipo} 1/{ano}"}
    tl._csv(pasta / "votacoesObjetos-2024.csv", [objeto("100-1", "100", "PL", "2024"), objeto("100-2", "50", "REQ", "2024")])
    tl._csv(pasta / "votacoesObjetos-2025.csv", [objeto("100-9", "200", "MPV", "2025")])
    tl._csv(pasta / "orgaos.csv", [tl._orgao(1, "CCJC", "2011-03-02T00:00:00", "2023-03-01T00:00:00")])
    tl._csv(pasta / "orgaosDeputados-L56.csv", [tl._membro(1, "CCJC", 1, "2021-03-10", "2023-01-31")])
    tl._csv(pasta / "orgaosDeputados-L57.csv", [tl._membro(1, "CCJC", 1, "2023-03-10"), tl._membro(1, "CCJC", 3, "2023-03-10", "2024-06-01")])
    tl._csv(pasta / "frentes.csv", [{"id": "10", "titulo": "Frente 10", "dataCriacao": "2023-03-28", "idLegislatura": "57", "situacao": "24/02/2023 - Recebidos REQ e adesões.", "coordenador_id": "1"}])
    tl._csv(pasta / "frentesDeputados.csv", [{"id": "10", "deputado_.id": "1", "deputado_.titulo": "Membro"}, {"id": "10", "deputado_.id": "2", "deputado_.titulo": "Membro"}])


@pytest.fixture()
def tabelas(bruto: Path) -> dict[str, pd.DataFrame]:
    """O desenvolvimento da base sintética: 2024 e a votação de 2025."""
    return canonico.construir(bruto)


# --- os dois lados que vêm depois do desenvolvimento ---

JANEIRO, FEVEREIRO, JANEIRO_DE_2028 = "2027-01-05", "2027-02-03", "2028-01-05"


def arquivos_do_ano(pasta: Path, ano: int) -> None:
    """Uma votação de 4 de janeiro de 2027 (prova) ou de 2028 (posterior) sobre a MPV de 2025, um pedido do mesmo dia e a sessão."""
    import test_legislativo as tl

    votacao, evento, pedido = {2027: ("200-7", "20", 400), 2028: ("200-8", "21", 500)}[ano]
    dia = f"{ano}-01-04"
    mpv = {"idVotacao": votacao, "proposicao_id": "200", "proposicao_siglaTipo": "MPV", "proposicao_numero": "1", "proposicao_ano": "2025"}
    _csv(pasta / f"votacoes-{ano}.csv", [_votacao(votacao, dia, f"{dia}T10:30:00", evento=evento)])
    _csv(pasta / f"votacoesVotos-{ano}.csv", [_voto(votacao, f"{dia}T10:0{m}:00", voto, d, partido) for m, voto, d, partido in ((0, "Sim", 1, "PT"), (5, "Sim", 2, "MDB"), (6, "Não", 3, "PL"))])
    _csv(pasta / f"votacoesOrientacoes-{ano}.csv", [{"idVotacao": votacao, "siglaBancada": "PL", "orientacao": "Não"}])
    _csv(pasta / f"votacoesProposicoes-{ano}.csv", [mpv])
    _csv(pasta / f"votacoesObjetos-{ano}.csv", [{**mpv, "proposicao_titulo": "MPV 1/2025"}])
    _csv(pasta / f"eventos-{ano}.csv", [{"id": evento, "dataHoraInicio": f"{dia}T09:55:00", "dataHoraFim": f"{dia}T13:00:00", "descricaoTipo": "Sessão Deliberativa"}])
    _csv(pasta / f"eventosPresencaDeputados-{ano}.csv", [{"idEvento": evento, "idDeputado": "1"}])
    tl._csv(pasta / f"proposicoes-{ano}.csv", [tl._prop(pedido, f"{dia}T09:00:00", tipo="REQ", ano=str(ano))])
    tl._csv(pasta / f"proposicoesAutores-{ano}.csv", [tl._autor(pedido, 1, 1)])
    tl._csv(pasta / f"proposicoesTemas-{ano}.csv", [tl._tema(pedido, 40)])


def virar(pasta: Path, captura: str) -> Path:
    """A mesma pasta bruta, como se fosse a da captura dada."""
    fontes.definir_captura(captura)
    return pasta.rename(pasta.parent / captura)


@pytest.fixture()
def bruto_2027(bruto: Path) -> Path:
    """Captura de janeiro de 2027: o desenvolvimento e uma votação da prova."""
    arquivos_do_ano(bruto, 2027)
    return virar(bruto, JANEIRO)


@pytest.fixture()
def bruto_2028(bruto: Path) -> Path:
    """Captura de janeiro de 2028: os três lados, com uma votação de 2027 e uma de 2028."""
    arquivos_do_ano(bruto, 2027)
    arquivos_do_ano(bruto, 2028)
    return virar(bruto, JANEIRO_DE_2028)


def pasta_real() -> Path | None:
    capturas = sorted(CAPTURA_REAL.glob("*/desenvolvimento/votos.parquet"))
    return capturas[-1].parent.parent if capturas else None


@pytest.fixture(scope="session")
def real() -> dict[str, pd.DataFrame]:
    pasta = pasta_real()
    if pasta is None:
        pytest.skip("base real ausente: rode `make base` antes")
    from lab import lacre

    return lacre.carregar_desenvolvimento(pasta)
