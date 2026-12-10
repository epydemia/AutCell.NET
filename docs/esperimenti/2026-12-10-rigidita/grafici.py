"""Esperimento 45 (rigidità dell'uscita plastica): tabella, tracce, grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt          (prova 45, legge rig16/)
     PYTHONPATH=../../.. python grafici.py b > risultati_b.txt      (prova 45b, legge rig16b/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
B = len(sys.argv) > 1 and sys.argv[1] == "b"
if B:
    import rigidita_b                                   # imposta le condizioni della 45b
import rigidita as U

OUT = os.path.join(HERE, "rig16b" if B else "rig16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 45{'b' if B else ''}: rigidità dell'uscita plastica, baseline 6, 16³ ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
U.tabella(OUT)

print("\n== Accuratezza per blocchi di 100 prove (media dei semi)")
for n in U.CONDS:
    r = [x for x in rows if x["nome"] == n]
    if not r: continue
    ok = np.array([x["ok"] for x in r], float)
    print(f"{n:38s}", " ".join(f"{v:.2f}" for v in ok.reshape(len(r), -1, 100).mean((0, 2))))

print("\n== Tracce dell'attività media del cubo (ultimi 20.000 cicli): media, dev. std, riga spettrale più forte")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float); y = x - x.mean()
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0; P /= max(P.sum(), 1e-30); k = int(np.argmax(P))
    print(f"{f}: media {x.mean():.3f}, dev. std {x.std():.1e}, picco {P[k]:.2f} al periodo {len(x) / max(k, 1):.1f} cicli")

nomi = [n for n in U.CONDS if any(x["nome"] == n for x in rows)]
fig, axs = plt.subplots(2, 4, figsize=(16, 7), sharex=True)
axs = axs.ravel()
for ax, n in zip(axs, nomi):
    r = sorted([x for x in rows if x["nome"] == n], key=lambda x: x["seed"])
    for x in r:
        ok = np.convolve(np.array(x["ok"], float), np.ones(20) / 20, "valid")
        ax.plot(np.arange(len(ok)) + 20, ok, lw=0.9, alpha=0.8, label=f"seme {x['seed']}")
    for v in U.cond(n)["inverti"]:
        ax.axvline(v, color="#c0392b", lw=0.7, ls=":")
    ax.axhline(0.5, color="#888", lw=0.5, ls=":"); ax.set_ylim(-0.03, 1.03); ax.set_title(n, fontsize=9)
axs[0].set_ylabel("risposte giuste (media mobile, 20 prove)"); axs[4].set_ylabel("risposte giuste (media mobile, 20 prove)")
axs[0].legend(frameon=False, fontsize=7, loc="lower left")
ax = axs[len(nomi)] if len(nomi) < len(axs) else None
if ax is not None:
    for n in nomi:
        r = [x for x in rows if x["nome"] == n]
        w = np.array([x["norma_W"] for x in r]).mean(0)
        ax.plot((np.arange(len(w)) + 1) * U.BLK, w, lw=1.4, label=n)
    ax.set_yscale("log"); ax.set_title("|W|, media dei semi", fontsize=9); ax.legend(frameon=False, fontsize=6)
for a in axs[4:]:
    a.set_xlabel("prove")
for a in axs[len(nomi) + 1:]:
    a.axis("off")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "rigidita_b_sintesi.png" if B else "rigidita_sintesi.png"), dpi=120)
