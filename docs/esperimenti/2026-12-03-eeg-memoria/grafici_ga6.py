"""Grafici e statistiche del giro 6 (legge ga6/semi.jsonl, ga6/individui.jsonl, ga6/tracce.npz)."""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G = os.path.join(HERE, "ga6")
sys.path.insert(0, os.path.join(HERE, "../2026-12-03-fitness-v4"))
from eegscore4 import features  # noqa: E402

rs = [json.loads(l) for l in open(os.path.join(G, "semi.jsonl"))]
inds = [json.loads(l) for l in open(os.path.join(G, "individui.jsonl"))]
ind_by_key = {i["key"]: i["ind"] for i in inds}
TR = np.load(os.path.join(G, "tracce.npz"))  # tracce/*.npy impacchettate
alive = [r for r in rs if r.get("motivo") != "congelata" and "lyap" in r and r["key"] in ind_by_key]

# --- statistiche -----------------------------------------------------------------------
print(f"run: {len(rs)}, individui: {len(inds)}, generazioni: {max(r['gen'] for r in inds) + 1}")
print(f"congelati senza ingresso: {sum(r.get('motivo') == 'congelata' for r in rs)}")
for thr in (0.5, 0.8):
    ok = [r for r in alive if r["eeg"] >= thr]
    print(f"EEG ≥ {thr}: {len(ok)} run, MC massima {max((r['mc'] for r in ok), default=0):.2f}, "
          f"mediana {np.median([r['mc'] for r in ok]) if ok else 0:.2f}")
for thr in (8, 10, 15):
    ok = [r for r in alive if r["mc"] >= thr]
    print(f"MC ≥ {thr}: {len(ok)} run, EEG massimo {max((r['eeg'] for r in ok), default=0):.3f}")
best_gen = {}
for i in inds:
    best_gen[i["gen"]] = max(best_gen.get(i["gen"], 0), i["fitness"])
print("migliore per generazione:", {g: round(v, 3) for g, v in sorted(best_gen.items())})
top = sorted(inds, key=lambda r: (-r["fitness"], -r["media"]))[:5]
for t in top:
    i = t["ind"]
    print(f"fit {t['fitness']:.3f} media {t['media']:.3f} EEG {t['eeg_media']:.2f} MC {t['mc_media']:.1f} "
          f"g {i['gain']:.1f} α {i['alpha']:.2f} inh {i['inh']:.2f} s {i['slope']:.2f} additiva {i['additive']} "
          f"λ {[round(p.get('lyap', float('nan')), 3) for p in t['per_seme']]}")

# --- grafico 1: EEG contro memoria --------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(17, 5))
lam = np.array([r["lyap"] for r in alive]); lam = np.clip(lam, -0.1, 0.4)
sc = ax[0].scatter([r["mc"] for r in alive], [r["eeg"] for r in alive], c=lam, cmap="coolwarm", s=14,
                   vmin=-0.1, vmax=0.4)
plt.colorbar(sc, ax=ax[0], label="λ")
mc = np.linspace(0, 30, 200)
for f in (0.1, 0.2, 0.5):
    ax[0].plot(mc, f / np.minimum(1, mc / 20), "k:", lw=.8)
    ax[0].annotate(f"fitness {f}", (21, f), fontsize=7)
ax[0].set(xlabel="memory capacity MC", ylabel="punteggio EEG v4", ylim=(-0.03, 1.05), xlim=(0, 30),
          title="Ogni run (vivo senza ingresso): spettro da EEG contro memoria")
ax[0].grid(alpha=.3)
ax[1].scatter([r["lyap"] for r in alive], [r["mc"] for r in alive], s=10, c=[r["eeg"] for r in alive], cmap="viridis")
ax[1].set(xlabel="λ", ylabel="MC", title="Memoria contro caos (colore: EEG)", xlim=(-0.15, 0.6)); ax[1].grid(alpha=.3)
ax[1].axvspan(-0.02, 0.2, color="g", alpha=.08)
cv = [r.get("cv", np.nan) for r in alive]
ax[2].scatter(cv, [r["mc"] for r in alive], s=10, c=[r["eeg"] for r in alive], cmap="viridis")
ax[2].set(xscale="log", xlabel="CV dell'attività globale (fluttuazione relativa)", ylabel="MC",
          title="Memoria contro ampiezza delle fluttuazioni globali"); ax[2].grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "ga6_eeg_memoria.png"), dpi=105)

# --- grafico 2: tracce e spettri --------------------------------------------------------
def welch(x, n=1024):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); P = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), P

picks = [("migliore fitness", top[0]["key"], top[0]["per_seme"][0]["seed"])]
be = max(alive, key=lambda r: r["eeg"] * (r["mc"] > 0)); picks.append(("miglior EEG", be["key"], be["seed"]))
bm = max(alive, key=lambda r: r["mc"]); picks.append(("massima MC (viva)", bm["key"], bm["seed"]))
both = max(alive, key=lambda r: min(r["eeg"], r["mc"] / 20)); picks.append(("miglior compromesso min(EEG, MC/20)", both["key"], both["seed"]))
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 3 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (lab, k, s), (a0, a1) in zip(picks, axs):
    r = next(x for x in rs if x["key"] == k and x["seed"] == s); i = ind_by_key[k]
    x = TR[f"{k}_s{s}"]
    a0.plot(x, lw=.5); a0.axvline(3000, color="r", lw=.8)
    a0.set_title(f"{lab}: EEG {r['eeg']:.2f}, MC {r['mc']:.1f}, λ {r['lyap']:+.3f} — g {i['gain']:.1f} α {i['alpha']:.2f} "
                 f"inh {i['inh']:.2f}{' additiva' if i['additive'] else ''} (seme {s})", fontsize=9)
    f, P = welch(x[3000:].astype(float)); a1.loglog(f[1:], P[1:], lw=.8); a1.set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "ga6_tracce.png"), dpi=95)
