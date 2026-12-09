"""Parti comuni ai backend a batch (``mlx_batch.py``, ``jax_batch.py``), senza dipendenze GPU.

Un batch è un insieme di B reti con la stessa griglia, avanzate insieme. Qui ci sono:
il controllo di compatibilità delle configurazioni, i parametri numerici per rete
(vettori B × 1), lo stato iniziale impilato (B × ... × N) e l'indice dei presinaptici.
"""

from __future__ import annotations

import math

import numpy as np

from .config import Config
from .dynamics import alpha_map
from .state import State, init_state
from .topology import Topology

# parametri numerici per rete, nell'ordine in cui le funzioni compilate li ricevono
PARAMS = ("gain", "slope", "alpha", "spike", "refr", "theta_min", "th_step", "theta0", "th_rate", "th_leak",
          "log_theta0", "fm_level", "net_level", "theta_level", "apo_cycles", "rate", "lam", "w_max")

# campi dello stato impilati, nell'ordine delle funzioni compilate (più α per neurone)
FIELDS = ("buf", "w", "theta", "v", "active_count", "quiet_count", "alive")


def unsupported(config) -> list[str]:
    """Leggi della configurazione che i backend GPU non implementano (solo Hebb)."""
    pc = config.plasticity
    out = []
    if pc.kandel.enabled:
        out.append("plasticity.kandel")
    if pc.retro.enabled:
        out.append("plasticity.retro")
    return out


def neighbor_index(topo) -> np.ndarray:
    """G[a, n]: indice piatto del presinaptico della sinapsi a del neurone n.

    Con bordi aperti le sinapsi che escono dalla griglia puntano oltre l'ultima cella
    (``1 << 30``): i backend le limitano a una cella in più, sempre nulla.
    """
    shape = np.array(topo.shape)
    N = int(np.prod(shape))
    coords = np.stack(np.unravel_index(np.arange(N), topo.shape), axis=1)   # (N, 3)
    G = np.empty((topo.K, N), np.int64)
    for a, d in enumerate(topo.offsets):
        c = coords + d
        if topo.periodic:
            c %= shape
            G[a] = np.ravel_multi_index(c.T, topo.shape)
        else:
            ok = ((c >= 0) & (c < shape)).all(axis=1)
            c = np.where(ok[:, None], c, 0)
            G[a] = np.where(ok, np.ravel_multi_index(c.T, topo.shape), 1 << 30)
    return G


def structure(cfg: Config) -> dict:
    """Le scelte che devono coincidere in tutto il batch."""
    g, nc, pc = cfg.grid, cfg.neuron, cfg.plasticity
    return dict(shape=tuple(g.shape), levels=g.levels, boundary=g.boundary, delays=g.delays, mode=nc.mode,
                long_range=(g.long_range, g.long_min, g.long_max, g.long_delays, g.long_seed),
                delay_jitter=(g.delay_jitter, g.delay_seed if g.delay_jitter else 0),
                threshold_rule=nc.threshold_rule, apoptosis=cfg.apoptosis.cycles > 0, hebb=pc.hebb.enabled,
                hebb_every=pc.hebb.every if pc.hebb.enabled else 0, preserve_sign=pc.preserve_sign)


def check_compatible(configs, jitter: bool = False) -> None:
    """``jitter``: il backend sa fare i ritardi eterogenei (grid.delay_jitter)."""
    s0 = structure(configs[0])
    for i, c in enumerate(configs[1:], 1):
        s = structure(c)
        diff = [k for k in s0 if s[k] != s0[k]]
        if diff:
            raise ValueError(f"la rete {i} differisce dalla 0 in: {', '.join(diff)} (devono coincidere nel batch)")
    for i, c in enumerate(configs):
        missing = unsupported(c)
        if c.grid.delay_jitter > 0 and not jitter:
            missing = missing + ["grid.delay_jitter"]
        if missing:
            raise ValueError(f"rete {i}: il batch non supporta " + ", ".join(missing))


def params(cfg: Config) -> dict:
    nc, ac, pc = cfg.neuron, cfg.apoptosis, cfg.plasticity
    return dict(
        gain=nc.gain, slope=nc.slope, alpha=nc.membrane_alpha, spike=nc.spike_level, refr=nc.refractory,
        theta_min=nc.theta_min, th_step=nc.threshold_step, theta0=cfg.init.theta0, th_rate=nc.threshold_rate,
        th_leak=nc.threshold_leak, log_theta0=math.log(cfg.init.theta0) if nc.threshold_leak > 0 else 0.0,
        fm_level=nc.fm_active_level, net_level=ac.net_level, theta_level=ac.theta_level, apo_cycles=ac.cycles,
        rate=pc.hebb.rate * pc.hebb.every, lam=pc.hebb.forget * pc.hebb.forget, w_max=pc.w_max,
    )


class BatchSetup:
    """Tutto ciò che serve a un backend a batch, in NumPy: lo converte poi nei suoi array."""

    def __init__(self, configs, states=None, jitter: bool = False, alphas=None, gain_maps=None, th_rate_maps=None):
        """``alphas``, ``gain_maps``, ``th_rate_maps``: liste di B mappe per neurone (o None per
        rete, o None per tutte), come ``Simulation.alpha``, ``gain_map`` e ``th_rate_map``: se
        date sostituiscono α, guadagno ed η della configurazione di quella rete."""
        configs = [c.validate() for c in configs]
        if not configs:
            raise ValueError("serve almeno una configurazione")
        check_compatible(configs, jitter)
        self.configs = configs
        c0 = configs[0]
        g = c0.grid
        self.topo = Topology.from_grid(g)
        self.B, self.N, self.K = len(configs), self.topo.n_neurons, self.topo.K
        self.shape = self.topo.shape
        if states is None:
            states = [init_state(c, self.topo) for c in configs]
        if len(states) != self.B:
            raise ValueError("servono tanti stati quante configurazioni")
        self.t = int(states[0].t)
        if any(int(s.t) != self.t for s in states):
            raise ValueError("gli stati del batch devono essere allo stesso ciclo")
        self.L = states[0].buf.shape[0]
        B, N = self.B, self.N
        dtypes = dict(buf=np.float32, w=np.float32, theta=np.float32, v=np.float32, active_count=np.int32,
                      quiet_count=np.int32, alive=np.bool_)
        lead = dict(buf=(self.L,), w=(self.K,))
        self.arrays = [np.stack([np.asarray(getattr(s, f), dtypes[f]) for s in states]).reshape(B, *lead.get(f, ()), N)
                       for f in FIELDS]
        al = []
        for i, c in enumerate(configs):
            a = alphas[i] if alphas is not None and alphas[i] is not None else alpha_map(c.neuron, g.shape, c.init.seed)
            al.append(np.full(N, c.neuron.membrane_alpha, np.float32) if a is None
                      else np.asarray(a, np.float32).reshape(N))
        self.arrays.append(np.stack(al))
        par = [params(c) for c in configs]
        self.params = [np.array([[p[k]] for p in par], np.int32 if k == "apo_cycles" else np.float32)
                       for k in PARAMS]
        # guadagno ed η per neurone: il parametro diventa B × N invece di B × 1
        for name, maps in (("gain", gain_maps), ("th_rate", th_rate_maps)):
            if maps is not None and any(m is not None for m in maps):
                k = PARAMS.index(name)
                self.params[k] = np.stack([np.full(N, par[i][name], np.float32) if m is None
                                           else np.asarray(m, np.float32).reshape(N) for i, m in enumerate(maps)])
        nc = c0.neuron
        self.static = dict(K=self.K, L=self.L, N=N, freq=nc.mode == "frequency",
                           level_phase=tuple((self.topo.level_of * (2.0 * np.pi / self.topo.levels)).tolist()),
                           mult=nc.threshold_rule == "multiplicative",
                           leak=any(c.neuron.threshold_leak > 0 for c in configs),
                           apo=c0.apoptosis.cycles > 0, preserve=bool(c0.plasticity.preserve_sign))
        self.hebb = c0.plasticity.hebb
        # rumore intrinseco (§3.6): tipo comune alle reti che lo usano; σ, probabilità e seme per rete
        kinds = {c.neuron.noise for c in configs if c.neuron.has_noise}
        if len(kinds) > 1:
            raise ValueError("neuron.noise deve essere lo stesso in tutte le reti del batch che usano il rumore")
        self.noise_kind = kinds.pop() if kinds else None
        self.noise = (np.array([[c.neuron.noise_sigma if c.neuron.has_noise else 0.0] for c in configs], np.float32),
                      np.array([[c.neuron.noise_rate] for c in configs], np.float32),
                      np.array([[c.init.seed] for c in configs], np.uint32))
        self.G = neighbor_index(self.topo).astype(np.int32)
        self.delay = np.asarray(self.topo.delay_of, np.int64)
        # ritardo per sinapsi (K, 1), o per sinapsi e neurone (K, N) con i ritardi eterogenei
        self.delay_kn = (np.asarray(self.topo.delay_map, np.int64).reshape(self.K, N)
                         if self.topo.delay_map is not None else self.delay.reshape(-1, 1))

    def inputs(self, U, masks, amps):
        """Normalizza l'ingresso di ``run``: (U T×B×C, maschere C×N o B×C×N, ampiezze B×C, condivise?)."""
        B, N = self.B, self.N
        U = np.asarray(U, np.float32)
        if U.ndim == 2:
            U = np.broadcast_to(U[:, None, :], (U.shape[0], B, U.shape[1]))
        C = U.shape[2]
        if isinstance(masks, (list, tuple)):
            M = np.stack([np.asarray(m, np.float32).reshape(-1) for m in masks])
        else:
            M = np.asarray(masks, np.float32)
        shared = M.ndim == 2
        M = M.reshape(C, N) if shared else M.reshape(B, C, N)
        a = np.ones(C, np.float32) if amps is None else np.asarray(amps, np.float32)
        A = np.broadcast_to(a, (B, C)).copy()
        return U, M, A, shared

    def quiet_mask(self, quiet) -> np.ndarray:
        q = np.zeros((1, self.N), np.float32)
        if quiet is not None:
            q[0, np.asarray(quiet)] = 1.0 / len(quiet)
        return q

    def state_from(self, arrays, t: int) -> State:
        """State NumPy di una rete da (buf, w, theta, v, ac, qc, alive) NumPy di quella rete."""
        buf, w, theta, v, ac, qc, alive = arrays[:7]
        sh = self.shape
        return State(t=t, buf=buf.reshape(self.L, *sh), theta=theta.reshape(sh), active_count=ac.reshape(sh),
                     quiet_count=qc.reshape(sh), alive=alive.reshape(sh), conc=np.zeros(sh, np.float32),
                     w=w.reshape(self.K, *sh), v=v.reshape(sh))
