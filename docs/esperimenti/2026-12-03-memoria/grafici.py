"""Grafici dell'esperimento di memory capacity (legge risultati.jsonl)."""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
rs = [json.loads(l) for l in open(os.path.join(HERE, "risultati.jsonl"))]
lyap = {}
for r in rs:
    if "lyap" in r and "mc" not in r:
        lyap.setdefault(r["rete"], []).append(r["lyap"])
nets = list(dict.fromkeys(r["rete"] for r in rs))

rows = []
for n in nets:
    for c in (0.3, 1.0):
        mc = [r["mc"] for r in rs if r["rete"] == n and r.get("c") == c]
        if mc:
            rows.append((n, c, np.mean(mc), np.std(mc), np.mean(lyap.get(n, [np.nan])), np.std(lyap.get(n, [np.nan]))))

fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for c, mk in ((0.3, "o"), (1.0, "s")):
    sel = [r for r in rows if r[1] == c]
    for n, _, m, s, l, ls in sel:
        col = "tab:red" if "a0" in n else ("tab:blue" if n.startswith("A") else "tab:green")
        ax[0].errorbar(l, m, xerr=ls, yerr=s, fmt=mk, color=col, alpha=.8, capsize=2)
        if c == 0.3:
            ax[0].annotate(n.split(" ")[0], (l, m), fontsize=7, xytext=(3, 3), textcoords="offset points")
ax[0].axvspan(0.02, 0.2, color="g", alpha=.1)
ax[0].set(xlabel="λ (senza ingresso)", ylabel="memory capacity (ritardi 1–50)",
          title="Memoria in funzione del caos\nblu: A senza membrana, rosso: con membrana, verde: B; ○ c=0,3, □ c=1")
ax[0].grid(alpha=.3)

for n in nets:
    curves = [r["r2"] for r in rs if r["rete"] == n and r.get("c") == 0.3]
    if curves:
        ax[1].plot(np.arange(1, 51), np.mean(curves, axis=0)[1:], label=n, lw=1.2,
                   ls="-" if "a0" not in n else "--")
ax[1].set(xlabel="ritardo k (cicli)", ylabel="r²(k)", title="Quanto a lungo si ricorda un ingresso (c=0,3)", xlim=(1, 30))
ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "memoria.png"), dpi=110)

print(f"{'rete':<28} {'λ':>14} {'MC c=0,3':>12} {'MC c=1':>12}")
for n in nets:
    l = lyap.get(n, [np.nan])
    m = {c: [r["mc"] for r in rs if r["rete"] == n and r.get("c") == c] for c in (0.3, 1.0)}
    print(f"{n:<28} {np.mean(l):+6.3f} ± {np.std(l):.3f} {np.mean(m[0.3]):6.2f} ± {np.std(m[0.3]):4.2f} {np.mean(m[1.0]):6.2f} ± {np.std(m[1.0]):4.2f}")
