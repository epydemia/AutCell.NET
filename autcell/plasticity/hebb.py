"""Legge di Hebb con dimenticanza (docs/model.md §4.1)."""

from __future__ import annotations

import numpy as np


def delta(p: np.ndarray, y: np.ndarray, w: np.ndarray, rate: float, forget: float) -> np.ndarray:
    """Δw[a, i] = η · (p[a, i] · y(i) · sgn(w[a, i]) − forget² · w[a, i])."""
    lam = np.float32(forget * forget)
    return (np.float32(rate) * (p * y * np.sign(w) - lam * w)).astype(np.float32)
