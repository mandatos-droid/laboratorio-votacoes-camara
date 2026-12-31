"""Escreve os documentos gerados da base: relatório de qualidade e dicionário de dados."""
from __future__ import annotations

from pathlib import Path

from . import contratos, fontes, qualidade

AVISO = "<!-- Gerado por `python -m lab base`. Não edite à mão: mude o código e rode de novo. -->"


def _n(valor: float | int, casas: int = 0) -> str:
    """Número no formato brasileiro."""
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> str:
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "|".join(" --- " for _ in cabecalho) + "|"]
    saida += ["| " + " | ".join(str(c) for c in linha) + " |" for linha in linhas]
    return "\n".join(saida)


def _anos(inicio: str, fim: str) -> str:
    """Anos cobertos por um período de datas ISO, com as duas pontas: "2019–2026" ou "2027"."""
    return inicio[:4] if inicio[:4] == fim[:4] else f"{inicio[:4]}–{fim[:4]}"


ANOS_DO_DESENVOLVIMENTO = _anos(str(fontes.ANO_INICIAL), str(int(contratos.LACRE_INICIO[:4]) - 1))
ANOS_DA_PROVA = _anos(contratos.LACRE_INICIO, str(int(contratos.LACRE_FIM[:4]) - 1))


def _pct_que_difere(rec: dict, leitura: str = "só a base") -> float:
    """Porcentagem das votações que diferem do placar oficial, refeita das contagens.

    `base.json` guarda a porcentagem com três casas; formatá-la com duas arredondaria duas vezes
    (0,7251% vira 0,725 e sai 0,72). As leituras são as da parada 1: "só a base", "perdidas" (soma
    as que valeram e faltam na base) e "todas" (soma ainda as sem quórum).
    """
    fora = rec["so_na_segunda_fonte"]
    faltam = 0 if leitura == "só a base" else rec["sem_voto_individual"]["perdidas"] + fora["fora_com_quorum"]
    faltam += fora["fora_sem_quorum"] if leitura == "todas" else 0
    todas = rec["com_placar_no_arquivo"] + faltam
    return 100 * (rec["votacoes_que_divergem"] + faltam) / todas if todas else 0.0


def relatorio_da_base(medidas: dict) -> str:
    """O texto de `docs/base.md`. Sem votação da prova na captura, as colunas e frases dela não saem."""
    d, p, c = medidas["desenvolvimento"], medidas["prova"], medidas["comportamento"]
    rd, rp = d["reconciliacao"], p["reconciliacao"]
    ha_prova = p["votacoes"] > 0

    def _lados(cabecalho: list[str], linhas: list[list[str]]) -> str:
        """Tabela que perde as colunas da prova quando não há prova a mostrar."""
        ficam = [i for i, nome in enumerate(cabecalho) if ha_prova or "prova" not in nome.lower()]
        return _tabela([cabecalho[i] for i in ficam], [[linha[i] for i in ficam] for linha in linhas])

    def _se_ha_prova(frase: str) -> str:
        return frase if ha_prova else ""

    partes = [AVISO, "", "# Relatório da base", ""]
    partes.append(f"Captura de **{medidas['captura']}**. Fonte: arquivos e API de Dados Abertos da Câmara dos Deputados.")
    partes += ["", f"Dois lados, separados por data: o **desenvolvimento** ({ANOS_DO_DESENVOLVIMENTO}), que regras e modelos usam, e a **prova lacrada** ({ANOS_DA_PROVA}), que nenhum deles lê." + ("" if ha_prova else f" Esta captura não tem votação de {ANOS_DA_PROVA}: os números são todos do desenvolvimento.")]
    partes += ["", "## Veredito", ""]
    veredito = [
        ["A base reconcilia com a fonte (parada 1 do protocolo)", "**Sim**" if not (rd["parada"] or rp["parada"]) else "**Não: parada acionada**", f"Diferem do placar oficial {_n(_pct_que_difere(rd, 'perdidas'), 2)}% das votações no desenvolvimento{_se_ha_prova(f" e {_n(_pct_que_difere(rp, 'perdidas'), 2)}% na prova")}, contando as que a fonte entrega sem voto individual. O limite é {_n(100 * qualidade.MAXIMO_DE_VOTACOES_SEM_RECONCILIAR)}%."],
        ["Dá para reconstruir quem estava em exercício", "**Sim**" if d["universo"]["passa"] and (p["universo"]["passa"] or not ha_prova) else "**Não**", f"De {d['universo']['minimo']} a {d['universo']['maximo']} deputados por votação; {_n(d['universo']['pct_votos_dentro_do_universo'], 3)}% dos votos vêm de quem a reconstrução dá como em exercício."],
        ["O alvo de participação entra", "**Sim**" if d["universo"]["passa"] and (p["universo"]["passa"] or not ha_prova) else "**Não**", f"Condição fixada antes de medir: pelo menos {_n(100 * qualidade.MINIMO_DE_VOTOS_DENTRO_DO_UNIVERSO)}% dos votos dentro do universo e de {qualidade.UNIVERSO_ESPERADO[0]} a {qualidade.UNIVERSO_ESPERADO[1]} deputados em pelo menos {_n(100 * qualidade.MINIMO_DE_VOTACOES_COM_UNIVERSO_ESPERADO)}% das votações."],
        ["Chaves únicas", "**Sim**" if sum(d["chaves_duplicadas"].values()) + sum(p["chaves_duplicadas"].values()) == 0 else "**Não**", "Nenhuma votação, voto ou orientação duplicada."],
    ]
    partes.append(_tabela(["Pergunta", "Resposta", "Evidência"], veredito))

    partes += ["", "## Tamanho", ""]
    linhas = [
        ["Votações nominais do Plenário", _n(d["votacoes"]), _n(p["votacoes"])],
        ["Dias com votação", _n(d["dias"]), _n(p["dias"])],
        ["Sessões", _n(d["sessoes"]), _n(p["sessoes"])],
        ["Linhas de voto", _n(d["votos"]), _n(p["votos"])],
        ["Deputados com voto", _n(d["deputados"]), _n(p["deputados"])],
        ["Período", f"{d['periodo'][0]} a {d['periodo'][1]}", _se_ha_prova(" a ".join(p["periodo"]))],
    ]
    partes.append(_lados(["Medida", f"Desenvolvimento ({ANOS_DO_DESENVOLVIMENTO})", f"Prova lacrada ({ANOS_DA_PROVA})"], linhas))
    partes += ["", _tabela(["Ano", "Votações", "Dias"], [[str(a), _n(v["votacoes"]), _n(v["dias"])] for a, v in sorted({**d["por_ano"], **p["por_ano"]}.items())])]

    partes += ["", "## Reconciliação com o placar oficial", ""]
    partes.append("O arquivo de votações traz um placar, mas ele pode ser calculado a partir dos próprios votos. A conferência independente é o placar que a Câmara escreve no texto do resultado (\"Sim: 340; não: 92\").")
    partes.append("")
    situacoes = ["confere", "diferença pequena", "diferença grande", "votos repetidos", "sem placar no texto", "sem voto aberto"]
    partes.append(_lados(["Situação das votações da base", "Desenvolvimento", "Prova"], [[s, _n(rd["situacao"].get(s, 0)), _n(rp["situacao"].get(s, 0))] for s in situacoes]))
    partes.append("")
    partes.append("- Diferença pequena é de até 5 votos, somando Sim e Não. Em geral é voto verbal computado no texto e ausente do registro eletrônico.")
    partes.append("- Votos repetidos: os votos individuais são idênticos aos de outra votação (mesmos deputados, horários e votos). Fica a que confere com o texto oficial; as outras saem.")
    partes.append(f"- Diferença grande, votos repetidos e votação sem voto aberto saem da avaliação e do histórico: {_n(rd['nao_elegiveis'])} no desenvolvimento{_se_ha_prova(f" e {_n(rp['nao_elegiveis'])} na prova")}. A regra é a mesma dos dois lados e não olha para quem ganhou.")
    sd, sp = rd["sem_voto_individual"], rp["sem_voto_individual"]
    partes += ["", "### Votações que a fonte entrega sem nenhum voto individual", ""]
    partes.append("O texto oficial traz placar, mas nem os arquivos nem a API trazem os votos. Elas não estão na base, porque não há o que prever nem conferir.")
    partes.append("")
    partes.append(_lados(["", "Desenvolvimento", "Prova"], [
        ["Votações do Plenário com placar no texto e sem voto individual", _n(sd["total"]), _n(sp["total"])],
        ["Têm gêmea na base: mesmo dia e mesmo placar (registro duplicado na fonte)", _n(sd["com_gemea_na_base"]), _n(sp["com_gemea_na_base"])],
        ["Eleições para conselhos (voto secreto)", _n(sd["eleicoes"]), _n(sp["eleicoes"])],
        ["**Perdidas: nominais de verdade, sem os votos**", f"**{_n(sd['perdidas'])}**", f"**{_n(sp['perdidas'])}**"],
    ]))
    partes += ["", "### Parada 1, nas duas leituras", ""]
    partes.append(_lados(["Leitura", "Desenvolvimento", "Prova"], [
        ["Só as votações da base: contagem diferente do placar oficial", f"{_n(rd['votacoes_que_divergem'])} de {_n(rd['com_placar_no_arquivo'])} = {_n(_pct_que_difere(rd), 2)}%", f"{_n(rp['votacoes_que_divergem'])} de {_n(rp['com_placar_no_arquivo'])} = {_n(_pct_que_difere(rp), 2)}%"],
        ["Contando também as votações válidas que faltam na base (é a leitura que vale)", f"**{_n(_pct_que_difere(rd, 'perdidas'), 2)}%**", f"**{_n(_pct_que_difere(rp, 'perdidas'), 2)}%**"],
        ["Contando ainda as votações sem quórum que só a segunda fonte tem", f"{_n(_pct_que_difere(rd, 'todas'), 2)}%", f"{_n(_pct_que_difere(rp, 'todas'), 2)}%"],
    ]))
    partes.append("")
    partes.append(f"O limite do protocolo é {_n(100 * qualidade.MAXIMO_DE_VOTACOES_SEM_RECONCILIAR)}%. Ele era {_n(100 * qualidade.LIMITE_ORIGINAL)}% e foi elevado pelo responsável pelo projeto depois de a medida do desenvolvimento dar {_n(qualidade.MEDIDA_QUE_ACIONOU_A_PARADA, 2)}% (decisão D-027). Com a segunda fonte de votos a medida caiu para o valor acima; consultado, o responsável manteve os 3%. É uma mudança feita depois de ver o número, e por isso fica declarada aqui.")
    partes.append("")
    partes.append("A leitura que vale para o veredito acima conta, além das votações da base, as que valeram e não estão nela: as que os arquivos entregam sem voto individual e a segunda fonte não recupera, e as que só a segunda fonte tem, com quórum.")
    partes.append("")
    sld, slp = rd["so_na_segunda_fonte"], rp["so_na_segunda_fonte"]
    partes.append(f"Só na segunda fonte e fora da base: {_n(sld['fora_com_quorum'])} com quórum e {_n(sld['fora_sem_quorum'])} sem quórum no desenvolvimento{_se_ha_prova(f"; {_n(slp['fora_com_quorum'])} e {_n(slp['fora_sem_quorum'])} na prova")}. As sem quórum não produziram resultado. Na numeração do painel de votação de 2019–2024 há 210 números que não aparecem em nenhuma sessão varrida; não foi possível verificar o que são. Essa contagem é do primeiro experimento e não foi refeita para 2025–2026.")

    partes += ["", "## Horários", ""]
    hd, hp = d["horarios"], p["horarios"]
    linhas = [
        ["Votações que não são a primeira do dia", f"{_n(hd['nao_sao_a_primeira_do_dia'])} ({_n(100 * hd['nao_sao_a_primeira_do_dia'] / d['votacoes'], 1)}%)", f"{_n(hp['nao_sao_a_primeira_do_dia'])} ({_n(100 * hp['nao_sao_a_primeira_do_dia'] / max(p['votacoes'], 1), 1)}%)"],
        ["Votações por dia, mediana", _n(hd["votacoes_por_dia_mediana"], 1), _n(hp["votacoes_por_dia_mediana"], 1)],
        ["Abrem antes de a anterior do dia encerrar", _n(hd["abrem_antes_de_a_anterior_encerrar"]), _n(hp["abrem_antes_de_a_anterior_encerrar"])],
        ["Encerram depois da meia-noite", _n(hd["encerram_no_dia_seguinte"]), _n(hp["encerram_no_dia_seguinte"])],
        ["Votos com horário posterior ao registro do resultado", _n(hd["votos_depois_do_registro"]), _n(hp["votos_depois_do_registro"])],
        ["Abertura depois do encerramento (seria erro)", _n(hd["abertura_depois_do_encerramento"]), _n(hp["abertura_depois_do_encerramento"])],
    ]
    partes.append(_lados(["Medida", "Desenvolvimento", "Prova"], linhas))
    partes.append("")
    partes.append("Consequências: uma votação só conta como encerrada no maior entre o registro do resultado e o último voto; e uma votação do mesmo dia só entra no horizonte H2 se encerrou antes de a seguinte abrir.")

    partes += ["", "## O que se sabe do objeto antes da votação", ""]
    linhas = []
    for tipo, rotulo in (("abertura", "Registro de abertura da votação"), ("apresentacao", "Última apresentação na proposição")):
        a, b = d["registros_previos"][tipo], p["registros_previos"][tipo]
        linhas.append([rotulo, f"{_n(a['pct'], 1)}%", f"{_n(a['pct_publicos_antes_da_abertura'], 1)}%", f"{_n(100 * a['publicos_antes_do_dia'] / d['votacoes'], 1)}%", f"{_n(b['pct_publicos_antes_da_abertura'], 1)}%"])
    partes.append(_lados(["Registro", "Existe (desenv.)", "Público antes da abertura (desenv.)", "Público na véspera (desenv.)", "Público antes da abertura (prova)"], linhas))
    partes.append("")
    partes.append(f"A proposição afetada e o seu tipo existem para quase todas as votações (faltam em {d['sem_proposicao']} no desenvolvimento{_se_ha_prova(f" e {p['sem_proposicao']} na prova")}). O texto que descreve o que está sendo votado é bem mais raro, sobretudo na véspera.")

    eo, ep, co = d["objeto"], p["objeto"], c["objeto"]
    partes += ["", "## Qual objeto está sendo votado", ""]
    partes.append("A fonte não diz se a votação é sobre o texto-base, uma emenda, um destaque ou um requerimento. A base identifica isso por regra, usando só registros oficiais anteriores ao voto (`objeto_previo`). Uma segunda identificação, que usa também a descrição do resultado (`objeto_auditado`), serve de régua e nunca de entrada.")
    partes.append("")
    partes.append(_lados(["Medida", "Desenvolvimento", "Prova"], [
        ["Objeto identificado na abertura (H2)", f"{_n(100 * eo['cobertura_na_abertura'], 1)}%", f"{_n(100 * (ep['cobertura_na_abertura'] or 0), 1)}%"],
        ["Identificação de confiança alta", f"{_n(100 * eo['por_confianca'].get('alta', 0) / eo['votacoes'], 0)}%", f"{_n(100 * ep['por_confianca'].get('alta', 0) / max(ep['votacoes'], 1), 0)}%"],
        ["Identificação de confiança baixa", f"{_n(100 * eo['por_confianca'].get('baixa', 0) / eo['votacoes'], 0)}%", f"{_n(100 * ep['por_confianca'].get('baixa', 0) / max(ep['votacoes'], 1), 0)}%"],
    ]))
    partes.append("")
    partes.append(f"- No desenvolvimento, a identificação prévia cai na mesma família da auditada (texto-base, emenda, destaque, requerimento) em {_n(100 * co['geral']['acerto_de_grupo'], 1)}% das votações identificadas, e na mesma classe em {_n(100 * co['geral']['acerto_de_classe_verificavel'], 1)}%.")
    partes.append(f"- Por confiança: alta, {_n(100 * co['por_confianca']['alta']['acerto_de_grupo'], 1)}% na família; média, {_n(100 * co['por_confianca']['media']['acerto_de_grupo'], 1)}%; baixa, {_n(100 * co['por_confianca']['baixa']['acerto_de_grupo'], 1)}%.")
    partes.append("- Na véspera (H1) a visão não entrega o objeto: só o dia, a proposição afetada e o tipo dela. Entregar o que já estava registrado dependeria do que aconteceu no próprio dia.")
    partes.append("- Fraquezas: requerimentos de andamento são reconhecidos pela falta de registro, sem a espécie; a régua também é regra e ainda não foi conferida por gente. Há uma amostra de 150 votações em `docs/curadoria/objetos-amostra.csv` para essa conferência.")
    partes.append("- Identificadas na abertura, por ano: " + "; ".join(f"{ano}, {_n(100 * v['cobertura_na_abertura'], 1)}%" for ano, v in sorted({**eo["por_ano"], **ep["por_ano"]}.items())) + ".")

    partes += ["", "## Orientação das bancadas", "", "![De onde vem a orientação que vale para cada voto](base-cobertura-da-orientacao.png)", ""]
    od, op = d["orientacoes"], p["orientacoes"]
    partes.append(_lados(["Medida", "Desenvolvimento", "Prova"], [
        ["Votações com alguma orientação", f"{_n(od['votacoes_com_alguma'])} de {_n(d['votacoes'])}", f"{_n(op['votacoes_com_alguma'])} de {_n(p['votacoes'])}"],
        ["Votações com orientação do Governo", _n(od["com_orientacao_do_governo"]), _n(op["com_orientacao_do_governo"])],
        ["Linhas de bancada sem orientação preenchida", f"{_n(od['linhas_sem_valor'])} de {_n(od['linhas'])}", f"{_n(op['linhas_sem_valor'])} de {_n(op['linhas'])}"],
        ["Bancadas que a tabela de referência não conhece", _n(len(od["bancadas_desconhecidas"])), _n(len(op["bancadas_desconhecidas"]))],
    ]))
    partes.append("")
    partes.append("- A fonte trunca o nome dos blocos. A composição dos truncados veio de documento oficial e está em `lab/referencia/bancadas.csv`, com o endereço de cada fonte.")
    partes.append("- Precedência: linha do próprio partido, depois federação, depois bloco.")
    partes.append("- Linha própria vazia vale como \"não orientou\": o partido não herda a orientação do bloco naquela votação.")
    partes.append("- A tabela não tem datas de entrada e saída de cada partido em cada bloco, porque a fonte não as informa.")
    if ha_prova:
        partes.append("- Na prova, a tabela de bancadas não pode ser conferida contra os votos, porque o período está lacrado. É um risco declarado do horizonte H3.")

    partes += ["", "## Deputados em exercício e partido", ""]
    partes.append(_lados(["Medida", "Desenvolvimento", "Prova"], [
        ["Deputados em exercício por votação", f"{d['universo']['minimo']} a {d['universo']['maximo']}", f"{p['universo']['minimo']} a {p['universo']['maximo']}"],
        ["Votos de quem a reconstrução não dá como em exercício", f"{_n(d['universo']['votos_fora_do_universo'])} de {_n(d['votos'])}", f"{_n(p['universo']['votos_fora_do_universo'])} de {_n(p['votos'])}"],
        ["Partido na linha do voto igual ao último partido do histórico", f"{_n(d['partido_voto_igual_ao_historico_pct'], 2)}%", f"{_n(p['partido_voto_igual_ao_historico_pct'], 2)}%"],
    ]))

    partes += ["", "## Só no desenvolvimento: comportamento", "", f"Daqui em diante os números olham para o sentido do voto. Por isso existem só para {ANOS_DO_DESENVOLVIMENTO}.", "", "![O que acontece com as 513 cadeiras](base-composicao-dos-votos.png)", ""]
    comp = c["composicao_sobre_o_universo_pct"]["todos"]
    partes.append(f"- Sem registro de voto: {_n(comp['Sem registro'], 1)}% das cadeiras em exercício. Abstenção: {_n(comp['Abstenção'], 2)}%. Obstrução: {_n(comp['Obstrução'], 1)}%.")
    partes.append(f"- Votações disputadas (de 40% a 60% de Sim): {_n(c['pct_votacoes_disputadas'], 1)}%.")
    partes += ["", "![Quem segue a orientação, conforme a origem dela](base-concordancia-com-orientacao.png)", ""]
    via = c["concordancia_com_orientacao_pct"]["por_via"]
    partes.append(_tabela(["Origem da orientação", "Votos", "Iguais à orientação"], [[k, _n(v["votos"]), f"{_n(v['pct'], 1)}%"] for k, v in sorted(via.items())]))
    partes.append("")
    partes.append("A orientação de bloco é seguida bem menos que a do próprio partido ou da federação. Partidos que estão no nome do bloco (UNIÃO, PP) têm concordância tão baixa quanto os que entraram por documento, o que indica disciplina menor, e não erro de mapeamento.")

    r = c["redacao_depende_do_desfecho"]
    partes += ["", "### A descrição oficial não serve de entrada", ""]
    partes.append("A descrição do resultado é escrita depois do voto. Mesmo sem as palavras de desfecho, a forma como ela nomeia o objeto pode variar com o resultado, e não há como provar que não varia. Por isso `classe_pela_descricao` é tratada como resultado e não como entrada (decisão D-012).")
    partes.append("")
    partes.append(f"Um indício, que não é prova: entre {r['requerimentos_de_urgencia_identificados_antes']} votações cuja proposição tinha um requerimento de urgência como último registro anterior, a descrição cita \"urgência\" em {_n(r['aprovados_cuja_descricao_cita_urgencia_pct'], 0)}% das {r['aprovados']} aprovadas e em {_n(r['rejeitados_cuja_descricao_cita_urgencia_pct'], 0)}% das {r['rejeitados']} rejeitadas. A revisão independente mostrou que parte das rejeitadas vota outro requerimento da mesma proposição, de modo que a comparação mistura objetos.")

    partes += ["", "## O que foi visto da prova lacrada nesta etapa", ""]
    if ha_prova:
        partes.append(f"Só estrutura: nomes de colunas, contagens de linhas, votações e dias por ano, chaves, reconciliação de placar, horários, cobertura de campos, nomes das bancadas, origem da orientação, tamanho do universo em exercício, quantas votações têm o objeto identificado antes do voto (por método e confiança) e quantas votações têm placar no texto e nenhum voto individual. Nenhuma taxa de Sim, nenhuma concordância com orientação, nenhuma regra simples e nenhum modelo foram calculados em {ANOS_DA_PROVA}.")
    else:
        partes.append(f"Nada: a captura não tem votação de {ANOS_DA_PROVA}.")
    partes.append("")
    partes.append(f"O período de {_anos(*contratos.PRIMEIRA_PROVA)} foi a primeira prova lacrada até 30/12/2026 e passou a desenvolvimento (decisões D-083 e D-086). As medidas da base como estavam no primeiro experimento ficam em `relatorios/experimento-1/base.json`.")
    return "\n".join(partes) + "\n"


def dicionario(medidas: dict) -> str:
    d, p = medidas["desenvolvimento"], medidas["prova"]
    partes = [AVISO, "", "# Dicionário de dados", ""]
    partes.append(f"Tabelas canônicas da captura de **{medidas['captura']}**. A definição vive em `lab/contratos.py`; este documento é gerado a partir dela e das tabelas gravadas.")
    partes += ["", "## Como ler", ""]
    partes.append(_tabela(["Uso", "Significado"], [
        ["chave", "Identifica a linha ou liga tabelas."],
        ["premissa", "Dado pela condição da previsão: a votação acontece e o objeto é conhecido. Vale em todos os horizontes."],
        ["entrada", "Pode virar variável, se a linha já era pública no corte."],
        ["alvo", "O que se quer prever."],
        ["resultado", "Desfecho de uma votação. Só fica visível depois que ela encerra; nunca entra na previsão dela mesma."],
        ["auditoria", "Serve para conferir a base. Não entra em modelo."],
    ]))
    partes += ["", "## Quando cada informação se torna pública", ""]
    partes.append(_tabela(["Tabela", "Grão", "Pública a partir de"], [[f"`{t.nome}`", t.grao, t.publico_em] for t in contratos.TABELAS]))
    partes += ["", "Os horários da fonte estão em hora de Brasília, sem fuso. O acesso é sempre por corte: uma linha existe para a previsão só se `publico_em` for estritamente anterior ao instante de corte.", ""]
    partes.append("```mermaid\nflowchart LR\n  A[\"0h do dia da sessão<br/><b>corte H1</b>\"] --> B[\"votações anteriores<br/>do mesmo dia encerram\"] --> C[\"primeiro voto<br/><b>corte H2 e H3</b>\"] --> D[\"último voto e registro<br/>do resultado<br/><b>encerrada_em</b>\"]\n  O[\"orientação das bancadas<br/>sem horário na fonte\"] -. só em H3 .-> C\n```")
    for t in contratos.TABELAS:
        partes += ["", f"## `{t.nome}`", "", t.grao, ""]
        partes.append(f"- Chave: {', '.join(f'`{c}`' for c in t.chave)}")
        partes.append(f"- Linhas: {_n(d['linhas_por_tabela'][t.nome])} no desenvolvimento e {_n(p['linhas_por_tabela'][t.nome])} na prova")
        partes.append(f"- Lado do lacre decidido por `{t.lado_do_lacre}`")
        partes.append("")
        vazios = d["vazios_por_coluna_pct"][t.nome]
        partes.append(_tabela(["Coluna", "Tipo", "Uso", "Origem", "Descrição", "Vazios"], [[f"`{c.nome}`", c.tipo, c.uso, c.origem.replace("|", "\\|"), c.descricao, f"{_n(vazios[c.nome], 1)}%"] for c in t.colunas]))
    partes += ["", "## Arquivos de origem", ""]
    partes.append(_tabela(["Arquivo", "Bytes", "SHA-256 (início)"], [[f"`{nome}`", _n(meta["bytes"]), f"`{meta['sha256'][:16]}`"] for nome, meta in sorted(medidas["arquivos"].items())]))
    partes += ["", "## O que ficou fora desta versão", ""]
    partes.append("- Votações de comissões e votações simbólicas do Plenário (sem voto individual).")
    partes.append("- `votacoesObjetos`: em média 38 objetos possíveis por votação, sem indicação de qual foi votado. Está no bruto, não no canônico.")
    partes.append("- Texto, autores e temas das proposições; frentes e comissões; notícias e redes sociais.")
    return "\n".join(partes) + "\n"
