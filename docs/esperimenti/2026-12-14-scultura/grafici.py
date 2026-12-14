"""Esperimento 60: tabelle (risultati.txt) e figura di sintesi (scultura_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
R = [json.loads(l) for l in open(os.path.join(H, "scultura/scultura.jsonl"))]
import scultura as sc

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    sc.tabella(os.path.join(H, "scultura"))
L = ["\n## Espansione fissa e scolpita (3 cubi × 2 semi d'uscita)\n", buf.getvalue().rstrip()]
# confronto caso per caso sullo XOR
L += ["\n## XOR, caso per caso: prove al 90% (fissa → scolpita)\n", "| N | " + " | ".join(f"cubo {c} uscita {u}" for c in range(3) for u in (0, 1)) + " |",
      "|---|" + "---|" * 6]
for N in (250, 500, 1000):
    cel = []
    for c in range(3):
        for u in (0, 1):
            v = {r["scolpita"]: r["prove_al_90"] for r in R if r["compito"] == "XOR" and r["n"] == N and r["cubo"] == c and r["uscita"] == u}
            cel.append(f"{v.get(False)} → {v.get(True)}")
    L.append(f"| {N} | " + " | ".join(cel) + " |")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 60, espansione che si scolpisce: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(1, 3, figsize=(15, 4.8))
xs = np.arange(1, 31) * 50
for N, col in ((250, "#e0a030"), (500, "#2171b5"), (1000, "#08306b")):
    for s, ls in ((False, "--"), (True, "-")):
        rr = [r for r in R if r["compito"] == "XOR" and r["n"] == N and r["scolpita"] == s]
        if rr: ax[0].plot(xs, np.mean([r["acc"] for r in rr], 0), color=col, ls=ls, label=f"N {N}, {'scolpita' if s else 'fissa'}")
ax[0].axhline(0.9, color="k", lw=0.5); ax[0].set_ylim(0.4, 1.02); ax[0].set_xlabel("prova"); ax[0].set_ylabel("accuratezza (blocchi da 50)")
ax[0].set_title("a. XOR a regola fissa (media di 6)", fontsize=9); ax[0].legend(fontsize=7)
for j, N in enumerate((250, 500, 1000)):
    for s, col in ((False, "#888888"), (True, "#c0504d")):
        rr = [r for r in R if r["compito"] == "XOR" and r["n"] == N and r["scolpita"] == s]
        p = [r["prove_al_90"] or 1600 for r in rr]
        x = j + (0.15 if s else -0.15)
        ax[1].scatter(np.full(len(p), x) + np.linspace(-0.05, 0.05, len(p)), p, color=col, s=16, label=("scolpita" if s else "fissa") if j == 0 else None)
        if p: ax[1].plot([x - 0.08, x + 0.08], [np.median(p)] * 2, color="k")
if any(r["prove_al_90"] is None for r in R if r["compito"] == "XOR"):
    ax[1].axhline(1550, color="k", lw=0.5, ls=":"); ax[1].text(-0.4, 1570, "mai", fontsize=7)
else:
    ax[1].set_ylim(0, 800)
ax[1].set_xticks(range(3)); ax[1].set_xticklabels(["N 250", "N 500", "N 1000"]); ax[1].set_ylabel("prove al 90% (trattino = mediana)")
ax[1].set_title("b. XOR: prove al 90% per caso", fontsize=9); ax[1].legend(fontsize=7)
for s, col in ((False, "#888888"), (True, "#c0504d")):
    rr = [r for r in R if r["compito"] != "XOR" and r["scolpita"] == s]
    if rr: ax[2].plot(xs, np.mean([r["acc"] for r in rr], 0), color=col, label=f"N 500, {'scolpita' if s else 'fissa'}")
for x in (500, 1000): ax[2].axvline(x, color="k", lw=0.5, ls=":")
for k, rg in enumerate(sc.ORDINE): ax[2].text(250 + 500 * k, 0.42, rg, ha="center", fontsize=8)
ax[2].axhline(0.9, color="k", lw=0.5); ax[2].set_ylim(0.4, 1.02); ax[2].set_xlabel("prova")
ax[2].set_title("c. Cambio di regola primo → XOR → secondo (media di 6)", fontsize=9); ax[2].legend(fontsize=7)
fig.suptitle("Prova 60: espansione fissa o scolpita (3% delle unità meno utili ricablate ogni 50 prove). Pi 4, 16³, banco della prova 52", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(H, "scultura_sintesi.png"), dpi=110)
