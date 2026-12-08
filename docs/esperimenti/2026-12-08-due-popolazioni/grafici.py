"""Esperimento 31: tabelle e grafici. Uso: python grafici.py > risultati.txt
Le reti pure vengono dalle prove 29 (semi 0–1, ga9/run.jsonl) e 30 (semi 2–5, conferma9)."""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
GA = os.path.join(HERE, "../2026-12-07-ga-ritardi")
sys.path.insert(0, GA)
import ga9

GK = {"veloce pura (breve)": "feb3ad04b4", "lenta pura (lunga)": "52d21b97b9", "baseline 4 (α J2)": ga9.gkey(ga9.fix(ga9.REF[1]))}
VAR = ("mista 25", "mista 50", "mista 75", "moduli 50")
R = collections.defaultdict(dict)       # (rete, seme) -> {compito: run}
TR = {}                                 # (rete, seme, compito) -> file della traccia
inv = {v: k for k, v in GK.items()}
for r in map(json.loads, open(os.path.join(GA, "ga9/run.jsonl"))):
    if r["gk"] in inv:
        R[(inv[r["gk"]], r["seed"])][r["task"]] = r; TR[(inv[r["gk"]], r["seed"], r["task"])] = f"{GA}/ga9/tracce/{r['gk']}_s{r['seed']}_{r['task']}.npy"
for r in map(json.loads, open(os.path.join(GA, "conferma9/conferma9.jsonl"))):
    if r["gk"] in inv and r["lato"] == 16:
        R[(inv[r["gk"]], r["seed"])][r["task"]] = r; TR[(inv[r["gk"]], r["seed"], r["task"])] = f"{GA}/conferma9/tracce/{r['gk']}_16_s{r['seed']}_{r['task']}.npy"
CTRL = []
for r in map(json.loads, open(os.path.join(HERE, "popolazioni/popolazioni.jsonl"))):
    if r["nome"].startswith("controllo"):
        CTRL.append(r); continue
    R[(r["nome"], r["seed"])][r["task"]] = r
    TR[(r["nome"], r["seed"], r["task"])] = os.path.join(HERE, "popolazioni/tracce", f"{r['nome'].replace(' ', '')}_s{r['seed']}_{r['task']}.npy")


def peak(y):
    """Quota della potenza (senza la media) nella riga spettrale più forte (5 bin), sopra 0,005 cicli⁻¹."""
    P = np.abs(np.fft.rfft(y - y.mean())) ** 2; f = np.fft.rfftfreq(len(y))
    c = np.convolve(P, np.ones(5), "same"); c[f < 0.005] = 0
    k = int(np.argmax(c)); return float(c[k] / P[1:].sum()), float(f[k])


NETS = list(GK)[:2] + list(VAR) + list(GK)[2:]
summ = {}
print("Esperimento 31: due popolazioni nello stesso cubo (16³, semi 0–5)\n")
print(f"{'rete':22} {'semi':>4} {'(S+L)/2':>7} {'min':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} "
      f"{'MC300':>6} {'C2':>5} {'NARMA':>5} {'EEGmax':>6} {'picco':>5}   per seme")
for n in NETS:
    rows = [(s, R[(n, s)]) for s in range(6) if len(R.get((n, s), {})) == 4]
    if not rows: continue
    sc = [(s,) + ga9.seed_score(rr) for s, rr in rows]; summ[n] = sc
    m = lambda f: np.mean([f(rr) for _, rr in rows])
    pk = max(peak(np.load(TR[(n, s, t)]))[0] for s, _ in rows for t in ("base", "memoria"))
    print(f"{n:22} {len(rows):4d} {np.mean([x[1] for x in sc]):7.3f} {min(x[1] for x in sc):6.3f} "
          f"{np.mean([x[2] for x in sc]):5.2f} {np.mean([x[3] for x in sc]):5.2f} {np.mean([x[4]['acc400'] for x in sc]):5.2f} "
          f"{np.mean([x[4]['wm'] for x in sc]):5.2f} {np.mean([x[4]['ritmo'] for x in sc]):5.2f} {m(lambda r: r['base']['mc300']):6.1f} "
          f"{m(lambda r: r['base']['c2']):5.0f} {m(lambda r: r['base']['narma_nrmse']):5.2f} "
          f"{max(r[t]['eeg'] for _, r in rows for t in r):6.2f} {pk:5.2f}   " + " ".join(f"s{x[0]} {x[1]:.3f}" for x in sc))
print("\npicco = quota massima della potenza in una riga spettrale (tracce base e memoria, tutti i semi)")
print("\n== Per seme: S2 / L")
for n in summ:
    print(f"{n:22} " + "  ".join(f"s{x[0]} {x[2]:.2f}/{x[3]:.2f}" for x in summ[n]))
print("\n== Righe spettrali sopra 0,3 della potenza (rete, seme, compito: quota, periodo)")
for (n, s, t), f in sorted(TR.items()):
    if n in summ and t in ("base", "memoria", "accumulo", "ritmo60"):
        q, fr = peak(np.load(f))
        if q > 0.3: print(f"  {n} s{s} {t}: {q:.2f}, periodo {1 / fr:.1f} cicli")
cr = [r for v in R.values() for r in v.values() if r.get("frozen", 0) > 0.5 or r.get("alive", 1) < 0.5]
print(f"\nrun con più di metà dei neuroni letti fermi o morti: {len(cr)}")
if CTRL:
    c = CTRL[0]; o = R[("lenta pura (lunga)", 0)]["ritmo60"]
    print(f"controllo (lenta pura, seme 0, ritmo60, codice nuovo contro prova 29): R_off {c['rhythm_R_off']!r} contro {o['rhythm_R_off']!r}")

# ------------------------------------------------------------------ grafici
col = {n: c for n, c in zip(NETS, ("C0", "C3", "C4", "C2", "C1", "C5", "0.5"))}
fig, ax = plt.subplots(1, 2, figsize=(16, 5))
ks = list(summ)
for i, k in enumerate(ks):
    v = [x[1] for x in summ[k]]
    ax[0].bar(i, np.mean(v), color=col[k], alpha=.6); ax[0].plot([i] * len(v), v, "ko", ms=4)
ax[0].set_xticks(range(len(ks))); ax[0].set_xticklabels(ks, fontsize=8, rotation=15)
ax[0].set_ylim(0.5, 0.9); ax[0].set_ylabel("(S v2 + L)/2"); ax[0].set_title("punteggio della batteria, semi 0–5 (barre: media)", fontsize=10)
for k in ks:
    S = [x[2] for x in summ[k]]; L = [x[3] for x in summ[k]]
    ax[1].plot(S, L, "o", color=col[k], alpha=.35, ms=4)
    ax[1].plot(np.mean(S), np.mean(L), "o", color=col[k], ms=10, mec="k", label=k)
ax[1].set_xlabel("S v2 (memoria breve)"); ax[1].set_ylabel("L (memoria lunga)"); ax[1].legend(fontsize=8)
ax[1].set_title("memoria breve contro lunga (piccoli: semi; grandi: media)", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "popolazioni_sintesi.png"), dpi=110)

fig, ax = plt.subplots(len(ks), 2, figsize=(16, 1.6 * len(ks)), gridspec_kw=dict(width_ratios=[3, 1]))
for i, k in enumerate(ks):
    s = min(summ[k], key=lambda x: x[1])[0]
    for task, c in (("base", "C0"), ("memoria", "C1")):
        y = np.load(TR[(k, s, task)])
        ax[i, 0].plot(y[:1500], lw=.5, color=c, alpha=.85)
        f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
        ax[i, 1].loglog(f[1:], P[1:], lw=.5, color=c)
    ax[i, 0].text(0.01, 0.8, f"{k} seme {s} (il peggiore); blu base, arancio memoria", transform=ax[i, 0].transAxes, fontsize=7,
                  bbox=dict(fc="w", ec="none", alpha=.8))
fig.tight_layout(); fig.savefig(os.path.join(HERE, "popolazioni_tracce.png"), dpi=90)
