"""Esperimenti 29 (GA) e 30 (conferma): tabelle e grafici. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GENS = [json.loads(l) for l in open(os.path.join(HERE, "ga9/generazioni.jsonl"))]
RUNS = [json.loads(l) for l in open(os.path.join(HERE, "ga9/run.jsonl"))]
REFN = {"α M0": dict(jitter=0, long=0, gain=8.0), "α J2": dict(jitter=2, long=0, gain=8.0), "α J4": dict(jitter=4, long=0, gain=8.0),
        "α M4 J2": dict(jitter=2, long=4, gain=8.0), "prestazioni M0": dict(jitter=0, long=0, eta=0.5),
        "prestazioni J2": dict(jitter=2, long=0, eta=0.5)}


def refname(g):
    for n, d in REFN.items():
        if all(abs(g[k] - v) < 1e-6 for k, v in d.items()) and (("gain" in d) == (abs(g["eta"] - 1.0) < 1e-6)) \
                and (("gain" in d) == (abs(g["ratio"] - 0.1) < 1e-6)):
            return n
    return ""


def amin(g):
    return g["alpha"] * (g["ratio"] if g["ratio"] < 0.9 else 1)


def gtxt(g):
    return (f"g {g['gain']:5.2f} inh {g['inh']:.2f} α {amin(g):.3f}–{g['alpha']:.3f} η {g['eta']:.2f} "
            f"J {g['jitter']:.0f} M {g['long']:.0f}")


print("Esperimento 29: GA con i geni dei ritardi, punteggio S v2 (16³, semi 0–1)\n")
print("== Generazioni")
print(f"{'gen':>3} {'migliore':>8} {'mediana':>8} {'S2':>5} {'L':>5}   geni del migliore")
for G in GENS:
    b = G["pop"][0]
    print(f"{G['gen']:3d} {b['fitness']:8.3f} {np.median([x['fitness'] for x in G['pop']]):8.3f} {np.mean(b['S']):5.2f} "
          f"{np.mean(b['L']):5.2f}   {gtxt(b['genes'])}")

# tutte le reti valutate (ultima valutazione di ciascuna)
ALL = {}
for G in GENS:
    for x in G["pop"]:
        ALL[x["gk"]] = dict(x, gen=ALL.get(x["gk"], {}).get("gen", G["gen"]))
ranked = sorted(ALL.values(), key=lambda x: -x["fitness"])
print(f"\n== Le 12 reti migliori fra le {len(ALL)} valutate (fitness = media − dev. std dei 2 semi)")
print(f"{'fitness':>7} {'seme 0':>6} {'seme 1':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} {'MC300':>6} {'C2':>5} {'NARMA':>5} gen  geni")
for x in ranked[:12]:
    p = x["parti"]
    print(f"{x['fitness']:7.3f} {x['punteggio'][0]:6.3f} {x['punteggio'][1]:6.3f} {np.mean(x['S']):5.2f} {np.mean(x['L']):5.2f} "
          f"{np.mean([q['acc400'] for q in p]):5.2f} {np.mean([q['wm'] for q in p]):5.2f} {np.mean([q['ritmo'] for q in p]):5.2f} "
          f"{np.mean(x['mc300']):6.1f} {np.mean(x['c2']):5.0f} {np.mean(x['narma']):5.2f} {x['gen']:3d}  {gtxt(x['genes'])} {refname(x['genes'])}")
print("\n== Riferimenti (generazione 0)")
for x in sorted(GENS[0]["pop"], key=lambda x: -x["fitness"]):
    if refname(x["genes"]):
        print(f"{refname(x['genes']):16} fitness {x['fitness']:.3f}  semi {x['punteggio']}  S2 {np.mean(x['S']):.2f} L {np.mean(x['L']):.2f} "
              f"MC300 {np.mean(x['mc300']):.1f} C2 {np.mean(x['c2']):.0f}")
fr = [r for r in RUNS if r.get("frozen", 0) > 0.5 or r.get("alive", 1) < 0.5]
e = np.array([r["eeg"] for r in RUNS])
print(f"\nrun: {len(RUNS)}; con più di metà dei neuroni letti fermi o morti: {len(fr)}")
print(f"EEG: ≥ 0,5 in {np.sum(e >= 0.5)} run, ≥ 0,7 in {np.sum(e >= 0.7)}; massimo {e.max():.2f}")
for r in sorted(RUNS, key=lambda r: -r["eeg"])[:5]:
    print(f"   EEG {r['eeg']:.2f} {r['task']:9} s{r['seed']} {gtxt(r['genes'])} {refname(r['genes'])}")
ok = [x for x in ALL.values() if x["fitness"] > 0.3]
print(f"\ncorrelazione fra S2 e L (reti con fitness > 0,3, n = {len(ok)}): "
      f"{np.corrcoef([np.mean(x['S']) for x in ok], [np.mean(x['L']) for x in ok])[0, 1]:.2f}")

# ------------------------------------------------------------------ grafico del GA
fig, ax = plt.subplots(1, 3, figsize=(18, 5))
xs = [G["gen"] for G in GENS]
ax[0].plot(xs, [G["pop"][0]["fitness"] for G in GENS], "o-", label="migliore")
ax[0].plot(xs, [np.median([x["fitness"] for x in G["pop"]]) for G in GENS], "s--", label="mediana")
for n in ("α J2", "α M4 J2", "prestazioni J2"):
    v = [x["fitness"] for x in GENS[0]["pop"] if refname(x["genes"]) == n]
    if v: ax[0].axhline(v[0], color="0.6", ls=":", lw=1); ax[0].text(xs[-1], v[0], " " + n, fontsize=7, va="center")
ax[0].set_xlabel("generazione"); ax[0].set_ylabel("fitness"); ax[0].legend(fontsize=8); ax[0].set_title("andamento del GA", fontsize=10)
S = [np.mean(x["S"]) for x in ALL.values()]; L = [np.mean(x["L"]) for x in ALL.values()]
sc = ax[1].scatter(S, L, c=[x["fitness"] for x in ALL.values()], cmap="viridis", vmin=0.3, vmax=0.8, s=22)
for x in ranked[:1]:
    ax[1].annotate(f"{x['fitness']:.3f}", (np.mean(x["S"]), np.mean(x["L"])), fontsize=7, xytext=(4, 4), textcoords="offset points")
for x in GENS[0]["pop"]:
    if refname(x["genes"]):
        ax[1].annotate(refname(x["genes"]), (np.mean(x["S"]), np.mean(x["L"])), fontsize=6, color="0.4", xytext=(4, -8), textcoords="offset points")
ax[1].plot([0, 1], [0.8, 0.8], ":", color="0.6"); ax[1].plot([0.8, 0.8], [0, 1], ":", color="0.6")
ax[1].set_xlabel("S v2 (memoria breve e calcolo)"); ax[1].set_ylabel("L (memoria lunga)"); ax[1].set_xlim(0, 1); ax[1].set_ylim(0, 1)
ax[1].set_title("tutte le reti valutate", fontsize=10); fig.colorbar(sc, ax=ax[1], label="fitness")
ok = sorted(ok, key=lambda x: x["fitness"])
ax[2].scatter([x["genes"]["jitter"] + np.random.default_rng(i).uniform(-.15, .15) for i, x in enumerate(ok)],
              [x["genes"]["long"] + np.random.default_rng(i + 99).uniform(-.15, .15) for i, x in enumerate(ok)],
              c=[x["fitness"] for x in ok], cmap="viridis", vmin=0.3, vmax=0.8, s=30)
ax[2].set_xlabel("delay_jitter J"); ax[2].set_ylabel("long_range M"); ax[2].set_title("geni dei ritardi (reti con fitness > 0,3)", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga9_sintesi.png"), dpi=110)

# ------------------------------------------------------------------ tracce delle prime 3
T = os.path.join(HERE, "ga9/tracce")
top = ranked[:3]
fig, ax = plt.subplots(len(top) * 2, 2, figsize=(16, 2.6 * len(top) * 2 / 1.3), gridspec_kw=dict(width_ratios=[3, 1]))
i = 0
for x in top:
    for s in (0, 1):
        for task, c in (("base", "C0"), ("memoria", "C1")):
            y = np.load(os.path.join(T, f"{x['gk']}_s{s}_{task}.npy"))
            ax[i, 0].plot(y[:1500], lw=.5, color=c, alpha=.85, label=task)
            f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
            ax[i, 1].loglog(f[1:], P[1:], lw=.5, color=c)
        ax[i, 0].text(0.01, 0.82, f"fitness {x['fitness']:.3f} seme {s}: {gtxt(x['genes'])}", transform=ax[i, 0].transAxes,
                      fontsize=7, bbox=dict(fc="w", ec="none", alpha=.8))
        i += 1
ax[0, 0].legend(fontsize=7, loc="upper right")
ax[0, 0].set_title("attività media dei neuroni senza ingresso (ultimi 5.000 cicli, primi 1.500 mostrati)", fontsize=9)
ax[0, 1].set_title("spettro", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga9_tracce.png"), dpi=90)

# ------------------------------------------------------------------ conferma (prova 30)
CP = os.path.join(HERE, "conferma9/conferma9.jsonl")
if os.path.exists(CP):
    import ga9
    R = collections.defaultdict(dict)
    for r in map(json.loads, open(CP)):
        R[(r["nome"], r["lato"], r["seed"])][r["task"]] = r
    print("\n\nEsperimento 30: conferma su semi nuovi (16³ semi 2–5, 32³ semi 0–1)\n")
    print(f"{'rete':20} {'lato':>4} {'semi':>4} {'(S+L)/2':>7} {'min':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} "
          f"{'MC300':>6} {'C2':>5} {'NARMA':>5} {'EEGmax':>6}   per seme")
    keys = sorted({(n, l) for n, l, _ in R}, key=lambda k: (k[1], k[0]))
    summ = {}
    for n, l in keys:
        rows = [(s, R[(n, l, s)]) for nn, ll, s in sorted(R) if (nn, ll) == (n, l) and len(R[(n, l, s)]) == 4]
        if not rows: continue
        sc = [(s,) + ga9.seed_score(rr) for s, rr in rows]
        summ[(n, l)] = sc
        m = lambda f: np.mean([f(rr) for _, rr in rows])
        print(f"{n:20} {l:4d} {len(rows):4d} {np.mean([x[1] for x in sc]):7.3f} {min(x[1] for x in sc):6.3f} "
              f"{np.mean([x[2] for x in sc]):5.2f} {np.mean([x[3] for x in sc]):5.2f} {np.mean([x[4]['acc400'] for x in sc]):5.2f} "
              f"{np.mean([x[4]['wm'] for x in sc]):5.2f} {np.mean([x[4]['ritmo'] for x in sc]):5.2f} {m(lambda r: r['base']['mc300']):6.1f} "
              f"{m(lambda r: r['base']['c2']):5.0f} {m(lambda r: r['base']['narma_nrmse']):5.2f} "
              f"{max(r[t]['eeg'] for _, r in rows for t in r):6.2f}   " + " ".join(f"s{x[0]} {x[1]:.3f}" for x in sc))
    cr = [r for v in R.values() for r in v.values() if r.get("frozen", 0) > 0.5 or r.get("alive", 1) < 0.5]
    print(f"\nrun con più di metà dei neuroni letti fermi o morti: {len(cr)}")
    fig, ax = plt.subplots(1, 2, figsize=(15, 4.8))
    for j, l in enumerate((16, 32)):
        ks = [k for k in summ if k[1] == l]
        for i, k in enumerate(ks):
            v = [x[1] for x in summ[k]]
            ax[j].bar(i, np.mean(v), color="C%d" % i, alpha=.6); ax[j].plot([i] * len(v), v, "ko", ms=4)
        ax[j].set_xticks(range(len(ks))); ax[j].set_xticklabels([k[0] for k in ks], fontsize=8, rotation=15)
        ax[j].set_ylim(0.4, 0.95); ax[j].set_ylabel("(S v2 + L)/2"); ax[j].set_title(f"{l}³, semi nuovi" if l == 16 else "32³, semi 0–1", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "conferma9_sintesi.png"), dpi=110)
    # tracce della conferma: seme peggiore di ogni rete
    T2 = os.path.join(HERE, "conferma9/tracce")
    ks = list(summ)
    fig, ax = plt.subplots(len(ks), 2, figsize=(16, 1.6 * len(ks)), gridspec_kw=dict(width_ratios=[3, 1]))
    for i, k in enumerate(ks):
        s = min(summ[k], key=lambda x: x[1])[0]; gk = R[(k[0], k[1], s)]["base"]["gk"]
        for task, c in (("base", "C0"), ("memoria", "C1")):
            y = np.load(os.path.join(T2, f"{gk}_{k[1]}_s{s}_{task}.npy"))
            ax[i, 0].plot(y[:1500], lw=.5, color=c, alpha=.85)
            f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
            ax[i, 1].loglog(f[1:], P[1:], lw=.5, color=c)
        ax[i, 0].text(0.01, 0.8, f"{k[0]} {k[1]}³ seme {s} (il peggiore)", transform=ax[i, 0].transAxes, fontsize=7,
                      bbox=dict(fc="w", ec="none", alpha=.8))
    fig.tight_layout(); fig.savefig(os.path.join(HERE, "conferma9_tracce.png"), dpi=90)
