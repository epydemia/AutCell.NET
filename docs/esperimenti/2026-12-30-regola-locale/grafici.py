"""Esperimento 63: tabelle (risultati.txt) e figura di sintesi (regola_locale_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import regola_locale as rl
from difficolta import COMPITI, SEQ

carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
R = rl.carica(os.path.join(H, "regola_locale"))
P62 = carica("../2026-12-15-difficolta/difficolta/difficolta.jsonl")
D62 = carica("../2026-12-15-difficolta/difficolta/decodifica.jsonl")
ETA = {g: rl.migliore_eta(R, g) for g in rl.REGOLE}
ETA["mescolate"] = ETA["delta"]
CP = list(COMPITI)


def gruppo(g, cp):
    if g == "premio (62)": return [r for r in P62 if r["compito"] == cp]
    return [r for r in R if r["regola"] == g and r["eta"] == ETA[g] and r["compito"] == cp]


def cella(rr):
    p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
    return (f"{sum(r['ultime_200'] >= 0.9 for r in rr)}/{len(rr)} ({int(np.median(p)) if p else '—'}) "
            f"{np.mean([r['ultime_200'] for r in rr]):.2f}")


buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rl.tabella(os.path.join(H, "regola_locale"))
G = ["premio (62)", "delta", "errori", "delta, cubo", "mescolate"]
L = ["\n## Tutti i valori di η\n", buf.getvalue().rstrip(),
     "\n## Confronto (stessi stati, compiti e semi d'uscita della prova 62)\n",
     "| compito | decodifica, cubo + espansione | " + " | ".join(f"{g}" + (f" (η {ETA[g]})" if g in ETA else "") for g in G) + " |",
     "|---|---|" + "---|" * len(G)]
for cp in CP:
    dec = np.mean([d["dec_esp"] for d in D62 if d["compito"] == cp])
    L.append(f"| {cp} | {dec:.2f} | " + " | ".join(cella(gruppo(g, cp)) for g in G) + " |")
L.append("\nCelle: casi stabili (ultime 200 ≥ 0,9) su 6 (mediana delle prove al 90%) e media delle ultime 200.")
L += ["\n## Per sequenza, regola delta (ultime 30 presentazioni di ogni sequenza, media dei 6 casi)\n",
      "| compito | " + " | ".join(SEQ) + " |", "|---|" + "---|" * len(SEQ)]
for cp in CP:
    rr = gruppo("delta", cp)
    L.append(f"| {cp} | " + " | ".join(f"{np.mean([r['per_sequenza'][q] for r in rr]):.2f}" for q in SEQ) + " |")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 63, lettura con errore locale: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig = plt.figure(figsize=(14, 9.5))
a = fig.add_subplot(2, 2, 1)
COL = {"decodifica ideale": "#bbbbbb", "premio (62)": "#c0504d", "delta": "#2171b5", "errori": "#6baed6",
       "delta, cubo": "#2ca25f", "mescolate": "#555555"}
w = 0.14; x = np.arange(len(CP))
for k, (g, col) in enumerate(COL.items()):
    if g == "decodifica ideale":
        v = [np.mean([d["dec_esp"] for d in D62 if d["compito"] == cp]) for cp in CP]
    else:
        v = [np.mean([r["ultime_200"] for r in gruppo(g, cp)]) for cp in CP]
    a.bar(x + (k - 2.5) * w, v, w, color=col, label=g + (f" (η {ETA[g]})" if g in ETA else ""))
a.axhline(0.9, color="k", lw=0.5); a.axhline(0.5, color="k", lw=0.5, ls=":")
a.set_xticks(x); a.set_xticklabels(CP, rotation=30, fontsize=8); a.set_ylim(0.3, 1.02)
a.set_ylabel("accuratezza (ultime 200 prove)"); a.set_title("a. ultime 200 prove, media di 6 casi", fontsize=9)
a.legend(fontsize=7, ncol=2, loc="lower left")

b = fig.add_subplot(2, 2, 2); xs = np.arange(1, 31) * 50
cm = plt.get_cmap("tab10")
for k, cp in enumerate(CP):
    b.plot(xs, np.mean([r["acc"] for r in gruppo("delta", cp)], 0), color=cm(k), lw=1.8, label=cp)
    b.plot(xs, np.mean([r["acc"] for r in gruppo("premio (62)", cp)], 0), color=cm(k), lw=0.8, ls="--")
b.axhline(0.9, color="k", lw=0.5); b.set_ylim(0.3, 1.02); b.set_xlabel("prova")
b.set_title("b. apprendimento: delta (continua) contro premio della prova 62 (tratteggiata)", fontsize=9)
b.legend(fontsize=7, ncol=2, loc="lower right")

for k, g in enumerate(("premio (62)", "delta")):
    c = fig.add_subplot(2, 2, 3 + k)
    M = np.array([[np.mean([r["per_sequenza"][q] for r in gruppo(g, cp)]) for q in SEQ] for cp in CP])
    im = c.imshow(M, vmin=0, vmax=1, cmap="RdYlGn", aspect="auto")
    for i in range(len(CP)):
        for j in range(len(SEQ)): c.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=6.5)
    c.set_xticks(range(len(SEQ))); c.set_xticklabels(SEQ, fontsize=8)
    c.set_yticks(range(len(CP))); c.set_yticklabels(CP, fontsize=8)
    c.set_title(f"{'cd'[k]}. per sequenza, ultime 30 presentazioni: {g}", fontsize=9)
fig.colorbar(im, ax=fig.axes[-2:], shrink=0.6)
fig.suptitle("Prova 63: lettura con errore locale (regola delta) sugli stati della prova 62. Pi 4, 16³, 3 cubi × 2 semi d'uscita", fontsize=11)
fig.savefig(os.path.join(H, "regola_locale_sintesi.png"), dpi=110, bbox_inches="tight")
