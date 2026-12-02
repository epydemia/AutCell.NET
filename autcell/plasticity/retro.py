"""Retrodiffusione di un fattore "ormonale" (docs/model.md §4.3)."""

from __future__ import annotations

import numpy as np

from ..topology import Topology


def update_concentration(conc: np.ndarray, y: np.ndarray, decay: float) -> np.ndarray:
    """C ← (C + y) / der."""
    return ((conc + y) / np.float32(decay)).astype(np.float32)


def diffuse(topo: Topology, conc: np.ndarray) -> np.ndarray:
    """Ĉ(i) = C(i) + Σ_a C(i + d_a) / ||d_a||²  (diffusione sferica nell'intorno)."""
    out = conc.astype(np.float32, copy=True)
    for d, k in zip(topo.offsets, topo.diffusion_weights()):
        out += k * topo.shift(conc, d)
    return out


def delta(p: np.ndarray, w: np.ndarray, conc_hat: np.ndarray, rate: float) -> np.ndarray:
    """Δw[a, i] = (η/K) · sgn(w[a, i]) · Ĉ(i) · p[a, i]."""
    K = w.shape[0]
    return (np.float32(rate / K) * np.sign(w) * conc_hat * p).astype(np.float32)
