"""Esperimento 27, conferma: tabelle e grafico. Uso: python conferma.py > conferma.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "conferma/ritardi_var.jsonl"))]
CONDS = ("M0", "J2", "M4 J2", "32³ M0", "32³ J2")


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(lambda: collections.defaultdict(dict))   # cond -> misura -> seme -> valore
for r in R:
    d, s, t = D[r["cond"]], r["seed"], r["task"]
    if t == "base":
        d["S"][s] = perf(r); d["MC"][s] = r["mc"]; d["QC"][s] = r["qc"]; d["XC"][s] = r["xc"]; d["NARMA"][s] = r["narma"]
        d["lato"][s] = r["lato"]; d["secs"][s] = r["secs"]
    elif t == "accumulo":
        d["acc"][s] = r["acc_r2"]["400"]
    elif t == "memoria":
        d["wm200"][s] = r["wm_acc_bins"]["200-400"]; d["wm400"][s] = r["wm_acc_bins"]["400-700"]
        d["wm_caso"][s] = r["controllo"]["wm_acc"]
    elif t == "ritmo60":
        d["R60"][s] = r["rhythm_R_off"]
    d["EEG"][(s, t)] = r["eeg"]
    d["ferme"][(s, t)] = r.get("frozen", 0) > 0 or r.get("alive", 1) < 1
for d in D.values():
    for s in d["S"]:
        wm = min(max(((d["wm200"][s] + d["wm400"][s]) / 2 - 0.25) / 0.75, 0), 1)
        d["L"][s] = (min(max(d["acc"][s], 0), 1) + wm + d["R60"][s]) / 3
        d["SL"][s] = (d["S"][s] + d["L"][s]) / 2

cols = ["S", "MC", "QC", "XC", "NARMA", "acc", "wm200", "wm400", "wm_caso", "R60", "L", "SL"]
print("Esperimento 27, conferma: α 0,1–1, sola batteria; 16³ semi 3–5, 32³ semi 0–1 (medie sui semi)\n")
print(f"{'cond':7} {'lato':>4} " + " ".join(c.rjust(7) for c in cols) + "  EEGmax ferme   (S+L)/2 per seme")
for c in CONDS:
    d = D[c]
    print(f"{c:7} {int(np.mean(list(d['lato'].values()))):4d} " + " ".join(f"{np.mean(list(d[x].values())):7.2f}" for x in cols)
          + f"  {max(d['EEG'].values()):6.2f} {sum(d['ferme'].values()):5d}   "
          + " ".join(f"s{s} {d['SL'][s]:.2f}" for s in sorted(d["SL"])))
print("\nPer seme (S / L / memoria 400–700 / ritmo P 60):")
for c in CONDS:
    d = D[c]
    print(f"{c:7} " + "   ".join(f"s{s} {d['S'][s]:.2f}/{d['L'][s]:.2f}/{d['wm400'][s]:.2f}/{d['R60'][s]:.2f}" for s in sorted(d["S"])))
print("\nDurata del compito base (s): " + ", ".join(f"{c} {np.mean(list(D[c]['secs'].values())):.0f}" for c in CONDS))

# ------------------------------------------------------------------ grafico: (S+L)/2 per seme e tracce
T = os.path.join(HERE, "conferma/tracce")
fig = plt.figure(figsize=(17, 7.5))
gs = fig.add_gridspec(3, 3, width_ratios=[2.2, 3, 2])
a = fig.add_subplot(gs[:, 0])
for i, c in enumerate(CONDS):
    v = [D[c]["SL"][s] for s in sorted(D[c]["SL"])]
    a.bar(i, np.mean(v), 0.6, color="0.85" if "M0" in c else "C0", edgecolor="0.4")
    a.scatter([i] * len(v), v, color="k", s=14, zorder=3)
    for s, y in zip(sorted(D[c]["SL"]), v):
        a.text(i + 0.12, y, f"s{s}", fontsize=7, va="center")
a.set_xticks(range(len(CONDS))); a.set_xticklabels(CONDS, fontsize=9); a.set_ylim(0.5, 1)
a.set_ylabel("(S+L)/2"); a.set_title("batteria: (S+L)/2 per seme (barra = media)", fontsize=10)
for i, (c, s) in enumerate((("M0", 5), ("J2", 5), ("M4 J2", 3))):
    p = os.path.join(T, f"α_01–1_{c}_s{s}_memoria".replace(" ", "_") + ".npy")
    y = np.load(p)
    ax = fig.add_subplot(gs[i, 1]); ax.plot(y[:1500], lw=.6)
    ax.text(0.01, 0.85, f"{c}, seme {s}; media 1ª/2ª metà {y[:2500].mean():.3f}/{y[2500:].mean():.3f}", transform=ax.transAxes, fontsize=7, bbox=dict(fc="w", ec="none", alpha=.8))
    if i == 0: ax.set_title("memoria: attività media dei neuroni senza ingresso (16³)", fontsize=9)
    f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
    ax2 = fig.add_subplot(gs[i, 2]); ax2.loglog(f[1:], P[1:], lw=.5); ax2.set_ylim(1e-6, 1e-1)
    if i == 0: ax2.set_title("spettro", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "conferma.png"), dpi=105)
