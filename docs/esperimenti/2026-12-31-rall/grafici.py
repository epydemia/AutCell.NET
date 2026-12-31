"""Esperimento 64: tabelle (risultati.txt) e figura di sintesi (rall_sintesi.png).

Uso: GA10_LATO=16 PYTHONPATH=../../.. python grafici.py
"""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import rall
from difficolta import COMPITI

CP = list(COMPITI)
carica = lambda p: [json.loads(l) for l in open(os.path.join(H, "rall", p))] if os.path.exists(os.path.join(H, "rall", p)) else []
A = carica("analisi.jsonl"); B = carica("batteria.jsonl"); PO = carica("poche.jsonl")
BASI = [b for b in rall.BASI if any(r["base"] == b for r in A + B)]
fb = lambda b: f"{b:g}".replace(".", ",")
dec = lambda b, cp, k: [r[k] for r in A if r["misura"] == "decodificatore" and r["base"] == b and r["compito"] == cp]
let = lambda b, cp, reg, eta: [r for r in A if r["misura"] == "lettura" and r["base"] == b and r["compito"] == cp
                               and r["regola"] == reg and r["eta"] == eta]
m = lambda v, d=2: f"{np.mean(v):.{d}f}" if len(v) else "—"
L = []


def cella(rr):
    if not rr: return "—"
    p = [r["prove_al_90"] for r in rr if r["prove_al_90"] is not None]
    return (f"{sum(r['ultime_200'] >= 0.9 for r in rr)}/{len(rr)} ({int(np.median(p)) if p else '—'}) "
            f"{np.mean([r['ultime_200'] for r in rr]):.2f}")


L += ["## Decodificatore ideale (accuratezza sulle prove 1.000–1.499, media dei 3 cubi)\n",
      "| compito | " + " | ".join(f"base {fb(b)}: cubo / + esp." for b in BASI) + " |", "|---|" + "---|" * len(BASI)]
for cp in CP:
    L.append(f"| {cp} | " + " | ".join(f"{m(dec(b, cp, 'dec_cubo'))} / {m(dec(b, cp, 'dec_esp'))}" for b in BASI) + " |")
L.append(f"| **media** | " + " | ".join(f"{m(sum((dec(b, c, 'dec_cubo') for c in CP), []))} / "
                                       f"{m(sum((dec(b, c, 'dec_esp') for c in CP), []))}" for b in BASI) + " |")

for reg, eta in rall.LETTURE + (("mescolate", 1.0),):
    L += [f"\n## Lettura «{reg}», η {fb(eta)} (6 casi: 3 cubi × 2 semi d'uscita)\n",
          "| compito | " + " | ".join(f"base {fb(b)}" for b in BASI) + " |", "|---|" + "---|" * len(BASI)]
    for cp in CP:
        L.append(f"| {cp} | " + " | ".join(cella(let(b, cp, reg, eta)) for b in BASI) + " |")
    tot = lambda b: sum((let(b, c, reg, eta) for c in CP), [])
    L.append("| **stabili, media** | " + " | ".join(
        f"{sum(r['ultime_200'] >= 0.9 for r in tot(b))}/{len(tot(b))}, {m([r['ultime_200'] for r in tot(b)])}" for b in BASI) + " |")
L.append("\nCelle: casi stabili (ultime 200 ≥ 0,9) / casi (mediana delle prove al 90%) media delle ultime 200.")

# decodificatore con poche prove
po = lambda b, cp, fe, k: [r["acc"] for r in PO if r["base"] == b and r["compito"] == cp and r["feature"] == fe and r["prove"] == k]
if PO:
    for fe in ("cubo", "cubo + espansione"):
        L += [f"\n## Decodificatore con poche prove di allenamento, feature «{fe}» (media dei 3 cubi; 32 / 64 / 128 prove)\n",
              "| compito | " + " | ".join(f"base {fb(b)}" for b in BASI) + " |", "|---|" + "---|" * len(BASI)]
        for cp in CP:
            L.append(f"| {cp} | " + " | ".join(" / ".join(m(po(b, cp, fe, k)) for k in (32, 64, 128)) for b in BASI) + " |")
        L.append("| **media** | " + " | ".join(" / ".join(m(sum((po(b, c, fe, k) for c in CP), [])) for k in (32, 64, 128))
                                            for b in BASI) + " |")

# batteria
by = {}
for r in B:
    by.setdefault((r["base"], r["seed"]), {})[r["task"]] = r
SC = {}
if B:
    ga11 = rall._batteria_setup()
    for (b, s), rr in by.items():
        if all(t in rr for t in ga11.TASKS):
            SC[(b, s)] = ga11.score(rr)
    L += ["\n## Batteria della baseline 7 a 16³ (media dei semi completi)\n",
          "| base | semi | (S v2 + L)/2 | S v2 | L | MC300 | accumulo | mem. lavoro | ritmo v2 | attività a riposo | cv a riposo |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for b in BASI:
        ss = sorted(s for (bb, s) in SC if bb == b)
        if not ss: continue
        g = lambda f, d=3: m([f(s) for s in ss], d)
        L.append(f"| {fb(b)} | {len(ss)} | {g(lambda s: SC[(b, s)][0])} | {g(lambda s: SC[(b, s)][1])} | "
                 f"{g(lambda s: SC[(b, s)][2])} | {g(lambda s: by[(b, s)]['base']['mc300'], 1)} | "
                 f"{g(lambda s: SC[(b, s)][3]['acc400'])} | {g(lambda s: SC[(b, s)][3]['wm'])} | "
                 f"{g(lambda s: SC[(b, s)][3]['ritmo'])} | {g(lambda s: by[(b, s)]['riposo']['act'])} | "
                 f"{np.mean([by[(b, s)]['riposo']['cv'] for s in ss]):.1e} |")
    BC = carica("controllo/batteria.jsonl"); byc = {}
    for r in BC:
        byc.setdefault(r["seed"], {})[r["task"]] = r
    sc = {s: ga11.score(rr) for s, rr in byc.items() if all(t in rr for t in ga11.TASKS)}
    if sc:
        ss = sorted(sc); g = lambda f, d=3: m([f(s) for s in ss], d)
        L.append(f"| 1,3, rami seme + 100 | {len(ss)} | {g(lambda s: sc[s][0])} | {g(lambda s: sc[s][1])} | "
                 f"{g(lambda s: sc[s][2])} | {g(lambda s: byc[s]['base']['mc300'], 1)} | {g(lambda s: sc[s][3]['acc400'])} | "
                 f"{g(lambda s: sc[s][3]['wm'])} | {g(lambda s: sc[s][3]['ritmo'])} | {g(lambda s: byc[s]['riposo']['act'])} | "
                 f"{np.mean([byc[s]['riposo']['cv'] for s in ss]):.1e} |")
        L.append("\nControllo, per seme: " + ", ".join(f"s{s} {sc[s][0]:.3f}" for s in ss))
    L.append("\nPer seme, (S v2 + L)/2: " + "; ".join(
        f"base {fb(b)}: " + ", ".join(f"s{s} {SC[(b, s)][0]:.3f}" for s in sorted(s for (bb, s) in SC if bb == b))
        for b in BASI if any(bb == b for bb, _ in SC)))

# controllo: base 1,3 con un altro seme dei rami (rall_seed = seme + 100)
AC = carica("controllo/analisi.jsonl"); PC = carica("controllo/poche.jsonl")
if AC:
    def riga(nome, AA, PP, b):
        lt = lambda cp, reg: [r for r in AA if r["misura"] == "lettura" and r["base"] == b and r["compito"] == cp
                              and r["regola"] == reg and r["eta"] == 1.0]
        tot = lambda reg: sum((lt(c, reg) for c in CP), [])
        pq = lambda fe, k: [r["acc"] for r in PP if r["base"] == b and r["feature"] == fe and r["prove"] == k]
        dc = [r["dec_cubo"] for r in AA if r["misura"] == "decodificatore" and r["base"] == b and r["compito"] == "parità"]
        return (f"| {nome} | {sum(r['ultime_200'] >= 0.9 for r in tot('delta'))}/48 | {cella(lt('parità', 'delta'))} | "
                f"{cella(lt('XOR 1-2', 'delta'))} | {sum(r['ultime_200'] >= 0.9 for r in tot('delta, cubo'))}/48 | "
                f"{cella(lt('XOR 2-3', 'delta, cubo'))} | {cella(lt('XOR 1-2', 'delta, cubo'))} | {m(dc)} | "
                f"{m(pq('cubo', 32))} / {m(pq('cubo', 64))} / {m(pq('cubo', 128))} |")
    L += ["\n## Controllo del seme dei rami (base 1,3, rall_seed = seme della rete + 100)\n",
          "| rete | delta η 1: stabili | parità | XOR 1-2 | solo cubo η 1: stabili | XOR 2-3 | XOR 1-2 | "
          "decodificatore, parità, solo cubo | poche prove, solo cubo, media (32 / 64 / 128) |",
          "|---|---|---|---|---|---|---|---|---|",
          riga("base 1 (baseline 7)", A, PO, 1.0), riga("base 1,3, rami seme + 0", A, PO, 1.3),
          riga("base 1,3, rami seme + 100", AC, PC, 1.3)]

txt = "# Esperimento 64, Rall semplificato: risultati\n\n" + "\n".join(L) + "\n"
open(os.path.join(H, "risultati.txt"), "w").write(txt); print(txt)

# ------------------------------------------------------------------ figura
fig, ax = plt.subplots(2, 4, figsize=(21, 9.5))
x = np.arange(len(BASI)); cm = plt.get_cmap("tab10")
pannelli = [("a. decodificatore ideale, solo cubo", lambda b, cp: dec(b, cp, "dec_cubo")),
            ("b. lettura delta, η 1 (cubo + espansione)", lambda b, cp: [r["ultime_200"] for r in let(b, cp, "delta", 1.0)]),
            ("c. lettura delta, η 1, solo cubo", lambda b, cp: [r["ultime_200"] for r in let(b, cp, "delta, cubo", 1.0)])]
for k, (tit, f) in enumerate(pannelli):
    a = ax[0, k]
    for i, cp in enumerate(CP):
        v = [np.mean(f(b, cp)) if f(b, cp) else np.nan for b in BASI]
        a.plot(x, v, "-o", color=cm(i), lw=2, ms=6, label=cp)
    a.set_title(tit, loc="left"); a.set_xticks(x, [fb(b) for b in BASI]); a.set_xlabel("base")
    a.set_ylim(0.4, 1.02); a.axhline(0.5, color="#999", lw=1, ls=":"); a.grid(alpha=0.3)
ax[0, 0].set_ylabel("accuratezza (media dei casi)")
ax[0, 2].legend(fontsize=8, loc="lower left", ncol=2)
cb = plt.get_cmap("viridis")
a = ax[0, 3]
for i, b in enumerate(BASI):
    rr = let(b, "parità", "delta", 1.0)
    if not rr: continue
    v = np.mean([r["acc"] for r in rr], axis=0)
    a.plot(50 * np.arange(1, len(v) + 1), v, color=cb(i / max(1, len(BASI) - 1)), lw=2, label=f"base {fb(b)}")
a.set_title("d. parità, lettura delta η 1 (media dei 6 casi)", loc="left"); a.set_xlabel("prova")
a.set_ylim(0.4, 1.02); a.axhline(0.9, color="#999", lw=1, ls=":"); a.grid(alpha=0.3); a.legend(fontsize=8)

a = ax[1, 0]
for s in (0, 1, 2):
    v = [SC[(b, s)][0] if (b, s) in SC else np.nan for b in BASI]
    a.plot(x, v, "-o", lw=2, ms=6, color=cm(s), label=f"seme {s}")
a.set_title("e. batteria, (S v2 + L)/2", loc="left"); a.set_xticks(x, [fb(b) for b in BASI]); a.set_xlabel("base")
a.grid(alpha=0.3); a.legend(fontsize=8)
a = ax[1, 1]
for s in (0, 1, 2):
    v = [by[(b, s)]["base"]["mc300"] if "base" in by.get((b, s), {}) else np.nan for b in BASI]
    a.plot(x, v, "-o", lw=2, ms=6, color=cm(s), label=f"seme {s}")
a.set_title("f. capacità di memoria MC300", loc="left"); a.set_xticks(x, [fb(b) for b in BASI]); a.set_xlabel("base")
a.grid(alpha=0.3); a.legend(fontsize=8)
a = ax[1, 2]          # a 16³ la baseline 7 a riposo è quasi ferma (cv ~1e-6): lo spettro qui non dice nulla
for k, (nome, f) in enumerate((("memoria di lavoro", lambda b, s: SC[(b, s)][3]["wm"]),
                               ("accumulo", lambda b, s: SC[(b, s)][3]["acc400"]),
                               ("S v2", lambda b, s: SC[(b, s)][1]))):
    v = [np.mean([f(b, s) for s in (0, 1, 2) if (b, s) in SC]) if any((b, s) in SC for s in (0, 1, 2)) else np.nan for b in BASI]
    a.plot(x, v, "-o", lw=2, ms=6, color=cm(k + 3), label=nome)
a.set_title("g. batteria: parti (media dei 3 semi)", loc="left"); a.set_xticks(x, [fb(b) for b in BASI]); a.set_xlabel("base")
a.set_ylim(0.4, 1.02); a.grid(alpha=0.3); a.legend(fontsize=8)
a = ax[1, 3]
for i, b in enumerate(BASI):
    for fe, ls in (("cubo", "-"), ("cubo + espansione", "--")):
        v = [np.mean(sum((po(b, c, fe, k) for c in CP), [])) if po(b, CP[0], fe, k) else np.nan for k in rall.POCHE]
        a.plot(rall.POCHE, v, ls, marker="o", ms=5, lw=2, color=cb(i / max(1, len(BASI) - 1)),
               label=f"base {fb(b)}" if fe == "cubo" else None)
a.set_xscale("log", base=2); a.set_xticks(rall.POCHE, [str(k) for k in rall.POCHE])
a.set_title("h. decodificatore con poche prove (media 8 compiti)\n— solo cubo, - - cubo + espansione", loc="left")
a.set_xlabel("prove di allenamento"); a.grid(alpha=0.3); a.legend(fontsize=8)
fig.suptitle("Prova 64, Rall semplificato: peso efficace w · base^(−g), g generazione del ramo (1–3), media 1", x=0.01, ha="left")
fig.tight_layout(); fig.savefig(os.path.join(H, "rall_sintesi.png"), dpi=110)
