"""Esperimento 44 (uscita plastica, M6b): tabella, tracce, grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt   (legge uscita16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import uscita as U

OUT = os.path.join(HERE, "uscita16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 44: uscita plastica a tre fattori sulla baseline 6, 16³, semi {sorted({r['seed'] for r in rows})} ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
U.tabella(OUT)

print("\n== Tracce dell'attività media del cubo (ultimi 20.000 cicli): media, dev. std, riga spettrale più forte")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float); y = x - x.mean()
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0; P /= max(P.sum(), 1e-30); k = int(np.argmax(P))
    print(f"{f}: media {x.mean():.3f}, dev. std {x.std():.1e}, picco {P[k]:.2f} al periodo {len(x) / max(k, 1):.1f} cicli")

col = {"controllo (η 0)": "#888", "uscita plastica η 0,05": "#1f6f8b", "uscita plastica η 0,2": "#7fb3c8",
       "cubo senza Hebb": "#2e8b57", "inversione alla prova 500": "#c0392b",
       "premio ritardato di 20 cicli": "#8e44ad", "decisione 30 cicli dopo lo stimolo": "#d68910",
       "decisione 100 cicli dopo lo stimolo": "#6e2c00"}
fig, ax = plt.subplots(1, 2, figsize=(14, 4.6))
for n, c in col.items():
    r = [x for x in rows if x["nome"] == n]
    if not r: continue
    a = np.array([x["acc"] for x in r]); xs = (np.arange(a.shape[1]) + 1) * U.BLK
    ax[0].plot(xs, a.mean(0), color=c, lw=1.6, label=n)
    m = np.array([x["sonde_margine"] for x in r]); ax[1].plot(np.arange(m.shape[1]) * U.BLK, m.mean(0), color=c, lw=1.6, label=n)
for a in ax:
    a.set_xlabel("prove"); a.axvline(500, color="#c0392b", lw=0.6, ls=":")
ax[0].axhline(0.5, color="#888", lw=0.6, ls=":"); ax[0].set_ylim(0, 1.03)
ax[0].set_ylabel("risposte giuste (blocchi di 50 prove, con esplorazione)"); ax[0].set_title("apprendimento, media dei semi")
ax[0].legend(frameon=False, fontsize=7, loc="lower right")
ax[1].axhline(0, color="#888", lw=0.6); ax[1].set_ylabel("margine nelle sonde (a_giusta − a_sbagliata)")
ax[1].set_title("sonde senza esplorazione né premio")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "uscita_sintesi.png"), dpi=130)
