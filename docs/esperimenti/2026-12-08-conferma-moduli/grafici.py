"""Esperimento 33: tabelle e grafici. Uso: python grafici.py > risultati.txt
A 32³ i semi 0–1 vengono dalle prove 30 (reti pure, baseline 4) e 32 (moduli 50, mista 25)."""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
P32 = os.path.join(HERE, "../2026-12-08-moduli-scala")
GA = os.path.join(HERE, "../2026-12-07-ga-ritardi")
sys.path.insert(0, GA)
import ga9

GK = {"lenta pura (lunga)": "52d21b97b9", "baseline 4 (α J2)": ga9.gkey(ga9.fix(ga9.REF[1]))}
inv = {v: k for k, v in GK.items()}
R = collections.defaultdict(dict)       # (rete, seme) -> {compito: run}, tutti a 32³
TR, NEW = {}, set()
for r in map(json.loads, open(os.path.join(GA, "conferma9/conferma9.jsonl"))):
    if r["gk"] in inv and r["lato"] == 32:
        k = (inv[r["gk"]], r["seed"]); R[k][r["task"]] = r
        TR[k + (r["task"],)] = f"{GA}/conferma9/tracce/{r['gk']}_32_s{r['seed']}_{r['task']}.npy"
for r in map(json.loads, open(os.path.join(P32, "scala/scala.jsonl"))):
    if r["lato"] == 32:
        k = (r["nome"], r["seed"]); R[k][r["task"]] = r
        TR[k + (r["task"],)] = os.path.join(P32, "scala/tracce", f"{r['nome'].replace(' ', '')}_32_s{r['seed']}_{r['task']}.npy")
for r in map(json.loads, open(os.path.join(HERE, "conferma/conferma.jsonl"))):
    k = (r["nome"], r["seed"]); R[k][r["task"]] = r; NEW.add(k)
    TR[k + (r["task"],)] = os.path.join(HERE, "conferma/tracce", f"{r['nome'].split(' (')[0].replace(' ', '')}_32_s{r['seed']}_{r['task']}.npy")


def peak(y):
    P = np.abs(np.fft.rfft(y - y.mean())) ** 2; f = np.fft.rfftfreq(len(y))
    c = np.convolve(P, np.ones(5), "same"); c[f < 0.005] = 0
    k = int(np.argmax(c)); return float(c[k] / P[1:].sum()), float(f[k])


ORDER = ["moduli 50", "moduli 25", "mista 25", "lenta pura (lunga)", "baseline 4 (α J2)"]
SC = {}
for n in ORDER:
    for s in range(6):
        if len(R.get((n, s), {})) == 4: SC[(n, s)] = ga9.seed_score(R[(n, s)])


def row(n, seeds, label):
    sc = [(s,) + SC[(n, s)] for s in seeds if (n, s) in SC]
    if not sc: return
    rr = [R[(n, s)] for s, *_ in sc]
    m = lambda f: np.mean([f(r) for r in rr])
    pk = max(peak(np.load(TR[(n, s, t)]))[0] for s, *_ in sc for t in ("base", "memoria"))
    print(f"{n:20} {label:>6} {len(sc):4d} {np.mean([x[1] for x in sc]):7.3f} {min(x[1] for x in sc):6.3f} "
          f"{np.mean([x[2] for x in sc]):5.2f} {np.mean([x[3] for x in sc]):5.2f} {np.mean([x[4]['acc400'] for x in sc]):5.2f} "
          f"{np.mean([x[4]['wm'] for x in sc]):5.2f} {np.mean([x[4]['ritmo'] for x in sc]):5.2f} {m(lambda r: r['base']['mc300']):6.1f} "
          f"{m(lambda r: r['base']['c2']):5.0f} {m(lambda r: r['base']['narma_nrmse']):5.2f} "
          f"{max(r[t]['eeg'] for r in rr for t in r):6.2f} {pk:5.2f}   " + " ".join(f"s{x[0]} {x[1]:.3f}" for x in sc))


print("Esperimento 33: conferma dei moduli a 32³ sui semi nuovi 2–3 (con i semi 0–1 delle prove 30 e 32)\n")
hdr = (f"{'rete':20} {'semi':>6} {'n':>4} {'(S+L)/2':>7} {'min':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} "
       f"{'MC300':>6} {'C2':>5} {'NARMA':>5} {'EEGmax':>6} {'picco':>5}   per seme")
print("== Solo i semi nuovi (2–3)"); print(hdr)
for n in ORDER: row(n, (2, 3), "2–3")
print("\n== Tutti i semi a 32³"); print(hdr)
for n in ORDER: row(n, range(6), "tutti")
print("\npicco = quota massima della potenza in una riga spettrale (tracce base e memoria)")

print("\n== Per seme: (S+L)/2 [S2/L]")
for n in ORDER:
    print(f"{n:20} " + "  ".join(f"s{s} {SC[(n, s)][0]:.3f} [{SC[(n, s)][1]:.2f}/{SC[(n, s)][2]:.2f}]" for s in range(6) if (n, s) in SC))
print("\n== Moduli contro la rete lunga pura, stesso seme")
for n in ("moduli 50", "moduli 25"):
    d = [SC[(n, s)][0] - SC[("lenta pura (lunga)", s)][0] for s in range(6) if (n, s) in SC and ("lenta pura (lunga)", s) in SC]
    print(f"{n:20} differenze {' '.join(f'{x:+.3f}' for x in d)}  (media {np.mean(d):+.3f}, minima {min(d):+.3f})")

print("\n== Righe spettrali sopra 0,3 della potenza nei run nuovi (rete, seme, compito: quota, periodo)")
for (n, s, t), f in sorted(TR.items()):
    if (n, s) in NEW:
        q, fr = peak(np.load(f))
        if q > 0.3: print(f"  {n} s{s} {t}: {q:.2f}, periodo {1 / fr:.1f} cicli")
bad = [(n, s, t) for (n, s) in NEW for t, r in R[(n, s)].items() if r.get("frozen", 0) > 0.5 or r.get("alive", 1) < 0.5]
print(f"\nrun nuovi con più di metà dei neuroni letti fermi o morti: {bad}")
print("frazione massima di neuroni letti fermi nei run nuovi: "
      f"{max(r.get('frozen', 0) for k in NEW for r in R[k].values()):.3f}; vivi minimo: {min(r.get('alive', 1) for k in NEW for r in R[k].values()):.3f}")
drift = []
for (n, s, t), f in TR.items():
    if (n, s) not in NEW: continue
    y = np.load(f); h = len(y) // 2
    if abs(y[:h].mean() - y[h:].mean()) > 0.5 * max(y.std(), 1e-9): drift.append((n, s, t))
print(f"tracce nuove con deriva (medie delle due metà distanti più di 0,5 dev. std): {drift}")

# ------------------------------------------------------------------ grafici
fig, ax = plt.subplots(1, 2, figsize=(15, 5), gridspec_kw=dict(width_ratios=[1.3, 1]))
for i, n in enumerate(ORDER):
    v = [(s, SC[(n, s)][0]) for s in range(6) if (n, s) in SC]
    if not v: continue
    ax[0].bar(i, np.mean([x[1] for x in v]), color=f"C{i}", alpha=.55)
    for s, y in v:
        ax[0].plot(i, y, "o" if s < 2 else "D", color="k", ms=5, mfc="w" if s < 2 else "k")
        ax[0].annotate(f"s{s}", (i, y), xytext=(6, -3), textcoords="offset points", fontsize=7)
ax[0].set_xticks(range(len(ORDER))); ax[0].set_xticklabels(ORDER, fontsize=8, rotation=10)
ax[0].set_ylim(0.7, 0.93); ax[0].set_ylabel("(S v2 + L)/2")
ax[0].set_title("32³: barra = media; cerchi vuoti semi 0–1 (prove 30, 32), rombi pieni semi nuovi 2–3", fontsize=9)
for i, n in enumerate(ORDER):
    v = [SC[(n, s)] for s in range(6) if (n, s) in SC]
    if v: ax[1].scatter([x[1] for x in v], [x[2] for x in v], color=f"C{i}", label=n, s=40)
ax[1].set_xlabel("memoria breve S v2"); ax[1].set_ylabel("memoria lunga L"); ax[1].legend(fontsize=8)
ax[1].set_title("32³: le due memorie, un punto per seme", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "conferma_sintesi.png"), dpi=110)

ks = sorted(NEW, key=lambda k: (ORDER.index(k[0]), k[1]))
fig, ax = plt.subplots(len(ks), 2, figsize=(16, 1.6 * len(ks)), gridspec_kw=dict(width_ratios=[3, 1]))
for i, (n, s) in enumerate(ks):
    for task, c in (("base", "C0"), ("memoria", "C1")):
        y = np.load(TR[(n, s, task)])
        ax[i, 0].plot(y[:1500], lw=.5, color=c, alpha=.85)
        f = np.fft.rfftfreq(len(y)); Pw = np.abs(np.fft.rfft(y - y.mean())) ** 2
        ax[i, 1].loglog(f[1:], Pw[1:], lw=.5, color=c)
    ax[i, 0].text(0.01, 0.8, f"{n} 32³ seme {s}; blu base, arancio memoria", transform=ax[i, 0].transAxes,
                  fontsize=7, bbox=dict(fc="w", ec="none", alpha=.8))
fig.tight_layout(); fig.savefig(os.path.join(HERE, "conferma_tracce.png"), dpi=90)
