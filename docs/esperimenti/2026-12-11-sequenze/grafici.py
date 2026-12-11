"""Esperimento 50 (sequenze dal premio): tabelle, tracce, grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt      (legge seq16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sequenze as S

OUT = os.path.join(HERE, "seq16")
RUNS = [json.loads(l) for l in open(os.path.join(OUT, "run.jsonl"))]
CONDS = list(S.CONDS)
by = {n: sorted([r for r in RUNS if r["nome"] == n], key=lambda r: r["seed"]) for n in CONDS}
COL = {"secondo": "#27ae60", "primo": "#e67e22", "XOR": "#1f6f8b", "XOR, nessun decadimento": "#8e44ad",
       "XOR, pausa 60": "#c0392b"}


def peak(x):
    y = np.asarray(x, float) - np.mean(x)
    P = np.abs(np.fft.rfft(y)) ** 2; P[0] = 0
    i = int(P.argmax())
    return float(P.max() / max(P.sum(), 1e-30)), len(x) / max(i, 1)


print("Esperimento 50: sequenze di due stimoli dal premio, 16³, baseline 6, uscita plastica")
print(f"Versione: {RUNS[0]['versione']}\nHardware: {RUNS[0]['hardware']}\n")
S.tabella(OUT)

print("\nUltime 50 prove per sequenza, per seme (risposta giusta: secondo X se AA, BA; primo X se AA, AB; XOR X se AA, BB)")
for n in CONDS:
    for r in by[n]:
        ps = r["per_sequenza"]
        print(f"  {n:24s} s{r['seed']}: " + "  ".join(f"{q} {ps[q]:.2f}" for q in S.SEQ)
              + f"   ultime 200 {r['ultime_200']:.2f}, cancello aperto {r['frazione_decadimento']:.1%}, |W| {r['norma_W'][-1]:.1f}")

print("\nLettore ideale (400 sequenze senza apprendimento, fuori campione): media sui semi [min–max]")
print(f"  {'condizione':16s} {'regola':8s} {'acc':>5s} {'d′ ridge':>18s} {'d′ differenza delle medie':>28s}")
for n in CONDS:
    le = [r["lettore"] for r in by[n] if r["lettore"]]
    if not le: continue
    for k in S.REGOLE:
        a = [l[k]["acc"] for l in le]; d = [l[k]["dprime"] for l in le]; m = [l[k]["dprime_medie"] for l in le]
        print(f"  {n:16s} {k:8s} {np.mean(a):5.2f} {np.mean(d):8.0f} [{min(d):.0f}–{max(d):.0f}] "
              f"{np.mean(m):10.1f} [{min(m):.1f}–{max(m):.1f}]")

print("\nRisposta per sequenza (media sui semi, ultime 50): quanto spesso dice X")
for n in CONDS:
    f = S.REGOLE[S.cond(n)["regola"]]
    px = {q: np.mean([r["per_sequenza"][q] if f(q) == "X" else 1 - r["per_sequenza"][q] for r in by[n]]) for q in S.SEQ}
    print(f"  {n:24s} " + "  ".join(f"{q} {px[q]:.2f}" for q in S.SEQ))

print("\nTracce (attività media del cubo, ultimi 20.000 cicli): media, dev. std, riga spettrale massima @ periodo,"
      " deriva (|metà 2 − metà 1| / dev. std), vivi")
for n in CONDS:
    for r in by[n]:
        name = "".join(ch if ch.isalnum() else "_" for ch in n)[:80]
        x = np.load(os.path.join(OUT, "tracce", f"{name}_s{r['seed']}.npy")).astype(float); h = len(x) // 2
        p, per = peak(x)
        print(f"  {n:24s} s{r['seed']}: media {x.mean():.3f}, dev. std {x.std():.1e}, riga {p:.2f} @ {per:.0f} cicli, "
              f"deriva {abs(x[h:].mean() - x[:h].mean()) / max(x.std(), 1e-12):.2f}, vivi {r['alive']:.3f}")

# grafico
fig, ax = plt.subplots(2, 2, figsize=(12, 8.5))
a = ax[0, 0]
xb = (np.arange(len(by[CONDS[0]][0]["acc"])) + 1) * S.BLK
for n in CONDS:
    a.plot(xb, np.mean([r["acc"] for r in by[n]], 0), "-", color=COL[n], lw=1.8, label=n)
a.axhline(0.5, color="#888", lw=1, ls=":"); a.set_ylim(0.3, 1.02)
a.set_xlabel("prova"); a.set_ylabel("risposte giuste (blocchi di 50, media su 6 semi)")
a.set_title("si impara solo la regola del secondo stimolo"); a.legend(frameon=False, fontsize=8, loc="center right")
a = ax[0, 1]
for r in by["primo"]:
    a.plot(xb, r["acc"], "-", lw=1.2, label=f"seme {r['seed']}")
a.axhline(0.5, color="#888", lw=1, ls=":"); a.set_ylim(0, 1.02)
a.set_xlabel("prova"); a.set_ylabel("risposte giuste (blocchi di 50)")
a.set_title("regola del primo stimolo, per seme"); a.legend(frameon=False, fontsize=7, ncol=2)
a = ax[1, 0]
le = [r["lettore"] for n in ("XOR", "XOR, pausa 60") for r in by[n]]
xs = np.arange(3); w = 0.38
for j, (key, lab, col) in enumerate((("dprime_medie", "differenza delle medie", "#1f6f8b"), ("dprime", "ridge (ottimo lineare)", "#9db4c0"))):
    v = [np.mean([abs(l[k][key]) for l in le]) for k in S.REGOLE]
    a.bar(xs + (j - 0.5) * w, np.maximum(v, 0.1), w, color=col, label=lab)
a.set_yscale("log"); a.set_xticks(xs); a.set_xticklabels(["secondo", "primo", "XOR"])
a.set_ylabel("d′ fuori campione (scala log)"); a.set_title("lettore ideale: l'informazione c'è, ma in direzioni deboli")
a.legend(frameon=False, fontsize=8)
a = ax[1, 1]
M = np.array([[np.mean([r["per_sequenza"][q] for r in by[n]]) for q in S.SEQ] for n in CONDS])
im = a.imshow(M, vmin=0, vmax=1, cmap="RdBu", aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        a.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8, color="white" if abs(M[i, j] - 0.5) > 0.35 else "black")
a.set_xticks(range(4)); a.set_xticklabels(S.SEQ); a.set_yticks(range(len(CONDS))); a.set_yticklabels(CONDS, fontsize=8)
a.set_title("risposte giuste per sequenza (ultime 50)"); fig.colorbar(im, ax=a, fraction=0.04)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "sequenze_sintesi.png"), dpi=120)
