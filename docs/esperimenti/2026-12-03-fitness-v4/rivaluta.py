"""Rivaluta con la fitness v4 le tracce del giro 4 (rigenerate da rigenera.py).

Controlla prima che il punteggio v3 ricalcolato coincida con quello registrato dal GA e
dalla prova di robustezza; poi calcola la v4 e la fitness con lo stesso cancello sul caos
(λ registrato). Risultato: rivalutazione.jsonl.
"""
import os, sys, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
G4 = os.path.join(HERE, "../2026-12-03-evolutivo-membrana")
sys.path.insert(0, HERE); sys.path.insert(0, G4)
import eegscore3 as v3, eegscore4 as v4

SKIP = 1500
T = np.load(os.path.join(HERE, "tracce.npz"))
rec = {}
for r in map(json.loads, open(os.path.join(G4, "individui.jsonl"))):
    rec[f"{r['key']}_s0"] = dict(key=r["key"], seed=0, ind=r["ind"], eeg3=r["info"].get("eeg", 0.0) if r["fitness"] > 0 or "eeg" in r["info"] else 0.0,
                                 lyap=r["info"].get("lyap", float("nan")), fit3=r["fitness"])
for r in map(json.loads, open(os.path.join(G4, "robustezza.jsonl"))):
    rec[f"{r['key']}_s{r['seed']}"] = dict(key=r["key"], seed=r["seed"], ind=r["ind"], eeg3=r["eeg"], lyap=r["lyap"], fit3=r["fitness"])

rows, maxdiff = [], 0.0
for name, r in rec.items():
    x = T[name].astype(float)[SKIP:]
    e3, _ = v3.score(x); e4, ft = v4.score(x)
    maxdiff = max(maxdiff, abs(e3 - r["eeg3"]))
    g = v4.chaos_gate(r["lyap"]) if r["lyap"] == r["lyap"] else 0.0
    rows.append(dict(name=name, key=r["key"], seed=r["seed"], gain=r["ind"]["gain"], alpha=r["ind"].get("alpha", 1.0),
                     lyap=r["lyap"], eeg3=round(e3, 4), fit3=r["fit3"], eeg4=round(e4, 4), fit4=round(e4 * g, 4),
                     beta=round(ft.get("beta", np.nan), 3), beta_low=round(ft.get("beta_low", np.nan), 3),
                     fpeak=round(ft.get("fpeak", np.nan), 4), fondo_basso=ft.get("fondo_basso")))
print(f"differenza massima v3 ricalcolato / registrato: {maxdiff:.2e}")
with open(os.path.join(HERE, "rivalutazione.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")
