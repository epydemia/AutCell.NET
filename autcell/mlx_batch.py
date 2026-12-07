"""Più reti insieme sulla GPU (MLX): ``BatchSimulation``.

Con una rete piccola (16³) sulla GPU il costo fisso di ogni ciclo (lancio dei kernel,
sincronizzazione per riportare l'attività a NumPy) è grande quanto il calcolo, e MLX
perde contro Numba (``docs/prestazioni.md``). Qui le due cose si tolgono così:

1. **batch**: B reti con la stessa griglia avanzano insieme, in un'unica chiamata per
   ciclo. Ogni rete ha la sua configurazione (seme, guadagno, α, soglia, Hebb ...): i
   parametri numerici sono vettori di lunghezza B, quindi una sola funzione compilata
   serve a tutto un GA. Devono coincidere solo le scelte strutturali (vedi
   :func:`check_compatible`).
2. **più cicli per chiamata**: :meth:`BatchSimulation.run` esegue i cicli a blocchi di
   ``chunk`` senza sincronizzare; l'ingresso (canali × maschere, come
   :func:`autcell.analysis.long_tasks.drive_channels`) si calcola sulla GPU, e si
   riportano a NumPy solo le attività dei neuroni letti e la media dei neuroni "quieti".

Stesso modello del backend MLX a una rete (``mlx_backend.py``) e quindi di
docs/model.md, non identico bit per bit al backend NumPy (float32). Come ``MLXStepper``
supporta solo la legge di Hebb. Non c'è il ``Recorder``: le misure sono quelle che
restituisce ``run``; lo stato di una rete si legge con :meth:`BatchSimulation.state`.
"""

from __future__ import annotations

import math
import os

import numpy as np

from .config import Config
from .dynamics import alpha_map
from .mlx_backend import mx, neighbor_index, unsupported
from .state import State, init_state
from .topology import Topology

# parametri numerici per rete, nell'ordine in cui la funzione compilata li riceve
PARAMS = ("gain", "slope", "alpha", "spike", "refr", "theta_min", "th_step", "theta0", "th_rate", "th_leak",
          "log_theta0", "fm_level", "net_level", "theta_level", "apo_cycles", "rate", "lam", "w_max")


def _structure(cfg: Config) -> dict:
    """Le scelte che devono coincidere in tutto il batch."""
    g, nc, pc = cfg.grid, cfg.neuron, cfg.plasticity
    return dict(shape=tuple(g.shape), levels=g.levels, boundary=g.boundary, delays=g.delays, mode=nc.mode,
                long_range=(g.long_range, g.long_min, g.long_max, g.long_delays, g.long_seed),
                threshold_rule=nc.threshold_rule, apoptosis=cfg.apoptosis.cycles > 0, hebb=pc.hebb.enabled,
                hebb_every=pc.hebb.every if pc.hebb.enabled else 0, preserve_sign=pc.preserve_sign)


def check_compatible(configs) -> None:
    s0 = _structure(configs[0])
    for i, c in enumerate(configs[1:], 1):
        s = _structure(c)
        diff = [k for k in s0 if s[k] != s0[k]]
        if diff:
            raise ValueError(f"la rete {i} differisce dalla 0 in: {', '.join(diff)} (devono coincidere nel batch)")
    for i, c in enumerate(configs):
        missing = unsupported(c)
        if c.grid.delay_jitter > 0:
            missing = missing + ["grid.delay_jitter"]
        if missing:
            raise ValueError(f"rete {i}: il batch MLX non supporta " + ", ".join(missing))


def _params(cfg: Config) -> dict:
    nc, ac, pc = cfg.neuron, cfg.apoptosis, cfg.plasticity
    return dict(
        gain=nc.gain, slope=nc.slope, alpha=nc.membrane_alpha, spike=nc.spike_level, refr=nc.refractory,
        theta_min=nc.theta_min, th_step=nc.threshold_step, theta0=cfg.init.theta0, th_rate=nc.threshold_rate,
        th_leak=nc.threshold_leak, log_theta0=math.log(cfg.init.theta0) if nc.threshold_leak > 0 else 0.0,
        fm_level=nc.fm_active_level, net_level=ac.net_level, theta_level=ac.theta_level, apo_cycles=ac.cycles,
        rate=pc.hebb.rate * pc.hebb.every, lam=pc.hebb.forget * pc.hebb.forget, w_max=pc.w_max,
    )


def _build(S: dict, hebb_on: bool, has_in: bool, shared_masks: bool, rec: bool):
    """Un ciclo di tutto il batch, compilato. ``S``: costanti strutturali."""
    K, L, N = S["K"], S["L"], S["N"]
    f32 = mx.float32
    phase = mx.array(S["level_phase"], dtype=f32)[None, :, None] if S["freq"] else None
    two_pi = 2.0 * math.pi

    def step(st, P, G, slotoff, wslot, u, M, amps, pick, qmask):
        buf, w, theta, v, ac, qc, alive, alpha = st
        (gain, slope, _, spike, refr, theta_min, th_step, theta0, th_rate, th_leak, log_theta0, fm_level,
         net_level, theta_level, apo_cycles, rate, lam, w_max) = P
        B = buf.shape[0]
        # 1. presinaptici ritardati: una lettura indicizzata per rete, stesso indice per tutte
        bflat = mx.concatenate([buf.reshape(B, L * N), mx.zeros((B, 1), f32)], axis=1)
        idx = mx.minimum(G + slotoff[:, None], L * N).reshape(-1)
        p = mx.take(bflat, idx, axis=1).reshape(B, K, N)
        uu = p
        if S["freq"]:
            acx = mx.concatenate([ac, mx.zeros((B, 1), mx.int32)], axis=1)
            c = mx.take(acx, mx.minimum(G, N).reshape(-1), axis=1).reshape(B, K, N).astype(f32)
            uu = p * mx.cos(two_pi * p * c + phase)
        # 2. membrana e attivazione
        V = (w * uu).sum(axis=1) * gain
        if has_in:   # corrente esterna Σ_c amps·u_c·maschera_c, calcolata qui
            x = u * amps                                                    # (B, C)
            V = V + (x @ M if shared_masks else (x[:, None, :] @ M)[:, 0, :])
        V = (1.0 - alpha) * v + alpha * V
        y = mx.where(alive, 0.5 * (1.0 + mx.tanh(0.5 * (V - theta) / slope)), 0.0)
        v_new = mx.where(alive, V, 0.0)
        # 3. soglia, contatori, apoptosi
        if S["mult"]:
            thn = theta * (1.0 + th_rate * (y / spike - 1.0 / refr))
            if S["leak"]:
                lt = mx.log(mx.maximum(thn, theta_min))
                thn = mx.where(th_leak > 0, mx.exp(lt - th_leak * (lt - log_theta0)), thn)
        else:
            thn = theta + th_step * y - (theta - theta0) / refr
        th_new = mx.where(alive, mx.maximum(thn, theta_min), theta)
        ac_new = mx.where(alive & (y > fm_level), ac + 1, 0).astype(mx.int32)
        alive_new, qc_new = alive, qc
        if S["apo"]:
            quiet = (mx.abs(V) < net_level) & (th_new < theta_level)
            cnt = mx.where(quiet, qc + 1, 0).astype(mx.int32)
            qc_new = mx.where(alive, cnt, qc)
            dying = alive & (cnt >= apo_cycles)
            alive_new = alive & ~dying
            y = mx.where(dying, 0.0, y)
        # 4. buffer dei ritardi
        buf_new = mx.where(mx.arange(L)[None, :, None] == wslot, y[:, None, :], buf)
        # 5. Hebb
        w_new = w
        if hebb_on:
            nw = w + rate[:, :, None] * (p * y[:, None, :] * mx.sign(w) - lam[:, :, None] * w) \
                * alive_new.astype(f32)[:, None, :]
            wm = w_max[:, :, None]
            if S["preserve"]:
                w_new = mx.where(w >= 0, mx.clip(nw, 0.0, wm), mx.clip(nw, -wm, 0.0))
            else:
                w_new = mx.minimum(mx.maximum(nw, -wm), wm)
        out = (buf_new, w_new, th_new, v_new, ac_new, qc_new, alive_new, alpha)
        if not rec:
            return out, y.mean(axis=1)
        return out, (mx.take(y, pick, axis=1), (y * qmask).sum(axis=1), y.mean(axis=1))

    return mx.compile(step)


class BatchSimulation:
    """B reti con la stessa griglia, avanzate insieme sulla GPU (o sulla CPU con mlx[cpu])."""

    def __init__(self, configs, states=None):
        if mx is None:
            raise ImportError("BatchSimulation richiede il pacchetto mlx (pip install mlx; su Linux 'mlx[cpu]')")
        configs = [c.validate() for c in configs]
        check_compatible(configs)
        dev = os.environ.get("AUTCELL_MLX_DEVICE")
        if dev:
            mx.set_default_device(mx.gpu if dev == "gpu" else mx.cpu)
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
        al = []
        for c in configs:
            a = alpha_map(c.neuron, g.shape, c.init.seed)
            al.append(np.full(N, c.neuron.membrane_alpha, np.float32) if a is None else a.reshape(N))

        def stack(name, dtype, *lead):
            return mx.array(np.stack([np.asarray(getattr(s, name), dtype) for s in states]).reshape(B, *lead, N))

        self._st = (
            stack("buf", np.float32, self.L), stack("w", np.float32, self.K), stack("theta", np.float32),
            stack("v", np.float32), stack("active_count", np.int32), stack("quiet_count", np.int32),
            stack("alive", np.bool_), mx.array(np.stack(al)),
        )
        par = [_params(c) for c in configs]
        self._P = tuple(mx.array(np.array([[p[k]] for p in par], np.int32 if k == "apo_cycles" else np.float32))
                        for k in PARAMS)
        nc = c0.neuron
        self._S = dict(K=self.K, L=self.L, N=N, freq=nc.mode == "frequency",
                       level_phase=tuple((self.topo.level_of * (2.0 * np.pi / self.topo.levels)).tolist()),
                       mult=nc.threshold_rule == "multiplicative",
                       leak=any(c.neuron.threshold_leak > 0 for c in configs),
                       apo=c0.apoptosis.cycles > 0, preserve=bool(c0.plasticity.preserve_sign))
        self._hebb = c0.plasticity.hebb
        self._G = mx.array(neighbor_index(self.topo).astype(np.int32))
        self._delay = np.asarray(self.topo.delay_of, np.int64)
        self._fns = {}

    # ------------------------------------------------------------------ ciclo
    def _fn(self, hebb_on, has_in, shared, rec):
        key = (hebb_on, has_in, shared, rec)
        if key not in self._fns:
            self._fns[key] = _build(self._S, hebb_on, has_in, shared, rec)
        return self._fns[key]

    def _advance(self, u, M, amps, pick, qmask, shared, rec):
        t = self.t
        hebb_on = bool(self._hebb.enabled and t % self._hebb.every == 0)
        slotoff = mx.array((((t - self._delay) % self.L) * self.N).astype(np.int32))
        fn = self._fn(hebb_on, u is not None, shared, rec)
        z = self._zero
        self._st, out = fn(self._st, self._P, self._G, slotoff, mx.array(t % self.L, dtype=mx.int32),
                           z if u is None else u, z if M is None else M, z if amps is None else amps,
                           z if pick is None else pick, z if qmask is None else qmask)
        self.t = t + 1
        return out

    @property
    def _zero(self):
        return mx.zeros((1,), mx.float32)

    def step(self, ext: np.ndarray | None = None) -> np.ndarray:
        """Un ciclo; ``ext`` (B × N, o B × griglia) è la corrente esterna. Restituisce l'attività media (B,)."""
        if ext is None:
            m = self._advance(None, None, None, None, None, True, False)
        else:
            e = mx.array(np.asarray(ext, np.float32).reshape(self.B, 1, self.N))
            one = mx.ones((self.B, 1), mx.float32)
            m = self._advance(one, e, one, None, None, False, False)
        return np.asarray(m)

    def run(self, steps: int, U=None, masks=None, amps=None, pick=None, quiet=None, chunk: int = 64) -> dict:
        """``steps`` cicli con la corrente ``Σ_c amps[c] · U[t, c] · masks[c]`` (come ``drive_channels``).

        - ``U``: (T, C) uguale per tutte le reti, oppure (T, B, C); None = nessun ingresso.
        - ``masks``: lista di C maschere con la forma della griglia (o array C × N), uguali
          per tutte; oppure array B × C × N.
        - ``amps``: (C,) oppure (B, C); default 1.
        - ``pick``: indici piatti dei neuroni letti (n,), uguali per tutte le reti.
        - ``quiet``: indici dei neuroni di cui si registra l'attività media (il segnale EEG).
        - ``chunk``: cicli eseguiti prima di sincronizzare con NumPy.

        Restituisce ``mean`` (B × T, attività media di ogni rete) e, se dati, ``states``
        (B × T × n) e ``mean_q`` (B × T).
        """
        B, N = self.B, self.N
        has_in = U is not None
        shared = True
        if has_in:
            U = np.asarray(U, np.float32)
            if U.ndim == 2:
                U = np.broadcast_to(U[:, None, :], (U.shape[0], B, U.shape[1]))
            C = U.shape[2]
            if isinstance(masks, (list, tuple)):
                Mn = np.stack([np.asarray(m, np.float32).reshape(-1) for m in masks])
            else:
                Mn = np.asarray(masks, np.float32)
            shared = Mn.ndim == 2
            M = mx.array(Mn.reshape(C, N) if shared else Mn.reshape(B, C, N))
            a = np.ones(C, np.float32) if amps is None else np.asarray(amps, np.float32)
            A = mx.array(np.broadcast_to(a, (B, C)).copy())
        rec = pick is not None or quiet is not None
        pk = mx.array(np.asarray(pick if pick is not None else [0], np.int32))
        qm = None
        if rec:
            q = np.zeros(N, np.float32)
            if quiet is not None:
                q[np.asarray(quiet)] = 1.0 / len(quiet)
            qm = mx.array(q[None, :])
        means, st, mq = [], [], []
        for s0 in range(0, steps, chunk):
            n = min(chunk, steps - s0)
            Uc = mx.array(np.ascontiguousarray(U[s0:s0 + n])) if has_in else None
            outs = [self._advance(Uc[i] if has_in else None, M if has_in else None, A if has_in else None,
                                  pk if rec else None, qm, shared, rec) for i in range(n)]
            if rec:
                r, q_, m_ = zip(*outs)
                r, q_, m_ = mx.stack(r, axis=1), mx.stack(q_, axis=1), mx.stack(m_, axis=1)
                mx.eval(self._st, r, q_, m_)
                st.append(np.array(r))
                mq.append(np.array(q_))
                means.append(np.array(m_))
            else:
                m_ = mx.stack(outs, axis=1)
                mx.eval(self._st, m_)
                means.append(np.array(m_))
        res = {"mean": np.concatenate(means, axis=1) if means else np.empty((B, 0), np.float32)}
        if pick is not None:
            res["states"] = np.concatenate(st, axis=1)
        if quiet is not None:
            res["mean_q"] = np.concatenate(mq, axis=1)
        return res

    # ------------------------------------------------------------------ stato
    def state(self, b: int) -> State:
        """Copia NumPy dello stato della rete ``b`` (per analisi, checkpoint, confronti)."""
        mx.eval(self._st)
        buf, w, theta, v, ac, qc, alive, _ = (np.array(a[b]) for a in self._st)
        sh = self.shape
        return State(t=self.t, buf=buf.reshape(self.L, *sh), theta=theta.reshape(sh),
                     active_count=ac.reshape(sh), quiet_count=qc.reshape(sh), alive=alive.reshape(sh),
                     conc=np.zeros(sh, np.float32), w=w.reshape(self.K, *sh), v=v.reshape(sh))
