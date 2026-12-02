"""Legge di Kandel: facilitazione eterosinaptica (docs/model.md §4.2)."""

from __future__ import annotations

import numpy as np


def delta(p: np.ndarray, w: np.ndarray, m: np.ndarray, rate: float) -> np.ndarray:
    """Δw[a, i] = (η/K) · sgn(w[a, i]) · |p[a, i]| · Σ_b M[a, b] · |p[b, i] · w[b, i]|.

    ``m`` è la matrice K×K di ``Topology.kandel_matrix`` (diagonale nulla): la somma
    su ``b`` per tutta la rete è un unico prodotto di matrici.
    """
    K = w.shape[0]
    q = np.abs(p * w).reshape(K, -1)
    s = (m @ q).reshape(w.shape)
    return (np.float32(rate / K) * np.sign(w) * np.abs(p) * s).astype(np.float32)
