"""Topologia: griglia 3D, offset del vicinato, livelli, spostamenti (docs/model.md §1)."""

from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Topology:
    """Vicinato cubico di raggio ``levels`` su una griglia ``shape``, più eventuali
    connessioni lontane.

    ``offsets[a]`` è lo spostamento del presinaptico della sinapsi ``a`` rispetto al
    neurone postsinaptico. I primi ``n_local`` sono il vicinato locale, in ordine
    lessicografico (l'opposto di ``a`` è ``n_local - 1 - a``); dopo vengono gli offset
    delle connessioni lontane (``grid.long_range``, docs/model.md §1.1), uguali per tutti
    i neuroni, con ``level_of`` = distanza di Chebyshev.
    """

    shape: tuple[int, int, int]
    levels: int
    periodic: bool
    offsets: np.ndarray  # (K, 3) int
    level_of: np.ndarray  # (K,) int, distanza di Chebyshev 1..levels
    delay_of: np.ndarray  # (K,) int, ritardo assonale in cicli (= level_of, oppure 1)
    n_local: int = -1     # sinapsi del vicinato locale (le prime); -1 = tutte
    delay_jitter: int = 0
    # (K, *shape) ritardo di ogni sinapsi di ogni neurone, se eterogeneo (grid.delay_jitter);
    # None = delay_of per tutti i neuroni
    delay_map: np.ndarray | None = None

    @classmethod
    def build(cls, shape: tuple[int, int, int], levels: int, periodic: bool = True,
              delays: str = "level", long_range: int = 0, long_min: int = 4, long_max: int = 7,
              long_delays: str = "distance", long_seed: int = 0, delay_jitter: int = 0,
              delay_seed: int = 0) -> "Topology":
        r = range(-levels, levels + 1)
        offsets = np.array([d for d in itertools.product(r, r, r) if d != (0, 0, 0)], dtype=np.int64)
        level_of = np.abs(offsets).max(axis=1)
        delay_of = level_of.copy() if delays == "level" else np.ones_like(level_of)
        n_local = len(offsets)
        if long_range > 0:
            lo = long_offsets(long_range, long_min, long_max, long_seed)
            dist = np.abs(lo).max(axis=1)
            offsets = np.concatenate([offsets, lo])
            level_of = np.concatenate([level_of, dist])
            delay_of = np.concatenate([delay_of, dist if long_delays == "distance" else np.ones_like(dist)])
        shape = tuple(int(n) for n in shape)
        dmap = None
        if delay_jitter > 0:
            rng = np.random.default_rng([int(delay_seed), 0xDE1A])
            dmap = delay_of.reshape(-1, 1, 1, 1) + rng.integers(0, delay_jitter + 1, size=(len(offsets), *shape))
        return cls(shape, int(levels), bool(periodic), offsets, level_of, delay_of, n_local, int(delay_jitter), dmap)

    def __post_init__(self) -> None:
        if self.n_local < 0:
            object.__setattr__(self, "n_local", len(self.offsets))

    @classmethod
    def from_grid(cls, g) -> "Topology":
        """Topologia di una ``GridConfig``."""
        return cls.build(g.shape, g.levels, g.boundary == "periodic", g.delays, g.long_range, g.long_min,
                         g.long_max, g.long_delays, g.long_seed, g.delay_jitter, g.delay_seed)

    @property
    def reach(self) -> int:
        """Spostamento massimo lungo un asse (l'alone che serve per leggere i presinaptici)."""
        return int(np.abs(self.offsets).max())

    @property
    def n_slots(self) -> int:
        """Slot del buffer dei ritardi: ritardo massimo + 1 (almeno ``levels`` + 1, come l'originale)."""
        return int(max(self.levels, int(self.delay_of.max()) + self.delay_jitter)) + 1

    @property
    def K(self) -> int:
        return len(self.offsets)

    @property
    def n_neurons(self) -> int:
        return int(np.prod(self.shape))

    def opposite(self, a: int) -> int:
        """Sinapsi opposta nel vicinato locale."""
        return self.n_local - 1 - a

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


def long_offsets(n: int, dmin: int, dmax: int, seed: int) -> np.ndarray:
    """``n`` offset distinti a caso con distanza di Chebyshev tra ``dmin`` e ``dmax``.

    Deterministici dato ``seed`` (``grid.long_seed``); ordinati per distanza.
    """
    r = np.arange(-dmax, dmax + 1)
    cand = np.stack(np.meshgrid(r, r, r, indexing="ij"), axis=-1).reshape(-1, 3)
    cheb = np.abs(cand).max(axis=1)
    cand = cand[(cheb >= dmin) & (cheb <= dmax)]
    if n > len(cand):
        raise ValueError(f"solo {len(cand)} offset a distanza {dmin}–{dmax}, chiesti {n}")
    pick = np.random.default_rng([int(seed), 0x1066]).choice(len(cand), size=n, replace=False)
    out = cand[pick].astype(np.int64)
    return out[np.argsort(np.abs(out).max(axis=1), kind="stable")]
