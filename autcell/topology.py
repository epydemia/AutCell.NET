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
    # connessioni lontane per neurone (grid.long_mode = "per_neuron", §1.1): (M, *shape) indice
    # piatto del presinaptico della sinapsi n_local + m, −1 se fuori griglia (bordi aperti).
    # Gli offsets[n_local:] restano quelli condivisi, solo nominali.
    long_src: np.ndarray | None = None

    @classmethod
    def build(cls, shape: tuple[int, int, int], levels: int, periodic: bool = True,
              delays: str = "level", long_range: int = 0, long_min: int = 4, long_max: int = 7,
              long_delays: str = "distance", long_seed: int = 0, delay_jitter: int = 0,
              delay_seed: int = 0, long_mode: str = "shared", long_lambda: float = 0.0) -> "Topology":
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
        src = None
        if long_range > 0 and long_mode == "per_neuron":
            src, pdist = per_neuron_long(shape, periodic, long_range, long_min, long_max, long_lambda, long_seed)
            delay_of[n_local:] = long_max if long_delays == "distance" else 1     # ritardo massimo (per gli slot)
        dmap = None
        if delay_jitter > 0:
            rng = np.random.default_rng([int(delay_seed), 0xDE1A])
            dmap = delay_of.reshape(-1, 1, 1, 1) + rng.integers(0, delay_jitter + 1, size=(len(offsets), *shape))
        if src is not None:
            if dmap is None:
                dmap = np.broadcast_to(delay_of.reshape(-1, 1, 1, 1), (len(offsets), *shape)).copy()
            dl = pdist if long_delays == "distance" else np.ones_like(pdist)
            dmap[n_local:] += dl - delay_of[n_local:].reshape(-1, 1, 1, 1)
        return cls(shape, int(levels), bool(periodic), offsets, level_of, delay_of, n_local, int(delay_jitter), dmap,
                   src)

    def __post_init__(self) -> None:
        if self.n_local < 0:
            object.__setattr__(self, "n_local", len(self.offsets))

    @classmethod
    def from_grid(cls, g) -> "Topology":
        """Topologia di una ``GridConfig``."""
        return cls.build(g.shape, g.levels, g.boundary == "periodic", g.delays, g.long_range, g.long_min,
                         g.long_max, g.long_delays, g.long_seed, g.delay_jitter, g.delay_seed, g.long_mode,
                         g.long_lambda)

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

    def presyn(self, arr: np.ndarray, a: int) -> np.ndarray:
        """``out[i] = arr[presinaptico della sinapsi a di i]`` sugli ultimi tre assi (0 fuori griglia).

        Per il vicinato locale e le lontane condivise è :meth:`shift`; con le lontane per neurone
        (``long_src``) è una lettura indicizzata.
        """
        if self.long_src is None or a < self.n_local:
            return self.shift(arr, self.offsets[a])
        src = self.long_src[a - self.n_local].reshape(-1)
        flat = arr.reshape(*arr.shape[:-3], -1)
        out = np.take(flat, np.maximum(src, 0), axis=-1)
        if (src < 0).any():
            out = np.where(src < 0, np.zeros((), arr.dtype), out)
        return out.reshape(arr.shape).astype(arr.dtype, copy=False)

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


def per_neuron_long(shape, periodic: bool, n: int, dmin: int, dmax: int, lam: float, seed: int):
    """Connessioni lontane diverse per ogni neurone (``grid.long_mode = "per_neuron"``).

    Ogni neurone sceglie ``n`` offset distinti a distanza di Chebyshev ``dmin``–``dmax``, con
    probabilità ∝ exp(−d / lam) (uniforme se lam = 0), senza ripetizione (trucco di Gumbel), in
    ordine di distanza. Deterministico dato ``seed``. Restituisce (indice piatto del presinaptico
    (n, *shape), −1 fuori griglia; distanza (n, *shape)).
    """
    r = np.arange(-dmax, dmax + 1)
    cand = np.stack(np.meshgrid(r, r, r, indexing="ij"), axis=-1).reshape(-1, 3)
    cheb = np.abs(cand).max(axis=1)
    keep = (cheb >= dmin) & (cheb <= dmax)
    cand, cheb = cand[keep], cheb[keep]
    if n > len(cand):
        raise ValueError(f"solo {len(cand)} offset a distanza {dmin}–{dmax}, chiesti {n}")
    logw = -cheb / lam if lam > 0 else np.zeros(len(cand))
    N = int(np.prod(shape))
    rng = np.random.default_rng([int(seed), 0x10A7])
    pick = np.empty((N, n), np.int64)
    for s in range(0, N, 2048):
        e = min(N, s + 2048)
        keys = logw[None, :] + rng.gumbel(size=(e - s, len(cand)))
        top = np.argpartition(-keys, n - 1, axis=1)[:, :n]
        order = np.lexsort((top, cheb[top]), axis=1)            # per distanza, poi per indice
        pick[s:e] = np.take_along_axis(top, order, axis=1)
    coords = np.stack(np.unravel_index(np.arange(N), shape), axis=1)          # (N, 3)
    c = coords[:, None, :] + cand[pick]                                       # (N, n, 3)
    shp = np.array(shape)
    if periodic:
        src = np.ravel_multi_index(tuple(np.moveaxis(c % shp, -1, 0)), shape)
    else:
        ok = ((c >= 0) & (c < shp)).all(axis=-1)
        src = np.where(ok, np.ravel_multi_index(tuple(np.moveaxis(np.where(ok[..., None], c, 0), -1, 0)), shape), -1)
    dist = cheb[pick]
    return (src.T.reshape(n, *shape).astype(np.int64), dist.T.reshape(n, *shape).astype(np.int64))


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
