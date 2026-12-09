"""Esperimento 39 (una aggiunta alla volta sulla baseline 6): tabella, controllo delle tracce, grafico.

Uso: PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt   (legge varianti16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import varianti as V
from varianti import ga10

OUT = os.path.join(HERE, "varianti16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 39: una aggiunta alla volta sulla baseline 6, 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
V.tabella(OUT)


def peak(x):
    y = x - x.mean(); P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30)), int(np.argmax(P))


print("\n== Tracce con una riga spettrale > 0,2 della potenza")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float)
    p, k = peak(x)
    if p > 0.2:
        print(f"{f}: picco {p:.2f} alla frequenza {k}/{len(x)}, dev. std {x.std():.1e}")

by = {}
for r in rows:
    by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
names = list(V.VARIANTS)
sc = {n: [ga10.seed_score(by[(n, k)]) for k in V.SEEDS] for n in names}
fig, ax = plt.subplots(1, 2, figsize=(12, 4.4), gridspec_kw=dict(width_ratios=[1.4, 1]))
x = np.arange(len(names)); wd = 0.27
for i, (lab, j, c) in enumerate((("(S v2 + L)/2", 0, "#1f6f8b"), ("S v2", 1, "#7fb3c8"), ("L", 2, "#c0392b"))):
    v = [np.mean([s[j] for s in sc[n]]) for n in names]
    ax[0].bar(x + (i - 1) * wd, v, wd - 0.02, color=c, label=lab)
ax[0].axhline(np.mean([s[0] for s in sc["baseline 6"]]), color="#1f6f8b", lw=0.8, ls=":")
ax[0].set_xticks(x); ax[0].set_xticklabels([n.replace("lontane per neurone", "lontane\nper neur.").replace("normalizzazione", "normaliz.").replace("STP ", "STP\n") for n in names], fontsize=8)
ax[0].set_ylim(0, 1.05); ax[0].set_ylabel("punteggio (media dei 2 semi)"); ax[0].legend(frameon=False, ncol=3, loc="upper right")
ax[0].set_title("batteria v2, baseline 6 a 16³")
for n, c, lab in (("baseline_6", "#888", "baseline 6"), ("STP_facilita", "#c0392b", "STP che facilita")):
    tr = np.load(os.path.join(OUT, "tracce", f"{n}_s0_riposo.npy")).astype(float)[:1500]
    ax[1].plot(tr, color=c, lw=1, label=lab)
ax[1].set_xlabel("cicli di riposo (senza ingresso)"); ax[1].set_ylabel("attività media")
ax[1].set_title("a riposo, seme 0"); ax[1].legend(frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "varianti_sintesi.png"), dpi=130)
