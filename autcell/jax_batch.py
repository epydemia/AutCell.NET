"""Più reti insieme sulla GPU con JAX (Nvidia/CUDA, anche TPU e CPU): ``BatchSimulation``.

Stessa interfaccia e stesso modello di :mod:`autcell.mlx_batch` (vedi lì il perché), con
connessioni lontane, ritardi eterogenei e guadagno, η e α per neurone
(:meth:`BatchSimulation.from_simulations`), scritta con JAX (https://github.com/jax-ml/jax) per le GPU Nvidia:

- B reti con la stessa griglia e parametri diversi avanzano insieme (i parametri numerici
  sono vettori B × 1, una sola compilazione per tutto il batch);
- :meth:`BatchSimulation.run` esegue i cicli a blocchi di ``chunk`` con ``jax.lax.scan``:
  un blocco intero è un'unica chiamata compilata sulla GPU, con l'ingresso a canali
  calcolato lì, e tornano alla CPU solo le letture e le medie.

Su una GPU discreta la memoria è separata dalla RAM: lo stato resta sempre sulla GPU,
e :meth:`BatchSimulation.state` ne fa una copia NumPy solo quando serve.

Installazione: ``pip install -e '.[jax]'`` (CPU, per i test) oppure
``pip install 'jax[cuda12]'`` sulla macchina con la GPU Nvidia. Il dispositivo è quello
predefinito di JAX (la GPU, se c'è); per forzare la CPU ``JAX_PLATFORMS=cpu``.

Tutto in float32 (anche la corrente d'ingresso, con ``precision=HIGHEST`` per evitare
il TF32 delle GPU recenti): non identico bit per bit al backend NumPy, come MLX e Numba.
Solo la legge di Hebb; nessun ``Recorder``.
"""

from __future__ import annotations

import math

import numpy as np

try:
    import jax
    import jax.numpy as jnp
    from jax import lax
except ImportError:  # pragma: no cover - dipende dall'ambiente
    jax = None

from . import noise as _noise
from .batch_common import BatchSetup, check_compatible  # noqa: F401  (check_compatible: API)
from .state import State


def available() -> bool:
    return jax is not None


def _cycle_fn(S: dict, hebb_every: int, G, delay, noise=None, stp=None, norm=None, tf=None, tm=None, nm=None):
    """Un ciclo di tutto il batch: (stato, P, t, corrente esterna o None) -> (stato, y).

    ``noise``: None oppure (tipo, σ B×1, probabilità B×1, seme B×1) del rumore intrinseco (§3.6).
    ``stp``: None oppure (U, 1/τ_f, 1/τ_d) B×N della plasticità a breve termine (§4.4); lo stato
    ha allora in coda (sbuf, u, x). ``tf``: None oppure (η₃, decadimento, 1/τ_y, cubica) di Hebb a
    tre fattori (§4.6); lo stato ha in coda anche (traccia, ȳ), e ``cycle`` riceve il modulatore (B,)."""
    K, L, N = S["K"], S["L"], S["N"]
    f32 = jnp.float32
    phase = jnp.asarray(S["level_phase"], f32)[None, :, None] if S["freq"] else None
    two_pi = 2.0 * math.pi
    Gc = jnp.minimum(G, N)                     # per i contatori: bordi aperti → cella nulla
    G = jnp.asarray(G)

    def cycle(st, P, t, ext, mod=None):
        buf, w, theta, v, ac, qc, alive, alpha = st[:8]
        sbuf, su, sx = st[8:11] if stp is not None else (None, None, None)
        elig, ybar = (st[-3:-1] if nm is not None else st[-2:]) if tf is not None else (None, None)
        nmda = st[-1] if nm is not None else None
        (gain, slope, _, spike, refr, theta_min, th_step, theta0, th_rate, th_leak, log_theta0, fm_level,
         net_level, theta_level, apo_cycles, rate, lam, w_max) = P
        B = buf.shape[0]
        # 1. presinaptici ritardati: una lettura indicizzata del buffer, stesso indice per tutte le reti
        slotoff = ((t - delay) % L) * N
        rb = sbuf if stp is not None else buf          # con la STP si legge il segnale trasmesso
        bflat = jnp.concatenate([rb.reshape(B, L * N), jnp.zeros((B, 1), f32)], axis=1)
        idx = jnp.minimum(G + slotoff, L * N).reshape(-1)         # slotoff (K, 1) o (K, N) con i ritardi eterogenei
        p = jnp.take(bflat, idx, axis=1, mode="clip").reshape(B, K, N)
        if tm is not None:     # Hebb temporale (§4.7): presinaptici e attività del ciclo prima
            idx_p = jnp.minimum(G + ((t - 1 - delay) % L) * N, L * N).reshape(-1)
            p_prev = jnp.take(bflat, idx_p, axis=1, mode="clip").reshape(B, K, N)
            y_prev = jnp.take(buf, (t - 1) % L, axis=1)
        uu = p
        if S["freq"]:
            acx = jnp.concatenate([ac, jnp.zeros((B, 1), jnp.int32)], axis=1)
            c = jnp.take(acx, Gc.reshape(-1), axis=1, mode="clip").reshape(B, K, N).astype(f32)
            uu = p * jnp.cos(two_pi * p * c + phase)
        # 2. membrana e attivazione
        V = (w * uu).sum(axis=1) * gain
        if noise is not None:
            kind, n_sigma, n_rate, n_seed = noise
            z = _noise.sample(jnp, n_seed, t, N, kind, n_sigma, n_rate)
            ext = z if ext is None else ext + z
        nm_tail = ()
        if nm is not None:          # sinapsi lente NMDA (§3.7)
            rho, a_s = nm
            sn = nmda + ((jnp.maximum(w, 0.0) * uu).sum(axis=1) * gain - nmda) * a_s
            nm_tail = (sn,)
            i_nm = rho * (0.5 * (1.0 + jnp.tanh(0.5 * (v - theta) / slope))) * sn
            ext = i_nm if ext is None else ext + i_nm
        if ext is not None:
            V = V + ext
        V = (1.0 - alpha) * v + alpha * V
        y = jnp.where(alive, 0.5 * (1.0 + jnp.tanh(0.5 * (V - theta) / slope)), 0.0)
        v_new = jnp.where(alive, V, 0.0)
        # 3. soglia, contatori, apoptosi
        if S["mult"]:
            thn = theta * (1.0 + th_rate * (y / spike - 1.0 / refr))
            if S["leak"]:
                lt = jnp.log(jnp.maximum(thn, theta_min))
                thn = jnp.where(th_leak > 0, jnp.exp(lt - th_leak * (lt - log_theta0)), thn)
        else:
            thn = theta + th_step * y - (theta - theta0) / refr
        th_new = jnp.where(alive, jnp.maximum(thn, theta_min), theta)
        ac_new = jnp.where(alive & (y > fm_level), ac + 1, 0).astype(jnp.int32)
        alive_new, qc_new = alive, qc
        if S["apo"]:
            quiet = (jnp.abs(V) < net_level) & (th_new < theta_level)
            cnt = jnp.where(quiet, qc + 1, 0).astype(jnp.int32)
            qc_new = jnp.where(alive, cnt, qc)
            dying = alive & (cnt >= apo_cycles)
            alive_new = alive & ~dying
            y = jnp.where(dying, 0.0, y)
        # 4. buffer dei ritardi
        slot = jnp.arange(L)[None, :, None] == t % L
        buf_new = jnp.where(slot, y[:, None, :], buf)
        extra = ()
        if stp is not None:
            sU, sitf, sitd = stp
            un = su + (sU - su) * sitf + sU * (1.0 - su) * y
            r = un * sx * y
            xn = sx + (1.0 - sx) * sitd - r
            extra = (jnp.where(slot, (r / sU)[:, None, :], sbuf), un, xn)
        # 5. Hebb, solo nei cicli multipli di ``every``, e Hebb a tre fattori (§4.6): le variazioni
        # si sommano e si applicano una volta sola, come nel backend NumPy
        am = alive_new.astype(f32)[:, None, :]
        wm = w_max[:, :, None]

        def clip(w, nw):
            if S["preserve"]:
                return jnp.where(w >= 0, jnp.clip(nw, 0.0, wm), jnp.clip(nw, -wm, 0.0))
            return jnp.minimum(jnp.maximum(nw, -wm), wm)

        tail = ()
        dtf = None
        if tf is not None:
            tf_rate, tf_decay, tf_ity, cubic, use_z = tf
            x = p * (z[:, None, :] if use_z else (y - ybar)[:, None, :])
            if cubic:
                x = x * x * x
            elig_n = tf_decay * elig + x
            tail = (elig_n, ybar + (y - ybar) * tf_ity)
            if mod is not None:
                dtf = (tf_rate * mod)[:, None, None] * elig_n * jnp.sign(w)
        if tm is not None:
            dtm = tm * jnp.sign(w) * (p_prev * y[:, None, :] - p * y_prev[:, None, :])
            dtf = dtm if dtf is None else dtf + dtm
        always = tm is not None          # con Hebb temporale i pesi cambiano a ogni ciclo
        w_new = w
        if hebb_every:
            def hebb(w):
                d = rate[:, :, None] * (p * y[:, None, :] * jnp.sign(w) - lam[:, :, None] * w)
                if dtf is not None:
                    d = d + dtf
                return clip(w, w + d * am)

            def no_hebb(w):
                if dtf is None:
                    return w
                if always:
                    return clip(w, w + dtf * am)
                return jnp.where((mod != 0)[:, None, None], clip(w, w + dtf * am), w)
            w_new = hebb(w) if hebb_every == 1 else lax.cond(t % hebb_every == 0, hebb, no_hebb, w)
        elif dtf is not None:
            w_new = clip(w, w + dtf * am) if always else jnp.where((mod != 0)[:, None, None], clip(w, w + dtf * am), w)
        if norm is not None:                       # normalizzazione omeostatica (§4.5)
            n_every, n_te, n_ti = norm

            def normalize(w):
                pos, neg = jnp.maximum(w, 0.0), jnp.minimum(w, 0.0)
                se, si = pos.sum(axis=1), -neg.sum(axis=1)                     # (B, N)
                fe = jnp.where(se > 0, n_te / jnp.where(se > 0, se, 1.0), 1.0)
                fi = jnp.where(si > 0, n_ti / jnp.where(si > 0, si, 1.0), 1.0)
                fe, fi = jnp.where(alive_new, fe, 1.0), jnp.where(alive_new, fi, 1.0)
                wm = w_max[:, :, None]
                return jnp.clip(pos * fe[:, None, :] + neg * fi[:, None, :], -wm, wm)
            w_new = normalize(w_new) if n_every == 1 else lax.cond(t % n_every == 0, normalize, lambda w: w, w_new)
        return (buf_new, w_new, th_new, v_new, ac_new, qc_new, alive_new, alpha) + extra + tail + nm_tail, y

    return cycle


def _ext(u, M, A, shared):
    x = u * A                                                                 # (B, C)
    hi = lax.Precision.HIGHEST
    if shared:
        return jnp.matmul(x, M, precision=hi)                                 # (B, N)
    return jnp.einsum("bc,bcn->bn", x, M, precision=hi)


class BatchSimulation:
    """B reti con la stessa griglia, avanzate insieme con JAX (GPU Nvidia, o CPU)."""

    def __init__(self, configs, states=None, alphas=None, gain_maps=None, th_rate_maps=None, input_scales=None):
        """``alphas``, ``gain_maps``, ``th_rate_maps``: mappe per neurone per ogni rete (vedi
        :class:`~autcell.batch_common.BatchSetup`); più comodo :meth:`from_simulations`."""
        if jax is None:
            raise ImportError("jax_batch richiede JAX (pip install 'jax[cuda12]' con GPU Nvidia, 'jax' per la CPU)")
        su = BatchSetup(configs, states, jitter=True, alphas=alphas, gain_maps=gain_maps, th_rate_maps=th_rate_maps,
                        input_scales=input_scales)
        self._su = su
        self.configs, self.topo, self.shape = su.configs, su.topo, su.shape
        self.B, self.N, self.K, self.L, self.t = su.B, su.N, su.K, su.L, su.t
        self._st = tuple(jnp.asarray(a) for a in su.arrays)
        self._P = tuple(jnp.asarray(p) for p in su.params)
        every = su.hebb.every if su.hebb.enabled else 0
        nz = None if su.noise_kind is None else (su.noise_kind, *(jnp.asarray(a) for a in su.noise))
        sp = None if su.stp is None else tuple(jnp.asarray(a) for a in su.stp)
        nm = None if su.normalize is None else (su.normalize[0], *(jnp.asarray(a) for a in su.normalize[1:]))
        tc = su.three_factor
        tfa = None if tc is None else (float(tc.rate), float(1.0 - 1.0 / tc.tau_e), float(1.0 / tc.tau_y),
                                       tc.trace == "cubic", tc.trace == "noise")
        tmp = su.configs[0].plasticity.temporal
        self._cycle = _cycle_fn(su.static, every, su.G, jnp.asarray(su.delay_kn.astype(np.int32)), nz, sp, nm, tfa,
                                float(tmp.rate) if tmp.enabled else None,
                                (float(su.configs[0].synapse.nmda_fraction), float(su.configs[0].synapse.nmda_alpha))
                                if su.configs[0].synapse.nmda else None)
        # sulla GPU lo stato vecchio si riusa in posto (donazione); sulla CPU JAX lo ignora con un avviso
        self._donate = (0,) if jax.default_backend() != "cpu" else ()
        self._fns = {}

    @classmethod
    def from_simulations(cls, sims) -> "BatchSimulation":
        """Batch da simulazioni già costruite, con il loro stato e le loro mappe per neurone
        (``alpha``, ``gain_map``, ``th_rate_map``): per esempio le reti a due popolazioni
        (baseline 5). Gli stati vengono copiati. Passa anche
        ``input_scale`` (popolazioni della configurazione, §5.1); le ampiezze per neurone di ``Mista``
        invece vanno messe a mano nelle maschere di :meth:`run` (B × C × N)."""
        return cls([s.config for s in sims], [s.state.copy() for s in sims],
                   alphas=[s.alpha for s in sims], gain_maps=[s.gain_map for s in sims],
                   th_rate_maps=[s.th_rate_map for s in sims],
                   input_scales=[getattr(s, "input_scale", None) for s in sims])

    @property
    def device(self) -> str:
        return str(jax.devices()[0])

    # ------------------------------------------------------------------ ciclo
    def _step_fn(self, has_ext, has_mod=False):
        key = ("step", has_ext, has_mod)
        if key not in self._fns:
            cycle = self._cycle

            def f(st, P, t, ext, mod):
                st, y = cycle(st, P, t, ext if has_ext else None, mod if has_mod else None)
                return st, y.mean(axis=1)
            self._fns[key] = jax.jit(f, donate_argnums=self._donate)
        return self._fns[key]

    def _run_fn(self, has_in, shared, rec, has_mod=False):
        key = ("run", has_in, shared, rec, has_mod)
        if key not in self._fns:
            cycle = self._cycle

            def f(st, P, t0, ts, U, M, A, pick, qm, MD):
                def body(st, x):
                    t, u, md = x
                    st, y = cycle(st, P, t0 + t, _ext(u, M, A, shared) if has_in else None, md if has_mod else None)
                    m = y.mean(axis=1)
                    if rec:
                        return st, (jnp.take(y, pick, axis=1), (y * qm).sum(axis=1), m)
                    return st, m
                return lax.scan(body, st, (ts, U, MD))
            self._fns[key] = jax.jit(f, donate_argnums=self._donate)
        return self._fns[key]

    def _mod(self, modulator, T=None):
        """Neuromodulatore per Hebb a tre fattori: scalare, (B,), (T,) o (T, B) → (B,) o (T, B)."""
        m = np.asarray(modulator, np.float32)
        if T is None:
            return np.broadcast_to(m, (self.B,)).copy()
        return np.broadcast_to(m[:, None] if m.ndim == 1 else m, (T, self.B)).copy()

    def step(self, ext: np.ndarray | None = None, modulator=None) -> np.ndarray:
        """Un ciclo; ``ext`` (B × N, o B × griglia) è la corrente esterna, ``modulator`` il
        neuromodulatore M(t) di Hebb a tre fattori (scalare o B). Restituisce l'attività media (B,)."""
        has_ext = ext is not None
        has_mod = modulator is not None and self._su.three_factor is not None
        e = jnp.asarray(self._su.scale_ext(ext)) if has_ext else jnp.zeros((1,), jnp.float32)
        md = jnp.asarray(self._mod(modulator)) if has_mod else jnp.zeros((1,), jnp.float32)
        self._st, m = self._step_fn(has_ext, has_mod)(self._st, self._P, jnp.int32(self.t), e, md)
        self.t += 1
        return np.asarray(m)

    def run(self, steps: int, U=None, masks=None, amps=None, pick=None, quiet=None, chunk: int = 64,
            modulator=None) -> dict:
        """Come :meth:`autcell.mlx_batch.BatchSimulation.run`: ``steps`` cicli con la corrente
        ``Σ_c amps[c] · U[t, c] · masks[c]``, eseguiti a blocchi di ``chunk`` con ``lax.scan``.
        ``modulator``: M(t) di Hebb a tre fattori, (T,) o (T × B).

        Restituisce ``mean`` (B × T) e, se dati ``pick`` e ``quiet``, ``states`` (B × T × n) e
        ``mean_q`` (B × T).
        """
        B = self.B
        has_in = U is not None
        shared = True
        z = jnp.zeros((1,), jnp.float32)
        M = A = z
        if has_in:
            Un, Mn, An, shared = self._su.inputs(U, masks, amps)
            M, A = jnp.asarray(Mn), jnp.asarray(An)
        rec = pick is not None or quiet is not None
        pk = jnp.asarray(np.asarray(pick if pick is not None else [0], np.int32))
        qm = jnp.asarray(self._su.quiet_mask(quiet))
        has_mod = modulator is not None and self._su.three_factor is not None
        MDn = self._mod(modulator, steps) if has_mod else None
        means, st, mq = [], [], []
        for s0 in range(0, steps, chunk):
            n = min(chunk, steps - s0)
            ts = jnp.arange(n, dtype=jnp.int32)
            Uc = jnp.asarray(np.ascontiguousarray(Un[s0:s0 + n])) if has_in else jnp.zeros((n,), jnp.float32)
            MDc = jnp.asarray(MDn[s0:s0 + n]) if has_mod else jnp.zeros((n,), jnp.float32)
            self._st, out = self._run_fn(has_in, shared, rec, has_mod)(self._st, self._P, jnp.int32(self.t), ts, Uc,
                                                                        M, A, pk, qm, MDc)
            self.t += n
            if rec:
                r, q_, m_ = (np.asarray(o) for o in out)
                st.append(r.transpose(1, 0, 2))
                mq.append(q_.T)
                means.append(m_.T)
            else:
                means.append(np.asarray(out).T)
        res = {"mean": np.concatenate(means, axis=1) if means else np.empty((B, 0), np.float32)}
        if pick is not None:
            res["states"] = np.concatenate(st, axis=1)
        if quiet is not None:
            res["mean_q"] = np.concatenate(mq, axis=1)
        return res

    # ------------------------------------------------------------------ stato
    def state(self, b: int) -> State:
        """Copia NumPy dello stato della rete ``b`` (dalla GPU alla RAM)."""
        return self._su.state_from([np.asarray(a[b]) for a in self._st], self.t)
