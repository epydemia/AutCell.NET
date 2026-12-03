"""Misure registrate durante la simulazione (docs/model.md §7)."""

from __future__ import annotations

import numpy as np

from .topology import Topology

HIST_BINS = 21  # classi su [-1, 1], come l'istogramma `dps` dell'originale


class Recorder:
    """Accumula le serie temporali; esportabile/ripristinabile come dict di array."""

    SERIES = ("global_activity", "mean_activity", "alive", "mean_theta", "mean_abs_w")

    def __init__(self, topo: Topology, electrodes, histogram_every: int, record_weights: bool, w_max: float,
                 weight_stats_every: int = 1):
        self.topo = topo
        self.weight_stats_every = weight_stats_every
        self.electrodes = [tuple(e) for e in electrodes]
        self.histogram_every = histogram_every
        self.record_weights = record_weights
        self.edges = np.linspace(-w_max, w_max, HIST_BINS + 1)
        self.data: dict[str, list] = {k: [] for k in self.SERIES}
        self.data.update(hist_steps=[], weight_hist=[], electrode_y=[], electrode_theta=[], electrode_w=[])

    def record(self, t: int, y: np.ndarray, theta: np.ndarray, alive: np.ndarray, w: np.ndarray) -> None:
        """Registra il ciclo ``t`` (indice da 0)."""
        n_alive = int(alive.sum())
        gl = float(y.sum(dtype=np.float64))
        d = self.data
        d["global_activity"].append(gl)
        d["mean_activity"].append(gl / max(n_alive, 1))
        d["alive"].append(n_alive)
        d["mean_theta"].append(float(theta[alive].mean()) if n_alive else 0.0)
        # |w| medio legge tutti i pesi: con weight_stats_every > 1 solo ogni N cicli (NaN negli altri)
        if t % self.weight_stats_every == 0:
            d["mean_abs_w"].append(float(np.abs(w).mean(dtype=np.float64)))
        else:
            d["mean_abs_w"].append(float("nan"))
        if self.electrodes:
            idx = tuple(np.array(self.electrodes).T)
            d["electrode_y"].append(y[idx].copy())
            d["electrode_theta"].append(theta[idx].copy())
            if self.record_weights:
                d["electrode_w"].append(w[(slice(None), *idx)].T.copy())
        if self.histogram_every and (t + 1) % self.histogram_every == 0:
            d["hist_steps"].append(t)
            d["weight_hist"].append(self.weight_histogram(w))

    def weight_histogram(self, w: np.ndarray) -> np.ndarray:
        """Istogramma dei pesi per livello: array (levels, HIST_BINS)."""
        out = np.zeros((self.topo.levels, HIST_BINS), dtype=np.int64)
        for lvl in range(1, self.topo.levels + 1):
            sel = w[self.topo.level_of == lvl]
            out[lvl - 1], _ = np.histogram(sel, bins=self.edges)
        return out

    def to_arrays(self) -> dict[str, np.ndarray]:
        n_e = len(self.electrodes)
        K, L = self.topo.K, self.topo.levels
        empty = {
            "hist_steps": np.zeros(0, np.int64),
            "weight_hist": np.zeros((0, L, HIST_BINS), np.int64),
            "electrode_y": np.zeros((0, n_e), np.float32),
            "electrode_theta": np.zeros((0, n_e), np.float32),
            "electrode_w": np.zeros((0, n_e, K), np.float32),
        }
        out = {}
        for k, v in self.data.items():
            out[k] = np.asarray(v) if len(v) else empty.get(k, np.zeros(0))
        out["electrodes"] = np.array(self.electrodes, dtype=np.int64).reshape(-1, 3)
        out["hist_edges"] = self.edges
        return out

    def load_arrays(self, arrays: dict[str, np.ndarray]) -> None:
        for k in self.data:
            self.data[k] = list(arrays[k]) if k in arrays else []
