import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLU, ARA, AQ, MAG, TXT, TX2, GRID = "#257de0", "#f47230", "#00b894", "#ee7fac", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": TXT, "axes.labelcolor": TX2,
                     "xtick.color": TX2, "ytick.color": TX2, "axes.edgecolor": "#bdbdbd"})

tappe = ["Baseline 2\nrete \"prestazioni\"\n(5 dic)", "Baseline 3\nα eterogeneo\n(6 dic)", "Baseline 4\n+ ritardi\n(7 dic)",
         "GA con i ritardi\nrete \"lunga\"\n(7 dic)", "Due popolazioni\nmoduli 50/50\n(8 dic, prova 31)",
         "Moduli 25/75\n(8 dic, prova 32)"]
x = np.arange(len(tappe))
p16 = [0.593, 0.671, 0.748, 0.799, 0.856, 0.864]
p32 = {1: 0.703, 2: 0.789, 3: 0.818, 4: 0.894}
S = [0.65, 0.44, 0.62, 0.66, 0.85, 0.79]
L = [0.53, 0.90, 0.88, 0.94, 0.86, 0.94]

fig, (a, b) = plt.subplots(2, 1, figsize=(13, 9.6), dpi=150, gridspec_kw=dict(height_ratios=[1.35, 1], hspace=0.42))
fig.subplots_adjust(left=0.07, right=0.97, top=0.86, bottom=0.13)
fig.text(0.02, 0.955, "Come sono migliorate le reti, giro dopo giro", fontsize=19, weight="bold")
fig.text(0.02, 0.918, "Punteggio della batteria = media fra memoria breve (S v2) e memoria lunga (L). "
         "0 = non sa fare nulla, 1 = perfetta.", fontsize=12, color=TX2)

for ax in (a, b):
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.set_xticks(x); ax.set_xticklabels(tappe, fontsize=9.5); ax.set_xlim(-0.4, len(x) - 0.4)

a.plot(x, p16, color=BLU, lw=2, marker="o", ms=8, mec="white", mew=2, zorder=3, label="cubo 16³ (4.096 neuroni)")
k = sorted(p32); a.plot(k, [p32[i] for i in k], color=ARA, lw=2, marker="o", ms=8, mec="white", mew=2, zorder=3,
                        label="cubo 32³ (32.768 neuroni)")
for i, v in enumerate(p16):
    a.annotate(f"{v:.3f}".replace(".", ","), (i, v), xytext=(0, -18), textcoords="offset points", ha="center", fontsize=10, color=TXT)
for i in k:
    a.annotate(f"{p32[i]:.3f}".replace(".", ","), (i, p32[i]), xytext=(0, 10), textcoords="offset points", ha="center",
               fontsize=10, color=TXT, weight="bold" if i == 4 else "normal")
a.set_ylim(0.55, 0.93); a.set_ylabel("punteggio (S v2 + L)/2")
a.legend(loc="upper left", frameon=False, fontsize=10.5)
a.set_title("Il punteggio complessivo", loc="left", fontsize=13, weight="bold", pad=10)
b.plot(x, S, color=AQ, lw=2, marker="o", ms=7, mec="white", mew=1.5, label="memoria breve (S v2)")
b.plot(x, L, color=MAG, lw=2, marker="s", ms=7, mec="white", mew=1.5, label="memoria lunga (L)")
b.text(5.08, S[-1], "breve", va="center", fontsize=10, color=TXT)
b.text(5.08, L[-1], "lunga", va="center", fontsize=10, color=TXT)
b.set_ylim(0.35, 1.0); b.set_ylabel("punteggio (cubo 16³)")
b.legend(loc="lower right", frameon=False, fontsize=10.5, ncol=2)
b.set_title("Le due memorie: con due moduli la memoria breve sale e quella lunga resta alta",
            loc="left", fontsize=13, weight="bold", pad=10)

fig.text(0.02, 0.02, "Tutte le reti sono misurate con la stessa batteria (prova 29 in poi), medie sui semi.\nLe baseline 2 e 3 sono "
         "rivalutate nella prova 29 (baseline 2 con η 0,5). Il modello originale (baseline 1) non è misurato su questa batteria.\n"
         "Dati: docs/esperimenti, prove 29–33. A 32³ i moduli 50/50 sono la media su 4 semi (prove 32–33).",
         fontsize=8.8, color=TX2)
fig.savefig(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "progressi.png"), facecolor="white")
