"""Grafici e statistiche della mappa (legge mappa/mappa.jsonl e mappa/tracce.npz)."""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
M = os.path.join(HERE, "mappa")
d = {}
for l in open(os.path.join(M, "mappa.jsonl")):          # righe doppie (due copie in parallelo): identiche
    r = json.loads(l); d[(r["key"], r["seed"])] = r
rs = list(d.values())
TR = np.load(os.path.join(M, "tracce.npz"))  # tracce/*.npy impacchettate
GAINS = sorted({r["gain"] for r in rs}); ALPHAS = sorted({r["alpha"] for r in rs}, reverse=True)
INHS = sorted({r["inh"] for r in rs})
P = collections.defaultdict(list)
for r in rs: P[(r["gain"], r["alpha"], r["inh"])].append(r)

# --- statistiche --------------------------------------------------------------------------
print(f"run: {len(rs)}, punti: {len(P)}, congelati senza ingresso: {sum(r['congelata'] for r in rs)}")
for thr in (0.5, 0.8):
    ok = [r for r in rs if r["eeg"] >= thr]
    print(f"EEG ≥ {thr}: {len(ok)} run, MC massima {max((r['mc'] for r in ok), default=0):.2f}, "
          f"β {sorted(round(r.get('beta', np.nan), 2) for r in ok)[:3]}...")
for thr in (10, 15, 20):
    ok = [r for r in rs if r["mc"] >= thr]
    ok1 = [r for r in ok if r.get("beta", -9) >= 1.0]
    print(f"MC ≥ {thr}: {len(ok)} run ({sum(r['congelata'] for r in ok)} congelati), EEG max "
          f"{max(r['eeg'] for r in ok):.2f}; con β ≥ 1: {len(ok1)}")
oneoverf = [r for r in rs if r.get("beta", -9) >= 1.0 and not r["congelata"]]
print(f"run con fondo 1/f (β ≥ 1): {len(oneoverf)}, MC massima {max(r['mc'] for r in oneoverf):.2f}")
fit = lambda r: r["eeg"] * r["gate"] * min(1, r["mc"] / 20)
for r in sorted(rs, key=lambda r: -fit(r))[:8]:
    print(f"fit6 {fit(r):.3f} g {r['gain']} α {r['alpha']} inh {r['inh']} s{r['seed']}: EEG {r['eeg']:.2f} "
          f"MC {r['mc']:.1f} λ {r['lyap']:+.3f} β {r.get('beta', np.nan):+.2f} picco {r.get('peak', np.nan):.2f} "
          f"f {r.get('fpeak', np.nan):.3f} deriva {r['deriva']}")


# --- grafico 1: mappe guadagno × α per ogni inibizione ------------------------------------
def grid(k, inh, agg=np.mean):
    G = np.full((len(ALPHAS), len(GAINS)), np.nan)
    for i, a in enumerate(ALPHAS):
        for j, g in enumerate(GAINS):
            v = [r[k] if k != "beta" else (r.get("beta", np.nan) if not r["congelata"] else np.nan)
                 for r in P.get((g, a, inh), [])]
            if v: G[i, j] = agg(v)
    return G


rows = [("eeg", "punteggio EEG v4", "viridis", 0, 1), ("beta", "pendenza β dello spettro (1–2 = 1/f)", "RdBu_r", -2, 2),
        ("mc", "memory capacity MC", "magma", 0, 25), ("lyap", "λ (senza ingresso)", "coolwarm", -0.3, 0.3)]
fig, axs = plt.subplots(len(rows), len(INHS), figsize=(4.2 * len(INHS), 3.2 * len(rows)))
for (k, lab, cm, lo, hi), arow in zip(rows, axs):
    for inh, ax in zip(INHS, arow):
        G = grid(k, inh, np.nanmean if k == "beta" else np.mean)
        im = ax.imshow(G, cmap=cm, vmin=lo, vmax=hi, aspect="auto")
        fr = grid("congelata", inh)
        for i in range(fr.shape[0]):
            for j in range(fr.shape[1]):
                if fr[i, j] == 1: ax.text(j, i, "·", ha="center", va="center", color="w", fontsize=9)
        ax.set_xticks(range(len(GAINS)), [f"{g:g}" for g in GAINS], fontsize=6)
        ax.set_yticks(range(len(ALPHAS)), [f"{a:g}" for a in ALPHAS], fontsize=7)
        ax.set_title(f"{lab}\ninibizione {inh}", fontsize=8)
        if inh == INHS[0]: ax.set_ylabel("α (1 = senza membrana)")
        if k == rows[-1][0]: ax.set_xlabel("guadagno")
    plt.colorbar(im, ax=arow, fraction=0.02)
fig.suptitle("Mappa 16³, media su 2 semi. Puntino bianco: congelata senza ingresso (entrambi i semi)")
plt.savefig(os.path.join(HERE, "mappa_griglie.png"), dpi=95, bbox_inches="tight")

# --- grafico 2: EEG contro memoria, e β contro memoria ------------------------------------
alive = [r for r in rs if not r["congelata"]]
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
lam = np.clip([r["lyap"] for r in alive], -0.1, 0.4)
sc = ax[0].scatter([r["mc"] for r in alive], [r["eeg"] for r in alive], c=lam, cmap="coolwarm", s=12, vmin=-0.1, vmax=0.4)
plt.colorbar(sc, ax=ax[0], label="λ")
ax[0].set(xlabel="MC", ylabel="punteggio EEG v4", title="Run vivi senza ingresso: EEG contro memoria"); ax[0].grid(alpha=.3)
sc = ax[1].scatter([r["mc"] for r in alive], [r.get("beta", np.nan) for r in alive], c=[r["eeg"] for r in alive],
                   cmap="viridis", s=12)
plt.colorbar(sc, ax=ax[1], label="EEG v4")
ax[1].axhspan(1, 2, color="g", alpha=.1); ax[1].set_ylim(-2, 4)
ax[1].set(xlabel="MC", ylabel="β", title="Pendenza dello spettro contro memoria (verde: 1/f)"); ax[1].grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "mappa_eeg_memoria.png"), dpi=105)


# --- grafico 3: tracce e spettri dei punti notevoli ---------------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


def pick(g, a, h, s): return next(r for r in rs if (r["gain"], r["alpha"], r["inh"], r["seed"]) == (g, a, h, s))


picks = [("miglior compromesso (fitness giro 6)", max(rs, key=fit))]
picks.append(("compromesso, altro seme", pick(6.0, 0.5, 0.5, 0)))
picks.append(("miglior EEG", max(rs, key=lambda r: r["eeg"])))
picks.append(("massima MC", max(rs, key=lambda r: r["mc"])))
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.8 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lab, r), (a0, a1) in zip(picks, axs):
    x = TR[f"{r['key']}_s{r['seed']}"]
    a0.plot(x, lw=.4); a0.axvline(3000, color="r", lw=.8)
    a0.set_title(f"{lab}: g {r['gain']:g} α {r['alpha']:g} inh {r['inh']:g} seme {r['seed']} — EEG {r['eeg']:.2f}, "
                 f"MC {r['mc']:.1f}, λ {r['lyap']:+.3f}, β {r.get('beta', np.nan):+.2f}"
                 f"{' (congelata)' if r['congelata'] else ''}", fontsize=9)
    f, Pw = welch(x[3000:].astype(float)); a1.loglog(f[1:], Pw[1:], lw=.8)
    ff = f[1:]; a1.loglog(ff, Pw[1:].max() * (ff / ff[0]) ** -1.5 / 3, "k:", lw=.7)
    a1.set_xlabel("cicli⁻¹ (puntinato: 1/f^1,5)")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "mappa_tracce.png"), dpi=95)
