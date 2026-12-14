"""Esperimento 59: tabelle (risultati.txt) e figura di sintesi (risalita_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
RS = carica("risalita/risalita.jsonl")
P58 = carica("../2026-12-13-peso-adattivo/adattivo/peso_adattivo.jsonl")
C56 = carica("../2026-12-13-cambio-regola/cambio/cambio.jsonl")
C57 = carica("../2026-12-13-cambio-pesato/cambio/cambio_pesato.jsonl")
import risalita as rs
ORD = rs.ORDINI

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rs.tabella(os.path.join(H, "risalita"))
L = ["\n## Peso adattivo con risalita lenta (3 cubi × 2 semi d'uscita)\n", buf.getvalue().rstrip()]


def gruppo(o, nome):
    if nome == "espansione (56)": return [r for r in C56 if r["ordine"] == o and r["lettura"] == "espansione"]
    if nome == "c = 0,25 (57)": return [r for r in C57 if r["ordine"] == o and r["peso_cubo"] == 0.25]
    if nome == "adattivo, risalita rapida (58)": return [r for r in P58 if r["ordine"] == o and r["lettura"] == "adattivo"]
    ts = {"risalita τ 200": 200, "risalita τ 500": 500}[nome]
    return [r for r in RS if r["ordine"] == o and r["tau_su"] == ts]


NOMI = ["espansione (56)", "c = 0,25 (57)", "adattivo, risalita rapida (58)", "risalita τ 200", "risalita τ 500"]
L += ["\n## Confronto (stessi stati, ordini e semi)\n",
      "| ordine | segmento | regola | " + " | ".join(NOMI) + " |", "|---|---|---|" + "---|" * len(NOMI)]
for o, regole in ORD.items():
    for k, rg in enumerate(regole):
        cel = []
        for n in NOMI:
            sg = [r["segmenti"][k] for r in gruppo(o, n)]
            p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
            cel.append(f"{len(p)}/{sum(x['ultime_100'] >= 0.9 for x in sg)} ({int(np.median(p)) if p else '—'})")
        L.append(f"| {o} | {k + 1} | {rg} | " + " | ".join(cel) + " |")
L.append("\nCelle: casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6; tra parentesi la mediana delle prove al 90% dopo il cambio.")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 59, peso del cubo adattivo con risalita lenta: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(2, 2, figsize=(13, 8.5), sharex=True)
xs = np.arange(1, 31) * 50
COL = {"espansione (56)": "#2171b5", "c = 0,25 (57)": "#08306b", "adattivo, risalita rapida (58)": "#c0504d",
       "risalita τ 200": "#e0a030", "risalita τ 500": "#2ca25f"}
for k, (o, regole) in enumerate(ORD.items()):
    a = ax[0, k]
    for n, col in COL.items():
        rr = gruppo(o, n)
        a.plot(xs, np.mean([r["acc"] for r in rr], 0), color=col, lw=2 if "τ" in n else 1.2,
               ls="--" if "(5" in n else "-", label=n.replace("(56)", "(prova 56)").replace("(57)", "(prova 57)").replace("(58)", "(prova 58)"))
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02)
    for s, rg in enumerate(regole): a.text(250 + 500 * s, 0.32, rg, ha="center", fontsize=8)
    a.set_title(f"{'ab'[k]}. {o} (media di 6)", fontsize=9)
    b = ax[1, k]
    for n in ("adattivo, risalita rapida (58)", "risalita τ 200", "risalita τ 500"):
        rr = gruppo(o, n)
        b.plot(xs, np.mean([r["c"] for r in rr], 0), color=COL[n], lw=1.8)
        for r in rr: b.plot(xs, r["c"], color=COL[n], lw=0.5, alpha=0.4)
    b.set_ylim(0, 0.55); b.set_xlabel("prova")
    b.set_title(f"{'cd'[k]}. peso del cubo c (media e i 6 casi)", fontsize=9)
    for a_ in (a, b):
        for x in (500, 1000): a_.axvline(x, color="k", lw=0.5, ls=":")
ax[0, 0].set_ylabel("accuratezza (blocchi da 50)"); ax[1, 0].set_ylabel("c (media per blocco)")
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=5, fontsize=8)
fig.suptitle("Prova 59: peso del cubo adattivo con risalita lenta. Pi 4, 16³, banco della prova 52", fontsize=11)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(H, "risalita_sintesi.png"), dpi=110)
