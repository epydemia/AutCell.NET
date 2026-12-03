"""Stato della rete e sua inizializzazione (docs/model.md §5)."""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np

from .config import Config
from .topology import Topology


@dataclass
class State:
    t: int  # ciclo corrente (numero di cicli già eseguiti)
    buf: np.ndarray  # (levels+1, *shape) f32: attività, y(t) nello slot t % (levels+1)
    theta: np.ndarray  # (*shape) f32: soglia adattativa
    active_count: np.ndarray  # (*shape) i32: cicli consecutivi con y > fm_active_level
    quiet_count: np.ndarray  # (*shape) i32: cicli consecutivi in condizione di apoptosi
    alive: np.ndarray  # (*shape) bool
    conc: np.ndarray  # (*shape) f32: concentrazione del fattore di retrodiffusione
    w: np.ndarray  # (K, *shape) f32: w[a, i] peso dal neurone i + d_a al neurone i
    v: np.ndarray | None = None  # (*shape) f32: potenziale di membrana integrato (§3.2)

    def __post_init__(self) -> None:
        # checkpoint precedenti alla membrana con memoria: potenziale nullo
        if self.v is None:
            self.v = np.zeros(self.theta.shape, dtype=np.float32)

    def arrays(self) -> dict[str, np.ndarray]:
        return {f.name: getattr(self, f.name) for f in fields(self) if f.name != "t"}

    def copy(self) -> "State":
        return State(t=self.t, **{k: v.copy() for k, v in self.arrays().items()})

    @property
    def last_activity(self) -> np.ndarray:
        """Attività dell'ultimo ciclo eseguito."""
        return self.buf[(self.t - 1) % self.buf.shape[0]]


def init_state(config: Config, topo: Topology) -> State:
    """Stato iniziale casuale, deterministico dato ``config.init.seed``."""
    ic = config.init
    rng = np.random.default_rng(ic.seed)
    shape = topo.shape
    K = topo.K

    buf = rng.random((topo.levels + 1, *shape), dtype=np.float32)

    m, v = ic.weight_mean, ic.weight_spread
    magnitude = m * (1.0 + v * rng.uniform(-1.0, 1.0, size=(K, *shape)))
    magnitude = np.clip(magnitude, 0.0, config.plasticity.w_max).astype(np.float32)

    r = ic.inhibitory_fraction
    if ic.sign_mode == "synapse":
        sign = np.where(rng.random((K, *shape)) < r, -1.0, 1.0).astype(np.float32)
    else:  # "neuron": principio di Dale, segno del presinaptico i + d_a
        neuron_sign = np.where(rng.random(shape) < r, -1.0, 1.0).astype(np.float32)
        sign = np.stack([topo.shift(neuron_sign, d) for d in topo.offsets])

    w = (magnitude * sign).astype(np.float32)
    if not topo.periodic:
        # con bordi aperti le sinapsi da fuori griglia non esistono: peso 0
        # (con sign_mode = "neuron" il loro segno è già 0)
        w *= np.stack([topo.shift(np.ones(shape, np.float32), d) for d in topo.offsets])

    return State(
        t=0,
        buf=buf,
        theta=np.full(shape, ic.theta0, dtype=np.float32),
        active_count=np.zeros(shape, dtype=np.int32),
        quiet_count=np.zeros(shape, dtype=np.int32),
        alive=np.ones(shape, dtype=bool),
        conc=np.zeros(shape, dtype=np.float32),
        w=w,
        v=np.zeros(shape, dtype=np.float32),
    )
