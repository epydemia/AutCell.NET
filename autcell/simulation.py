"""Simulazione di riferimento in NumPy (docs/model.md §6)."""

from __future__ import annotations

import time
from typing import Callable

import numpy as np

from . import dynamics, noise, populations
from .config import Config
from .plasticity import apply_delta, hebb, kandel, normalize, retro, temporal, three_factor
from .probes import Recorder
from .state import State, init_state
from .topology import Topology


class Simulation:
    def __init__(self, config: Config, state: State | None = None):
        self.config = config.validate()
        g = config.grid
        self.topo = Topology.from_grid(g)
        self.state = state if state is not None else init_state(config, self.topo)
        self._kandel_m = self.topo.kandel_matrix() if config.plasticity.kandel.enabled else None
        # α per neurone (None = uguale per tutti); dipende solo dalla configurazione
        self.alpha = dynamics.alpha_map(config.neuron, g.shape, config.init.seed)
        # guadagno e η della soglia per neurone (None = neuron.gain e neuron.threshold_rate per
        # tutti). Non vengono dalla configurazione: li imposta chi usa la simulazione, per
        # esempio per mettere due popolazioni diverse nello stesso cubo; si possono cambiare
        # fra un ciclo e l'altro. Array con la forma della griglia.
        self.gain_map: np.ndarray | None = None
        self.th_rate_map: np.ndarray | None = None
        # scala della corrente esterna per neurone (None = 1): la moltiplica in _ext
        self.input_scale: np.ndarray | None = None
        # tipi di neurone dalla configurazione ([[populations]], §5.1): riempiono le mappe;
        # su uno stato nuovo riestraggono anche i segni e tagliano le connessioni lontane
        self.populations = populations.build(config, self.topo, self.state, new_state=state is None)
        if self.populations is not None:
            pm = self.populations
            self.gain_map, self.th_rate_map, self.input_scale = pm.gain, pm.th_rate, pm.input_scale
            if pm.alpha is not None:
                self.alpha = pm.alpha
        self._norm_targets = normalize.targets(config, self.topo.K)
        # Rall semplificato (§3.8): fattore fisso per sinapsi sul peso efficace, None = spento
        self.rall = dynamics.rall_map(config.synapse, self.topo.K, self.topo.shape)
        # plasticità a breve termine (§4.4): U, 1/τ_f, 1/τ_d per neurone presinaptico (float32)
        self.stp = None
        if config.synapse.stp:
            sy = config.synapse
            U, tf, td = (self.populations.stp if self.populations is not None and self.populations.stp is not None
                         else tuple(np.full(self.topo.shape, v, np.float32) for v in (sy.U, sy.tau_f, sy.tau_d)))
            self.stp = (U.astype(np.float32), (np.float32(1.0) / tf).astype(np.float32),
                        (np.float32(1.0) / td).astype(np.float32))
            s = self.state
            if s.sbuf is None:            # checkpoint senza STP: parte da riposo
                s.sbuf, s.stp_x = s.buf.copy(), np.ones(self.topo.shape, np.float32)
                s.stp_u = U.copy()
            elif state is None:
                s.stp_u = U.copy()        # stato nuovo: u a riposo con la U di ogni neurone
        self._stepper = None
        if config.run.backend == "numba":
            from .numba_backend import NumbaStepper

            self._stepper = NumbaStepper(self)
        elif config.run.backend == "mlx":
            from .mlx_backend import MLXStepper

            self._stepper = MLXStepper(self)  # stessa interfaccia: step(sim) -> attività del ciclo
        # corrente esterna per neurone (docs/model.md §3.5): None oppure array con la forma
        # della griglia, sommato all'ingresso sinaptico nel ciclo successivo. Lo imposta chi
        # usa la simulazione (es. analysis.memory), ciclo per ciclo; non fa parte dello stato.
        self.ext: np.ndarray | None = None
        # neuromodulatore globale M(t) per Hebb a tre fattori (§4.6): premio meno la sua media,
        # impostato da chi usa la simulazione, ciclo per ciclo; 0 = i pesi non cambiano per questa via
        self.modulator: float = 0.0
        if config.synapse.nmda and self.state.nmda is None:
            self.state.nmda = np.zeros(self.topo.shape, np.float32)
        if config.plasticity.three_factor.enabled and self.state.elig is None:    # checkpoint vecchio
            self.state.elig = np.zeros_like(self.state.w)
            self.state.ybar = np.zeros(self.topo.shape, np.float32)
        # buffer dei presinaptici, riusato a ogni ciclo
        self._p = np.empty((self.topo.K, *self.topo.shape), np.float32)
        r = config.run
        self.recorder = Recorder(
            self.topo, r.electrodes, r.histogram_every, r.record_electrode_weights, config.plasticity.w_max,
            r.weight_stats_every,
        )

    # ------------------------------------------------------------------ ciclo
    def step(self) -> None:
        cfg, topo, s = self.config, self.topo, self.state
        nc, pc = cfg.neuron, cfg.plasticity
        t = s.t

        if self._stepper is not None:  # ciclo completo compilato (numba_backend.py o mlx_backend.py)
            y = self._stepper.step(self)
            self.recorder.record(t, y, s.theta, s.alive, s.w)
            s.t = t + 1
            return

        # 1. attività presinaptiche ritardate
        p = dynamics.presynaptic(topo, s.sbuf if self.stp is not None else s.buf, t, out=self._p)
        counts = dynamics.presynaptic_counts(topo, s.active_count) if nc.mode == "frequency" else None
        if pc.temporal.enabled:     # Hebb temporale (§4.7): presinaptici e attività del ciclo prima
            L = s.buf.shape[0]
            if L < topo.n_slots + 1:
                raise ValueError("plasticity.temporal richiede uno slot in più nel buffer (stato creato senza)")
            p_prev = dynamics.presynaptic(topo, s.sbuf if self.stp is not None else s.buf, t - 1)
            y_prev = s.buf[(t - 1) % L].copy()

        # 2. attivazione
        u = dynamics.effective_input(topo, p, nc, counts)
        ext = self._ext()
        w_eff = s.w if self.rall is None else (s.w * self.rall).astype(np.float32)
        if cfg.synapse.nmda:          # sinapsi lente NMDA (§3.7): una corrente in più
            g = np.float32(nc.gain) if self.gain_map is None else self.gain_map
            s.nmda, i_nmda = dynamics.nmda_step(s.nmda, w_eff, u, s.v, s.theta, g, cfg.synapse, nc.slope)
            ext = i_nmda if ext is None else (ext + i_nmda).astype(np.float32)
        net, y = dynamics.activation(w_eff, u, s.theta, nc, s.v, ext, self.alpha, self.gain_map)
        y = np.where(s.alive, y, np.float32(0.0))
        s.v = np.where(s.alive, net, np.float32(0.0)).astype(np.float32)

        # 3. soglia, contatori, apoptosi (solo neuroni vivi)
        theta = np.where(s.alive, dynamics.update_threshold(s.theta, y, nc, cfg.init.theta0, self.th_rate_map), s.theta)
        s.active_count = np.where(s.alive & (y > nc.fm_active_level), s.active_count + 1, 0).astype(np.int32)
        quiet, dying = dynamics.apoptosis_step(net, theta, s.quiet_count, cfg.apoptosis)
        dying &= s.alive
        s.quiet_count = np.where(s.alive, quiet, s.quiet_count).astype(np.int32)
        s.theta = theta.astype(np.float32)
        if dying.any():
            s.alive = s.alive & ~dying
            y = np.where(dying, np.float32(0.0), y)

        # 4. scrittura nel buffer dei ritardi (e plasticità a breve termine, §4.4)
        s.buf[t % s.buf.shape[0]] = y
        if self.stp is not None:
            s.stp_u, s.stp_x, s.sbuf[t % s.buf.shape[0]] = dynamics.stp_step(s.stp_u, s.stp_x, y, *self.stp)

        # 5. plasticità
        dw = None
        if pc.hebb.enabled and t % pc.hebb.every == 0:
            dw = _acc(dw, hebb.delta(p, y, s.w, pc.hebb.rate * pc.hebb.every, pc.hebb.forget))
        if pc.kandel.enabled and t % pc.kandel.every == 0:
            dw = _acc(dw, kandel.delta(p, s.w, self._kandel_m, pc.kandel.rate * pc.kandel.every))
        if pc.retro.enabled:
            s.conc = retro.update_concentration(s.conc, y, pc.retro.decay)
            if t % pc.retro.every == 0:
                c_hat = retro.diffuse(topo, s.conc)
                dw = _acc(dw, retro.delta(p, s.w, c_hat, pc.retro.rate * pc.retro.every))
        if pc.temporal.enabled:
            dw = _acc(dw, temporal.delta(p, p_prev, y, y_prev, s.w, pc.temporal.rate))
        if pc.three_factor.enabled:
            tf = pc.three_factor
            s.elig, s.ybar = three_factor.trace_step(s.elig, s.ybar, p, y, tf.tau_e, tf.tau_y, tf.trace,
                                                        self._z)
            if self.modulator != 0.0:
                dw = _acc(dw, three_factor.delta(s.elig, s.w, tf.rate, float(self.modulator)))
        if dw is not None:
            s.w = apply_delta(s.w, dw, s.alive, pc.w_max, pc.preserve_sign)
        if pc.normalize.enabled and t % pc.normalize.every == 0:
            s.w = normalize.normalize(s.w, s.alive, *self._norm_targets, pc.w_max)

        # 6. misure
        self.recorder.record(t, y, s.theta, s.alive, s.w)
        s.t = t + 1

    def _ext(self) -> np.ndarray | None:
        """Corrente esterna del ciclo corrente più il rumore intrinseco (§3.5–3.6), o None."""
        z = noise.for_config(self.config, self.state.t, self.topo.shape)
        self._z = z         # per la traccia "noise" di Hebb a tre fattori (§4.6)
        if self.ext is None:
            return z
        ext = np.asarray(self.ext, dtype=np.float32)
        if ext.shape != self.topo.shape:
            raise ValueError(f"Simulation.ext deve avere forma {self.topo.shape}, non {ext.shape}")
        if self.input_scale is not None:
            ext = (ext * self.input_scale).astype(np.float32)
        return ext if z is None else (ext + z).astype(np.float32)

    def run(
        self,
        steps: int | None = None,
        *,
        checkpoint: Callable[["Simulation"], None] | None = None,
        checkpoint_every_s: float | None = None,
        progress: Callable[["Simulation", float], None] | None = None,
        should_stop: Callable[[], bool] | None = None,
    ) -> bool:
        """Esegue fino al ciclo ``steps`` (default ``config.run.steps``).

        ``checkpoint`` viene chiamato ogni ``checkpoint_every_s`` secondi e alla fine.
        ``should_stop`` viene controllato tra un ciclo e l'altro: se restituisce True il
        run si ferma dopo un ciclo completo. Restituisce True se il run è completo.
        """
        target = self.config.run.steps if steps is None else steps
        every = self.config.run.checkpoint_every_s if checkpoint_every_s is None else checkpoint_every_s
        t0 = last_ck = last_pr = time.monotonic()
        start = self.state.t
        while self.state.t < target:
            if should_stop and should_stop():
                break
            self.step()
            now = time.monotonic()
            if progress and now - last_pr >= 1.0:
                progress(self, (self.state.t - start) / max(now - t0, 1e-9))
                last_pr = now
            if checkpoint and every and now - last_ck >= every:
                checkpoint(self)
                last_ck = now
        if checkpoint:
            checkpoint(self)
        return self.state.t >= target


def _acc(total, d):
    return d if total is None else total + d
