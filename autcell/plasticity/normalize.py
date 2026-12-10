"""Normalizzazione sinaptica omeostatica (docs/model.md §4.5).

Per ogni neurone vivo le afferenze eccitatorie (w > 0) vengono riscalate perché sommino a
``target_e`` e le inibitorie (w < 0) perché il loro modulo sommi a ``target_i`` (Turrigiano e
colleghi 1998; SORN, Lazar e colleghi 2009). Un peso nullo resta nullo, il segno non cambia.
"""

from __future__ import annotations

import numpy as np


def targets(config, K: int) -> tuple[float, float]:
    """(W_E, W_I): dalla configurazione, o 0 = valore atteso iniziale (weight_mean · K · quota)."""
    nc, ic = config.plasticity.normalize, config.init
    te = nc.target_e or ic.weight_mean * K * (1.0 - ic.inhibitory_fraction)
    ti = nc.target_i or ic.weight_mean * K * ic.inhibitory_fraction
    return float(te), float(ti)


def normalize(w: np.ndarray, alive: np.ndarray, te: float, ti: float, w_max: float) -> np.ndarray:
    pos = np.maximum(w, np.float32(0.0))
    neg = np.minimum(w, np.float32(0.0))
    se = pos.sum(axis=0, dtype=np.float32)
    si = -neg.sum(axis=0, dtype=np.float32)
    fe = np.where(se > 0, np.float32(te) / np.where(se > 0, se, np.float32(1.0)), np.float32(1.0)).astype(np.float32)
    fi = np.where(si > 0, np.float32(ti) / np.where(si > 0, si, np.float32(1.0)), np.float32(1.0)).astype(np.float32)
    fe = np.where(alive, fe, np.float32(1.0))
    fi = np.where(alive, fi, np.float32(1.0))
    out = (pos * fe + neg * fi).astype(np.float32)
    return np.clip(out, -np.float32(w_max), np.float32(w_max)).astype(np.float32)
