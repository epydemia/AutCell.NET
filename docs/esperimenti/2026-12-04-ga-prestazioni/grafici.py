"""Statistiche e grafici dell'esperimento 18 (GA sulle prestazioni, giro 7).

Legge ga7/run.jsonl (un run per riga), ga7/generazioni.jsonl e ga7/tracce.npz.
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "ga7")
rs = [json.loads(l) for l in open(os.path.join(D, "run.jsonl"))]
G = [json.loads(l) for l in open(os.path.join(D, "generazioni.jsonl"))]
TR = np.load(os.path.join(D, "tracce.npz"))


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); ok = ~(np.isnan(a) | np.isnan(b))
    ra = np.argsort(np.argsort(a[ok])); rb = np.argsort(np.argsort(b[ok]))
    return float(np.corrcoef(ra, rb)[0, 1]), int(ok.sum())


amin = lambda g: g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)
lab = lambda g: (f"g {g['gain']:.2f} inh {g['inh']:.2f} α {g['alpha']:.2f}" if g["ratio"] >= 0.9
                 else f"g {g['gain']:.2f} inh {g['inh']:.2f} α {amin(g):.3f}–{g['alpha']:.2f}")
E = lambda r: r["bianco"]["eeg"]
for r in rs: r["perf"] = perf(r)

# individui (3 semi ciascuno)
ind = {}
for r in rs: ind.setdefault(r["gk"], []).append(r)
ind = {k: v for k, v in ind.items() if len(v) == 3}
I = [dict(gk=k, genes=v[0]["genes"], perf=np.mean([r["perf"] for r in v]), fit=np.mean([r["perf"] for r in v]) - np.std([r["perf"] for r in v]),
          mc=np.mean([r["mc"] for r in v]), eeg=np.mean([E(r) for r in v]), eeg_min=min(E(r) for r in v),
          beta=np.mean([r["bianco"]["beta"] or 0 for r in v]), cv=np.mean([r["cv"] for r in v]),
          lam=np.mean([r["lyap_carico"] for r in v])) for k, v in ind.items()]
print(f"run {len(rs)}, individui distinti {len(I)}, generazioni {len(G)}")
P = [r["perf"] for r in rs]
for nm, v in [("EEG v4", [E(r) for r in rs]), ("β", [r["bianco"]["beta"] or np.nan for r in rs]), ("CV", [r["cv"] for r in rs]),
              ("|λ| sotto carico", [abs(r["lyap_carico"]) for r in rs]), ("guadagno", [r["gain"] for r in rs]),
              ("inibizione", [r["inh"] for r in rs]), ("log α_min/α_max", [np.log(r["alpha_min"] / r["alpha_max"]) for r in rs])]:
    c, n = spearman(P, v); print(f"Spearman prestazione – {nm} (tutti i run): {c:+.2f} (n {n})")
good = [r for r in rs if r["perf"] >= 0.75]
c, n = spearman([r["perf"] for r in good], [E(r) for r in good])
print(f"Spearman prestazione – EEG tra i run con prestazione ≥ 0,75: {c:+.2f} (n {n})")
print(f"run con prestazione ≥ 0,75: {len(good)}; di questi con EEG ≥ 0,7: {sum(E(r) >= 0.7 for r in good)}")
print("\n| gen | fitness migliore | fitness mediana | prestazione mediana | MC mediana | EEG mediano | run con EEG ≥ 0,7 | α eterogeneo nella popolazione |")
print("|---|---|---|---|---|---|---|---|")
for g in G:
    p = g["pop"]
    print(f"| {g['gen']} | {p[0]['fitness']:.3f} | {np.median([x['fitness'] for x in p]):.3f} | {np.median([np.mean(x['perf']) for x in p]):.2f} | "
          f"{np.median([np.mean(x['mc']) for x in p]):.1f} | {np.median([np.mean(x['eeg']) for x in p]):.2f} | "
          f"{np.mean([e >= 0.7 for x in p for e in x['eeg']]) * 100:.0f}% | {sum(x['genes']['ratio'] < 0.9 for x in p)}/{len(p)} |")
print("\nmigliori 12 individui di tutto il GA:")
print("| individuo | fitness | prestazione | MC | EEG medio (min) | β | CV | λ sotto carico |")
print("|---|---|---|---|---|---|---|---|")
for x in sorted(I, key=lambda x: -x["fit"])[:12]:
    print(f"| {lab(x['genes'])} | {x['fit']:.3f} | {x['perf']:.2f} | {x['mc']:.1f} | {x['eeg']:.2f} ({x['eeg_min']:.2f}) | {x['beta']:+.2f} | {x['cv']:.3f} | {x['lam']:+.3f} |")
print("\nmigliori individui con α eterogeneo:")
for x in sorted([x for x in I if x["genes"]["ratio"] < 0.9], key=lambda x: -x["fit"])[:5]:
    print(f"  {lab(x['genes'])}: fitness {x['fit']:.3f} prestazione {x['perf']:.2f} MC {x['mc']:.1f} EEG {x['eeg']:.2f} ({x['eeg_min']:.2f})")

# --- grafico 1 ----------------------------------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(18, 5.2))
gens = [g["gen"] for g in G]
ax[0].plot(gens, [g["pop"][0]["fitness"] for g in G], "o-", label="fitness migliore")
ax[0].plot(gens, [np.median([x["fitness"] for x in g["pop"]]) for g in G], "s-", label="fitness mediana")
ax[0].plot(gens, [np.mean([e >= 0.7 for x in g["pop"] for e in x["eeg"]]) for g in G], "^--", label="quota di run con EEG ≥ 0,7 (non premiato)")
ax[0].set(xlabel="generazione", ylim=(0, 1), title="Andamento del GA"); ax[0].legend(fontsize=8); ax[0].grid(alpha=.3)
sc = ax[1].scatter([E(r) for r in rs], P, c=[r["gain"] for r in rs], cmap="viridis", s=10, alpha=.6)
plt.colorbar(sc, ax=ax[1], label="guadagno")
c, _ = spearman(P, [E(r) for r in rs])
ax[1].set(xlabel="EEG v4 sotto carico (talamo sul 50%)", ylabel="prestazione composta", title=f"Tutti i run (Spearman {c:+.2f})", xlim=(-.03, 1.03))
ax[1].grid(alpha=.3)
sc = ax[2].scatter([x["genes"]["gain"] for x in I], [x["genes"]["inh"] for x in I], c=[x["fit"] for x in I], cmap="magma", s=30,
                   marker="o", edgecolors=["k" if x["genes"]["ratio"] < 0.9 else "none" for x in I])
plt.colorbar(sc, ax=ax[2], label="fitness")
ax[2].set(xlabel="guadagno", ylabel="inibizione", title="Individui valutati (bordo nero: α eterogeneo)"); ax[2].grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "ga7_sintesi.png"), dpi=100)


# --- grafico 2: tracce dei migliori ----------------------------------------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


best = G[-1]["pop"][0]
bv = sorted([r for r in rs if r["gk"] == best["gk"]], key=lambda r: r["seed"])
ref = sorted([r for r in rs if r["genes"] == dict(gain=4.0, inh=0.65, alpha=1.0, ratio=1.0)], key=lambda r: r["seed"])
picks = [("migliore del GA", r) for r in bv] + [("riferimento (prova 17)", ref[0])]
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.6 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lb, r), (a0, a1) in zip(picks, axs):
    x = TR[f"{r['key']}_s{r['seed']}"].astype(float)
    a0.plot(x, lw=.4)
    a0.set_title(f"{lb}: {lab(r['genes'])}, seme {r['seed']} — prestazione {r['perf']:.2f}, MC {r['mc']:.1f}, "
                 f"CV {r['cv']:.3f}, EEG {E(r):.2f} (β {r['bianco']['beta'] or 0:+.2f}), λc {r['lyap_carico']:+.3f}", fontsize=8)
    f, Pw = welch(x); a1.loglog(f[1:], Pw[1:], lw=.8); a1.set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "ga7_tracce.png"), dpi=95)
