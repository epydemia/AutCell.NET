"""Baseline 3: tabella della batteria completa. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = ["../2026-12-05-compiti-lunghi/lunghi/lunghi.jsonl", "../2026-12-05-ga-batteria/conferma/lunghi.jsonl", "baseline3/lunghi.jsonl"]
RUNS = [json.loads(l) for p in SRC for l in open(os.path.join(HERE, p))]


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(lambda: collections.defaultdict(list))
for r in RUNS:
    d, t = D[r["nome"]], r["task"]
    if t == "base":
        d["S"].append(perf(r)); d["MC"].append(r["mc"]); d["NARMA"].append(r["narma"]); d["λ"].append(r["lyap_carico"])
    elif t == "accumulo":
        d["acc400"].append(r["acc_r2"]["400"]); d["acc800"].append(r["acc_r2"]["800"])
    elif t == "memoria":
        d["wm200"].append(r["wm_acc_bins"]["200-400"]); d["wm400"].append(r["wm_acc_bins"]["400-700"])
        d["caso"].append(r["controllo"]["wm_acc"])
    elif t.startswith("ritmo"):
        d["R" + t[5:]].append(r["rhythm_R_off"])
    elif t == "contesto":
        d["ctx"].append(r["ctx_acc"])
    if t in ("base", "accumulo", "memoria", "contesto"): d["EEG"].append(r["eeg"])     # il ritmo impone l'EEG
    d["semi"].append(r["seed"])


def L_of(d):
    acc = min(max(np.mean(d["acc400"]), 0), 1)
    wm = min(max(((np.mean(d["wm200"]) + np.mean(d["wm400"])) / 2 - 0.25) / 0.75, 0), 1)
    return (acc + wm + np.mean(d["R60"])) / 3


ORDER = [("prestazioni", "16³"), ("prestazioni α 0,91", "16³"), ("prestazioni η 0,5", "16³"), ("GA8 migliore", "16³"),
         ("GA8 λ 1-20", "16³"), ("α 0,1–1", "16³"), ("α 0,1–1 32³", "32³")]
K = ["S", "MC", "NARMA", "λ", "acc400", "acc800", "wm200", "wm400", "R20", "R60", "R200", "ctx", "caso", "EEG"]
print("Batteria completa della prova 20 (run lunghi). EEG medio sui compiti senza ritmo imposto.")
print("rete".ljust(22), "lato semi", " ".join(k.rjust(6) for k in K), "     L  (S+L)/2")
for n, lato in ORDER:
    d = D[n]
    print(n.ljust(22), lato.rjust(4), f"{len(set(d['semi'])):4d}", " ".join(f"{np.mean(d[k]):6.2f}" for k in K),
          f"{L_of(d):6.3f} {(np.mean(d['S']) + L_of(d)) / 2:7.3f}")

fig, ax = plt.subplots(figsize=(11, 4.6))
x = np.arange(len(ORDER)); S = [np.mean(D[n]["S"]) for n, _ in ORDER]; L = [L_of(D[n]) for n, _ in ORDER]
ax.bar(x - .2, S, .4, color="#2a6fdb", label="compiti brevi S"); ax.bar(x + .2, L, .4, color="#d9730d", label="compiti lunghi L")
ax.plot(x, [(a + b) / 2 for a, b in zip(S, L)], "k_", ms=24, mew=3, label="(S+L)/2")
ax.set_xticks(x, [n.replace(" 32³", "") .replace(" ", "\n", 1) + f"\n{l}" for n, l in ORDER], fontsize=8); ax.set_ylim(0, 1)
ax.set_title("Baseline 3: batteria completa (4 semi a 16³, 2 a 32³)"); ax.legend(fontsize=8, loc="lower right")
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="0.92")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "baseline3.png"), dpi=110)

# tracce: attività media dei neuroni senza ingresso (memoria di lavoro e ritmo a P 60), seme 0
T = [("α 0,1–1 32³", "memoria"), ("α 0,1–1 32³", "ritmo60"), ("prestazioni η 0,5", "memoria"), ("GA8 λ 1-20", "memoria")]
fig, ax = plt.subplots(len(T), 1, figsize=(14, 2.1 * len(T)))
print("\n== Tracce (seme 0, ultimi 5.000 cicli): media, deviazione standard, minimo e massimo")
for a, (n, t) in zip(ax, T):
    y = np.load(os.path.join(HERE, "baseline3/tracce", f"{n.replace(' ', '_').replace(',', '')}_{t}_s0.npy"))
    a.plot(y[:2000], lw=.6, color="#2a6fdb"); a.set_ylabel(f"{n}\n{t}", fontsize=8)
    print(f"  {n} {t}: media {y.mean():.4f}, dev. std {y.std():.4f}, min {y.min():.4f}, max {y.max():.4f}, metà1 {y[:2500].mean():.4f} metà2 {y[2500:].mean():.4f}")
ax[0].set_title("attività media dei neuroni senza ingresso, seme 0 (primi 2.000 dei 5.000 cicli finali)", fontsize=9)
ax[-1].set_xlabel("ciclo"); fig.tight_layout(); fig.savefig(os.path.join(HERE, "baseline3_tracce.png"), dpi=110)
