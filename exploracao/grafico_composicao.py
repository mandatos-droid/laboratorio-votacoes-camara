import sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
# Média por votação, em % das 513 cadeiras (saída de 03_participacao_e_tempo.py)
A = list(range(2019, 2027))
SIM = [33.9, 39.2, 44.1, 42.7, 47.2, 46.4, 45.5, 52.5]
NAO = [35.0, 39.5, 36.3, 31.1, 30.4, 30.9, 31.8, 28.9]
OUT = [5.3, 0.5, 1.2, 1.1, 2.5, 1.6, 0.6, 0.5]   # obstrução + abstenção + art. 17
SEM = [25.8, 20.8, 18.5, 25.1, 19.9, 21.1, 22.2, 18.2]
S = [("Sim", SIM, "#257de0", "white"), ("Não", NAO, "#f47230", "white"),
     ("Obstrução, abstenção e art. 17", OUT, "#00b894", "white"), ("Sem registro de voto", SEM, "#c4c4c4", "#191919")]
f, x = plt.subplots(figsize=(10, 5.6), dpi=200)
f.subplots_adjust(left=.07, right=.97, top=.74, bottom=.17)
base = [0] * len(A)
for n, v, c, ink in S:
    x.bar(A, v, bottom=base, color=c, width=.72, edgecolor="white", linewidth=2, label=n)
    for a, b, h in zip(A, base, v):
        if h >= 8: x.text(a, b + h / 2, f"{h:.0f}%", ha="center", va="center", fontsize=9.5, color=ink)
    base = [b + h for b, h in zip(base, v)]
x.set_ylim(0, 100); x.set_yticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)]); x.set_xticks(A)
x.grid(axis="y", color="#e6e6e6", lw=.8); x.set_axisbelow(True); x.tick_params(length=0, colors="#666666")
for s in x.spines.values(): s.set_visible(False)
x.legend(loc="lower left", bbox_to_anchor=(-.01, 1.01), ncol=4, frameon=False, fontsize=9.5, handlelength=1, columnspacing=1.6, labelcolor="#666666")
f.text(.03, .93, "Um em cada cinco deputados não registra voto", fontsize=15, weight="bold", color="#191919")
f.text(.03, .875, "Média por votação nominal do Plenário, em % das 513 cadeiras", fontsize=10.5, color="#666666")
f.text(.03, .03, "\"Sem registro\" é 513 menos os votos registrados; não distingue ausência, licença ou vaga.\nFonte: Dados Abertos da Câmara, arquivos baixados em 28/12/2026. Análise exploratória.", fontsize=8.5, color="#666666", linespacing=1.5)
f.savefig(sys.argv[1], facecolor="white")
