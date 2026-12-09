"""Esperimento 38 (rumore intrinseco sulla baseline 6): tabella, controllo delle tracce, grafico.

Uso: PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt   (legge rumore16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rumore as R
from rumore import ga10

OUT = os.path.join(HERE, "rumore16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 38: rumore intrinseco sulla baseline 6, 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
R.tabella(OUT)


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
    by.setdefault((r["sigma"], r["gf"], r["seed"]), {})[r["task"]] = r
sig = [s for s, gf in R.CONDS if gf == 1.0]
xs = [s if s > 0 else 0.003 for s in sig]


def mean(s, f):
    v = [f(by[(s, 1.0, k)]) for k in R.SEEDS if all(t in by.get((s, 1.0, k), {}) for t in ga10.TASKS)]
    return np.mean(v), np.min(v), np.max(v)


fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
for lab, f, c in (("(S v2 + L)/2", lambda x: ga10.seed_score(x)[0], "#1f6f8b"),
                  ("S v2", lambda x: ga10.seed_score(x)[1], "#7fb3c8"),
                  ("L", lambda x: ga10.seed_score(x)[2], "#c0392b")):
    m = np.array([mean(s, f) for s in sig])
    ax[0].plot(xs, m[:, 0], "o-", color=c, lw=2, label=lab)
    ax[0].fill_between(xs, m[:, 1], m[:, 2], color=c, alpha=0.15, lw=0)
ax[0].set_xscale("log"); ax[0].set_xticks(xs); ax[0].set_xticklabels(["0"] + [f"{s:g}" for s in sig[1:]])
ax[0].set_xlabel("σ_n (rumore per neurone e per ciclo)"); ax[0].set_ylabel("punteggio (media dei 2 semi)")
ax[0].set_title("batteria v2, baseline 6 a 16³"); ax[0].legend(frameon=False); ax[0].set_ylim(0, 1)
mm = [np.mean([by[(s, 1.0, k)]["riposo"]["m"] for k in R.SEEDS]) for s in sig]
cv = [np.mean([by[(s, 1.0, k)]["riposo"]["cv"] for k in R.SEEDS]) for s in sig]
ax[1].plot(xs, mm, "o-", color="#1f6f8b", lw=2, label="m (stimatore MR)")
ax[1].axhspan(0.98, 0.995, color="#888", alpha=0.2, lw=0); ax[1].text(0.004, 0.93, "corteccia a riposo", fontsize=8, color="#555")
ax2 = ax[1].twinx(); ax2.plot(xs, np.array(cv) * 100, "s--", color="#c0392b", lw=1.5, label="CV attività (%)")
ax2.set_ylabel("CV dell'attività media (%)"); ax2.set_ylim(0, 1)
ax[1].set_xscale("log"); ax[1].set_xticks(xs); ax[1].set_xticklabels(["0"] + [f"{s:g}" for s in sig[1:]])
ax[1].set_xlabel("σ_n"); ax[1].set_ylabel("m"); ax[1].set_ylim(0, 1.05)
ax[1].set_title("a riposo (senza ingresso)")
h1, l1 = ax[1].get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax[1].legend(h1 + h2, l1 + l2, frameon=False, loc="center right")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "rumore_sintesi.png"), dpi=130)
