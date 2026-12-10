"""Esperimento 42 (combinazioni delle aggiunte utili): tabella, controllo delle tracce, grafico.

Uso: PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
     (legge combinazioni16/ e, per i riferimenti, ../2026-12-10-varianti/varianti16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import combinazioni as C
from combinazioni import ga10, V

OUT = os.path.join(HERE, "combinazioni16")
REF = os.path.join(HERE, "../2026-12-10-varianti/varianti16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 42: combinazioni sulla baseline 6, 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
C.tabella(OUT)
print("\nRiferimenti dalla prova 39 (stesso codice del modello, stessi semi):")
keep = dict(V.VARIANTS); V.VARIANTS.clear()
REFN = ("baseline 6", "normalizzazione", "NMDA", "lontane per neurone λ 2")
V.VARIANTS.update({k: keep[k] for k in REFN}); V.tabella(REF)
V.VARIANTS.clear(); V.VARIANTS.update(keep)


def peak(x):
    y = x - x.mean(); P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30)), int(np.argmax(P))


print("\n== Tracce con una riga spettrale > 0,2 della potenza")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float)
    p, k = peak(x)
    if p > 0.2:
        print(f"{f}: picco {p:.2f} alla frequenza {k}/{len(x)}, dev. std {x.std():.1e}")


def punteggi(path, names):
    by = {}
    for r in map(json.loads, open(os.path.join(path, "run.jsonl"))):
        by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
    return {n: [ga10.seed_score(by[(n, k)]) for k in C.SEEDS] for n in names}


sc = punteggi(REF, REFN) | punteggi(OUT, list(C.COMBO))
names = list(REFN) + list(C.COMBO)
short = lambda n: (n.replace("normalizzazione", "norm.").replace("lontane per neurone λ 2", "lontane λ 2")
                   .replace(" + ", "\n+ "))
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6), gridspec_kw=dict(width_ratios=[1.7, 1]))
x = np.arange(len(names)); wd = 0.27
for i, (lab, j, c) in enumerate((("(S v2 + L)/2", 0, "#1f6f8b"), ("S v2", 1, "#7fb3c8"), ("L", 2, "#c0392b"))):
    v = [np.mean([s[j] for s in sc[n]]) for n in names]
    ax[0].bar(x + (i - 1) * wd, v, wd - 0.02, color=c, label=lab)
ax[0].axhline(np.mean([s[0] for s in sc["baseline 6"]]), color="#1f6f8b", lw=0.8, ls=":")
ax[0].axvline(len(REFN) - 0.5, color="#bbb", lw=0.8)
ax[0].set_xticks(x); ax[0].set_xticklabels([short(n) for n in names], fontsize=7)
ax[0].set_ylim(0, 1.05); ax[0].set_ylabel("punteggio (media dei 2 semi)"); ax[0].legend(frameon=False, ncol=3, loc="upper right")
ax[0].set_title("prova 39 (a sinistra) e combinazioni (a destra), 16³")
for n in names:
    wm = np.mean([s[3]["wm"] for s in sc[n]])
    ax[1].scatter(wm, np.mean([s[1] for s in sc[n]]), s=40, color="#888" if n in REFN else "#c0392b")
    ax[1].annotate(short(n).replace("\n", " "), (wm, np.mean([s[1] for s in sc[n]])), fontsize=6.5,
                   xytext=(4, 2), textcoords="offset points")
ax[1].set_xlabel("memoria di lavoro (parte di L)"); ax[1].set_ylabel("S v2 (memoria breve)")
ax[1].set_title("lo scambio fra memoria breve e di lavoro")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "combinazioni_sintesi.png"), dpi=130)
