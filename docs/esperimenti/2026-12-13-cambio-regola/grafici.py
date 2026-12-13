"""Esperimento 56: tabelle (risultati.txt) e figura di sintesi (cambio_regola_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
CA, DI, UN = carica("cambio/cambio.jsonl"), carica("dimensione/espansione.jsonl"), carica("unione/unione.jsonl")
E53 = carica("../2026-12-12-espansione/esp/espansione.jsonl")
B52 = carica("../2026-12-11-direzioni-deboli/banco/banco.jsonl")
import cambio, unione, dimensione
L = []
for nome, f, arg in (("Cambio di regola ogni 500 prove (3 cubi × 2 semi d'uscita)", cambio.tabella, "cambio"),
                     ("Dimensione dell'espansione, XOR (stessi semi della prova 53)", dimensione.esp.tabella, "dimensione"),
                     ("Lettura cubo ×c + espansione, regola fissa per 1.500 prove", unione.tabella, "unione")):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        f(os.path.join(H, arg))
    L += [f"\n## {nome}\n", buf.getvalue().rstrip()]
L.append("\nRiferimenti sullo stesso banco: cubo da solo (prova 52, normalizza) e espansione da sola (prova 53, N 1000 f 0.20 K 32).\n")
L.append("| lettura | regola | stabili | prove al 90% (mediana) |")
L.append("|---|---|---|---|")
ref = {}
for rg in ("primo", "XOR"):
    for nome, rr in (("cubo", [r for r in B52 if r["variante"] == "normalizza" and r["regola"] == rg]),
                     ("espansione", [r for r in E53 if r["conf"] == "N 1000 f 0.20 K 32" and r["regola"] == rg])):
        p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]; ref[(nome, rg)] = rr
        L.append(f"| {nome} | {rg} | {sum(r['ultime_200'] >= 0.9 for r in rr)} / {len(rr)} | {int(np.median(p)) if p else '—'} |")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 56, cambio di regola e lettura pesata: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig, ax = plt.subplots(2, 2, figsize=(12, 9))
xs = np.arange(1, 31) * 50
COL = {"cubo": "#888888", "espansione": "#2171b5", "cubo + espansione": "#c0504d"}
for k, o in enumerate(cambio.ORDINI):
    a = ax[0, k]
    for lt in cambio.LETTURE:
        rr = [r for r in CA if r["ordine"] == o and r["lettura"] == lt]
        a.plot(xs, np.mean([r["acc"] for r in rr], 0), color=COL[lt], label=f"{lt} (c = 1)" if "+" in lt else lt)
    for x in (500, 1000): a.axvline(x, color="k", lw=0.5, ls=":")
    for s, rg in enumerate(cambio.ORDINI[o]): a.text(250 + 500 * s, 0.32, rg, ha="center", fontsize=8)
    a.axhline(0.9, color="k", lw=0.5); a.set_ylim(0.3, 1.02); a.set_xlabel("prova")
    a.set_title(f"{'ab'[k]}. La regola cambia ogni 500 prove: {o} (media di 6)", fontsize=9); a.legend(fontsize=7, loc="lower right" if k else "center right")
ax[0, 0].set_ylabel("accuratezza (blocchi da 50)")
CC = {1.0: "#c0504d", 0.5: "#7a3e9d", 0.25: "#08306b"}
ax[1, 0].plot(xs, np.mean([r["acc"] for r in ref[("cubo", "XOR")]], 0), color="#888888", label="cubo da solo")
ax[1, 0].plot(xs, np.mean([r["acc"] for r in ref[("espansione", "XOR")]], 0), color="#2171b5", label="espansione da sola")
for c in (1.0, 0.5, 0.25):
    rr = [r for r in UN if r["regola"] == "XOR" and r["peso_cubo"] == c]
    ax[1, 0].plot(xs, np.mean([r["acc"] for r in rr], 0), color=CC[c], label=f"cubo ×{c:g} + espansione")
ax[1, 0].axhline(0.9, color="k", lw=0.5); ax[1, 0].set_ylim(0.3, 1.02); ax[1, 0].set_xlabel("prova")
ax[1, 0].set_ylabel("accuratezza (blocchi da 50)"); ax[1, 0].legend(fontsize=7)
ax[1, 0].set_title("c. XOR con la lettura pesata (media di 6)", fontsize=9)
cat = [("cubo", None), ("espansione", None), ("c 1", 1.0), ("c 0,5", 0.5), ("c 0,25", 0.25)]
for j, (rg, off, col) in enumerate((("primo", -0.15, "#e0a030"), ("XOR", 0.15, "#1f6f8b"))):
    for i, (nome, c) in enumerate(cat):
        if c is None: rr = ref[(nome, rg)]
        else:
            rr = [r for r in UN if r["regola"] == rg and r["peso_cubo"] == c]
            if not rr and c == 1.0:
                rr = [dict(prove_al_90=r["segmenti"][k]["prove_al_90"]) for r in CA if r["lettura"] == "cubo + espansione"
                      for k in (0,) if cambio.ORDINI[r["ordine"]][0] == rg]
        if not rr: continue
        p = [r["prove_al_90"] or 1600 for r in rr]
        ax[1, 1].scatter(np.full(len(p), i + off) + np.linspace(-0.05, 0.05, len(p)), p, color=col, s=16, label=rg if i == 1 else None)
        ax[1, 1].plot([i + off - 0.08, i + off + 0.08], [np.median(p)] * 2, color="k")
ax[1, 1].axhline(1550, color="k", lw=0.5, ls=":"); ax[1, 1].text(-0.4, 1570, "mai", fontsize=7)
ax[1, 1].set_xticks(range(len(cat))); ax[1, 1].set_xticklabels(["cubo", "espansione", "cubo ×1\n+ esp.", "cubo ×0,5\n+ esp.", "cubo ×0,25\n+ esp."], fontsize=8)
ax[1, 1].set_ylabel("prove al 90% (trattino = mediana)"); ax[1, 1].legend(fontsize=7)
ax[1, 1].set_title("d. Prove al 90%, regola fissa: la lettura pesata è la più rapida su tutte e due", fontsize=9)
fig.suptitle("Prova 56: cambio di regola e lettura cubo + espansione. Pi 4, 16³, banco della prova 52", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(H, "cambio_regola_sintesi.png"), dpi=110)
