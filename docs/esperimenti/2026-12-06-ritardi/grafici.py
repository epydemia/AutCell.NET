"""Esperimento 23: grafici e tabelle. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "ritardi/ritardi.jsonl"))]
NETS = ["prestazioni", "GA8 migliore"]
STRUCT = ["L1", "L2 ritardi", "L2 senza", "L3 ritardi", "L3 senza"]
COL = {"L1": "0.35", "L2 ritardi": "#d9730d", "L2 senza": "#f2b880", "L3 ritardi": "#2a6fdb", "L3 senza": "#9cc0f5"}
LS = {"L1": "-", "L2 ritardi": "-", "L2 senza": "--", "L3 ritardi": "-", "L3 senza": "--"}


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


D = collections.defaultdict(list)
for r in R: D[(r["nome"], r["struct"], r["c"])].append(r)
CS = sorted({r["c"] for r in R})


def m(rr, f):
    v = [f(r) for r in rr]; v = [x for x in v if x is not None]
    return float(np.mean(v)) if v else float("nan")


COLS = [("n", lambda r: 1), ("congel", lambda r: float(r["congelata"])), ("att", lambda r: r["act_riposo"]),
        ("EEGrip", lambda r: r["riposo"]["eeg"]), ("fpkrip", lambda r: r["riposo"].get("fpeak")), ("χ²", lambda r: r["chi2_riposo"]),
        ("S", perf), ("MC", lambda r: r["mc"]), ("λLyap", lambda r: r["lyap_carico"]), ("EEGcar", lambda r: r["eeg"]),
        ("fpkcar", lambda r: r["carico"].get("fpeak")), ("cv", lambda r: r["cv"])]
print("Esperimento 23. riposo = 8.000 cicli senza ingresso; car = sotto carico (compito base). χ² = sincronia (0 asincrona,")
print("1 tutti insieme), solo per reti non congelate. fpk = frequenza del picco (cicli⁻¹). S = prestazione composta.")
print("rete / struttura / c".ljust(30), " ".join(k.rjust(7) for k, _ in COLS))
for n in NETS:
    for s in STRUCT:
        for c in CS:
            rr = D.get((n, s, c))
            if not rr: continue
            print(f"{n} {s} c{c:g}".ljust(30), " ".join(f"{len(rr):7d}" if k == "n" else f"{m(rr, f):7.3f}" for k, f in COLS))

fig, ax = plt.subplots(2, 4, figsize=(19, 8))
for i, n in enumerate(NETS):
    for s in STRUCT:
        cs = [c for c in CS if (n, s, c) in D]
        if not cs: continue
        kw = dict(color=COL[s], ls=LS[s], marker="o", lw=2, label=s)
        ax[i, 0].plot(cs, [m(D[(n, s, c)], lambda r: r["mc"]) for c in cs], **kw)
        ax[i, 1].plot(cs, [m(D[(n, s, c)], lambda r: r["lyap_carico"]) for c in cs], **kw)
        ax[i, 2].plot(cs, [1 - m(D[(n, s, c)], lambda r: float(r["congelata"])) for c in cs], **kw)
        ax[i, 3].plot(cs, [m(D[(n, s, c)], lambda r: r["chi2_riposo"]) for c in cs], **kw)
    for a, t in zip(ax[i], ("memoria breve MC", "λ di Lyapunov sotto carico", "frazione di semi vivi a riposo", "sincronia χ² a riposo")):
        a.set_xscale("log", base=2); a.set_title(f"{n}: {t}", fontsize=10); a.grid(color="0.92")
        a.spines[["top", "right"]].set_visible(False)
    ax[i, 1].axhline(0, color="0.5", lw=1, ls=":")
ax[0, 0].legend(fontsize=8)
for a in ax[1]: a.set_xlabel("c (guadagno = g · √(26/K) · c)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_sintesi.png"), dpi=110)

# spettri a riposo: per ogni struttura, la c più bassa con la rete viva su tutti i semi
fig, ax = plt.subplots(1, 2, figsize=(15, 4.6))
print("\n== Spettri a riposo (media sui semi), struttura → c scelta, picco")
for i, n in enumerate(NETS):
    for s in STRUCT:
        alive = [c for c in CS if (n, s, c) in D and not any(r["congelata"] for r in D[(n, s, c)])]
        if not alive: continue
        c = alive[0]; P = []
        for r in D[(n, s, c)]:
            x = np.load(os.path.join(HERE, "ritardi/tracce", f"{r['key']}_riposo.npy")).astype(float)
            x = x - x.mean(); seg = x[: len(x) // 1000 * 1000].reshape(-1, 1000) * np.hanning(1000)
            P.append((np.abs(np.fft.rfft(seg, axis=1)) ** 2).mean(0))
        P = np.mean(P, 0); f = np.fft.rfftfreq(1000)
        ax[i].loglog(f[1:], P[1:], color=COL[s], ls=LS[s], lw=1.5, label=f"{s} (c {c:g})")
        print(f"  {n} {s} c{c:g}: picco a {f[1:][np.argmax(P[1:])]:.3f} cicli⁻¹")
    ax[i].set(title=f"{n}: spettro dell'attività media a riposo", xlabel="frequenza (cicli⁻¹)"); ax[i].legend(fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_spettri.png"), dpi=110)

# tracce a riposo, seme 0 (o il primo seme vivo): 300 cicli
SHOW = [("prestazioni", "L1", 2.0), ("prestazioni", "L2 senza", 2.0), ("prestazioni", "L2 ritardi", 4.0),
        ("prestazioni", "L3 senza", 4.0), ("prestazioni", "L3 ritardi", 4.0), ("GA8 migliore", "L1", 1.0)]
fig, ax = plt.subplots(len(SHOW), 2, figsize=(16, 2.0 * len(SHOW)), gridspec_kw=dict(width_ratios=(3, 1)))
print("\n== Tracce a riposo: ampiezza (dev. std dell'attività media) e autocorrelazione al periodo del picco")
for i, (n, s, c) in enumerate(SHOW):
    rr = [r for r in D[(n, s, c)] if not r["congelata"]]
    r = rr[0]; x = np.load(os.path.join(HERE, "ritardi/tracce", f"{r['key']}_riposo.npy")).astype(float)
    ax[i, 0].plot(x[-300:], color=COL[s], lw=1); ax[i, 0].set_ylabel(f"{s} c{c:g}\nseme {r['seed']}", fontsize=8)
    ax[i, 0].set_title(f"{n}, attività media a riposo, ultimi 300 cicli" if i == 0 or SHOW[i - 1][0] != n else "", fontsize=9)
    y = x - x.mean(); ac = np.correlate(y[-2000:], y[-2000:], "full")[1999:2060]; ac /= ac[0]
    ax[i, 1].plot(ac, color=COL[s]); ax[i, 1].axhline(0, color="0.6", lw=.8); ax[i, 1].set_title("autocorrelazione" if i == 0 else "", fontsize=9)
    print(f"  {n} {s} c{c:g} seme {r['seed']}: media {x.mean():.3f}, dev. std {x.std():.4f}, autocorr. a 5 cicli {ac[5]:+.2f}, a 50 cicli {ac[50]:+.2f}")
ax[-1, 0].set_xlabel("ciclo"); ax[-1, 1].set_xlabel("ritardo (cicli)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_tracce.png"), dpi=110)

# EEG sotto carico di L2 ritardi c2 (prestazioni): fondo vero o deriva? attività media durante il compito base
import glob
fig, ax = plt.subplots(2, 1, figsize=(15, 4.6), sharex=True)
print("\n== Sotto carico: attività media durante il compito base (seme 0)")
for a, (s, c) in zip(ax, (("L1", 1.0), ("L2 ritardi", 2.0))):
    f = [p for p in glob.glob(os.path.join(HERE, "ritardi/base", f"prestazioni_{s.replace(' ', '_')}_c{c}_s0", "tracce", "*.npy")) if not p.endswith("_th.npy")][0]
    x = np.load(f).astype(float); a.plot(x, color=COL[s], lw=.6); a.set_ylabel(f"{s} c{c:g}", fontsize=8)
    r = D[("prestazioni", s, c)][0]
    q = len(x) // 4
    print(f"  {s} c{c:g}: {len(x)} cicli, media per quarti {[round(float(x[i*q:(i+1)*q].mean()), 4) for i in range(4)]}, dev. std {x.std():.4f}, EEG {r['eeg']:.2f}, β {r['carico']['beta']:.2f}")
ax[0].set_title("prestazioni sotto carico: attività media (tracce del compito base, seme 0)", fontsize=9); ax[-1].set_xlabel("ciclo")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "ritardi_carico.png"), dpi=110)
