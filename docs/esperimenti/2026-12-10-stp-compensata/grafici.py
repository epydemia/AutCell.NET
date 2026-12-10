"""Esperimento 41 (STP compensata): tabella, controllo delle tracce, grafico.

Uso: PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt   (legge stp16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stp as S
from stp import ga10

OUT = os.path.join(HERE, "stp16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 41: STP compensata sulla baseline 6, 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
S.tabella(OUT)
print("\nRiferimento (prova 39): baseline 6 0,766; STP deprime non compensata 0,185; STP facilita non compensata 0,147")


def spettro(x):
    y = x - x.mean(); P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return P / max(P.sum(), 1e-30)


print("\n== Tracce con una riga spettrale > 0,15 della potenza (periodo = lunghezza / frequenza)")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float)
    P = spettro(x); k = int(np.argmax(P))
    if P[k] > 0.15:
        per = len(x) / k if k else float("inf")
        print(f"{f}: picco {P[k]:.2f} alla frequenza {k}/{len(x)} (periodo {per:.1f} cicli), dev. std {x.std():.1e}")

by = {}
for r in rows:
    by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
names = list(S.VARS)
sc = {n: [ga10.seed_score(by[(n, k)]) for k in S.SEEDS] for n in names}
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4), gridspec_kw=dict(width_ratios=[1.4, 1, 1]))
x = np.arange(len(names)); wd = 0.27
for i, (lab, j, c) in enumerate((("(S v2 + L)/2", 0, "#1f6f8b"), ("S v2", 1, "#7fb3c8"), ("L", 2, "#c0392b"))):
    v = [np.mean([s[j] for s in sc[n]]) for n in names]
    ax[0].bar(x + (i - 1) * wd, v, wd - 0.02, color=c, label=lab)
ax[0].axhline(0.766, color="#1f6f8b", lw=0.8, ls=":")
ax[0].text(len(names) - 0.5, 0.775, "baseline 6", ha="right", fontsize=8, color="#1f6f8b")
ax[0].set_xticks(x); ax[0].set_xticklabels([n.replace(" ", "\n") for n in names], fontsize=8)
ax[0].set_ylim(0, 1.05); ax[0].set_ylabel("punteggio (media dei 2 semi)"); ax[0].legend(frameon=False, ncol=3, loc="upper right")
ax[0].set_title("batteria v2, guadagno ricorrente × k")
for n, c in (("facilita_x055", "#888"), ("facilita_x080", "#c0392b")):
    tr = np.load(os.path.join(OUT, "tracce", f"{n}_s1_riposo.npy")).astype(float)
    ax[1].plot(tr[:600] - tr.mean(), color=c, lw=1, label=n.replace("_x0", " ×0,").replace("_", " "))
    P = spettro(tr); fr = np.arange(len(P)) / len(tr)
    ax[2].plot(fr[1:], P[1:], color=c, lw=0.8)
ax[1].set_xlabel("cicli di riposo (senza ingresso)"); ax[1].set_ylabel("attività media − media")
ax[1].set_title("a riposo, seme 1"); ax[1].legend(frameon=False)
ax[2].set_xlabel("frequenza (1/ciclo)"); ax[2].set_ylabel("frazione della potenza"); ax[2].set_xlim(0, 0.5)
ax[2].set_title("spettro a riposo, seme 1")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "stp_sintesi.png"), dpi=130)
