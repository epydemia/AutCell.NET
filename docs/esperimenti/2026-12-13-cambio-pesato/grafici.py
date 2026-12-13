"""Esperimento 57: tabelle (risultati.txt) e figura di sintesi (cambio_pesato_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
CP = carica("cambio/cambio_pesato.jsonl")
C56 = carica("../2026-12-13-cambio-regola/cambio/cambio.jsonl")
import cambio_pesato as cp
ORD = cp.ORDINI

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    cp.tabella(os.path.join(H, "cambio"))
L = ["\n## Cambio di regola ogni 500 prove, lettura cubo ×c + espansione (3 cubi × 2 semi d'uscita)\n", buf.getvalue().rstrip()]

# confronto per segmento con le letture della prova 56
LET = [("cubo (56)", lambda r: r.get("lettura") == "cubo", C56), ("espansione (56)", lambda r: r.get("lettura") == "espansione", C56),
       ("cubo + espansione, c = 1 (56)", lambda r: r.get("lettura") == "cubo + espansione", C56),
       ("c = 0,5", lambda r: r.get("peso_cubo") == 0.5, CP), ("c = 0,25", lambda r: r.get("peso_cubo") == 0.25, CP)]
L += ["\n## Confronto con le letture della prova 56 (stessi stati, ordini e semi)\n",
      "| ordine | segmento | regola | " + " | ".join(n for n, _, _ in LET) + " |", "|---|---|---|" + "---|" * len(LET)]
for o, regole in ORD.items():
    for k, rg in enumerate(regole):
        cel = []
        for n, f, R in LET:
            sg = [r["segmenti"][k] for r in R if r["ordine"] == o and f(r)]
            p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
            st = sum(x["ultime_100"] >= 0.9 for x in sg)
            cel.append(f"{len(p)}/{len(sg)} al 90%, {st} stabili, {int(np.median(p)) if p else '—'}")
        L.append(f"| {o} | {k + 1} | {rg} | " + " | ".join(cel) + " |")
L.append("\nCelle: casi che toccano il 90% / casi, casi stabili (ultime 100 ≥ 0,9), mediana delle prove al 90% dopo il cambio.")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 57, cambio di regola con la lettura pesata: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(1, 2, figsize=(13, 5.3))
xs = np.arange(1, 31) * 50
COL = {"cubo (56)": "#888888", "espansione (56)": "#2171b5", "cubo + espansione, c = 1 (56)": "#c0504d",
       "c = 0,5": "#7a3e9d", "c = 0,25": "#08306b"}
for k, (o, regole) in enumerate(ORD.items()):
    a = ax[k]
    for n, f, R in LET:
        rr = [r for r in R if r["ordine"] == o and f(r)]
        a.plot(xs, np.mean([r["acc"] for r in rr], 0), color=COL[n], lw=2 if "56" not in n else 1.2,
               ls="-" if "56" not in n else "--", label=n if "56" not in n else n.replace(" (56)", " (prova 56)"))
    for x in (500, 1000): a.axvline(x, color="k", lw=0.5, ls=":")
    for s, rg in enumerate(regole): a.text(250 + 500 * s, 0.32, rg, ha="center", fontsize=8)
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02); a.set_xlabel("prova")
    a.set_title(f"{'ab'[k]}. {o} (media di 6)", fontsize=9)
ax[0].set_ylabel("accuratezza (blocchi da 50)")
fig.suptitle("Prova 57: cambio di regola con la lettura cubo ×c + espansione. Pi 4, 16³, banco della prova 52", fontsize=11)
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=5, fontsize=8)
fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(os.path.join(H, "cambio_pesato_sintesi.png"), dpi=110)
