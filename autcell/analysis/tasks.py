"""Compiti non lineari per il reservoir: quanto la rete *elabora* gli ingressi passati.

La memory capacity (:mod:`.memory`) misura solo la memoria lineare: ricostruire u(t − k).
Molti compiti utili richiedono invece funzioni non lineari degli ingressi passati. Qui,
con lo stesso schema (corrente esterna su una parte dei neuroni, readout lineare ridge):

- **capacità quadratica** QC = Σ_k r²(k) per il bersaglio P₂(u(t − k)) = (3u² − 1)/2, il
  polinomio di Legendre di grado 2 (ortogonale agli ingressi lineari per u uniforme in
  [−1, 1], come nella "information processing capacity" di Dambre et al. 2012);
- **capacità incrociata** XC = Σ_k r²(k) per u(t − k) · u(t − k − 1), la versione continua
  dello XOR tra due ingressi consecutivi;
- **NARMA-10** (Atiya e Parlos 2000): un sistema non lineare con memoria di 10 cicli,
  guidato da s(t) = (u(t) + 1)/4 in [0; 0,5]; misura l'errore NRMSE (1 = non meglio della
  media, 0 = perfetto);
- **XOR ritardato** con ingresso binario u ∈ {−1, +1}: bersaglio b(t − k) XOR b(t − k − 1),
  capacità Σ_k r²(k) (0 se la rete risponde solo in modo lineare) e accuratezza del
  readout con soglia. Attenzione: l'accuratezza vale fino a 0,75 anche senza non
  linearità (una soglia lineare classifica bene 3 casi XOR su 4); conta la capacità.
"""

from __future__ import annotations

import numpy as np

from ..config import Config
from .memory import delayed, drive, ridge_r2


def narma10(s: np.ndarray) -> np.ndarray:
    """Serie NARMA-10 guidata da ``s`` (valori in [0; 0,5]).

    y(t+1) = 0,3·y(t) + 0,05·y(t)·Σ_{i=0..9} y(t − i) + 1,5·s(t − 9)·s(t) + 0,1
    """
    y = np.zeros(len(s))
    for t in range(9, len(s) - 1):
        y[t + 1] = 0.3 * y[t] + 0.05 * y[t] * y[t - 9:t + 1].sum() + 1.5 * s[t - 9] * s[t] + 0.1
    return y


def nrmse(pred: np.ndarray, target: np.ndarray) -> float:
    v = float(np.var(target))
    return float(np.sqrt(np.mean((pred - target) ** 2) / v)) if v > 0 else float("nan")


def task_scores(states: np.ndarray, u: np.ndarray, washout: int, *, max_delay: int = 50,
                nl_delay: int = 20, ridge: float = 1e-4) -> dict:
    """Capacità lineare, quadratica, incrociata e NARMA-10 da stati già registrati (ingresso uniforme)."""
    t0 = max(washout, max_delay + 1)
    lin = np.stack([delayed(u, k) for k in range(max_delay + 1)], axis=1)
    quad = np.stack([delayed(1.5 * u * u - 0.5, k) for k in range(nl_delay + 1)], axis=1)
    cross = np.stack([delayed(u * delayed(u, 1), k) for k in range(nl_delay + 1)], axis=1)
    y = narma10((u + 1.0) / 4.0)
    if not np.all(np.isfinite(y)):
        raise ValueError("NARMA-10 divergente con questo ingresso")
    Y = np.concatenate([lin, quad, cross, y[:, None]], axis=1)
    r2, pred, Yte = ridge_r2(states, Y, t0, ridge=ridge)
    a, b = max_delay + 1, max_delay + 1 + nl_delay + 1
    r2_lin, r2_quad, r2_cross = r2[:a], r2[a:b], r2[b:b + nl_delay + 1]
    return {
        "mc": float(r2_lin[1:].sum()), "r2": r2_lin.tolist(),
        "qc": float(r2_quad.sum()), "r2_quad": r2_quad.tolist(),
        "xc": float(r2_cross.sum()), "r2_cross": r2_cross.tolist(),
        "narma_nrmse": nrmse(pred[:, -1], Yte[:, -1]),
    }


def xor_scores(states: np.ndarray, u: np.ndarray, washout: int, *, max_delay: int = 10,
               ridge: float = 1e-4) -> dict:
    """XOR ritardato da stati registrati con ingresso binario u ∈ {−1, +1}."""
    bits = (u > 0).astype(float)
    Y = np.stack([delayed(np.logical_xor(bits, delayed(bits, 1)).astype(float), k)
                  for k in range(max_delay + 1)], axis=1)
    r2, pred, Yte = ridge_r2(states, Y, max(washout, max_delay + 2), ridge=ridge)
    acc = ((pred > 0.5) == (Yte > 0.5)).mean(axis=0)
    return {"xor_cap": float(r2.sum()), "xor_r2": r2.tolist(), "xor_acc": acc.tolist()}


def nonlinear_tasks(config: Config, *, steps: int = 6000, washout: int = 500, amplitude: float = 1.0,
                    input_fraction: float = 0.2, input_seed: int = 0, n_readout: int = 1000,
                    readout_seed: int = 1, warmup: int = 0, max_delay: int = 50, nl_delay: int = 20,
                    xor_delay: int = 10, binary: bool = True, ridge: float = 1e-4) -> dict:
    """Due simulazioni della stessa rete: ingresso uniforme (MC, QC, XC, NARMA-10) e, con
    ``binary``, ingresso ±1 (XOR ritardato). Stessi pesi d'ingresso e neuroni letti."""
    kw = dict(amplitude=amplitude, input_fraction=input_fraction, input_seed=input_seed,
              n_readout=n_readout, readout_seed=readout_seed, warmup=warmup)
    rng = np.random.default_rng(input_seed + 1000)
    u = rng.uniform(-1.0, 1.0, steps)
    states, sim = drive(config, u, **kw)
    out = task_scores(states, u, washout, max_delay=max_delay, nl_delay=nl_delay, ridge=ridge)
    out.update(mean_activity=float(states[washout:].mean()),
               frozen_fraction=float((states[washout:].std(axis=0) < 1e-6).mean()),
               alive=float(sim.state.alive.mean()), n_readout=int(states.shape[1]))
    if binary:
        ub = np.where(np.random.default_rng(input_seed + 2000).random(steps) < 0.5, -1.0, 1.0)
        states_b, _ = drive(config, ub, **kw)
        out.update(xor_scores(states_b, ub, washout, max_delay=xor_delay, ridge=ridge))
    return out
