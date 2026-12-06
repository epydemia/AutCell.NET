"""Esperimento 25: tabelle e grafici. Uso: python grafici.py > risultati.txt"""
import os, json, collections
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "sequenze/sequenze.jsonl"))]
NETS = ("prestazioni", "prestazioni α 0,91", "prestazioni η 0,5", "GA8 migliore", "α 0,1–1", "α 0,1–1 32³")
BINS = ("0-50", "50-150", "150-300")
G = collections.defaultdict(list)
for r in R:
    G[(r["nome"], r["task"])].append(r)


def m(rs, f):
    return float(np.mean([f(r) for r in rs]))


print("Esperimento 25: compiti di sequenza a 1 livello (medie sui semi; controllo = stati spostati di T/2)\n")
print("== Ordine: 4 simboli in ordine casuale, poi pausa 150–300 cicli; il lettore dice quale simbolo era in ogni posizione (caso 0,25)")
print(f"{'rete':22} {'compito':9} {'semi':>4} {'acc':>5} {'ctl':>5}   pos1  pos2  pos3  pos4   " +
      "  ".join(b.rjust(7) for b in BINS) + "   acc per seme          EEG per seme")
for n in NETS:
    for t in ("ordine10", "ordine40"):
        rs = G[(n, t)]
        pos = [m(rs, lambda r: r["ord_acc_pos"][i]) for i in range(4)]
        b = [m(rs, lambda r: r["ord_acc_bins"][k]) for k in BINS]
        print(f"{n:22} {t:9} {len(rs):4d} {m(rs, lambda r: r['ord_acc']):5.2f} {m(rs, lambda r: r['controllo']['ord_acc']):5.2f}  "
              + " ".join(f"{p:5.2f}" for p in pos) + "   " + "  ".join(f"{x:7.2f}" for x in b)
              + "   " + " ".join(f"{r['ord_acc']:.2f}" for r in rs) + "   " + " ".join(f"{r['eeg']:.2f}" for r in rs))
print("\n== Secondo ordine: A B A C con intervalli irregolari; dopo A il lettore deve dire B o C (caso 0,5)")
print(f"{'rete':22} {'compito':10} {'semi':>4} {'2° ordine':>9} {'ctl':>5} {'successivo':>10} {'ctl':>5}   2° ordine per seme      EEG max")
for n in NETS:
    for t in ("secondo30", "secondo100"):
        rs = G[(n, t)]
        print(f"{n:22} {t:10} {len(rs):4d} {m(rs, lambda r: r['seq2_acc']):9.3f} {m(rs, lambda r: r['controllo']['seq2_acc']):5.2f} "
              f"{m(rs, lambda r: r['seq_next_acc']):10.3f} {m(rs, lambda r: r['controllo']['seq_next_acc']):5.2f}   "
              + " ".join(f"{r['seq2_acc']:.3f}" for r in rs) + f"   {max(r['eeg'] for r in rs):.2f}")
fr = [r for r in R if r.get("frozen", 0) > 0 or r.get("alive", 1) < 1]
print(f"\nrun con neuroni letti fermi o neuroni morti: {len(fr)}")
print("EEG > 0,5:", ", ".join(f"{r['nome']} {r['task']} s{r['seed']} ({r['eeg']:.2f}, picco {r['bianco']['fpeak']:.3f} cicli⁻¹, cv {r['cv']:.3f})"
                             for r in R if r["eeg"] > 0.5))

# ------------------------------------------------------------------ sintesi
cols = dict(zip(NETS, ("C0", "C1", "C2", "C3", "C4", "k")))
fig, ax = plt.subplots(1, 4, figsize=(19, 4.6))
for j, t in enumerate(("ordine10", "ordine40")):
    a = ax[j]
    for n in NETS:
        rs = G[(n, t)]
        a.plot(range(1, 5), [m(rs, lambda r: r["ord_acc_pos"][i]) for i in range(4)], "-o", color=cols[n], label=n)
    a.axhline(0.25, color="0.6", ls=":", label="caso")
    a.set_xticks(range(1, 5)); a.set_ylim(0, 1)
    a.set_xlabel("posizione nella sequenza"); a.set_ylabel("accuratezza")
    a.set_title(f"ordine, un simbolo ogni {t[6:]} cicli: curva di posizione seriale", fontsize=10)
ax[0].legend(fontsize=8)
a = ax[2]
for n in NETS:
    for t, ls in (("ordine10", "-"), ("ordine40", "--")):
        rs = G[(n, t)]
        a.plot(range(3), [m(rs, lambda r: r["ord_acc_bins"][k]) for k in BINS], ls, marker="o", color=cols[n])
a.axhline(0.25, color="0.6", ls=":")
a.set_xticks(range(3)); a.set_xticklabels([b.replace("-", "–") for b in BINS]); a.set_ylim(0, 1)
a.set_xlabel("cicli dalla fine della sequenza"); a.set_title("ordine: oblio (— passo 10, -- passo 40)", fontsize=10)
a = ax[3]
x = np.arange(len(NETS))
for k, (t, off) in enumerate((("secondo30", -0.2), ("secondo100", 0.2))):
    a.bar(x + off, [m(G[(n, t)], lambda r: r["seq2_acc"]) for n in NETS], 0.38, color=("C0", "C1")[k], label=t)
    a.scatter(x + off, [m(G[(n, t)], lambda r: r["controllo"]["seq2_acc"]) for n in NETS], color="k", marker="_", s=200,
              label="controllo" if k == 0 else None, zorder=3)
a.axhline(0.5, color="0.6", ls=":")
a.set_xticks(x); a.set_xticklabels(NETS, rotation=30, ha="right", fontsize=8); a.set_ylim(0, 1.05)
a.set_title("secondo ordine A B A C: B o C dopo A?", fontsize=10); a.legend(fontsize=8, loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "sequenze_sintesi.png"), dpi=110)

# ------------------------------------------------------------------ tracce e spettri
T = os.path.join(HERE, "sequenze/tracce")
sel = ("prestazioni", "α 0,1–1", "α 0,1–1 32³")
tasks = ("ordine10", "ordine40", "secondo100")
fig, ax = plt.subplots(len(sel), len(tasks) + 1, figsize=(19, 2.4 * len(sel)), gridspec_kw=dict(width_ratios=[3, 3, 3, 2]))
for i, n in enumerate(sel):
    for j, t in enumerate(tasks):
        p = os.path.join(T, f"{n}_{t}_s0.npy".replace(" ", "_").replace(",", "").replace("³", "3"))
        y = np.load(p); a = ax[i, j]
        a.plot(y[:1500], lw=.6)
        a.text(0.01, 0.85, f"media 1ª/2ª metà {y[:len(y)//2].mean():.3f}/{y[len(y)//2:].mean():.3f}", transform=a.transAxes, fontsize=7)
        if i == 0: a.set_title(f"{t}: attività media dei neuroni senza ingresso (seme 0)", fontsize=9)
        if j == 0: a.set_ylabel(n, fontsize=8)
        if t.startswith("ordine"):
            f = np.fft.rfftfreq(len(y)); P = np.abs(np.fft.rfft(y - y.mean())) ** 2
            ax[i, -1].loglog(f[1:], P[1:], lw=.5, label=t)
    ax[i, -1].axvline(0.1, color="0.5", ls=":", lw=1); ax[i, -1].axvline(0.025, color="0.5", ls=":", lw=1)
    if i == 0:
        ax[i, -1].set_title("spettro (puntini: passo dei simboli)", fontsize=9); ax[i, -1].legend(fontsize=7)
ax[-1, 0].set_xlabel("cicli (ultimi 5.000 registrati, primi 1.500 mostrati)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "sequenze_tracce.png"), dpi=100)
