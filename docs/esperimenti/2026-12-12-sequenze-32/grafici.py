"""Esperimento 54: tabelle (risultati.txt) e figura di sintesi (sequenze32_sintesi.png), 32³ contro 16³."""
import os, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
C32, U32 = carica("kaggle/cubi.jsonl"), carica("kaggle/uscite.jsonl")
U16 = carica("../2026-12-11-direzioni-deboli/banco/banco.jsonl")
D16 = carica("../2026-12-11-direzioni-deboli/dprime7.txt")
VAR = ["come la prova 50", "normalizza", "normalizza + dopo + R̄ comune"]
REG = ["secondo", "primo", "XOR"]
sel = lambda R, v, g: [r for r in R if r["variante"] == v and r["regola"] == g]
L = ["\n## Strato d'uscita: 32³ (Kaggle, 6 cubi × 2 semi) contro 16³ (banco della prova 52, 3 cubi × 2 semi)\n",
     "Stabile = ultime 200 prove ≥ 0,9. Mediana e massimo delle prove al 90% sui casi che lo toccano.\n",
     "| variante | regola | lato | stabili | toccato il 90% | prove al 90% (mediana) | (max) | ultime 200 | cancello |",
     "|---|---|---|---|---|---|---|---|---|"]
for v in VAR:
    for g in REG:
        for lato, R in ((32, U32), (16, U16)):
            rr = sel(R, v, g)
            p = [x["prove_al_90"] for x in rr if x["prove_al_90"] is not None]
            L.append(f"| {v} | {g} | {lato}³ | {sum(x['ultime_200'] >= 0.9 for x in rr)} / {len(rr)} | {len(p)} / {len(rr)} | "
                     f"{int(np.median(p)) if p else '—'} | {max(p) if p else '—'} | {np.mean([x['ultime_200'] for x in rr]):.2f} | "
                     f"{np.mean([x['cancello'] for x in rr]):.1%} |")
L.append("\n## d′ lungo la differenza delle medie (ultime 400 prove, cicli 50–60), grezzo (normalizzato)\n")
L.append("| lato | cubo | attività | vivi | secondo | primo | XOR |")
L.append("|---|---|---|---|---|---|---|")
for c in sorted(C32, key=lambda c: c["cubo"]):
    L.append(f"| 32³ | {c['cubo']} | {c['attivita']:.3f} | {c['vivi']:.2f} | " +
             " | ".join(f"{c['dprime'][g]['grezzo']} ({c['dprime'][g]['normalizzato']})" for g in REG) + " |")
for d in D16:
    L.append(f"| 16³ | {d['cubo']} | — | — | " + " | ".join(f"{d[g]['grezzo']} ({d[g]['normalizzato']})" for g in REG) + " |")
L.append(f"\n32³: versione {C32[0]['versione']}; {C32[0]['hardware']}; {C32[0]['secs'] / 60:.0f} minuti per 3 cubi su una GPU.")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 54, sequenze a 32³: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(2, 2, figsize=(12, 9))
xs = np.arange(1, 31) * 50
COL = {"come la prova 50": "#888888", "normalizza": "#1f6f8b", "normalizza + dopo + R̄ comune": "#7a3e9d"}
for k, g in ((0, "primo"), (1, "XOR")):
    a = ax[0, k]
    for v in VAR:
        for lato, R, ls in ((32, U32, "-"), (16, U16, ":")):
            a.plot(xs, np.mean([x["acc"] for x in sel(R, v, g)], 0), ls, color=COL[v], label=f"{v} ({lato}³)")
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02); a.set_xlabel("prova")
    a.set_title(f"{'ab'[k]}. Regola {'del primo stimolo' if g == 'primo' else 'XOR'} (media; linea piena 32³, punti 16³)", fontsize=9)
    a.legend(fontsize=6)
ax[0, 0].set_ylabel("accuratezza (blocchi da 50)")
for i, v in enumerate(VAR):
    for lato, R, off, c in ((16, U16, -0.18, "#9db4c0"), (32, U32, 0.18, "#1f6f8b")):
        rr = sel(R, v, "primo")
        p = [x["prove_al_90"] or 1600 for x in rr]
        col = [c if x["ultime_200"] >= 0.9 else "#c0504d" for x in rr]
        ax[1, 0].scatter(np.full(len(p), i + off) + np.linspace(-0.07, 0.07, len(p)), p, color=col, s=18)
        ax[1, 0].plot([i + off - 0.1, i + off + 0.1], [np.median(p)] * 2, color="k")
ax[1, 0].set_xticks(range(len(VAR))); ax[1, 0].set_xticklabels([v.replace(" + ", "\n+ ") for v in VAR], fontsize=7)
for lato, c in ((16, "#9db4c0"), (32, "#1f6f8b")):
    ax[1, 0].scatter([], [], color=c, s=18, label=f"{lato}³ (sinistra 16³, destra 32³)" if lato == 16 else f"{lato}³")
ax[1, 0].scatter([], [], color="#c0504d", s=18, label="non stabile")
ax[1, 0].set_ylabel("prove al 90%"); ax[1, 0].legend(fontsize=7)
ax[1, 0].set_title("c. Primo stimolo: prove al 90% (rosso: non stabile; trattino = mediana)", fontsize=9)
for j, g in enumerate(REG):
    for lato, vals, off, c in ((16, [d[g]["normalizzato"] for d in D16], -0.2, "#9db4c0"),
                               (32, [c["dprime"][g]["normalizzato"] for c in C32], 0.2, "#1f6f8b")):
        ax[1, 1].scatter(np.full(len(vals), j + off), vals, color=c, s=22, label=f"{lato}³" if j == 0 else None)
ax[1, 1].set_yscale("log"); ax[1, 1].set_xticks(range(3)); ax[1, 1].set_xticklabels(["secondo", "primo", "XOR"])
ax[1, 1].set_ylabel("d′ (normalizzato per neurone)"); ax[1, 1].legend(fontsize=7)
ax[1, 1].set_title("d. d′ per regola e per cubo: 8 volte più neuroni, stessa separabilità", fontsize=9)
fig.suptitle("Prova 54: sequenze dal premio a 32³ (Kaggle, 2 × T4) contro 16³ (Pi, prova 52)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(H, "sequenze32_sintesi.png"), dpi=110)
