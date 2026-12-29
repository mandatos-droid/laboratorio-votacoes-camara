"""As oito regras simples, conferidas à mão sobre a base sintética.

Votações elegíveis da base mínima: 100-1 (10h00 a 10h30 de 05/03/2024),
100-2 (11h00 a 11h35 do mesmo dia) e 100-9 (11/02/2025).

Votos: 100-1: 1 Sim, 2 Sim, 3 Não. 100-2: 1 Sim, 2 Não, 3 Não, 4 Obstrução.
Partidos na abertura de 100-2: 1 PT, 2 MDB (trocou às 10h40), 3 PL, 4 PATRIOTA.
"""
import math
import subprocess
import sys

import pandas as pd
import pytest

from lab import previsao, regras, tempo, variaveis, vazamento

H = pd.Timestamp
POR_NUMERO = {r.numero: r for r in regras.REGRAS}
PERMITIDOS = [(h, n) for h, numeros in previsao.REGRAS_POR_HORIZONTE.items() for n in numeros]


def historico(tabelas, id_votacao: str, quando: str, votos: list[tuple], tipo: str = "PL", encerrada: str | None = None) -> None:
    """Acrescenta uma votação elegível. `votos` traz (deputado, voto, partido)."""
    abertura = H(quando)
    fim = H(encerrada) if encerrada else abertura + pd.Timedelta(minutes=20)
    juntar = lambda nome, novas: pd.concat([tabelas[nome], novas], ignore_index=True)[list(tabelas[nome].columns)].astype(tabelas[nome].dtypes.to_dict())
    molde = tabelas["votacoes"][tabelas["votacoes"]["id_votacao"] == "100-1"]
    tabelas["votacoes"] = juntar("votacoes", molde.assign(id_votacao=id_votacao, data=abertura.normalize(), ano=abertura.year, aberta_em=abertura, tipo_proposicao=tipo))
    molde = tabelas["resultados"][tabelas["resultados"]["id_votacao"] == "100-1"]
    tabelas["resultados"] = juntar("resultados", molde.assign(id_votacao=id_votacao, data=abertura.normalize(), publico_em=fim))
    molde = tabelas["votos"].iloc[[0]]
    linhas = [molde.assign(id_votacao=id_votacao, id_deputado=d, data=abertura.normalize(), publico_em=fim, voto=v, escolha=v if v in ("Sim", "Não") else None, partido=p) for d, v, p in votos]
    if linhas:
        tabelas["votos"] = juntar("votos", pd.concat(linhas))


def muitas(tabelas, prefixo: str, quantas_sim: int, quantas_nao: int, deputado: int = 1, partido: str = "PT", tipo: str = "PL") -> None:
    """Uma votação por dia, a partir de 01/06/2023, com o voto de um deputado só."""
    for i, voto in enumerate(["Sim"] * quantas_sim + ["Não"] * quantas_nao):
        historico(tabelas, f"{prefixo}-{i}", str(H("2023-06-01 10:00") + pd.Timedelta(days=i)), [(deputado, voto, partido)], tipo)


def orientar(tabelas, id_votacao: str, valor: str | None) -> None:
    """Acrescenta a linha do Governo em uma votação já existente."""
    encerrada = tabelas["resultados"].set_index("id_votacao").loc[id_votacao]
    t = tabelas["orientacoes"]
    molde = t[(t["id_votacao"] == "100-1") & (t["tipo_bancada"] == "governo")]
    nova = molde.assign(id_votacao=id_votacao, data=encerrada["data"], publico_em=encerrada["publico_em"], orientacao=valor, orientacao_bruta=valor)
    tabelas["orientacoes"] = pd.concat([t, nova], ignore_index=True).astype(t.dtypes.to_dict())


def alinhar(tabelas, prefixo: str, iguais: int, diferentes: int, deputado: int = 77, partido: str = "PT", inicio: str = "2023-06-01 10:00") -> None:
    """Uma votação por dia com orientação do Governo, que alterna Sim e Não, e um voto igual ou diferente dela."""
    for i in range(iguais + diferentes):
        orientacao, oposto = ("Sim", "Não") if i % 2 else ("Não", "Sim")
        historico(tabelas, f"{prefixo}-{i}", str(H(inicio) + pd.Timedelta(days=i)), [(deputado, orientacao if i < iguais else oposto, partido)])
        orientar(tabelas, f"{prefixo}-{i}", orientacao)


def bancada(tabelas, id_votacao: str, nome: str, valor: str | None, tipo: str = "partido") -> None:
    """Acrescenta a linha de uma bancada qualquer em uma votação já existente."""
    encerrada = tabelas["resultados"].set_index("id_votacao").loc[id_votacao]
    t = tabelas["orientacoes"]
    nova = t.iloc[[0]].assign(id_votacao=id_votacao, data=encerrada["data"], publico_em=encerrada["publico_em"], bancada_bruta=nome, tipo_bancada=tipo, orientacao=valor, orientacao_bruta=valor)
    tabelas["orientacoes"] = pd.concat([t, nova], ignore_index=True).astype(t.dtypes.to_dict())


def concordar(tabelas, prefixo: str, nome: str, iguais: int, total: int, deputado: int = 1, partido: str = "PT", tipo: str = "partido") -> None:
    """Uma votação por dia em que a bancada orientou Sim, com `iguais` votos Sim do deputado e o resto Não."""
    muitas(tabelas, prefixo, iguais, total - iguais, deputado=deputado, partido=partido)
    for i in range(total):
        bancada(tabelas, f"{prefixo}-{i}", nome, "Sim", tipo)


def grupos(tabelas, numero: int, id_votacao: str, horizonte: str) -> dict:
    return POR_NUMERO[numero].grupos(tempo.Base(tabelas).visao(id_votacao, horizonte)).to_dict()


# --- contrato ---------------------------------------------------------------------------


def test_sao_oito_e_o_horizonte_minimo_bate_com_o_contrato():
    assert [r.numero for r in regras.REGRAS] == [1, 2, 3, 4, 5, 6, 7, 8]
    for regra in regras.REGRAS:
        permitidos = [h for h, numeros in previsao.REGRAS_POR_HORIZONTE.items() if regra.numero in numeros]
        assert regra.horizonte == permitidos[0] and regra.nome


@pytest.mark.parametrize("horizonte, numero", PERMITIDOS)
def test_devolve_exatamente_os_deputados_em_exercicio(tabelas, horizonte, numero):
    base = tempo.Base(tabelas)
    for id_votacao in ("100-1", "100-2", "100-9"):
        visao = base.visao(id_votacao, horizonte)
        saida = POR_NUMERO[numero].grupos(visao)
        assert saida.index.tolist() == visao.em_exercicio().tolist()
        assert saida.index.name == "id_deputado"
        assert all(v is previsao.SEM_SINAL or isinstance(v, str) for v in saida)


@pytest.mark.parametrize("horizonte, numero", [("H1", 4), ("H1", 5), ("H2", 5), ("H1", 6), ("H2", 6), ("H1", 8), ("H2", 8)])
def test_regra_recusa_horizonte_anterior_ao_seu(tabelas, horizonte, numero):
    with pytest.raises(tempo.ErroDeHorizonte):
        grupos(tabelas, numero, "100-2", horizonte)


# --- faixas -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sim, total, esperado",
    [(0, 20, "0-10%"), (1, 20, "0-10%"), (2, 20, "10-20%"), (6, 20, "30-40%"), (3, 30, "10-20%"), (29, 100, "20-30%"), (18, 20, "90-100%"), (20, 20, "90-100%"), (19, 19, None), (0, 0, None)],
)
def test_faixa_e_minimo(sim, total, esperado):
    assert regras.faixa(sim, total) == esperado


def test_sao_dez_faixas_e_minimo_de_vinte():
    assert len({regras.faixa(s, 1000) for s in range(1001)}) == 10
    assert regras.MINIMO_DE_VOTOS == 20


# --- regra 1 ----------------------------------------------------------------------------


def test_regra_1_poe_todos_em_um_grupo(tabelas):
    assert grupos(tabelas, 1, "100-1", "H1") == {d: "todos" for d in (1, 2, 3, 4)}


# --- regra 2 ----------------------------------------------------------------------------


def test_regra_2_usa_a_taxa_do_proprio_deputado(tabelas):
    muitas(tabelas, "a", 15, 5, deputado=1)
    muitas(tabelas, "b", 3, 17, deputado=3, partido="PL")
    assert grupos(tabelas, 2, "100-1", "H1") == {1: "70-80%", 2: None, 3: "10-20%", 4: None}


def test_regra_2_so_conta_sim_e_nao_para_o_minimo(tabelas):
    muitas(tabelas, "a", 19, 0)
    historico(tabelas, "obstrucao", "2023-09-01 10:00", [(1, "Obstrução", "PT")])
    assert grupos(tabelas, 2, "100-1", "H1")[1] is None
    historico(tabelas, "vigesimo", "2023-09-02 10:00", [(1, "Não", "PT")])
    assert grupos(tabelas, 2, "100-1", "H1")[1] == "90-100%"  # 19 de 20: a obstrução não entra na conta


def test_regra_2_em_h2_ja_conta_a_votacao_anterior_do_dia(tabelas):
    muitas(tabelas, "a", 19, 0)
    assert grupos(tabelas, 2, "100-2", "H1")[1] is None
    assert grupos(tabelas, 2, "100-2", "H2")[1] == "90-100%"  # o vigésimo é o voto em 100-1


# --- regra 3 ----------------------------------------------------------------------------


def test_regra_3_usa_o_partido_e_o_tipo_da_proposicao(tabelas):
    tipo = tabelas["votacoes"].set_index("id_votacao").loc["100-1", "tipo_proposicao"]
    # votos de um deputado que já não está em exercício: o histórico é do partido, não da pessoa
    muitas(tabelas, "a", 15, 5, deputado=77, partido="PT", tipo=tipo)
    muitas(tabelas, "b", 0, 30, deputado=77, partido="PT", tipo="outro tipo")
    muitas(tabelas, "c", 2, 18, deputado=78, partido="PL", tipo=tipo)
    muitas(tabelas, "d", 19, 0, deputado=79, partido="PSDB", tipo=tipo)
    assert grupos(tabelas, 3, "100-1", "H1") == {1: "70-80%", 2: None, 3: "10-20%", 4: None}


def test_regra_3_segue_o_partido_atual(tabelas):
    tipo = tabelas["votacoes"].set_index("id_votacao").loc["100-2", "tipo_proposicao"]
    muitas(tabelas, "a", 20, 0, deputado=77, partido="MDB", tipo=tipo)
    # o deputado 2 só passa ao MDB às 10h40 do dia: na véspera ainda é do PSDB, que não tem histórico
    assert grupos(tabelas, 3, "100-2", "H1")[2] is None
    assert grupos(tabelas, 3, "100-2", "H2")[2] == "90-100%"


def test_regra_3_sem_tipo_nao_tem_sinal(tabelas):
    muitas(tabelas, "a", 20, 0, partido="PT")
    assert grupos(tabelas, 3, "100-1", "H1")[1] == "90-100%"
    tabelas["votacoes"].loc[tabelas["votacoes"]["id_votacao"] == "100-1", "tipo_proposicao"] = None
    assert set(grupos(tabelas, 3, "100-1", "H1").values()) == {None}


def test_regra_3_sem_partido_nao_e_partido(tabelas):
    muitas(tabelas, "a", 20, 0, deputado=77, partido="S.PART.")
    eventos = tabelas["eventos_de_mandato"]
    eventos.loc[eventos["id_deputado"] == 1, "partido"] = "S.PART."
    assert grupos(tabelas, 3, "100-1", "H1")[1] is None


def test_regra_3_voto_sem_partido_registrado_nao_entra_na_conta(tabelas):
    tipo = tabelas["votacoes"].set_index("id_votacao").loc["100-1", "tipo_proposicao"]
    muitas(tabelas, "a", 20, 0, deputado=77, partido="PT", tipo=tipo)
    historico(tabelas, "vazio", "2023-09-01 10:00", [(78, "Não", None)], tipo)
    assert tabelas["votos"].query("id_votacao == 'vazio'")["partido"].isna().all()
    assert grupos(tabelas, 3, "100-1", "H1")[1] == "90-100%"


# --- regra 4 ----------------------------------------------------------------------------


def test_regra_4_repete_a_ultima_votacao_do_dia(tabelas):
    assert grupos(tabelas, 4, "100-2", "H2") == {1: "Sim", 2: "Sim", 3: "Não", 4: "sem voto"}


def test_regra_4_primeira_do_dia_nao_tem_sinal(tabelas):
    # há votação encerrada antes, mas em outro dia
    historico(tabelas, "vespera", "2024-03-04 10:00", [(1, "Não", "PT")])
    for id_votacao in ("100-1", "100-9"):
        assert set(grupos(tabelas, 4, id_votacao, "H2").values()) == {None}


def test_regra_4_usa_a_ultima_encerrada_e_separa_outro_registro(tabelas):
    historico(tabelas, "x-1", "2024-03-05 10:35", [(1, "Não", "PT"), (2, "Obstrução", "MDB"), (3, "Artigo 17", "PL")], encerrada="2024-03-05 10:50")
    # abriu depois de x-1, mas ainda não tinha encerrado às 11h00
    historico(tabelas, "x-2", "2024-03-05 10:55", [(1, "Sim", "PT")], encerrada="2024-03-05 11:05")
    assert grupos(tabelas, 4, "100-2", "H2") == {1: "Não", 2: "outro registro", 3: "outro registro", 4: "sem voto"}


def test_regra_4_ultima_e_a_que_encerrou_por_ultimo_e_nao_a_que_abriu(tabelas):
    historico(tabelas, "x-1", "2024-03-05 10:35", [(1, "Não", "PT")], encerrada="2024-03-05 10:55")
    historico(tabelas, "x-2", "2024-03-05 10:40", [(1, "Sim", "PT")], encerrada="2024-03-05 10:45")
    assert grupos(tabelas, 4, "100-2", "H2")[1] == "Não"


def _posicao_no_dia(tabelas, **posicoes):
    """Dá `ordem_no_dia` coerente com a abertura: `historico` copia a posição do molde."""
    t = tabelas["votacoes"]
    for id_votacao, posicao in posicoes.items():
        t.loc[t["id_votacao"] == id_votacao.replace("_", "-"), "ordem_no_dia"] = posicao


def test_regra_4_o_encerramento_manda_mais_que_a_posicao_no_dia(tabelas):
    historico(tabelas, "x-1", "2024-03-05 10:35", [(1, "Não", "PT")], encerrada="2024-03-05 10:55")
    historico(tabelas, "x-2", "2024-03-05 10:40", [(1, "Sim", "PT")], encerrada="2024-03-05 10:45")
    _posicao_no_dia(tabelas, x_1=2, x_2=3)
    assert grupos(tabelas, 4, "100-2", "H2")[1] == "Não"  # x-2 abriu depois, mas encerrou antes


def test_regra_4_no_empate_de_encerramento_vale_a_que_abriu_por_ultimo(tabelas):
    # a que abriu depois entra primeiro na tabela: a ordem das linhas não pode decidir
    historico(tabelas, "x-2", "2024-03-05 10:40", [(1, "Não", "PT")], encerrada="2024-03-05 10:55")
    historico(tabelas, "x-1", "2024-03-05 10:35", [(1, "Sim", "PT")], encerrada="2024-03-05 10:55")
    _posicao_no_dia(tabelas, x_1=2, x_2=3)
    assert grupos(tabelas, 4, "100-2", "H2")[1] == "Não"


# --- regra 5 ----------------------------------------------------------------------------


def _orientar_governo(tabelas, valor, id_votacao="100-1"):
    t = tabelas["orientacoes"]
    linha = (t["id_votacao"] == id_votacao) & (t["tipo_bancada"] == "governo")
    assert linha.sum() == 1
    t.loc[linha, "orientacao"] = valor


def test_regra_5_segue_o_governo(tabelas):
    assert grupos(tabelas, 5, "100-1", "H3") == {d: "Sim" for d in (1, 2, 3, 4)}
    _orientar_governo(tabelas, "Não")
    assert set(grupos(tabelas, 5, "100-1", "H3").values()) == {"Não"}


@pytest.mark.parametrize("valor", ["Liberado", "Obstrução", None])
def test_regra_5_outra_orientacao_nao_e_sinal(tabelas, valor):
    _orientar_governo(tabelas, valor)
    assert set(grupos(tabelas, 5, "100-1", "H3").values()) == {None}


def test_regra_5_governo_que_nao_orientou_nao_e_sinal(tabelas):
    # em 100-2 há orientação de partidos e blocos, mas nenhuma linha do Governo
    assert set(grupos(tabelas, 5, "100-2", "H3").values()) == {None}


def test_regra_5_duas_orientacoes_do_governo_em_conflito_nao_sao_sinal(tabelas):
    t = tabelas["orientacoes"]
    do_governo = t[(t["id_votacao"] == "100-1") & (t["tipo_bancada"] == "governo")]
    tabelas["orientacoes"] = pd.concat([t, do_governo.assign(orientacao="Não")], ignore_index=True)
    assert set(grupos(tabelas, 5, "100-1", "H3").values()) == {None}


# --- regra 6 ----------------------------------------------------------------------------


def test_regra_6_segue_a_orientacao_que_vale_para_o_partido(tabelas):
    # 100-1: PT e PSDB pela federação (o bloco do PSDB orientou Não), PL direto, PATRIOTA pelo bloco
    assert tabelas["orientacao_por_partido"].query("id_votacao == '100-1' and partido == 'PATRIOTA'")["via"].str.startswith("bloco").all()
    assert grupos(tabelas, 6, "100-1", "H3") == {1: "Sim", 2: "Sim", 3: "Não", 4: "Não"}


def test_regra_6_linha_propria_vence_a_federacao_e_sigla_sem_linha_nao_tem_sinal(tabelas):
    saida = grupos(tabelas, 6, "100-2", "H3")
    assert saida[1] == "Sim"  # a linha do PT diz Sim, a da federação diz Não
    assert saida[3] is None  # nenhuma linha cobre o PL


def test_regra_6_linha_propria_vazia_nao_herda_do_bloco(tabelas):
    eventos = tabelas["eventos_de_mandato"]
    eventos.loc[eventos["id_deputado"] == 2, "partido"] = "PSDB"
    assert grupos(tabelas, 6, "100-2", "H3")[2] is None  # o bloco do PSDB orientou Não


@pytest.mark.parametrize("valor", ["Liberado", "Obstrução"])
def test_regra_6_orientacao_que_nao_e_sim_nem_nao_nao_e_sinal(tabelas, valor):
    t = tabelas["orientacao_por_partido"]
    t.loc[(t["id_votacao"] == "100-1") & (t["partido"] == "PL"), "orientacao"] = valor
    assert grupos(tabelas, 6, "100-1", "H3") == {1: "Sim", 2: "Sim", 3: None, 4: "Não"}


# --- regra 7 ----------------------------------------------------------------------------

ALINHADO, NAO_ALINHADO, OUTRO = "deputado de partido alinhado", "deputado de partido não alinhado", "outro ou desconhecido"


def _autoria(tabelas, proposicao=100, ordem=1, **valores):
    """Muda a linha de autoria de uma proposição. Na base mínima o autor da 100 é o deputado 1, do PT."""
    t = tabelas["autores_de_proposicao"]
    linha = (t["id_proposicao"] == proposicao) & (t["ordem_assinatura"] == ordem)
    assert linha.sum() == 1
    for coluna, valor in valores.items():
        t.loc[linha, coluna] = valor


def _origem(tabelas, id_votacao="100-1", horizonte="H1"):
    """A origem no grupo do deputado 1, cujo partido precisa ter alinhamento."""
    return grupos(tabelas, 7, id_votacao, horizonte)[1].split(" | ")[1].removeprefix("autor: ")


def test_regra_7_alinhamento_conferido_a_mao(tabelas):
    alinhar(tabelas, "a", 15, 5, partido="PT")  # 75%
    alinhar(tabelas, "b", 3, 17, partido="PL")  # 15%
    alinhar(tabelas, "c", 19, 0, partido="PSDB")  # 19 votos: falta um
    # 1 PT, 2 PSDB (na véspera), 3 PL, 4 PATRIOTA (sem nenhum voto)
    assert grupos(tabelas, 7, "100-1", "H1") == {1: f"alinhamento 70-80% | autor: {ALINHADO}", 2: None, 3: f"alinhamento 10-20% | autor: {ALINHADO}", 4: None}


def test_regra_7_minimo_so_conta_sim_e_nao_com_orientacao_sim_ou_nao(tabelas):
    alinhar(tabelas, "a", 19, 0)
    historico(tabelas, "obstrucao", "2023-09-01 10:00", [(77, "Obstrução", "PT")])
    orientar(tabelas, "obstrucao", "Sim")
    for nome, valor in (("liberado", "Liberado"), ("vazia", None)):
        historico(tabelas, nome, "2023-09-02 10:00", [(77, "Sim", "PT")])
        orientar(tabelas, nome, valor)
    historico(tabelas, "sem-governo", "2023-09-03 10:00", [(77, "Sim", "PT")])
    assert grupos(tabelas, 7, "100-1", "H1")[1] is None
    historico(tabelas, "vigesimo", "2023-09-04 10:00", [(77, "Não", "PT")])
    orientar(tabelas, "vigesimo", "Sim")
    assert grupos(tabelas, 7, "100-1", "H1")[1].startswith("alinhamento 90-100% ")  # 19 de 20


def test_regra_7_so_a_orientacao_do_governo_conta(tabelas):
    alinhar(tabelas, "a", 20, 0)
    t = tabelas["orientacoes"]
    t.loc[t["id_votacao"].str.startswith("a-"), "tipo_bancada"] = "maioria"
    assert grupos(tabelas, 7, "100-1", "H1")[1] is None


def test_regra_7_troca_de_mandato_zera_o_historico(tabelas):
    alinhar(tabelas, "velho", 0, 30, inicio="2022-12-02 10:00")  # de 02/12/2022 a 31/12/2022
    assert tabelas["votacoes"].query("id_votacao == 'velho-29'")["data"].iloc[0] == H("2022-12-31")
    assert grupos(tabelas, 7, "100-1", "H1")[1] is None
    alinhar(tabelas, "novo", 20, 0, inicio="2023-01-01 10:00")  # o primeiro dia do mandato já conta
    assert grupos(tabelas, 7, "100-1", "H1")[1].startswith("alinhamento 90-100% ")


def test_mandato_em_curso_e_dia_sem_mandato():
    assert regras.mandato_em(H("2022-12-31")) == (H("2019-01-01"), H("2022-12-31"))
    assert regras.mandato_em(H("2023-01-01")) == (H("2023-01-01"), H("2026-12-31"))
    with pytest.raises(ValueError, match="mandato"):
        regras.mandato_em(H("2018-12-31"))


def test_regra_7_deputado_sem_partido_nao_tem_sinal(tabelas):
    alinhar(tabelas, "a", 20, 0, partido="S.PART.")
    eventos = tabelas["eventos_de_mandato"]
    eventos.loc[eventos["id_deputado"] == 1, "partido"] = "S.PART."
    assert grupos(tabelas, 7, "100-1", "H1")[1] is None


def test_regra_7_segue_o_partido_atual(tabelas):
    alinhar(tabelas, "a", 20, 0, partido="MDB")
    assert grupos(tabelas, 7, "100-2", "H1")[2] is None  # na véspera o deputado 2 ainda é do PSDB
    assert grupos(tabelas, 7, "100-2", "H2")[2].startswith("alinhamento 90-100% ")


@pytest.mark.parametrize("iguais, diferentes, esperada", [(15, 5, ALINHADO), (10, 10, ALINHADO), (9, 11, NAO_ALINHADO), (3, 17, NAO_ALINHADO), (19, 0, OUTRO)])
def test_regra_7_origem_em_deputado_depende_do_partido_do_autor(tabelas, iguais, diferentes, esperada):
    alinhar(tabelas, "a", 20, 0)  # dá sinal ao deputado 1
    alinhar(tabelas, "b", iguais, diferentes, partido="PL")
    _autoria(tabelas, partido="PL")
    assert _origem(tabelas) == esperada


@pytest.mark.parametrize(
    "mudanca, esperada",
    [
        ({"tipo_autor": "Órgão do Poder Executivo", "id_deputado": None, "partido": None}, "Executivo"),
        ({"tipo_autor": "Senador(a)", "id_deputado": None}, OUTRO),  # do PT, que é alinhado: o que conta é não ser deputado
        ({"tipo_autor": "COMISSÃO PERMANENTE", "id_deputado": None, "partido": None}, OUTRO),
        ({"partido": None}, OUTRO),
        ({"partido": "S.PART."}, OUTRO),
        ({"partido": "PFL"}, OUTRO),
    ],
)
def test_regra_7_origem_de_cada_tipo_de_autor(tabelas, mudanca, esperada):
    alinhar(tabelas, "a", 20, 0)
    alinhar(tabelas, "b", 20, 0, partido="S.PART.")
    _autoria(tabelas, **mudanca)
    assert _origem(tabelas) == esperada


def test_regra_7_vale_o_primeiro_autor(tabelas):
    alinhar(tabelas, "a", 20, 0)
    _autoria(tabelas, ordem=2, tipo_autor="Órgão do Poder Executivo")
    # a ordem das linhas na tabela não decide
    tabelas["autores_de_proposicao"] = tabelas["autores_de_proposicao"].iloc[::-1].reset_index(drop=True)
    assert _origem(tabelas) == ALINHADO
    # sem a linha do primeiro signatário, o coautor não ocupa o lugar dele
    t = tabelas["autores_de_proposicao"]
    tabelas["autores_de_proposicao"] = t[~((t["id_proposicao"] == 100) & (t["ordem_assinatura"] == 1))]
    assert _origem(tabelas) == OUTRO


def test_regra_7_proposicao_sem_autor_publico_ou_votacao_sem_proposicao(tabelas):
    alinhar(tabelas, "a", 20, 0)
    _autoria(tabelas, publico_em=H("2024-03-05 10:30"))  # entre a véspera e a abertura de 100-2
    assert _origem(tabelas, "100-2", "H1") == OUTRO
    assert _origem(tabelas, "100-2", "H2") == ALINHADO
    tabelas["votacoes"]["id_proposicao"] = tabelas["votacoes"]["id_proposicao"].mask(tabelas["votacoes"]["id_votacao"] == "100-2")
    assert _origem(tabelas, "100-2", "H2") == OUTRO


@pytest.mark.parametrize("objeto", ["texto_base", "emenda", "destaque", "requerimento", "outro", "nao_identificado"])
def test_regra_7_objeto_so_de_h2_em_diante(tabelas, objeto):
    alinhar(tabelas, "a", 20, 0)
    t = tabelas["objeto_previo"]
    t.loc[t["id_votacao"] == "100-1", "grupo_do_objeto"] = objeto
    assert "objeto" not in grupos(tabelas, 7, "100-1", "H1")[1]
    for horizonte in ("H2", "H3"):
        assert grupos(tabelas, 7, "100-1", horizonte)[1] == f"alinhamento 90-100% | autor: {ALINHADO} | objeto: {objeto}"


def test_regra_7_objeto_com_evidencia_posterior_ao_corte_nao_e_identificado(tabelas):
    alinhar(tabelas, "a", 20, 0)
    t = tabelas["objeto_previo"]
    t.loc[t["id_votacao"] == "100-1", ["grupo_do_objeto", "evidencia_em"]] = ["destaque", H("2024-03-05 10:00")]
    assert grupos(tabelas, 7, "100-1", "H2")[1].endswith("objeto: nao_identificado")


def test_regra_7_em_h3_nao_usa_a_orientacao_da_propria_votacao(tabelas, monkeypatch):
    alinhar(tabelas, "a", 19, 0)
    # com a orientação de 100-1 o PT só chegaria a 20 votos depois de ela encerrar
    assert grupos(tabelas, 7, "100-1", "H3")[1] is None
    assert grupos(tabelas, 7, "100-2", "H3")[1].startswith("alinhamento 90-100% ")

    def proibida(self):
        raise AssertionError("a regra 7 leu a orientação da própria votação")

    monkeypatch.setattr(tempo.Visao, "orientacoes_da_votacao", proibida)
    monkeypatch.setattr(tempo.Visao, "orientacao_por_partido_da_votacao", proibida)
    assert grupos(tabelas, 7, "100-2", "H3") == grupos(tabelas, 7, "100-2", "H2")


# --- regra 8 ----------------------------------------------------------------------------


def test_regra_8_cruza_a_orientacao_com_a_faixa_da_afinidade(tabelas):
    # Na 100-1 o Governo orientou Sim e o PL, Não. Valem Sim para o 1 e o 2, Não para o 3 e o 4.
    concordar(tabelas, "a", "GOV.", 20, 20, deputado=1, tipo="governo")  # peso 0,5 a favor de Sim: 1
    concordar(tabelas, "b", "GOV.", 15, 20, deputado=2, tipo="governo")  # peso 0,25 a favor de Sim...
    concordar(tabelas, "c", "PL", 15, 20, deputado=2)  # ...e 0,25 a favor de Não: 0
    concordar(tabelas, "d", "GOV.", 0, 20, deputado=3, tipo="governo")  # peso -0,5 em quem orientou Sim: -1
    concordar(tabelas, "e", "GOV.", 19, 19, deputado=4, tipo="governo")  # falta um voto em comum
    assert grupos(tabelas, 8, "100-1", "H3") == {
        1: "orientação: Sim | afinidade: 0,8 a 1,0",
        2: "orientação: Sim | afinidade: 0,0 a 0,2",
        3: "orientação: Não | afinidade: -1,0 a -0,8",
        4: None,
    }


@pytest.mark.parametrize("valor", ["Liberado", "Obstrução", None])
def test_regra_8_sem_direcao_e_um_grupo_e_nao_falta_de_sinal(tabelas, valor):
    concordar(tabelas, "a", "GOV.", 20, 20, deputado=3, tipo="governo")
    t = tabelas["orientacao_por_partido"]
    t.loc[(t["id_votacao"] == "100-1") & (t["partido"] == "PL"), "orientacao"] = valor
    assert grupos(tabelas, 6, "100-1", "H3")[3] is None
    assert grupos(tabelas, 8, "100-1", "H3")[3] == "orientação: sem direção | afinidade: 0,8 a 1,0"


def test_regra_8_deputado_sem_partido_fica_sem_direcao(tabelas):
    concordar(tabelas, "a", "GOV.", 20, 20, deputado=1, tipo="governo")
    eventos = tabelas["eventos_de_mandato"]
    eventos.loc[eventos["id_deputado"] == 1, "partido"] = "S.PART."
    assert grupos(tabelas, 8, "100-1", "H3")[1] == "orientação: sem direção | afinidade: 0,8 a 1,0"


def test_regra_8_sem_bancada_que_oriente_sim_ou_nao_nao_tem_sinal(tabelas):
    concordar(tabelas, "a", "GOV.", 20, 20, deputado=1, tipo="governo")
    assert grupos(tabelas, 8, "100-1", "H3")[1] is not None
    t = tabelas["orientacoes"]
    t.loc[t["id_votacao"] == "100-1", "orientacao"] = "Liberado"
    assert set(grupos(tabelas, 8, "100-1", "H3").values()) == {None}


def test_regra_8_troca_de_mandato_zera_a_afinidade(tabelas):
    alinhar(tabelas, "velho", 30, 0, deputado=1, inicio="2022-12-02 10:00")  # até 31/12/2022
    assert grupos(tabelas, 8, "100-1", "H3")[1] is None
    alinhar(tabelas, "novo", 0, 20, deputado=1, inicio="2023-01-01 10:00")
    assert grupos(tabelas, 8, "100-1", "H3")[1] == "orientação: Sim | afinidade: -1,0 a -0,8"


@pytest.mark.parametrize(
    "afinidade, esperada",
    [
        (-1.0, "-1,0 a -0,8"),
        (-0.8, "-0,8 a -0,6"),  # (-0,8 + 1) x 5 dá 0,9999999999999998 em ponto flutuante
        (-0.6, "-0,6 a -0,4"),
        (-0.4, "-0,4 a -0,2"),
        (-0.2, "-0,2 a 0,0"),
        (-0.0001, "-0,2 a 0,0"),
        (0.0, "0,0 a 0,2"),
        (0.1999, "0,0 a 0,2"),
        (0.2, "0,2 a 0,4"),
        (0.4, "0,4 a 0,6"),
        (0.6, "0,6 a 0,8"),
        (0.7999, "0,6 a 0,8"),
        (0.8, "0,8 a 1,0"),
        (1.0, "0,8 a 1,0"),
        (math.nan, None),
    ],
)
def test_faixa_da_afinidade(afinidade, esperada):
    assert regras.faixa_da_afinidade(afinidade) == esperada


def test_sao_dez_faixas_iguais_de_afinidade():
    contagem = pd.Series([regras.faixa_da_afinidade(i / 1000) for i in range(-1000, 1000)]).value_counts()
    assert len(contagem) == previsao.FAIXAS_DA_AFINIDADE == 10 and set(contagem) == {200}


def test_a_afinidade_da_regra_8_e_a_variavel_do_contrato(com_bancadas):
    # pela tabela que os modelos leem, calculada pelo caminho rápido, em toda votação da base
    tabela = variaveis.construir(tempo.Base(com_bancadas), "H3")
    vistos = set()
    for id_votacao, linhas in tabela.groupby("id_votacao"):
        visao = tempo.Base(com_bancadas).visao(id_votacao, "H3")
        afinidade = linhas.set_index("id_deputado")["afinidade"]
        pd.testing.assert_series_equal(variaveis.afinidade_da_visao(visao), afinidade, check_exact=True)
        esperado = []
        for orientacao, valor in zip(linhas["orientacao_do_partido"], linhas["afinidade"]):
            baixo = max((k for k in range(-10, 10, 2) if valor >= k / 10 - 1e-9), default=None)
            faixa = baixo is not None and f"{baixo / 10:.1f} a {baixo / 10 + 0.2:.1f}".replace(".", ",").replace("a -0,0", "a 0,0")
            esperado.append(f"orientação: {orientacao if orientacao in ('Sim', 'Não') else 'sem direção'} | afinidade: {faixa}" if faixa else None)
        assert POR_NUMERO[8].grupos(visao).tolist() == esperado
        vistos |= set(esperado)
    assert None in vistos and len(vistos) >= 7  # a comparação passa por faixas e orientações diferentes


def test_o_voto_da_propria_votacao_nao_muda_o_grupo_da_regra_8(com_bancadas):
    antes = {i: grupos(com_bancadas, 8, i, "H3") for i in ("100-1", "100-2")}
    for id_votacao, esperado in antes.items():
        assert esperado[1] and esperado[3]
        mudadas = {nome: t.copy() for nome, t in com_bancadas.items()}
        votos = mudadas["votos"]
        proprios = votos["id_votacao"] == id_votacao
        assert proprios.any()
        for coluna in ("voto", "escolha"):
            votos.loc[proprios, coluna] = votos.loc[proprios, coluna].map({"Sim": "Não", "Não": "Sim"})
        assert grupos(mudadas, 8, id_votacao, "H3") == esperado
        # a orientação da própria votação, sim, é entrada
        t = mudadas["orientacoes"]
        t.loc[t["id_votacao"] == id_votacao, "orientacao"] = t.loc[t["id_votacao"] == id_votacao, "orientacao"].map({"Sim": "Não", "Não": "Sim"})
        assert grupos(mudadas, 8, id_votacao, "H3") != esperado


@pytest.mark.parametrize("primeiro, segundo", [("regras", "variaveis"), ("variaveis", "regras")])
def test_regras_e_variaveis_importam_em_qualquer_ordem(primeiro, segundo):
    subprocess.run([sys.executable, "-c", f"import lab.{primeiro}, lab.{segundo}"], check=True)


# --- vazamento --------------------------------------------------------------------------


@pytest.fixture()
def com_passado(tabelas):
    """Passado com 20 votos ou mais e votações futuras, para o veneno ter o que mudar em toda regra."""
    tipo = tabelas["votacoes"].set_index("id_votacao").loc["100-2", "tipo_proposicao"]
    muitas(tabelas, "a", 15, 5, deputado=1, partido="PT", tipo=tipo)
    muitas(tabelas, "b", 4, 18, deputado=3, partido="PL", tipo=tipo)
    for i in range(12):
        dia = H("2024-04-01 10:00") + pd.Timedelta(days=i)
        historico(tabelas, f"f-{i}", str(dia), [(1, "Não", "PT"), (3, "Sim", "PL")], tipo)
    historico(tabelas, "f-dia", "2024-03-05 12:00", [(1, "Não", "PT"), (3, "Não", "PL")], tipo)
    # orientação do Governo no passado e no futuro, para a regra 7 ter sinal e o que ler de proibido
    for id_votacao in tabelas["votacoes"]["id_votacao"]:
        if id_votacao[:2] in ("a-", "b-", "f-"):
            orientar(tabelas, id_votacao, "Sim")
    return tabelas


@pytest.fixture()
def com_bancadas(com_passado):
    """O mesmo passado, com PT e PL orientando: dá à regra 8 sinal nas três votações da base e faixas variadas."""
    for n, id_votacao in enumerate(i for i in com_passado["votacoes"]["id_votacao"] if i[:2] in ("a-", "b-", "f-")):
        bancada(com_passado, id_votacao, "PL", "Sim" if n % 6 else "Não")
        bancada(com_passado, id_votacao, "PT", "Sim" if n % 4 else "Não")
    return com_passado


@pytest.mark.parametrize("horizonte, numero", PERMITIDOS)
def test_regra_nao_le_o_futuro(com_passado, horizonte, numero):
    for id_votacao in ("100-1", "100-2", "100-9"):
        assert vazamento.conferir(com_passado, id_votacao, horizonte, POR_NUMERO[numero].grupos), id_votacao


@pytest.mark.parametrize("id_votacao", ["100-1", "100-2", "100-9"])
def test_a_regra_8_nao_le_o_futuro_e_tem_sinal(com_bancadas, id_votacao):
    saida = grupos(com_bancadas, 8, id_votacao, "H3")
    assert saida[1] and saida[3]
    assert vazamento.conferir(com_bancadas, id_votacao, "H3", POR_NUMERO[8].grupos)


class _FimDosTempos:
    """Trapaça: a mesma visão, mas com as tabelas inteiras."""

    def __init__(self, visao):
        self._visao = visao

    def __getattr__(self, nome):
        return getattr(self._visao, nome)

    def tabela(self, nome):
        return self._visao._base._tabelas[nome]


@pytest.mark.parametrize("horizonte", tempo.HORIZONTES)
def test_a_regra_7_tem_sinal_no_teste_de_vazamento(com_passado, horizonte):
    # sem isto o teste acima poderia passar por a regra não responder a ninguém
    for id_votacao in ("100-1", "100-2", "100-9"):
        saida = grupos(com_passado, 7, id_votacao, horizonte)
        assert saida[1] and saida[3]


@pytest.mark.parametrize("numero", [2, 3, 4, 7])
def test_o_teste_de_vazamento_pega_a_regra_que_le_a_tabela_inteira(com_passado, numero):
    trapaca = lambda visao: POR_NUMERO[numero].grupos(_FimDosTempos(visao))
    assert not vazamento.conferir(com_passado, "100-2", "H2", trapaca)


class _FimDosTemposCoerente(_FimDosTempos):
    """A mesma trapaça, só com linhas de votação que está no catálogo: o veneno apaga metade de cada tabela."""

    def tabela(self, nome):
        t = super().tabela(nome)
        return t[t["id_votacao"].isin(super().tabela("votacoes")["id_votacao"])] if "id_votacao" in t else t


def test_o_teste_de_vazamento_pega_a_regra_8_que_le_a_tabela_inteira(com_bancadas):
    trapaca = lambda visao: POR_NUMERO[8].grupos(_FimDosTemposCoerente(visao))
    assert not vazamento.conferir(com_bancadas, "100-1", "H3", trapaca)
