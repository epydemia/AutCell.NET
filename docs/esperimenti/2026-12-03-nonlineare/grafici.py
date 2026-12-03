"""Grafici e tabella dei compiti non lineari (legge risultati.jsonl e λ dall'esperimento sulla memoria)."""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
rs = [json.loads(l) for l in open(os.path.join(HERE, "risultati.jsonl"))]
lyap = {}
for r in map(json.loads, open(os.path.join(HERE, "../2026-12-03-memoria/risultati.jsonl"))):
    if "lyap" in r and "mc" not in r:
        lyap.setdefault(r["rete"], []).append(r["lyap"])
nets = list(dict.fromkeys(r["rete"] for r in sorted(rs, key=lambda r: np.mean(lyap[r["rete"]]))))

M = [("mc", "memoria lineare MC"), ("qc", "capacità quadratica QC"), ("xc", "capacità incrociata XC"),
     ("xor_cap", "XOR ritardato (Σ r², ritardi 0–10)"), ("narma_nrmse", "NARMA-10: errore NRMSE (più basso = meglio)")]


def stat(n, c, k):
    v = [r[k] for r in rs if r["rete"] == n and r["c"] == c]
    return np.mean(v), np.std(v)


fig, axs = plt.subplots(2, 3, figsize=(16, 9)); axs = axs.ravel()
for ax, (k, title) in zip(axs, M):
    for c, mk in ((0.3, "o"), (1.0, "s")):
        for n in nets:
            m, s = stat(n, c, k); l = np.mean(lyap[n])
            col = "tab:red" if "_a" in n else ("tab:blue" if n.startswith("A") else "tab:green")
            ax.errorbar(l, m, xerr=np.std(lyap[n]), yerr=s, fmt=mk, color=col, alpha=.8, capsize=2)
            if c == 0.3 and k == "mc":
                ax.annotate(n.split(" ")[0], (l, m), fontsize=7, xytext=(3, 3), textcoords="offset points")
    ax.axvspan(0.02, 0.2, color="g", alpha=.08)
    ax.set(xlabel="λ (senza ingresso)", title=title); ax.grid(alpha=.3)
    if k == "narma_nrmse": ax.set_ylim(0, 1.2)
ax = axs[5]
for i, n in enumerate(nets):
    curves = [r["xor_r2"] for r in rs if r["rete"] == n and r["c"] == 0.3]
    ax.plot(np.mean(curves, axis=0), label=n, lw=1.2, ls="-" if "_a" not in n else "--",
            color=plt.cm.tab20(i / max(len(nets) - 1, 1)))
ax.set(xlabel="ritardo k", ylabel="r² XOR(b(t−k), b(t−k−1))", title="XOR ritardato, c = 0,3"); ax.legend(fontsize=6); ax.grid(alpha=.3)
fig.suptitle("Compiti non lineari in funzione del caos. Blu: A senza membrana, rosso: con membrana, verde: B; ○ c = 0,3, □ c = 1")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "nonlineare.png"), dpi=105)

print(f"| rete | λ | c | MC | QC | XC | XOR | NARMA-10 |")
print("|---|---|---|---|---|---|---|---|")
for n in nets:
    for c in (0.3, 1.0):
        cells = [f"{stat(n, c, k)[0]:.2f} ± {stat(n, c, k)[1]:.2f}" if k == "narma_nrmse" else
                 f"{stat(n, c, k)[0]:.1f} ± {stat(n, c, k)[1]:.1f}" for k, _ in M]
        print(f"| {n} | {np.mean(lyap[n]):+.3f} | {c} | " + " | ".join(cells[:4]) + f" | {cells[4]} |")
