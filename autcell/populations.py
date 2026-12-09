"""Tipi di neurone nella configurazione (docs/model.md §5.1): ``[[populations]]``.

Generalizza la classe ``Mista`` delle prove 31–37 (due popolazioni in lastre o a caso) e la
porta nel nucleo, così ogni backend la riceve dalle mappe per neurone che sa già usare
(``Simulation.alpha``, ``gain_map``, ``th_rate_map``) più la scala della corrente esterna.
Con ``populations`` vuota non cambia nulla.

Costruzione, deterministica dato ``init.seed`` (stessi generatori e stesso ordine di ``Mista``,
quindi la baseline 5 e la 6 si rifanno identiche bit per bit):

1. regioni: lastre lungo un asse, o neuroni a caso (generatore ``[seed, 0xB0B]``), o gradiente;
2. guadagno, η, frazione inibitoria, connessioni lontane e scala d'ingresso per neurone;
3. α: per ogni popolazione che lo fissa, un'estrazione log-uniforme in [α_min, α] sull'intera
   griglia (generatore ``[seed, 0xB0B, 1]``), usata nei suoi neuroni;
4. solo per uno stato nuovo: segni per neurone riestratti (stesso generatore, principio di
   Dale) e pesi delle connessioni lontane in più azzerati.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class PopulationMaps:
    index: np.ndarray            # popolazione di ogni neurone: −1 = di base, i = populations[i] (gradiente: −1)
    gain: np.ndarray | None
    th_rate: np.ndarray | None
    alpha: np.ndarray | None
    input_scale: np.ndarray | None
    stp: tuple | None = None      # (U, τ_f, τ_d) per neurone presinaptico, se qualche popolazione li fissa


def _region(p, shape, seed, taken):
    if p.region == "slab":
        n = shape[p.axis]
        lo, hi = int(round(p.start * n)), int(round(p.stop * n))
        m = np.zeros(shape, bool)
        sl = [slice(None)] * 3
        sl[p.axis] = slice(lo, hi)
        m[tuple(sl)] = True
        return m
    if p.region == "random":
        rng = np.random.default_rng([int(seed), 0xB0B])
        n = int(np.prod(shape))
        order = rng.permutation(n)
        order = order[~taken.reshape(-1)[order]]       # disgiunta dalle popolazioni casuali precedenti
        m = np.zeros(n, bool)
        m[order[: int(round(p.fraction * n))]] = True
        return m.reshape(shape)
    return np.ones(shape, bool)                         # gradient


def _coord(shape, axis):
    n = shape[axis]
    x = np.arange(n, dtype=np.float64) / max(n - 1, 1)
    s = [1, 1, 1]
    s[axis] = n
    return np.broadcast_to(x.reshape(s), shape)


def build(cfg, topo, state=None, new_state: bool = False) -> PopulationMaps | None:
    """Mappe per neurone delle popolazioni di ``cfg``; None se non ce ne sono.

    Con ``new_state`` modifica in posto i pesi di ``state`` (segni e connessioni lontane):
    va fatto una volta sola, sullo stato appena creato da ``init_state``.
    """
    pops = cfg.populations
    if not pops:
        return None
    nc, ic, g = cfg.neuron, cfg.init, cfg.grid
    shape, seed = tuple(topo.shape), int(ic.seed)
    index = np.full(shape, -1, np.int32)
    gain = np.full(shape, nc.gain, np.float64)
    rate = np.full(shape, nc.threshold_rate, np.float64)
    inh = np.full(shape, ic.inhibitory_fraction, np.float64)
    longr = np.full(shape, g.long_range, np.int64)
    scale = np.ones(shape, np.float64)
    sy = cfg.synapse
    stp = [np.full(shape, v, np.float64) for v in (sy.U, sy.tau_f, sy.tau_d)]
    any_stp = False
    any_gain = any_rate = any_scale = False
    taken = np.zeros(shape, bool)
    masks = []
    for i, p in enumerate(pops):
        m = _region(p, shape, seed, taken if p.region == "random" else np.zeros(shape, bool))
        if p.region == "random":
            taken |= m
        masks.append(m)
        x = _coord(shape, p.axis) if p.region == "gradient" else None
        lin = (lambda base, v: base + (v - base) * x) if x is not None else (lambda base, v: v)
        if p.region != "gradient":
            index[m] = i
        if p.gain is not None:
            gain = np.where(m, lin(nc.gain, p.gain), gain); any_gain = True
        if p.threshold_rate is not None:
            rate = np.where(m, lin(nc.threshold_rate, p.threshold_rate), rate); any_rate = True
        if p.sign == "mixed" and p.inhibitory_fraction is not None:
            inh = np.where(m, lin(ic.inhibitory_fraction, p.inhibitory_fraction), inh)
        elif p.sign != "mixed":
            inh = np.where(m, 1.0 if p.sign == "inhibitory" else 0.0, inh)
        if p.long_range is not None:
            longr = np.where(m, np.rint(lin(g.long_range, p.long_range)).astype(np.int64), longr)
        for k, name in enumerate(("stp_U", "stp_tau_f", "stp_tau_d")):
            v = getattr(p, name)
            if v is not None:
                stp[k] = np.where(m, lin((sy.U, sy.tau_f, sy.tau_d)[k], v), stp[k]); any_stp = True
        if p.input_scale is not None and p.input_scale != "gain":
            scale = np.where(m, float(p.input_scale), scale); any_scale = True
    gain32 = gain.astype(np.float32)
    for p, m in zip(pops, masks):
        if p.input_scale == "gain":
            scale = np.where(m, gain32 / np.float32(nc.gain), scale); any_scale = True

    # α: mappa di base (eterogenea o costante), poi un'estrazione per popolazione che lo fissa
    from .dynamics import alpha_map
    base_alpha = alpha_map(nc, shape, seed)
    alpha = None
    rng = np.random.default_rng([seed, 0xB0B, 1])
    for p, m in zip(pops, masks):
        if p.membrane_alpha is None:
            continue
        if alpha is None:
            alpha = (np.full(shape, nc.membrane_alpha, np.float32) if base_alpha is None else base_alpha).astype(np.float64)
        hi = p.membrane_alpha
        lo = p.membrane_alpha_min if p.membrane_alpha_min else hi
        if p.region == "gradient":
            b_hi = nc.membrane_alpha
            b_lo = nc.membrane_alpha_min if nc.heterogeneous_alpha else b_hi
            x = _coord(shape, p.axis)
            lo_x = np.exp(np.log(b_lo) + (np.log(lo) - np.log(b_lo)) * x)
            hi_x = np.exp(np.log(b_hi) + (np.log(hi) - np.log(b_hi)) * x)
            a = np.exp(rng.uniform(np.log(lo_x), np.log(hi_x)))
        else:
            a = np.exp(rng.uniform(np.log(lo), np.log(hi), shape))
        alpha = np.where(m, a, alpha)
    if alpha is not None:
        alpha = alpha.astype(np.float32)

    if new_state:
        if state is None:
            raise ValueError("new_state richiede lo stato")
        sign = np.where(rng.random(shape) < inh, -1.0, 1.0).astype(np.float32)
        w = state.w
        for a, d in enumerate(topo.offsets):
            w[a] = np.abs(w[a]) * topo.shift(sign, d)
        n_local = topo.n_local if topo.n_local >= 0 else topo.K
        for a in range(n_local, topo.K):
            cut = longr <= a - n_local                  # il neurone tiene solo le prime long_range lontane
            if cut.any():
                w[a][cut] = 0.0
    return PopulationMaps(index=index,
                          gain=gain.astype(np.float32) if any_gain else None,
                          th_rate=rate.astype(np.float32) if any_rate else None,
                          alpha=alpha, input_scale=scale.astype(np.float32) if any_scale else None,
                          stp=tuple(a.astype(np.float32) for a in stp) if any_stp else None)
