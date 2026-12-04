"""Statistiche e grafici dell'esperimento 16 "talamo" (legge talamo/talamo.jsonl e talamo/tracce.npz).

Oltre alle misure salvate calcola **quanto dell'attività media è copia del talamo**: r² di
una regressione lineare dell'attività (ultimi 5.000 cicli) sui valori di s(t − j),
j = 0…30. s è deterministico (stesso generatore di talamo.py), quindi si ricostruisce.
"""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, "talamo")
sys.path.insert(0, HERE)
from talamo import ou, W_STEPS, TWIN, EEG_N  # noqa: E402

rs = [json.loads(l) for l in open(os.path.join(T, "talamo.jsonl"))]
TR = np.load(os.path.join(T, "tracce.npz"))
REF = rs[0]["forma_ingresso_talamo"]


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def copia(r, lags=30):
    """r² dell'attività spiegata linearmente da s(t), …, s(t − lags)."""
    if r["k"] == 0: return 0.0
    s = ou(W_STEPS + TWIN, r["tau"], np.random.default_rng(r["seed"] + 3000))[:W_STEPS]
    x = TR[f"{r['key']}_s{r['seed']}"].astype(float)
    t0 = W_STEPS - EEG_N
    X = np.stack([s[t0 - j:W_STEPS - j] for j in range(lags + 1)], 1); X = np.c_[X, np.ones(len(X))]
    c, *_ = np.linalg.lstsq(X, x, rcond=None)
    return float(1 - np.var(x - X @ c) / np.var(x))


for r in rs:
    r["perf"] = perf(r); r["copia"] = copia(r)
NETS = list(dict.fromkeys((r["gain"], r["inh"], r["alpha_min"], r["alpha_max"]) for r in
                          sorted(rs, key=lambda r: (r["alpha_min"] < r["alpha_max"], r["gain"]))))
lab = lambda n: f"g {n[0]:g} inh {n[1]:g} α {n[2]:g}–{n[3]:g}" if n[2] < n[3] else f"g {n[0]:g} inh {n[1]:g} α {n[3]:g}"
print("EEG v4 dell'ingresso talamico da solo:", {t: round(v["eeg"], 2) for t, v in REF.items()})
print("| rete | τ | k | prestazione | MC | CV | EEG v4 | β | copia del talamo (r²) |")
print("|---|---|---|---|---|---|---|---|---|")
for n in NETS:
    for tau in (1, 20, 100):
        for k in (0, 0.02, 0.05, 0.1, 0.2, 0.5):
            w = [r for r in rs if (r["gain"], r["inh"], r["alpha_min"], r["alpha_max"]) == n and r["k"] == k and (k == 0 or r["tau"] == tau)]
            if not w or (k == 0 and tau != 1): continue
            print(f"| {lab(n)} | {'—' if k == 0 else tau} | {k:g} | {np.mean([r['perf'] for r in w]):.2f} | {np.mean([r['mc'] for r in w]):.1f} | "
                  f"{np.mean([r['cv'] for r in w]):.3f} | {np.mean([r['bianco']['eeg'] for r in w]):.2f} | "
                  f"{np.mean([r['bianco']['beta'] or 0 for r in w]):+.1f} | {np.mean([r['copia'] for r in w]):.2f} |")
print("migliori min(EEG v4, prestazione):")
for r in sorted(rs, key=lambda r: -min(r["bianco"]["eeg"], r["perf"]))[:8]:
    print(f"  {lab((r['gain'], r['inh'], r['alpha_min'], r['alpha_max']))} k {r['k']:g} τ {r['tau']} s{r['seed']}: EEG {r['bianco']['eeg']:.2f} "
          f"β {r['bianco']['beta']:+.2f} perf {r['perf']:.2f} MC {r['mc']:.1f} CV {r['cv']:.3f} copia {r['copia']:.2f} λc {r['lyap_carico']:+.3f}")
for tau in (1, 20, 100):
    w = [r for r in rs if r["tau"] == tau and r["k"] > 0]
    print(f"τ {tau}: copia del talamo mediana {np.median([r['copia'] for r in w]):.2f}")

# --- grafico 1: prestazione contro ampiezza, EEG contro k ------------------------------------------
fig, axs = plt.subplots(2, 3, figsize=(18, 9))
cols = {n: plt.cm.tab10(i) for i, n in enumerate(NETS)}
for j, tau in enumerate((1, 20, 100)):
    for n in NETS:
        ks = (0, 0.02, 0.05, 0.1, 0.2, 0.5)
        pts = [[r for r in rs if (r["gain"], r["inh"], r["alpha_min"], r["alpha_max"]) == n and r["k"] == k and (k == 0 or r["tau"] == tau)] for k in ks]
        cv = [np.mean([r["cv"] for r in p]) for p in pts]; pf = [np.mean([r["perf"] for r in p]) for p in pts]
        ee = [np.mean([r["bianco"]["eeg"] for r in p]) for p in pts]
        ls = "-" if n[2] < n[3] else "--"
        axs[0, j].plot(cv, pf, "o" + ls, color=cols[n], label=lab(n), ms=4)
        axs[1, j].plot([max(k, 0.005) for k in ks], ee, "o" + ls, color=cols[n], label=lab(n), ms=4)
    axs[0, j].set(xscale="log", xlabel="CV dell'attività media (ampiezza delle fluttuazioni)", ylabel="prestazione",
                  title=f"τ talamo = {tau}: prestazione contro ampiezza (k da 0 a 0,5)")
    axs[1, j].axhline(REF[str(tau)]["eeg"] if str(tau) in REF else 0, color="k", ls=":", lw=1)
    axs[1, j].set(xscale="log", xlabel="k (ampiezza del talamo / guadagno; 0 a sinistra)", ylabel="EEG v4 sotto carico",
                  ylim=(-0.03, 1.03), title=f"τ = {tau}: EEG (puntinato: l'ingresso talamico da solo)")
    for a in axs[:, j]: a.grid(alpha=.3)
axs[0, 0].legend(fontsize=7)
fig.suptitle("Linea continua: α eterogeneo; tratteggiata: α omogeneo. Media sui 2 semi")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "talamo_sintesi.png"), dpi=100)


# --- grafico 2: tracce ---------------------------------------------------------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


def pick(g, h, amin, amax, k, tau, s):
    return next(r for r in rs if (r["gain"], r["inh"], r["alpha_min"], r["alpha_max"], r["k"], r["seed"]) == (g, h, amin, amax, k, s)
                and (k == 0 or r["tau"] == tau))


best = max(rs, key=lambda r: min(r["bianco"]["eeg"], r["perf"]))
picks = [("miglior compromesso", best),
         ("stessa rete senza talamo", pick(best["gain"], best["inh"], best["alpha_min"], best["alpha_max"], 0.0, 1, best["seed"])),
         ("stessa rete, talamo quasi bianco (τ 1)", pick(best["gain"], best["inh"], best["alpha_min"], best["alpha_max"], best["k"], 1, best["seed"])),
         ("α eterogeneo, talamo quasi bianco", max((r for r in rs if r["tau"] == 1 and r["alpha_min"] < r["alpha_max"]), key=lambda r: min(r["bianco"]["eeg"], r["perf"])))]
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.7 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lb, r), (a0, a1) in zip(picks, axs):
    x = TR[f"{r['key']}_s{r['seed']}"].astype(float)
    a0.plot(x, lw=.4)
    a0.set_title(f"{lb}: {lab((r['gain'], r['inh'], r['alpha_min'], r['alpha_max']))}, k {r['k']:g}, τ {r['tau'] if r['k'] else '—'}, seme {r['seed']} — "
                 f"prestazione {r['perf']:.2f}, MC {r['mc']:.1f}, CV {r['cv']:.3f}, EEG {r['bianco']['eeg']:.2f} (β {r['bianco']['beta'] or 0:+.2f}), "
                 f"copia del talamo {r['copia']:.2f}", fontsize=8)
    f, Pw = welch(x); a1.loglog(f[1:], Pw[1:], lw=.8, label="attività")
    if r["k"]:
        s = ou(W_STEPS + TWIN, r["tau"], np.random.default_rng(r["seed"] + 3000))[W_STEPS - EEG_N:W_STEPS]
        f2, P2 = welch(s); a1.loglog(f2[1:], P2[1:] * Pw[1:6].mean() / P2[1:6].mean(), lw=.7, alpha=.7, label="talamo (scalato)")
    a1.legend(fontsize=6); a1.set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "talamo_tracce.png"), dpi=95)
