"""Esperimento 51 (mappa di k con la normalizzazione): tabelle, tracce, grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt      (legge mappa_k/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("GA10_BACKEND", "numpy")
import mappa_k as M

OUT = os.path.join(HERE, "mappa_k")
RUNS = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
by = {}
for r in RUNS:
    by.setdefault((r["nome"], r["seed"]), {})[r["task"]] = r
SEMI = M.SEMI
NORM = [n for n in M.RETI if n.startswith("norm.")]
KS = np.array(M.KS)


def sc(n, s):
    return M.score(by[(n, s)])


def peak(x):
    y = np.asarray(x, float) - np.mean(x)
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    return float(P.max() / max(P.sum(), 1e-30))


print("Esperimento 51: mappa di k con la normalizzazione, 32³, semi 2–9 (Kaggle, JAX, 2 × T4)")
print(f"Versione: {RUNS[0]['versione']}\nHardware: {RUNS[0]['hardware']}\n")
M.tabella(OUT)

print("\nPer seme, MC300 (compito base):")
for n in M.RETI:
    print(f"  {n:20s}", " ".join(f"s{s} {by[(n, s)]['base']['mc300']:5.1f}" for s in SEMI))

print("\nMemoria di lavoro per distanza (media sugli 8 semi, compito memoria):")
bins = list(next(r for r in RUNS if r["task"] == "memoria")["wm_acc_bins"])
print(f"  {'rete':20s} " + " ".join(f"{b:>8s}" for b in bins))
for n in M.RETI:
    print(f"  {n:20s} " + " ".join(f"{np.mean([by[(n, s)]['memoria']['wm_acc_bins'][b] for s in SEMI]):8.3f}" for b in bins))

print("\nRiposo (15.000 cicli senza ingresso): m, attività, cv (massimo sui semi)")
for n in M.RETI:
    rr = [by[(n, s)]["riposo"] for s in SEMI]
    print(f"  {n:20s} m {np.mean([r['m'] for r in rr]):.3f}, attività {np.mean([r['act'] for r in rr]):.3f}, "
          f"cv max {max(r['cv'] for r in rr):.1e}, congelati max {max(r['frozen'] for r in rr):.3f}")

print("\nTracce (attività media del cubo, 5 compiti × 8 semi per rete): media, dev. std, riga spettrale massima,"
      " deriva (|metà 2 − metà 1| / dev. std), vivi, congelati")
for n in M.RETI:
    gk = by[(n, SEMI[0])]["base"]["gk"]
    mu, sd, pk, dr = [], [], [], []
    for s in SEMI:
        for t in M.TASKS:
            f = os.path.join(OUT, "tracce", f"{gk}_s{s}_{t}.npy")
            if not os.path.exists(f): continue
            x = np.load(f).astype(float); h = len(x) // 2
            mu.append(x.mean()); sd.append(x.std())
            if t != "riposo":
                pk.append(peak(x)); dr.append(abs(x[h:].mean() - x[:h].mean()) / max(x.std(), 1e-12))
    rr = [by[(n, s)][t] for s in SEMI for t in M.TASKS]
    print(f"  {n:20s} {len(mu)} tracce, media {min(mu):.3f}–{max(mu):.3f}, dev. std {np.median(sd):.1e}, "
          f"picco max {max(pk):.2f}, deriva max {max(dr):.2f}, vivi min {min(r.get('alive', 1) for r in rr):.3f}, "
          f"congelati max {max(r.get('frozen', 0) for r in rr):.3f}")
print("\nOscillazione propria (compito base): quota della riga spettrale più forte @ periodo in cicli, e punteggio del seme")
osc = {}
for n in M.RETI:
    gk = by[(n, SEMI[0])]["base"]["gk"]; row = []
    for s in SEMI:
        x = np.load(os.path.join(OUT, "tracce", f"{gk}_s{s}_base.npy")).astype(float)
        y = x - x.mean(); P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0; i = int(P.argmax())
        osc[(n, s)] = P.max() / P.sum(); row.append(f"s{s} {osc[(n, s)]:.2f}@{len(x) / i:.0f} ({sc(n, s)[0]:.3f})")
    print(f"  {n:20s}", "  ".join(row))
for n in ("baseline 6", "k 1,03 senza norm."):
    con = [sc(n, s)[0] for s in SEMI if osc[(n, s)] > 0.2]; sen = [sc(n, s)[0] for s in SEMI if osc[(n, s)] <= 0.2]
    print(f"  {n}: semi con oscillazione (riga > 0,2) {len(con)}, punteggio medio {np.mean(con):.3f}; senza {len(sen)}, {np.mean(sen):.3f}")
e = np.array([r.get("eeg", 0) for r in RUNS])
print(f"\nEEG: massimo {e.max():.2f} su {len(RUNS)} run; ritmo v2 > 0,1 in "
      f"{sum(1 for r in RUNS if r['task'] == 'ritmo60' and r.get('rhythm_R_off_v2', 0) > 0.1)} run su "
      f"{sum(1 for r in RUNS if r['task'] == 'ritmo60')}")

# grafico
fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
REF = (("baseline 6", "#c0392b", ":"), ("k 1,03 senza norm.", "#888888", "--"))
v = np.array([[sc(n, s)[0] for s in SEMI] for n in NORM])
mc = np.array([[by[(n, s)]["base"]["mc300"] for s in SEMI] for n in NORM])
for a, Y, yl, f in ((ax[0, 0], v, "(S v2 + L)/2", lambda n, s: sc(n, s)[0]),
                    (ax[0, 1], mc, "MC300 (memoria breve)", lambda n, s: by[(n, s)]["base"]["mc300"])):
    for j in range(len(SEMI)):
        a.plot(KS + (j - 3.5) * 0.002, Y[:, j], "o", ms=3, color="#9db4c0")
    a.errorbar(KS, Y.mean(1), yerr=Y.std(1), fmt="o-", color="#1f6f8b", lw=2, capsize=3, label="normalizzazione, media ± dev. std")
    for n, col, ls in REF:
        a.axhline(np.mean([f(n, s) for s in SEMI]), color=col, ls=ls, lw=1.2, label=n)
    a.set_xticks(KS); a.set_xlabel("guadagno ricorrente k"); a.set_ylabel(yl)
    a.legend(frameon=False, fontsize=8)
ax[0, 0].set_title("punteggio: piatto da k 1,03 a 1,12"); ax[0, 0].set_ylim(0.70, 0.80)
ax[0, 1].set_title("MC300: sale di ~3 ogni 0,03 di k")
a = ax[1, 0]
for n, col, mk in (("baseline 6", "#c0392b", "D"), ("norm., k 1,03", "#1f6f8b", "o"),
                   ("norm., k 1,09", "#27ae60", "s"), ("norm., k 1,12", "#8e44ad", "^")):
    a.plot(SEMI, [sc(n, s)[0] for s in SEMI], mk + "-", color=col, lw=1.5, ms=5, label=n)
a.set_xticks(SEMI); a.set_xlabel("seme (mai visto dal GA)"); a.set_ylabel("(S v2 + L)/2")
a.set_title("per seme"); a.legend(frameon=False, fontsize=8)
a = ax[1, 1]
for key, lab, col, mk in (("acc400", "accumulo (acc)", "#1f6f8b", "o"), ("wm", "memoria di lavoro", "#e67e22", "s")):
    a.plot(KS, [np.mean([sc(n, s)[3][key] for s in SEMI]) for n in NORM], mk + "-", color=col, lw=1.5, label=lab + ", norm.")
    a.axhline(np.mean([sc("baseline 6", s)[3][key] for s in SEMI]), color=col, ls=":", lw=1.2, label=lab + ", baseline 6")
a.set_xticks(KS); a.set_xlabel("guadagno ricorrente k"); a.set_ylabel("accuratezza"); a.set_ylim(0.85, 1.0)
a.set_title("compiti di capacità"); a.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "mappa_k_sintesi.png"), dpi=120)
