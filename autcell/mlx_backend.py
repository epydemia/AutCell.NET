"""Backend MLX: un ciclo completo della rete sulla GPU dei Mac Apple Silicon.

MLX (https://github.com/ml-explore/mlx) è la libreria di Apple per gli array sulla GPU
dei chip M1/M2/M3/M4. Il ciclo è scritto come operazioni vettoriali su tutta la rete
(come il backend NumPy) e compilato con ``mx.compile``, che le fonde in pochi kernel
Metal. Sulla GPU conviene per le reti grandi; per le piccole (16³) il costo fisso di
ogni ciclo (lancio dei kernel e sincronizzazione) è paragonabile al ciclo stesso, e
Numba sulla CPU resta più veloce (vedi ``docs/prestazioni.md``).

Lo stato resta leggibile e scrivibile da NumPy come con gli altri backend. Sui chip
Apple la memoria è unificata: dopo ogni ciclo ``sim.state.buf``, ``w``, ``theta`` ecc.
sono viste NumPy **senza copia** degli array MLX, quindi leggerle non costa nulla e
anche le modifiche sul posto (``sim.state.buf += ...``) arrivano al ciclo successivo.
Se invece un campo viene sostituito con un altro array (``sim.state.w = ...``, come nel
calcolo di λ con i gemelli o ripristinando un checkpoint) viene ricaricato.

MLX gira anche sulla CPU di Linux (``pip install 'mlx[cpu]'``): così i test girano anche
senza Mac. Il dispositivo si sceglie con la variabile d'ambiente ``AUTCELL_MLX_DEVICE``
(``gpu`` o ``cpu``; default quello di MLX, cioè la GPU sui Mac).

Stesso modello di docs/model.md, **non identico bit per bit** al backend NumPy (tutto in
float32, con un altro ordine delle somme): come per Numba, un ciclo coincide entro
~1e-5, poi in una dinamica caotica le traiettorie divergono e restano uguali le
statistiche. Limiti: solo la legge di Hebb (Kandel e retrodiffusione → backend NumPy).
"""

from __future__ import annotations

import math
import os

import numpy as np

try:
    import mlx.core as mx
except ImportError:  # pragma: no cover - dipende dall'ambiente
    mx = None

STATE_FIELDS = ("buf", "w", "theta", "v", "active_count", "quiet_count", "alive")


def available() -> bool:
    return mx is not None


from .batch_common import neighbor_index, unsupported  # noqa: E402,F401  (comuni ai backend GPU)


def _build(P: dict, hebb_on: bool, has_ext: bool):
    """Il ciclo come funzione pura degli array, compilata con i parametri fissati."""
    K, L, N, shape = P["K"], P["L"], P["N"], P["shape"]
    f32 = mx.float32
    gain, slope = P["gain"], P["slope"]
    phase = mx.array(P["level_phase"], dtype=f32)[:, None] if P["freq"] else None
    two_pi = 2.0 * math.pi

    def step(buf, w, theta, v, ac, qc, alive, G, slotoff, wslot, ext, alpha_arr, gain_arr, rate_arr):
        # 1. presinaptici ritardati: un'unica lettura indicizzata del buffer dei ritardi
        bflat = mx.concatenate([buf.reshape(-1), mx.zeros((1,), f32)])
        p = mx.take(bflat, mx.minimum(G + slotoff, L * N))                    # (K, N)
        u = p
        if P["freq"]:
            acx = mx.concatenate([ac.reshape(-1), mx.zeros((1,), mx.int32)])
            c = mx.take(acx, mx.minimum(G, N)).astype(f32)
            u = p * mx.cos(two_pi * p * c + phase)
        wf = w.reshape(K, N)
        # 2. membrana e attivazione
        V = (wf * u).sum(axis=0) * (gain_arr.reshape(N) if P["gmap"] else gain)
        if has_ext:
            V = V + ext.reshape(N)
        vf = v.reshape(N)
        if P["het"]:
            al = alpha_arr.reshape(N)
            V = (1.0 - al) * vf + al * V
        elif P["alpha"] < 1.0:
            V = (1.0 - P["alpha"]) * vf + P["alpha"] * V
        alv = alive.reshape(N)
        th = theta.reshape(N)
        y = mx.where(alv, 0.5 * (1.0 + mx.tanh(0.5 * (V - th) / slope)), 0.0)
        v_new = mx.where(alv, V, 0.0)
        # 3. soglia (solo neuroni vivi), contatori, apoptosi
        if P["mult"]:
            if P["rmap"]:   # η per neurone (Simulation.th_rate_map)
                thn = th * (1.0 + rate_arr.reshape(N) * (y / P["spike"] - 1.0 / P["refr"]))
            elif P["th_rate"] == 1.0:
                thn = th * (1.0 + y / P["spike"] - 1.0 / P["refr"])
            else:
                thn = th * (1.0 + P["th_rate"] * (y / P["spike"] - 1.0 / P["refr"]))
            if P["th_leak"] > 0.0:
                lt = mx.log(mx.maximum(thn, P["theta_min"]))
                thn = mx.exp(lt - P["th_leak"] * (lt - P["log_theta0"]))
        else:
            thn = th + P["th_step"] * y - (th - P["theta0"]) / P["refr"]
        th_new = mx.where(alv, mx.maximum(thn, P["theta_min"]), th)
        acf = ac.reshape(N)
        ac_new = mx.where(alv & (y > P["fm_level"]), acf + 1, 0).astype(mx.int32)
        qf = qc.reshape(N)
        alive_new, qc_new = alv, qf
        if P["apo_cycles"] > 0:
            quiet = (mx.abs(V) < P["net_level"]) & (th_new < P["theta_level"])
            cnt = mx.where(quiet, qf + 1, 0).astype(mx.int32)
            qc_new = mx.where(alv, cnt, qf)
            dying = alv & (cnt >= P["apo_cycles"])
            alive_new = alv & ~dying
            y = mx.where(dying, 0.0, y)
        # 4. scrittura nel buffer dei ritardi (lo slot scritto non è letto in questo ciclo)
        buf_new = mx.where(mx.arange(L)[:, None] == wslot, y[None, :], buf.reshape(L, N))
        # 5. Hebb sui pesi entranti
        w_new = wf
        if hebb_on:
            nw = wf + P["rate"] * (p * y[None, :] * mx.sign(wf) - P["lam"] * wf) * alive_new.astype(f32)[None, :]
            wm = P["w_max"]
            if P["preserve"]:
                w_new = mx.where(wf >= 0, mx.clip(nw, 0.0, wm), mx.clip(nw, -wm, 0.0))
            else:
                w_new = mx.clip(nw, -wm, wm)
        return (buf_new.reshape(L, *shape), w_new.reshape(K, *shape), th_new.reshape(shape),
                v_new.reshape(shape), ac_new.reshape(shape), qc_new.reshape(shape), alive_new.reshape(shape))

    return mx.compile(step)


class MLXStepper:
    """Esegue ``Simulation.step`` con MLX; lo stato NumPy è una vista degli array MLX."""

    def __init__(self, sim):
        if mx is None:
            raise ImportError("run.backend = 'mlx' richiede il pacchetto mlx (pip install mlx; su Linux 'mlx[cpu]')")
        missing = unsupported(sim.config)
        if sim.config.synapse.stp:
            missing = missing + ["synapse.stp"]
        if sim.config.synapse.nmda:
            missing = missing + ["synapse.nmda"]
        if sim.config.synapse.rall_base != 1.0:
            missing = missing + ["synapse.rall_base"]
        if sim.config.plasticity.temporal.enabled:
            missing = missing + ["plasticity.temporal"]
        if sim.config.plasticity.three_factor.enabled:
            missing = missing + ["plasticity.three_factor"]
        if sim.config.plasticity.normalize.enabled:
            missing = missing + ["plasticity.normalize"]
        if missing:
            raise ValueError("il backend mlx non supporta: " + ", ".join(missing) + " (usa run.backend = 'numpy')")
        dev = os.environ.get("AUTCELL_MLX_DEVICE")
        if dev:
            mx.set_default_device(mx.gpu if dev == "gpu" else mx.cpu)
        topo = sim.topo
        self.N = topo.n_neurons
        self.K = topo.K
        # ritardo per sinapsi (K, 1), o per sinapsi e neurone (K, N) se eterogeneo
        self.delay = (np.asarray(topo.delay_map, np.int64).reshape(topo.K, -1) if topo.delay_map is not None
                      else np.asarray(topo.delay_of, np.int64).reshape(-1, 1))
        self.level_phase = (topo.level_of * (2.0 * np.pi / topo.levels)).astype(np.float32)
        self.G = mx.array(neighbor_index(topo).astype(np.int32))
        self._alpha_src, self._alpha_dev = None, None
        self._no_ext = mx.zeros((1,), mx.float32)
        self._fns = {}
        self._dev = {}    # array MLX dello stato
        self._host = {}   # viste NumPy date allo stato: se un campo non è più la stessa vista, si ricarica

    def _params(self, sim, L) -> dict:
        cfg = sim.config
        nc, ac, pc = cfg.neuron, cfg.apoptosis, cfg.plasticity
        return dict(
            K=self.K, L=L, N=self.N, shape=tuple(sim.topo.shape), freq=nc.mode == "frequency",
            level_phase=tuple(self.level_phase.tolist()), het=sim.alpha is not None,
            gmap=sim.gain_map is not None, rmap=sim.th_rate_map is not None,
            gain=float(nc.gain), slope=float(nc.slope), alpha=float(nc.membrane_alpha),
            mult=nc.threshold_rule == "multiplicative", spike=float(nc.spike_level), refr=float(nc.refractory),
            theta_min=float(nc.theta_min), th_step=float(nc.threshold_step), theta0=float(cfg.init.theta0),
            th_rate=float(nc.threshold_rate), th_leak=float(nc.threshold_leak),
            log_theta0=math.log(cfg.init.theta0) if nc.threshold_leak > 0 else 0.0,
            fm_level=float(nc.fm_active_level), apo_cycles=int(ac.cycles), net_level=float(ac.net_level),
            theta_level=float(ac.theta_level), rate=float(pc.hebb.rate * pc.hebb.every),
            lam=float(pc.hebb.forget * pc.hebb.forget), w_max=float(pc.w_max), preserve=bool(pc.preserve_sign),
        )

    def _alpha(self, sim):
        # α per neurone: si rilegge se sim.alpha è stato sostituito (es. due popolazioni)
        if self._alpha_dev is None or sim.alpha is not self._alpha_src:
            self._alpha_src = sim.alpha
            self._alpha_dev = mx.array(np.asarray(sim.alpha, np.float32) if sim.alpha is not None
                                       else np.ones(1, np.float32))
        return self._alpha_dev

    def _map(self, m):
        # guadagno o η per neurone: copiati a ogni ciclo, perché si possono cambiare sul posto
        return self._no_ext if m is None else mx.array(np.asarray(m, np.float32))

    def _sync_in(self, s) -> None:
        for name in STATE_FIELDS:
            arr = getattr(s, name)
            if self._host.get(name) is not arr:
                self._dev[name] = mx.array(np.ascontiguousarray(arr))

    def _sync_out(self, s, out) -> None:
        mx.eval(*out)
        for name, a in zip(STATE_FIELDS, out):
            self._dev[name] = a
            view = np.asarray(a)          # memoria unificata: nessuna copia
            setattr(s, name, view)
            self._host[name] = view

    def step(self, sim) -> np.ndarray:
        cfg, s = sim.config, sim.state
        pc = cfg.plasticity
        t = s.t
        L = s.buf.shape[0]
        self._sync_in(s)
        hebb_on = bool(pc.hebb.enabled and t % pc.hebb.every == 0)
        ext = sim._ext()
        has_ext = ext is not None
        P = self._params(sim, L)
        key = (tuple(sorted(P.items())), hebb_on, has_ext)
        fn = self._fns.get(key)
        if fn is None:
            fn = self._fns[key] = _build(P, hebb_on, has_ext)
        slotoff = mx.array((((t - self.delay) % L) * self.N).astype(np.int32))
        d = self._dev
        out = fn(d["buf"], d["w"], d["theta"], d["v"], d["active_count"], d["quiet_count"], d["alive"],
                 self.G, slotoff, mx.array(t % L, dtype=mx.int32),
                 mx.array(ext) if has_ext else self._no_ext, self._alpha(sim),
                 self._map(sim.gain_map), self._map(sim.th_rate_map))
        self._sync_out(s, out)
        return s.buf[t % L]
