import sys, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
A = list(range(2019, 2027))
S = [("Seguir a orientação do partido*", [94.9,93.9,93.2,94.4,90.6,91.6,94.0,92.5], "#257de0"),
     ("Seguir a orientação do Governo", [82.4,75.4,75.1,74.5,75.8,73.2,67.3,72.7], "#f47230"),
     ("Sempre \"Sim\"", [49.2,49.9,54.8,57.8,60.8,60.0,58.9,64.5], "#00b894")]
f, x = plt.subplots(figsize=(10, 5.6), dpi=200)
f.subplots_adjust(left=.07, right=.66, top=.80, bottom=.19)
for n, v, c in S:
    x.plot(A, v, color=c, lw=2, marker="o", ms=8, mec="white", mew=1.5, clip_on=False)
    x.annotate(f"{v[-1]:.0f}%  {n}", (2026, v[-1]), xytext=(12, 0), textcoords="offset points", va="center", fontsize=10, color="#191919")
    x.annotate(f"{v[0]:.0f}%", (2019, v[0]), xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9, color="#666666")
x.set_ylim(40, 100)
x.set_yticks(range(40, 101, 20), [f"{t}%" for t in range(40, 101, 20)])
x.set_xticks(A)
x.grid(axis="y", color="#e6e6e6", lw=.8); x.set_axisbelow(True); x.tick_params(length=0, colors="#666666")
for s in x.spines.values(): s.set_visible(False)
f.text(.03, .93, "Uma regra de uma linha já acerta mais de 90% dos votos", fontsize=15, weight="bold", color="#191919")
f.text(.03, .875, "Votos Sim/Não acertados em votações nominais do Plenário da Câmara, por ano", fontsize=10.5, color="#666666")
f.text(.03, .03, "* Só votos em que a orientação traz a sigla exata do partido: 60% a 91% dos votos até 2022, 7% a 20% desde 2023.\nO eixo começa em 40%. Fonte: Dados Abertos da Câmara, arquivos baixados em 28/12/2026. Análise exploratória.", fontsize=8.5, color="#666666", linespacing=1.5)
f.savefig(sys.argv[1], facecolor="white")
