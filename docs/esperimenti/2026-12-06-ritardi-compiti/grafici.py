"""Esperimento 24: tabelle e grafici. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "compiti/compiti.jsonl"))]
NETS = ("prestazioni", "α 0,1–1")
ROWS = [("L1", 1.0)] + [(st, c) for st in ("L2 ritardi", "L2 senza") for c in (1.0, 1.5, 2.0, 3.0)]


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(lambda: collections.defaultdict(dict))   # (nome, st, c) -> misura -> seme -> valore
for r in R:
    d, s, t = D[(r["nome"], r["struct"], r["c"])], r["seed"], r["task"]
    if t == "base":
        d["S"][s] = perf(r); d["MC"][s] = r["mc"]; d["λ"][s] = r["lyap_carico"]; d["EEG"][s] = r["eeg"]; d["act"][s] = r["act"]
    elif t == "accumulo":
        d["acc"][s] = r["acc_r2"]["400"]
    elif t == "memoria":
        d["wm200"][s] = r["wm_acc_bins"]["200-400"]; d["wm400"][s] = r["wm_acc_bins"]["400-700"]
        d["caso"][s] = r["controllo"]["wm_acc"]
    else:
        d["R60"][s] = r["rhythm_R_off"]
    d["EEGall"][(s, t)] = r["eeg"]
    if r.get("frozen"): d["ferme"][(s, t)] = 1


def L_seed(d, s):
    acc = min(max(d["acc"][s], 0), 1)
    wm = min(max(((d["wm200"][s] + d["wm400"][s]) / 2 - 0.25) / 0.75, 0), 1)
    return (acc + wm + d["R60"][s]) / 3


def summary(k):
    d = D[k]; seeds = sorted(d["S"])
    L = [L_seed(d, s) for s in seeds]; S = [d["S"][s] for s in seeds]
    m = {x: np.mean(list(d[x].values())) for x in ("S", "MC", "λ", "acc", "wm200", "wm400", "R60", "caso", "act")}
    m.update(L=np.mean(L), SL=np.mean([(a + b) / 2 for a, b in zip(S, L)]), SLs=[(a + b) / 2 for a, b in zip(S, L)],
             EEG=np.mean(list(d["EEGall"].values())), EEGmax=max(d["EEGall"].values()), ferme=len(d["ferme"]))
    return m


print("Esperimento 24: batteria (run accorciati della prova 21) su 1 livello e 2 livelli con/senza ritardi; 2 semi")
cols = ["S", "MC", "λ", "acc", "wm200", "wm400", "R60", "L", "SL", "EEG", "EEGmax", "caso", "ferme"]
for n in NETS:
    print(f"\n== {n}")
    print("struttura      c   " + " ".join(c.rjust(6) for c in cols) + "   (S+L)/2 per seme")
    for st, c in ROWS:
        m = summary((n, st, c))
        print(f"{st:12} {c:4.1f}  " + " ".join(f"{m[x]:6.2f}" if x != "ferme" else f"{m[x]:6d}" for x in cols),
              "  ", " ".join(f"{v:.3f}" for v in m["SLs"]))

# ------------------------------------------------------------------ figura di sintesi
fig, ax = plt.subplots(2, 4, figsize=(17, 7.5), sharex=True)
for i, n in enumerate(NETS):
    ref = summary((n, "L1", 1.0))
    for j, (x, lab) in enumerate((("SL", "(S+L)/2"), ("MC", "MC (compiti brevi)"), ("wm400", "memoria di lavoro 400–700"), ("acc", "accumulo W 400"))):
        a = ax[i, j]
        for st, col in (("L2 ritardi", "C0"), ("L2 senza", "C1")):
            cs = (1.0, 1.5, 2.0, 3.0)
            ys = [summary((n, st, c))[x] for c in cs]
            a.plot(cs, ys, "-o", color=col, label=st.replace("L2", "2 livelli").replace("senza", "senza ritardi").replace("ritardi", "con ritardi", 1) if "ritardi" in st and "senza" not in st else "2 livelli senza ritardi")
            # semi singoli
            for c in cs:
                d = D[(n, st, c)]
                if x == "SL": v = summary((n, st, c))["SLs"]
                elif x == "MC": v = list(d["MC"].values())
                else: v = list(d[x].values())
                a.scatter([c] * len(v), v, s=10, color=col, alpha=.4)
        a.axhline(ref[x], color="k", ls="--", lw=1, label="1 livello (riferimento)")
        if x == "wm400": a.axhline(0.25, color="0.6", ls=":", lw=1, label="caso")
        a.set_title(f"{n}: {lab}", fontsize=10)
        if i == 1: a.set_xlabel("c (guadagno × √(26/K) × c)")
ax[0, 0].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "compiti_sintesi.png"), dpi=110)

# ------------------------------------------------------------------ tracce
T = os.path.join(HERE, "compiti/tracce")
sel = [("prestazioni", "L1", 1.0), ("prestazioni", "L2 ritardi", 1.0), ("prestazioni", "L2 senza", 2.0),
       ("α 0,1–1", "L1", 1.0), ("α 0,1–1", "L2 ritardi", 3.0), ("α 0,1–1", "L2 senza", 3.0)]
fig, ax = plt.subplots(len(sel), 2, figsize=(16, 2 * len(sel)), sharex="col")
for i, (n, st, c) in enumerate(sel):
    for j, task in enumerate(("memoria", "ritmo60")):
        p = os.path.join(T, f"{n}_{st}_c{c}_s0_{task}.npy".replace(" ", "_").replace(",", ""))
        if os.path.exists(p):
            y = np.load(p); ax[i, j].plot(y[:3000], lw=.5)
            ax[i, j].text(0.01, 0.85, f"media 1ª/2ª metà {y[:len(y)//2].mean():.3f}/{y[len(y)//2:].mean():.3f}", transform=ax[i, j].transAxes, fontsize=7)
        ax[i, j].set_ylabel(f"{n}\n{st} c {c}", fontsize=7)
ax[0, 0].set_title("memoria di lavoro: attività media dei neuroni senza ingresso (seme 0, primi 3.000 cicli registrati)", fontsize=9)
ax[0, 1].set_title("ritmo P 60: idem", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "compiti_tracce.png"), dpi=100)
