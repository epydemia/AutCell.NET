"""Grafici e statistiche della prova sotto carico (legge carico/carico.jsonl, carico/tracce.npz e,
per le misure a riposo, ../2026-12-03-eeg-memoria/mappa/mappa.jsonl)."""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(HERE, "carico")
rs = [json.loads(l) for l in open(os.path.join(C, "carico.jsonl"))]
rest = {}
for l in open(os.path.join(HERE, "../2026-12-03-eeg-memoria/mappa/mappa.jsonl")):
    r = json.loads(l)
    if r["seed"] == 0: rest[r["key"]] = r
for r in rs: r["riposo"] = rest[r["key"]]
TR = np.load(os.path.join(C, "tracce.npz")) if os.path.exists(os.path.join(C, "tracce.npz")) else None


def perf(r):
    """Prestazione composta 0–1: media di MC/25, QC/12, XC/12, 1 − NRMSE di NARMA-10 (ciascuno tagliato a [0, 1])."""
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def beta(e): return e["beta"] if e["beta"] is not None else np.nan


def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); ok = ~(np.isnan(a) | np.isnan(b))
    ra = np.argsort(np.argsort(a[ok])); rb = np.argsort(np.argsort(b[ok]))
    return float(np.corrcoef(ra, rb)[0, 1]), int(ok.sum())


for r in rs: r["perf"] = perf(r)
P = [r["perf"] for r in rs]
print(f"run: {len(rs)}, ferme sotto carico: {sum(r['ferma'] for r in rs)}, congelate a riposo: "
      f"{sum(r['riposo']['congelata'] for r in rs)}")
print("Correlazione di Spearman con la prestazione composta:")
for lab, v in [("EEG sotto carico (bianco)", [r["bianco"]["eeg"] for r in rs]),
               ("EEG sotto carico (tutta la rete)", [r["bianco_tutti"]["eeg"] for r in rs]),
               ("EEG con ingresso rosa", [r["rosa"]["eeg"] for r in rs]),
               ("EEG a riposo", [r["riposo"]["eeg"] for r in rs]),
               ("β sotto carico", [beta(r["bianco"]) for r in rs]),
               ("λ sotto carico", [r["lyap_carico"] for r in rs]),
               ("|λ sotto carico|", [abs(r["lyap_carico"]) for r in rs]),
               ("λ a riposo", [r["riposo"]["lyap"] for r in rs]),
               ("CV sotto carico", [r["cv"] for r in rs])]:
    c, n = spearman(P, v); print(f"  {lab:35s} {c:+.2f} (n {n})")
for thr in (0.5, 0.8):
    ok = [r for r in rs if r["bianco"]["eeg"] >= thr]
    print(f"EEG sotto carico ≥ {thr}: {len(ok)} run, prestazione max {max((r['perf'] for r in ok), default=0):.2f}, "
          f"MC max {max((r['mc'] for r in ok), default=0):.1f}; a riposo ≥ {thr}: "
          f"{sum(r['riposo']['eeg'] >= thr for r in rs)}")
one = [r for r in rs if 1 <= beta(r["bianco"]) <= 2 and r["bianco"]["eeg"] > 0]
print(f"fondo 1/f sotto carico (β 1–2, EEG > 0): {len(one)} run, MC max {max(r['mc'] for r in one):.1f}")
print("migliori prestazioni:")
for r in sorted(rs, key=lambda r: -r["perf"])[:8]:
    print(f"  g {r['gain']:g} α {r['alpha']:g} inh {r['inh']:g}: perf {r['perf']:.2f} MC {r['mc']:.1f} QC {r['qc']:.1f} "
          f"NARMA {r['narma']:.2f} λc {r['lyap_carico']:+.3f} | EEG carico {r['bianco']['eeg']:.2f} β {beta(r['bianco']):+.2f} "
          f"| riposo EEG {r['riposo']['eeg']:.2f} λ {r['riposo']['lyap']:+.3f}{' congelata' if r['riposo']['congelata'] else ''}")
print("migliori EEG sotto carico:")
for r in sorted(rs, key=lambda r: -r["bianco"]["eeg"])[:8]:
    print(f"  g {r['gain']:g} α {r['alpha']:g} inh {r['inh']:g}: EEG {r['bianco']['eeg']:.2f} β {beta(r['bianco']):+.2f} "
          f"picco {r['bianco']['peak']:.2f} hf {r['bianco']['hf']:.2f} | perf {r['perf']:.2f} MC {r['mc']:.1f} "
          f"λc {r['lyap_carico']:+.3f} | riposo EEG {r['riposo']['eeg']:.2f}{' congelata' if r['riposo']['congelata'] else ''}")
br = [beta(r["rosa"]) for r in rs]
print(f"ingresso rosa (β dell'ingresso 1,01): β della risposta mediana {np.nanmedian(br):.2f}, "
      f"EEG ≥ 0,7 in {sum(r['rosa']['eeg'] >= 0.7 for r in rs)} run")

# --- grafico 1: prestazione contro EEG ------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(18, 5))
lam = np.clip([r["lyap_carico"] for r in rs], -0.1, 0.3)
for a, (k, lab) in zip(ax, [("bianco", "EEG v4 sotto carico (ingresso bianco)"), ("riposo", "EEG v4 a riposo (mappa, seme 0)")]):
    x = [r[k]["eeg"] for r in rs]
    sc = a.scatter(x, P, c=lam, cmap="coolwarm", vmin=-0.1, vmax=0.3, s=16)
    c, _ = spearman(P, x)
    a.set(xlabel=lab, ylabel="prestazione composta", title=f"Prestazione contro EEG (Spearman {c:+.2f})"); a.grid(alpha=.3)
plt.colorbar(sc, ax=ax[1], label="λ sotto carico")
sc = ax[2].scatter([r["lyap_carico"] for r in rs], P, c=[r["bianco"]["eeg"] for r in rs], cmap="viridis", s=16)
plt.colorbar(sc, ax=ax[2], label="EEG sotto carico")
ax[2].set(xlabel="λ sotto carico", ylabel="prestazione composta", xlim=(-0.15, 0.6),
          title="Prestazione contro caos sotto carico"); ax[2].grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "carico_prestazioni.png"), dpi=105)

# --- grafico 2: mappe guadagno × α ------------------------------------------------------------
GAINS = sorted({r["gain"] for r in rs}); ALPHAS = sorted({r["alpha"] for r in rs}, reverse=True)
INHS = sorted({r["inh"] for r in rs})
by = {(r["gain"], r["alpha"], r["inh"]): r for r in rs}
rows = [(lambda r: r["perf"], "prestazione composta", "magma", 0, 0.9),
        (lambda r: r["bianco"]["eeg"], "EEG v4 sotto carico", "viridis", 0, 1),
        (lambda r: beta(r["bianco"]) if not r["ferma"] else np.nan, "β sotto carico (1–2 = 1/f)", "RdBu_r", -2, 2),
        (lambda r: r["lyap_carico"], "λ sotto carico", "coolwarm", -0.3, 0.3)]
fig, axs = plt.subplots(len(rows), len(INHS), figsize=(4.2 * len(INHS), 3.2 * len(rows)))
for (fn, lab, cm, lo, hi), arow in zip(rows, axs):
    for inh, a in zip(INHS, arow):
        G = np.array([[fn(by[(g, al, inh)]) for g in GAINS] for al in ALPHAS], float)
        im = a.imshow(G, cmap=cm, vmin=lo, vmax=hi, aspect="auto")
        for i, al in enumerate(ALPHAS):
            for j, g in enumerate(GAINS):
                if by[(g, al, inh)]["riposo"]["congelata"]: a.text(j, i, "·", ha="center", va="center", color="w", fontsize=9)
        a.set_xticks(range(len(GAINS)), [f"{g:g}" for g in GAINS], fontsize=6)
        a.set_yticks(range(len(ALPHAS)), [f"{x:g}" for x in ALPHAS], fontsize=7)
        a.set_title(f"{lab}\ninibizione {inh}", fontsize=8)
        if inh == INHS[0]: a.set_ylabel("α")
        if lab == rows[-1][1]: a.set_xlabel("guadagno")
    plt.colorbar(im, ax=arow, fraction=0.02)
fig.suptitle("Sotto carico (ingresso bianco), 16³, seme 0. Puntino bianco: congelata a riposo")
plt.savefig(os.path.join(HERE, "carico_griglie.png"), dpi=95, bbox_inches="tight")


# --- grafico 3: tracce e spettri ----------------------------------------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


if TR is not None:
    picks = [("miglior prestazione", max(rs, key=lambda r: r["perf"])),
             ("miglior EEG sotto carico", max(rs, key=lambda r: r["bianco"]["eeg"])),
             ("miglior min(EEG carico, prestazione)", max(rs, key=lambda r: min(r["bianco"]["eeg"], r["perf"]))),
             ("ritmo + memoria (g 6, α 0,5, inh 0,5)", by[(6.0, 0.5, 0.5)])]
    fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.8 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
    for (lab, r), (a0, a1) in zip(picks, axs):
        x = TR[f"{r['key']}_bianco"].astype(float); xp = TR[f"{r['key']}_rosa"].astype(float)
        a0.plot(x, lw=.4, label="ingresso bianco"); a0.plot(xp - xp.mean() + x.mean(), lw=.4, alpha=.6, label="ingresso rosa (spostato)")
        a0.set_title(f"{lab}: g {r['gain']:g} α {r['alpha']:g} inh {r['inh']:g} — perf {r['perf']:.2f}, MC {r['mc']:.1f}, "
                     f"λc {r['lyap_carico']:+.3f}, EEG carico {r['bianco']['eeg']:.2f} (β {beta(r['bianco']):+.2f}), "
                     f"rosa {r['rosa']['eeg']:.2f}", fontsize=8)
        a0.legend(fontsize=6, loc="upper right")
        for xx, l in ((x, "bianco"), (xp, "rosa")):
            f, Pw = welch(xx); a1.loglog(f[1:], Pw[1:], lw=.8, label=l)
        a1.set_xlabel("cicli⁻¹"); a1.legend(fontsize=6)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, "carico_tracce.png"), dpi=95)
