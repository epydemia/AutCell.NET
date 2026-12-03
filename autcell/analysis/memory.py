"""Memory capacity: quanta informazione sugli ingressi passati la rete conserva.

Misura standard del reservoir computing (Jaeger 2001). Si inietta in una parte dei
neuroni un segnale casuale u(t), indipendente da ciclo a ciclo, e si allena un readout
lineare (regressione ridge) a ricostruire u(t − k) dall'attività della rete al ciclo t,
per ogni ritardo k. Il quadrato della correlazione su dati di test, r²(k), dice quanto
bene la rete "ricorda" l'ingresso di k cicli fa; la memory capacity è

    MC = Σ_{k = 1}^{K} r²(k)

ed è al più il numero di neuroni letti. Una rete congelata o satura ha MC ≈ 0; una rete
fortemente caotica dimentica in fretta (r² crolla dopo pochi k). La teoria del "bordo
del caos" predice un massimo per dinamiche debolmente caotiche.
"""

from __future__ import annotations

import numpy as np

from ..config import Config


def input_weights(shape, fraction: float, seed: int) -> np.ndarray:
    """Pesi d'ingresso: una frazione ``fraction`` di neuroni, a caso, con segno ±1 casuale."""
    rng = np.random.default_rng(seed)
    sel = rng.random(shape) < fraction
    sign = np.where(rng.random(shape) < 0.5, -1.0, 1.0)
    return (sel * sign).astype(np.float32)


def ridge_r2(states: np.ndarray, Y: np.ndarray, t0: int, train_frac: float = 0.7,
             ridge: float = 1e-4) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Readout lineare ridge da ``states`` (T × n) ai bersagli ``Y`` (T × m), dal ciclo ``t0``.

    Allenamento sulla prima parte (``train_frac``), test sulla restante. Le colonne di
    ``states`` vengono centrate e normalizzate sul training; i neuroni costanti sono
    scartati. Restituisce (r² per colonna sul test, predizioni sul test, bersagli sul test).
    """
    T = len(Y)
    idx = np.arange(t0, T)
    n_train = int(len(idx) * train_frac)
    tr, te = idx[:n_train], idx[n_train:]
    Y = np.asarray(Y, np.float64)
    if Y.ndim == 1:
        Y = Y[:, None]
    X = states.astype(np.float64)
    mu, sd = X[tr].mean(axis=0), X[tr].std(axis=0)
    keep = sd > 1e-9  # neuroni costanti: nessuna informazione
    X = (X[:, keep] - mu[keep]) / sd[keep]
    Ytr, Yte = Y[tr], Y[te]
    ym = Ytr.mean(axis=0)
    n = X.shape[1]
    if n == 0:
        pred = np.broadcast_to(ym, Yte.shape).copy()
    else:
        Xtr = X[tr]
        A = Xtr.T @ Xtr + ridge * len(tr) * np.eye(n)
        beta = np.linalg.solve(A, Xtr.T @ (Ytr - ym))
        pred = X[te] @ beta + ym
    r2 = np.empty(Y.shape[1])
    for k in range(Y.shape[1]):
        a, b = pred[:, k], Yte[:, k]
        r2[k] = 0.0 if a.std() < 1e-12 or b.std() < 1e-12 else np.corrcoef(a, b)[0, 1] ** 2
    return r2, pred, Yte


def delayed(x: np.ndarray, k: int) -> np.ndarray:
    """x(t − k), con zeri per t < k."""
    out = np.zeros_like(x)
    out[k:] = x[:len(x) - k]
    return out


def ridge_capacity(states: np.ndarray, u: np.ndarray, max_delay: int, washout: int,
                   train_frac: float = 0.7, ridge: float = 1e-4) -> np.ndarray:
    """r²(k), k = 0..max_delay, di un readout lineare ridge da ``states`` (T × n) a u(t − k).

    Allenamento sulla prima parte dopo il washout, r² (correlazione al quadrato) sulla
    parte restante. Le colonne di ``states`` vengono centrate e normalizzate sul training.
    """
    Y = np.stack([delayed(u, k) for k in range(max_delay + 1)], axis=1)
    return ridge_r2(states, Y, max(washout, max_delay), train_frac, ridge)[0]


def drive(config: Config, u: np.ndarray, *, amplitude: float = 1.0, input_fraction: float = 0.2,
          input_seed: int = 0, n_readout: int = 1000, readout_seed: int = 1, warmup: int = 0,
          sim=None) -> tuple[np.ndarray, object]:
    """Simula la rete con la corrente esterna ``amplitude · u(t) · w_in`` e registra gli stati.

    ``w_in`` = :func:`input_weights` (``input_fraction`` dei neuroni, segno ±1). Gli stati
    sono le attività di ``n_readout`` neuroni scelti a caso. Con ``sim`` si continua una
    simulazione esistente (``warmup`` cicli in più senza ingresso, poi l'ingresso).
    Restituisce (stati T × n_readout, simulazione).
    """
    from ..simulation import Simulation  # import locale per evitare cicli

    if sim is None:
        sim = Simulation(config)
    for _ in range(warmup):
        sim.step()
    shape = sim.topo.shape
    win = input_weights(shape, input_fraction, input_seed)
    n_total = int(np.prod(shape))
    pick = np.random.default_rng(readout_seed).permutation(n_total)[:min(n_readout, n_total)]
    states = np.empty((len(u), len(pick)), np.float32)
    for t in range(len(u)):
        sim.ext = (amplitude * u[t]) * win
        sim.step()
        states[t] = sim.state.last_activity.reshape(-1)[pick]
    sim.ext = None
    return states, sim


def memory_capacity(config: Config, *, steps: int = 6000, washout: int = 1500, amplitude: float = 1.0,
                    input_fraction: float = 0.2, input_seed: int = 0, max_delay: int = 50,
                    n_readout: int = 1000, readout_seed: int = 1, ridge: float = 1e-4,
                    warmup: int = 0) -> dict:
    """Simula la rete con un ingresso casuale e ne misura la memory capacity.

    - ``amplitude``: ampiezza della corrente esterna (si somma a net, stessa scala);
      u(t) è uniforme in [−1, 1];
    - ``input_fraction``: frazione dei neuroni che ricevono l'ingresso (segno ±1 casuale);
    - ``n_readout``: neuroni letti dal readout (un campione casuale, per contenere il costo
      della regressione); tutti se la rete è più piccola;
    - ``warmup``: cicli senza ingresso prima di iniziare (per partire da una dinamica
      già assestata), poi ``steps`` cicli con l'ingresso, di cui ``washout`` scartati.

    Restituisce MC (ritardi 1..max_delay), la curva r²(k) e alcune statistiche.
    """
    rng = np.random.default_rng(input_seed + 1000)
    u = rng.uniform(-1.0, 1.0, steps)
    states, sim = drive(config, u, amplitude=amplitude, input_fraction=input_fraction,
                        input_seed=input_seed, n_readout=n_readout, readout_seed=readout_seed,
                        warmup=warmup)
    r2 = ridge_capacity(states, u, max_delay, washout, ridge=ridge)
    act = states[washout:].mean()
    return {
        "mc": float(r2[1:].sum()),
        "r2": r2.tolist(),
        "r2_0": float(r2[0]),
        "mean_activity": float(act),
        "frozen_fraction": float((states[washout:].std(axis=0) < 1e-6).mean()),
        "alive": float(sim.state.alive.mean()),
        "n_readout": int(states.shape[1]),
    }
