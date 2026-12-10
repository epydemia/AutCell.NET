"""Esperimento 43 (biforcazione della STP che facilita): tabella, tracce, grafico.

Uso: PYTHONPATH=../../.. GA10_LATO=16 python grafici.py > risultati.txt
     (legge bif16/ e, per k 0,55, 0,66 e 0,80, ../2026-12-10-stp-compensata/stp16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import biforcazione as B
S = B.S
OUT = os.path.join(HERE, "bif16"); P41 = os.path.join(HERE, "../2026-12-10-stp-compensata/stp16")
rows = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
print(f"Esperimento 43: biforcazione della STP che facilita, 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
S.tabella(OUT)


def spettro(x):
    y = x - x.mean(); P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return P / max(P.sum(), 1e-30)


print("\n== Riga spettrale più forte di ogni traccia (periodo = lunghezza / frequenza)")
for f in sorted(os.listdir(os.path.join(OUT, "tracce"))):
    x = np.load(os.path.join(OUT, "tracce", f)).astype(float); P = spettro(x); k = int(np.argmax(P))
    print(f"{f}: picco {P[k]:.2f} alla frequenza {k}/{len(x)} (periodo {len(x) / max(k, 1):.1f} cicli), dev. std {x.std():.1e}")

# punti per k: prova 41 (0,55, 0,66, 0,80) e prova 43
pts = []
for path in (P41, OUT):
    by = {}
    for r in map(json.loads, open(os.path.join(path, "run.jsonl"))):
        if r["nome"].startswith("facilita"):
            by.setdefault((r["k"], r["seed"]), {})[r["task"]] = r
    for (k, s), rr in by.items():
        sc = S.ga10.seed_score(rr)
        pts.append(dict(k=k, seed=s, tot=sc[0], wm=sc[3]["wm"], mc=rr["base"]["mc300"],
                        amp=float(np.load(os.path.join(path, "tracce", f"facilita_x{str(k).replace('.', '').ljust(3, '0')}_s{s}_riposo.npy")).std())))
pts.sort(key=lambda p: (p["k"], p["seed"]))
print("\n== Per k e seme (prove 41 e 43)\n| k | seme | (S v2 + L)/2 | MC300 | wm | ampiezza a riposo |\n|---|---|---|---|---|---|")
for p in pts:
    print(f"| {p['k']:.2f} | {p['seed']} | {p['tot']:.3f} | {p['mc']:.1f} | {p['wm']:.2f} | {p['amp']:.1e} |")

fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for s, mk in ((0, "o"), (1, "s")):
    q = [p for p in pts if p["seed"] == s]; k = [p["k"] for p in q]
    ax[0].plot(k, [p["tot"] for p in q], marker=mk, color="#1f6f8b", label=f"(S v2 + L)/2, seme {s}")
    ax[0].plot(k, [p["wm"] for p in q], marker=mk, color="#c0392b", ls="--", label=f"memoria di lavoro, seme {s}")
    ax[1].plot(k, [p["mc"] for p in q], marker=mk, color="#1f6f8b", label=f"seme {s}")
    ax[2].semilogy(k, [max(p["amp"], 1e-9) for p in q], marker=mk, color="#444", label=f"seme {s}")
ax[0].axhline(0.766, color="#1f6f8b", lw=0.8, ls=":"); ax[1].axhline(61.1, color="#1f6f8b", lw=0.8, ls=":")
for a in ax:
    a.axvspan(0.69, 0.75, color="#f3d9a4", alpha=0.4, lw=0); a.set_xlabel("k (guadagno ricorrente × k)")
ax[0].set_title("batteria (puntinata: baseline 6)"); ax[0].legend(frameon=False, fontsize=7)
ax[1].set_title("MC300 (puntinata: baseline 6)"); ax[1].legend(frameon=False, fontsize=8)
ax[2].set_title("oscillazione a riposo: dev. std dell'attività media"); ax[2].legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "biforcazione_sintesi.png"), dpi=130)
