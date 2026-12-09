"""Stato della rete e sua inizializzazione (docs/model.md §5)."""

from __future__ import annotations

from dataclasses import dataclass, fields

import numpy as np

from .config import Config
from .topology import Topology


@dataclass
class State:
    t: int  # ciclo corrente (numero di cicli già eseguiti)
    buf: np.ndarray  # (L, *shape) f32: attività, y(t) nello slot t % L; L = ritardo massimo + 1 (levels + 1 senza connessioni lontane)
    theta: np.ndarray  # (*shape) f32: soglia adattativa
    active_count: np.ndarray  # (*shape) i32: cicli consecutivi con y > fm_active_level
    quiet_count: np.ndarray  # (*shape) i32: cicli consecutivi in condizione di apoptosi
    alive: np.ndarray  # (*shape) bool
    conc: np.ndarray  # (*shape) f32: concentrazione del fattore di retrodiffusione
    w: np.ndarray  # (K, *shape) f32: w[a, i] peso dal neurone i + d_a al neurone i
    v: np.ndarray | None = None  # (*shape) f32: potenziale di membrana integrato (§3.2)
    # plasticità a breve termine (§4.4), solo con synapse.stp: segnale trasmesso y·u·x/U nello
    # stesso schema di slot di buf, facilitazione u e risorse x per neurone presinaptico
    sbuf: np.ndarray | None = None
    stp_u: np.ndarray | None = None
    stp_x: np.ndarray | None = None
    # Hebb a tre fattori (§4.6), solo con plasticity.three_factor: traccia per sinapsi e media ȳ
    elig: np.ndarray | None = None
    ybar: np.ndarray | None = None
    # sinapsi lente NMDA (§3.7), solo con synapse.nmda: corrente lenta per neurone
    nmda: np.ndarray | None = None

    def __post_init__(self) -> None:
        # checkpoint precedenti alla membrana con memoria: potenziale nullo
        if self.v is None:
            self.v = np.zeros(self.theta.shape, dtype=np.float32)

    def arrays(self) -> dict[str, np.ndarray]:
        return {f.name: getattr(self, f.name) for f in fields(self) if f.name != "t" and getattr(self, f.name) is not None}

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
    K = topo.n_local   # vicinato locale: estratto come sempre, identico con o senza connessioni lontane

    buf = rng.random((topo.levels + 1, *shape), dtype=np.float32)
    # slot in più per i ritardi lunghi, e uno per Hebb temporale (§4.7, legge p(t − 1)): partono vuoti
    n_slots = topo.n_slots + (1 if config.plasticity.temporal.enabled else 0)
    if n_slots > topo.levels + 1:
        buf = np.concatenate([buf, np.zeros((n_slots - topo.levels - 1, *shape), np.float32)])

    m, v = ic.weight_mean, ic.weight_spread
    magnitude = m * (1.0 + v * rng.uniform(-1.0, 1.0, size=(K, *shape)))
    magnitude = np.clip(magnitude, 0.0, config.plasticity.w_max).astype(np.float32)

    r = ic.inhibitory_fraction
    local = topo.offsets[:K]
    if ic.sign_mode == "synapse":
        sign = np.where(rng.random((K, *shape)) < r, -1.0, 1.0).astype(np.float32)
    else:  # "neuron": principio di Dale, segno del presinaptico i + d_a
        neuron_sign = np.where(rng.random(shape) < r, -1.0, 1.0).astype(np.float32)
        sign = np.stack([topo.shift(neuron_sign, d) for d in local])

    if topo.K > K:
        # connessioni lontane (§1.1): stesse regole, da un generatore separato
        far = topo.offsets[K:]
        rng2 = np.random.default_rng([int(ic.seed), 0x10A6])
        mag2 = m * (1.0 + v * rng2.uniform(-1.0, 1.0, size=(len(far), *shape)))
        magnitude = np.concatenate([magnitude, np.clip(mag2, 0.0, config.plasticity.w_max).astype(np.float32)])
        if ic.sign_mode == "synapse":
            sign2 = np.where(rng2.random((len(far), *shape)) < r, -1.0, 1.0).astype(np.float32)
        else:
            sign2 = np.stack([topo.presyn(neuron_sign, a) for a in range(K, topo.K)])
        sign = np.concatenate([sign, sign2])

    w = (magnitude * sign).astype(np.float32)
    if not topo.periodic:
        # con bordi aperti le sinapsi da fuori griglia non esistono: peso 0
        # (con sign_mode = "neuron" il loro segno è già 0)
        w *= np.stack([topo.presyn(np.ones(shape, np.float32), a) for a in range(topo.K)])

    stp = {}
    if config.synapse.stp:
        stp = dict(sbuf=buf.copy(), stp_u=np.full(shape, config.synapse.U, np.float32),
                   stp_x=np.ones(shape, np.float32))
    if config.synapse.nmda:
        stp["nmda"] = np.zeros(shape, np.float32)
    if config.plasticity.three_factor.enabled:
        stp.update(elig=np.zeros_like(w), ybar=np.zeros(shape, np.float32))
    return State(
        **stp,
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
