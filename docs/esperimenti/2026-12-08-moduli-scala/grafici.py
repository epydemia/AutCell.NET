"""Esperimento 32: tabelle e grafici. Uso: python grafici.py > risultati.txt
Le miste e i moduli 50 a 16³ vengono dalla prova 31; le reti pure dalle prove 29–30."""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
P31 = os.path.join(HERE, "../2026-12-08-due-popolazioni")
GA = os.path.join(HERE, "../2026-12-07-ga-ritardi")
sys.path.insert(0, GA)
import ga9

GK = {"veloce pura (breve)": "feb3ad04b4", "lenta pura (lunga)": "52d21b97b9", "baseline 4 (α J2)": ga9.gkey(ga9.fix(ga9.REF[1]))}
inv = {v: k for k, v in GK.items()}
R = collections.defaultdict(dict)       # (rete, lato, seme) -> {compito: run}
TR = {}
for r in map(json.loads, open(os.path.join(GA, "ga9/run.jsonl"))):
    if r["gk"] in inv:
        k = (inv[r["gk"]], 16, r["seed"]); R[k][r["task"]] = r; TR[k + (r["task"],)] = f"{GA}/ga9/tracce/{r['gk']}_s{r['seed']}_{r['task']}.npy"
for r in map(json.loads, open(os.path.join(GA, "conferma9/conferma9.jsonl"))):
    if r["gk"] in inv:
        k = (inv[r["gk"]], r["lato"], r["seed"]); R[k][r["task"]] = r
        TR[k + (r["task"],)] = f"{GA}/conferma9/tracce/{r['gk']}_{r['lato']}_s{r['seed']}_{r['task']}.npy"
for r in map(json.loads, open(os.path.join(P31, "popolazioni/popolazioni.jsonl"))):
    if r["nome"].startswith("controllo"): continue
    k = (r["nome"], 16, r["seed"]); R[k][r["task"]] = r
    TR[k + (r["task"],)] = os.path.join(P31, "popolazioni/tracce", f"{r['nome'].replace(' ', '')}_s{r['seed']}_{r['task']}.npy")
for r in map(json.loads, open(os.path.join(HERE, "scala/scala.jsonl"))):
    k = (r["nome"], r["lato"], r["seed"]); R[k][r["task"]] = r
    TR[k + (r["task"],)] = os.path.join(HERE, "scala/tracce", f"{r['nome'].replace(' ', '')}_{r['lato']}_s{r['seed']}_{r['task']}.npy")


def peak(y):
    P = np.abs(np.fft.rfft(y - y.mean())) ** 2; f = np.fft.rfftfreq(len(y))
    c = np.convolve(P, np.ones(5), "same"); c[f < 0.005] = 0
    k = int(np.argmax(c)); return float(c[k] / P[1:].sum()), float(f[k])


ORDER = ["veloce pura (breve)", "lenta pura (lunga)", "mista 25", "mista 50", "mista 75", "moduli 25", "moduli 50", "moduli 75", "baseline 4 (α J2)"]
summ = {}
print("Esperimento 32: moduli e scala (con le reti delle prove 29–31)\n")
print(f"{'rete':22} {'lato':>4} {'semi':>4} {'(S+L)/2':>7} {'min':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} "
      f"{'MC300':>6} {'C2':>5} {'NARMA':>5} {'EEGmax':>6} {'picco':>5}   per seme")
for lato in (16, 32):
    for n in ORDER:
        rows = [(s, R[(n, lato, s)]) for s in range(6) if len(R.get((n, lato, s), {})) == 4]
        if not rows: continue
        sc = [(s,) + ga9.seed_score(rr) for s, rr in rows]; summ[(n, lato)] = sc
        m = lambda f: np.mean([f(rr) for _, rr in rows])
        pk = max(peak(np.load(TR[(n, lato, s, t)]))[0] for s, _ in rows for t in ("base", "memoria"))
        print(f"{n:22} {lato:4d} {len(rows):4d} {np.mean([x[1] for x in sc]):7.3f} {min(x[1] for x in sc):6.3f} "
              f"{np.mean([x[2] for x in sc]):5.2f} {np.mean([x[3] for x in sc]):5.2f} {np.mean([x[4]['acc400'] for x in sc]):5.2f} "
              f"{np.mean([x[4]['wm'] for x in sc]):5.2f} {np.mean([x[4]['ritmo'] for x in sc]):5.2f} {m(lambda r: r['base']['mc300']):6.1f} "
              f"{m(lambda r: r['base']['c2']):5.0f} {m(lambda r: r['base']['narma_nrmse']):5.2f} "
              f"{max(r[t]['eeg'] for _, r in rows for t in r):6.2f} {pk:5.2f}   " + " ".join(f"s{x[0]} {x[1]:.3f}" for x in sc))
    print()
print("picco = quota massima della potenza in una riga spettrale (tracce base e memoria)")
print("\n== Per seme: S2 / L")
for k in summ:
    print(f"{k[0]:22} {k[1]}³ " + "  ".join(f"s{x[0]} {x[2]:.2f}/{x[3]:.2f}" for x in summ[k]))
print("\n== Righe spettrali sopra 0,3 della potenza nei run nuovi (rete, lato, seme, compito: quota, periodo)")
for (n, l, s, t), f in sorted(TR.items()):
    if f.startswith(os.path.join(HERE, "scala")):
        q, fr = peak(np.load(f))
        if q > 0.3: print(f"  {n} {l}³ s{s} {t}: {q:.2f}, periodo {1 / fr:.1f} cicli")
new = [r for k, v in R.items() for r in v.values() if "spec" in r and r.get("lato", 16) and (r.get("frozen", 0) > 0.5 or r.get("alive", 1) < 0.5)]
print(f"\nrun con più di metà dei neuroni letti fermi o morti: {len(new)}")
drift = []
for (n, l, s, t), f in TR.items():
    y = np.load(f); h = len(y) // 2
    if abs(y[:h].mean() - y[h:].mean()) > 0.5 * max(y.std(), 1e-9): drift.append((n, l, s, t))
print(f"tracce con deriva (medie delle due metà distanti più di 0,5 dev. std): {drift}")

# ------------------------------------------------------------------ grafici
fig, ax = plt.subplots(1, 3, figsize=(19, 5), gridspec_kw=dict(width_ratios=[1.2, 1, 0.8]))
fr = {"mista": ([25, 50, 75], "C2", "neuroni veloci sparsi"), "moduli": ([25, 50, 75], "C5", "moduli (lastre)")}
for kind, (xs, c, lab) in fr.items():
    ks = [(f"{kind} {x}", 16) for x in xs]
    if not all(k in summ for k in ks): continue
    for j, (what, i) in enumerate((("(S v2 + L)/2", 1), ("S v2", 2), ("L", 3))):
        y = [np.mean([x[i] for x in summ[k]]) for k in ks]
        ax[0 if j == 0 else 1].plot(xs, y, "o-" if j < 2 else "s--", color=c, label=f"{lab}: {what}")
for n, c in (("veloce pura (breve)", "C0"), ("lenta pura (lunga)", "C3")):
    v = np.mean([x[1] for x in summ[(n, 16)]]); ax[0].axhline(v, color=c, ls=":", lw=1); ax[0].text(26, v + 0.002, n, fontsize=7, color=c)
ax[0].set_xlabel("% di neuroni veloci"); ax[0].set_ylabel("punteggio"); ax[0].legend(fontsize=7); ax[0].set_title("16³, semi 0–5: punteggio della batteria", fontsize=10)
ax[1].set_xlabel("% di neuroni veloci"); ax[1].legend(fontsize=7); ax[1].set_title("16³: memoria breve (cerchi) e lunga (quadrati)", fontsize=10)
ks = [k for k in summ if k[1] == 32]
for i, k in enumerate(ks):
    v = [x[1] for x in summ[k]]
    ax[2].bar(i, np.mean(v), color=f"C{i}", alpha=.6); ax[2].plot([i] * len(v), v, "ko", ms=4)
ax[2].set_xticks(range(len(ks))); ax[2].set_xticklabels([k[0] for k in ks], fontsize=7, rotation=15)
ax[2].set_ylim(0.6, 0.95); ax[2].set_title("32³, semi 0–1", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "scala_sintesi.png"), dpi=110)

ks = [k for k in summ if k[0] in ("moduli 25", "moduli 75") or k[1] == 32]
fig, ax = plt.subplots(len(ks), 2, figsize=(16, 1.6 * len(ks)), gridspec_kw=dict(width_ratios=[3, 1]))
for i, k in enumerate(ks):
    s = min(summ[k], key=lambda x: x[1])[0]
    for task, c in (("base", "C0"), ("memoria", "C1")):
        y = np.load(TR[(k[0], k[1], s, task)])
        ax[i, 0].plot(y[:1500], lw=.5, color=c, alpha=.85)
        f = np.fft.rfftfreq(len(y)); Pw = np.abs(np.fft.rfft(y - y.mean())) ** 2
        ax[i, 1].loglog(f[1:], Pw[1:], lw=.5, color=c)
    ax[i, 0].text(0.01, 0.8, f"{k[0]} {k[1]}³ seme {s} (il peggiore); blu base, arancio memoria", transform=ax[i, 0].transAxes,
                  fontsize=7, bbox=dict(fc="w", ec="none", alpha=.8))
fig.tight_layout(); fig.savefig(os.path.join(HERE, "scala_tracce.png"), dpi=90)
