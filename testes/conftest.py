"""Base sintética mínima, escrita no formato dos arquivos da Câmara."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lab import canonico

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


@pytest.fixture()
def bruto(tmp_path: Path) -> Path:
    """Cinco votações nominais (duas no mesmo dia de 2024, duas com defeito no dia seguinte, uma em 2025), uma simbólica, uma de comissão e uma nominal sem voto individual."""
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
    return tmp_path


@pytest.fixture()
def tabelas(bruto: Path) -> dict[str, pd.DataFrame]:
    """Todos os anos da base sintética, inclusive a votação de 2025."""
    return canonico.construir(bruto, incluir_prova=True)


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
