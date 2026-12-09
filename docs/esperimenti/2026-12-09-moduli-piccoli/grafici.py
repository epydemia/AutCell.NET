"""Esperimento 35: tabelle e grafici. Uso: python grafici.py > risultati.txt
Riferimento "moduli 50" (2 lastre) a 32³, semi 0–1: prova 32 (scala.jsonl)."""
import os, sys, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
P32 = os.path.join(HERE, "../2026-12-08-moduli-scala")
sys.path.insert(0, os.path.join(HERE, "../2026-12-07-ga-ritardi"))
import ga9

ORDER = ["moduli 50", "lastre 4", "blocchi 16", "blocchi 8"]
ETI = {"moduli 50": "2 lastre (baseline 5)", "lastre 4": "4 lastre", "blocchi 16": "8 cubi 16³", "blocchi 8": "64 cubi 8³"}
CONTATTO = {"moduli 50": 0.043, "lastre 4": 0.087, "blocchi 16": 0.119, "blocchi 8": 0.219}   # moduli.py --contatti
SEEDS = (0, 1)
R, TR = collections.defaultdict(dict), {}
for r in map(json.loads, open(os.path.join(P32, "scala/scala.jsonl"))):
    if r["lato"] == 32 and r["nome"] == "moduli 50":
        R[(r["nome"], r["seed"])][r["task"]] = r
        TR[(r["nome"], r["seed"], r["task"])] = os.path.join(P32, "scala/tracce", f"moduli50_32_s{r['seed']}_{r['task']}.npy")
for r in map(json.loads, open(os.path.join(HERE, "moduli/moduli.jsonl"))):
    R[(r["nome"], r["seed"])][r["task"]] = r
    TR[(r["nome"], r["seed"], r["task"])] = os.path.join(HERE, "moduli/tracce", f"{r['nome'].replace(' ', '')}_32_s{r['seed']}_{r['task']}.npy")
SC = {(n, s): ga9.seed_score(R[(n, s)]) for n in ORDER for s in SEEDS if len(R[(n, s)]) == 4}


def peak(y):
    P = np.abs(np.fft.rfft(y - y.mean())) ** 2; f = np.fft.rfftfreq(len(y))
    c = np.convolve(P, np.ones(5), "same"); c[f < 0.005] = 0
    k = int(np.argmax(c)); return float(c[k] / P[1:].sum()), float(f[k])


print("Esperimento 35: moduli più piccoli e numerosi, 50% veloci, 32³, semi 0–1\n")
print(f"{'rete':22} {'contatto':>8} {'(S+L)/2':>7} {'min':>6} {'S2':>5} {'L':>5} {'acc':>5} {'wm':>5} {'ritmo':>5} {'MC300':>6} {'C2':>5} {'NARMA':>5} {'picco':>5}   per seme")
for n in ORDER:
    v = [SC[(n, s)] for s in SEEDS if (n, s) in SC]
    if not v: continue
    b = [R[(n, s)]["base"] for s in SEEDS]
    m = lambda k: np.mean([x[3][k] for x in v])
    pk = max(peak(np.load(TR[(n, s, t)]))[0] for s in SEEDS for t in ("base", "memoria"))
    print(f"{ETI[n]:22} {CONTATTO[n]:8.3f} {np.mean([x[0] for x in v]):7.3f} {min(x[0] for x in v):6.3f} {np.mean([x[1] for x in v]):5.2f} "
          f"{np.mean([x[2] for x in v]):5.2f} {m('acc400'):5.2f} {m('wm'):5.2f} {m('ritmo'):5.2f} {np.mean([x['mc300'] for x in b]):6.1f} "
          f"{np.mean([x['c2'] for x in b]):5.0f} {np.mean([x['narma_nrmse'] for x in b]):5.2f} {pk:5.2f}   "
          + " ".join(f"s{s} {SC[(n, s)][0]:.3f}" for s in SEEDS))
print("\ncontatto = quota delle coppie di vicini locali (26) fra un neurone veloce e uno lento")
print("picco = quota massima della potenza in una riga spettrale (tracce base e memoria)")
print("\nDifferenze dalle 2 lastre, stesso seme")
for n in ORDER[1:]:
    print(f"{ETI[n]:22} " + " ".join(f"{SC[(n, s)][0] - SC[('moduli 50', s)][0]:+.3f}" for s in SEEDS))
new = [(n, s, t) for (n, s, t) in TR if n != "moduli 50"]
drift = []
for k in new:
    y = np.load(TR[k]); h = len(y) // 2
    if abs(y[:h].mean() - y[h:].mean()) > 0.5 * max(y.std(), 1e-9): drift.append(k)
print(f"\nrighe spettrali sopra 0,3 nei run nuovi: {[(k, round(peak(np.load(TR[k]))[0], 2)) for k in new if peak(np.load(TR[k]))[0] > 0.3]}")
print(f"tracce nuove con deriva: {drift}")
rr = [R[(n, s)][t] for (n, s, t) in new]
print(f"neuroni letti fermi al massimo {max(r.get('frozen', 0) for r in rr):.3f}, vivi al minimo {min(r.get('alive', 1) for r in rr):.3f}, EEG massimo {max(r['eeg'] for r in rr):.2f}")

fig, ax = plt.subplots(1, 3, figsize=(15, 4.3))
for i, n in enumerate(ORDER):
    v = [SC[(n, s)] for s in SEEDS if (n, s) in SC]
    for k, f in enumerate((lambda x: x[0], lambda x: x[1], lambda x: x[2])):
        ax[k].bar(i, np.mean([f(x) for x in v]), color=f"C{i}", alpha=.6)
        ax[k].plot([i] * len(v), [f(x) for x in v], "k.", ms=5)
for k, t in enumerate(("(S v2 + L)/2", "memoria breve S v2", "memoria lunga L")):
    ax[k].set_xticks(range(len(ORDER))); ax[k].set_xticklabels([f"{ETI[n]}\ncontatto {CONTATTO[n]:.0%}" for n in ORDER], fontsize=8)
    ax[k].set_title(t, fontsize=10); ax[k].set_ylim(0.75, 0.97)
fig.suptitle("Prova 35: stessa quota di neuroni veloci (50%), moduli di forma e numero diversi; 32³, semi 0–1 (punti = semi)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "moduli_sintesi.png"), dpi=110)
