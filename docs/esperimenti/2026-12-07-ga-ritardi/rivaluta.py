"""Esperimento 29, parte preliminare: le reti delle prove 26–28 con il punteggio breve v2.

S v2 = (min(MC300/60, 1) + min(C2/200, 1) + (1 − NARMA)) / 3, con MC300 e C2 della prova 28
(1.000 neuroni letti, 30.000 cicli) e NARMA del compito base delle prove 26–27 (stessa rete,
stesso seme). L dalle stesse prove. Uso: python rivaluta.py > rivaluta.txt
"""
import os, sys, json, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
from autcell.analysis.tasks import short_score_v2

E = os.path.join(HERE, "..")
R28 = [json.loads(l) for l in open(os.path.join(E, "2026-12-07-mc-lunga/mc_lunga/mc_lunga.jsonl"))]
OLD = collections.defaultdict(dict)    # (nome, cond, lato, seme) -> compito -> riga
for f in ("2026-12-06-lontane/lontane/lontane.jsonl", "2026-12-07-ritardi-var/ritardi_var/ritardi_var.jsonl",
          "2026-12-07-ritardi-var/conferma/ritardi_var.jsonl"):
    for l in open(os.path.join(E, f)):
        r = json.loads(l)
        if r["task"] not in ("base", "accumulo", "memoria", "ritmo60"): continue
        lato = 32 if "32³" in r["cond"] else 16
        OLD[(r["nome"], r["cond"].replace("32³ ", ""), lato, r["seed"])][r["task"]] = r


def perf(r):
    return (min(r["mc"] / 25, 1) + min(r["qc"] / 12, 1) + min(r["xc"] / 12, 1) + max(0, 1 - r["narma"])) / 4


def L(o):
    a = o["accumulo"]["acc_r2"]; a = a.get("400", a.get(400))
    b = o["memoria"]["wm_acc_bins"]
    wm = min(max(((b["200-400"] + b["400-700"]) / 2 - 0.25) / 0.75, 0), 1)
    return (min(max(a, 0), 1) + wm + o["ritmo60"]["rhythm_R_off"]) / 3


rows = collections.defaultdict(list)
for r in R28:
    o = OLD[(r["nome"], r["cond"], r["lato"], r["seed"])]
    c = dict(r["lettori"]["1000"], narma_nrmse=o["base"]["narma"])
    s1, s2, l = perf(o["base"]), short_score_v2(c), L(o)
    rows[(r["nome"], r["cond"], r["lato"])].append((s1, s2, l, (s1 + l) / 2, (s2 + l) / 2, c["mc300"], c["c2"], c["narma_nrmse"]))
print("Reti delle prove 26–28: punteggio breve vecchio (S) e v2, e (S+L)/2 con l'uno e con l'altro (medie sui semi)\n")
print(f"{'rete':32} semi {'MC300':>6} {'C2':>6} {'NARMA':>6} {'S':>5} {'S v2':>5} {'L':>5} {'(S+L)/2':>8} {'v2':>6}")
for k, v in sorted(rows.items(), key=lambda kv: -np.mean([x[4] for x in kv[1]])):
    m = np.mean(v, axis=0)
    print(f"{k[0] + ' ' + k[1] + f' {k[2]}³':32} {len(v):4d} {m[5]:6.1f} {m[6]:6.1f} {m[7]:6.2f} {m[0]:5.2f} {m[1]:5.2f} {m[2]:5.2f} {m[3]:8.3f} {m[4]:6.3f}")
