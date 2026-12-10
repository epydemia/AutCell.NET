"""Esperimento 40: tabella, diagnosi e grafico.

Uso: PYTHONPATH=../../.. python grafici.py > risultati.txt   (legge premio16/ e diagnosi16/)
"""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import premio as P

rows = [json.loads(l) for l in open(os.path.join(HERE, "premio16", "run.jsonl"))]
diag = [json.loads(l) for l in open(os.path.join(HERE, "diagnosi16", "diagnosi.jsonl"))]
print(f"Esperimento 40: imparare da un premio, baseline 6 a 16³, semi 0–1 ({len(rows)} run)")
print(f"Versione: {rows[0]['versione']}\nHardware: {rows[0]['hardware']}\n")
P.tabella(os.path.join(HERE, "premio16"))

print("\n== Diagnosi: informazione su A/B per neurone (|ȳ_A − ȳ_B| mediana e 90°, d' mediano)")
for r in sorted((d for d in diag if d["tipo"] == "info"), key=lambda d: d["seed"]):
    x = r["risultato"]
    print(f"seme {r['seed']}: " + "; ".join(f"{k} (n {x[k]['n']}) {x[k]['diff_med']:.4f} / {x[k]['diff_p90']:.4f}, d' {x[k]['dprime_med']:.1f}"
                                          for k in ("ingressi", "vicini", "resto")) +
          f"; dev. std fra prove {x['sd_fra_prove_med']:.4f}")
print("\n== Diagnosi: oracoli (d_A − d_B e media di d; misure ogni 240 cicli)")
for r in sorted((d for d in diag if d["tipo"] == "oracolo"), key=lambda d: (d["selettivo"], d["hebb"], d["seed"])):
    s = r["risultato"]
    print(f"{'selettivo' if r['selettivo'] else 'uniforme '} Hebb {'acceso' if r['hebb'] else 'spento'} seme {r['seed']}: "
          + " ".join(f"{x['d_A'] - x['d_B']:+.4f}" for x in s) + f" | media d: " + " ".join(f"{(x['d_A'] + x['d_B']) / 2:+.3f}" for x in s))

fig, ax = plt.subplots(1, 2, figsize=(12, 4.3))
cols = ["#888", "#1f6f8b", "#7fb3c8", "#e1a33b", "#c0392b", "#7d3c98"]
for c, n in zip(cols, P.CONDS):
    r = [x for x in rows if x["nome"] == n]
    s = np.mean([x["sonde"] for x in r], axis=0)
    ax[0].plot(np.arange(len(s)) * P.BLK, s, "o-", color=c, lw=1.6, ms=3, label=n)
ax[0].axhline(0, color="#ccc", lw=0.8)
ax[0].set_xlabel("prove con premio"); ax[0].set_ylabel("sonda d_A − d_B (media dei 2 semi)")
ax[0].set_title("apprendimento: la sonda non sale"); ax[0].legend(frameon=False, fontsize=7)
for sel, hebb, c, ls in ((True, False, "#1f6f8b", "-"), (True, True, "#1f6f8b", "--"), (False, False, "#c0392b", "-"), (False, True, "#c0392b", "--")):
    r = [d for d in diag if d["tipo"] == "oracolo" and d["selettivo"] == sel and d["hebb"] == hebb]
    v = np.mean([[x["d_A"] - x["d_B"] for x in d["risultato"]] for d in r], axis=0)
    t = np.r_[-240, np.arange(len(v) - 1) * 240]
    ax[1].plot(t, v, "o" + ls, color=c, ms=3, lw=1.6,
               label=f"oracolo {'selettivo' if sel else 'uniforme'}, Hebb {'acceso' if hebb else 'spento'}")
ax[1].axvline(-120, color="#ccc", lw=0.8); ax[1].text(-230, -0.004, "← pesi cambiati a mano", fontsize=7, color="#666")
ax[1].set_xlabel("cicli dopo il cambiamento"); ax[1].set_ylabel("d_A − d_B (media dei 2 semi)")
ax[1].set_title("diagnosi: quanto conta e quanto dura un cambiamento dei pesi"); ax[1].legend(frameon=False, fontsize=7)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "premio_sintesi.png"), dpi=130)
