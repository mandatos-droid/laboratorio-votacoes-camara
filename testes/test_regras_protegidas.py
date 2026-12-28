"""Um teste para cada regra da base que a revisão 2 (achado 7) viu sem proteção.

Cada teste falha se a regra que o nomeia for desligada. Tudo sintético: a base
mínima do `conftest` e a base pequena de `test_segunda_fonte`, sem rede.
"""
import json
from pathlib import Path

import pandas as pd

from lab import canonico, tempo
from lab import segunda_fonte as sf
from test_segunda_fonte import base_pequena  # noqa: F401 (fixture)

H = pd.Timestamp


def _trocar_csv(caminho: Path, mudar) -> None:
    tabela = pd.read_csv(caminho, sep=";", dtype=str, encoding="utf-8-sig")
    mudar(tabela).to_csv(caminho, sep=";", index=False, encoding="utf-8-sig")


def _painel_de_100_1(pasta: Path) -> None:
    """Segunda fonte com uma única votação, a 100-1 (placar e hora conferem: casamento certo)."""
    linha = {
        "data": "2024-03-05", "evento": 10, "item": "1", "sistema": "painel", "titulo": "PL Nº 1/2024",
        "inicio": "2024-03-05T09:45:00", "fim": "2024-03-05T10:25:00", "sim": 2, "nao": 1,
        "votos": [["Dep 1", "PT", "SP", "Sim"], ["Dep 2", "PSDB", "SP", "Sim"], ["Dep 3", "PL", "SP", "Não"]],
        "orientacoes": [],
    }  # fmt: skip
    (pasta / sf.ARQUIVO).write_text(json.dumps(linha, ensure_ascii=False) + "\n", encoding="utf-8")


def test_horario_de_abertura_da_segunda_fonte_e_aplicado(bruto):
    # todos os votos de 100-1 com a mesma hora: a fonte primária não tem hora própria
    def mesma_hora(t):
        t.loc[t["idVotacao"] == "100-1", "dataHoraVoto"] = "2024-03-05T10:20:00"
        return t

    _trocar_csv(bruto / "votacoesVotos-2024.csv", mesma_hora)
    _painel_de_100_1(bruto)
    base = canonico.construir_votacoes_e_votos(bruto)
    assert base["votacoes"].set_index("id_votacao").loc["100-1", "aberta_em"] == H("2024-03-05 09:45")
    assert base["resultados"].set_index("id_votacao").loc["100-1", "ultimo_voto_em"] == H("2024-03-05 10:25")


def test_registro_duplicado_segundo_a_segunda_fonte_nao_e_elegivel(bruto):
    # 100-7: a mesma votação oficial de 100-1 registrada de novo, com outros horários de voto
    # (assim a assinatura dos votos não é igual e só a segunda fonte denuncia a repetição)
    def nova_votacao(t):
        copia = t[t["id"] == "100-1"].assign(id="100-7", dataHoraRegistro="2024-03-05T10:31:00")
        return pd.concat([t, copia])

    def novos_votos(t):
        copia = t[t["idVotacao"] == "100-1"].assign(idVotacao="100-7")
        copia["dataHoraVoto"] = copia["dataHoraVoto"].str[:-2] + "30"
        return pd.concat([t, copia])

    _trocar_csv(bruto / "votacoes-2024.csv", nova_votacao)
    _trocar_csv(bruto / "votacoesVotos-2024.csv", novos_votos)

    sem_segunda_fonte = canonico.construir_votacoes_e_votos(bruto)["resultados"].set_index("id_votacao")
    assert sem_segunda_fonte.loc["100-7", "elegivel"]

    _painel_de_100_1(bruto)
    resultados = canonico.construir_votacoes_e_votos(bruto)["resultados"].set_index("id_votacao")
    assert resultados.loc["100-1", "elegivel"]
    assert not resultados.loc["100-7", "elegivel"]
    assert resultados.loc["100-7", "reconciliacao"] == "votos repetidos"


def _mudar_votos_da_perdida(pasta: Path, mudar) -> None:
    """Altera os votos individuais da votação "perdida" (item 103), sem mexer no placar da página."""
    arquivo = pasta / sf.ARQUIVO
    linhas = [json.loads(l) for l in arquivo.read_text(encoding="utf-8").splitlines()]
    for linha in linhas:
        if linha["item"] == "103":
            linha["votos"] = mudar(linha["votos"])
    arquivo.write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")


def _nao_trocou(base, motivo: str) -> None:
    saida = sf.construir(*base, incluir_prova=False)
    caso = saida["casamento"].set_index("id_votacao").loc["perdida"]
    assert caso["grau"] == "certo" and caso["acao"] == "manter" and motivo in caso["motivo"]
    assert "perdida" not in set(saida["votos_a_trocar"]["idVotacao"])


def test_nao_troca_votos_se_a_contagem_nao_bate_com_o_placar_do_texto(base_pequena):
    # o placar da página é igual ao do texto (9 a 2), mas falta um Sim na lista de votantes
    _mudar_votos_da_perdida(base_pequena[0], lambda votos: [v for v in votos if v != next(x for x in votos if x[3] == "Sim")])
    _nao_trocou(base_pequena, "também não bate com o texto")


def test_nao_troca_votos_se_ha_nome_de_deputado_sem_id(base_pequena):
    # o nome desconhecido não vota Sim nem Não: a contagem continua igual ao texto
    _mudar_votos_da_perdida(base_pequena[0], lambda votos: votos + [["Nome Desconhecido", "PT", "SP", "Obstrução"]])
    _nao_trocou(base_pequena, "há nome sem id")


def test_registro_lancado_depois_do_encerramento_nao_e_previo(bruto):
    # 100-1 encerra às 10:30; a "última apresentação" é lançada às 10:45
    def depois(t):
        t.loc[t["id"] == "100-1", "ultimaApresentacaoProposicao_dataHoraRegistro"] = "2024-03-05T10:45:00"
        return t

    _trocar_csv(bruto / "votacoes-2024.csv", depois)
    previos = canonico.construir_votacoes_e_votos(bruto)["registros_previos"]
    assert set(previos.loc[previos["id_votacao"] == "100-1", "tipo"]) == {"abertura"}
    assert (previos["registrado_em"] <= previos["publico_em"]).all()


def test_objetos_possiveis_da_propria_votacao_respeitam_o_corte_de_conhecido_em(tabelas):
    # 100-1 abre às 10:00 e encerra às 10:30: um objeto conhecido antes, um no corte e um depois
    possiveis = tabelas["objetos_possiveis"]
    modelo = possiveis[possiveis["id_votacao"] == "100-1"].iloc[[0]]
    horas = {901: "2024-03-05 09:59:59", 902: "2024-03-05 10:00:00", 903: "2024-03-05 10:15:00"}
    novas = [modelo.assign(id_objeto=i, conhecido_em=H(h)) for i, h in horas.items()]
    tabelas["objetos_possiveis"] = pd.concat([possiveis[possiveis["id_votacao"] != "100-1"], *novas], ignore_index=True).astype(possiveis.dtypes.to_dict())
    base = tempo.Base(tabelas)
    for horizonte in ("H2", "H3"):
        visao = base.visao("100-1", horizonte)
        assert visao.instante == H("2024-03-05 10:00")
        assert visao.objetos_possiveis_da_votacao()["id_objeto"].tolist() == [901], horizonte
