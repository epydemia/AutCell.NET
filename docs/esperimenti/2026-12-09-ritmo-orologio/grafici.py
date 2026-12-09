"""Esperimento 36: grafici da rivaluta.jsonl → ritmo_v1_v2.png, ritmo_rumore.png."""
import os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "rivaluta.jsonl"))]
nets = list(dict.fromkeys(r["rete"] for r in R))
by = {n: [r for r in R if r["rete"] == n] for n in nets}
fig, ax = plt.subplots(figsize=(9, 4))
x = np.arange(len(nets))
for off, key, lab, col in ((-0.2, lambda r: r["v1"]["rhythm_R_off"], "v1 (com'era)", "#9aa5b1"),
                           (0.2, lambda r: r["v2"]["rhythm_R_off_v2"], "v2 (rumore 0,003 − periodo finto)", "#d1495b")):
    vals = [[key(r) for r in by[n]] for n in nets]
    ax.bar(x + off, [np.mean(v) for v in vals], 0.38, color=col, label=lab)
    for i, v in enumerate(vals):
        ax.plot([x[i] + off] * len(v), v, "k.", ms=4)
ax.set_xticks(x); ax.set_xticklabels([n.replace(" ", "\n", 2) for n in nets], fontsize=8)
ax.set_ylabel("ritmo nel silenzio (R_off)"); ax.set_ylim(0, 1.05); ax.legend(frameon=False)
ax.set_title("Ritmo P 60 a 32³, 4 semi: con la v2 nessuna rete tiene il ritmo")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritmo_v1_v2.png"), dpi=130)

fig, ax = plt.subplots(figsize=(6.5, 4))
sds = ["0", "0.0001", "0.001", "0.003", "0.01"]; xs = [1e-5, 1e-4, 1e-3, 3e-3, 1e-2]
for n in nets:
    ax.plot(xs, [np.mean([r["rumore"][s] for r in by[n]]) for s in sds], "o-", label=n)
syn = json.load(open(os.path.join(HERE, "sintetici.json")))
ax.axhline(syn["oscillatore 0,01"]["v2"]["rhythm_R_off_noisy"], color="k", ls="--", lw=1, label="oscillatore sintetico 0,01")
ax.axvline(3e-3, color="#d1495b", lw=1, ls=":")
ax.set_xscale("log"); ax.set_xticks(xs); ax.set_xticklabels(["0"] + sds[1:])
ax.set_xlabel("rumore di lettura aggiunto agli stati (dev. std)"); ax.set_ylabel("R nel silenzio, periodo vero")
ax.legend(fontsize=7, frameon=False); ax.set_title("L'informazione sul ritmo sta sotto 0,001")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritmo_rumore.png"), dpi=130)
