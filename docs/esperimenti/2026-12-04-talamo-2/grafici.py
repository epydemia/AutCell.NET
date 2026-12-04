"""Statistiche e grafici dell'esperimento 17 "talamo 2" (legge talamo2/talamo2.jsonl e talamo2/tracce.npz).

Copia del talamo: r² della regressione lineare dell'attività (ultimi 5.000 cicli) su s_c(t − j),
j = 0…30, per tutti i canali c. Per i run ad anello aperto s si ricostruisce (stesso generatore
di talamo2.py); per l'anello chiuso è salvato (chiave "_th"). Copia del rumore (solo anello
chiuso): stessa regressione sul talamo che si avrebbe con il solo rumore proprio, cioè
n(t) = a·n(t−1) + √(1−a²)·σ·ξ(t): quanto dell'attività viene dall'esterno.
"""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "talamo2")
sys.path.insert(0, HERE)
from talamo2 import W_STEPS, TWIN, EEG_N, masks  # noqa: E402

rs = [json.loads(l) for l in open(os.path.join(D, "talamo2.jsonl"))]
TR = np.load(os.path.join(D, "tracce.npz"))
NCH = {"tutti": 1, "frac25": 1, "frac50": 1, "zone2": 2, "zone4": 4}


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def xi_of(r):
    return np.random.default_rng(r["seed"] + 3000).standard_normal((W_STEPS + TWIN, NCH[r["mode"]]))[:W_STEPS]


def ou_from(xi, tau, sigma):
    a = np.exp(-1.0 / tau); b = np.sqrt(1 - a * a); s = np.zeros_like(xi); s[0] = xi[0]
    for t in range(1, len(xi)): s[t] = a * s[t - 1] + b * sigma * xi[t]
    return s


def thal(r):
    if r["fb"]: return TR[f"{r['key']}_s{r['seed']}_th"].astype(float)
    return ou_from(xi_of(r), r["tau"], 1.0)


def r2_lags(x, S, lags=30):
    t0 = W_STEPS - EEG_N
    X = np.concatenate([np.stack([S[t0 - j:W_STEPS - j, c] for j in range(lags + 1)], 1) for c in range(S.shape[1])], 1)
    X = np.c_[X, np.ones(len(X))]
    c, *_ = np.linalg.lstsq(X, x, rcond=None)
    return float(1 - np.var(x - X @ c) / np.var(x))


for r in rs:
    r["perf"] = perf(r)
    x = TR[f"{r['key']}_s{r['seed']}"].astype(float); r["x"] = x
    r["copia"] = 0.0 if r["k"] == 0 else r2_lags(x, thal(r))
    r["copia_rumore"] = r2_lags(x, ou_from(xi_of(r), r["tau"], r["sigma"])) if r["fb"] else r["copia"]

NETS = [(4.0, 1.0), (8.0, 0.1), (6.0, 0.03)]
lab = lambda g, am: f"g {g:g} α 1" if am == 1 else f"g {g:g} α {am:g}–1"
M = lambda v, q: np.mean([r[q] for r in v])
E = lambda r: r["bianco"]["eeg"]
B = lambda r: r["bianco"]["beta"] or 0.0


def row(v):
    return (f"{M(v, 'perf'):.2f} ± {np.std([r['perf'] for r in v]):.2f} | {M(v, 'mc'):.1f} ± {np.std([r['mc'] for r in v]):.1f} | "
            f"{np.mean([E(r) for r in v]):.2f} ± {np.std([E(r) for r in v]):.2f} | {sum(E(r) >= 0.7 for r in v)}/{len(v)} | "
            f"{np.mean([B(r) for r in v]):+.2f} | {M(v, 'cv'):.3f} | {M(v, 'copia'):.2f}")


hdr = "| prestazione | MC | EEG v4 | EEG ≥ 0,7 | β | CV | copia del talamo |"
print("## a) robustezza (8 semi)\n| rete | k | τ " + hdr + "\n|---|---|---|---|---|---|---|---|---|---|")
for g, am in NETS:
    for k, tau in ((0, 20), (0.02, 20), (0.05, 20), (0.05, 1)):
        v = [r for r in rs if r["part"] == "a" and (r["gain"], r["alpha_min"]) == (g, am) and r["k"] == k and r["tau"] == tau]
        if v: print(f"| {lab(g, am)} | {k:g} | {'—' if k == 0 else tau} | " + row(v))
print("\n## b) talamo non uniforme (τ 20, 4 semi)\n| rete | modo | k " + hdr + "\n|---|---|---|---|---|---|---|---|---|---|")
for g, am in NETS:
    for k in (0.05, 0.1):
        for mode in ("tutti", "frac25", "frac50", "zone2", "zone4"):
            if mode == "tutti":
                v = [r for r in rs if r["part"] == "a" and (r["gain"], r["alpha_min"]) == (g, am) and r["k"] == k and r["tau"] == 20 and r["seed"] < 4]
            else:
                v = [r for r in rs if r["part"] == "b" and (r["gain"], r["alpha_min"]) == (g, am) and r["k"] == k and r["mode"] == mode]
            if v: print(f"| {lab(g, am)} | {mode}{' (da a, semi 0–3)' if mode == 'tutti' else ''} | {k:g} | " + row(v))
print("\n## c) anello chiuso (τ 20, k 0,05, 4 semi)\n| rete | fb | σ | prestazione | MC | EEG v4 | EEG ≥ 0,7 | β | CV | dev. std talamo | copia del talamo | copia del rumore |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for g, am in NETS:
    ref = [r for r in rs if r["part"] == "a" and (r["gain"], r["alpha_min"]) == (g, am) and r["k"] == 0.05 and r["tau"] == 20 and r["seed"] < 4]
    print(f"| {lab(g, am)} | 0 (anello aperto) | 1 | " + row(ref).rsplit(" | ", 1)[0]
          + f" | {M(ref, 'th_std'):.1f} | {M(ref, 'copia'):.2f} | {M(ref, 'copia_rumore'):.2f} |")
    for fb in (-2.0, -1.0, 1.0, 2.0):
        for sg in (1.0, 0.3):
            v = [r for r in rs if r["part"] == "c" and (r["gain"], r["alpha_min"]) == (g, am) and r["fb"] == fb and r["sigma"] == sg]
            print(f"| {lab(g, am)} | {fb:+g} | {sg:g} | " + row(v).rsplit(" | ", 1)[0] + f" | {M(v, 'th_std'):.1f} | {M(v, 'copia'):.2f} | {M(v, 'copia_rumore'):.2f} |")
print("\nmigliori min(EEG v4, prestazione):")
for r in sorted(rs, key=lambda r: -min(E(r), r["perf"]))[:12]:
    print(f"  {r['part']} {lab(r['gain'], r['alpha_min'])} k {r['k']:g} τ {r['tau']} {r['mode']} fb {r['fb']:g} σ {r['sigma']:g} s{r['seed']}: "
          f"EEG {E(r):.2f} β {B(r):+.2f} perf {r['perf']:.2f} MC {r['mc']:.1f} CV {r['cv']:.3f} copia {r['copia']:.2f} rumore {r['copia_rumore']:.2f}")

# --- grafico 1: EEG contro prestazione, per parte -------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(18, 5.5))
mk = {(4.0, 1.0): "o", (8.0, 0.1): "s", (6.0, 0.03): "^"}
for p, a, title in (("a", ax[0], "a) robustezza: tutti i neuroni"), ("b", ax[1], "b) talamo non uniforme"), ("c", ax[2], "c) anello chiuso")):
    v = [r for r in rs if r["part"] == p]
    if p == "a": cat = lambda r: f"k {r['k']:g} τ {r['tau']}"
    elif p == "b": cat = lambda r: r["mode"]
    else: cat = lambda r: f"fb {r['fb']:+g} σ {r['sigma']:g}"
    cats = sorted({cat(r) for r in v}); col = {c: plt.cm.tab10(i % 10) for i, c in enumerate(cats)}
    for r in v:
        a.scatter(E(r), r["perf"], marker=mk[(r["gain"], r["alpha_min"])], color=col[cat(r)], s=26, alpha=.75)
    for c in cats: a.scatter([], [], color=col[c], label=c)
    for n, m_ in mk.items(): a.scatter([], [], marker=m_, color="gray", label=lab(*n))
    a.set(xlabel="EEG v4 sotto carico", ylabel="prestazione composta", title=title, xlim=(-0.03, 1.03), ylim=(0, 1))
    a.legend(fontsize=6.5, ncol=2); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "talamo2_sintesi.png"), dpi=100)


# --- grafico 2: tracce e spettri --------------------------------------------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


best = lambda pred: max((r for r in rs if pred(r)), key=lambda r: min(E(r), r["perf"]))
picks = [("a) tutti i neuroni, migliore", best(lambda r: r["part"] == "a")),
         ("b) non uniforme, migliore", best(lambda r: r["part"] == "b")),
         ("c) anello inibitorio, migliore", best(lambda r: r["part"] == "c" and r["fb"] < 0)),
         ("c) anello eccitatorio, migliore", best(lambda r: r["part"] == "c" and r["fb"] > 0))]
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.7 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lb, r), (a0, a1) in zip(picks, axs):
    a0.plot(r["x"], lw=.4)
    a0.set_title(f"{lb}: {lab(r['gain'], r['alpha_min'])}, k {r['k']:g}, τ {r['tau']}, {r['mode']}, fb {r['fb']:g}, σ {r['sigma']:g}, seme {r['seed']} — "
                 f"prestazione {r['perf']:.2f}, MC {r['mc']:.1f}, CV {r['cv']:.3f}, EEG {E(r):.2f} (β {B(r):+.2f}), "
                 f"copia talamo {r['copia']:.2f}, copia rumore {r['copia_rumore']:.2f}", fontsize=7.5)
    f, Pw = welch(r["x"]); a1.loglog(f[1:], Pw[1:], lw=.8, label="attività")
    S = thal(r)[W_STEPS - EEG_N:W_STEPS]
    for c in range(S.shape[1]):
        f2, P2 = welch(S[:, c]); a1.loglog(f2[1:], P2[1:] * Pw[1:6].mean() / P2[1:6].mean(), lw=.6, alpha=.6,
                                           label="talamo (scalato)" if c == 0 else None)
    a1.legend(fontsize=6); a1.set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "talamo2_tracce.png"), dpi=95)
