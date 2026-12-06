"""Topologia: griglia 3D, offset del vicinato, livelli, spostamenti (docs/model.md §1)."""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Topology:
    """Vicinato cubico di raggio ``levels`` su una griglia ``shape``.

    ``offsets[a]`` è lo spostamento del presinaptico della sinapsi ``a`` rispetto al
    neurone postsinaptico; gli offset sono in ordine lessicografico, quindi
    l'opposto di ``a`` è ``K - 1 - a``.
    """

    shape: tuple[int, int, int]
    levels: int
    periodic: bool
    offsets: np.ndarray  # (K, 3) int
    level_of: np.ndarray  # (K,) int, distanza di Chebyshev 1..levels
    delay_of: np.ndarray  # (K,) int, ritardo assonale in cicli (= level_of, oppure 1)

    @classmethod
    def build(cls, shape: tuple[int, int, int], levels: int, periodic: bool = True,
              delays: str = "level") -> "Topology":
        r = range(-levels, levels + 1)
        offsets = np.array([d for d in itertools.product(r, r, r) if d != (0, 0, 0)], dtype=np.int64)
        level_of = np.abs(offsets).max(axis=1)
        delay_of = level_of.copy() if delays == "level" else np.ones_like(level_of)
        return cls(tuple(int(n) for n in shape), int(levels), bool(periodic), offsets, level_of, delay_of)

    @property
    def K(self) -> int:
        return len(self.offsets)

    @property
    def n_neurons(self) -> int:
        return int(np.prod(self.shape))

    def opposite(self, a: int) -> int:
        return self.K - 1 - a

    def kandel_matrix(self) -> np.ndarray:
        """M[a, b] = 1 / ||d_a - d_b||^2, diagonale nulla (docs/model.md §4.2)."""
        diff = self.offsets[:, None, :] - self.offsets[None, :, :]
        dist2 = (diff**2).sum(axis=-1).astype(np.float64)
        with np.errstate(divide="ignore"):
            m = np.where(dist2 > 0, 1.0 / dist2, 0.0)
        return m.astype(np.float32)

    def diffusion_weights(self) -> np.ndarray:
        """Peso 1 / ||d_a||^2 di ciascun offset nella diffusione sferica (§4.3)."""
        return (1.0 / (self.offsets**2).sum(axis=1)).astype(np.float32)

    def shift(self, arr: np.ndarray, d) -> np.ndarray:
        """Restituisce ``out[i] = arr[i + d]`` sugli ultimi tre assi.

        Con bordi periodici gli indici si richiudono; con bordi aperti le celle
        fuori dalla griglia valgono 0.
        """
        if self.periodic:
            return np.roll(arr, shift=tuple(-int(x) for x in d), axis=(-3, -2, -1))
        out = np.zeros_like(arr)
        src, dst = [], []
        for x, n in zip(d, arr.shape[-3:]):
            x = int(x)
            if abs(x) >= n:
                return out
            if x >= 0:
                src.append(slice(x, n))
                dst.append(slice(0, n - x))
            else:
                src.append(slice(0, n + x))
                dst.append(slice(-x, n))
        out[(..., *dst)] = arr[(..., *src)]
        return out
