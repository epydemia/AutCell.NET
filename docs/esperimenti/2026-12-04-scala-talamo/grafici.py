"""Statistiche e grafici dell'esperimento 19 "scala" (legge scala/scala.jsonl e scala/tracce.npz).

Confronto con 16³: prova 18 (ga7/run.jsonl, talamo sul 50%, 10.000 cicli) e prova 17
(talamo2, parte a: rete di riferimento senza talamo e con talamo su tutti, 10.000 cicli).
Copia del talamo: r² della regressione dell'attività (ultimi 5.000 cicli) su s(t − j),
j = 0…30, come nella prova 17. Qui s è salvato ("_th"); per i run a 16³ si ricostruisce dal seme.
"""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
EX = os.path.dirname(HERE)
EEG_N, TWIN = 5_000, 400
TR = np.load(os.path.join(HERE, "scala", "tracce.npz"))
rs = [json.loads(l) for l in open(os.path.join(HERE, "scala", "scala.jsonl"))]
ga = [json.loads(l) for l in open(os.path.join(EX, "2026-12-04-ga-prestazioni", "ga7", "run.jsonl"))]
TR18 = np.load(os.path.join(EX, "2026-12-04-ga-prestazioni", "ga7", "tracce.npz"))
t2 = [json.loads(l) for l in open(os.path.join(EX, "2026-12-04-talamo-2", "talamo2", "talamo2.jsonl"))]
TR17 = np.load(os.path.join(EX, "2026-12-04-talamo-2", "talamo2", "tracce.npz"))


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def ou_seed(seed, W, tau=20):
    xi = np.random.default_rng(seed + 3000).standard_normal((W + TWIN, 1))[:W]
    a = np.exp(-1.0 / tau); b = np.sqrt(1 - a * a); s = np.zeros_like(xi); s[0] = xi[0]
    for t in range(1, W): s[t] = a * s[t - 1] + b * xi[t]
    return s


def r2_lags(x, S, lags=30):
    W = len(S); t0 = W - EEG_N
    X = np.c_[np.stack([S[t0 - j:W - j, 0] for j in range(lags + 1)], 1), np.ones(EEG_N)]
    c, *_ = np.linalg.lstsq(X, x, rcond=None)
    return float(1 - np.var(x - X @ c) / np.var(x))


E = lambda r: r["bianco"]["eeg"]
B = lambda r: r["bianco"]["beta"] or 0.0
for r in rs:
    r["perf"] = perf(r); r["x"] = TR[f"{r['key']}_s{r['seed']}"].astype(float)
    r["copia"] = 0.0 if r["k"] == 0 else r2_lags(r["x"], TR[f"{r['key']}_s{r['seed']}_th"].astype(float))
# 16³: stessi geni della prova 18 (talamo sul 50%) e rete di riferimento della prova 17 (parte a)
NETS = []
for r in rs:
    if r["nome"] not in [n for n, _ in NETS]: NETS.append((r["nome"], r["genes"]))
NETS.sort(key=lambda x: (x[0] != "riferimento", x[0]))
r16 = []
for nome, g in NETS:
    for r in ga:
        if r["genes"] == g and r["seed"] < 4:
            r = dict(r, side=16, nome=nome, x=TR18[f"{r['key']}_s{r['seed']}"].astype(float)); r16.append(r)
for r in t2:
    if r["part"] == "a" and (r["gain"], r["alpha_min"]) == (4.0, 1.0) and r["tau"] == 20 and r["k"] in (0, 0.05) and r["seed"] < 4:
        r16.append(dict(r, side=16, nome="riferimento", x=TR17[f"{r['key']}_s{r['seed']}"].astype(float)))
for r in r16:
    r["perf"] = perf(r)
    r["copia"] = 0.0 if r["k"] == 0 else r2_lags(r["x"], ou_seed(r["seed"], 10_000))
ALL = r16 + rs
COND = [(0.0, "tutti", "senza talamo"), (0.05, "frac50", "talamo sul 50%"), (0.05, "tutti", "talamo su tutti")]
lab = lambda g: f"g {g['gain']:.2f} inh {g['inh']:.3f} α {g['alpha']:.3f}"


def sel(side, nome, k, mode):
    return [r for r in ALL if r["side"] == side and r["nome"] == nome and r["k"] == k and r["mode"] == mode]


M = lambda v, q: np.mean([r[q] for r in v])
print("Reti:")
for nome, g in NETS: print(f"  {nome}: {lab(g)}")
print("\n| lato | rete | ambiente | semi | prestazione | MC | QC | XC | NARMA | EEG v4 (min) | β | CV | λ sotto carico | copia del talamo |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for side in (16, 32, 48):
    for nome, _ in NETS:
        for k, mode, nm in COND:
            v = sel(side, nome, k, mode)
            if not v: continue
            print(f"| {side}³ | {nome} | {nm} | {len(v)} | {M(v, 'perf'):.2f} ± {np.std([r['perf'] for r in v]):.2f} | "
                  f"{M(v, 'mc'):.1f} ± {np.std([r['mc'] for r in v]):.1f} | {M(v, 'qc'):.1f} | {M(v, 'xc'):.1f} | {M(v, 'narma'):.2f} | "
                  f"{np.mean([E(r) for r in v]):.2f} ({min(E(r) for r in v):.2f}) | {np.mean([B(r) for r in v]):+.2f} | "
                  f"{M(v, 'cv'):.4f} | {M(v, 'lyap_carico'):+.3f} | {M(v, 'copia'):.2f} |")
print("\nCosto del talamo sul 50% in MC (media sui semi, stessa rete e lato):")
for side in (16, 32, 48):
    for nome, _ in NETS:
        a, b = sel(side, nome, 0.0, "tutti"), sel(side, nome, 0.05, "frac50")
        if a and b: print(f"  {side}³ {nome}: {M(a, 'mc'):.1f} → {M(b, 'mc'):.1f} ({M(b, 'mc') - M(a, 'mc'):+.1f})")
print("\nTempo medio di un run: " + ", ".join(f"{s}³ {np.mean([r['secs'] for r in rs if r['side'] == s]) / 60:.1f} min" for s in (32, 48)))

# --- grafico 1: sintesi --------------------------------------------------------------------------
fig, ax = plt.subplots(1, 4, figsize=(20, 4.8))
mk = {"senza talamo": "o", "talamo sul 50%": "s", "talamo su tutti": "^"}
cols = dict(zip([n for n, _ in NETS], plt.cm.tab10.colors))
for nome, _ in NETS:
    for k, mode, nm in COND:
        pts = [(s, sel(s, nome, k, mode)) for s in (16, 32, 48)]; pts = [(s, v) for s, v in pts if v]
        if not pts: continue
        xs = [s + (list(cols).index(nome) - 2) * 0.6 for s, _ in pts]
        for a, q in zip(ax, ("mc", "perf", "eeg", "copia")):
            ys = [np.mean([E(r) if q == "eeg" else r[q] for r in v]) for _, v in pts]
            a.plot(xs, ys, marker=mk[nm], color=cols[nome], ls="-" if k == 0 else ("--" if mode == "frac50" else ":"),
                   label=f"{nome}, {nm}" if a is ax[0] else None)
for a, t in zip(ax, ("MC (memoria)", "prestazione composta", "EEG v4 sotto carico", "copia del talamo (r²)")):
    a.set(xlabel="lato della rete", title=t, xticks=(16, 32, 48)); a.grid(alpha=.3)
ax[2].set_ylim(-.03, 1.03); ax[3].set_ylim(-.03, 1.03)
ax[0].legend(fontsize=6.5, ncol=1)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "scala_sintesi.png"), dpi=100)


# --- grafico 2: tracce e spettri della rete di riferimento e della migliore del GA -------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


picks = []
for nome in ("riferimento", "GA 1"):
    for k, mode, nm in COND[:2]:
        for s in (16, 32, 48):
            v = sorted(sel(s, nome, k, mode), key=lambda r: r["seed"])
            if v: picks.append((f"{nome}, {s}³, {nm}", v[0]))
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 1.9 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lb, r), (a0, a1) in zip(picks, axs):
    a0.plot(r["x"], lw=.4)
    a0.set_title(f"{lb}, seme {r['seed']}: media {r['x'].mean():.3f}, MC {r['mc']:.1f}, CV {r['cv']:.4f}, EEG {E(r):.2f} "
                 f"(β {B(r):+.2f}), λc {r['lyap_carico']:+.3f}, copia {r['copia']:.2f}", fontsize=8)
    f, Pw = welch(r["x"]); a1.loglog(f[1:], Pw[1:], lw=.8)
axs[-1][1].set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "scala_tracce.png"), dpi=90)
