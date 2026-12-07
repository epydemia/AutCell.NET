"""Esperimento 28: tabelle e grafici. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "mc_lunga/mc_lunga.jsonl"))]
ROWS = [("α 0,1–1", c, 16) for c in ("M0", "J2", "J4", "M4 J2")] + [("prestazioni η 0,5", c, 16) for c in ("M0", "J2", "M4")] \
    + [("α 0,1–1", c, 32) for c in ("M0", "J2")]
NS = ("500", "1000", "2000", "4000")
G = collections.defaultdict(list)
for r in R:
    G[(r["nome"], r["cond"], r["lato"])].append(r)
for v in G.values():
    v.sort(key=lambda r: r["seed"])

# MC della batteria (misura vecchia) dalle prove 26, 27 e dalla conferma, per la verifica
OLD = {}
for f, conds in (("../2026-12-06-lontane/lontane/lontane.jsonl", ("M0", "M4")),
                 ("../2026-12-07-ritardi-var/ritardi_var/ritardi_var.jsonl", ("J2", "J4", "M4 J2")),
                 ("../2026-12-07-ritardi-var/conferma/ritardi_var.jsonl", ("32³ M0", "32³ J2"))):
    for l in open(os.path.join(HERE, f)):
        r = json.loads(l)
        if r["task"] == "base" and r["cond"] in conds:
            c = r["cond"].replace("32³ ", ""); OLD[(r["nome"], c, 32 if "32³" in r["cond"] else 16, r["seed"])] = r["mc"]


def m(rs, f):
    return float(np.mean([f(r) for r in rs]))


lab = lambda k: f"{k[0]} {k[1]} {k[2]}³"
print("Esperimento 28: memory capacity con ritardi fino a 300 e 500–4.000 neuroni letti (medie sui semi)\n")
print("== Capacità lineare (MC50 = ritardi 1–50, la misura vecchia; MC300 = ritardi 1–300) e non lineare di grado 2 (C2)")
print(f"{'rete':30} semi " + " ".join(f"{'MC50 n' + n:>10}" for n in NS) + " " + " ".join(f"{'MC300 n' + n:>11}" for n in NS)
      + f" {'C2 n1000':>9} {'C2 n4000':>9} {'ctl MC300':>9} {'ctl C2':>7}")
for k in ROWS:
    rs = G[k]
    print(f"{lab(k):30} {len(rs):4d} " + " ".join(f"{m(rs, lambda r: r['lettori'][n]['mc50']):10.1f}" for n in NS) + " "
          + " ".join(f"{m(rs, lambda r: r['lettori'][n]['mc300']):11.1f}" for n in NS)
          + f" {m(rs, lambda r: r['lettori']['1000']['c2']):9.1f} {m(rs, lambda r: r['lettori']['4000']['c2']):9.1f}"
          + f" {m(rs, lambda r: r['controllo']['4000']['mc300']):9.2f} {m(rs, lambda r: r['controllo']['4000']['c2']):7.2f}")
print("\n== Con 4.000 neuroni: quanta memoria oltre il ritardo 50, per seme")
print(f"{'rete':30} {'MC50':>6} {'MC51–100':>9} {'MC101–300':>10} {'C2 P2':>6} {'C2 prodotti':>11}   MC300 per seme")
for k in ROWS:
    rs = G[k]; L = lambda r: r["lettori"]["4000"]
    print(f"{lab(k):30} {m(rs, lambda r: L(r)['mc50']):6.1f} {m(rs, lambda r: L(r)['mc100'] - L(r)['mc50']):9.1f} "
          f"{m(rs, lambda r: L(r)['mc300'] - L(r)['mc100']):10.1f} {m(rs, lambda r: L(r)['c2_p2']):6.1f} {m(rs, lambda r: L(r)['c2_cross']):11.1f}   "
          + " ".join(f"s{r['seed']} {L(r)['mc300']:.1f}" for r in rs))
print("\n== Verifica: MC50 con 1.000 neuroni sui primi 7.000 cicli (protocollo della batteria) contro la batteria delle prove 26–27")
for k in ROWS:
    print(f"{lab(k):30} " + "   ".join(f"s{r['seed']} {r['verifica']['mc']:.1f} / {OLD.get(k + (r['seed'],), float('nan')):.1f}" for r in G[k]))
fr = [r for r in R if r["frozen"] > 0 or r["alive"] < 1]
print(f"\nrun con neuroni letti fermi o morti: {len(fr)}")
print("EEG: massimo " + f"{max(r['eeg'] for r in R):.2f}, media {np.mean([r['eeg'] for r in R]):.3f}")

# ------------------------------------------------------------------ sintesi
col = {("α 0,1–1", "M0", 16): "0.6", ("α 0,1–1", "J2", 16): "C0", ("α 0,1–1", "J4", 16): "C9", ("α 0,1–1", "M4 J2", 16): "C4",
       ("prestazioni η 0,5", "M0", 16): "C3", ("prestazioni η 0,5", "J2", 16): "C1", ("prestazioni η 0,5", "M4", 16): "C5",
       ("α 0,1–1", "M0", 32): "k", ("α 0,1–1", "J2", 32): "C2"}
fig, ax = plt.subplots(1, 3, figsize=(19, 5.2))
for k in ROWS:
    rs = G[k]
    r2 = np.mean([r["lettori"]["4000"]["r2"] for r in rs], axis=0)
    ax[0].plot(np.arange(1, len(r2)), r2[1:], color=col[k], lw=1.2, ls="--" if k[2] == 32 else "-", label=lab(k))
    xs = [int(n) for n in NS]
    ax[1].plot(xs, [m(rs, lambda r: r["lettori"][n]["mc300"]) for n in NS], "o", color=col[k], ls="--" if k[2] == 32 else "-")
    ax[2].plot(xs, [m(rs, lambda r: r["lettori"][n]["c2"]) for n in NS], "o", color=col[k], ls="--" if k[2] == 32 else "-")
ax[0].axvline(50, color="0.5", ls=":", lw=1); ax[0].text(52, 0.9, "tetto della misura vecchia", fontsize=8, color="0.4")
ax[0].set_xscale("log"); ax[0].set_xlabel("ritardo k (cicli)"); ax[0].set_ylabel("r²(k)")
ax[0].set_title("memoria lineare: r² di u(t−k), 4.000 neuroni letti", fontsize=10); ax[0].legend(fontsize=7)
for a, t in ((ax[1], "MC300 (ritardi 1–300)"), (ax[2], "capacità non lineare di grado 2 (C2)")):
    a.set_xscale("log"); a.set_xticks([500, 1000, 2000, 4000]); a.set_xticklabels(["500", "1000", "2000", "4000"])
    a.set_xlabel("neuroni letti"); a.set_title(f"{t} contro neuroni letti", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "mc_lunga_sintesi.png"), dpi=110)

# ------------------------------------------------------------------ tracce
T = os.path.join(HERE, "mc_lunga/tracce")
fig, ax = plt.subplots(len(ROWS), 2, figsize=(16, 1.5 * len(ROWS)), gridspec_kw=dict(width_ratios=[3, 1]))
for i, k in enumerate(ROWS):
    r = G[k][0]; y = np.load(os.path.join(T, r["key"] + ".npy"))
    ax[i, 0].plot(y[:1500], lw=.6)
    ax[i, 0].text(0.01, 0.8, f"{lab(k)} s{r['seed']}; media 1ª/2ª metà {y[:2500].mean():.3f}/{y[2500:].mean():.3f}",
                  transform=ax[i, 0].transAxes, fontsize=7, bbox=dict(fc="w", ec="none", alpha=.8))
    f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
    ax[i, 1].loglog(f[1:], P[1:], lw=.5)
ax[0, 0].set_title("attività media dei neuroni senza ingresso (ultimi 5.000 cicli, primi 1.500 mostrati)", fontsize=9)
ax[0, 1].set_title("spettro", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "mc_lunga_tracce.png"), dpi=95)
