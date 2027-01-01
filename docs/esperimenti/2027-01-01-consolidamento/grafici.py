"""Prova 65: tabelle (risultati.txt) e figura (consolidamento_sintesi.png) da cons/consolidamento.jsonl."""
import os, json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from consolidamento import varianti, CAMBI, DOMINI, SONDA_OGNI, SEG_DOMINI, SEG_CAMBIO

R = [json.loads(l) for l in open(os.path.join(HERE, "cons", "consolidamento.jsonl"))]
V = [v["nome"] for v in varianti()]
STATI = sorted({r["stati"] for r in R})
NOME_STATI = {"AutCell-k62-stati": "base 1", "b1.3": "base 1,3"}
DIFF = ("parità", "XOR 1-2")                      # i domini dove la lettura delta dimentica
f2 = lambda x: f"{x:.2f}".replace(".", ",")
med = lambda xs: (f"{int(np.median([x for x in xs if x is not None]))}" if any(x is not None for x in xs) else "—") + \
    (f" ({sum(x is None for x in xs)} mai)" if any(x is None for x in xs) else "")


def sel(**k):
    return [r for r in R if all(r[a] == b for a, b in k.items())]


def dom(v, caso, stati=None):
    rr = [r for r in sel(misura="domini", variante=v, caso=caso) if stati is None or r["stati"] == stati]
    return dict(d1_prima=np.mean([r["fine"][0]["dominio 1"] for r in rr]),
                d1=np.mean([r["fine"][1]["dominio 1"] for r in rr]),
                d2=np.mean([r["fine"][1]["dominio 2"] for r in rr]),
                tutte=np.mean([r["fine"][1]["tutte"] for r in rr]),
                d2_al90=[r["D2_al90"] for r in rr], n=len(rr))


def cam(v, caso):
    rr = sel(misura="cambio", variante=v, caso=caso)
    return dict(b_al90=[r["B_al90"] for r in rr], b_fine=np.mean([r["fine"][1]["B"] for r in rr]),
                a_confl=np.mean([r["fine"][1]["A in conflitto"] for r in rr]),
                a3_50=np.mean([r["A3_prime50"] for r in rr]), a3_fine=np.mean([r["fine"][2]["A"] for r in rr]),
                b_50=np.mean([r["B_prime50"] for r in rr]), n=len(rr))


def sintesi(v):
    """Per variante: primo dominio conservato e secondo dominio imparato (media di parità e XOR 1-2),
    e nel cambio: prime 50 prove al ritorno ad A e prime 50 prove di B (media delle 4 coppie)."""
    d = [dom(v, c) for c in DIFF]; c = [cam(v, k) for k in CAMBI]
    return dict(d1=np.mean([x["d1"] for x in d]), d2=np.mean([x["d2"] for x in d]),
                tutte=np.mean([x["tutte"] for x in d]),
                a3_50=np.mean([x["a3_50"] for x in c]), b_50=np.mean([x["b_50"] for x in c]))


out = []
p = out.append
n_casi = len(sel(misura="domini", variante=V[0], caso=DOMINI[0]))
p(f"# Prova 65: consolidamento dei pesi d'uscita\n\nCasi per cella: {n_casi} (stati {', '.join(NOME_STATI.get(s, s) for s in STATI)}; 3 cubi × 2 semi d'uscita).\n")
p("## Sintesi per variante\n")
p("Domini: media di parità e XOR 1-2 (accuratezza della sonda a pesi fermi alla fine del secondo dominio). "
  "Cambio: media delle 4 coppie, accuratezza online nelle prime 50 prove.\n")
p("| variante | dominio 1 conservato | dominio 2 imparato | tutte le sequenze | ritorno ad A, prime 50 | B, prime 50 |")
p("|---|---|---|---|---|---|")
S = {v: sintesi(v) for v in V}
for v in V:
    s = S[v]; p(f"| {v} | {f2(s['d1'])} | {f2(s['d2'])} | {f2(s['tutte'])} | {f2(s['a3_50'])} | {f2(s['b_50'])} |")

p("\n## Domini in sequenza (sonda a pesi fermi)\n")
p("Celle: dominio 1 alla fine del primo segmento → dominio 1 / dominio 2 / tutte alla fine del secondo; prove al 90% nel secondo (mediana).\n")
for caso in DOMINI:
    p(f"\n### {caso}\n")
    p("| variante | " + " | ".join(NOME_STATI.get(s, s) for s in STATI) + " | prove al 90% nel dominio 2 |")
    p("|---|" + "---|" * len(STATI) + "---|")
    for v in V:
        cells = []
        for st in STATI:
            d = dom(v, caso, st)
            cells.append(f"{f2(d['d1_prima'])} → {f2(d['d1'])} / {f2(d['d2'])} / {f2(d['tutte'])}")
        p(f"| {v} | " + " | ".join(cells) + f" | {med(dom(v, caso)['d2_al90'])} |")

p("\n## Cambio di regola A → B → A\n")
p("Celle: B prove al 90% (mediana) | B a fine segmento (sonda) | A sulle sequenze in conflitto a fine B (sonda) | "
  "ritorno ad A, prime 50 prove (online) | A a fine corsa (sonda).\n")
for caso in CAMBI:
    p(f"\n### {caso}\n")
    p("| variante | B al 90% | B a fine segmento | A in conflitto a fine B | ritorno ad A, prime 50 | A a fine corsa |")
    p("|---|---|---|---|---|---|")
    for v in V:
        c = cam(v, caso)
        p(f"| {v} | {med(c['b_al90'])} | {f2(c['b_fine'])} | {f2(c['a_confl'])} | {f2(c['a3_50'])} | {f2(c['a3_fine'])} |")

open(os.path.join(HERE, "risultati.txt"), "w").write("\n".join(out) + "\n")

# ---------- figura ----------
def famiglia(v):
    return "delta" if v.startswith("delta") else v.split()[0]

COL = {"delta": "#444444", "saturo": "#1f77b4", "utile": "#2ca02c", "proiezione": "#d62728"}
MARK = {"delta": "s", "saturo": "o", "utile": "^", "proiezione": "D"}
migliore = {fam: max([v for v in V if famiglia(v) == fam], key=lambda v: S[v]["tutte"]) for fam in COL if fam != "delta"}
migliore["delta"] = "delta η 1"

fig, ax = plt.subplots(2, 3, figsize=(18, 10.5))
fig.suptitle("Prova 65, consolidamento dei pesi d'uscita (lettura delta, stati base 1 e base 1,3)", x=0.01, ha="left")

a = ax[0, 0]
for v in V:
    fam = famiglia(v); s = S[v]
    a.scatter(s["d2"], s["d1"], c=COL[fam], marker=MARK[fam], s=60 if v in migliore.values() else 25,
              edgecolors="k" if v in migliore.values() else "none", label=None)
for fam in COL:
    a.scatter([], [], c=COL[fam], marker=MARK[fam], label=fam)
for fam, v in migliore.items():
    a.annotate(v, (S[v]["d2"], S[v]["d1"]), fontsize=7, xytext=(4, 4), textcoords="offset points")
a.set_xlabel("dominio 2 imparato (sonda)"); a.set_ylabel("dominio 1 conservato (sonda)")
a.set_title("a. domini in sequenza: conservare contro imparare\n(media parità e XOR 1-2, fine del secondo dominio)", loc="left", fontsize=10)
a.set_xlim(-0.02, 1.02); a.set_ylim(-0.02, 1.02); a.grid(alpha=.3); a.legend(fontsize=8, loc="center left")

for j, caso in enumerate(DIFF):
    a = ax[0, 1 + j]
    for fam, v in migliore.items():
        rr = sel(misura="domini", variante=v, caso=caso)
        t = (np.arange(len(rr[0]["traccia"]["dominio 1"])) + 1) * SONDA_OGNI
        a.plot(t, np.mean([r["traccia"]["dominio 1"] for r in rr], 0), c=COL[fam], lw=2, label=f"{v}: dominio 1")
        a.plot(t, np.mean([r["traccia"]["dominio 2"] for r in rr], 0), c=COL[fam], lw=1, ls="--")
    a.axvline(SEG_DOMINI, c="k", lw=.8); a.set_ylim(-0.02, 1.02); a.grid(alpha=.3)
    a.set_xlabel("prova"); a.set_title(f"{'bc'[j]}. {caso} in due domini: — dominio 1, - - dominio 2 (sonda)", loc="left", fontsize=10)
    a.legend(fontsize=7, loc="center right")

a = ax[1, 0]
for v in V:
    fam = famiglia(v); s = S[v]
    a.scatter(s["b_50"], s["a3_50"], c=COL[fam], marker=MARK[fam], s=60 if v in migliore.values() else 25,
              edgecolors="k" if v in migliore.values() else "none")
a.set_xlabel("B, accuratezza nelle prime 50 prove"); a.set_ylabel("ritorno ad A, prime 50 prove")
a.set_title("d. cambio di regola A → B → A (media delle 4 coppie)", loc="left", fontsize=10); a.grid(alpha=.3)

a = ax[1, 1]
caso = "maggioranza → XOR 2-3"
for fam, v in migliore.items():
    rr = sel(misura="cambio", variante=v, caso=caso)
    t = (np.arange(len(rr[0]["traccia"]["A"])) + 1) * SONDA_OGNI
    a.plot(t, np.mean([r["traccia"]["A"] for r in rr], 0), c=COL[fam], lw=2, label=v)
    a.plot(t, np.mean([r["traccia"]["B"] for r in rr], 0), c=COL[fam], lw=1, ls="--")
for x in (SEG_CAMBIO, 2 * SEG_CAMBIO): a.axvline(x, c="k", lw=.8)
a.set_ylim(-0.02, 1.02); a.grid(alpha=.3); a.set_xlabel("prova"); a.legend(fontsize=7)
a.set_title(f"e. {caso}: — A, - - B (sonda)", loc="left", fontsize=10)

a = ax[1, 2]
for fam, v in migliore.items():
    if fam in ("delta", "proiezione"): continue
    rr = sel(misura="domini", variante=v, caso="parità")
    t = (np.arange(len(rr[0]["c_medio"])) + 1) * SONDA_OGNI
    a.plot(t, np.mean([r["c_medio"] for r in rr], 0), c=COL[fam], lw=2, label=v)
a.axvline(SEG_DOMINI, c="k", lw=.8); a.set_ylim(0, 1); a.grid(alpha=.3); a.set_xlabel("prova"); a.legend(fontsize=8)
a.set_title("f. consolidamento medio c, parità in due domini", loc="left", fontsize=10)

fig.tight_layout()
fig.savefig(os.path.join(HERE, "consolidamento_sintesi.png"), dpi=110)
print("ok")
