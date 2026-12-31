"""Medidas de qualidade da base.

Duas famílias, de propósito separadas:

- `estrutural`: contagens, chaves, reconciliação, horários, cobertura. Não
  olha para o sentido do voto. Roda nos dois lados do lacre.
- `comportamento`: composição dos votos, concordância com a orientação.
  Roda só no desenvolvimento.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import lacre, segunda_fonte, tempo

# Condição para o alvo de participação entrar (protocolo, seção 2), fixada
# antes de medir: o universo reconstruído tem de explicar quem votou.
MINIMO_DE_VOTOS_DENTRO_DO_UNIVERSO = 0.99
UNIVERSO_ESPERADO = (505, 513)
MINIMO_DE_VOTACOES_COM_UNIVERSO_ESPERADO = 0.95
# Regra de parada 1 do protocolo. O limite era 1% e foi elevado para 3% pelo
# responsável em 28/12/2026, depois de a medida dar 1,52% (decisão D-027).
MAXIMO_DE_VOTACOES_SEM_RECONCILIAR = 0.03
LIMITE_ORIGINAL = 0.01
MEDIDA_QUE_ACIONOU_A_PARADA = 1.52  # % no desenvolvimento, antes da segunda fonte


def _pct(parte: float, todo: float) -> float:
    return round(100 * float(parte) / float(todo), 3) if todo else 0.0


def universo_por_votacao(tabelas: dict[str, pd.DataFrame], eventos: pd.DataFrame) -> pd.DataFrame:
    """Para cada votação: quantos estavam em exercício na abertura e quantos votaram fora desse universo."""
    intervalos = tempo.intervalos_de_exercicio(eventos)
    inicio = intervalos["inicio"].to_numpy(dtype="datetime64[s]")
    fim = intervalos["fim"].fillna(pd.Timestamp("2200-01-01")).to_numpy(dtype="datetime64[s]")
    deputado = intervalos["id_deputado"].to_numpy(dtype="int64")
    votaram = tabelas["votos"].groupby("id_votacao")["id_deputado"].agg(lambda s: set(s.astype("int64")))
    linhas = []
    for v in tabelas["votacoes"].itertuples():
        instante = np.datetime64(v.aberta_em, "s")
        universo = set(deputado[(inicio < instante) & (fim >= instante)].tolist())
        quem = votaram.get(v.id_votacao, set())
        linhas.append((v.id_votacao, v.ano, len(universo), len(quem), len(quem - universo), len(universo - quem)))
    return pd.DataFrame(linhas, columns=["id_votacao", "ano", "em_exercicio", "com_registro", "fora_do_universo", "sem_registro"])


def estrutural(tabelas: dict[str, pd.DataFrame], eventos_para_universo: pd.DataFrame, sem_voto: pd.DataFrame | None = None, sobras: pd.DataFrame | None = None) -> dict:
    """Medidas que não dependem do sentido do voto.

    `sem_voto`: votações do Plenário com placar no texto oficial e nenhum voto
    individual na fonte (saída de `canonico.sem_voto_individual`, já do lado certo do lacre).
    `sobras`: votações nominais que só a segunda fonte tem (saída de `segunda_fonte.sobras`, idem).
    """
    vo, re_, vt, ori, opp, prev = (tabelas[n] for n in ("votacoes", "resultados", "votos", "orientacoes", "orientacao_por_partido", "registros_previos"))
    m: dict = {}
    m["votacoes"] = len(vo)
    m["dias"] = int(vo["data"].nunique())
    m["sessoes"] = int(vo["id_evento"].nunique())
    m["votos"] = len(vt)
    m["deputados"] = int(vt["id_deputado"].nunique())
    m["por_ano"] = {int(a): {"votacoes": int(g["id_votacao"].size), "dias": int(g["data"].nunique())} for a, g in vo.groupby("ano")}
    m["periodo"] = [str(vo["data"].min().date()), str(vo["data"].max().date())] if len(vo) else []

    m["chaves_duplicadas"] = {
        "votacoes": int(vo["id_votacao"].duplicated().sum()),
        "votos": int(vt.duplicated(["id_votacao", "id_deputado"]).sum()),
        "orientacoes": int(ori.duplicated(["id_votacao", "bancada_bruta"]).sum()),
    }
    m["votos_sem_votacao"] = int((~vt["id_votacao"].isin(vo["id_votacao"])).sum())
    m["votos_com_valor_vazio"] = int((vt["voto"] == "(vazio)").sum())

    # Reconciliação. O placar do arquivo de votações pode ser derivado dos próprios
    # votos; o placar escrito no texto do resultado é digitado à parte, portanto é
    # a conferência independente.
    bate_arquivo = (re_["sim_oficial"] == re_["n_sim"]) & (re_["nao_oficial"] == re_["n_nao"])
    # Votação trocada pela segunda fonte: o placar do arquivo foi derivado dos votos antigos.
    trocadas = vt.groupby("id_votacao")["fonte"].agg(lambda f: bool((f == "segunda fonte").all()))
    bate_arquivo = bate_arquivo | re_["id_votacao"].map(trocadas).astype(bool)
    tem_texto = re_["sim_na_descricao"].notna()
    bate_texto = (re_["sim_na_descricao"] == re_["n_sim"]) & (re_["nao_na_descricao"] == re_["n_nao"])
    divergem = re_[(~bate_arquivo) | (tem_texto & ~bate_texto.fillna(False))]
    m["reconciliacao"] = {
        "com_placar_no_arquivo": int(len(re_)),
        "divergem_do_arquivo": int((~bate_arquivo).sum()),
        "com_placar_no_texto": int(tem_texto.sum()),
        "divergem_do_texto": int((tem_texto & ~bate_texto.fillna(False)).sum()),
        "votacoes_que_divergem": int(len(divergem)),
        "pct_que_diverge": _pct(len(divergem), len(re_)),
        "maior_diferenca_em_votos": int(max(((divergem["sim_na_descricao"] - divergem["n_sim"]).abs().max(), (divergem["nao_na_descricao"] - divergem["n_nao"]).abs().max()), default=0) or 0) if len(divergem) else 0,
        "ids": divergem["id_votacao"].tolist()[:20],
    }
    m["reconciliacao"]["situacao"] = {str(k): int(v) for k, v in re_["reconciliacao"].value_counts().items()}
    m["reconciliacao"]["nao_elegiveis"] = int((~re_["elegivel"]).sum())
    # Votações que a fonte dá como nominais (há placar no texto) e para as quais não entrega voto nenhum.
    # Não estão na base; entram aqui para a perda ficar visível. As que têm gêmea são registro duplicado
    # na fonte e as eleições são de voto secreto: nenhuma das duas é perda.
    sem_voto = pd.DataFrame({"id_votacao": [], "tem_gemea": [], "eleicao": []}) if sem_voto is None else sem_voto
    sem_voto = sem_voto[~sem_voto["id_votacao"].isin(vo["id_votacao"])]  # as recuperadas já estão na base
    perdidas = sem_voto[~sem_voto["tem_gemea"].astype(bool) & ~sem_voto["eleicao"].astype(bool)]
    m["reconciliacao"]["sem_voto_individual"] = {
        "total": int(len(sem_voto)),
        "com_gemea_na_base": int(sem_voto["tem_gemea"].astype(bool).sum()),
        "eleicoes": int((sem_voto["eleicao"].astype(bool) & ~sem_voto["tem_gemea"].astype(bool)).sum()),
        "perdidas": int(len(perdidas)),
        "ids_perdidas": perdidas["id_votacao"].tolist(),
    }
    # Votações nominais que os arquivos omitem por inteiro e só a segunda fonte tem. As com quórum
    # valeram e contam na parada; as sem quórum não produziram resultado e ficam só à vista.
    so_la = {"fora_com_quorum": 0, "fora_sem_quorum": 0} if sobras is None else segunda_fonte.contagem_das_sobras(sobras)
    m["reconciliacao"]["so_na_segunda_fonte"] = so_la
    faltam = len(perdidas) + so_la["fora_com_quorum"]
    todas = faltam + so_la["fora_sem_quorum"]
    m["reconciliacao"]["pct_que_diverge_contando_perdidas"] = _pct(len(divergem) + faltam, len(re_) + faltam)
    m["reconciliacao"]["pct_que_diverge_contando_todas"] = _pct(len(divergem) + todas, len(re_) + todas)
    # Parada 1, leitura literal: a contagem de votos difere do placar oficial. Uma votação
    # com placar oficial e zero voto individual difere, esteja ou não na base.
    m["reconciliacao"]["parada"] = m["reconciliacao"]["pct_que_diverge_contando_perdidas"] > 100 * MAXIMO_DE_VOTACOES_SEM_RECONCILIAR

    # Horários.
    junta = vo.merge(re_[["id_votacao", "publico_em", "registrada_em", "ultimo_voto_em"]], on="id_votacao").sort_values(["data", "aberta_em"])
    anterior = junta.groupby("data")["publico_em"].shift()
    votos_e_registro = vt.merge(re_[["id_votacao", "registrada_em"]], on="id_votacao")
    m["horarios"] = {
        "abertura_depois_do_encerramento": int((junta["aberta_em"] > junta["publico_em"]).sum()),
        "abertura_antes_do_dia_da_sessao": int((junta["aberta_em"] < junta["data"]).sum()),
        "encerram_no_dia_seguinte": int((junta["publico_em"].dt.normalize() > junta["data"]).sum()),
        "abrem_antes_de_a_anterior_encerrar": int((junta["aberta_em"] < anterior).sum()),
        "nao_sao_a_primeira_do_dia": int((junta.groupby("data").cumcount() > 0).sum()),
        "votos_depois_do_registro": int((votos_e_registro["votado_em"] > votos_e_registro["registrada_em"]).sum()),
        "votacoes_por_dia_mediana": float(vo.groupby("data").size().median()) if len(vo) else 0.0,
        "votacoes_por_dia_p90": float(vo.groupby("data").size().quantile(0.9)) if len(vo) else 0.0,
    }

    # Registros anteriores: quantos existem e quantos já eram públicos na abertura.
    pv = prev.merge(vo[["id_votacao", "aberta_em"]], on="id_votacao")
    m["registros_previos"] = {}
    for tipo in ("abertura", "apresentacao"):
        parte = pv[pv["tipo"] == tipo]
        m["registros_previos"][tipo] = {
            "votacoes_com_registro": int(parte["id_votacao"].nunique()),
            "pct": _pct(parte["id_votacao"].nunique(), len(vo)),
            "publicos_antes_da_abertura": int((parte["registrado_em"] < parte["aberta_em"]).sum()),
            "pct_publicos_antes_da_abertura": _pct((parte["registrado_em"] < parte["aberta_em"]).sum(), len(vo)),
            "publicos_antes_do_dia": int((parte["registrado_em"] < parte["aberta_em"].dt.normalize()).sum()),
        }
    m["sem_proposicao"] = int(vo["id_proposicao"].isna().sum())
    m["tipos_de_proposicao"] = {str(k): int(v) for k, v in vo["tipo_proposicao"].fillna("(sem)").value_counts().items()}
    m["aprovacao_vazia"] = int(re_["aprovacao"].isna().sum())

    # Orientações: cobertura, sem olhar para o voto.
    m["orientacoes"] = {
        "linhas": len(ori),
        "votacoes_com_alguma": int(ori["id_votacao"].nunique()),
        "linhas_sem_valor": int(ori["orientacao"].isna().sum()),
        "valores_fora_do_dominio": int((ori["orientacao_bruta"].notna() & ori["orientacao"].isna()).sum()),
        "por_tipo": {str(k): int(v) for k, v in ori["tipo_bancada"].value_counts().items()},
        "bancadas_desconhecidas": {str(k): int(v) for k, v in ori.loc[ori["tipo_bancada"] == "desconhecida", "bancada_bruta"].value_counts().items()},
        "com_orientacao_do_governo": int(ori.loc[(ori["tipo_bancada"] == "governo") & ori["orientacao"].notna(), "id_votacao"].nunique()),
    }
    via = vt.merge(opp[["id_votacao", "partido", "via", "orientacao"]], on=["id_votacao", "partido"], how="left")
    via["via"] = via["via"].where(via["orientacao"].notna(), "nenhuma")
    via["ano"] = via["data"].dt.year
    tabela = via.groupby(["ano", "via"]).size().unstack(fill_value=0)
    m["via_da_orientacao_por_ano_pct"] = {int(a): {str(k): _pct(v, linha.sum()) for k, v in linha.items()} for a, linha in tabela.iterrows()}

    # Universo em exercício.
    u = universo_por_votacao(tabelas, eventos_para_universo)
    dentro = 1 - u["fora_do_universo"].sum() / max(u["com_registro"].sum(), 1)
    esperado = u["em_exercicio"].between(*UNIVERSO_ESPERADO).mean() if len(u) else 0.0
    m["universo"] = {
        "minimo": int(u["em_exercicio"].min()) if len(u) else 0,
        "mediana": float(u["em_exercicio"].median()) if len(u) else 0.0,
        "maximo": int(u["em_exercicio"].max()) if len(u) else 0,
        "pct_votacoes_no_intervalo_esperado": round(100 * float(esperado), 3),
        "votos_fora_do_universo": int(u["fora_do_universo"].sum()),
        "pct_votos_dentro_do_universo": round(100 * float(dentro), 4),
        "passa": bool(dentro >= MINIMO_DE_VOTOS_DENTRO_DO_UNIVERSO and esperado >= MINIMO_DE_VOTACOES_COM_UNIVERSO_ESPERADO),
    }

    # Partido na linha do voto contra o último partido do histórico antes da abertura.
    eventos = eventos_para_universo[eventos_para_universo["partido"].notna()][["id_deputado", "quando", "partido"]].rename(columns={"partido": "partido_no_historico"}).sort_values("quando")
    eventos["id_deputado"] = eventos["id_deputado"].astype("int64")
    lado = vt.merge(vo[["id_votacao", "aberta_em"]], on="id_votacao").sort_values("aberta_em")
    lado["id_deputado"] = lado["id_deputado"].astype("int64")
    par = pd.merge_asof(lado, eventos, left_on="aberta_em", right_on="quando", by="id_deputado", allow_exact_matches=False)
    m["partido_voto_igual_ao_historico_pct"] = _pct((par["partido"] == par["partido_no_historico"]).sum(), len(par))
    m["votos_sem_historico_do_deputado"] = int(par["partido_no_historico"].isna().sum())

    m["vazios_por_coluna_pct"] = {nome: {c: _pct(t[c].isna().sum(), len(t)) for c in t.columns} for nome, t in tabelas.items()}
    m["linhas_por_tabela"] = {nome: len(t) for nome, t in tabelas.items()}
    return m


def comportamento(tabelas: dict[str, pd.DataFrame]) -> dict:
    """Medidas que olham para o sentido do voto. Recusa tabela com linha de fora do desenvolvimento."""
    lacre.exigir_desenvolvimento(tabelas)
    vo, re_, vt, opp, prev = (tabelas[n] for n in ("votacoes", "resultados", "votos", "orientacao_por_partido", "registros_previos"))
    m: dict = {}

    u = universo_por_votacao(tabelas, tabelas["eventos_de_mandato"]).merge(re_[["id_votacao", "n_sim", "n_nao", "n_abstencao", "n_obstrucao", "n_artigo17", "n_sem_valor"]], on="id_votacao")
    partes = {"Sim": "n_sim", "Não": "n_nao", "Obstrução": "n_obstrucao", "Abstenção": "n_abstencao", "Artigo 17": "n_artigo17", "Sem registro": "sem_registro"}
    composicao = {}
    for ano, g in u.groupby("ano"):
        total = g["em_exercicio"].sum()
        composicao[int(ano)] = {rotulo: _pct(g[coluna].sum(), total) for rotulo, coluna in partes.items()}
    total = u["em_exercicio"].sum()
    composicao["todos"] = {rotulo: _pct(u[coluna].sum(), total) for rotulo, coluna in partes.items()}
    m["composicao_sobre_o_universo_pct"] = composicao

    sn = vt[vt["escolha"].notna()]
    m["votos_sim_ou_nao"] = len(sn)
    m["pct_sim_entre_sim_e_nao"] = {int(a): _pct((g == "Sim").sum(), len(g)) for a, g in sn.groupby(sn["data"].dt.year)["escolha"]}
    taxa = sn.assign(sim=sn["escolha"].eq("Sim")).groupby("id_votacao")["sim"].mean()
    m["pct_votacoes_disputadas"] = _pct(taxa.between(0.4, 0.6).sum(), len(taxa))

    # Concordância com a orientação, por via. Serve de alarme para a tabela de bancadas.
    par = sn.merge(opp[["id_votacao", "partido", "orientacao", "via"]], on=["id_votacao", "partido"], how="left")
    par["via"] = par["via"].fillna("nenhuma")
    com = par[par["orientacao"].isin(["Sim", "Não"])]
    acerto = com.assign(igual=com["escolha"] == com["orientacao"], ano=com["data"].dt.year)
    m["concordancia_com_orientacao_pct"] = {
        "por_via": {str(k): {"votos": int(len(g)), "pct": _pct(g["igual"].sum(), len(g))} for k, g in acerto.groupby("via")},
        "por_ano": {int(k): {"votos": int(len(g)), "pct": _pct(g["igual"].sum(), len(g))} for k, g in acerto.groupby("ano")},
        "por_ano_e_via": {int(a): {str(k): _pct(h["igual"].sum(), len(h)) for k, h in g.groupby("via")} for a, g in acerto.groupby("ano")},
    }
    par["ano"] = par["data"].dt.year
    m["pct_votos_sim_nao_com_orientacao_sim_nao"] = {int(a): _pct(g["orientacao"].isin(["Sim", "Não"]).sum(), len(g)) for a, g in par.groupby("ano")}

    # Evidência de que o texto do resultado muda com o desfecho (decisão D-012):
    # entre requerimentos de urgência identificados por registro ANTERIOR à
    # votação, quantas descrições citam "urgência", por desfecho.
    antes = prev.merge(vo[["id_votacao", "aberta_em"]], on="id_votacao")
    antes = antes[(antes["tipo"] == "apresentacao") & (antes["registrado_em"] < antes["aberta_em"])]
    urgencia = antes[antes["texto"].str.contains("Requerimento de Urgência", case=False, na=False)]["id_votacao"]
    alvo = re_[re_["id_votacao"].isin(urgencia) & re_["descricao"].str.contains("requerimento", case=False, na=False) & re_["aprovacao"].notna()]
    cita = alvo["descricao"].str.contains("urg", case=False, na=False)
    m["redacao_depende_do_desfecho"] = {
        "requerimentos_de_urgencia_identificados_antes": int(len(alvo)),
        "aprovados": int((alvo["aprovacao"] == 1).sum()),
        "aprovados_cuja_descricao_cita_urgencia_pct": _pct(cita[alvo["aprovacao"] == 1].sum(), (alvo["aprovacao"] == 1).sum()),
        "rejeitados": int((alvo["aprovacao"] == 0).sum()),
        "rejeitados_cuja_descricao_cita_urgencia_pct": _pct(cita[alvo["aprovacao"] == 0].sum(), (alvo["aprovacao"] == 0).sum()),
    }
    classes = re_.groupby("classe_pela_descricao").agg(votacoes=("id_votacao", "size"), aprovadas=("aprovacao", lambda s: int((s == 1).sum())), sem_resultado=("aprovacao", lambda s: int(s.isna().sum())))
    m["classe_pela_descricao"] = {str(k): {c: int(v) for c, v in linha.items()} for k, linha in classes.iterrows()}
    return m
