"""Gráficos da base e do relatório do experimento, gerados direto das medidas gravadas."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TINTA = "#191919"
TINTA_2 = "#666666"
GRADE = "#e7e7e7"
EIXO = "#c2c2c2"
NEUTRO = "#c2c2c2"
AZUL, LARANJA, AGUA, AMARELO = "#257de0", "#f47230", "#00b894", "#f2a600"
CINZA = "#8a8a8a"  # marcas de contexto: as regras que não são a 8
COR_DO_METODO = {"modelo-regras": AZUL, "modelo-arvores": AZUL, "regra-8": LARANJA}  # as demais, em cinza


def _moldura(titulo: str, subtitulo: str, largura: float = 9.0, altura: float = 4.8):
    figura, eixo = plt.subplots(figsize=(largura, altura), dpi=200)
    figura.subplots_adjust(top=0.80, left=0.08, right=0.97, bottom=0.20)
    figura.text(0.08, 0.94, titulo, fontsize=13, fontweight="bold", color=TINTA, ha="left", va="center")
    figura.text(0.08, 0.875, subtitulo, fontsize=9.5, color=TINTA_2, ha="left", va="center")
    for lado in ("top", "right", "left"):
        eixo.spines[lado].set_visible(False)
    eixo.spines["bottom"].set_color(EIXO)
    eixo.tick_params(colors=TINTA_2, length=0, labelsize=9)
    eixo.yaxis.grid(True, color=GRADE, linewidth=0.8)
    eixo.set_axisbelow(True)
    return figura, eixo


def _empilhado(eixo, anos: list[int], partes: list[tuple[str, str, list[float]]], rotulo_minimo: float = 7.0) -> None:
    base = [0.0] * len(anos)
    for nome, cor, valores in partes:
        eixo.bar(range(len(anos)), valores, bottom=base, width=0.62, color=cor, edgecolor="white", linewidth=2, label=nome)
        for i, valor in enumerate(valores):
            if valor >= rotulo_minimo:
                tinta = "#0b0b0b" if cor in (AMARELO, NEUTRO) else "white"
                eixo.text(i, base[i] + valor / 2, f"{valor:.0f}%", ha="center", va="center", fontsize=8.5, color=tinta)
        base = [b + v for b, v in zip(base, valores)]
    eixo.set_xticks(range(len(anos)), [str(a) for a in anos])
    eixo.set_ylim(0, 100)
    eixo.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    eixo.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=len(partes), frameon=False, fontsize=9, labelcolor=TINTA_2, handlelength=1.0, handleheight=1.0, columnspacing=1.6)


def cobertura_da_orientacao(por_ano: dict[int, dict[str, float]], primeiro_ano_da_prova: int, destino: Path) -> None:
    anos = sorted(por_ano)
    vias = [("direta", "Linha do próprio partido", AZUL), ("federacao", "Federação", LARANJA), ("bloco_pelo_nome", "Bloco, pelo nome", AGUA), ("bloco_por_documento", "Bloco, por documento", AMARELO), ("nenhuma", "Sem orientação", NEUTRO)]
    partes = [(rotulo, cor, [por_ano[a].get(chave, 0.0) for a in anos]) for chave, rotulo, cor in vias]
    figura, eixo = _moldura("De onde vem a orientação que vale para cada voto", "Parcela das linhas de voto em votações nominais do Plenário, por ano. Medida estrutural: não usa o sentido do voto.")
    _empilhado(eixo, anos, partes)
    if primeiro_ano_da_prova in anos:
        inicio = anos.index(primeiro_ano_da_prova) - 0.5
        eixo.axvline(inicio, color=TINTA_2, linewidth=1)
        eixo.text(inicio + 0.06, 104, "prova lacrada", fontsize=9, color=TINTA_2, ha="left", va="bottom")
    figura.savefig(destino)
    plt.close(figura)


def composicao_dos_votos(por_ano: dict, destino: Path) -> None:
    por_ano = {int(a): v for a, v in por_ano.items() if str(a).isdigit()}
    anos = sorted(por_ano)
    outros = [por_ano[a]["Obstrução"] + por_ano[a]["Abstenção"] + por_ano[a]["Artigo 17"] for a in anos]
    partes = [("Sim", AZUL, [por_ano[a]["Sim"] for a in anos]), ("Não", LARANJA, [por_ano[a]["Não"] for a in anos]), ("Obstrução, abstenção e Art. 17", AGUA, outros), ("Sem registro de voto", NEUTRO, [por_ano[a]["Sem registro"] for a in anos])]
    figura, eixo = _moldura("O que acontece com as 513 cadeiras em uma votação nominal", "Parcela dos deputados em exercício na abertura de cada votação, média do ano. Período de desenvolvimento.")
    _empilhado(eixo, anos, partes, rotulo_minimo=4.0)
    figura.savefig(destino)
    plt.close(figura)


def concordancia_com_orientacao(por_ano_e_via: dict[int, dict[str, float]], destino: Path) -> None:
    anos = sorted(por_ano_e_via)
    vias = [("direta", "Linha do próprio partido", AZUL), ("federacao", "Federação", LARANJA), ("bloco_pelo_nome", "Bloco, pelo nome", AGUA), ("bloco_por_documento", "Bloco, por documento", AMARELO)]
    figura, eixo = _moldura("Quem segue a orientação, conforme a origem dela", "Votos Sim ou Não iguais à orientação Sim ou Não que vale para o partido, por ano. Período de desenvolvimento.")
    largura = 0.19
    for j, (chave, rotulo, cor) in enumerate(vias):
        xs = [i + (j - 1.5) * (largura + 0.015) for i, a in enumerate(anos) if chave in por_ano_e_via[a]]
        ys = [por_ano_e_via[a][chave] for a in anos if chave in por_ano_e_via[a]]
        eixo.bar(xs, ys, width=largura, color=cor, label=rotulo)
        for x, y in zip(xs, ys):
            eixo.text(x, y + 1.2, f"{y:.0f}", ha="center", va="bottom", fontsize=8, color=TINTA_2)
    eixo.set_xticks(range(len(anos)), [str(a) for a in anos])
    eixo.set_ylim(0, 108)
    eixo.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100%"])
    eixo.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4, frameon=False, fontsize=9, labelcolor=TINTA_2, handlelength=1.0, handleheight=1.0, columnspacing=1.6)
    figura.savefig(destino)
    plt.close(figura)


# --- relatório do experimento (`lab/relatorio_da_prova.py`) ---------------------------------
# Cor segue o método em todos os gráficos: modelo em azul, regra 8 em laranja, o resto em cinza.


def _virgula(valor: float, casas: int = 3) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def _cor(metodo: str) -> str:
    return COR_DO_METODO.get(metodo, CINZA)


def _eixo_com_virgula(eixo_do_grafico, marcas: list[float], casas: int = 1) -> None:
    eixo_do_grafico.set_ticks(marcas, [_virgula(m, casas) for m in marcas])


def prova_por_horizonte(titulo: str, subtitulo: str, paineis: list[dict], acaso: float, destino: Path) -> None:
    """Três painéis com o mesmo eixo de log loss. Cada painel: título, modelo, melhor regra e pontos."""
    figura, primeiro = _moldura(titulo, subtitulo, largura=11.0, altura=5.4)
    primeiro.remove()
    eixos = figura.subplots(1, len(paineis), sharex=True, sharey=True, gridspec_kw={"left": 0.08, "right": 0.97, "top": 0.76, "bottom": 0.13, "wspace": 0.08})
    linhas = ["modelo", *(f"regra-{n}" for n in range(1, 9))]
    for eixo, painel in zip(eixos, paineis):
        eixo.set_title(painel["titulo"], fontsize=10, color=TINTA, loc="left", pad=22)
        for lado in ("top", "right", "left"):
            eixo.spines[lado].set_visible(False)
        eixo.spines["bottom"].set_color(EIXO)
        eixo.tick_params(colors=TINTA_2, length=0, labelsize=9)
        eixo.xaxis.grid(True, color=GRADE, linewidth=0.8)
        eixo.set_axisbelow(True)
        eixo.axvline(acaso, color=TINTA_2, linewidth=1, zorder=1)
        eixo.text(acaso, -0.75, "50% sempre", fontsize=8, color=TINTA_2, ha="center", va="bottom")
        for y, nome in enumerate(linhas):
            metodo = painel["modelo"] if nome == "modelo" else nome
            if metodo not in painel["pontos"]:
                eixo.text(0.02, y, "não se aplica", fontsize=8, color=CINZA, ha="left", va="center", transform=eixo.get_yaxis_transform())
                continue
            valor, (minimo, maximo) = painel["pontos"][metodo]
            eixo.plot([minimo, maximo], [y, y], color=_cor(metodo), linewidth=2, solid_capstyle="butt", zorder=2)
            eixo.plot(valor, y, "o", color=_cor(metodo), markersize=6, markeredgewidth=0, zorder=3)
            if metodo in (painel["modelo"], painel["melhor"]):
                rotulo = _virgula(valor) if nome == "modelo" else f"melhor regra: {_virgula(valor)}"
                a_direita = maximo < 0.5
                eixo.text(maximo + 0.012 if a_direita else minimo - 0.012, y, rotulo, fontsize=9, color=TINTA, ha="left" if a_direita else "right", va="center")
    eixos[0].set_yticks(range(len(linhas)), ["Modelo", *(f"Regra {n}" for n in range(1, 9))])
    eixos[0].set_ylim(len(linhas) - 0.5, -0.75)
    eixos[0].set_xlim(0.2, 0.75)
    _eixo_com_virgula(eixos[0].xaxis, [0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    figura.text(0.525, 0.035, "Log loss", fontsize=9, color=TINTA_2, ha="center", va="center")
    figura.savefig(destino)
    plt.close(figura)


def h3_por_periodo(titulo: str, subtitulo: str, periodos: list[str], series: list[tuple[str, str, list[float]]], destino: Path) -> None:
    """O último período é o da prova."""
    figura, eixo = _moldura(titulo, subtitulo)
    figura.subplots_adjust(right=0.80, bottom=0.12)
    ultimo, topo = len(periodos) - 1, 0.6
    eixo.axvspan(ultimo - 0.5, ultimo + 0.15, color=GRADE, alpha=0.6, linewidth=0, zorder=0)
    eixo.text(ultimo - 0.47, topo * 0.985, "prova", fontsize=9, color=TINTA_2, ha="left", va="top")
    for nome, metodo, valores in series:
        eixo.plot(range(len(periodos)), valores, color=_cor(metodo), linewidth=2, marker="o", markersize=9, markeredgecolor="white", markeredgewidth=1.5, solid_capstyle="round")
        eixo.text(ultimo + 0.19, valores[-1], f"{nome}: {_virgula(valores[-1])}", fontsize=9.5, color=TINTA, ha="left", va="center", clip_on=False)
    eixo.set_xticks(range(len(periodos)), periodos)
    eixo.set_xlim(-0.2, ultimo + 0.15)
    eixo.set_ylim(0, topo)
    _eixo_com_virgula(eixo.yaxis, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    figura.savefig(destino)
    plt.close(figura)


def h3_por_origem(titulo: str, subtitulo: str, grupos: list[tuple[str, tuple, tuple]], destino: Path) -> None:
    figura, eixo = _moldura(titulo, subtitulo)
    largura = 0.2
    for j, (metodo, nome) in enumerate((("modelo-arvores", "Modelo de árvores"), ("regra-8", "Regra 8"))):
        for i, grupo in enumerate(grupos):
            valor, (minimo, maximo) = grupo[1 + j]
            x = i + (j - 0.5) * (largura + 0.02)
            eixo.bar(x, valor, width=largura, color=_cor(metodo), label=nome if i == 0 else None)
            eixo.plot([x, x], [minimo, maximo], color=TINTA, linewidth=1.2)
            eixo.text(x, maximo + 0.008, _virgula(valor), ha="center", va="bottom", fontsize=9, color=TINTA)
    eixo.set_xticks(range(len(grupos)), [g[0] for g in grupos])
    eixo.set_ylim(0, 0.6)
    _eixo_com_virgula(eixo.yaxis, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    eixo.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False, fontsize=9, labelcolor=TINTA_2, handlelength=1.0, handleheight=1.0, columnspacing=1.6)
    figura.savefig(destino)
    plt.close(figura)


def h3_calibracao(titulo: str, subtitulo: str, curvas: dict[str, list[tuple[float, float]]], destino: Path) -> None:
    """Cada curva: pares de probabilidade média prevista e frequência observada, por faixa."""
    figura, eixo = _moldura(titulo, subtitulo, largura=7.6, altura=7.6)
    figura.subplots_adjust(top=0.84, left=0.08, right=0.97, bottom=0.10)
    eixo.xaxis.grid(True, color=GRADE, linewidth=0.8)
    eixo.plot([0, 1], [0, 1], color=TINTA_2, linewidth=1, zorder=1)
    eixo.text(0.53, 0.49, "calibração perfeita", fontsize=9, color=TINTA_2, ha="left", va="top")
    for metodo, nome in (("modelo-arvores", "Modelo de árvores"), ("regra-8", "Regra 8")):
        xs, ys = zip(*curvas[metodo])
        eixo.plot(xs, ys, color=_cor(metodo), linewidth=2, marker="o", markersize=9, markeredgecolor="white", markeredgewidth=1.5, label=nome, zorder=3 if metodo == "modelo-arvores" else 2)
    marcas = [0, 0.25, 0.5, 0.75, 1]
    rotulos = ["0", "25", "50", "75", "100%"]
    eixo.set_xticks(marcas, rotulos)
    eixo.set_yticks(marcas, rotulos)
    eixo.set_xlim(0, 1.02)
    eixo.set_ylim(0, 1.02)
    eixo.set_aspect("equal")
    eixo.set_xlabel("Probabilidade de Sim prevista, média da faixa", fontsize=9, color=TINTA_2, labelpad=8)
    eixo.set_ylabel("Votos Sim observados na faixa", fontsize=9, color=TINTA_2, labelpad=8)
    eixo.legend(loc="upper left", bbox_to_anchor=(0.02, 0.96), frameon=True, facecolor="white", edgecolor="white", framealpha=1, fontsize=9.5, labelcolor=TINTA_2)
    figura.savefig(destino)
    plt.close(figura)
