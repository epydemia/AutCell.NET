"""Esperimento 62: tabelle (risultati.txt) e figura di sintesi (difficolta_sintesi.png)."""
import os, sys, json, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, p))]
R = carica("difficolta/difficolta.jsonl"); D = carica("difficolta/decodifica.jsonl")
import difficolta as df
CP, SEQ = list(df.COMPITI), df.SEQ

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    df.tabella(os.path.join(H, "difficolta"))
L = ["\n## Decodificatore ideale e lettura a premio (3 cubi; lettura: 2 semi d'uscita per cubo)\n", buf.getvalue().rstrip(),
     "\nDecodifica: accuratezza sulle prove 1.000–1.499 di una regressione ridge allenata sulle 0–999 (media dei 3 cubi).",
     "\n## Accuratezza per sequenza, ultime 30 presentazioni (media dei 6 apprendimenti)\n",
     "| compito | " + " | ".join(SEQ) + " |", "|---|" + "---|" * len(SEQ)]
M = np.array([[np.mean([r["per_sequenza"][q] for r in R if r["compito"] == cp]) for q in SEQ] for cp in CP])
for cp, row in zip(CP, M):
    L.append(f"| {cp} | " + " | ".join(f"{v:.2f}" for v in row) + " |")
L += ["\n## Caso per caso: prove al 90% (ultime 200)\n", "| compito | " + " | ".join(f"cubo {c} uscita {u}" for c in range(3) for u in (0, 1)) + " |", "|---|" + "---|" * 6]
for cp in CP:
    rr = sorted((r for r in R if r["compito"] == cp), key=lambda r: (r["cubo"], r["uscita"]))
    L.append(f"| {cp} | " + " | ".join(f"{r['prove_al_90']} ({r['ultime_200']:.2f})" for r in rr) + " |")
p = os.path.join(H, "difficolta/controllo_decodifica.json")
if os.path.exists(p):
    L += ["\n## Controlli del decodificatore (cubo 0, solo cubo)\n", "```", json.dumps(json.load(open(p)), ensure_ascii=False, indent=1), "```"]
open(os.path.join(H, "risultati.txt"), "w").write("# Esperimento 62, scala di difficoltà: risultati\n" + "\n".join(L) + "\n")
print("\n".join(L))

fig = plt.figure(figsize=(16, 9.5)); gs = fig.add_gridspec(2, 2, height_ratios=(1, 1))
a = fig.add_subplot(gs[0, 0]); x = np.arange(len(CP))
dc = [np.mean([d["dec_cubo"] for d in D if d["compito"] == cp]) for cp in CP]
de = [np.mean([d["dec_esp"] for d in D if d["compito"] == cp]) for cp in CP]
le = [[r["ultime_200"] for r in R if r["compito"] == cp] for cp in CP]
a.bar(x - 0.27, dc, 0.25, color="#9ecae1", label="decodificatore ideale, cubo")
a.bar(x, de, 0.25, color="#2171b5", label="decodificatore ideale, cubo + espansione")
a.bar(x + 0.27, [np.mean(v) for v in le], 0.25, color="#e0a030", label="lettura a premio (prova 59), ultime 200")
for i, v in enumerate(le): a.scatter([i + 0.27] * len(v), v, s=9, color="k", zorder=3)
a.axhline(0.5, color="k", lw=0.5, ls=":"); a.axhline(0.9, color="k", lw=0.5)
a.set_xticks(x, CP, fontsize=8); a.set_ylim(0, 1.05); a.set_ylabel("accuratezza")
a.set_title("a. informazione negli stati contro ciò che la lettura a premio impara", fontsize=9); a.legend(fontsize=7, loc="lower left")
b = fig.add_subplot(gs[0, 1]); xs = np.arange(1, 31) * 50; cm = plt.get_cmap("viridis")
for i, cp in enumerate(CP):
    b.plot(xs, np.mean([r["acc"] for r in R if r["compito"] == cp], 0), color=cm(i / (len(CP) - 1)), lw=1.8, label=cp)
b.axhline(0.9, color="k", lw=0.5); b.set_ylim(0.3, 1.02); b.set_xlabel("prova"); b.set_ylabel("accuratezza (blocchi da 50)")
b.set_title("b. curve di apprendimento della lettura a premio (media di 6)", fontsize=9); b.legend(fontsize=7, ncol=2, loc="lower right")
c = fig.add_subplot(gs[1, :])
im = c.imshow(M, cmap="RdYlGn", vmin=0, vmax=1, aspect="auto")
for i in range(len(CP)):
    for j in range(len(SEQ)):
        c.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=8)
c.set_xticks(range(len(SEQ)), SEQ); c.set_yticks(range(len(CP)), CP, fontsize=8)
c.set_title("c. lettura a premio: accuratezza per sequenza, ultime 30 presentazioni (media di 6)", fontsize=9)
fig.colorbar(im, ax=c, fraction=0.02)
fig.suptitle("Prova 62: scala di difficoltà con tre stimoli. Pi 4, baseline 7 a 16³, 3 cubi × 1.500 prove", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(H, "difficolta_sintesi.png"), dpi=110)
