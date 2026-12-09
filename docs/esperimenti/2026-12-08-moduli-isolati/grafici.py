"""Esperimento 34: tabelle e grafici. Uso: python grafici.py > risultati.txt"""
import os, sys, json, glob, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../2026-12-07-ga-ritardi"))
import ga9

NOMI = ("moduli 50", "moduli 50 isolati", "moduli 50 taglio casuale")
ETI = {"moduli 50": "intatti", "moduli 50 isolati": "isolati", "moduli 50 taglio casuale": "taglio casuale"}
LETT = ("tutti", "veloce", "lenta")
SEEDS = (0, 1)
R = collections.defaultdict(dict)
for r in map(json.loads, open(os.path.join(HERE, "isolamento/isolamento.jsonl"))):
    R[(r["nome"], r["seed"])][r["task"]] = r


def view(rr, lett):
    """I record di un seme come li vede il lettore `lett` (tutti = lettore solito delle prove 31–33)."""
    out = {}
    for t, r in rr.items():
        x = dict(r)
        if lett != "tutti": x.update(r["per_modulo"][lett])
        out[t] = x
    return out


SC = {(n, l, s): ga9.seed_score(view(R[(n, s)], l)) for n in NOMI for l in LETT for s in SEEDS}


def peak(y):
    P = np.abs(np.fft.rfft(y - y.mean())) ** 2; f = np.fft.rfftfreq(len(y))
    c = np.convolve(P, np.ones(5), "same"); c[f < 0.005] = 0
    k = int(np.argmax(c)); return float(c[k] / P[1:].sum()), float(f[k])


print("Esperimento 34: moduli 50/50 a 32³, semi 0–1. Punteggio (S v2 + L)/2 per lettore.\n")
print(f"{'rete':16} {'lettore':8} {'(S+L)/2':>7} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5}   per seme")
for n in NOMI:
    for l in LETT:
        v = [SC[(n, l, s)] for s in SEEDS]
        m = lambda k: np.mean([x[3][k] for x in v])
        print(f"{ETI[n]:16} {l:8} {np.mean([x[0] for x in v]):7.3f} {np.mean([x[1] for x in v]):5.2f} {np.mean([x[2] for x in v]):5.2f} "
              f"{m('acc400'):5.2f} {m('wm'):5.2f} {m('ritmo'):5.2f}   " + " ".join(f"s{s} {x[0]:.3f}" for s, x in zip(SEEDS, v)))
    print()
print("Compito base, lettore 'tutti'")
for n in NOMI:
    b = [R[(n, s)]["base"] for s in SEEDS]
    print(f"{ETI[n]:16} MC300 {np.mean([x['mc300'] for x in b]):5.1f} C2 {np.mean([x['c2'] for x in b]):4.0f} "
          f"NARMA {np.mean([x['narma_nrmse'] for x in b]):.2f}  sinapsi azzerate {b[0].get('n_tagli', 0)}")
print("\nControllo: i moduli intatti, lettore 'tutti', ridanno la prova 32 (0,897 e 0,890):",
      " ".join(f"s{s} {SC[('moduli 50', 'tutti', s)][0]:.3f}" for s in SEEDS))
print("\nDifferenze dagli intatti, stesso seme e lettore")
for n in NOMI[1:]:
    for l in LETT:
        d = [SC[(n, l, s)][0] - SC[("moduli 50", l, s)][0] for s in SEEDS]
        print(f"{ETI[n]:16} {l:8} " + " ".join(f"{x:+.3f}" for x in d))
tr = sorted(glob.glob(os.path.join(HERE, "isolamento/tracce/*.npy")))
pk, drift = [], []
for f in tr:
    y = np.load(f); y = y.mean(1) if y.ndim > 1 else y
    q, fr = peak(y); pk.append(q); h = len(y) // 2
    if abs(y[:h].mean() - y[h:].mean()) > 0.5 * max(y.std(), 1e-9): drift.append(os.path.basename(f))
print(f"\nTracce: {len(tr)}; riga spettrale più forte {max(pk):.2f} della potenza; tracce con deriva: {drift}")
allr = [r for rr in R.values() for r in rr.values()]
print(f"neuroni letti fermi al massimo {max(r.get('frozen', 0) for r in allr):.3f}, vivi al minimo {min(r.get('alive', 1) for r in allr):.3f}, "
      f"EEG massimo {max(r['eeg'] for r in allr):.2f}")

# ------------------------------------------------------------------ grafico
fig, ax = plt.subplots(1, 4, figsize=(17, 4.3))
for k, (titolo, f) in enumerate((("(S v2 + L)/2", lambda x: x[0]), ("memoria breve S v2", lambda x: x[1]),
                                  ("memoria lunga L", lambda x: x[2]), ("ritmo", lambda x: x[3]["ritmo"]))):
    for i, l in enumerate(LETT):
        for j, n in enumerate(NOMI):
            v = [f(SC[(n, l, s)]) for s in SEEDS]
            xpos = i * 4 + j
            ax[k].bar(xpos, np.mean(v), color=f"C{j}", alpha=.6, label=ETI[n] if (i == 0 and k == 0) else None)
            ax[k].plot([xpos] * len(v), v, "k.", ms=4)
    ax[k].set_xticks([1, 5, 9]); ax[k].set_xticklabels(["lettore\ntutti", "solo\nveloce", "solo\nlenta"])
    ax[k].set_title(titolo, fontsize=10); ax[k].set_ylim(0.3 if k == 3 else 0.6, 1.0)
fig.legend(*ax[0].get_legend_handles_labels(), loc="upper right", fontsize=8, ncol=3)
fig.suptitle("Prova 34: moduli 50/50 a 32³, semi 0–1 (punti = semi)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "isolamento_sintesi.png"), dpi=110)
