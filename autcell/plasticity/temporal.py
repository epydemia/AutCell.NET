"""Hebb temporale (docs/model.md §4.7): premia "prima il presinaptico, poi il postsinaptico".

    Δw[a, i] = η_T · sgn(w[a, i]) · ( p[a, i](t − 1) · y(i, t) − p[a, i](t) · y(i, t − 1) )

È l'equivalente a tasso della STDP (Izhikevich 2006, gruppi policroni con i ritardi).
"""

from __future__ import annotations

import numpy as np


def delta(p, p_prev, y, y_prev, w, rate: float) -> np.ndarray:
    return (np.float32(rate) * np.sign(w) * (p_prev * y - p * y_prev)).astype(np.float32)
