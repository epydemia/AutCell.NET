"""Esperimento 36: calibrazione del punteggio ritmo v2 su segnali sintetici (regola di CLAUDE.md).

Uso: python sintetici.py     → sintetici.json e tabella a schermo.
Segnali di 200 "neuroni" sul compito ritmo60 (13.200 cicli, stesso rhythm() del pacchetto):
oscillatori veri (continuano nel silenzio), un oscillatore smorzato, due orologi a "cellule del
tempo" (ogni neurone scatta a un istante diverso dopo l'ultimo battito: sanno solo quanto tempo
è passato), rumore. Un oscillatore deve passare, un orologio no, a qualunque ampiezza.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.abspath(os.path.join(HERE, "../../..")))
import numpy as np
import autcell.analysis.long_tasks as LT

T, P, n = 13_200, 60, 200
U, phase, part = LT.rhythm(T, P, np.random.default_rng(1003))
since = np.zeros(T); last = -10**6
for t in range(T):
    last = t if U[t, 0] > 0 else last
    since[t] = t - last
rng = np.random.default_rng(0)
ph, c, w, sg = rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 260, n), rng.uniform(5, 30, n), rng.choice([-1, 1], n)
decay = np.exp(-np.where(part == 2, since - P, 0) / 100.0)[:, None]
CASES = {
    "oscillatore 0,05": 0.3 + 0.05 * np.cos(phase[:, None] + ph),
    "oscillatore 0,01": 0.3 + 0.01 * np.cos(phase[:, None] + ph),
    "oscillatore smorzato (τ 100)": 0.3 + 0.05 * decay * np.cos(phase[:, None] + ph),
    "cellule del tempo 0,05": 0.3 + 0.05 * sg * np.tanh((since[:, None] - c) / w),
    "cellule del tempo 0,001": 0.3 + 0.001 * sg * np.tanh((since[:, None] - c) / w),
    "rumore": 0.3 + 0.05 * rng.standard_normal((T, n)),
}
res = {}
print(f"{'segnale':30s} {'v1 R_off':>8s} {'v2 R_off':>8s} {'con rumore':>10s} {'finto':>6s} {'v2 R_on':>7s}")
for k, X in CASES.items():
    v1, v2 = LT.score_rhythm(X, phase, part, 2000), LT.score_rhythm_v2(X, phase, part, 2000)
    res[k] = dict(v1=v1, v2=v2)
    print(f"{k:30s} {v1['rhythm_R_off']:8.2f} {v2['rhythm_R_off_v2']:8.2f} {v2['rhythm_R_off_noisy']:10.2f} "
          f"{v2['rhythm_R_off_fake']:6.2f} {v2['rhythm_R_on_v2']:7.2f}")
json.dump(res, open(os.path.join(HERE, "sintetici.json"), "w"), indent=1, ensure_ascii=False)
