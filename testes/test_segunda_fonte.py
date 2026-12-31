"""Interpretadores da segunda fonte, com amostras embutidas. Não usa rede."""
import inspect
import json
from http.client import IncompleteRead

import pandas as pd
import pytest

from lab import contratos, fontes
from lab import segunda_fonte as sf

@pytest.fixture(autouse=True)
def _captura_com_a_prova(_captura_padrao):
    """Uma captura de janeiro de 2027, em que já há arquivo do período lacrado."""
    fontes.definir_captura("2027-01-05")


SESSAO = """
<select id="dropDownReunioes" name="itemVotacao">
  <option value="8936">PL   Nº 2788/2019 - SUBSTITUTIVO DA CCJ (Nominal)</option>
  <option value="8937">PL   Nº 18/2019 - DTQ. 3 (Simbólica)</option>
  <option value="33378"selected='selected'>PL 5977/19 - Req Ret Pauta  (nominal)</option>
  <option value="33378">PL 5977/19 - Req Ret Pauta  (nominal)</option>
  <option value="33369">MPV 960/20 - Substitutivo</option>
</select><select><option value="1">Outro (Nominal)</option></select>
"""


def pagina_do_painel(data="25/06/2019"):
    return f"""
<script>var x = ['Sim', 999];</script>
<p>Início da votação:&nbsp;<b>{data} 20:13</b></p><p>Encerramento da votação: {data} 20:42</p>
<h3>Resultado da votação</h3><ul><li>Sim: <b>2</b></li><li>Não: <b>1</b></li><li>Abstenção: 1</li><li>Art. 17: 1</li></ul>
<strong>Orientação</strong> <table><tr><th width="50%">Bl MdbPsdRepPode (REPUBLICANOS):</th> <td>Sim            </td></tr>
<tr><th width="50%">Repr.NOVO:</th> <td>               </td></tr></table>
<div id="listagem"><table>
<tr><th>Parlamentar</th><th>UF</th><th>Voto</th></tr>
<tr><th colspan="3">Avante</th></tr>
<tr><td> Fulano&nbsp;de Tal </td><td>MG</td><td>Sim</td></tr>
<tr><td> Beltrana </td><td>RJ</td><td>Não</td></tr>
<tr><td align="right" colspan="3"><strong>Total Avante: 2</strong></td></tr>
<tr><th colspan="3">Solidaried</th></tr>
<tr><td>Sicrano</td><td>BA</td><td>Sim</td></tr>
<tr><td>CoronelChrisóstom</td><td>RO</td><td>Art. 17</td></tr>
<tr><td>Átila Lira</td><td>PI</td><td>Abstenção</td></tr>
</table></div></html>"""


def pagina_do_portal(data="26/08/2020"):
    return f"""
<p>Votação iniciada em:{data} 21:49:58 - Votação encerrada em:{data} 21:58:00</p>
<ul class="painelVotos"><li class="sim"><span class="label" style="color:gray;">Sim</span> <span
 class="qtd">1</span></li>
<li class="nao"><span class="label" style="color:gray;">Não</span> <span
 class="qtd">1</span></li></ul>
<ul><li><span class="lideranca">PT</span><span class="voto nao">Não</span></li>
<li><span class="lideranca">PV</span></li></ul>
<li><span class="nome" style="font-weight: bold;">Fulano de Tal   </span><span class="nomePartido">(PL-MG)</span>
 <span class="votou">-votou<span class="voto sim">Sim</span></span></li>
<li><span class="nome">Ausente</span><span class="nomePartido">(PT-SP)</span></li>
<li><span class="nome">Beltrana</span><span class="nomePartido">(PSL-RJ)</span>
 <span class="votou">-votou<span class="voto nao">Não</span></span></li>
<li><span class="nome">Sicrano</span><span class="nomePartido">(PP-BA)</span>
 <span class="votou">-votou<span class="voto">Presidente</span></span></li></html>"""


def votacao_xml(data, voto="Sim            "):
    return f"""<Votacao Resumo="" Data="{data}" Hora="20:13" ObjVotacao="SUBSTITUTIVO" codSessao="1" nomeProposicao="PL 1/2019">
<votos><Deputado Nome="Fulano" ideCadastro="10" Partido="PRB       " UF="MG" Voto="{voto}" />
<Deputado Nome="Beltrana" ideCadastro="11" Partido="PT        " UF="RJ" Voto="-" /></votos></Votacao>"""


CADASTRO = pd.DataFrame(
    [
        ("Fulano de Tal", "MG", "56", "10"),
        ("Beltrana", "RJ", "56", "11"),
        ("Sicrano", "BA", "56", "12"),
        ("Átila Lira", "PI", "56", "20"),
        ("Átila Lira", "PI", "57", "21"),
        ("Homônimo", "SP", "56", "30"),
        ("Homônimo", "SP", "56", "31"),
    ],
    columns=["deputado_nome", "deputado_siglaUf", "deputado_idLegislatura", "deputado_id"],
)


def test_lista_da_sessao_traz_so_nominais_sem_repetir():
    itens = sf.itens_do_evento(SESSAO)
    assert [(i["item"], i["sistema"]) for i in itens] == [("8936", "painel"), ("33378", "portal")]
    assert itens[0]["titulo"] == "PL Nº 2788/2019 - SUBSTITUTIVO DA CCJ"
    assert sf.itens_do_evento("<p>Página não encontrada</p>") == []


def test_painel_le_horario_placar_partido_e_votos():
    v = sf.interpretar_painel(pagina_do_painel())
    assert (v["inicio"], v["fim"]) == (pd.Timestamp("2019-06-25 20:13"), pd.Timestamp("2019-06-25 20:42"))
    assert (v["sim"], v["nao"], len(v["votos"])) == (2, 1, 5)
    assert v["votos"][0] == {"nome": "Fulano de Tal", "partido_bruto": "Avante", "uf": "MG", "voto_bruto": "Sim"}
    assert v["votos"][2]["partido_bruto"] == "Solidaried"
    assert sf.interpretar_painel("<html><p>Lista de Votantes</p></html>") is None


def test_portal_ignora_quem_nao_votou_e_a_orientacao_das_bancadas():
    v = sf.interpretar_portal(pagina_do_portal())
    assert [(x["nome"], x["partido_bruto"], x["uf"], x["voto_bruto"]) for x in v["votos"]] == [
        ("Fulano de Tal", "PL", "MG", "Sim"),
        ("Beltrana", "PSL", "RJ", "Não"),
        ("Sicrano", "PP", "BA", "Presidente"),
    ]
    assert (v["sim"], v["nao"]) == (1, 1)
    assert sf.interpretar_portal("<p>sem votação</p>") is None


def test_periodo_lacrado_e_descartado_por_todos_os_interpretadores():
    assert sf.interpretar_painel(pagina_do_painel("01/01/2027")) is None
    assert sf.interpretar_portal(pagina_do_portal("16/01/2027")) is None
    xml = f"<proposicao><Votacoes>{votacao_xml('16/1/2027')}{votacao_xml('31/12/2026')}</Votacoes></proposicao>"
    lidas = sf.interpretar_sitcamara(xml)
    assert [l["inicio"] for l in lidas] == [pd.Timestamp("2026-12-31 20:13")]


def test_sitcamara_traz_id_e_descarta_ausente():
    (v,) = sf.interpretar_sitcamara(f"<proposicao><Votacoes>{votacao_xml('25/6/2019')}</Votacoes></proposicao>")
    assert v["votos"] == [{"nome": "Fulano", "id_deputado": 10, "partido_bruto": "PRB", "uf": "MG", "voto_bruto": "Sim"}]


def test_nomes_homonimos_e_grafias():
    nomes = sf.cadastro_de_nomes(CADASTRO)
    assert sf.id_do_nome("Átila Lira", "PI", 56, nomes) == 20
    assert sf.id_do_nome("Átila Lira", "PI", 57, nomes) == 21
    assert sf.id_do_nome("FulanodeTal", "MG", 56, nomes) == 10
    assert sf.id_do_nome("Fulano de Tal", "MG", 57, nomes) == 10  # nome de uma pessoa só
    assert sf.id_do_nome("Homônimo", "SP", 56, nomes) is None
    assert sf.id_do_nome("CoronelChrisóstom", "RO", 56, nomes) == sf.GRAFIAS[("CORONELCHRISOSTOM", "RO")]


def test_grafia_desconhecida_ganha_id_por_eliminacao():
    nomes = sf.cadastro_de_nomes(CADASTRO)
    fonte = [("Fulano de Tal", "MG"), ("Bel Santos", "RJ")]
    base = {10: "MG", 99: "RJ"}
    assert sf.completar_nomes(nomes, [(56, fonte, base)] * 2)[("BELSANTOS", "RJ", 56)] == 99
    assert ("BELSANTOS", "RJ", 56) not in sf.completar_nomes(nomes, [(56, fonte, base)])  # uma vez só não basta
    dois = {**base, 98: "RJ"}
    assert ("BELSANTOS", "RJ", 56) not in sf.completar_nomes(nomes, [(56, fonte, dois)] * 3)


def candidata(item, fim, sim, nao, abertos=()):
    return {"item": item, "fim": pd.Timestamp(fim), "placar": (sim, nao), "abertos": frozenset(abertos)}


VOTOS = frozenset({(1, "Sim"), (2, "Não")})


@pytest.mark.parametrize(
    "candidatas, esperado",
    [
        ([candidata("a", "2020-01-01 20:00", 10, 5), candidata("b", "2020-01-01 19:50", 8, 7)], ("a", "certo", "placar e hora")),
        # os votos da base são de outra votação: placar e hora valem mais
        ([candidata("a", "2020-01-01 20:00", 10, 5), candidata("b", "2020-01-01 19:50", 8, 7, VOTOS)], ("a", "certo", "placar e hora")),
        ([candidata("a", "2020-01-01 20:00", 10, 6, VOTOS), candidata("b", "2020-01-01 19:52", 8, 7)], ("a", "certo", "votos e hora")),
        ([candidata("a", "2020-01-01 18:00", 10, 5, VOTOS)], ("a", "certo", "placar e votos")),
        ([candidata("a", "2020-01-01 18:00", 10, 5)], ("a", "provável", "só o placar")),
        ([candidata("a", "2020-01-01 18:00", 1, 1, VOTOS)], ("a", "provável", "só os votos")),
        ([candidata("a", "2020-01-01 20:00", 1, 2)], (None, "sem par", None)),
        ([candidata("a", "2020-01-01 20:00", 10, 5), candidata("b", "2020-01-01 19:58", 10, 5)], (None, "sem par", None)),
        ([], (None, "sem par", None)),
    ],
)
def test_casar_diz_o_grau_e_o_criterio(candidatas, esperado):
    achada, grau, criterio = sf.casar(pd.Timestamp("2020-01-01 20:01"), (10, 5), VOTOS, candidatas)
    assert (achada and achada["item"], grau) == esperado[:2]
    assert esperado[2] is None or criterio == esperado[2]
    assert grau in sf.GRAUS


# --------------------------------------------------------------------------
# construir: uma base pequena com um caso de cada tipo
# --------------------------------------------------------------------------

DEPUTADOS = {i: f"Deputado {chr(65 + i // 26)}{chr(65 + i % 26)}" for i in range(20)}


def linha_da_fonte(data, evento, item, fim, votos, orientacoes=(), sistema="painel"):
    contagem = [sum(v == x for v in votos.values()) for x in ("Sim", "Não")]
    return {
        "data": data, "evento": evento, "item": str(item), "sistema": sistema, "titulo": "PL Nº 1/2020 - X",
        "inicio": f"{data}T{fim[:3]}00:00", "fim": f"{data}T{fim}:00", "sim": contagem[0], "nao": contagem[1],
        "votos": sorted([DEPUTADOS[d], "PT", "SP", v] for d, v in votos.items()),
        "orientacoes": [list(o) for o in orientacoes],
    }  # fmt: skip


def votos_de(sim, nao, obstrucao=0):
    valores = ["Sim"] * sim + ["Não"] * nao + ["Obstrução"] * obstrucao
    return dict(enumerate(valores))


@pytest.fixture
def base_pequena(tmp_path):
    dono, certo = votos_de(12, 3), votos_de(4, 11)
    fonte = [
        linha_da_fonte("2020-05-05", 1, 101, "19:10", dono, [("PT", "Sim")]),
        linha_da_fonte("2020-05-05", 1, 102, "20:10", certo, [("PT", "Não"), ("PV", "")]),
        linha_da_fonte("2020-05-05", 1, 103, "21:10", votos_de(9, 2)),
        linha_da_fonte("2020-05-05", 1, 104, "22:10", votos_de(8, 5, 3), [("PT", "Liberado")]),
        {**{k: v for k, v in linha_da_fonte("2020-05-05", 1, 105, "23:10", {}).items() if k in ("data", "evento", "item", "sistema", "titulo")}, "erro": "ValueError"},
        linha_da_fonte("2027-01-04", 2, 201, "19:10", votos_de(7, 7)),
    ]
    (tmp_path / sf.ARQUIVO).write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in fonte), encoding="utf-8")
    votacoes = pd.DataFrame(
        [
            ("dona", "2020-05-05", "PLEN", "1", "2020-05-05T19:11:00", "Aprovado. Sim: 12; não: 3; total: 15."),
            ("trocada", "2020-05-05", "PLEN", "1", "2020-05-05T20:11:00", "Rejeitado. Sim: 4; não: 11; total: 15."),
            ("perdida", "2020-05-05", "PLEN", "0", "2020-05-05T21:11:00", "Aprovado. Sim: 9; não: 2; total: 11."),
            ("semobstrucao", "2020-05-05", "PLEN", "1", "2020-05-05T22:11:00", "Aprovado. Sim: 8; não: 5; total: 13."),
            ("repetida", "2020-05-05", "PLEN", "1", "2020-05-05T22:12:00", "Aprovado. Sim: 8; não: 5; total: 13."),
            ("comissao", "2020-05-05", "CCJC", "9", "2020-05-05T22:12:00", "Aprovado. Sim: 8; não: 5; total: 13."),
            ("lacrada", "2027-01-04", "PLEN", "2", "2027-01-04T19:11:00", "Aprovado. Sim: 7; não: 7; total: 14."),
        ],
        columns=["id", "data", "siglaOrgao", "idEvento", "dataHoraRegistro", "descricao"],
    ).astype("string")
    votacoes["ultimaAberturaVotacao_dataHoraRegistro"] = pd.array([None] * len(votacoes), dtype="string")
    na_primaria = {"dona": dono, "trocada": dono, "semobstrucao": votos_de(8, 5)}
    votos = pd.DataFrame(
        [(i, "2020-05-05T19:00:00", voto, str(d), DEPUTADOS[d], "PT", "SP", "56") for i, por_id in na_primaria.items() for d, voto in por_id.items()]
        + [("comissao", None, "Sim", str(d), n, "PT", "SP", str(l)) for d, n in DEPUTADOS.items() for l in (56, 57)],
        columns=["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_nome", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"],
    ).astype("string")
    for ano, linhas in ((2020, [("dona", "PT", "Sim"), ("trocada", "PT", "Sim")]), (2027, [])):
        pd.DataFrame(linhas, columns=list(sf.COLUNAS_DE_ORIENTACOES)).to_csv(tmp_path / f"votacoesOrientacoes-{ano}.csv", sep=";", index=False)
    return tmp_path, votacoes, votos


def test_regra_de_troca_e_objetiva(base_pequena):
    saida = sf.construir(*base_pequena)
    c = saida["casamento"].set_index("id_votacao")
    assert c["acao"].to_dict() == {"dona": "manter", "trocada": "trocar", "perdida": "trocar", "semobstrucao": "manter", "repetida": "manter"}
    assert c.loc["repetida", "duplicada_de"] == "semobstrucao" and "duplicado" in c.loc["repetida", "motivo"]
    trocar = saida["votos_a_trocar"]
    assert list(trocar.columns) == list(sf.COLUNAS_DE_VOTOS)
    assert trocar.groupby(["idVotacao", "voto"]).size().to_dict() == {("perdida", "Não"): 2, ("perdida", "Sim"): 9, ("trocada", "Não"): 11, ("trocada", "Sim"): 4}
    assert trocar["dataHoraVoto"].isna().all()


def test_obstrucoes_e_orientacoes(base_pequena):
    saida = sf.construir(*base_pequena)
    falta = saida["votos_a_acrescentar"]
    assert falta["idVotacao"].tolist() == ["semobstrucao"] * 3 and set(falta["voto"]) == {"Obstrução"}
    o = saida["orientacoes_a_trocar"]
    assert o["idVotacao"].unique().tolist() == ["trocada"]
    assert o["siglaBancada"].tolist() == ["PT", "PV"] and o["orientacao"].isna().tolist() == [False, True]


def test_horarios_so_com_grau_certo(base_pequena):
    h = sf.construir(*base_pequena)["horarios"].set_index("id_votacao")
    assert h.loc["dona", "inicio"] == pd.Timestamp("2020-05-05 19:00") and h.loc["dona", "fim"] == pd.Timestamp("2020-05-05 19:10")


def test_nao_troca_quando_a_segunda_fonte_nao_bate_com_o_texto(base_pequena):
    pasta, votacoes, votos = base_pequena
    votacoes.loc[votacoes["id"] == "trocada", "descricao"] = "Rejeitado. Sim: 4; não: 19; total: 23."
    saida = sf.construir(pasta, votacoes, votos)
    c = saida["casamento"].set_index("id_votacao")
    assert c.loc["trocada", "acao"] == "manter" and "não é certo" in c.loc["trocada", "motivo"]


def test_sem_incluir_prova_nada_de_2027_e_lido_nem_devolvido(base_pequena):
    pasta, votacoes, votos = base_pequena
    arquivo = pasta / sf.ARQUIVO
    # a linha lacrada nem é interpretada: estragar o resto dela não muda nada
    antes = sf.construir(pasta, votacoes, votos)
    texto = arquivo.read_text(encoding="utf-8").splitlines()
    arquivo.write_text("\n".join(l if "2027-01-04" not in l else '{"data": "2027-01-04" ESTRAGADA' for l in texto) + "\n", encoding="utf-8")
    depois = sf.construir(pasta, votacoes, votos)
    for nome, tabela in antes.items():
        pd.testing.assert_frame_equal(tabela, depois[nome])
        coluna = next(c for c in ("idVotacao", "id_votacao", "id_registro") if c in tabela)
        assert "lacrada" not in set(tabela[coluna])
        assert "data" not in tabela or (tabela["data"] < contratos.LACRE_INICIO).all()


def test_com_a_prova_a_mesma_regra_vale_dos_dois_lados(base_pequena):
    dev, tudo = sf.construir(*base_pequena), sf.construir(*base_pequena, incluir_prova=True)
    assert tudo["casamento"].set_index("id_votacao").loc["lacrada", "acao"] == "trocar"
    igual = tudo["casamento"][tudo["casamento"]["data"] < contratos.LACRE_INICIO].reset_index(drop=True)
    pd.testing.assert_frame_equal(igual, dev["casamento"])


# Sobras: votações que só a segunda fonte tem


@pytest.fixture
def com_sobras(base_pequena, monkeypatch):
    """Acrescenta sobras à base pequena; o quórum cai para 10, porque só há 20 deputados."""
    monkeypatch.setattr(sf, "QUORUM", 10)
    pasta, votacoes, votos = base_pequena

    def montar(fonte=(), registros=()):
        with open(pasta / sf.ARQUIVO, "a", encoding="utf-8") as f:
            f.writelines(json.dumps(l, ensure_ascii=False) + "\n" for l in fonte)
        novos = pd.DataFrame([(i, "2020-05-05", "PLEN", "1", registro, "Aprovada a Redação Final.", abertura) for i, abertura, registro, _ in registros], columns=votacoes.columns)
        prop = [(i, *p) for i, _, _, p in registros]
        pd.DataFrame(prop, columns=["idVotacao", "proposicao_siglaTipo", "proposicao_numero", "proposicao_ano"]).to_csv(pasta / "votacoesProposicoes-2020.csv", sep=";", index=False)
        saida = sf.construir(pasta, pd.concat([votacoes, novos.astype("string")], ignore_index=True), votos)
        return saida, saida["so_na_segunda_fonte"].set_index("item")

    return montar


def sobra(item, votos, titulo="MPV Nº 7/2020 - REDAÇÃO FINAL", fim="23:40"):
    return {**linha_da_fonte("2020-05-05", 1, item, fim, votos), "titulo": titulo, "inicio": "2020-05-05T23:30:00"}


REGISTRO = ("muda", "2020-05-05T23:30:40", "2020-05-05T23:41:00", ("MPV", 7, 2020))


def test_sobra_com_registro_mudo_entra_na_base(com_sobras):
    saida, sobras = com_sobras([sobra(300, votos_de(8, 5, 2))], [REGISTRO])
    assert sobras.loc["300", "id_registro"] == "muda" and sobras.loc["300", "na_base"] and sobras.loc["300", "tem_quorum"]
    assert (sobras.loc["300", ["sim", "nao", "total"]] == [8, 5, 13]).all()
    c = saida["casamento"].set_index("id_votacao").loc["muda"]
    assert (c["grau"], c["acao"], c["criterio"]) == ("certo", "trocar", "abertura, registro e proposição")
    assert saida["votos_a_trocar"].query("idVotacao == 'muda'").groupby("voto").size().to_dict() == {"Não": 5, "Obstrução": 2, "Sim": 8}
    assert "muda" in set(saida["horarios"]["id_votacao"])


@pytest.mark.parametrize(
    "fonte, registros, com_registro",
    [
        ([sobra(300, votos_de(8, 5))], [], False),  # sem registro nenhum
        ([sobra(300, votos_de(8, 5))], [(*REGISTRO[:3], ("MPV", 8, 2020))], False),  # outra proposição
        ([sobra(300, votos_de(8, 5))], [("muda", "2020-05-05T23:20:00", *REGISTRO[2:])], False),  # abertura distante
        ([sobra(300, votos_de(8, 5))], [("muda", None, *REGISTRO[2:])], False),  # sem abertura registrada
        ([sobra(300, votos_de(8, 5))], [REGISTRO, ("outra", *REGISTRO[1:])], False),  # dois registros possíveis
        ([sobra(300, votos_de(8, 5)), sobra(301, votos_de(9, 4))], [REGISTRO], False),  # duas sobras para um registro
        ([sobra(300, votos_de(4, 3, 9))], [REGISTRO], True),  # sem quórum: obstrução não conta
        ([{**sobra(300, votos_de(8, 5)), "sim": 9}], [REGISTRO], True),  # lista não bate com o placar da página
        ([{**sobra(300, votos_de(8, 5)), "votos": [*sobra(300, votos_de(7, 5))["votos"], ["Ninguém", "PT", "AC", "Sim"]]}], [REGISTRO], True),  # nome sem id
    ],
)
def test_sobra_que_nao_entra_na_base(com_sobras, fonte, registros, com_registro):
    saida, sobras = com_sobras(fonte, registros)
    assert not sobras["na_base"].any() and (sobras.loc["300", "id_registro"] == "muda") == com_registro
    assert not {"muda", "outra"} & (set(saida["casamento"]["id_votacao"]) | set(saida["votos_a_trocar"]["idVotacao"]))


def test_contagem_das_sobras_separa_congresso_eleicao_e_quorum(com_sobras):
    fonte = [
        sobra(300, votos_de(8, 5)),
        sobra(301, votos_de(3, 2, 8), "PL Nº 9/2020 - DTQ 1"),
        sobra(302, votos_de(8, 5), "VETOS - 7/2020 (2), 8"),
        sobra(303, votos_de(8, 5), "PLN Nº 5/2020 - SUBSTITUTIVO"),
        {**sobra(304, {}, "Eleição da Mesa Diretora"), "votos": [["Deputado AA", "PT", "SP", "Eleição"]]},
    ]
    _, sobras = com_sobras(fonte, [])
    assert sobras["natureza"].to_dict() == {"105": "câmara", "300": "câmara", "301": "câmara", "302": "congresso", "303": "congresso", "304": "eleição"}
    assert sobras.loc["105", "erro"] == "ValueError" and not sobras.loc["105", "tem_quorum"]
    assert pd.isna(sobras.loc["304", "sim"])
    contagem = sf.contagem_das_sobras(sobras.reset_index())
    assert contagem == {"da_camara": 3, "recuperadas": 0, "fora_com_quorum": 1, "fora_sem_quorum": 2, "fora_com_registro": 0, "do_congresso": 2, "eleicoes": 1}


def test_sobras_do_periodo_lacrado_nao_aparecem(base_pequena):
    pasta, votacoes, votos = base_pequena
    sem_par = linha_da_fonte("2027-01-04", 2, 299, "23:10", votos_de(1, 1))
    with open(pasta / sf.ARQUIVO, "a", encoding="utf-8") as f:
        f.write(json.dumps(sem_par, ensure_ascii=False) + "\n")
    assert "299" not in set(sf.construir(pasta, votacoes, votos)["so_na_segunda_fonte"]["item"])
    assert "299" in set(sf.construir(pasta, votacoes, votos, incluir_prova=True)["so_na_segunda_fonte"]["item"])


def test_aplicar_corrige_votos_orientacoes_e_horarios(base_pequena):
    pasta, votacoes, votos = base_pequena
    saida = sf.construir(pasta, votacoes, votos)
    novos = sf.aplicar_votos(votos, saida)
    assert novos.groupby("idVotacao").size().to_dict() == {"comissao": 40, "dona": 15, "perdida": 11, "semobstrucao": 16, "trocada": 15}
    assert novos.groupby("fonte").size().to_dict() == {"dados abertos": 40 + 15 + 13, "segunda fonte": 11 + 15 + 3}
    assert not novos[novos["idVotacao"] != "comissao"].duplicated(["idVotacao", "deputado_id"]).any()
    antes = pd.DataFrame([("trocada", "PT", "Sim"), ("dona", "PT", "Sim")], columns=list(sf.COLUNAS_DE_ORIENTACOES))
    depois = sf.aplicar_orientacoes(antes, saida)
    assert depois[depois["idVotacao"] == "trocada"]["orientacao"].tolist()[0] == "Não" and len(depois) == 3
    h = pd.Timestamp
    horas = pd.DataFrame(
        {"aberta_em": [h("2020-05-05 19:11"), h("2020-05-05 22:01"), pd.NaT, h("2020-05-05 08:00")], "ultimo_voto_em": [h("2020-05-05 19:11"), h("2020-05-05 22:09"), pd.NaT, h("2020-05-05 08:00")]},
        index=["dona", "semobstrucao", "perdida", "sem par"],
    )
    certas = sf.aplicar_horarios(horas, saida)
    assert certas["aberta_em"].tolist() == [h("2020-05-05 19:00"), h("2020-05-05 22:01"), h("2020-05-05 21:00"), h("2020-05-05 08:00")]
    assert certas["ultimo_voto_em"].tolist()[:3] == [h("2020-05-05 19:10"), h("2020-05-05 22:09"), h("2020-05-05 21:10")]


# --------------------------------------------------------------------------
# coletar
# --------------------------------------------------------------------------


PAINEL_SEM_VOTACAO = "<html><p>Lista de Votantes</p>"  # o painel corta a página de número que não conhece
SESSAO_VAZIA = '<html><div class="boxMensagem info">\n Não existem votações. </div></html>'


@pytest.fixture
def site_falso(monkeypatch):
    sessoes = {
        7: ("25/06/2019", '<option value="11">PL Nº 1/2019 - A (Nominal)</option><option value="9">Eleição - B (Nominal)</option>'),
        3: ("26/08/2020", '<option value="40">PL 2/20 - C (nominal)</option>'),
        5: ("04/01/2027", '<option value="50">PL Nº 3/2026 - D (Nominal)</option>'),
    }
    ruido = iter(range(1000))

    def baixar(url, destino):
        destino.parent.mkdir(parents=True, exist_ok=True)
        if "ideVotacao=" in url:
            pagina = {"11": pagina_do_painel(), "9": PAINEL_SEM_VOTACAO, "50": pagina_do_painel("04/01/2027").replace("<td>Sim</td>", "<td>Novidade</td>", 1)}[url.split("=")[-1]]
        elif "itemVotacao" in url:
            pagina = pagina_do_portal()
        else:
            evento = int(url.split("=")[-1])
            data, opcoes = sessoes[evento]
            pagina = f'<input type="hidden" value="{evento}" name="reuniao" /><label>Data/Local: </label> {data} <select id="dropDownReunioes">{opcoes}</select></html>'
        if pagina != PAINEL_SEM_VOTACAO:
            pagina = f"<!-- {next(ruido)} -->{pagina}"
        destino.write_text(pagina, encoding="utf-8")

    monkeypatch.setattr(sf.coleta, "baixar", baixar)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)


def test_eventos_a_coletar_nao_depende_de_votacao_conhecida(tmp_path):
    plenario = "Plenário da Câmara dos Deputados"
    eventos = [(10, "Sessão Deliberativa", None), (11, "Sessão Preparatória - Eleição", None), (12, "Outro Evento", plenario), (13, "Reunião", "Anexo II"), (14, "Reunião", "Anexo II"), (15, None, None)]
    for ano, desvio in ((2024, 0), (2027, 100)):
        pd.DataFrame([(i + desvio, f"{ano}-03-03T09:00:00", tipo, local) for i, tipo, local in eventos], columns=["id", "dataHoraInicio", "descricaoTipo", "localCamara.nome"]).to_csv(tmp_path / f"eventos-{ano}.csv", sep=";", index=False)
        votacoes = [(f"{ano}-03-03", "PLEN", 14 + desvio), (f"{ano}-03-03", "CCJC", 13 + desvio), (f"{ano}-03-03", "PLEN", 0)]
        pd.DataFrame(votacoes, columns=["data", "siglaOrgao", "idEvento"]).to_csv(tmp_path / f"votacoes-{ano}.csv", sep=";", index=False)
    assert sf.eventos_a_coletar(tmp_path) == [10, 11, 12, 14]
    assert sf.eventos_a_coletar(tmp_path, incluir_prova=True) == [10, 11, 12, 14, 110, 111, 112, 114]


def test_incluir_prova_so_por_nome():
    publicas = [f for n, f in inspect.getmembers(sf, inspect.isfunction) if f.__module__ == sf.__name__ and "incluir_prova" in inspect.signature(f).parameters]
    assert len(publicas) >= 5
    for f in publicas:
        assert inspect.signature(f).parameters["incluir_prova"].kind is inspect.Parameter.KEYWORD_ONLY, f.__name__


def test_jsonl_e_deterministico_ordenado_e_nao_refeito(tmp_path, site_falso, monkeypatch):
    um = sf.coletar(tmp_path / "a", [7, 3, 5])
    dois = sf.coletar(tmp_path / "b", [5, 5, 3, 7])  # outra ordem, HTML com outro ruído
    assert um["sha256"] == dois["sha256"] and um["votacoes"] == 4 and um["bytes"] > 0
    linhas = [json.loads(l) for l in (tmp_path / "a" / sf.ARQUIVO).read_text(encoding="utf-8").splitlines()]
    assert [(l["data"], l["item"]) for l in linhas] == [("2019-06-25", "9"), ("2019-06-25", "11"), ("2020-08-26", "40"), ("2027-01-04", "50")]
    monkeypatch.setattr(sf.coleta, "baixar", lambda *a: pytest.fail("não devia baixar"))
    assert sf.coletar(tmp_path / "a", [7]) == um


def test_pagina_ilegivel_vira_linha_de_erro_sem_conteudo(tmp_path, site_falso):
    meta = sf.coletar(tmp_path, [7, 5])
    erros = {l["item"]: l["erro"] for l in map(json.loads, (tmp_path / sf.ARQUIVO).read_text(encoding="utf-8").splitlines()) if "erro" in l}
    assert erros == {"9": "página sem votação", "50": "ValueError"} and meta["paginas_com_erro"] == 2
    assert "Novidade" not in (tmp_path / sf.ARQUIVO).read_text(encoding="utf-8")


def test_conexao_cortada_e_repetida(tmp_path, monkeypatch):
    chamadas = []

    def falso(url, destino):
        chamadas.append(url)
        if len(chamadas) == 1:
            raise IncompleteRead(b"")
        destino.write_text("ok")

    monkeypatch.setattr(sf.coleta, "baixar", falso)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)
    sf._baixar("u", tmp_path / "x.html")
    assert len(chamadas) == 2 and (tmp_path / "x.html").read_text() == "ok"


# --------------------------------------------------------------------------
# Portal instável
# --------------------------------------------------------------------------


@pytest.fixture
def portal(tmp_path, monkeypatch):
    """Site com uma lista de respostas por endereço; a última se repete. Os arquivos dizem que só a sessão 7 votou."""
    votacoes = [("a", "PLEN", "7", "Aprovado."), ("b", "PLEN", "8", "Aprovado."), ("c", "CCJC", "8", "Sim: 1; não: 2")]
    pd.DataFrame(votacoes, columns=["id", "siglaOrgao", "idEvento", "descricao"]).to_csv(tmp_path / "votacoes-2019.csv", sep=";", index=False)
    pd.DataFrame({"idVotacao": ["a"]}).to_csv(tmp_path / "votacoesVotos-2019.csv", sep=";", index=False)
    pd.DataFrame([(e, "2019-06-25T09:00:00") for e in range(7, 13)], columns=["id", "dataHoraInicio"]).to_csv(tmp_path / "eventos-2019.csv", sep=";", index=False)

    class Portal:
        pasta, pedidos, respostas = tmp_path, [], {}

        def coletar(self, *eventos, **opcoes):
            return sf.coletar(tmp_path, list(eventos), **opcoes)

        def arquivos_com(self, *votacoes):
            """Troca o que os arquivos dizem: (id, sessão, descrição). Todas têm voto."""
            tabela = pd.DataFrame([(i, "2019-06-25", "PLEN", str(e), d) for i, e, d in votacoes], columns=["id", "data", "siglaOrgao", "idEvento", "descricao"])
            tabela.to_csv(tmp_path / "votacoes-2019.csv", sep=";", index=False)
            pd.DataFrame({"idVotacao": tabela["id"]}).to_csv(tmp_path / "votacoesVotos-2019.csv", sep=";", index=False)

        def linhas(self):
            return [json.loads(l) for l in (tmp_path / sf.ARQUIVO).read_text(encoding="utf-8").splitlines()]

    site = Portal()

    def baixar(url, destino):
        site.pedidos.append(url)
        fila = site.respostas[url]
        resposta = fila.pop(0) if len(fila) > 1 else fila[0]
        if isinstance(resposta, Exception):
            raise resposta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(resposta, encoding="utf-8")

    monkeypatch.setattr(sf.coleta, "baixar", baixar)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)
    return site


def lista(*itens, evento=7, data="25/06/2019"):
    opcoes = "".join(f'<option value="{i}">{titulo}</option>' for i, titulo in itens)
    return f'<html><input type="hidden" value="{evento}" name="reuniao" /><label>Data/Local: </label> {data} <select id="dropDownReunioes">{opcoes}</select></html>'


def test_situacao_da_sessao_pela_estrutura():
    assert sf.situacao_da_sessao(lista((11, "X (Nominal)"))) == "boa"
    assert sf.situacao_da_sessao(SESSAO_VAZIA) == "vazia"
    for ruim in (
        SESSAO_VAZIA.replace("</html>", ""),
        SESSAO_VAZIA.replace("Não existem votações.", "Serviço indisponível"),
        SESSAO_VAZIA.replace("</html>", '<div class="boxMensagem erro">Falha ao consultar</div></html>'),
        "<html></html>",
        lista(),
        lista((11, "X (Nominal)")).replace("Data/Local", ""),
    ):
        assert sf.situacao_da_sessao(ruim) == "instável"


def test_vazio_passageiro_em_sessao_com_votacao_e_refeito(portal):
    portal.respostas = {sf.url_portal(7): [SESSAO_VAZIA, lista((11, "PL Nº 1/2019 - A (Nominal)"))], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(7)
    assert [l["item"] for l in portal.linhas()] == ["11"] and "erro" not in portal.linhas()[0]
    assert (meta["paginas_refeitas"], meta["respostas_instaveis"], meta["votacoes"]) == (1, 0, 1)


@pytest.mark.parametrize("resposta", [SESSAO_VAZIA, lista((11, "PL Nº 1/2019 - A (Simbólica)")), "<html>erro</html>"])
def test_sessao_com_votacao_que_continua_vazia_derruba_a_coleta(portal, resposta):
    portal.respostas = {sf.url_portal(7): [resposta]}
    with pytest.raises(sf.ColetaInstavel, match="evento 7"):
        portal.coletar(7)
    assert portal.pedidos == [sf.url_portal(7)] * sf.CONFERENCIAS
    assert not (portal.pasta / sf.ARQUIVO).exists() and not list((portal.pasta / sf.SUBPASTA).glob("sessoes/*"))
    # a execução seguinte começa limpa e dá certo
    portal.respostas = {sf.url_portal(7): [lista((11, "PL Nº 1/2019 - A (Nominal)"))], sf.url_painel(11): [pagina_do_painel()]}
    assert portal.coletar(7)["votacoes"] == 1


def test_vazio_guardado_por_execucao_antiga_nao_contamina(portal):
    copia = portal.pasta / sf.SUBPASTA / "sessoes" / "7.html"
    copia.parent.mkdir(parents=True)
    copia.write_text(SESSAO_VAZIA, encoding="utf-8")
    portal.respostas = {sf.url_portal(7): [lista((11, "PL Nº 1/2019 - A (Nominal)"))], sf.url_painel(11): [pagina_do_painel()]}
    assert portal.coletar(7)["votacoes"] == 1
    assert sf.situacao_da_sessao(copia.read_text(encoding="utf-8")) == "boa"


def test_sessao_sem_votacao_nos_arquivos_confirma_o_vazio_uma_vez(portal):
    portal.respostas = {sf.url_portal(8): [SESSAO_VAZIA]}
    meta = portal.coletar(8)
    assert portal.pedidos == [sf.url_portal(8)] * 2
    assert (meta["votacoes"], meta["paginas_refeitas"], meta["respostas_instaveis"], meta["avisos"]) == (0, 0, 0, [])
    # refazer do cache não pede de novo o que já foi confirmado
    (portal.pasta / sf.ARQUIVO).unlink()
    portal.coletar(8)
    assert len(portal.pedidos) == 2


def test_vazio_falso_em_sessao_que_os_arquivos_nao_conhecem_e_refeito(portal):
    portal.respostas = {sf.url_portal(8): [SESSAO_VAZIA, lista((11, "PL Nº 1/2019 - A (Nominal)"), evento=8)], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(8)
    assert (meta["votacoes"], meta["paginas_refeitas"], meta["sessoes_so_do_portal"]) == (1, 1, {"8": 1})


def test_vazia_com_algo_variavel_e_aceita_pelo_texto_visivel(portal):
    """Um número novo a cada resposta não pode transformar toda sessão vazia em resposta instável."""
    portal.respostas = {sf.url_portal(8): [SESSAO_VAZIA.replace("<html>", f"<html><!-- {n} --><script>var x = {n};</script>") for n in range(9)]}
    meta = portal.coletar(8)
    assert len(portal.pedidos) == 3 and portal.linhas() == [] and meta["paginas_refeitas"] == 0


def test_vazia_diferente_das_outras_e_pedida_de_novo(portal):
    diferente = SESSAO_VAZIA.replace("<html>", "<html><!-- a mais -->")
    portal.respostas = {sf.url_portal(e): [SESSAO_VAZIA] for e in (8, 9, 10)}
    portal.respostas |= {sf.url_portal(11): [diferente, lista((11, "PL Nº 1/2019 - A (Nominal)"), evento=11)], sf.url_painel(11): [pagina_do_painel()]}
    portal.respostas |= {sf.url_portal(12): [diferente]}  # sempre igual a si mesma: é aceita
    meta = portal.coletar(8, 9, 10, 11, 12)
    assert [(l["evento"], l["item"]) for l in portal.linhas()] == [(11, "11")]
    assert (meta["paginas_refeitas"], meta["respostas_instaveis"]) == (1, 0)
    assert portal.pedidos.count(sf.url_portal(12)) == 2


def test_sessao_que_nao_se_firma_vira_linha_de_resposta_instavel(portal):
    portal.respostas = {sf.url_portal(8): ["<html>indisponível</html>"]}
    meta = portal.coletar(8)
    assert portal.linhas() == [{"data": "2019-06-25", "evento": 8, "item": "8", "sistema": "sessão", "titulo": "", "erro": sf.INSTAVEL}]
    assert (meta["respostas_instaveis"], meta["paginas_com_erro"], meta["paginas_refeitas"]) == (1, 1, 1)


@pytest.mark.parametrize("ruim", [PAINEL_SEM_VOTACAO, pagina_do_painel().split('<div id="listagem">')[0], pagina_do_painel().replace("</html>", "")])
def test_votacao_sem_a_tabela_uma_vez_e_refeita(portal, ruim):
    portal.respostas = {sf.url_portal(7): [lista((11, "PL Nº 1/2019 - A (Nominal)"))], sf.url_painel(11): [ruim, pagina_do_painel()]}
    meta = portal.coletar(7)
    assert len(portal.linhas()[0]["votos"]) == 5 and meta["paginas_refeitas"] == 1


def test_votacao_que_nunca_vem_derruba_ou_marca_conforme_os_arquivos(portal):
    portal.respostas = {sf.url_portal(e): [lista((e, "PL Nº 1/2019 - A (Nominal)"), evento=e)] for e in (7, 8)} | {sf.url_painel(e): [PAINEL_SEM_VOTACAO] for e in (7, 8)}
    with pytest.raises(sf.ColetaInstavel, match="evento 7, votação 7"):
        portal.coletar(7, 8)
    meta = portal.coletar(8)
    assert [l["erro"] for l in portal.linhas()] == [sf.INSTAVEL] and meta["respostas_instaveis"] == 1


def test_eleicao_sem_resultado_e_aceita_quando_a_resposta_se_repete(portal):
    portal.respostas = {sf.url_portal(7): [lista((11, "PL Nº 1/2019 - A (Nominal)"), (9, "Eleição da Mesa (Nominal)"))], sf.url_painel(11): [pagina_do_painel()], sf.url_painel(9): [PAINEL_SEM_VOTACAO]}
    meta = portal.coletar(7)
    assert portal.pedidos.count(sf.url_painel(9)) == 2
    assert [l.get("erro") for l in portal.linhas()] == [sf.SEM_VOTACAO, None] and meta["paginas_refeitas"] == 0
    # refazer do cache não usa rede
    (portal.pasta / sf.ARQUIVO).unlink()
    portal.pedidos.clear()
    assert portal.coletar(7)["sha256"] == meta["sha256"] and portal.pedidos == []


UMA = (11, "PL Nº 1/2019 - A (Nominal)")
OUTRA = (12, "PL Nº 1/2019 - DTQ 1 (Nominal)")


def test_com_tolerancia_a_sessao_perdida_vira_linha_e_a_coleta_segue(portal):
    portal.arquivos_com(("a", 7, "x"), ("b", 8, "y"))
    portal.respostas = {sf.url_portal(7): [SESSAO_VAZIA], sf.url_portal(8): [lista(UMA, evento=8)], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(7, 8, tolerar=1)
    assert [(l["evento"], l["sistema"], l.get("erro")) for l in portal.linhas()] == [(7, "sessão", sf.SEM_ESPERADA), (8, "painel", None)]
    assert meta["sessoes_sem_a_votacao_esperada"] == 1 and meta["respostas_instaveis"] == 0
    assert len(meta["avisos"]) == 1 and meta["avisos"][0].startswith("evento 7: sessão sem a votação esperada")


def test_com_tolerancia_a_votacao_que_nunca_vem_vira_linha(portal):
    portal.respostas = {sf.url_portal(7): [lista(UMA, OUTRA)], sf.url_painel(11): [pagina_do_painel()], sf.url_painel(12): [PAINEL_SEM_VOTACAO]}
    meta = portal.coletar(7, tolerar=1)
    assert [l.get("erro") for l in portal.linhas()] == [None, sf.INSTAVEL]
    assert [a.split(":")[0] for a in meta["avisos"]] == ["evento 7, votação 12"]


def test_sessoes_perdidas_demais_apontam_o_layout(portal):
    limite = sf.LIMITE_DE_SESSOES_SEM_VOTACAO
    eventos = list(range(20, 20 + 40))
    portal.arquivos_com(*((f"v{e}", e, "x") for e in eventos))
    pd.DataFrame([(e, "2019-06-25T09:00:00") for e in eventos], columns=["id", "dataHoraInicio"]).to_csv(portal.pasta / "eventos-2019.csv", sep=";", index=False)
    portal.respostas = {sf.url_portal(e): ["<html>layout novo</html>"] for e in eventos}
    assert portal.coletar(*eventos[:limite], tolerar=limite)["sessoes_sem_a_votacao_esperada"] == limite
    (portal.pasta / sf.ARQUIVO).unlink()
    portal.pedidos.clear()
    with pytest.raises(sf.PortalMudou, match="layout do portal pode ter mudado"):
        portal.coletar(*eventos, tolerar=limite)
    assert not (portal.pasta / sf.ARQUIVO).exists()
    # passado o limite, não espera pelas outras
    assert len({u for u in portal.pedidos}) <= limite + 1 + sf.PARALELOS


@pytest.mark.parametrize("errada", [lista(UMA, evento=99), lista(UMA, data="01/02/2018"), lista(UMA).replace('name="reuniao"', "")])
def test_pagina_de_outra_sessao_e_recusada(portal, errada):
    portal.respostas = {sf.url_portal(7): [errada, lista(UMA)], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(7)
    assert portal.linhas()[0]["data"] == "2019-06-25" and (meta["paginas_refeitas"], meta["avisos"]) == (1, [])


def test_pagina_de_outra_sessao_que_persiste_nunca_entra(portal):
    portal.respostas = {sf.url_portal(e): [lista(UMA, evento=99, data="01/02/2018")] for e in (7, 8)}
    with pytest.raises(sf.ColetaInstavel, match="evento 7: a página não é da sessão pedida: traz o evento 99, de 2018-02-01; nos arquivos a data é 2019-06-25"):
        portal.coletar(7)
    meta = portal.coletar(8)
    assert [(l["data"], l["evento"], l["erro"]) for l in portal.linhas()] == [("2019-06-25", 8, sf.INSTAVEL)] and "evento 99" in meta["avisos"][0]


def test_lista_com_votacao_a_menos_e_pedida_de_novo(portal):
    portal.arquivos_com(("a", 7, "Sim: 2; não: 1; total: 3."), ("b", 7, "Sim: 1; não: 2; total: 3."))
    portal.respostas = {sf.url_portal(7): [lista(UMA), lista(UMA, OUTRA)], sf.url_painel(11): [pagina_do_painel()], sf.url_painel(12): [pagina_do_painel()]}
    meta = portal.coletar(7)
    assert (meta["votacoes"], meta["paginas_refeitas"], meta["avisos"]) == (2, 1, [])


def test_lista_com_votacao_a_menos_que_persiste_vira_aviso_com_os_dois_numeros(portal):
    portal.arquivos_com(("a", 7, "Sim: 2; não: 1; total: 3."), ("b", 7, "Sim: 1; não: 2; total: 3."), ("c", 7, "Aprovado."))
    portal.respostas = {sf.url_portal(7): [lista(UMA), lista(UMA, OUTRA), SESSAO_VAZIA, lista(UMA)], sf.url_painel(11): [pagina_do_painel()], sf.url_painel(12): [pagina_do_painel()]}
    meta = portal.coletar(7)
    assert meta["votacoes"] == 2  # fica a resposta mais completa
    assert meta["avisos"] == ["evento 7: o portal lista 2 votação(ões) nominal(is); os arquivos têm ao menos 3 e a captura anterior tinha 0"]
    # a lista incompleta não é dada por conferida: refazer pede de novo
    (portal.pasta / sf.ARQUIVO).unlink()
    portal.respostas[sf.url_portal(7)] = [lista(UMA, OUTRA, (13, "PL Nº 1/2019 - DTQ 2 (Nominal)"))]
    portal.respostas[sf.url_painel(13)] = [pagina_do_painel()]
    meta = portal.coletar(7)
    assert (meta["votacoes"], meta["avisos"]) == (3, [])


def test_registro_duplicado_nos_arquivos_nao_e_votacao_a_menos(portal):
    """Dois ids com o mesmo placar na sessão são a mesma votação oficial, que o portal lista uma vez."""
    portal.arquivos_com(("a", 7, "Sim: 2; não: 1; total: 3."), ("b", 7, "Aprovado o texto. Sim: 2; não: 1; total: 3."))
    portal.respostas = {sf.url_portal(7): [lista(UMA)], sf.url_painel(11): [pagina_do_painel()]}
    assert portal.coletar(7)["avisos"] == [] and portal.pedidos.count(sf.url_portal(7)) == 1


def test_sessao_que_tinha_votacao_na_captura_anterior_e_vem_vazia(portal):
    portal.respostas = {sf.url_portal(8): [SESSAO_VAZIA, SESSAO_VAZIA, lista(UMA, evento=8)], sf.url_painel(11): [pagina_do_painel()]}
    assert portal.coletar(8, anteriores={8: 1})["votacoes"] == 1  # duas vazias iguais não bastam
    (portal.pasta / sf.ARQUIVO).unlink()
    (portal.pasta / sf.SUBPASTA / "sessoes" / "8.html").unlink()
    portal.pedidos.clear()
    portal.respostas[sf.url_portal(8)] = [SESSAO_VAZIA]
    meta = portal.coletar(8, anteriores={8: 1})
    assert portal.pedidos == [sf.url_portal(8)] * sf.CONFERENCIAS and portal.linhas() == []
    assert meta["avisos"] == ["evento 8: o portal lista 0 votação(ões) nominal(is); os arquivos têm ao menos 0 e a captura anterior tinha 1"]


@pytest.mark.parametrize("queda", [sf.coleta.ArquivoAusente("404"), RuntimeError("falha ao baixar")])
def test_erro_de_rede_em_uma_sessao_nao_derruba_as_outras(portal, queda):
    portal.respostas = {sf.url_portal(7): [lista(UMA)], sf.url_portal(8): [queda], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(7, 8)
    assert {l["evento"]: l.get("erro") for l in portal.linhas()} == {7: None, 8: sf.INSTAVEL}
    assert meta["avisos"] == ["evento 8: resposta instável; o portal não entregou a página"]


def test_404_passageiro_e_repetido(portal):
    portal.respostas = {sf.url_portal(7): [sf.coleta.ArquivoAusente("404"), lista(UMA)], sf.url_painel(11): [pagina_do_painel()]}
    meta = portal.coletar(7)
    assert (meta["votacoes"], meta["paginas_refeitas"], meta["avisos"]) == (1, 1, [])


def test_sessao_perdida_fora_do_arquivo_de_eventos_usa_o_dia_da_votacao(portal):
    portal.arquivos_com(("a", 70, "x"))
    portal.respostas = {sf.url_portal(70): [SESSAO_VAZIA]}
    portal.coletar(70, tolerar=1)
    assert [(l["data"], l["evento"], l["erro"]) for l in portal.linhas()] == [("2019-06-25", 70, sf.SEM_ESPERADA)]


def test_votacoes_por_sessao_conta_sem_as_linhas_de_erro_da_sessao(tmp_path):
    item = {"item": "11", "sistema": "painel", "titulo": "A"}
    linhas = [sf._registro("2019-06-25", 7, item, None, sf.INSTAVEL), sf._registro("2019-06-25", 7, {**item, "item": "12"}, None, sf.INSTAVEL), sf._registro("2019-06-25", 8, {"item": "8", "sistema": "sessão", "titulo": ""}, None, sf.SEM_ESPERADA)]
    (tmp_path / sf.ARQUIVO).write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in linhas), encoding="utf-8")
    assert sf.votacoes_por_sessao(tmp_path / sf.ARQUIVO) == {7: 2}


def test_linha_de_sessao_instavel_nao_vira_votacao(base_pequena):
    pasta, votacoes, votos = base_pequena
    antes = sf.construir(pasta, votacoes, votos)
    with open(pasta / sf.ARQUIVO, "a", encoding="utf-8") as f:
        f.write(json.dumps({"data": "2020-05-05", "evento": 1, "item": "1", "sistema": "sessão", "titulo": "", "erro": sf.INSTAVEL}, ensure_ascii=False) + "\n")
    for nome, tabela in sf.construir(pasta, votacoes, votos).items():
        pd.testing.assert_frame_equal(tabela, antes[nome])


def test_orientacoes_vem_vazias_quando_a_bancada_nao_orientou():
    painel = sf.interpretar_painel(pagina_do_painel())["orientacoes"]
    assert [(sf.nome_da_bancada(o["bancada"]), o["orientacao"]) for o in painel] == [("Bl MdbPsdRepPode", "Sim"), ("NOVO", "")]
    assert sf.interpretar_portal(pagina_do_portal())["orientacoes"] == [{"bancada": "PT", "orientacao": "Não"}, {"bancada": "PV", "orientacao": ""}]
