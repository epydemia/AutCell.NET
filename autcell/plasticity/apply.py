"""Applicazione delle variazioni dei pesi (docs/model.md §4)."""

from __future__ import annotations

import numpy as np


def apply_delta(
    w: np.ndarray, dw: np.ndarray, alive: np.ndarray, w_max: float, preserve_sign: bool
) -> np.ndarray:
    """w ← clip(w + Δw) solo per i neuroni postsinaptici vivi.

    Con ``preserve_sign`` le sinapsi eccitatorie restano in [0, w_max] e le
    inibitorie in [−w_max, 0]; una sinapsi arrivata a 0 resta 0 (tutte le leggi
    sono proporzionali a sgn(w)).
    """
    new = w + dw * alive
    if preserve_sign:
        new = np.where(w >= 0, np.clip(new, 0.0, w_max), np.clip(new, -w_max, 0.0))
    else:
        new = np.clip(new, -w_max, w_max)
    return new.astype(np.float32)
