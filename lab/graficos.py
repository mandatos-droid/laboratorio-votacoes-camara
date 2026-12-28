"""Gráficos da base, gerados direto das medidas de qualidade."""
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
