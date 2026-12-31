"""Attivazione, soglia adattativa e apoptosi (docs/model.md §2–3)."""

from __future__ import annotations

import numpy as np

from .config import ApoptosisConfig, NeuronConfig
from .topology import Topology


def presynaptic(topo: Topology, buf: np.ndarray, t: int, out: np.ndarray | None = None) -> np.ndarray:
    """p[a, i] = y(i + d_a, t - level_a): attività presinaptica ritardata (§2).

    Per ogni livello di ritardo la griglia viene allargata una volta sola con un
    "alone" di ``levels`` celle (copie periodiche o zeri con bordi aperti); ogni
    sinapsi è poi una semplice finestra di quella griglia, copiata in ``out``
    (riusabile tra un ciclo e l'altro per non allocare memoria).
    """
    L, lv = buf.shape[0], topo.reach
    if out is None:
        out = np.empty((topo.K, *buf.shape[1:]), dtype=buf.dtype)
    n0, n1, n2 = buf.shape[1:]
    mode = "wrap" if topo.periodic else "constant"
    padded = {}
    if topo.long_src is not None:
        flat = buf.reshape(L, -1)
        N = flat.shape[1]
    for a, (d, lvl) in enumerate(zip(topo.offsets, topo.delay_of)):
        lvl = int(lvl)
        if topo.long_src is not None and a >= topo.n_local:
            # connessioni lontane per neurone: lettura indicizzata (slot del ritardo, presinaptico)
            src = topo.long_src[a - topo.n_local].reshape(-1)
            slot = ((t - topo.delay_map[a].reshape(-1)) % L).astype(np.int64)
            v = flat.reshape(-1)[slot * N + np.maximum(src, 0)]
            out[a] = np.where(src < 0, np.float32(0.0), v).reshape(out.shape[1:])
            continue
        if lvl not in padded:
            padded[lvl] = np.pad(buf[(t - lvl) % L], lv, mode=mode)
        x, y, z = (lv + int(c) for c in d)
        if topo.delay_map is None:
            g = padded[lvl]
            np.copyto(out[a], g[x:x + n0, y:y + n1, z:z + n2])
            continue
        # ritardi eterogenei: ogni neurone legge lo slot del suo ritardo per questa sinapsi
        dm = topo.delay_map[a]
        for dv in range(lvl, lvl + topo.delay_jitter + 1):
            if dv not in padded:
                padded[dv] = np.pad(buf[(t - dv) % L], lv, mode=mode)
            np.copyto(out[a], padded[dv][x:x + n0, y:y + n1, z:z + n2], where=dm == dv)
    return out


def presynaptic_counts(topo: Topology, counts: np.ndarray) -> np.ndarray:
    """c(i + d_a) per ogni sinapsi: contatori di attività dei presinaptici."""
    return np.stack([topo.presyn(counts, a) for a in range(topo.K)])


def effective_input(
    topo: Topology, p: np.ndarray, cfg: NeuronConfig, pre_counts: np.ndarray | None = None
) -> np.ndarray:
    """Ingresso u[a, i] in modalità ampiezza o frequenza (§3.1)."""
    if cfg.mode == "amplitude":
        return p
    phase_step = 2.0 * np.pi / topo.levels
    level_phase = (topo.level_of * phase_step).astype(np.float32).reshape(-1, 1, 1, 1)
    return (p * np.cos(2.0 * np.pi * p * pre_counts + level_phase)).astype(np.float32)


def sigmoid(z: np.ndarray) -> np.ndarray:
    # forma con tanh: numericamente stabile per |z| grandi
    return 0.5 * (1.0 + np.tanh(0.5 * z))


def alpha_map(cfg: NeuronConfig, shape, seed: int) -> np.ndarray | None:
    """α per neurone, log-uniforme in [membrane_alpha_min, membrane_alpha]; None se omogeneo.

    Deterministico dato ``seed`` (``init.seed``), con un generatore separato da quello
    dello stato iniziale: attivare l'eterogeneità non cambia pesi e soglie iniziali.
    """
    if not cfg.heterogeneous_alpha:
        return None
    rng = np.random.default_rng([int(seed), 0xA1FA])
    lo, hi = np.log(cfg.membrane_alpha_min), np.log(cfg.membrane_alpha)
    return np.exp(rng.uniform(lo, hi, size=tuple(shape))).astype(np.float32)


def rall_map(cfg_syn, K: int, shape) -> np.ndarray | None:
    """Attenuazione dendritica per sinapsi (§3.8): (K, *shape) float32, o None se rall_base = 1.

    Generazione del ramo g = 1…G con probabilità 2^g / Σ 2^g (seme ``rall_seed``); fattore
    base^(−g) / E[base^(−g)], così la media attesa è 1 e cambia solo la disomogeneità.
    """
    b, G = float(cfg_syn.rall_base), int(cfg_syn.rall_generations)
    if b == 1.0:
        return None
    g = np.arange(1, G + 1)
    pg = 2.0 ** g / (2.0 ** g).sum()
    f = b ** (-g.astype(np.float64))
    f = f / float((pg * f).sum())
    rng = np.random.default_rng([int(cfg_syn.rall_seed), 0x4A11])
    idx = rng.choice(G, size=(K, *tuple(shape)), p=pg)
    return f[idx].astype(np.float32)


def activation(
    w: np.ndarray, u: np.ndarray, theta: np.ndarray, cfg: NeuronConfig, v_prev: np.ndarray | None = None,
    ext: np.ndarray | None = None, alpha: np.ndarray | None = None, gain: np.ndarray | None = None,
):
    """Risposta del neurone (§3.2). Restituisce (V, y).

    net = g · Σ_a w·u (+ I_ext) ;  V = (1 − α)·V_prec + α·net ;  y = σ((V − θ)/s).
    Con ``membrane_alpha`` = 1 (default) V = net: membrana senza memoria, come l'originale.
    ``ext`` è la corrente esterna per neurone (§3.5), sommata all'ingresso sinaptico.
    ``alpha``: α per neurone (vedi :func:`alpha_map`); se dato sostituisce ``membrane_alpha``.
    ``gain``: guadagno per neurone; se dato sostituisce ``cfg.gain``.
    """
    g = np.float32(cfg.gain) if gain is None else np.asarray(gain, np.float32)
    net = (g * np.einsum("a...,a...->...", w, u, dtype=np.float32)).astype(np.float32)
    if ext is not None:
        net = (net + ext).astype(np.float32)
    if alpha is not None and v_prev is not None:
        net = ((np.float32(1.0) - alpha) * v_prev + alpha * net).astype(np.float32)
    elif cfg.membrane_alpha < 1.0 and v_prev is not None:
        a = np.float32(cfg.membrane_alpha)
        net = ((np.float32(1.0) - a) * v_prev + a * net).astype(np.float32)
    y = sigmoid((net - theta) / np.float32(cfg.slope)).astype(np.float32)
    return net, y


def update_threshold(theta: np.ndarray, y: np.ndarray, cfg: NeuronConfig, theta0: float,
                     rate: np.ndarray | None = None) -> np.ndarray:
    """Soglia adattativa (§3.3). ``rate``: η per neurone; se dato sostituisce ``threshold_rate``."""
    if cfg.threshold_rule == "multiplicative":
        if rate is not None:
            new = theta * (1.0 + np.asarray(rate, np.float32) * (y / cfg.spike_level - 1.0 / cfg.refractory))
        elif cfg.threshold_rate == 1.0:
            new = theta * (1.0 + y / cfg.spike_level - 1.0 / cfg.refractory)
        else:
            new = theta * (1.0 + cfg.threshold_rate * (y / cfg.spike_level - 1.0 / cfg.refractory))
        if cfg.threshold_leak > 0.0:
            lt = np.log(np.maximum(new, cfg.theta_min, dtype=np.float32).astype(np.float64))
            new = np.exp(lt - cfg.threshold_leak * (lt - np.log(theta0)))
    else:
        new = theta + cfg.threshold_step * y - (theta - theta0) / cfg.refractory
    return np.maximum(new, cfg.theta_min).astype(np.float32)


def stp_step(u, x, y, U, itf, itd):
    """Plasticità a breve termine di Tsodyks e Markram per neurone presinaptico (§4.4).

    u⁺ = u + (U − u)/τ_f + U·(1 − u)·y ;  r = u⁺·x·y ;  x⁺ = x + (1 − x)/τ_d − r.
    Restituisce (u⁺, x⁺, segnale trasmesso r/U), tutto float32.
    """
    one = np.float32(1.0)
    un = (u + (U - u) * itf + U * (one - u) * y).astype(np.float32)
    r = (un * x * y).astype(np.float32)
    xn = (x + (one - x) * itd - r).astype(np.float32)
    return un, xn, (r / U).astype(np.float32)


def nmda_step(s, w, u, v, theta, gain, cfg_syn, slope):
    """Sinapsi lente NMDA (§3.7). Restituisce (s⁺, corrente aggiunta a net).

    e = g · Σ_{a: w > 0} w·u ;  s⁺ = s + (e − s) · α_s ;  I = ρ · σ((V_prec − θ)/pendenza) · s⁺.
    """
    e = (gain * np.einsum("a...,a...->...", np.maximum(w, np.float32(0.0)), u, dtype=np.float32)).astype(np.float32)
    sn = (s + (e - s) * np.float32(cfg_syn.nmda_alpha)).astype(np.float32)
    gate = sigmoid((v - theta) / np.float32(slope)).astype(np.float32)
    return sn, (np.float32(cfg_syn.nmda_fraction) * gate * sn).astype(np.float32)


def apoptosis_step(
    net: np.ndarray, theta: np.ndarray, quiet_count: np.ndarray, cfg: ApoptosisConfig
) -> tuple[np.ndarray, np.ndarray]:
    """Aggiorna il contatore di quiescenza; restituisce (contatore, neuroni che muoiono) (§3.4)."""
    if cfg.cycles == 0:
        return quiet_count, np.zeros(quiet_count.shape, dtype=bool)
    quiet = (np.abs(net) < cfg.net_level) & (theta < cfg.theta_level)
    count = np.where(quiet, quiet_count + 1, 0).astype(np.int32)
    return count, count >= cfg.cycles
