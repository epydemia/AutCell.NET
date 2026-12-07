"""Esperimento 27: tabelle e grafici (con M0 e M4 della prova 26 come riferimento). Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R26 = [json.loads(l) for l in open(os.path.join(HERE, "../2026-12-06-lontane/lontane/lontane.jsonl"))]
R = [r for r in R26 if r["cond"] in ("M0", "M4")] + [json.loads(l) for l in open(os.path.join(HERE, "ritardi_var/ritardi_var.jsonl"))]
NETS = ("α 0,1–1", "prestazioni η 0,5")
CONDS = ("M0", "J2", "J4", "M4", "M4 J2", "M4 J4")


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(lambda: collections.defaultdict(dict))   # (nome, cond) -> misura -> seme -> valore
for r in R:
    d, s, t = D[(r["nome"], r["cond"])], r["seed"], r["task"]
    if t == "base":
        d["S"][s] = perf(r); d["MC"][s] = r["mc"]; d["λ"][s] = r["lyap_carico"]
    elif t == "accumulo":
        d["acc"][s] = r["acc_r2"]["400"]
    elif t == "memoria":
        d["wm200"][s] = r["wm_acc_bins"]["200-400"]; d["wm400"][s] = r["wm_acc_bins"]["400-700"]
        d["wm_caso"][s] = r["controllo"]["wm_acc"]
    elif t == "ritmo60":
        d["R60"][s] = r["rhythm_R_off"]
    elif t == "ordine10":
        d["ord"][s] = r["ord_acc"]; d["ord_θ"][s] = r["soglia"]["ord_acc"]; d["ord_caso"][s] = r["controllo"]["ord_acc"]
        for i in range(4):
            d[f"p{i + 1}"][s] = r["ord_acc_pos"][i]
        d["mid"][s] = (r["ord_acc_pos"][1] + r["ord_acc_pos"][2]) / 2
        d["p1θ"][s] = r["soglia"]["ord_acc_pos"][0]
        for k in ("0-50", "50-150", "150-300"):
            d[f"ord_{k}"][s] = r["ord_acc_bins"][k]
    elif t == "terzo100":
        d["terzo"][s] = r["seq2_acc"]; d["terzo_θ"][s] = r["soglia"]["seq2_acc"]; d["terzo_caso"][s] = r["controllo"]["seq2_acc"]
    d["EEG"][(s, t)] = r["eeg"]
    d["ferme"][(s, t)] = r.get("frozen", 0) > 0 or r.get("alive", 1) < 1


def L_seed(d, s):
    acc = min(max(d["acc"][s], 0), 1)
    wm = min(max(((d["wm200"][s] + d["wm400"][s]) / 2 - 0.25) / 0.75, 0), 1)
    return (acc + wm + d["R60"][s]) / 3


def summary(k):
    d = D[k]
    m = {x: (np.mean(list(d[x].values())) if d[x] else np.nan) for x in list(d) if x not in ("EEG", "ferme")}
    seeds = sorted(set(d["S"]) & set(d["acc"]) & set(d["wm200"]) & set(d["R60"]))
    L = [L_seed(d, s) for s in seeds]
    m["L"] = np.mean(L) if L else np.nan
    m["SL"] = np.mean([(d["S"][s] + l) / 2 for s, l in zip(seeds, L)]) if L else np.nan
    m["EEGmax"] = max(d["EEG"].values()) if d["EEG"] else np.nan
    m["EEG"] = np.mean(list(d["EEG"].values())) if d["EEG"] else np.nan
    m["ferme"] = sum(d["ferme"].values())
    m["n"] = len(d["ord"])
    m["mid_seeds"] = [d["mid"][s] for s in sorted(d["mid"])]
    return m


print("Esperimento 27: ritardi eterogenei (J = ritardo extra 0–J cicli per sinapsi), da soli e con M 4 connessioni lontane; M0 e M4 dalla prova 26; medie sui semi\n")
print("== Ordine (passo 10; caso 0,25) e terzo ordine (A B C A B D, passo 100; caso 0,5)")
cols = ["ord", "p1", "p2", "p3", "p4", "mid", "ord_θ", "p1θ", "ord_caso", "ord_0-50", "ord_150-300", "terzo", "terzo_θ", "terzo_caso"]
for n in NETS:
    print(f"\n-- {n}")
    print(f"{'cond':11} semi " + " ".join(c.rjust(8) for c in cols) + "   mid per seme")
    for c in CONDS:
        m = summary((n, c))
        print(f"{c:11} {m['n']:4d} " + " ".join(f"{m.get(x, np.nan):8.2f}" for x in cols) + "   "
              + " ".join(f"{v:.2f}" for v in m["mid_seeds"]))
print("\n== Batteria: S = compiti brevi, L = (accumulo + memoria riscalata + ritmo P 60)/3")
cols2 = ["S", "MC", "λ", "acc", "wm200", "wm400", "wm_caso", "R60", "L", "SL", "EEG", "EEGmax", "ferme"]
for n in NETS:
    print(f"\n-- {n}")
    print(f"{'cond':11} " + " ".join(c.rjust(7) for c in cols2))
    for c in CONDS:
        m = summary((n, c))
        print(f"{c:11} " + " ".join(f"{m.get(x, np.nan):7.2f}" for x in cols2))
print("\nEEG > 0,5:", ", ".join(f"{r['nome']} {r['cond']} s{r['seed']} {r['task']} ({r['eeg']:.2f}, picco {r['bianco']['fpeak']:.3f}, cv {r['cv']:.3f})"
                             for r in R if r["eeg"] > 0.5) or "nessuno")

# ------------------------------------------------------------------ sintesi
meas = (("mid", "ordine: posizioni 2–3", 0.25), ("ord", "ordine: tutte", 0.25), ("terzo", "terzo ordine", 0.5),
        ("MC", "memoria breve (MC)", None), ("wm400", "memoria di lavoro 400–700", 0.25), ("SL", "batteria (S+L)/2", None))
fig, ax = plt.subplots(2, len(meas), figsize=(22, 7.5))
x = np.arange(3)
for i, n in enumerate(NETS):
    for j, (k, lab, ch) in enumerate(meas):
        a = ax[i, j]
        for off, fam, col in ((-0.12, ("M0", "J2", "J4"), "C0"), (0.12, ("M4", "M4 J2", "M4 J4"), "C1")):
            ys = [summary((n, c)).get(k, np.nan) for c in fam]
            a.plot(x + off, ys, "-o", color=col, label="senza connessioni lontane" if col == "C0" else "M 4 lontane")
            if k != "SL":
                for xi, c in enumerate(fam):
                    v = list(D[(n, c)][k].values()); a.scatter([xi + off] * len(v), v, color=col, s=10, alpha=.4)
        if ch: a.axhline(ch, color="0.6", ls=":")
        if k == "mid": a.axhline(0.4, color="C3", ls="-.", lw=1)
        a.set_xticks(x); a.set_xticklabels(["J 0", "J 2", "J 4"]); a.set_title(f"{n}: {lab}", fontsize=9)
        if i == 1: a.set_xlabel("ritardo extra per sinapsi (0–J cicli)")
ax[0, 0].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_var_sintesi.png"), dpi=110)

# ------------------------------------------------------------------ posizione seriale
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for i, n in enumerate(NETS):
    for c, st in zip(CONDS, ("k-o", "C0-o", "C2-o", "k--s", "C0--s", "C2--s")):
        m = summary((n, c))
        ax[i].plot(range(1, 5), [m.get(f"p{k}", np.nan) for k in range(1, 5)], st, label=c)
    ax[i].axhline(0.25, color="0.6", ls=":"); ax[i].set_ylim(0, 1); ax[i].set_xticks(range(1, 5))
    ax[i].set_title(f"{n}: ordine, curva di posizione seriale", fontsize=10); ax[i].set_xlabel("posizione")
ax[0].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_var_posizioni.png"), dpi=110)

# ------------------------------------------------------------------ tracce
def trace(n, c, t):
    base = f"{n}_{c}_s0_{t}".replace(" ", "_").replace(",", "").replace(".", "") + ".npy"
    for d in (os.path.join(HERE, "ritardi_var/tracce"), os.path.join(HERE, "../2026-12-06-lontane/lontane/tracce")):
        if os.path.exists(os.path.join(d, base)):
            return np.load(os.path.join(d, base))
sel = [(n, c) for n in NETS for c in ("M0", "J4", "M4 J4")]
fig, ax = plt.subplots(len(sel), 3, figsize=(19, 2.1 * len(sel)), gridspec_kw=dict(width_ratios=[3, 3, 2]))
for i, (n, c) in enumerate(sel):
    for j, t in enumerate(("ordine10", "memoria")):
        y = trace(n, c, t)
        if y is None: continue
        a = ax[i, j]; a.plot(y[:1500], lw=.6)
        a.text(0.01, 0.85, f"media 1ª/2ª metà {y[:len(y)//2].mean():.3f}/{y[len(y)//2:].mean():.3f}", transform=a.transAxes, fontsize=7)
        if j == 0:
            f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
            ax[i, 2].loglog(f[1:], P[1:], lw=.5)
        if i == 0: a.set_title(f"{t}: attività media dei neuroni senza ingresso (seme 0)", fontsize=9)
    ax[i, 0].set_ylabel(f"{n}\n{c}", fontsize=7)
ax[0, 2].set_title("spettro dell'ordine10", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_var_tracce.png"), dpi=100)
