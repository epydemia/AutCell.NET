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
docs/model.md, con connessioni lontane, ritardi eterogenei e guadagno, η e α per neurone
(:meth:`BatchSimulation.from_simulations`), non identico bit per bit al backend NumPy (float32). Come ``MLXStepper``
supporta solo la legge di Hebb. Non c'è il ``Recorder``: le misure sono quelle che
restituisce ``run``; lo stato di una rete si legge con :meth:`BatchSimulation.state`.
"""

from __future__ import annotations

import math
import os

import numpy as np

from .batch_common import BatchSetup, check_compatible  # noqa: F401  (check_compatible: API)
from .mlx_backend import mx
from .state import State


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
        idx = mx.minimum(G + slotoff, L * N).reshape(-1)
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

    def __init__(self, configs, states=None, alphas=None, gain_maps=None, th_rate_maps=None, input_scales=None):
        """``alphas``, ``gain_maps``, ``th_rate_maps``: mappe per neurone per ogni rete (vedi
        :class:`~autcell.batch_common.BatchSetup`); più comodo :meth:`from_simulations`."""
        if mx is None:
            raise ImportError("BatchSimulation richiede il pacchetto mlx (pip install mlx; su Linux 'mlx[cpu]')")
        su = BatchSetup(configs, states, jitter=True, alphas=alphas, gain_maps=gain_maps, th_rate_maps=th_rate_maps,
                        input_scales=input_scales)
        if su.configs[0].synapse.nmda:
            raise ValueError("mlx_batch non supporta ancora synapse.nmda (usa jax_batch o Simulation)")
        if su.configs[0].plasticity.temporal.enabled:
            raise ValueError("mlx_batch non supporta ancora plasticity.temporal (usa jax_batch o Simulation)")
        if su.three_factor is not None:
            raise ValueError("mlx_batch non supporta ancora plasticity.three_factor (usa jax_batch o Simulation)")
        if su.normalize is not None:
            raise ValueError("mlx_batch non supporta ancora plasticity.normalize (usa jax_batch o Simulation)")
        if su.stp is not None:
            raise ValueError("mlx_batch non supporta ancora synapse.stp (usa jax_batch o Simulation)")
        if su.noise_kind is not None:
            raise ValueError("mlx_batch non supporta ancora neuron.noise_sigma > 0 (usa jax_batch o Simulation)")
        dev = os.environ.get("AUTCELL_MLX_DEVICE")
        if dev:
            mx.set_default_device(mx.gpu if dev == "gpu" else mx.cpu)
        self._su = su
        self.configs, self.topo, self.shape = su.configs, su.topo, su.shape
        self.B, self.N, self.K, self.L, self.t = su.B, su.N, su.K, su.L, su.t
        self._st = tuple(mx.array(a) for a in su.arrays)
        self._P = tuple(mx.array(p) for p in su.params)
        self._S = su.static
        self._hebb = su.hebb
        self._G = mx.array(su.G)
        self._delay = su.delay_kn
        self._fns = {}

    @classmethod
    def from_simulations(cls, sims) -> "BatchSimulation":
        """Batch da simulazioni già costruite, con il loro stato e le loro mappe per neurone
        (``alpha``, ``gain_map``, ``th_rate_map``): per esempio le reti a due popolazioni.
        Gli stati vengono copiati. Passa anche
        ``input_scale`` (popolazioni della configurazione, §5.1); le ampiezze per neurone di ``Mista``
        invece vanno messe a mano nelle maschere di :meth:`run` (B × C × N)."""
        return cls([s.config for s in sims], [s.state.copy() for s in sims],
                   alphas=[s.alpha for s in sims], gain_maps=[s.gain_map for s in sims],
                   th_rate_maps=[s.th_rate_map for s in sims],
                   input_scales=[getattr(s, "input_scale", None) for s in sims])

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
            e = mx.array(self._su.scale_ext(ext).reshape(self.B, 1, self.N))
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
        B = self.B
        has_in = U is not None
        shared = True
        if has_in:
            U, Mn, An, shared = self._su.inputs(U, masks, amps)
            M, A = mx.array(Mn), mx.array(An)
        rec = pick is not None or quiet is not None
        pk = mx.array(np.asarray(pick if pick is not None else [0], np.int32))
        qm = mx.array(self._su.quiet_mask(quiet)) if rec else None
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
        return self._su.state_from([np.array(a[b]) for a in self._st], self.t)
