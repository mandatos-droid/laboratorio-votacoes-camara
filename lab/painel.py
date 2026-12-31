"""O painel dos ciclos: uma página só, `relatorios/painel.html`, feita dos JSON de `relatorios/`.

    python -m lab painel

Lê `ciclo-<n>.json` (n >= 2), `execucoes.jsonl` e `prova.json`. Não mede nada: todo número é o do
arquivo, só formatado; os do topo são contagens de ciclos, candidatos e horizontes. A página não
busca nada fora dela, e todo texto que vem dos arquivos passa por `_t`, que o escapa.
"""

from __future__ import annotations

import html
import json
import math
import re
from collections.abc import Iterable, Sequence
from pathlib import Path

from . import medidas
from .contrato_do_laboratorio import (
    COBERTURA_ACEITA,
    COMPARACOES_ANTES_DO_LABORATORIO,
    NIVEL_DO_INTERVALO,
    PRIMEIRO_CICLO,
    SEM_VEREDITO,
    SITUACOES,
    USOS_DA_RODADA_3_ANTES_DO_LABORATORIO,
    VENCE_O_PLACAR,
)
from .laboratorio import ler_livro_de_execucoes

DESTINO = "relatorios/painel.html"
PROVA = "relatorios/prova.json"
AVISO = "Ganho no laboratório não é resultado: só a segunda prova confirma"
A_CONFIRMAR = "a confirmar por revisão independente"
VAZIO = "–"
ALVO = {"voto": "voto: Sim ou Não, entre quem votou Sim ou Não", "participacao": "participação: o deputado em exercício registra Sim ou Não, ou não", "placar": "placar: quantos votos Sim a votação terá, com intervalo de 95%"}
SEM_CAMPEAO = "não há campeão neste alvo; a referência é a melhor regra"
REFERENCIA_ESTREITA = "A referência independente supõe votos independentes e é estreita de propósito: já se sabia que ela erra muito. Vencê-la sozinha não quer dizer nada. Por isso o candidato tem de vencer a de menor escore entre ela e a sem-modelo, que é o mesmo intervalo para toda votação, tirado do placar no treino."
SEM_CAMPEAO_DO_PLACAR = "Ganho no placar não cria campeão."
CLASSE_DO_VEREDITO = {medidas.VENCE_COM_RELEVANCIA: "com", medidas.VENCE_SEM_RELEVANCIA: "sem", medidas.NAO_VENCE: "nao", SEM_VEREDITO: "falta", VENCE_O_PLACAR: "com"}


# ---------------------------------------------------------------------------------------
# Leitura e formatação
# ---------------------------------------------------------------------------------------


def ler_ciclos(raiz: Path) -> list[dict]:
    achados = []
    for arquivo in (raiz / "relatorios").glob("ciclo-*.json"):
        numero = re.fullmatch(r"ciclo-(\d+)\.json", arquivo.name)
        if numero and int(numero[1]) >= PRIMEIRO_CICLO:
            achados.append(json.loads(arquivo.read_text(encoding="utf-8")))
    return sorted(achados, key=lambda c: c["ciclo"])


def ler_execucoes(raiz: Path) -> list[dict]:
    """Uma por execução, na ordem do início: a linha do fim, se houver, por cima da do início."""
    por_execucao: dict[str, dict] = {}
    for linha in ler_livro_de_execucoes(raiz):
        anterior = por_execucao.setdefault(linha["execucao"], {"inicio": linha["quando"]})
        anterior.update(linha)
    return list(por_execucao.values())


def _t(valor: object) -> str:
    return html.escape(str(valor), quote=True)


def _n(valor: float | None, casas: int = 4, sinal: bool = False) -> str:
    """Número em português: vírgula decimal, ponto de milhar e sinal de menos de verdade."""
    if valor is None:
        return VAZIO
    texto = f"{valor:{'+' if sinal else ''},.{casas}f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "−")


def _pct(fracao: float | None) -> str:
    return VAZIO if fracao is None else f"{_n(100 * fracao, 1)}%"


def _rodada(nome: str) -> str:
    return nome.replace("rodada-", "Rodada\u00a0")  # não quebra entre as duas


def _tabela(titulo: str, cabecalho: Sequence[str], linhas: Iterable[Sequence[str]], numericas: Iterable[int] = ()) -> str:
    """As células chegam já em HTML."""
    numericas = set(numericas)
    classe = lambda i: ' class="n"' if i in numericas else ""
    cabeca = "".join(f'<th scope="col"{classe(i)}>{c}</th>' for i, c in enumerate(cabecalho))
    corpo = "".join("<tr>" + "".join(f"<td{classe(i)}>{c}</td>" for i, c in enumerate(linha)) + "</tr>" for linha in linhas)
    return f'<div class="rola"><table><caption>{titulo}</caption><thead><tr>{cabeca}</tr></thead><tbody>{corpo}</tbody></table></div>'


def _veredito(texto: str) -> str:
    """O texto sempre, com um círculo ao lado: cheio, pela metade, vazio ou tracejado (sem veredito)."""
    return f'<span class="veredito"><i class="v-{CLASSE_DO_VEREDITO.get(texto, "nao")}" aria-hidden="true"></i>{_t(texto)}</span>'


# ---------------------------------------------------------------------------------------
# Gráfico
# ---------------------------------------------------------------------------------------

LARGURA, ESQUERDA, DIREITA = 600, 84, 16
ALTURA_DA_LINHA, ALTURA_DO_NOME, TOPO, BASE = 22, 24, 26, 48


def _marca(i: int, x: float, y: float) -> str:
    """Uma forma por candidato, além da cor."""
    formas = (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5"/>',
        f'<rect x="{x - 4.5:.1f}" y="{y - 4.5:.1f}" width="9" height="9"/>',
        f'<path d="M{x:.1f} {y - 6:.1f}l6 6l-6 6l-6 -6z"/>',
        f'<path d="M{x:.1f} {y - 6:.1f}l6 11h-12z"/>',
        f'<path d="M{x:.1f} {y + 6:.1f}l6 -11h-12z"/>',  # esta e a próxima só existem no placar: duas referências e quatro candidatos
        f'<path d="M{x - 2:.1f} {y - 6:.1f}h4v4h4v4h-4v4h-4v-4h-4v-4h4z"/>',
    )
    return f'<g class="marca s{i + 1}">{formas[i % len(formas)]}</g>'


def _ponto(i: int, r: str, y: float, dica: str, valor: float, intervalo: Sequence[float] | None) -> str:
    """Uma linha do gráfico: a rodada, a barra do intervalo e a marca. `valor` e `intervalo` já em posição."""
    meio = y + ALTURA_DA_LINHA / 2
    barra = f'<line class="barra s{i + 1}" x1="{intervalo[0]:.1f}" x2="{intervalo[1]:.1f}" y1="{meio:.1f}" y2="{meio:.1f}"/>' if intervalo else ""
    return (
        f'<g class="ponto" tabindex="0" role="img" aria-label="{_t(dica)}" data-dica="{_t(dica)}">'
        f'<rect class="alvo" x="0" y="{y}" width="{LARGURA}" height="{ALTURA_DA_LINHA}"/>'
        f'<text class="fraco" x="10" y="{meio + 4:.1f}">{_t(_rodada(r))}</text>'
        f"{barra}{_marca(i, valor, meio)}</g>"
    )


def _legenda(nomes: Sequence[str]) -> str:
    itens = "".join(f'<li><svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true">{_marca(i, 7, 7)}</svg>{_t(c)}</li>' for i, c in enumerate(nomes))
    return f'<ul class="legenda">{itens}</ul>'


def _passo(extensao: float) -> float:
    """Passo redondo (1, 2 ou 5 vezes potência de dez) que dá de quatro a oito marcas no eixo."""
    bruto = extensao / 8
    potencia = 10 ** math.floor(math.log10(bruto))
    return next(m * potencia for m in (1, 2, 5, 10) if m * potencia >= bruto)


def _grafico(horizonte: str, candidatos: Sequence[str], medido: dict[str, dict]) -> str:
    """Diferença de log loss para a referência, por candidato e rodada, com o intervalo de 95%."""
    comparacoes = {(c, r): medido[r]["candidatos"][c]["comparacao"] for c in candidatos for r in medido}
    diferencas = {chave: c and c["diferenca_de_log_loss"] for chave, c in comparacoes.items()}
    extremos = [0.0, *(v for d in diferencas.values() if d for v in (d["valor"], *d["intervalo"]))]
    menor, maior = min(extremos), max(extremos)
    folga = 0.06 * (maior - menor) or 0.01
    menor, maior = menor - folga, maior + folga
    x = lambda v: ESQUERDA + (v - menor) / (maior - menor) * (LARGURA - ESQUERDA - DIREITA)
    fim = TOPO + len(candidatos) * (ALTURA_DO_NOME + ALTURA_DA_LINHA * len(medido))
    passo = _passo(maior - menor)
    casas = max(0, -math.floor(math.log10(passo) + 1e-9))
    partes = []
    for k in range(math.ceil(menor / passo), math.floor(maior / passo) + 1):
        partes.append(f'<line class="grade" x1="{x(k * passo):.1f}" x2="{x(k * passo):.1f}" y1="{TOPO}" y2="{fim}"/><text class="fraco" x="{x(k * passo):.1f}" y="{fim + 16}" text-anchor="middle">{_n(k * passo, casas)}</text>')
    partes.append(f'<line class="zero" x1="{x(0):.1f}" x2="{x(0):.1f}" y1="{TOPO - 6}" y2="{fim}"/>')
    # O lado estreito do zero pode não caber: cada legenda se ancora na ponta do gráfico.
    partes.append(f'<text class="fraco" x="{ESQUERDA}" y="12">← candidato melhor</text><text class="fraco" x="{LARGURA - DIREITA}" y="12" text-anchor="end">candidato pior →</text>')
    partes.append(f'<text x="{(ESQUERDA + LARGURA - DIREITA) / 2:.0f}" y="{fim + 36}" text-anchor="middle">Diferença de log loss: candidato menos referência</text>')
    y = TOPO
    for i, candidato in enumerate(candidatos):
        partes.append(f'<text class="nome" x="0" y="{y + 16}">{_t(candidato)}</text>')
        y += ALTURA_DO_NOME
        for r in medido:
            d, meio = diferencas[candidato, r], y + ALTURA_DA_LINHA / 2
            veredito = medido[r]["candidatos"][candidato]["veredito"]
            if d is None:
                partes.append(f'<text class="fraco" x="10" y="{meio + 4:.1f}">{_t(_rodada(r))}: {_t(veredito)}</text>')
                y += ALTURA_DA_LINHA
                continue
            dica = f"{candidato}, {_rodada(r)}: {_n(d['valor'], sinal=True)} (de {_n(d['intervalo'][0], sinal=True)} a {_n(d['intervalo'][1], sinal=True)}), {veredito}"
            partes.append(_ponto(i, r, y, dica, x(d["valor"]), [x(v) for v in d["intervalo"]]))
            y += ALTURA_DA_LINHA
    return (
        f'<figure><figcaption>{_t(horizonte)}: diferença de cada candidato para a referência, por rodada, com intervalo de 95%. À esquerda do zero o candidato é melhor.</figcaption>'
        f'{_legenda(candidatos)}<div class="rola"><svg class="grafico" viewBox="0 0 {LARGURA} {fim + BASE}" role="group" aria-label="Diferença de log loss em {_t(horizonte)}">{"".join(partes)}</svg></div></figure>'
    )


def _grafico_da_cobertura(horizonte: str, medido: dict[str, dict]) -> str:
    """Cobertura de cada método, por rodada, com o intervalo de 95%, a linha da meta e a faixa aceita."""
    metodos = _metodos_do_placar(medido)
    valores = {(m, r): dele["medidas"]["cobertura"] for m, das_rodadas in metodos.items() for r, dele in das_rodadas.items()}
    menor = min(COBERTURA_ACEITA[0], *(v for c in valores.values() for v in (c["valor"], *(c["intervalo"] or ()))))
    menor = max(0.0, math.floor(10 * menor - 1e-9) / 10)  # o eixo vai do décimo de baixo até 100%
    x = lambda v: ESQUERDA + (v - menor) / (1 - menor) * (LARGURA - ESQUERDA - DIREITA)
    fim = TOPO + sum(ALTURA_DO_NOME + ALTURA_DA_LINHA * len(das_rodadas) for das_rodadas in metodos.values())
    piso, teto = COBERTURA_ACEITA
    partes = [f'<rect class="aceita" x="{x(piso):.1f}" y="{TOPO}" width="{x(teto) - x(piso):.1f}" height="{fim - TOPO}"/>']
    passo = 0.1 if menor < 0.75 else 0.05
    for k in range(round((1 - menor) / passo) + 1):
        v = menor + k * passo
        partes.append(f'<line class="grade" x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{TOPO}" y2="{fim}"/><text class="fraco" x="{x(v):.1f}" y="{fim + 16}" text-anchor="middle">{_n(100 * v, 0)}%</text>')
    partes.append(f'<line class="zero" x1="{x(NIVEL_DO_INTERVALO):.1f}" x2="{x(NIVEL_DO_INTERVALO):.1f}" y1="{TOPO - 6}" y2="{fim}"/>')
    partes.append(f'<text class="fraco" x="{LARGURA - DIREITA}" y="12" text-anchor="end">linha: meta de {_n(100 * NIVEL_DO_INTERVALO, 0)}%; faixa: {_n(100 * piso, 0)}% a {_n(100 * teto, 0)}%</text>')
    partes.append(f'<text x="{(ESQUERDA + LARGURA - DIREITA) / 2:.0f}" y="{fim + 36}" text-anchor="middle">Cobertura: parcela das votações com o placar real dentro do intervalo</text>')
    y = TOPO
    for i, (metodo, das_rodadas) in enumerate(metodos.items()):
        partes.append(f'<text class="nome" x="0" y="{y + 16}">{_t(metodo)}</text>')
        y += ALTURA_DO_NOME
        for r, dele in das_rodadas.items():
            c = valores[metodo, r]
            de_a = f" (de {_pct(c['intervalo'][0])} a {_pct(c['intervalo'][1])})" if c["intervalo"] else ""
            dica = f"{metodo}, {_rodada(r)}: cobertura {_pct(c['valor'])}{de_a}, {dele.get('veredito') or _papel(medido[r], metodo)}"
            partes.append(_ponto(i, r, y, dica, x(c["valor"]), c["intervalo"] and [x(v) for v in c["intervalo"]]))
            y += ALTURA_DA_LINHA
    return (
        f'<figure><figcaption>{_t(horizonte)}: cobertura de cada método, por rodada, com intervalo de 95%. A meta é {_n(100 * NIVEL_DO_INTERVALO, 0)}%, e quem fica fora da faixa não vence.</figcaption>'
        f'{_legenda(list(metodos))}<div class="rola"><svg class="grafico" viewBox="0 0 {LARGURA} {fim + BASE}" role="group" aria-label="Cobertura em {_t(horizonte)}">{"".join(partes)}</svg></div></figure>'
    )


# ---------------------------------------------------------------------------------------
# Partes da página
# ---------------------------------------------------------------------------------------


def _linhas_do_horizonte(candidatos: Sequence[str], medido: dict[str, dict]) -> Iterable[list[str]]:
    for candidato in candidatos:
        for r, dele in medido.items():
            c, veredito = dele["candidatos"][candidato]["comparacao"], _veredito(dele["candidatos"][candidato]["veredito"])
            comum = [_t(candidato), _t(_rodada(r)), _n(dele["onde_e_medido"]["dias"], 0)]
            if c is None:
                yield [*comum, *[VAZIO] * 4, veredito]
                continue
            baixo, alto = c["diferenca_de_log_loss"]["intervalo"]
            yield [
                *comum,
                _n(c["log_loss"]["metodo"]),
                f"{_t(dele['referencia']['metodo'])} ({_n(dele['referencia']['log_loss'])})",
                f"{_n(c['reducao_percentual'], 1)}%",
                f"{_n(baixo, sinal=True)} a {_n(alto, sinal=True)}",
                veredito,
            ]


def _metodos_do_placar(medido: dict[str, dict]) -> dict[str, dict[str, dict]]:
    """As referências e cada candidato, por rodada."""
    nomes = lambda campo: dict.fromkeys(m for dele in medido.values() for m in dele[campo])
    return {m: {r: dele[campo][m] for r, dele in medido.items()} for campo in ("referencias", "candidatos") for m in nomes(campo)}


def _papel(dele: dict, metodo: str) -> str:
    """O que o método é naquela rodada."""
    if metodo not in dele["referencias"]:
        return "candidato"
    return "referência a vencer" if metodo == dele["referencia_a_vencer"] else "a outra referência"


def _medidas_do_placar(medido: dict[str, dict]) -> Iterable[list[str]]:
    for metodo, das_rodadas in _metodos_do_placar(medido).items():
        for r, dele in das_rodadas.items():
            m = dele["medidas"]
            baixo, alto = m["cobertura"]["intervalo"] or (None, None)
            yield [
                _t(metodo),
                _t(_rodada(r)),
                _t(_papel(medido[r], metodo)),
                _n(medido[r]["onde_e_medido"]["dias"], 0),
                _pct(m["cobertura"]["valor"]),
                VAZIO if baixo is None else f"{_pct(baixo)} a {_pct(alto)}",
                *(_n(m[nome]["valor"], 1) for nome in ("largura", "escore", "erro_do_ponto")),
            ]


def _diferenca_de_escore(comparacao: dict) -> str:
    intervalo = comparacao["diferenca_de_escore"]["intervalo"]
    return VAZIO if intervalo is None else f"{_n(intervalo[0], 1, sinal=True)} a {_n(intervalo[1], 1, sinal=True)}"


def _vereditos_do_placar(medido: dict[str, dict]) -> Iterable[list[str]]:
    sim_ou_nao = lambda valor: VAZIO if valor is None else "sim" if valor else "não"
    for candidato in dict.fromkeys(c for dele in medido.values() for c in dele["candidatos"]):
        for r in medido:
            dele = medido[r]["candidatos"][candidato]
            yield [
                _t(candidato),
                _t(_rodada(r)),
                _t(dele["comparacao"]["referencia"]),
                _diferenca_de_escore(dele["comparacao"]),
                *(sim_ou_nao(dele["condicoes"][c]) for c in ("escore_menor_que_o_da_referencia", "cobertura_na_faixa_aceita", "intervalo_da_cobertura_contem_95")),
                _veredito(dele["veredito"]),
                _t("; ".join(dele["motivos"])) or VAZIO,
                "; ".join(f"{_t(c['referencia'])}: {_diferenca_de_escore(c)}" for c in dele["comparacoes_informativas"]),
            ]


def _placar_do_horizonte(horizonte: str, medido: dict[str, dict]) -> str:
    por_cento = lambda v: f"{_n(100 * v, 0)}%"
    meta, piso, teto = map(por_cento, (NIVEL_DO_INTERVALO, *COBERTURA_ACEITA))
    das_medidas = ["Método", "Rodada", "Papel", "Dias", f"Cobertura (meta {meta}, aceita de {piso} a {teto})", "Cobertura, intervalo de 95%", "Largura, em votos", "Escore (menor é melhor)", "Erro do ponto, em votos"]
    dos_vereditos = ["Candidato", "Rodada", "Referência a vencer", "Diferença de escore, intervalo de 95%", "1. Escore menor", f"2. Cobertura de {piso} a {teto}", f"3. Intervalo da cobertura contém {meta}", "Veredito", "Motivos", "Contra a outra referência (informativo)"]
    escolhidas = "; ".join(f"{_rodada(r)}, {dele['referencia_a_vencer']}" for r, dele in medido.items())
    primeiro = next(iter(medido.values()))["ponto"]
    nota = f"O ponto é o mesmo para todos, menos o sem-modelo: {primeiro['campeao_do_voto']} vezes {primeiro['regra_de_participacao']}. O do sem-modelo é a mediana do placar no treino."
    return (
        f"<p><strong>Referência a vencer:</strong> {_t(escolhidas)}.</p><p>{_t(REFERENCIA_ESTREITA)}</p>{_grafico_da_cobertura(horizonte, medido)}"
        f"{_tabela(f'{_t(horizonte)}: cada método de intervalo nas votações de teste', das_medidas, _medidas_do_placar(medido), range(3, 9))}"
        f'<p class="fraco">{_t(nota)}</p>'
        f"{_tabela(f'{_t(horizonte)}: as três condições de cada candidato; ele só vence se cumprir todas', dos_vereditos, _vereditos_do_placar(medido), (3,))}"
    )


def _descricoes(horizonte: str, medido: dict[str, dict]) -> str:
    """Uma tabela por variável e rodada: a parcela de um valor pode mudar muito de uma rodada para outra.

    Sem campeão (`campeao` nulo, no alvo de participação), as colunas dele e da diferença não aparecem.
    """
    saida = []
    for variavel, r, d in sorted(((v, r, d) for r, dele in medido.items() for v, d in dele["descricoes"].items()), key=lambda x: x[:2]):
        candidatos = sorted({c for v in d["valores"].values() for c in v["log_loss_dos_candidatos"]})
        tem_campeao = d["campeao"] is not None
        se_houver = lambda *celulas: celulas if tem_campeao else ()
        unidade = "votos" if tem_campeao else "linhas"
        cabecalho = [_t(variavel), unidade.capitalize(), f"Parcela {'dos' if tem_campeao else 'das'} {unidade}", f"{_t(d['melhor_regra'])}", *se_houver(f"{_t(d['campeao'])} (campeão)"), *map(_t, candidatos), *se_houver("Parte da diferença entre campeão e regra", "A mesma parte, em log loss por voto")]
        linhas = [
            [_t(valor), _n(v["votos"], 0), _pct(v["parcela_dos_votos"]), _n(v["log_loss_da_melhor_regra"]), *se_houver(_n(v["log_loss_do_campeao"])), *(_n(v["log_loss_dos_candidatos"][c]) for c in candidatos), *se_houver(_pct(v["contribuicao_para_a_diferenca"]), _n(v["contribuicao_em_log_loss"], sinal=True))]
            for valor, v in d["valores"].items()
        ]
        saida.append(_tabela(f"{_t(horizonte)}, {_t(_rodada(r))}: log loss por {_t(variavel)}, no {_t(d["onde"])}; não vale para o ganho", cabecalho, linhas, range(1, len(cabecalho))))
        nota = f"Diferença total de log loss, campeão menos {_t(d['melhor_regra'])}: {_n(d['diferenca_total_de_log_loss'], sinal=True)} por voto." if tem_campeao else ""
        if d["agrupados_em_outros"]:
            nota += f" Em (outros): {_t(', '.join(d['agrupados_em_outros']))}."
        if nota:
            saida.append(f'<p class="fraco">{nota.strip()}</p>')
    return "".join(saida)


def _ganho(ganho: dict, recorte: dict | None) -> str:
    """Quem venceu nas três rodadas e o que isso ainda não quer dizer."""
    frases = []
    for horizonte, quadro in ganho["por_horizonte"].items():
        for candidato in quadro["vencem_em_todas_as_rodadas"]:
            if set(quadro["vereditos"][candidato].values()) == {VENCE_O_PLACAR}:  # no placar não há relevância
                frases.append(f"{horizonte}: {candidato}, nas três rodadas")
                continue
            sem = [_rodada(r) for r, v in sorted(quadro["vereditos"][candidato].items()) if v != medidas.VENCE_COM_RELEVANCIA]
            como = f"sem relevância em {', '.join(sem)}" if sem else "com relevância nas três rodadas"
            frases.append(f"{horizonte}: {candidato}, {como}")
    if not frases:
        return "<strong>Não</strong>"
    return f"<strong>Sim{', só no recorte' if recorte else ''}, {A_CONFIRMAR}.</strong> {_t('; '.join(frases))}"


def _variaveis(conferencia: dict) -> str:
    """O que a conferência das variáveis alcançou em cada horizonte."""
    frases = []
    for horizonte, dela in conferencia.items():
        feitas = [f"{_rodada(r)} {_n(c['obtido'], 6)}" for r, c in sorted(dela["rodadas"].items()) if c["igual"]]
        frase = f"{horizonte}: " + (f"iguais ao publicado em {', '.join(feitas)}" if feitas else "não conferidas")
        frases.append(frase + (f"; {dela['limite']}" if dela["limite"] else ""))
    return "".join(f"<div>{_t(frase)}</div>" for frase in frases)


def _ciclo(dado: dict) -> str:
    registro, ganho = dado["registro"]["conteudo"], dado["ganho_do_ciclo"]
    recorte = registro.get("recorte")
    candidatos = [c["nome"] for c in registro["candidatos"]]
    alvo = registro.get("alvo", "voto")
    sem_campeao = f"<dt>Campeão</dt><dd>{SEM_CAMPEAO}</dd>" if alvo == "participacao" else ""
    onde = f"{_t(recorte['variavel'])}: {_t(', '.join(recorte['valores']))}" if recorte else "nenhum: todas as votações do teste" if alvo == "placar" else "nenhum: todas as linhas do teste"
    partes = [
        f'<section><h2>Ciclo {_t(dado["ciclo"])}</h2><dl>'
        f"<dt>Alvo</dt><dd>{_t(ALVO.get(alvo, alvo))}</dd>{sem_campeao}"
        f"<dt>Pergunta</dt><dd>{_t(registro['pergunta'])}</dd><dt>O que se esperava</dt><dd>{_t(registro['o_que_se_espera'])}</dd><dt>Ressalvas, antes de medir</dt><dd>{_t(registro['ressalvas'])}</dd>"
        f"<dt>Recorte</dt><dd>{onde}</dd><dt>Ganho</dt><dd>{_ganho(ganho, recorte)}{f'. {SEM_CAMPEAO_DO_PLACAR}' if alvo == 'placar' else ''}</dd>"
        f"<dt>Usos da rodada 3 antes deste ciclo</dt><dd>{_n(dado['usos_anteriores_da_rodada_3'], 0)}</dd>"
        f"<dt>Conferência das variáveis</dt><dd>{_variaveis(dado['conferencia_das_variaveis'])}</dd></dl>"
    ]
    for horizonte in registro["horizontes"]:
        medido = {r: hs[horizonte] for r, hs in sorted(dado["rodadas"].items()) if horizonte in hs}
        if alvo == "placar":
            partes.append(f"<h3>{_t(horizonte)}</h3>{_placar_do_horizonte(horizonte, medido)}")
            continue
        cabecalho = ["Candidato", "Rodada", "Dias", "Log loss", "Referência (log loss)", "Redução", "Diferença, intervalo de 95%", "Veredito"]
        partes.append(f"<h3>{_t(horizonte)}</h3>{_grafico(horizonte, candidatos, medido)}")
        partes.append(_tabela(f"{_t(horizonte)}: cada candidato contra a referência, onde o ciclo é medido", cabecalho, _linhas_do_horizonte(candidatos, medido), (2, 3, 5, 6)))
        partes.append(_descricoes(horizonte, medido))
    return "".join(partes) + "</section>"


def _campeoes(prova: dict) -> str:
    linhas = [
        [_t(h), _t(d["modelo"]["metodo"]), _n(d["modelo"]["log_loss"]), f"{_t(d['referencia']['metodo'])} ({_n(d['referencia']['log_loss'])})", _veredito(d["veredito"])]
        for h, d in sorted(prova["horizontes"].items())
    ]
    tabela = _tabela("Campeão de cada horizonte e o veredito da primeira prova", ["Horizonte", "Campeão", "Log loss", "Melhor regra (log loss)", "Veredito"], linhas, (2,))
    return f"<section><h2>Nenhum ciclo concluído ainda</h2><p>O ponto de partida é o método da primeira prova.</p>{tabela}</section>"


def _execucoes(execucoes: Sequence[dict]) -> str:
    if not execucoes:
        return '<section><h2>Execuções</h2><p>O livro de execuções está vazio.</p></section>'
    linhas = []
    for e in execucoes:
        erro = e.get("erro")
        duracao = e.get("duracao_em_segundos")
        linhas.append([
            _t(e["inicio"]),
            _t(e["ciclo"]),
            _t(e.get("situacao", "sem linha do fim: em curso ou interrompida")) + (" (fechada depois)" if e.get("fechada_depois") else ""),
            VAZIO if duracao is None else f"{_n(duracao, 0)} s",
            f"{_t(erro['tipo'])}: {_t(erro['mensagem'])}" if erro else VAZIO,
        ])  # fmt: skip
    return f"<section><h2>Execuções</h2>{_tabela('Toda execução do livro, inclusive a que falhou', ['Início', 'Ciclo', 'Situação', 'Duração', 'Erro'], linhas, (3,))}</section>"


def _topo(ciclos: Sequence[dict], execucoes: Sequence[dict]) -> str:
    concluidos = {e["ciclo"] for e in execucoes if e.get("situacao") == SITUACOES[0]}
    com_resultado = {c["ciclo"] for c in ciclos}
    contas = (
        ("Ciclos concluídos", len(ciclos)),
        ("Ciclos com ganho", sum(c["ganho_do_ciclo"]["ganho"] for c in ciclos)),
        ("Comparações feitas (candidato × horizonte), com as do ciclo 1", COMPARACOES_ANTES_DO_LABORATORIO + sum(len(c["registro"]["conteudo"]["candidatos"]) * len(c["registro"]["conteudo"]["horizontes"]) for c in ciclos)),
        ("Vezes em que a rodada 3 foi usada", USOS_DA_RODADA_3_ANTES_DO_LABORATORIO + len(ciclos)),
    )
    aviso = ""
    if concluidos != com_resultado:
        aviso = f'<p class="aviso">O livro de execuções e os resultados não batem nos ciclos {_t(", ".join(map(str, sorted(concluidos ^ com_resultado))))}. As contagens são as dos resultados.</p>'
    return f'<ul class="contas">{"".join(f"<li><strong>{_n(n, 0)}</strong><span>{nome}</span></li>" for nome, n in contas)}</ul><p class="aviso">{AVISO}.</p>{aviso}'


# ---------------------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------------------

ESTILO = """
:root{color-scheme:light;--fundo:#fff;--texto:#191919;--fraco:#5c5c5c;--linha:#dedede;--caixa:#f5f5f5;--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#8a63d2;--s6:#d1478c;--bom:#008a17}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--fundo:#191919;--texto:#efefef;--fraco:#a8a8a8;--linha:#3a3a3a;--caixa:#242424;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#9b7be0;--s6:#dd5f9c;--bom:#0aac23}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:960px;padding:24px 16px 64px;background:var(--fundo);color:var(--texto);font:16px/1.5 system-ui,sans-serif}
h1{font-size:1.6rem;margin:0 0 16px}h2{font-size:1.3rem;margin:0 0 12px}h3{font-size:1.1rem;margin:28px 0 8px}
section{border-top:1px solid var(--linha);margin-top:32px;padding-top:24px}
.contas{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.contas li{background:var(--caixa);border-radius:8px;padding:12px}.contas strong{display:block;font-size:1.7rem;line-height:1.2}.contas span,.fraco{color:var(--fraco);font-size:.875rem}
.aviso{border-left:4px solid var(--texto);padding:4px 12px;font-weight:600}
dl{display:grid;grid-template-columns:minmax(110px,200px) 1fr;gap:6px 16px;margin:0}dt{color:var(--fraco)}dd{margin:0;overflow-wrap:anywhere}
/* Quem passa da largura rola para o lado: a barra fica sempre à vista, e uma sombra marca a borda onde há mais. */
.rola{overflow-x:auto;background:linear-gradient(90deg,var(--fundo) 40%,transparent) 0 0/40px 100% no-repeat local,linear-gradient(270deg,var(--fundo) 40%,transparent) 100% 0/40px 100% no-repeat local,linear-gradient(90deg,var(--linha),transparent) 0 0/14px 100% no-repeat scroll,linear-gradient(270deg,var(--linha),transparent) 100% 0/14px 100% no-repeat scroll}
.rola::-webkit-scrollbar{height:10px}.rola::-webkit-scrollbar-track{background:var(--caixa);border-radius:5px}.rola::-webkit-scrollbar-thumb{background:var(--fraco);border-radius:5px;border:2px solid var(--caixa)}
table{border-collapse:collapse;width:100%;font-size:.875rem;margin:16px 0 8px}
caption{text-align:left;font-weight:600;padding-bottom:6px}th,td{text-align:left;padding:6px 8px 6px 0;border-bottom:1px solid var(--linha);vertical-align:top}
th{color:var(--fraco);font-weight:500}.n{text-align:right;padding-left:8px;font-variant-numeric:tabular-nums}.veredito,td.n{white-space:nowrap}
.veredito i{display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:50%;border:1.5px solid var(--bom)}
.veredito .v-com{background:var(--bom)}.veredito .v-sem{background:linear-gradient(90deg,var(--bom) 50%,transparent 50%)}.veredito .v-nao,.veredito .v-falta{border-color:var(--fraco)}.veredito .v-falta{border-style:dashed}
figure{margin:0}figcaption{font-size:.875rem;color:var(--fraco)}
.legenda{list-style:none;display:flex;flex-wrap:wrap;gap:4px 16px;padding:0;margin:8px 0;font-size:.875rem}.legenda li{display:flex;align-items:center;gap:6px}
.grafico{display:block;width:100%;min-width:480px;max-width:760px;font-size:12px}
.grafico text{fill:var(--texto)}.grafico text.fraco{fill:var(--fraco);font-size:12px}.grafico .nome{font-weight:600;paint-order:stroke;stroke:var(--fundo);stroke-width:4px}
.grade{stroke:var(--linha);stroke-width:1}.zero{stroke:var(--texto);stroke-width:1.5}.barra{stroke-width:2}
.marca{stroke:var(--fundo);stroke-width:1}
.marca.s1{fill:var(--s1)}.marca.s2{fill:var(--s2)}.marca.s3{fill:var(--s3)}.marca.s4{fill:var(--s4)}.marca.s5{fill:var(--s5)}.marca.s6{fill:var(--s6)}
.barra.s1{stroke:var(--s1)}.barra.s2{stroke:var(--s2)}.barra.s3{stroke:var(--s3)}.barra.s4{stroke:var(--s4)}.barra.s5{stroke:var(--s5)}.barra.s6{stroke:var(--s6)}.aceita{fill:var(--linha);opacity:.55}
.alvo{fill:transparent}.ponto{outline:none}.ponto:hover .alvo,.ponto:focus .alvo{fill:var(--caixa)}
#dica{position:fixed;display:none;max-width:280px;padding:8px 10px;border-radius:6px;background:var(--texto);color:var(--fundo);font-size:.8125rem;pointer-events:none}
@media (max-width:560px){dl{grid-template-columns:1fr;gap:0}dd{margin-bottom:10px}}
"""

PROGRAMA = """
const dica = document.getElementById('dica');
const mostrar = (ponto, x, y) => {
  dica.textContent = ponto.dataset.dica;
  dica.style.display = 'block';
  dica.style.left = Math.max(8, Math.min(x + 12, innerWidth - dica.offsetWidth - 8)) + 'px';
  dica.style.top = Math.max(8, Math.min(y + 14, innerHeight - dica.offsetHeight - 8)) + 'px';
};
const esconder = () => { dica.style.display = 'none'; };
for (const ponto of document.querySelectorAll('.ponto')) {
  ponto.addEventListener('pointermove', e => mostrar(ponto, e.clientX, e.clientY));
  ponto.addEventListener('pointerleave', esconder);
  ponto.addEventListener('focus', () => { const r = ponto.getBoundingClientRect(); mostrar(ponto, r.left, r.bottom); });
  ponto.addEventListener('blur', esconder);
}
"""


def pagina(ciclos: Sequence[dict], execucoes: Sequence[dict], prova: dict) -> str:
    corpo = "".join(_ciclo(c) for c in reversed(ciclos)) if ciclos else _campeoes(prova)  # o mais recente primeiro
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Laboratório de votações: ciclos</title><style>{ESTILO}</style></head><body><header><h1>Laboratório de votações: ciclos</h1>{_topo(ciclos, execucoes)}</header>"
        f'<main>{corpo}{_execucoes(execucoes)}</main><div id="dica" aria-hidden="true"></div><script>{PROGRAMA}</script></body></html>\n'
    )


def gravar(raiz: Path | str = ".") -> Path:
    raiz = Path(raiz)
    destino = raiz / DESTINO
    prova = json.loads((raiz / PROVA).read_text(encoding="utf-8"))
    destino.write_text(pagina(ler_ciclos(raiz), ler_execucoes(raiz), prova), encoding="utf-8")
    return destino
