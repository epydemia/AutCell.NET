"""Esperimento 52: tabelle (risultati.txt) e figura di sintesi (direzioni_deboli_sintesi.png)."""
import os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))] if os.path.exists(os.path.join(H, p)) else []
B7, B6, AN = carica("banco/banco.jsonl"), carica("banco6/banco.jsonl"), carica("anello/anello.jsonl")
D7, D6 = carica("dprime7.txt"), carica("dprime6.txt")
VAR = ["come la prova 50", "normalizza", "dopo", "R̄ comune", "normalizza + dopo", "normalizza + R̄ comune",
       "normalizza + dopo + R̄ comune", "normalizza, senza decadimento"]
REG = ["secondo", "primo", "XOR"]
sel = lambda R, v, r: [x for x in R if x["variante"] == v and x["regola"] == r]
L = []


def tab(R, nome):
    L.append(f"\n## {nome}\n")
    L.append("| variante | regola | imparato (90%) | prove al 90% (mediana) | prove al 90% (max) | ultime 200 | cancello |")
    L.append("|---|---|---|---|---|---|---|")
    for v in VAR:
        for r in REG:
            rr = sel(R, v, r)
            if not rr: continue
            p = [x["prove_al_90"] for x in rr if x["prove_al_90"] is not None]
            L.append(f"| {v} | {r} | {len(p)} / {len(rr)} | {int(np.median(p)) if p else '—'} | {max(p) if p else '—'} | "
                     f"{np.mean([x['ultime_200'] for x in rr]):.2f} | {np.mean([x['cancello'] for x in rr]):.1%} |")


tab(B7, "Banco, baseline 7 (3 cubi × 2 semi d'uscita, 1.500 prove)")
tab(B6, "Banco, baseline 6 (controllo: stessi stimoli e semi della prova 50)")
L.append("\n## Schema per sequenza a fine run, XOR (accuratezza sulle ultime 50 prove di AA, AB, BA, BB)\n")
for v in VAR:
    rr = sel(B7, v, "XOR")
    if rr:
        L.append(f"- {v}: " + "; ".join(" ".join(f"{x['per_sequenza'][q]:.2f}" for q in ("AA", "AB", "BA", "BB")) for x in rr))
L.append("\n## d' lungo la differenza delle medie (ultime 400 prove, cicli 50–60)\n")
L.append("| rete | cubo | secondo grezzo | secondo norm. | primo grezzo | primo norm. | XOR grezzo | XOR norm. |")
L.append("|---|---|---|---|---|---|---|---|")
for nome, D in (("baseline 6", D6), ("baseline 7", D7)):
    for d in D:
        L.append(f"| {nome} | {d['cubo']} | " + " | ".join(f"{d[r]['grezzo']} | {d[r]['normalizzato']}" for r in REG) + " |")
if AN:
    L.append("\n## Anello chiuso contro banco (stessi semi)\n")
    L.append("| variante | regola | cubo | anello: 90% a | banco: 90% a | anello ultime 200 | banco ultime 200 | decisioni uguali |")
    L.append("|---|---|---|---|---|---|---|---|")
    for a in AN:
        b = [x for x in B7 if (x["variante"], x["regola"], x["cubo"], x["uscita"]) == (a["variante"], a["regola"], a["cubo"], a["uscita"])]
        b = b[0] if b else None
        L.append(f"| {a['variante']} | {a['regola']} | {a['cubo']} | {a['prove_al_90']} | {b['prove_al_90'] if b else '—'} | "
                 f"{a['ultime_200']:.2f} | {b['ultime_200']:.2f} | " + (f"{np.mean(np.array(a['acc']) == np.array(b['acc'])):.0%} dei blocchi da 50 |" if b else "— |"))
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 52, direzioni deboli: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

# figura
fig, ax = plt.subplots(2, 2, figsize=(12, 9))
xs = np.arange(1, 31) * 50
COL = {"come la prova 50": "#888888", "normalizza": "#1f6f8b", "dopo": "#e0a030",
       "normalizza + dopo + R̄ comune": "#7a3e9d", "R̄ comune": "#c0504d", "normalizza, senza decadimento": "#4a9d5b"}
for v in ("come la prova 50", "normalizza", "dopo", "normalizza + dopo + R̄ comune"):
    for R, ls, net in ((B7, "-", "b7"), (B6, ":", "b6")):
        rr = sel(R, v, "primo")
        if rr:
            ax[0, 0].plot(xs[:len(rr[0]["acc"])], np.mean([x["acc"] for x in rr], 0), ls, color=COL[v], label=f"{v} ({net})")
ax[0, 0].axhline(0.9, color="k", lw=0.5); ax[0, 0].set_ylim(0.3, 1.02)
ax[0, 0].set_title("a. Regola del primo stimolo (media di 6; linea piena baseline 7, punti baseline 6)", fontsize=9)
ax[0, 0].set_xlabel("prova"); ax[0, 0].set_ylabel("accuratezza (blocchi da 50)"); ax[0, 0].legend(fontsize=7)
for v in ("come la prova 50", "normalizza", "R̄ comune", "normalizza + dopo + R̄ comune", "normalizza, senza decadimento"):
    rr = sel(B7, v, "XOR")
    ax[0, 1].plot(xs, np.mean([x["acc"] for x in rr], 0), color=COL[v], label=v)
ax[0, 1].axhline(0.75, color="k", lw=0.5, ls="--"); ax[0, 1].text(60, 0.765, "3 sequenze su 4", fontsize=7)
ax[0, 1].set_ylim(0.3, 1.02); ax[0, 1].set_title("b. XOR, baseline 7 (media di 6): mai imparato", fontsize=9)
ax[0, 1].set_xlabel("prova"); ax[0, 1].legend(fontsize=7)
vv = ["come la prova 50", "normalizza", "dopo", "normalizza + dopo + R̄ comune"]
for k, (R, net, off, c) in enumerate(((B6, "baseline 6", -0.18, "#9db4c0"), (B7, "baseline 7", 0.18, "#1f6f8b"))):
    for i, v in enumerate(vv):
        p = [x["prove_al_90"] or 1600 for x in sel(R, v, "primo")]
        ax[1, 0].scatter(np.full(len(p), i + off) + np.linspace(-0.06, 0.06, len(p)), p, color=c, s=18, label=net if i == 0 else None)
        ax[1, 0].plot([i + off - 0.1, i + off + 0.1], [np.median(p)] * 2, color="k")
ax[1, 0].axhline(1550, color="k", lw=0.5, ls=":"); ax[1, 0].text(-0.4, 1570, "mai (1.500 prove)", fontsize=7)
ax[1, 0].set_xticks(range(len(vv))); ax[1, 0].set_xticklabels([v.replace(" + ", "\n+ ") for v in vv], fontsize=7)
ax[1, 0].set_ylabel("prove al 90%"); ax[1, 0].set_title("c. Primo stimolo: prove al 90% (trattino = mediana, «mai» contato 1.600)", fontsize=9)
ax[1, 0].legend(fontsize=7)
for k, (D, net, c) in enumerate(((D6, "baseline 6", "#9db4c0"), (D7, "baseline 7", "#1f6f8b"))):
    for j, mode in enumerate(("grezzo", "normalizzato")):
        vals = [d["primo"][mode] for d in D]
        ax[1, 1].bar(np.arange(len(vals)) + 4 * j + 0.4 * k - 0.2, vals, 0.4, color=c, label=net if j == 0 else None)
ax[1, 1].set_xticks([1, 5]); ax[1, 1].set_xticklabels(["stati grezzi", "normalizzati per neurone"])
ax[1, 1].set_ylabel("d′ del primo stimolo"); ax[1, 1].legend(fontsize=7)
ax[1, 1].set_title("d. d′ del primo stimolo, differenza delle medie (cubi 0, 1, 2)", fontsize=9)
fig.suptitle("Prova 52: direzioni deboli. Pi 4, 16³, banco sugli stati registrati", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(H, "direzioni_deboli_sintesi.png"), dpi=110)
