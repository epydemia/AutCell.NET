"""Esperimento 53: tabelle (risultati.txt) e figura di sintesi (espansione_sintesi.png)."""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__))
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))] if os.path.exists(os.path.join(H, p)) else []
E, AN = carica("esp/espansione.jsonl"), carica("anello/anello.jsonl")
B52 = carica("../2026-12-11-direzioni-deboli/banco/banco.jsonl")
CONF = list(dict.fromkeys(r["conf"] for r in E))
REG = ["secondo", "primo", "XOR"]
sel = lambda c, g: [r for r in E if r["conf"] == c and r["regola"] == g]
sel52 = lambda v, g: [r for r in B52 if r["variante"] == v and r["regola"] == g]
L = ["\n## Banco (stati della prova 52, baseline 7, 16³; 3 cubi × 2 semi, 1.500 prove)\n",
     "Stabile = ultime 200 prove ≥ 0,9. Mediana e massimo delle prove al 90% sui casi che lo toccano.\n",
     "| espansione | regola | stabili | toccato il 90% | prove al 90% (mediana) | (max) | ultime 200 | d′ XOR grezzo (norm.) | accese |",
     "|---|---|---|---|---|---|---|---|---|"]


def riga(nome, g, rr, dp=True):
    p = [x["prove_al_90"] for x in rr if x["prove_al_90"] is not None]
    d = f"{np.mean([x['dprime_xor'] for x in rr]):.1f} ({np.mean([x['dprime_xor_norm'] for x in rr]):.1f})" if dp else "—"
    a = f"{np.mean([x['accese'] for x in rr]):.1%}" if dp else "—"
    return (f"| {nome} | {g} | {sum(x['ultime_200'] >= 0.9 for x in rr)} / {len(rr)} | {len(p)} / {len(rr)} | "
            f"{int(np.median(p)) if p else '—'} | {max(p) if p else '—'} | {np.mean([x['ultime_200'] for x in rr]):.2f} | {d} | {a} |")


for g in REG:
    rr = sel52("normalizza", g)
    if rr: L.append(riga("nessuna (prova 52, normalizza)", g, rr, dp=False))
for c in CONF:
    for g in REG:
        if sel(c, g): L.append(riga(c, g, sel(c, g)))
L.append("\n## XOR: accuratezza per sequenza a fine run (ultime 50 di AA, AB, BA, BB)\n")
for c in CONF:
    rr = sel(c, "XOR")
    L.append(f"- {c}: " + "; ".join(" ".join(f"{x['per_sequenza'][q]:.2f}" for q in ("AA", "AB", "BA", "BB")) for x in rr))
if AN:
    L.append("\n## Anello chiuso contro banco (stessi semi)\n")
    L.append("| espansione | regola | cubo | anello: 90% a | banco: 90% a | anello ultime 200 | banco ultime 200 | blocchi da 50 uguali | attività | vivi |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for a in sorted(AN, key=lambda a: a["cubo"]):
        b = [x for x in E if (x["conf"], x["regola"], x["cubo"], x["uscita"]) == (a["conf"], a["regola"], a["cubo"], a["uscita"])]
        b = b[0] if b else None
        L.append(f"| {a['conf']} | {a['regola']} | {a['cubo']} | {a['prove_al_90']} | {b['prove_al_90'] if b else '—'} | "
                 f"{a['ultime_200']:.2f} | {b['ultime_200']:.2f} | " + (f"{np.mean(np.array(a['acc']) == np.array(b['acc'])):.0%}" if b else "—")
                 + f" | {a['attivita']:.3f} | {a['vivi']:.2f} |")
    L.append(f"\nVersione {AN[0]['versione']}; {AN[0]['hardware']}.")
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 53, espansione: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

# figura
fig, ax = plt.subplots(2, 2, figsize=(12, 9))
xs = np.arange(1, 31) * 50
FR = [("N 1000 f 0.05 K 32", "5%", "#c6dbef"), ("N 1000 f 0.10 K 32", "10%", "#6baed6"),
      ("N 1000 f 0.20 K 32", "20%", "#2171b5"), ("N 1000 f 0.30 K 32", "30%", "#08306b"),
      ("N 1000 f 0.40 K 32", "40%", "#7a3e9d")]
ax[0, 0].plot(xs, np.mean([x["acc"] for x in sel52("normalizza", "XOR")], 0), color="#888888", label="senza espansione (prova 52)")
for c, lab, col in FR:
    ax[0, 0].plot(xs, np.mean([x["acc"] for x in sel(c, "XOR")], 0), color=col, label=f"1.000 unità, {lab} accese")
ax[0, 0].axhline(0.9, color="k", lw=0.5); ax[0, 0].axhline(0.75, color="k", lw=0.5, ls="--")
ax[0, 0].set_ylim(0.3, 1.02); ax[0, 0].set_xlabel("prova"); ax[0, 0].set_ylabel("accuratezza (blocchi da 50)")
ax[0, 0].set_title("a. XOR (media di 6): con l'espansione si impara", fontsize=9); ax[0, 0].legend(fontsize=7)
for n, col in ((1000, "#2171b5"), (4000, "#e0a030"), (16000, "#4a9d5b")):
    cc = [c for c in CONF if c.startswith(f"N {n} f") and c.endswith("K 32")]
    f = [float(c.split()[3]) for c in cc]
    for key, ls in (("dprime_xor", "-"), ("dprime_xor_norm", ":")):
        ax[0, 1].plot(f, [np.mean([x[key] for x in sel(c, "XOR")]) for c in cc], ls + "o", color=col, ms=4,
                      label=f"N {n}" + (" (normalizzato)" if key.endswith("norm") else ""))
ax[0, 1].axhspan(0.2, 0.7, color="#888888", alpha=0.3); ax[0, 1].text(0.06, 0.8, "stati del cubo (prova 52)", fontsize=7)
ax[0, 1].set_xlabel("frazione accesa f"); ax[0, 1].set_ylabel("d′ dello XOR")
ax[0, 1].set_title("b. d′ dello XOR sull'uscita dell'espansione", fontsize=9); ax[0, 1].legend(fontsize=7)
cx = [c for c in CONF]
for i, c in enumerate(cx):
    rr = sel(c, "XOR")
    for j, x in enumerate(rr):
        p = x["prove_al_90"] or 1600
        ax[1, 0].scatter(i + (j - 2.5) * 0.06, p, s=18, color="#1f6f8b" if x["ultime_200"] >= 0.9 else "#c0504d")
ax[1, 0].axhline(1550, color="k", lw=0.5, ls=":")
ax[1, 0].set_xticks(range(len(cx))); ax[1, 0].set_xticklabels([c.replace(" K", "\nK").replace(", ", "\n") for c in cx], fontsize=6, rotation=90)
ax[1, 0].set_ylabel("prove al 90% («mai» = 1.600)")
ax[1, 0].set_title("c. XOR per configurazione: blu stabile, rosso no (ultime 200 < 0,9)", fontsize=9)
for g, ls in (("secondo", "-"), ("primo", "--")):
    ax[1, 1].plot(xs, np.mean([x["acc"] for x in sel52("normalizza", g)], 0), ls, color="#888888", label=f"{g}, senza espansione")
    ax[1, 1].plot(xs, np.mean([x["acc"] for x in sel("N 1000 f 0.20 K 32", g)], 0), ls, color="#2171b5", label=f"{g}, 1.000 unità 20%")
ax[1, 1].axhline(0.9, color="k", lw=0.5); ax[1, 1].set_ylim(0.3, 1.02); ax[1, 1].set_xlabel("prova")
ax[1, 1].set_title("d. Regole facili: ancora imparate, ma più lente (media di 6)", fontsize=9); ax[1, 1].legend(fontsize=7)
fig.suptitle("Prova 53: strato di espansione fra cubo e uscita. Pi 4, 16³, banco sugli stati della prova 52", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(H, "espansione_sintesi.png"), dpi=110)
