"""Statistiche e grafici dell'esperimento 20 (legge lunghi/lunghi.jsonl, lunghi/tracce.npz e,
se c'è, controllo/controllo_hebb.jsonl)."""
import os, json
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
rs = [json.loads(l) for l in open(os.path.join(HERE, "lunghi", "lunghi.jsonl"))]
TR = np.load(os.path.join(HERE, "lunghi", "tracce.npz"))
D = defaultdict(list)
for r in rs: D[(r["nome"], r["task"])].append(r)
NETS = ["prestazioni", "ritmo", "EEG sotto carico", "α 0,1–1", "α 0,03–1"]
GEN = {n: D[(n, "base")][0]["genes"] for n in NETS}
lab = lambda n: (f"{n} (g {GEN[n]['gain']:.2f}, inh {GEN[n]['inh']:.2f}, "
                 + (f"α {GEN[n]['alpha']:.2f})" if GEN[n]["ratio"] >= 0.9 else f"α {GEN[n]['alpha'] * GEN[n]['ratio']:g}–1)"))
WS = ["25", "50", "100", "200", "400", "800"]
BINS_WM = list(D[(NETS[0], "memoria")][0]["wm_acc_bins"])
BINS_CX = list(D[(NETS[0], "contesto")][0]["ctx_acc_bins"])
M = lambda v: float(np.mean(v))
S = lambda v: float(np.std(v))
ms = lambda v: f"{M(v):.2f} ± {S(v):.2f}"

print("Reti (16³, 4 semi, nessun talamo):")
for n in NETS: print("  " + lab(n))

print("\n## Compiti di sempre (run \"base\", 10.000 cicli)\n")
print("| rete | MC | QC | XC | NARMA-10 | λ sotto carico | EEG v4 |\n|---|---|---|---|---|---|---|")
for n in NETS:
    b = D[(n, "base")]
    print(f"| {n} | {ms([r['mc'] for r in b])} | {ms([r['qc'] for r in b])} | {ms([r['xc'] for r in b])} | "
          f"{ms([r['narma'] for r in b])} | {M([r['lyap_carico'] for r in b]):+.3f} | {ms([r['eeg'] for r in b])} |")

print("\n## Accumulo: r² della differenza di clic negli ultimi W cicli (controllo tra parentesi)\n")
print("| rete | " + " | ".join(f"W {w}" for w in WS) + " |\n|---|" + "---|" * len(WS))
for n in NETS:
    a = D[(n, "accumulo")]
    print(f"| {n} | " + " | ".join(f"{M([r['acc_r2'][w] for r in a]):.2f} ({M([r['controllo']['acc_r2'][w] for r in a]):.2f})" for w in WS) + " |")
print("\nAccuratezza bilanciata del segno (caso 0,5):")
for n in NETS:
    a = D[(n, "accumulo")]
    print(f"  {n}: " + ", ".join(f"W {w} {M([r['acc_sign'][w] for r in a]):.2f}" for w in WS))

print("\n## Memoria di lavoro: accuratezza bilanciata per cicli dal simbolo (caso 0,25; controllo tra parentesi)\n")
print("| rete | totale | " + " | ".join(BINS_WM) + " |\n|---|---|" + "---|" * len(BINS_WM))
for n in NETS:
    w = D[(n, "memoria")]
    print(f"| {n} | {ms([r['wm_acc'] for r in w])} ({M([r['controllo']['wm_acc'] for r in w]):.2f}) | "
          + " | ".join(f"{M([r['wm_acc_bins'][b] for r in w]):.2f}" for b in BINS_WM) + " |")

print("\n## Ritmo: aggancio di fase R con il battito / nel silenzio (controllo nel silenzio tra parentesi)\n")
print("| rete | P 20 | P 60 | P 200 |\n|---|---|---|---|")
for n in NETS:
    cells = []
    for P in ("20", "60", "200"):
        q = D[(n, "ritmo" + P)]
        cells.append(f"{M([r['rhythm_R_on'] for r in q]):.2f} / **{M([r['rhythm_R_off'] for r in q]):.2f}** ± {S([r['rhythm_R_off'] for r in q]):.2f} "
                     f"({M([r['controllo']['rhythm_R_off'] for r in q]):.2f})")
    print(f"| {n} | " + " | ".join(cells) + " |")

print("\n## Contesto nascosto: accuratezza bilanciata per cicli dal cambio (caso 0,5; controllo tra parentesi)\n")
print("| rete | totale | " + " | ".join(BINS_CX) + " |\n|---|---|" + "---|" * len(BINS_CX))
for n in NETS:
    c = D[(n, "contesto")]
    print(f"| {n} | {ms([r['ctx_acc'] for r in c])} ({M([r['controllo']['ctx_acc'] for r in c]):.2f}) | "
          + " | ".join(f"{M([r['ctx_acc_bins'][b] for r in c]):.2f}" for b in BINS_CX) + " |")

TASKS = ["base", "accumulo", "memoria", "ritmo20", "ritmo60", "ritmo200", "contesto"]
print("\n## EEG v4 durante ogni compito (media sui 4 semi; tra parentesi i semi con EEG ≥ 0,7)\n")
print("| rete | " + " | ".join(TASKS) + " |\n|---|" + "---|" * len(TASKS))
for n in NETS:
    print(f"| {n} | " + " | ".join(f"{M([r['eeg'] for r in D[(n, t)]]):.2f} ({sum(r['eeg'] >= 0.7 for r in D[(n, t)])})" for t in TASKS) + " |")

# punteggio riassuntivo dei compiti lunghi: media di r² accumulo W 400, memoria 200–700, ritmo nel silenzio, contesto (riportati a 0–1)
def lungo(n, s):
    g = lambda t: [r for r in D[(n, t)] if r["seed"] == s][0]
    wm = np.mean([g("memoria")["wm_acc_bins"][b] for b in ("200-400", "400-700")])
    return np.mean([g("accumulo")["acc_r2"]["400"], (wm - 0.25) / 0.75, np.mean([g(f"ritmo{P}")["rhythm_R_off"] for P in ("20", "60", "200")]),
                    (g("contesto")["ctx_acc"] - 0.5) / 0.5])
print("\nPunteggio dei compiti lunghi (0 = caso, 1 = perfetto; media di accumulo W 400, memoria a 200–700 cicli,")
print("ritmo nel silenzio, contesto) contro la memoria lineare MC:")
for n in NETS:
    print(f"  {n}: lunghi {M([lungo(n, s) for s in range(4)]):.2f}, MC {M([r['mc'] for r in D[(n, 'base')]]):.1f}")

CH = os.path.join(HERE, "controllo", "controllo_hebb.jsonl")
if os.path.exists(CH):
    ch = [json.loads(l) for l in open(CH)]
    print("\n## Controllo: pesi congelati dopo 5.000 cicli di riscaldamento (seme 0)\n")
    print("| rete | compito | Hebb acceso | pesi congelati |\n|---|---|---|---|")
    def val(r):
        if r["task"] == "memoria": return "acc. " + ", ".join(f"{b} {r['wm_acc_bins'][b]:.2f}" for b in BINS_WM)
        if r["task"] == "accumulo": return "r² " + ", ".join(f"W {w} {r['acc_r2'][w]:.2f}" for w in ("25", "100", "400", "800"))
        return f"R con battito {r['rhythm_R_on']:.2f}, nel silenzio {r['rhythm_R_off']:.2f}"
    for n in ("prestazioni", "α 0,1–1"):
        for t in ("memoria", "accumulo", "ritmo60"):
            v = {r["cond"]: r for r in ch if r["nome"] == n and r["task"] == t}
            if len(v) == 2: print(f"| {n} | {t} | {val(v['hebb'])} | {val(v['congelati'])} |")

# --- grafici ------------------------------------------------------------------------------------
cols = dict(zip(NETS, ["#1f77b4", "#ff7f0e", "#d62728", "#2ca02c", "#9467bd"]))
fig, ax = plt.subplots(1, 4, figsize=(21, 4.8))
for n in NETS:
    a = D[(n, "accumulo")]; x = [int(w) for w in WS]
    ax[0].plot(x, [M([r["acc_r2"][w] for r in a]) for w in WS], "o-", color=cols[n], label=n)
    ax[0].plot(x, [M([r["controllo"]["acc_r2"][w] for r in a]) for w in WS], ":", color=cols[n], lw=.8)
    w = D[(n, "memoria")]; xb = [np.mean([int(v) for v in b.split("-")]) for b in BINS_WM]
    ax[1].plot(xb, [M([r["wm_acc_bins"][b] for r in w]) for b in BINS_WM], "o-", color=cols[n])
    ax[2].plot([20, 60, 200], [M([r["rhythm_R_off"] for r in D[(n, f"ritmo{P}")]]) for P in (20, 60, 200)], "o-", color=cols[n])
    ax[2].plot([20, 60, 200], [M([r["controllo"]["rhythm_R_off"] for r in D[(n, f"ritmo{P}")]]) for P in (20, 60, 200)], ":", color=cols[n], lw=.8)
    c = D[(n, "contesto")]; xc = [np.mean([int(v) for v in b.split("-")]) for b in BINS_CX]
    ax[3].plot(xc, [M([r["ctx_acc_bins"][b] for r in c]) for b in BINS_CX], "o-", color=cols[n])
ax[0].set(xscale="log", xlabel="finestra W (cicli)", ylabel="r²", title="Accumulo di clic (punteggiato: controllo)", ylim=(-.03, 1.03))
ax[1].axhline(.25, color="gray", ls="--", lw=.8)
ax[1].set(xlabel="cicli dal simbolo", ylabel="accuratezza bilanciata", title="Memoria di lavoro (tratteggio: caso)", ylim=(0, 1.03))
ax[2].set(xscale="log", xlabel="periodo P (cicli)", ylabel="aggancio di fase R", title="Ritmo nel silenzio (punteggiato: controllo)", ylim=(-.03, 1.03))
ax[3].axhline(.5, color="gray", ls="--", lw=.8)
ax[3].set(xlabel="cicli dal cambio di regime", ylabel="accuratezza bilanciata", title="Contesto nascosto (tratteggio: caso)", ylim=(.3, 1.0))
ax[0].legend(fontsize=8)
for a, t in ((ax[0], [25, 50, 100, 200, 400, 800]), (ax[2], [20, 60, 200])):
    a.set_xticks(t); a.set_xticklabels([str(v) for v in t]); a.minorticks_off()
for a in ax: a.grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "lunghi_sintesi.png"), dpi=100)

fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
for n in NETS:
    for s in range(4):
        ax[0].scatter(M([r["mc"] for r in D[(n, "base")] if r["seed"] == s]), lungo(n, s), color=cols[n], s=30, label=n if s == 0 else None)
        ax[1].scatter(np.mean([r["eeg"] for t in TASKS for r in D[(n, t)] if r["seed"] == s]), lungo(n, s), color=cols[n], s=30)
ax[0].set(xlabel="MC (memoria lineare, compiti di sempre)", ylabel="punteggio dei compiti lunghi", title="Memoria breve contro memoria lunga")
ax[1].set(xlabel="EEG v4 medio durante i compiti", ylabel="punteggio dei compiti lunghi", title="EEG come conseguenza?")
ax[0].legend(fontsize=8)
for a in ax: a.grid(alpha=.3)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "lunghi_eeg.png"), dpi=100)


def welch(x, n=512):
    x = x - x.mean(); segs = [x[i:i + n] for i in range(0, len(x) - n + 1, n // 2)]
    w = np.hanning(n); Pw = np.mean([np.abs(np.fft.rfft(s * w)) ** 2 for s in segs], axis=0)
    return np.fft.rfftfreq(n), Pw


picks = [(n, t) for n in ("prestazioni", "α 0,1–1", "EEG sotto carico") for t in ("memoria", "ritmo60")]
fig, axs = plt.subplots(len(picks), 2, figsize=(15, 2.2 * len(picks)), gridspec_kw=dict(width_ratios=[3, 1]))
for (n, t), (a0, a1) in zip(picks, axs):
    r = [r for r in D[(n, t)] if r["seed"] == 0][0]; x = TR[r["key"]].astype(float)
    a0.plot(x, lw=.4)
    a0.set_title(f"{lab(n)}, {t}, seme 0: media {x.mean():.3f}, CV {r['cv']:.4f}, EEG {r['eeg']:.2f} (β {r['bianco']['beta'] or 0:+.2f})", fontsize=8)
    f, Pw = welch(x); a1.loglog(f[1:], Pw[1:], lw=.8)
axs[-1][1].set_xlabel("cicli⁻¹")
plt.tight_layout(); plt.savefig(os.path.join(HERE, "lunghi_tracce.png"), dpi=90)
