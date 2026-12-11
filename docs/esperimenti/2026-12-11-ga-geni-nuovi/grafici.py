"""Esperimento 49 (GA sui geni nuovi) e conferma: tabelle, tracce, grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt      (legge ga11/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("GA10_BACKEND", "numpy")
import ga11

OUT = os.path.join(HERE, "ga11")
GENS = [json.loads(l) for l in open(os.path.join(OUT, "generazioni.jsonl"))]
RUNS = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
CONF = [json.loads(l) for l in open(os.path.join(OUT, "conferma", "run.jsonl"))]
B6 = "399a5b7cf3"


def acceso(G):
    """Geni che cambiano davvero la rete (gli altri sono inerti: α NMDA con ρ 0, U con STP spenta...)."""
    return dict(k=abs(G["k"] - 1) > 0.02, NMDA=G["nmda"] > 0, norm=G["norm"] >= 0.5, lontane=G["lont"] >= 0.5,
                STP=G["stp"] >= 0.5)


def peak(x):
    y = np.asarray(x, float) - np.mean(x)
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30))


print("Esperimento 49: GA sui geni nuovi, 32³, semi 0–1 (Kaggle, JAX, 2 × T4)")
print(f"Versione: {RUNS[0]['versione']}\nHardware: {RUNS[0]['hardware']}\n")
print("== Generazioni (popolazione 14, élite 4)")
print(f"{'gen':>3} {'migliore':>8} {'mediana':>8}  geni accesi nella popolazione (quante reti su 14)   migliore")
for G in GENS:
    b = G["pop"][0]
    cnt = {k: sum(acceso(x["genes"])[k] for x in G["pop"]) for k in acceso(b["genes"])}
    print(f"{G['gen']:3d} {b['fitness']:8.3f} {np.median([x['fitness'] for x in G['pop']]):8.3f}  "
          + " ".join(f"{k} {v:2d}" for k, v in cnt.items()) + f"   {b['descr']}")

ALL = {}
for G in GENS:
    for x in G["pop"]:
        ALL.setdefault(x["gk"], dict(x, gen=G["gen"]))
print(f"\n== Riferimenti della generazione 0 e famiglie ({len(ALL)} genomi distinti valutati)")
fam = {}
for x in ALL.values():
    fam.setdefault(x["descr"], []).append(x)
print(f"{'fitness':>7} {'n':>3} {'S2':>5} {'L':>5} {'MC300':>6} {'acc':>5} {'wm':>5}  famiglia (geni accesi)")
for d, xs in sorted(fam.items(), key=lambda kv: -max(x["fitness"] for x in kv[1]))[:20]:
    x = max(xs, key=lambda x: x["fitness"]); p = x["parti"]
    print(f"{x['fitness']:7.3f} {len(xs):3d} {np.mean(x['S']):5.2f} {np.mean(x['L']):5.2f} {np.mean(x['mc300']):6.1f} "
          f"{np.mean([q['acc400'] for q in p]):5.2f} {np.mean([q['wm'] for q in p]):5.2f}  {d}")
print("\nPer gene, la migliore rete con il gene acceso e con il gene spento:")
for k in ("k", "NMDA", "norm", "lontane", "STP"):
    on = [x["fitness"] for x in ALL.values() if acceso(x["genes"])[k]]
    off = [x["fitness"] for x in ALL.values() if not acceso(x["genes"])[k]]
    print(f"  {k:8s} acceso: {len(on):3d} reti, migliore {max(on) if on else float('nan'):.3f}, mediana {np.median(on) if on else float('nan'):.3f}"
          f" | spento: {len(off):3d} reti, migliore {max(off):.3f}")
stp = sorted([x for x in ALL.values() if acceso(x["genes"])["STP"]], key=lambda x: -x["fitness"])
for x in stp:
    print(f"  STP: {x['fitness']:.3f} S2 {np.mean(x['S']):.2f} L {np.mean(x['L']):.2f}  {x['descr']}")

print("\n== Conferma sui semi 2–5 (100 run)")
ga11.tabella_conferma(OUT)
by = {}
for r in CONF:
    by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
nomi = sorted({r["nome"] for r in CONF}, key=lambda n: (n == "baseline 6", n))
gk = {r["nome"]: r["gk"] for r in CONF}
print("\nI genomi della conferma (le prime 4 differiscono solo in geni inerti):")
for n in nomi:
    g = next(r["genes"] for r in CONF if r["nome"] == n)
    print(f"  {n:10s} {gk[n]}  " + ", ".join(f"{k} {v:.3g}" for k, v in g.items()))
print("\nPer seme, (S v2 + L)/2 (S v2, L, MC300):")
for n in (nomi[0], "baseline 6"):
    print(f"  {n:10s}", "  ".join(f"s{s} {ga11.score(by[(n, s)])[0]:.3f} ({ga11.score(by[(n, s)])[1]:.2f}, "
                                   f"{ga11.score(by[(n, s)])[2]:.2f}, {by[(n, s)]['base']['mc300']:.1f})" for s in ga11.SEEDS_CONF))
print("\nRiposo (15.000 cicli senza ingresso):")
for n in (nomi[0], "baseline 6"):
    for s in ga11.SEEDS_CONF:
        r = by[(n, s)]["riposo"]
        print(f"  {n:10s} s{s}: m {r['m']:.3f}, attività {r['act']:.3f}, cv {r['cv']:.1e}, congelati {r['frozen']:.3f}, "
              f"{r.get('bianco', {}).get('motivo', '')}")

print("\n== Tracce (attività media del cubo) delle reti salvate: riga spettrale massima, deriva, vivi")
for n in nomi:
    fs = [f for f in os.listdir(os.path.join(OUT, "conferma", "tracce")) if f.startswith(gk[n])]
    pk, dr = [], []
    for f in fs:
        x = np.load(os.path.join(OUT, "conferma", "tracce", f)).astype(float); h = len(x) // 2
        pk.append(peak(x)); dr.append(abs(x[h:].mean() - x[:h].mean()) / max(x.std(), 1e-12))
    rr = [r for r in CONF if r["nome"] == n]
    print(f"  {n:10s}: {len(fs)} tracce, picco max {max(pk):.2f}, deriva max {max(dr):.2f}, "
          f"vivi min {min(r.get('alive', 1) for r in rr):.3f}, congelati max {max(r.get('frozen', 0) for r in rr):.3f}")
e = np.array([r["eeg"] for r in RUNS])
print(f"\nEEG: massimo {e.max():.2f} su {len(RUNS)} run del GA; ritmo v2 > 0,1 in "
      f"{sum(1 for r in RUNS if r['task'] == 'ritmo60' and r.get('rhythm_R_off_v2', 0) > 0.1)} run su "
      f"{sum(1 for r in RUNS if r['task'] == 'ritmo60')}")

# grafico
fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
g = [G["gen"] for G in GENS]
a = ax[0, 0]
a.plot(g, [G["pop"][0]["fitness"] for G in GENS], "o-", color="#1f6f8b", lw=2, label="migliore")
a.plot(g, [np.median([x["fitness"] for x in G["pop"]]) for G in GENS], "s--", color="#888", lw=1.5, label="mediana")
a.axhline(ALL[B6]["fitness"], color="#c0392b", lw=1, ls=":", label="baseline 6")
a.set_ylim(0.55, 0.79); a.set_xlabel("generazione"); a.set_ylabel("fitness (media − dev. std, 2 semi)")
a.set_title("GA a 32³ sui geni nuovi"); a.legend(frameon=False, loc="lower right")
a = ax[0, 1]
for k, col in zip(("k", "NMDA", "norm", "lontane", "STP"), ("#1f6f8b", "#e67e22", "#27ae60", "#8e44ad", "#c0392b")):
    a.plot(g, [sum(acceso(x["genes"])[k] for x in G["pop"]) for G in GENS], "o-", lw=1.5, ms=4, color=col, label=k)
a.set_xlabel("generazione"); a.set_ylabel("reti con il gene acceso (su 14)"); a.set_title("che cosa tiene il GA")
a.legend(frameon=False, fontsize=8)
a = ax[1, 0]
xs = np.array(ga11.SEEDS_CONF)
for n, col, mk in ((nomi[0], "#1f6f8b", "o"), ("baseline 6", "#c0392b", "D")):
    a.plot(xs, [ga11.score(by[(n, s)])[0] for s in xs], mk + "-", color=col, lw=1.5,
           label="vincitore (k 1,03, normalizzazione)" if n != "baseline 6" else "baseline 6")
a.set_xticks(xs); a.set_xlabel("seme (mai visto dal GA)"); a.set_ylabel("(S v2 + L)/2")
a.set_title("conferma sui semi 2–5"); a.legend(frameon=False, fontsize=8)
a = ax[1, 1]
S = np.array([np.mean(x["S"]) for x in ALL.values()]); L = np.array([np.mean(x["L"]) for x in ALL.values()])
st = np.array([acceso(x["genes"])["STP"] for x in ALL.values()])
ok = (S > 0.3) & (L > 0.3)
a.scatter(S[ok & ~st], L[ok & ~st], s=16, color="#9db4c0", label="reti del GA")
a.scatter(S[ok & st], L[ok & st], s=22, color="#c0392b", marker="x", label="con STP")
for gk_, n, col, off in ((B6, "baseline 6", "#c0392b", (-25, -18)), (gk[nomi[0]], "vincitore", "#1f6f8b", (-70, 6))):
    x = ALL[gk_]; a.scatter(np.mean(x["S"]), np.mean(x["L"]), s=60, color=col, zorder=3)
    a.annotate(n, (np.mean(x["S"]), np.mean(x["L"])), textcoords="offset points", xytext=off, fontsize=8)
a.set_xlabel("S v2 (memoria breve)"); a.set_ylabel("L (memoria lunga)"); a.set_title("tutte le reti valutate (semi 0–1)")
a.legend(frameon=False, fontsize=8, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ga11_sintesi.png"), dpi=120)
