"""Controllo: configs/baseline7.toml dà la stessa rete dei run della prova 51.

Nella prova 51 la rete "norm., k 1,12" è la baseline 6 con la normalizzazione accesa e, dopo la
costruzione, gain_map × k e scala d'ingresso / k (ga11._init_k). Qui si costruisce:
  A. configs/baseline6.toml + normalizzazione, poi la stessa toppa di ga11._init_k;
  B. configs/baseline7.toml, senza toppe;
e si confrontano le mappe per neurone (32³ e 16³) e l'attività in 600 cicli con un ingresso a
impulsi casuali (16³).

Uso: PYTHONPATH=../../.. python controllo_baseline7.py
"""
import os
import numpy as np
from autcell.config import Config
from autcell.simulation import Simulation

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../..")
K = 1.12


def coppia(lato):
    a = Config.load(os.path.join(ROOT, "configs/baseline6.toml"))
    b = Config.load(os.path.join(ROOT, "configs/baseline7.toml"))
    a.plasticity.normalize.enabled = True
    for c in (a, b):
        c.grid.shape = [lato] * 3
        c.validate()
    A, B = Simulation(a), Simulation(b)
    A.gain_map = (A.gain_map * np.float32(K)).astype(np.float32)          # come ga11._init_k
    A.input_scale = (A.input_scale / np.float32(K)).astype(np.float32)
    return A, B


def rel(x, y):
    return float(np.max(np.abs(x.astype(np.float64) - y.astype(np.float64)) / np.maximum(np.abs(y), 1e-30)))


for lato in (32, 16):
    A, B = coppia(lato)
    print(f"{lato}³: guadagno, errore relativo massimo {rel(A.gain_map, B.gain_map):.1e}; "
          f"scala d'ingresso {rel(A.input_scale, B.input_scale):.1e}; "
          f"pesi iniziali identici {np.array_equal(A.state.w, B.state.w)}; "
          f"η della soglia identica {np.array_equal(A.th_rate_map, B.th_rate_map)}; "
          f"α identica {np.array_equal(A.alpha, B.alpha)}")

A, B = coppia(16)
rng = np.random.default_rng(0)
mA, mB, dmax = [], [], 0.0
for t in range(600):
    ext = (rng.random(A.topo.shape) < 0.05).astype(np.float32) * np.float32(0.3) if t % 40 < 20 else None
    A.ext = B.ext = ext
    A.step(); B.step()
    yA, yB = A.state.last_activity.astype(np.float64), B.state.last_activity.astype(np.float64)
    mA.append(yA.mean()); mB.append(yB.mean()); dmax = max(dmax, float(np.abs(yA - yB).max()))
print(f"16³, 600 cicli: attività media A {np.mean(mA):.5f}, B {np.mean(mB):.5f}; "
      f"differenza massima per neurone {dmax:.1e}; pesi finali, differenza massima "
      f"{float(np.abs(A.state.w - B.state.w).max()):.1e}")
