"""Esperimento 37 (GA sulle due popolazioni, ritmo v2) e conferma: tabelle e grafici.

Uso: python grafici.py > risultati.txt   (legge ga10v2/ e, se c'è, conferma10/)
"""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GENS = [json.loads(l) for l in open(os.path.join(HERE, "ga10v2/generazioni.jsonl"))]
RUNS = [json.loads(l) for l in open(os.path.join(HERE, "ga10v2/run.jsonl"))]
BASE5 = "947c8b0a05"     # baseline 5 (veloce M 2, quota 0,5) fra i riferimenti della generazione 0
NAMES = {"cb5bc76a56": "vincitore", "d8db3a211e": "secondo", "7de12ab35d": "terzo", "6b68a5a7d4": "quarto", BASE5: "baseline 5"}


def amin(g, p):
    return g[p + "_alpha"] * (g[p + "_ratio"] if g[p + "_ratio"] < 0.9 else 1)


def gtxt(g):
    return " | ".join(f"{n} g {g[p + '_gain']:.2f} inh {g[p + '_inh']:.2f} α {amin(g, p):.3f}–{g[p + '_alpha']:.3f} "
                      f"η {g[p + '_eta']:.2f} M {g[p + '_long']:.0f}" for n, p in (("veloce", "f"), ("lenta", "s"))) + \
        f" | J {g['jitter']:.0f} quota {g['quota']:.3f}"


def peak(x):
    y = np.asarray(x, float) - np.mean(x)
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30))


def tracce(folder, gk):
    """(riga spettrale massima, deriva massima) sulle tracce di una rete."""
    pk, dr = [], []
    for f in os.listdir(os.path.join(HERE, folder, "tracce")):
        if f.startswith(gk):
            x = np.load(os.path.join(HERE, folder, "tracce", f)).astype(float); h = len(x) // 2
            pk.append(peak(x)); dr.append(abs(x[h:].mean() - x[:h].mean()) / max(x.std(), 1e-12))
    return max(pk), max(dr)


print("Esperimento 37: GA sulle due popolazioni, 32³, semi 0–1, ritmo v2 (Kaggle, JAX, 2 × T4)\n")
print("== Generazioni")
print(f"{'gen':>3} {'migliore':>8} {'mediana':>8} {'S2':>5} {'L':>5}")
for G in GENS:
    b = G["pop"][0]
    print(f"{G['gen']:3d} {b['fitness']:8.3f} {np.median([x['fitness'] for x in G['pop']]):8.3f} {np.mean(b['S']):5.2f} {np.mean(b['L']):5.2f}")

ALL = {}
for G in GENS:
    for x in G["pop"]:
        ALL[x["gk"]] = dict(x, gen=ALL.get(x["gk"], {}).get("gen", G["gen"]))
ranked = sorted(ALL.values(), key=lambda x: -x["fitness"])
print(f"\n== Le 12 reti migliori fra le {len(ALL)} valutate (fitness = media − dev. std dei 2 semi); picco = riga spettrale massima")
print(f"{'fitness':>7} {'seme 0':>6} {'seme 1':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'r v2':>5} {'r v1':>5} {'MC300':>6} {'C2':>5} {'picco':>5} gen  geni")
for x in ranked[:12] + [ALL[BASE5]]:
    p = x["parti"]; pk, _ = tracce("ga10v2", x["gk"])
    print(f"{x['fitness']:7.3f} {x['punteggio'][0]:6.3f} {x['punteggio'][1]:6.3f} {np.mean(x['S']):5.2f} {np.mean(x['L']):5.2f} "
          f"{np.mean([q['acc400'] for q in p]):5.2f} {np.mean([q['wm'] for q in p]):5.2f} {np.mean([q['ritmo'] for q in p]):5.2f} "
          f"{np.mean([q['ritmo_v1'] for q in p]):5.2f} {np.mean(x['mc300']):6.1f} {np.mean(x['c2']):5.0f} {pk:5.2f} {x['gen']:3d}  "
          f"{gtxt(x['genes'])} {NAMES.get(x['gk'], '')}")
e = np.array([r["eeg"] for r in RUNS])
print(f"\nEEG: massimo {e.max():.2f} su {len(RUNS)} run; ritmo v2 > 0,1 in "
      f"{sum(1 for r in RUNS if r['task'] == 'ritmo60' and r['rhythm_R_off_v2'] > 0.1)} run su {sum(1 for r in RUNS if r['task'] == 'ritmo60')}")

# grafico: andamento e piano S–L
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
g = [G["gen"] for G in GENS]
ax[0].plot(g, [G["pop"][0]["fitness"] for G in GENS], "o-", color="#1f6f8b", lw=2, label="migliore")
ax[0].plot(g, [np.median([x["fitness"] for x in G["pop"]]) for G in GENS], "s--", color="#888", lw=1.5, label="mediana")
ax[0].axhline(ALL[BASE5]["fitness"], color="#c0392b", lw=1, ls=":", label="baseline 5")
ax[0].set_xlabel("generazione"); ax[0].set_ylabel("fitness (media − dev. std, 2 semi)")
ax[0].set_title("GA a 32³, ritmo v2"); ax[0].legend(frameon=False, loc="lower right")
S = np.array([np.mean(x["S"]) for x in ALL.values()]); L = np.array([np.mean(x["L"]) for x in ALL.values()])
ok = (S > 0.3) & (L > 0.3)
OFF = {"vincitore": (-10, 22), "secondo": (10, -22), "terzo": (-60, 26), "quarto": (-70, 6), "baseline 5": (-75, -22)}
ax[1].scatter(S[ok], L[ok], s=18, color="#9db4c0", label="reti del GA")
for gk, n in NAMES.items():
    x = ALL[gk]
    ax[1].scatter(np.mean(x["S"]), np.mean(x["L"]), s=60, marker="D" if n == "baseline 5" else "o",
                  color="#c0392b" if n == "baseline 5" else "#1f6f8b", zorder=3)
    ax[1].annotate(n, (np.mean(x["S"]), np.mean(x["L"])), textcoords="offset points", xytext=OFF[n], fontsize=8,
                   arrowprops=dict(arrowstyle="-", color="#999", lw=0.6))
ax[1].axhline(2 / 3, color="#888", lw=0.8, ls=":")
ax[1].text(0.32, 2 / 3 + 0.005, "tetto di L con ritmo v2 = 0", fontsize=8, color="#666")
ax[1].set_xlabel("S v2 (memoria breve)"); ax[1].set_ylabel("L (memoria lunga, ritmo v2)")
ax[1].set_title("tutte le reti valutate (media dei 2 semi)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga10_sintesi.png"), dpi=130)

# conferma su semi nuovi
cp = os.path.join(HERE, "conferma10", "run.jsonl")
if os.path.exists(cp):
    import sys
    sys.path.insert(0, HERE)
    os.environ.setdefault("GA10_BACKEND", "numpy")
    import conferma10
    print("\n== Conferma su semi nuovi (2–5), 32³")
    conferma10.OUT = os.path.join(HERE, "conferma10")
    conferma10.tabella()
    rows = [json.loads(l) for l in open(cp)]
    for n, gk in conferma10.NETS.items():
        pk, dr = tracce("conferma10", conferma10.ga10.gkey(conferma10.genes()[n]))
        print(f"tracce {n:10s}: picco max {pk:.2f}, deriva max {dr:.2f}, frozen max "
              f"{max(r.get('frozen', 0) for r in rows if r['nome'] == n):.3f}, vivi min {min(r.get('alive', 1) for r in rows if r['nome'] == n):.3f}")
