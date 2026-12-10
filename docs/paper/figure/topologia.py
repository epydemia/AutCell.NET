import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

BLU, ARA, TXT, TX2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#d9d9d9"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": TXT})

fig = plt.figure(figsize=(15, 8.2), dpi=150)
fig.patch.set_facecolor("white")
fig.text(0.02, 0.955, "Come è fatta la rete: un cubo di neuroni diviso in due moduli", fontsize=19, weight="bold")
fig.text(0.02, 0.915, "32 × 32 × 32 = 32.768 neuroni. Ogni neurone parla con i vicini e con pochi neuroni lontani; "
         "un \"lettore\" esterno impara a leggere la risposta.", fontsize=12, color=TX2)

# ---------- A: il cubo ----------
ax = fig.add_axes([0.0, 0.08, 0.36, 0.78], projection="3d")
n = 8
vox = np.ones((n, n, n), bool)
col = np.empty(vox.shape, object)
col[: n // 2] = BLU + "b0"; col[n // 2:] = ARA + "b0"
ax.voxels(vox, facecolors=col, edgecolors="#ffffff", linewidth=0.4)
ax.set_box_aspect((1, 1, 1)); ax.set_axis_off(); ax.view_init(elev=22, azim=-58)
fig.text(0.02, 0.84, "A.  Il cubo", fontsize=14, weight="bold")
for yy, cc, tt in ((0.175, BLU, "Modulo veloce: memoria breve,\ncalcoli sugli ingressi recenti"), (0.105, ARA, "Modulo lento: memoria lunga\n(centinaia di cicli)")):
    fig.add_artist(Rectangle((0.035, yy - 0.012), 0.012, 0.024, color=cc, transform=fig.transFigure))
    fig.text(0.055, yy, tt, fontsize=11, va="center")
fig.text(0.035, 0.035, "Ogni cubetto qui rappresenta 64 neuroni (4×4×4). I bordi sono \"avvolti\": chi esce\n"
         "da una faccia rientra dall'opposta, quindi i moduli si toccano su due facce.", fontsize=9.5, color=TX2)

# ---------- B: una fetta vista da vicino ----------
bx = fig.add_axes([0.38, 0.08, 0.40, 0.78])
W, H = 16, 10
xs, ys = np.meshgrid(np.arange(W), np.arange(H))
fast = xs < W // 2
rng = np.random.default_rng(3)
inp = rng.random((H, W)) < 0.2
read = (~inp) & (rng.random((H, W)) < 0.12)
bx.add_patch(Rectangle((-0.6, -0.6), W / 2, H + 0.2, color=BLU, alpha=0.08, lw=0))
bx.add_patch(Rectangle((W / 2 - 0.6, -0.6), W / 2 + 0.2, H + 0.2, color=ARA, alpha=0.08, lw=0))
bx.plot([W / 2 - 0.5] * 2, [-0.6, H - 0.4], color=TX2, lw=1, ls=(0, (4, 3)))
bx.text(W / 2 - 0.5, H - 0.1, "confine fra i moduli", ha="center", fontsize=9.5, color=TX2)
c = np.where(fast, BLU, ARA)
bx.scatter(xs, ys, s=70, c=c.ravel(), zorder=3, edgecolors="white", linewidths=0.8)
# ingressi
bx.scatter(xs[inp], ys[inp], s=150, facecolors="none", edgecolors="#191919", linewidths=1.1, zorder=4)
# letti
bx.scatter(xs[read], ys[read], s=40, marker="D", c="#191919", zorder=5)
# vicini di un neurone
p = (6, 5)
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        if dx or dy:
            bx.plot([p[0], p[0] + dx], [p[1], p[1] + dy], color=TXT, lw=1.6, zorder=2)
bx.scatter(*p, s=260, c=BLU, edgecolors=TXT, linewidths=2, zorder=6)
# connessioni lontane (4–7 celle)
for (a, b), cc in [(((6, 5), (11, 8)), TXT), (((6, 5), (1, 1)), TXT), (((12, 3), (7, 0)), TXT), (((13, 7), (9, 9)), TXT)]:
    bx.add_patch(FancyArrowPatch(b, a, connectionstyle="arc3,rad=0.25", arrowstyle="-|>", mutation_scale=12,
                                 lw=1.3, color=cc, ls=(0, (5, 2)), zorder=2))
bx.set_xlim(-1, W); bx.set_ylim(-1.4, H + 0.6); bx.set_aspect("equal"); bx.axis("off")
bx.set_title("B.  Una fetta del cubo vista da vicino", loc="left", fontsize=14, weight="bold")

# ---------- C: legenda in parole ----------
cx = fig.add_axes([0.79, 0.08, 0.20, 0.78]); cx.axis("off")
items = [
    ("vicini", "Ogni neurone riceve dai 26 vicini che lo circondano (qui, in una fetta, se ne vedono 8)."),
    ("lontani", "Più qualche connessione lontana, a 4–7 neuroni di distanza, che arriva in ritardo come in un assone vero. Alcune attraversano il confine."),
    ("ingresso", "Il 20% dei neuroni riceve il segnale del compito (cerchio nero)."),
    ("lettore", "Il lettore guarda solo alcuni neuroni (rombi neri) che non ricevono l'ingresso, e impara a ricavarne la risposta: per esempio quale simbolo è passato 500 cicli fa."),
    ("impara", "Le sinapsi cambiano da sole con l'uso (regola di Hebb): \"neuroni che si attivano insieme si legano\"."),
]
y = 0.97
for k, t in items:
    import textwrap
    tt = textwrap.fill(t, 38)
    cx.text(0, y, k.upper(), fontsize=9.5, weight="bold", color=TX2, va="top")
    cx.text(0, y - 0.032, tt, fontsize=10, va="top", linespacing=1.25)
    y -= 0.032 + 0.0315 * (tt.count("\n") + 1) + 0.04
fig.text(0.99, 0.02, "Disegno schematico, non in scala.", fontsize=9, color=TX2, ha="right")
fig.savefig(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "topologia.png"), facecolor="white")
