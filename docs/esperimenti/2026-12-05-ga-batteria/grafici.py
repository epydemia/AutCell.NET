"""Esperimento 21: grafici e tabelle. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
P20 = os.path.join(HERE, "../2026-12-05-compiti-lunghi/lunghi")
G = [json.loads(l) for l in open(os.path.join(HERE, "ga8/generazioni.jsonl"))]
RUNS = [json.loads(l) for l in open(os.path.join(P20, "lunghi.jsonl"))] + \
       [json.loads(l) for l in open(os.path.join(HERE, "conferma/lunghi.jsonl"))]


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def amin(g):
    return g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)


# ---------------------------------------------------------------- GA
print("== GA (2 semi, run accorciati): migliore e mediana per generazione")
for g in G:
    f = [x["fitness"] for x in g["pop"]]; b = g["pop"][0]; gg = b["genes"]
    print(f"gen {g['gen']}: migliore {max(f):.3f} (g {gg['gain']:.2f} inh {gg['inh']:.3f} α {amin(gg):.3f}–{gg['alpha']:.2f}, "
          f"S {np.mean(b['S']):.2f} L {np.mean(b['L']):.2f} MC {np.mean(b['mc']):.1f}) | mediana {np.median(f):.3f} | "
          f"EEG ≥ 0,7: {np.mean([e >= 0.7 for x in g['pop'] for v in x['eeg'].values() for e in v]) * 100:.0f}% dei run")
seen = {}
for g in G:
    for x in g["pop"]: seen[x["gk"]] = x
allx = list(seen.values())
print(f"\nreti diverse valutate: {len(allx)}")
print("correlazione fra breve S e lungo L (media sui semi):", round(float(np.corrcoef([np.mean(x['S']) for x in allx], [np.mean(x['L']) for x in allx])[0, 1]), 2))
eeg_all = [(np.mean(x["S"]) + np.mean(x["L"])) / 2 for x in allx]
eeg_m = [np.mean([e for v in x["eeg"].values() for e in v]) for x in allx]
print("correlazione fra punteggio (S+L)/2 ed EEG medio:", round(float(np.corrcoef(eeg_all, eeg_m)[0, 1]), 2))

# ---------------------------------------------------------------- conferma
D = collections.defaultdict(lambda: collections.defaultdict(list))
for r in RUNS:
    n, t = r["nome"], r["task"]
    if t == "base":
        D[n]["perf"].append(perf(r)); D[n]["MC"].append(r["mc"]); D[n]["λ"].append(r["lyap_carico"])
    elif t == "accumulo":
        D[n]["acc400"].append(r["acc_r2"]["400"]); D[n]["acc800"].append(r["acc_r2"]["800"])
    elif t == "memoria":
        D[n]["wm200"].append(r["wm_acc_bins"]["200-400"]); D[n]["wm400"].append(r["wm_acc_bins"]["400-700"])
    elif t.startswith("ritmo"):
        D[n]["R" + t[5:]].append(r["rhythm_R_off"])
    elif t == "contesto":
        D[n]["ctx"].append(r["ctx_acc"])
    D[n]["eeg"].append(r["eeg"])
    if "controllo" in r and t == "memoria": D[n]["ctrl_wm"].append(r["controllo"]["wm_acc"])


def L_of(d):
    acc = min(max(np.mean(d["acc400"]), 0), 1)
    wm = min(max(((np.mean(d["wm200"]) + np.mean(d["wm400"])) / 2 - 0.25) / 0.75, 0), 1)
    return (acc + wm + np.mean(d["R60"])) / 3


ORDER = ["prestazioni", "prestazioni α 0,91", "GA8 migliore", "α 0,1–1", "α 0,03–1", "ritmo", "EEG sotto carico"]
keys = ["perf", "MC", "λ", "acc400", "acc800", "wm200", "wm400", "R20", "R60", "R200", "ctx", "eeg"]
print("\n== Conferma: batteria completa della prova 20, 4 semi, run lunghi")
print("rete".ljust(20), " ".join(k.rjust(6) for k in keys), "     S      L  (S+L)/2")
for n in ORDER:
    d = D[n]; S, L = np.mean(d["perf"]), L_of(d)
    print(n.ljust(20), " ".join(f"{np.mean(d[k]):6.2f}" for k in keys), f"{S:6.3f} {L:6.3f} {(S + L) / 2:7.3f}")
print("\nMC per seme:", {n: [round(v, 1) for v in D[n]["MC"]] for n in ("GA8 migliore", "α 0,1–1", "prestazioni α 0,91")})
print("controllo del caso, memoria di lavoro (atteso 0,25):", {n: round(float(np.mean(D[n]["ctrl_wm"])), 3) for n in ORDER if D[n]["ctrl_wm"]})

# ---------------------------------------------------------------- figure
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
for g in G:
    f = [x["fitness"] for x in g["pop"]]
    ax[0].scatter(np.full(len(f), g["gen"]) + np.random.default_rng(g["gen"]).uniform(-.15, .15, len(f)), np.maximum(f, 0), s=14, c="0.6")
ax[0].plot([g["gen"] for g in G], [max(x["fitness"] for x in g["pop"]) for g in G], "C0-o", label="migliore")
ax[0].plot([g["gen"] for g in G], [np.median([x["fitness"] for x in g["pop"]]) for g in G], "C1-o", label="mediana")
ax[0].set(xlabel="generazione", ylabel="fitness (S+L)/2, media − dev. std su 2 semi", title="GA sulla batteria completa"); ax[0].legend()
sc = ax[1].scatter([np.mean(x["S"]) for x in allx], [np.mean(x["L"]) for x in allx], c=[np.log10(amin(x["genes"])) for x in allx], cmap="viridis", s=24)
fig.colorbar(sc, ax=ax[1], label="log10 α_min")
ax[1].set(xlabel="compiti brevi S", ylabel="compiti lunghi L", title=f"{len(allx)} reti del GA: breve contro lungo")
x = np.arange(len(ORDER)); S = [np.mean(D[n]["perf"]) for n in ORDER]; L = [L_of(D[n]) for n in ORDER]
ax[2].bar(x - .2, S, .4, label="brevi S"); ax[2].bar(x + .2, L, .4, label="lunghi L")
ax[2].plot(x, [(a + b) / 2 for a, b in zip(S, L)], "k_", ms=22, mew=3, label="(S+L)/2")
ax[2].set_xticks(x, [n.replace(" ", "\n", 1) for n in ORDER], fontsize=8); ax[2].set_ylim(0, 1)
ax[2].set_title("conferma: 4 semi, run lunghi"); ax[2].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga8_sintesi.png"), dpi=110)

fig, ax = plt.subplots(3, 1, figsize=(14, 7), sharex=True)
for a, n in zip(ax, ("prestazioni α 0,91", "GA8 migliore", "α 0,1–1")):
    k = n.replace(" ", "_").replace(",", "")
    p = os.path.join(HERE if n != "α 0,1–1" else os.path.dirname(P20) + "/lunghi", "conferma/tracce" if n != "α 0,1–1" else "tracce", f"{k}_memoria_s0.npy")
    if os.path.exists(p):
        y = np.load(p); a.plot(y[:2000], lw=.6)
    a.set_ylabel(n, fontsize=9)
ax[0].set_title("attività media dei neuroni senza ingresso, memoria di lavoro, seme 0 (ultimi 5.000 cicli, primi 2.000)")
ax[-1].set_xlabel("ciclo")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga8_tracce.png"), dpi=110)
