"""Interpretadores da segunda fonte, com amostras embutidas. Não usa rede."""
import json
from http.client import IncompleteRead

import pandas as pd
import pytest

from lab import contratos
from lab import segunda_fonte as sf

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
</table></div>"""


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
 <span class="votou">-votou<span class="voto">Presidente</span></span></li>"""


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
    assert sf.interpretar_painel(pagina_do_painel("01/01/2025")) is None
    assert sf.interpretar_portal(pagina_do_portal("16/09/2025")) is None
    xml = f"<proposicao><Votacoes>{votacao_xml('16/9/2025')}{votacao_xml('31/12/2024')}</Votacoes></proposicao>"
    lidas = sf.interpretar_sitcamara(xml)
    assert [l["inicio"] for l in lidas] == [pd.Timestamp("2024-12-31 20:13")]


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
        linha_da_fonte("2025-03-03", 2, 201, "19:10", votos_de(7, 7)),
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
            ("lacrada", "2025-03-03", "PLEN", "2", "2025-03-03T19:11:00", "Aprovado. Sim: 7; não: 7; total: 14."),
        ],
        columns=["id", "data", "siglaOrgao", "idEvento", "dataHoraRegistro", "descricao"],
    ).astype("string")
    na_primaria = {"dona": dono, "trocada": dono, "semobstrucao": votos_de(8, 5)}
    votos = pd.DataFrame(
        [(i, "2020-05-05T19:00:00", voto, str(d), DEPUTADOS[d], "PT", "SP", "56") for i, por_id in na_primaria.items() for d, voto in por_id.items()]
        + [("comissao", None, "Sim", str(d), n, "PT", "SP", str(l)) for d, n in DEPUTADOS.items() for l in (56, 57)],
        columns=["idVotacao", "dataHoraVoto", "voto", "deputado_id", "deputado_nome", "deputado_siglaPartido", "deputado_siglaUf", "deputado_idLegislatura"],
    ).astype("string")
    for ano, linhas in ((2020, [("dona", "PT", "Sim"), ("trocada", "PT", "Sim")]), (2025, [])):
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


def test_sem_incluir_prova_nada_de_2025_e_lido_nem_devolvido(base_pequena):
    pasta, votacoes, votos = base_pequena
    arquivo = pasta / sf.ARQUIVO
    # a linha lacrada nem é interpretada: estragar o resto dela não muda nada
    antes = sf.construir(pasta, votacoes, votos)
    texto = arquivo.read_text(encoding="utf-8").splitlines()
    arquivo.write_text("\n".join(l if "2025-03-03" not in l else '{"data": "2025-03-03" ESTRAGADA' for l in texto) + "\n", encoding="utf-8")
    depois = sf.construir(pasta, votacoes, votos)
    for nome, tabela in antes.items():
        pd.testing.assert_frame_equal(tabela, depois[nome])
        coluna = "idVotacao" if "idVotacao" in tabela else "id_votacao"
        assert "lacrada" not in set(tabela[coluna])


def test_com_a_prova_a_mesma_regra_vale_dos_dois_lados(base_pequena):
    dev, tudo = sf.construir(*base_pequena), sf.construir(*base_pequena, incluir_prova=True)
    assert tudo["casamento"].set_index("id_votacao").loc["lacrada", "acao"] == "trocar"
    igual = tudo["casamento"][tudo["casamento"]["data"] < contratos.LACRE_INICIO].reset_index(drop=True)
    pd.testing.assert_frame_equal(igual, dev["casamento"])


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


@pytest.fixture
def site_falso(monkeypatch):
    sessoes = {
        7: ("25/06/2019", '<option value="11">PL Nº 1/2019 - A (Nominal)</option><option value="9">PL Nº 1/2019 - B (Nominal)</option>'),
        3: ("26/08/2020", '<option value="40">PL 2/20 - C (nominal)</option>'),
        5: ("03/03/2025", '<option value="50">PL Nº 3/2025 - D (Nominal)</option>'),
    }
    ruido = iter(range(1000))

    def baixar(url, destino):
        destino.parent.mkdir(parents=True, exist_ok=True)
        if "ideVotacao=" in url:
            pagina = {"11": pagina_do_painel(), "9": "<p>vazia</p>", "50": pagina_do_painel("03/03/2025").replace("<td>Sim</td>", "<td>Novidade</td>", 1)}[url.split("=")[-1]]
        elif "itemVotacao" in url:
            pagina = pagina_do_portal()
        else:
            data, opcoes = sessoes[int(url.split("=")[-1])]
            pagina = f'<label>Data/Local: </label> {data} <select id="dropDownReunioes">{opcoes}</select>'
        destino.write_text(f"<!-- {next(ruido)} -->{pagina}", encoding="utf-8")

    monkeypatch.setattr(sf.coleta, "baixar", baixar)


def test_sessao_que_so_tem_votacao_sem_votos_tambem_e_coletada(tmp_path):
    votacoes = [("a", "PLEN", "10", "Aprovado."), ("b", "PLEN", "11", "Aprovado. Sim: 5; não: 1; total: 6."), ("c", "PLEN", "12", "Aprovado."), ("d", "CCJC", "13", "Sim: 5; não: 1"), ("e", "PLEN", "0", "Sim: 5; não: 1")]
    for ano, desvio in ((2024, 0), (2025, 100)):
        linhas = [(i, o, str(int(e) + desvio) if e != "0" else e, d) for i, o, e, d in votacoes]
        pd.DataFrame(linhas, columns=["id", "siglaOrgao", "idEvento", "descricao"]).to_csv(tmp_path / f"votacoes-{ano}.csv", sep=";", index=False)
        pd.DataFrame({"idVotacao": ["a", "d"]}).to_csv(tmp_path / f"votacoesVotos-{ano}.csv", sep=";", index=False)
    assert sf.eventos_a_coletar(tmp_path) == [10, 11]
    assert sf.eventos_a_coletar(tmp_path, incluir_prova=True) == [10, 11, 110, 111]


def test_jsonl_e_deterministico_ordenado_e_nao_refeito(tmp_path, site_falso, monkeypatch):
    um = sf.coletar(tmp_path / "a", [7, 3, 5])
    dois = sf.coletar(tmp_path / "b", [5, 5, 3, 7])  # outra ordem, HTML com outro ruído
    assert um["sha256"] == dois["sha256"] and um["votacoes"] == 4 and um["bytes"] > 0
    linhas = [json.loads(l) for l in (tmp_path / "a" / sf.ARQUIVO).read_text(encoding="utf-8").splitlines()]
    assert [(l["data"], l["item"]) for l in linhas] == [("2019-06-25", "9"), ("2019-06-25", "11"), ("2020-08-26", "40"), ("2025-03-03", "50")]
    monkeypatch.setattr(sf.coleta, "baixar", lambda *a: pytest.fail("não devia baixar"))
    assert sf.coletar(tmp_path / "a", [7]) == um


def test_pagina_ilegivel_vira_linha_de_erro_sem_conteudo(tmp_path, site_falso):
    meta = sf.coletar(tmp_path, [7, 5])
    erros = {l["item"]: l["erro"] for l in map(json.loads, (tmp_path / sf.ARQUIVO).read_text(encoding="utf-8").splitlines()) if "erro" in l}
    assert erros == {"9": "página sem votação", "50": "ValueError"} and meta["paginas_com_erro"] == 2
    assert "Novidade" not in (tmp_path / sf.ARQUIVO).read_text(encoding="utf-8")


def test_download_cortado_e_repetido_e_copia_existente_nao_e_regravada(tmp_path, monkeypatch):
    chamadas = []

    def falso(url, destino):
        chamadas.append(url)
        if len(chamadas) == 1:
            raise IncompleteRead(b"")
        destino.write_text("ok")
        return {}

    monkeypatch.setattr(sf.coleta, "baixar", falso)
    monkeypatch.setattr(sf.time, "sleep", lambda s: None)
    alvo = tmp_path / "x.html"
    sf._baixar_uma_vez("u", alvo)
    sf._baixar_uma_vez("u", alvo)
    assert len(chamadas) == 2 and alvo.read_text() == "ok"


def test_orientacoes_vem_vazias_quando_a_bancada_nao_orientou():
    painel = sf.interpretar_painel(pagina_do_painel())["orientacoes"]
    assert [(sf.nome_da_bancada(o["bancada"]), o["orientacao"]) for o in painel] == [("Bl MdbPsdRepPode", "Sim"), ("NOVO", "")]
    assert sf.interpretar_portal(pagina_do_portal())["orientacoes"] == [{"bancada": "PT", "orientacao": "Não"}, {"bancada": "PV", "orientacao": ""}]
