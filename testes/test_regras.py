"""As seis regras simples, conferidas à mão sobre a base sintética.

Votações elegíveis da base mínima: 100-1 (10h00 a 10h30 de 05/03/2024),
100-2 (11h00 a 11h35 do mesmo dia) e 100-9 (11/02/2025).

Votos: 100-1: 1 Sim, 2 Sim, 3 Não. 100-2: 1 Sim, 2 Não, 3 Não, 4 Obstrução.
Partidos na abertura de 100-2: 1 PT, 2 MDB (trocou às 10h40), 3 PL, 4 PATRIOTA.
"""
import pandas as pd
import pytest

from lab import previsao, regras, tempo, vazamento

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


def grupos(tabelas, numero: int, id_votacao: str, horizonte: str) -> dict:
    return POR_NUMERO[numero].grupos(tempo.Base(tabelas).visao(id_votacao, horizonte)).to_dict()


# --- contrato ---------------------------------------------------------------------------


def test_sao_seis_e_o_horizonte_minimo_bate_com_o_contrato():
    assert [r.numero for r in regras.REGRAS] == [1, 2, 3, 4, 5, 6]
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


@pytest.mark.parametrize("horizonte, numero", [("H1", 4), ("H1", 5), ("H2", 5), ("H1", 6), ("H2", 6)])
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
    return tabelas


@pytest.mark.parametrize("horizonte, numero", PERMITIDOS)
def test_regra_nao_le_o_futuro(com_passado, horizonte, numero):
    for id_votacao in ("100-1", "100-2", "100-9"):
        assert vazamento.conferir(com_passado, id_votacao, horizonte, POR_NUMERO[numero].grupos), id_votacao


class _FimDosTempos:
    """Trapaça: a mesma visão, mas com as tabelas inteiras."""

    def __init__(self, visao):
        self._visao = visao

    def __getattr__(self, nome):
        return getattr(self._visao, nome)

    def tabela(self, nome):
        return self._visao._base._tabelas[nome]


@pytest.mark.parametrize("numero", [2, 3, 4])
def test_o_teste_de_vazamento_pega_a_regra_que_le_a_tabela_inteira(com_passado, numero):
    trapaca = lambda visao: POR_NUMERO[numero].grupos(_FimDosTempos(visao))
    assert not vazamento.conferir(com_passado, "100-2", "H2", trapaca)
