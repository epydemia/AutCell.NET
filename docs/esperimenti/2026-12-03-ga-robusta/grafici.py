"""Grafici del giro 5.

python grafici.py evoluzione CARTELLA            → evoluzione.png
python grafici.py semi CARTELLA KEY[,KEY...] [semi] [file.png]
    per ogni rete e seme: traccia (dopo lo scarto) e spettro (Welch 1024, banda di β_basso)
"""
import os, sys, json
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP = 1500


def spettro(x):
    tt = np.arange(len(x)); d = x - np.polyval(np.polyfit(tt, x, 1), tt)
    L = 1024; w = np.hanning(L)
    P = np.mean([np.abs(np.fft.rfft(d[j:j + L] * w)) ** 2 for j in range(0, len(d) - L + 1, L // 2)], axis=0)
    return np.fft.rfftfreq(L)[1:], P[1:]


def evoluzione(out):
    R = [json.loads(l) for l in open(os.path.join(out, "individui.jsonl"))]
    gens = sorted({r["gen"] for r in R})
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    for r in R:
        ax[0].plot(r["gen"] + np.random.uniform(-.15, .15), r["fitness"], "o", ms=3, color="#2a7ab9", alpha=.6)
        ax[1].plot(r["gen"] + np.random.uniform(-.15, .15), r["media"], "o", ms=3, color="#d97a2b", alpha=.6)
    best = [max(r["fitness"] for r in R if r["gen"] <= g) for g in gens]
    ax[0].plot(gens, best, "k-", label="migliore finora")
    ax[0].set(xlabel="generazione (nuovi individui)", ylabel="fitness = minimo sui 4 semi", ylim=(-0.03, 1.03))
    ax[1].set(xlabel="generazione (nuovi individui)", ylabel="media sui 4 semi", ylim=(-0.03, 1.03))
    ax[0].legend(); ax[0].grid(alpha=.3); ax[1].grid(alpha=.3)
    plt.tight_layout(); plt.savefig(os.path.join(out, "..", "evoluzione.png"), dpi=100)


def semi(out, keys, semi_, fname):
    S = {}
    for f in ("semi.jsonl", "verifica.jsonl"):
        p = os.path.join(out, f)
        if os.path.exists(p):
            for r in map(json.loads, open(p)): S[(r["key"], r["seed"])] = r
    n = len(keys) * len(semi_)
    fig, ax = plt.subplots(n, 2, figsize=(12, 1.9 * n), gridspec_kw=dict(width_ratios=[1, 2.2]), squeeze=False)
    for i, (k, s) in enumerate((k, s) for k in keys for s in semi_):
        p = os.path.join(out, "tracce", f"{k}_s{s}.npy")
        x = (np.load(p) if os.path.exists(p) else np.load(os.path.join(out, "tracce.npz"))[f"{k}_s{s}"]).astype(float)
        r = S.get((k, s), {})
        lab = (f"{k} seme {s}: fit={r.get('fit', 0):.2f} eeg={r.get('eeg', 0):.2f} λ={r.get('lyap', float('nan')):+.3f} "
               f"β={r.get('beta', float('nan')):.2f} βb={r.get('beta_low', float('nan')):.2f}" if "eeg" in r
               else f"{k} seme {s}: {r.get('motivo', '?')} al ciclo {r.get('ciclo', '?')}")
        if len(x) > SKIP + 1100:
            f, P = spettro(x[SKIP:])
            ax[i, 0].loglog(f, P, lw=.8); ax[i, 0].axvspan(0.003, min(0.03, r.get("fpeak", 0.06) / 2), color="orange", alpha=.2)
            fr = np.array([0.003, 0.3]); ax[i, 0].loglog(fr, P[2] * (fr / f[2]) ** -1.5, "k:", lw=.7)
        ax[i, 0].set_title(lab, fontsize=7, loc="left"); ax[i, 0].tick_params(labelsize=6)
        ax[i, 1].plot(np.arange(len(x)), x, lw=.4); ax[i, 1].axvline(SKIP, color="r", lw=.5)
        ax[i, 1].tick_params(labelsize=6)
    plt.tight_layout(); plt.savefig(os.path.join(out, "..", fname), dpi=85)


if __name__ == "__main__":
    if sys.argv[1] == "evoluzione":
        evoluzione(sys.argv[2])
    else:
        semi_ = [int(s) for s in sys.argv[4].split(",")] if len(sys.argv) > 4 else [0, 1, 2, 3]
        semi(sys.argv[2], sys.argv[3].split(","), semi_, sys.argv[5] if len(sys.argv) > 5 else "semi.png")
