"""Backend Numba: un ciclo completo della rete in un solo kernel compilato.

Il backend NumPy (`simulation.py`) è limitato dalla banda di memoria: ogni operazione
vettoriale rilegge e riscrive l'intero array dei pesi (K × neuroni), una dozzina di
volte per ciclo. Qui ogni neurone legge i presinaptici, calcola ingresso, membrana,
attivazione, soglia, contatori e apoptosi, e aggiorna i propri pesi con Hebb in un
unico passaggio: i pesi vengono letti e scritti una volta sola. Il ciclo sui neuroni
è parallelo su tutti i core (``prange``); il numero di thread si regola con la
variabile d'ambiente ``NUMBA_NUM_THREADS`` (1 se si lanciano più simulazioni in
parallelo con ``multiprocessing``).

Stesso modello di docs/model.md, ma **non identico bit per bit** al backend NumPy:
l'ordine delle somme e la precisione intermedia (float64 qui) cambiano le ultime
cifre, e in una dinamica caotica le traiettorie poi divergono. I test verificano che
un ciclo dia gli stessi valori entro 1e-5 e che le statistiche coincidano.

Limiti: solo la legge di Hebb (Kandel e retrodiffusione → usare il backend NumPy).
"""

from __future__ import annotations

import math

import numpy as np

try:
    import numba
    from numba import njit, prange
except ImportError:  # pragma: no cover - dipende dall'ambiente
    numba = None


def available() -> bool:
    return numba is not None


def unsupported(config) -> list[str]:
    """Funzioni della configurazione che questo backend non implementa."""
    pc = config.plasticity
    out = []
    if pc.kandel.enabled:
        out.append("plasticity.kandel")
    if pc.retro.enabled:
        out.append("plasticity.retro")
    g = config.grid
    if min(g.shape) <= max(g.levels, g.long_max if g.long_range else 0):
        out.append("griglie con lato <= grid.levels (o grid.long_max)")
    return out


if numba is not None:

    @njit(inline="always")
    def _wrap(x, n, periodic):
        """Indice x su un asse lungo n: richiuso (periodico) o -1 se fuori (bordi aperti)."""
        if x < 0:
            return x + n if periodic else -1
        if x >= n:
            return x - n if periodic else -1
        return x

    @njit(parallel=True, cache=True)
    def _step(buf, t, w, theta, v, ac_old, ac_new, qc, alive, off, lvl, level_phase,
              periodic, freq, gain, slope, alpha, mult, spike, refr, theta_min, th_step, theta0,
              fm_level, apo_cycles, net_level, theta_level, hebb_on, rate, lam, w_max, preserve,
              ext, has_ext, alpha_arr, het, th_rate, th_leak, log_theta0, dmap, has_dmap,
              gain_arr, has_gain, rate_arr, has_rate, sbuf, stp, su, sx, sU, sitf, sitd, norm_on, n_te, n_ti,
              lsrc, has_lsrc, n_loc, tf_on, elig, ybar, tf_decay, tf_rm, tf_ity, tf_cubic, tf_noise, zarr, tm_on, tm_rate,
              nm_on, nmda, nm_rho, nm_alpha, ra_on, ratt):
        # Parallelo sui piani i; dentro un piano, per ogni sinapsi a si scorre il piano
        # (j, k) in ordine di memoria. Così i pesi w[a, i, :, :] si leggono a blocchi
        # contigui: con l'ordine "per neurone" le 26 sinapsi di un neurone distano
        # esattamente una griglia, e con lati potenza di 2 si scontrano nella cache.
        L = buf.shape[0]
        n0, n1, n2 = theta.shape
        K = off.shape[0]
        slot_w = t % L
        two_pi = 2.0 * math.pi
        rb = sbuf if stp else buf      # buffer letto dai postsinaptici: segnale trasmesso con la STP
        KL = n_loc if has_lsrc else K  # sinapsi con offset uguale per tutti; le altre da lsrc (§1.1)
        n12 = n1 * n2
        for i in prange(n0):
            net = np.zeros((n1, n2))
            netE = np.zeros((n1, n2))       # parte eccitatoria, per le sinapsi lente (§3.7)
            # 1. ingresso sinaptico del piano
            for a in range(KL, K):     # connessioni lontane per neurone
                for j in range(n1):
                    for k in range(n2):
                        idx = lsrc[a - KL, i, j, k]
                        if idx < 0:
                            continue
                        ii, rem = idx // n12, idx % n12
                        jj, kk = rem // n2, rem % n2
                        pa = float(rb[(t - dmap[a, i, j, k]) % L, ii, jj, kk])
                        if freq:
                            pa = pa * math.cos(two_pi * pa * ac_old[ii, jj, kk] + level_phase[a])
                        wv = float(w[a, i, j, k])
                        if ra_on:          # Rall semplificato (§3.8)
                            wv = wv * float(ratt[a, i, j, k])
                        net[j, k] += wv * pa
                        if nm_on and wv > 0.0:
                            netE[j, k] += wv * pa
            for a in range(KL):
                ii = _wrap(i + off[a, 0], n0, periodic)
                if ii < 0:
                    continue
                src = (t - lvl[a]) % L
                for j in range(n1):
                    jj = _wrap(j + off[a, 1], n1, periodic)
                    if jj < 0:
                        continue
                    for k in range(n2):
                        kk = _wrap(k + off[a, 2], n2, periodic)
                        if kk < 0:
                            continue
                        s2 = src
                        if has_dmap:
                            s2 = (t - dmap[a, i, j, k]) % L
                        pa = float(rb[s2, ii, jj, kk])
                        if freq:
                            pa = pa * math.cos(two_pi * pa * ac_old[ii, jj, kk] + level_phase[a])
                        wv = float(w[a, i, j, k])
                        if ra_on:          # Rall semplificato (§3.8)
                            wv = wv * float(ratt[a, i, j, k])
                        net[j, k] += wv * pa
                        if nm_on and wv > 0.0:
                            netE[j, k] += wv * pa
            # 2–4. membrana, attivazione, soglia, contatori, apoptosi, buffer dei ritardi
            ys = np.zeros((n1, n2))
            am = np.zeros((n1, n2))
            for j in range(n1):
                for k in range(n2):
                    gk = float(gain_arr[i, j, k]) if has_gain else gain
                    V = net[j, k] * gk
                    if has_ext:
                        V += float(ext[i, j, k])
                    if nm_on:
                        so = float(nmda[i, j, k])
                        sn = so + (gk * netE[j, k] - so) * nm_alpha
                        nmda[i, j, k] = sn
                        gate = 0.5 * (1.0 + math.tanh(0.5 * (float(v[i, j, k]) - float(theta[i, j, k])) / slope))
                        V += nm_rho * gate * sn
                    if het:
                        ak = float(alpha_arr[i, j, k])
                        V = (1.0 - ak) * float(v[i, j, k]) + ak * V
                    elif alpha < 1.0:
                        V = (1.0 - alpha) * float(v[i, j, k]) + alpha * V
                    al = alive[i, j, k]
                    th = float(theta[i, j, k])
                    y = 0.0
                    if al:
                        y = 0.5 * (1.0 + math.tanh(0.5 * (V - th) / slope))
                        v[i, j, k] = V
                        if mult:
                            tr = float(rate_arr[i, j, k]) if has_rate else th_rate
                            if tr == 1.0:
                                th = th * (1.0 + y / spike - 1.0 / refr)
                            else:
                                th = th * (1.0 + tr * (y / spike - 1.0 / refr))
                            if th_leak > 0.0:
                                lt = math.log(max(th, theta_min))
                                th = math.exp(lt - th_leak * (lt - log_theta0))
                        else:
                            th = th + th_step * y - (th - theta0) / refr
                        if th < theta_min:
                            th = theta_min
                        theta[i, j, k] = th
                    else:
                        v[i, j, k] = 0.0
                    if al and y > fm_level:
                        ac_new[i, j, k] = ac_old[i, j, k] + 1
                    else:
                        ac_new[i, j, k] = 0
                    if apo_cycles > 0:
                        cnt = 0
                        if abs(V) < net_level and th < theta_level:
                            cnt = qc[i, j, k] + 1
                        if al:
                            qc[i, j, k] = cnt
                            if cnt >= apo_cycles:
                                al = False
                                alive[i, j, k] = False
                                y = 0.0
                    # slot non letto in questo ciclo: nessuna interferenza tra thread
                    buf[slot_w, i, j, k] = y
                    if stp:
                        Uk = float(sU[i, j, k])
                        uo = float(su[i, j, k])
                        xo = float(sx[i, j, k])
                        un = uo + (Uk - uo) * float(sitf[i, j, k]) + Uk * (1.0 - uo) * y
                        r = un * xo * y
                        su[i, j, k] = un
                        sx[i, j, k] = xo + (1.0 - xo) * float(sitd[i, j, k]) - r
                        sbuf[slot_w, i, j, k] = r / Uk
                    ys[j, k] = y
                    am[j, k] = 1.0 if al else 0.0
            # 5. Hebb (e tre fattori, §4.6) sui pesi entranti del piano
            w_upd = hebb_on or tm_on or (tf_on and tf_rm != 0.0)
            if hebb_on or tf_on or tm_on:
                for a in range(K):
                    ii = _wrap(i + off[a, 0], n0, periodic) if a < KL else 0
                    src = (t - lvl[a]) % L
                    for j in range(n1):
                        jj = _wrap(j + off[a, 1], n1, periodic) if a < KL else 0
                        for k in range(n2):
                            kk = _wrap(k + off[a, 2], n2, periodic) if a < KL else 0
                            pa = 0.0
                            pp = 0.0                 # presinaptico al ciclo prima (Hebb temporale)
                            if a >= KL:
                                idx = lsrc[a - KL, i, j, k]
                                if idx >= 0:
                                    ii2, rem = idx // n12, idx % n12
                                    dd = dmap[a, i, j, k]
                                    pa = float(rb[(t - dd) % L, ii2, rem // n2, rem % n2])
                                    if tm_on:
                                        pp = float(rb[(t - 1 - dd) % L, ii2, rem // n2, rem % n2])
                            elif ii >= 0 and jj >= 0 and kk >= 0:
                                dd = lvl[a]
                                if has_dmap:
                                    dd = dmap[a, i, j, k]
                                pa = float(rb[(t - dd) % L, ii, jj, kk])
                                if tm_on:
                                    pp = float(rb[(t - 1 - dd) % L, ii, jj, kk])
                            wa = float(w[a, i, j, k])
                            sg = 0.0
                            if wa > 0.0:
                                sg = 1.0
                            elif wa < 0.0:
                                sg = -1.0
                            d = 0.0
                            if hebb_on:
                                d = rate * (pa * ys[j, k] * sg - lam * wa)
                            if tm_on:
                                d += tm_rate * sg * (pp * ys[j, k] - pa * float(buf[(t - 1) % L, i, j, k]))
                            if tf_on:
                                if tf_noise:
                                    x = pa * float(zarr[i, j, k])
                                else:
                                    x = pa * (ys[j, k] - float(ybar[i, j, k]))
                                if tf_cubic:
                                    x = x * x * x
                                e = tf_decay * float(elig[a, i, j, k]) + x
                                elig[a, i, j, k] = e
                                d += tf_rm * e * sg
                            if not w_upd:
                                continue
                            nw = wa + d * am[j, k]
                            if preserve:
                                if wa >= 0.0:
                                    nw = min(max(nw, 0.0), w_max)
                                else:
                                    nw = min(max(nw, -w_max), 0.0)
                            else:
                                nw = min(max(nw, -w_max), w_max)
                            w[a, i, j, k] = nw
            if tf_on:
                for j in range(n1):
                    for k in range(n2):
                        yb = float(ybar[i, j, k])
                        ybar[i, j, k] = yb + (ys[j, k] - yb) * tf_ity
            # 6. normalizzazione omeostatica delle afferenze (§4.5)
            if norm_on:
                for j in range(n1):
                    for k in range(n2):
                        if am[j, k] == 0.0:
                            continue
                        se = 0.0
                        si = 0.0
                        for a in range(K):
                            wa = float(w[a, i, j, k])
                            if wa > 0.0:
                                se += wa
                            elif wa < 0.0:
                                si -= wa
                        fe = n_te / se if se > 0.0 else 1.0
                        fi = n_ti / si if si > 0.0 else 1.0
                        for a in range(K):
                            wa = float(w[a, i, j, k])
                            nw = wa * fe if wa > 0.0 else wa * fi
                            w[a, i, j, k] = min(max(nw, -w_max), w_max)


class NumbaStepper:
    """Esegue ``Simulation.step`` con il kernel Numba; stato aggiornato in place."""

    def __init__(self, sim):
        if numba is None:
            raise ImportError("run.backend = 'numba' richiede il pacchetto numba (pip install numba)")
        missing = unsupported(sim.config)
        if missing:
            raise ValueError("il backend numba non supporta: " + ", ".join(missing) + " (usa run.backend = 'numpy')")
        topo, nc = sim.topo, sim.config.neuron
        self.off = np.ascontiguousarray(topo.offsets, dtype=np.int64)
        self.lvl = np.ascontiguousarray(topo.delay_of, dtype=np.int64)     # ritardo di ogni sinapsi
        self.level_phase = (topo.level_of * (2.0 * np.pi / topo.levels)).astype(np.float64)
        self.periodic = bool(topo.periodic)
        self.freq = nc.mode == "frequency"
        self._ac_spare = None
        self._no_ext = np.zeros((1, 1, 1), np.float32)  # segnaposto quando non c'è corrente esterna
        self.alpha = (np.ascontiguousarray(sim.alpha, dtype=np.float32) if sim.alpha is not None
                      else np.ones((1, 1, 1), np.float32))  # α per neurone, o segnaposto
        self.dmap = (np.ascontiguousarray(topo.delay_map, dtype=np.int64) if topo.delay_map is not None
                     else np.zeros((1, 1, 1, 1), np.int64))  # ritardi eterogenei, o segnaposto
        self._one = np.ones((1, 1, 1), np.float32)  # segnaposto per guadagno e η per neurone
        self.lsrc = (np.ascontiguousarray(topo.long_src, dtype=np.int64) if topo.long_src is not None
                     else np.zeros((1, 1, 1, 1), np.int64))  # connessioni lontane per neurone, o segnaposto

    def _stp(self, sim):
        """Argomenti della plasticità a breve termine: (sbuf, attiva, u, x, U, 1/τ_f, 1/τ_d)."""
        if sim.stp is None:
            z = self._one
            return (np.zeros((1, 1, 1, 1), np.float32), False, z, z, z, z, z)
        s = sim.state
        for name in ("sbuf", "stp_u", "stp_x"):
            if not getattr(s, name).flags.c_contiguous:
                setattr(s, name, np.ascontiguousarray(getattr(s, name)))
        U, itf, itd = (np.ascontiguousarray(a) for a in sim.stp)
        return (s.sbuf, True, s.stp_u, s.stp_x, U, itf, itd)

    def _tf(self, sim):
        """Argomenti di Hebb a tre fattori: (attiva, traccia, ȳ, decadimento, η₃·M, 1/τ_y, cubica)."""
        tf = sim.config.plasticity.three_factor
        if not tf.enabled:
            return (False, np.zeros((1, 1, 1, 1), np.float32), self._one, 0.0, 0.0, 0.0, False, False, self._one)
        s = sim.state
        for name in ("elig", "ybar"):
            if not getattr(s, name).flags.c_contiguous:
                setattr(s, name, np.ascontiguousarray(getattr(s, name)))
        return (True, s.elig, s.ybar, 1.0 - 1.0 / tf.tau_e, float(tf.rate * sim.modulator), 1.0 / tf.tau_y,
                tf.trace == "cubic", tf.trace == "noise",
                self._one if tf.trace != "noise" else np.ascontiguousarray(sim._z, dtype=np.float32))

    def _rall(self, sim):
        if sim.rall is None:
            return np.ones((1, 1, 1, 1), np.float32)
        if not sim.rall.flags.c_contiguous:
            sim.rall = np.ascontiguousarray(sim.rall)
        return sim.rall

    def _nmda(self, sim):
        sy = sim.config.synapse
        if not sy.nmda:
            return (False, self._one, 0.0, 0.0)
        s = sim.state
        if not s.nmda.flags.c_contiguous:
            s.nmda = np.ascontiguousarray(s.nmda)
        return (True, s.nmda, float(sy.nmda_fraction), float(sy.nmda_alpha))

    def _map(self, m):
        return self._one if m is None else np.ascontiguousarray(m, dtype=np.float32)

    def step(self, sim) -> np.ndarray:
        cfg, s = sim.config, sim.state
        nc, ac, pc = cfg.neuron, cfg.apoptosis, cfg.plasticity
        for name in ("buf", "w", "theta", "v", "active_count", "quiet_count", "alive"):
            arr = getattr(s, name)
            if not arr.flags.c_contiguous:
                setattr(s, name, np.ascontiguousarray(arr))
        if self._ac_spare is None or self._ac_spare.shape != s.active_count.shape:
            self._ac_spare = np.empty_like(s.active_count)
        t = s.t
        if pc.temporal.enabled and s.buf.shape[0] < sim.topo.n_slots + 1:
            raise ValueError("plasticity.temporal richiede uno slot in più nel buffer (stato creato senza)")
        ext = sim._ext()
        if ext is None:
            ext = self._no_ext
        else:
            ext = np.ascontiguousarray(ext)
        hebb_on = pc.hebb.enabled and t % pc.hebb.every == 0
        _step(s.buf, t, s.w, s.theta, s.v, s.active_count, self._ac_spare, s.quiet_count, s.alive,
              self.off, self.lvl, self.level_phase, self.periodic, self.freq,
              float(nc.gain), float(nc.slope), float(nc.membrane_alpha), nc.threshold_rule == "multiplicative",
              float(nc.spike_level), float(nc.refractory), float(nc.theta_min), float(nc.threshold_step),
              float(cfg.init.theta0), float(nc.fm_active_level), int(ac.cycles), float(ac.net_level),
              float(ac.theta_level), hebb_on, float(pc.hebb.rate * pc.hebb.every),
              float(pc.hebb.forget * pc.hebb.forget), float(pc.w_max), bool(pc.preserve_sign),
              ext, ext is not self._no_ext, self.alpha, sim.alpha is not None,
              float(nc.threshold_rate), float(nc.threshold_leak),
              math.log(cfg.init.theta0) if nc.threshold_leak > 0 else 0.0,
              self.dmap, sim.topo.delay_map is not None,
              self._map(sim.gain_map), sim.gain_map is not None, self._map(sim.th_rate_map), sim.th_rate_map is not None,
              *self._stp(sim), pc.normalize.enabled and t % pc.normalize.every == 0, *sim._norm_targets,
              self.lsrc, sim.topo.long_src is not None, int(sim.topo.n_local), *self._tf(sim),
              bool(pc.temporal.enabled), float(pc.temporal.rate), *self._nmda(sim),
              sim.rall is not None, self._rall(sim))
        s.active_count, self._ac_spare = self._ac_spare, s.active_count
        return s.buf[t % s.buf.shape[0]]
