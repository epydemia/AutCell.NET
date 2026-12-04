"""Statistiche e grafici dell'esperimento α eterogeneo (legge alfa/alfa.jsonl e alfa/tracce.npz).

"EEG forma" = punteggio v4 dello stesso segnale riportato a una fluttuazione relativa (CV)
di 0,05: lo spettro (con il trend tolto) non cambia, ma si salta la soglia CV < 0,005 con
cui la v4 scarta le reti ferme. Misura quindi solo la forma dello spettro. I run con
deviazione standard < 1e-6 (vicina alla risoluzione float32 della media) sono esclusi.
"""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, "alfa")
sys.path.insert(0, os.path.join(HERE, "../2026-12-03-fitness-v4"))
from eegscore4 import score  # noqa: E402

rs = [json.loads(l) for l in open(os.path.join(A, "alfa.jsonl"))]
TR = np.load(os.path.join(A, "tracce.npz"))


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def forma(x):
    x = np.asarray(x, float)
    if x.std() < 1e-6: return np.nan, {}
    s, ft = score(x - x.mean() + x.std() / 0.05)
    return s, ft


def spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); ok = ~(np.isnan(a) | np.isnan(b))
    ra = np.argsort(np.argsort(a[ok])); rb = np.argsort(np.argsort(b[ok]))
    return float(np.corrcoef(ra, rb)[0, 1]), int(ok.sum())


for r in rs:
    r["perf"] = perf(r)
    x = TR[f"{r['key']}_s{r['seed']}_bianco"].astype(float)
    r["std"] = float(x.std())
    r["forma"], ft = forma(x); r["forma_beta"] = ft.get("beta", np.nan)
    xr = TR[f"{r['key']}_s{r['seed']}_riposo"][3000:].astype(float)
    r["forma_riposo"], _ = forma(xr)

print(f"run: {len(rs)}; congelati a riposo: {sum(r['riposo']['congelata'] for r in rs)}; "
      f"esclusi (std < 1e-6): {sum(np.isnan(r['forma']) for r in rs)}")
print("| α_max | α_min | run | prestazione (mediana / max) | MC mediana | λ carico mediano | β carico mediano | CV mediano | EEG v4 max | EEG forma (mediana / max) |")
print("|---|---|---|---|---|---|---|---|---|---|")
G = collections.defaultdict(list)
for r in rs: G[(r["alpha_max"], r["alpha_min"])].append(r)
for (amax, amin) in sorted(G, key=lambda k: (-k[0], -k[1])):
    v = G[(amax, amin)]; f = [r["forma"] for r in v]
    print(f"| {amax:g} | {amin:g} | {len(v)} | {np.median([r['perf'] for r in v]):.2f} / {max(r['perf'] for r in v):.2f} | "
          f"{np.median([r['mc'] for r in v]):.1f} | {np.median([r['lyap_carico'] for r in v]):+.3f} | "
          f"{np.nanmedian([r['bianco']['beta'] if r['bianco']['beta'] is not None else np.nan for r in v]):+.2f} | "
          f"{np.median([r['cv'] for r in v]):.4f} | {max(r['bianco']['eeg'] for r in v):.2f} | "
          f"{np.nanmedian(f):.2f} / {np.nanmax(f):.2f} |")
P = [r["perf"] for r in rs]
for lab, v in [("EEG v4 sotto carico", [r["bianco"]["eeg"] for r in rs]), ("EEG forma sotto carico", [r["forma"] for r in rs]),
               ("β sotto carico", [r["bianco"]["beta"] if r["bianco"]["beta"] is not None else np.nan for r in rs]),
               ("|λ| sotto carico", [abs(r["lyap_carico"]) for r in rs]), ("log α_min/α_max", [np.log(r["alpha_min"] / r["alpha_max"]) for r in rs])]:
    c, n = spearman(P, v); print(f"Spearman prestazione – {lab}: {c:+.2f} (n {n})")
print("migliori min(forma, prestazione):")
for r in sorted([r for r in rs if r["forma"] == r["forma"]], key=lambda r: -min(r["forma"], r["perf"]))[:10]:
    print(f"  g {r['gain']:g} inh {r['inh']:g} α {r['alpha_min']:g}–{r['alpha_max']:g} s{r['seed']}: forma {r['forma']:.2f} "
          f"β {r['forma_beta']:+.2f} | perf {r['perf']:.2f} MC {r['mc']:.1f} NARMA {r['narma']:.2f} λc {r['lyap_carico']:+.3f} "
          f"CV {r['cv']:.4f} | riposo: forma {r['forma_riposo']:.2f}{' congelata' if r['riposo']['congelata'] else ''}")
ctrl = {(r["gain"], r["inh"], r["alpha_max"], r["seed"]): r for r in rs if r["alpha_min"] == r["alpha_max"]}

# --- grafico 1 --------------------------------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(18, 5))
for amax, mk in ((1.0, "o"), (0.5, "s")):
    v = [r for r in rs if r["alpha_max"] == amax]
    sc = ax[0].scatter([r["forma"] for r in v], [r["perf"] for r in v], c=np.log10([r["alpha_min"] for r in v]),
                       cmap="viridis", vmin=-2.5, vmax=0, marker=mk, s=22, label=f"α_max {amax:g}")
plt.colorbar(sc, ax=ax[0], label="log₁₀ α_min")
c, _ = spearman(P, [r["forma"] for r in rs])
ax[0].set(xlabel="EEG forma sotto carico (senza soglia sull'ampiezza)", ylabel="prestazione composta",
          title=f"Prestazione contro forma dello spettro (Spearman {c:+.2f})"); ax[0].legend(fontsize=7); ax[0].grid(alpha=.3)
for amax, col in ((1.0, "tab:blue"), (0.5, "tab:orange")):
    mins = sorted({r["alpha_min"] for r in rs if r["alpha_max"] == amax}, reverse=True)
    for k, lab, a in (("beta", "β sotto carico", ax[1]), ("perf", "prestazione", ax[2])):
        med = [np.nanmedian([(r["bianco"]["beta"] if r["bianco"]["beta"] is not None else np.nan) if k == "beta" else r["perf"]
                             for r in rs if r["alpha_max"] == amax and r["alpha_min"] == m]) for m in mins]
        a.plot(mins, med, "o-", color=col, label=f"α_max {amax:g} (mediana)")
        for r in rs:
            if r["alpha_max"] == amax:
                a.scatter(r["alpha_min"] * np.exp(np.random.default_rng(hash(r["key"]) % 999).normal(0, .06)),
                          (r["bianco"]["beta"] or np.nan) if k == "beta" else r["perf"], s=5, color=col, alpha=.3)
ax[1].axhspan(1, 2, color="g", alpha=.1)
ax[1].set(xscale="log", xlabel="α_min (α_min = α_max: omogeneo)", ylabel="β sotto carico", ylim=(-2.5, 3),
          title="Pendenza dello spettro sotto carico"); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3); ax[1].invert_xaxis()
ax[2].set(xscale="log", xlabel="α_min", ylabel="prestazione composta", title="Prestazione"); ax[2].legend(fontsize=7)
ax[2].grid(alpha=.3); ax[2].invert_xaxis()
plt.tight_layout(); plt.savefig(os.path.join(HERE, "alfa_sintesi.png"), dpi=105)


# --- grafico 2: tracce e spettri, eterogeneo contro controllo omogeneo -------------------------------
def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


good = sorted([r for r in rs if r["forma"] == r["forma"]], key=lambda r: -min(r["forma"], r["perf"]))
picks = [good[0], max((r for r in rs if r["forma"] == r["forma"] and r["alpha_max"] == 0.5), key=lambda r: r["forma"])]
fig, axs = plt.subplots(2 * len(picks), 2, figsize=(15, 2.6 * 2 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
row = 0
for r in picks:
    c0 = ctrl[(r["gain"], r["inh"], r["alpha_max"], r["seed"])]
    for rr, lab in ((r, "α eterogeneo"), (c0, "controllo omogeneo")):
        a0, a1 = axs[row]; row += 1
        x = TR[f"{rr['key']}_s{rr['seed']}_bianco"].astype(float)
        a0.plot(x, lw=.4)
        a0.set_title(f"{lab}: g {rr['gain']:g} inh {rr['inh']:g} α {rr['alpha_min']:g}–{rr['alpha_max']:g} seme {rr['seed']} — "
                     f"prestazione {rr['perf']:.2f}, MC {rr['mc']:.1f}, λc {rr['lyap_carico']:+.3f}, CV {rr['cv']:.4f}, "
                     f"EEG forma {rr['forma']:.2f}, EEG v4 {rr['bianco']['eeg']:.2f}", fontsize=8)
        f, Pw = welch(x); a1.loglog(f[1:], Pw[1:], lw=.8)
        ff = f[1:]; a1.loglog(ff, Pw[1:5].mean() * (ff / ff[2]) ** -1.5, "k:", lw=.7)
        a1.set_xlabel("cicli⁻¹ (puntinato: 1/f^1,5)")
fig.suptitle("Sotto carico (ingresso bianco): attività media dei neuroni senza ingresso, ultimi 5.000 cicli")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "alfa_tracce.png"), dpi=95)
