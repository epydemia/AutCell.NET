"""Esperimento 58: tabelle (risultati.txt) e figura di sintesi (peso_adattivo_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
PA = carica("adattivo/peso_adattivo.jsonl")
C57 = carica("../2026-12-13-cambio-pesato/cambio/cambio_pesato.jsonl")
C56 = carica("../2026-12-13-cambio-regola/cambio/cambio.jsonl")
import peso_adattivo as pa
ORD = pa.ORDINI

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    pa.tabella(os.path.join(H, "adattivo"))
L = ["\n## Cambio di regola ogni 500 prove, lettura cubo ×c + espansione con c 0,1 o adattivo (3 cubi × 2 semi d'uscita)\n",
     buf.getvalue().rstrip()]


def gruppo(o, nome):
    """Apprendimenti di una lettura in un ordine, da questa prova o dalle 56–57."""
    if nome == "espansione (56)": return [r for r in C56 if r["ordine"] == o and r["lettura"] == "espansione"]
    if nome == "cubo (56)": return [r for r in C56 if r["ordine"] == o and r["lettura"] == "cubo"]
    c = {"c = 0,5": 0.5, "c = 0,25": 0.25}.get(nome)
    if c is not None:
        rr = [r for r in PA if r["ordine"] == o and r["lettura"] == str(c)]
        return rr or [r for r in C57 if r["ordine"] == o and r["peso_cubo"] == c]
    return [r for r in PA if r["ordine"] == o and r["lettura"] == {"c = 0,1": "0.1", "c adattivo": "adattivo"}[nome]]


NOMI = ["cubo (56)", "espansione (56)", "c = 0,5", "c = 0,25", "c = 0,1", "c adattivo"]
L += ["\n## Tutte le letture a confronto (stessi stati, ordini e semi; c = 0,5 e 0,25 dalla prova 57 per i primi due ordini)\n",
      "| ordine | segmento | regola | " + " | ".join(NOMI) + " |", "|---|---|---|" + "---|" * len(NOMI)]
for o, regole in ORD.items():
    for k, rg in enumerate(regole):
        cel = []
        for n in NOMI:
            sg = [r["segmenti"][k] for r in gruppo(o, n)]
            if not sg: cel.append("—"); continue
            p = [x["prove_al_90"] for x in sg if x["prove_al_90"] is not None]
            cel.append(f"{len(p)}/{sum(x['ultime_100'] >= 0.9 for x in sg)} ({int(np.median(p)) if p else '—'})")
        L.append(f"| {o} | {k + 1} | {rg} | " + " | ".join(cel) + " |")
L.append("\nCelle: casi che toccano il 90% / casi stabili (ultime 100 ≥ 0,9), su 6; tra parentesi la mediana delle prove al 90% dopo il cambio.")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 58, peso del cubo piccolo o adattivo: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(2, 3, figsize=(16, 8.5), sharex=True)
xs = np.arange(1, 31) * 50
COL = {"espansione (56)": "#2171b5", "c = 0,5": "#7a3e9d", "c = 0,25": "#08306b", "c = 0,1": "#e0a030", "c adattivo": "#c0504d"}
for k, (o, regole) in enumerate(ORD.items()):
    a = ax[0, k]
    for n, col in COL.items():
        rr = gruppo(o, n)
        if rr: a.plot(xs, np.mean([r["acc"] for r in rr], 0), color=col, lw=2.2 if n == "c adattivo" else 1.2,
                      ls="--" if "56" in n else "-", label=n.replace("(56)", "(prova 56)"))
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02)
    for s, rg in enumerate(regole): a.text(250 + 500 * s, 0.32, rg, ha="center", fontsize=8)
    a.set_title(f"{'abc'[k]}. {o} (media di 6)", fontsize=9)
    b = ax[1, k]
    for r in gruppo(o, "c adattivo"):
        b.plot(xs, r["c"], color="#c0504d", lw=0.8, alpha=0.7)
        b.plot(xs, r["acc"], color="#555555", lw=0.6, alpha=0.5)
    b.set_ylim(0, 1.02); b.set_xlabel("prova")
    b.set_title(f"{'def'[k]}. c adattivo (rosso) e accuratezza (grigio), i 6 casi", fontsize=9)
    for a_ in (a, b):
        for x in (500, 1000): a_.axvline(x, color="k", lw=0.5, ls=":")
ax[0, 0].set_ylabel("accuratezza (blocchi da 50)"); ax[1, 0].set_ylabel("c (media per blocco) / accuratezza")
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=5, fontsize=8)
fig.suptitle("Prova 58: peso del cubo piccolo o adattivo nella lettura cubo ×c + espansione. Pi 4, 16³, banco della prova 52", fontsize=11)
fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(H, "peso_adattivo_sintesi.png"), dpi=110)
