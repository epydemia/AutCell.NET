"""Esperimento 61: tabelle (risultati.txt) e figura di sintesi (combinata_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
R = [json.loads(l) for l in open(os.path.join(H, "combinata/combinata.jsonl"))]
import combinata as cb
ORD = cb.ORDINI

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    cb.tabella(os.path.join(H, "combinata"))
L = ["\n## Lettura di riferimento con espansione fissa o scolpita (3 cubi × 2 semi d'uscita)\n", buf.getvalue().rstrip()]
gruppo = lambda o, sc: sorted((r for r in R if r["ordine"] == o and r["scolpita"] == sc), key=lambda r: (r["cubo"], r["uscita"]))

L += ["\n## Caso per caso: prove al 90% (ultime 100), fissa → scolpita\n",
      "| ordine | regola | " + " | ".join(f"cubo {c} uscita {u}" for c in range(3) for u in (0, 1)) + " |", "|---|---|" + "---|" * 6]
for o, regole in ORD.items():
    for k, rg in enumerate(regole):
        cel = [f"{f['segmenti'][k]['prove_al_90']} ({f['segmenti'][k]['ultime_100']:.2f}) → {s['segmenti'][k]['prove_al_90']} ({s['segmenti'][k]['ultime_100']:.2f})"
               for f, s in zip(gruppo(o, False), gruppo(o, True))]
        L.append(f"| {o} | {rg} | " + " | ".join(cel) + " |")
L.append("\nCon l'espansione fissa i primi due ordini coincidono prova per prova con la prova 59 (τ_su 200).")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 61, lettura di riferimento con espansione scolpita: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(2, 3, figsize=(16, 8.5), sharex=True)
xs = np.arange(1, 31) * 50
COL = {False: "#2171b5", True: "#e0a030"}
NOME = {False: "espansione fissa (= prova 59)", True: "espansione scolpita"}
for k, (o, regole) in enumerate(ORD.items()):
    a, b = ax[0, k], ax[1, k]
    for sc in (False, True):
        rr = gruppo(o, sc)
        a.plot(xs, np.mean([r["acc"] for r in rr], 0), color=COL[sc], lw=2, label=NOME[sc])
        for r in rr: a.plot(xs, r["acc"], color=COL[sc], lw=0.5, alpha=0.35)
        b.plot(xs, np.mean([r["c"] for r in rr], 0), color=COL[sc], lw=2)
        for r in rr: b.plot(xs, r["c"], color=COL[sc], lw=0.5, alpha=0.35)
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02)
    for s, rg in enumerate(regole): a.text(250 + 500 * s, 0.32, rg, ha="center", fontsize=8)
    a.set_title(f"{'abc'[k]}. {o}: accuratezza (media e i 6 casi)", fontsize=9)
    b.set_ylim(0, 0.55); b.set_xlabel("prova")
    b.set_title(f"{'def'[k]}. peso del cubo c (media e i 6 casi)", fontsize=9)
    for a_ in (a, b):
        for x in (500, 1000): a_.axvline(x, color="k", lw=0.5, ls=":")
ax[0, 0].set_ylabel("accuratezza (blocchi da 50)"); ax[1, 0].set_ylabel("c (media per blocco)")
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, fontsize=9)
fig.suptitle("Prova 61: lettura di riferimento (c adattivo, risalita lenta) con espansione fissa o scolpita. Pi 4, 16³, banco della prova 52", fontsize=11)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(H, "combinata_sintesi.png"), dpi=110)
