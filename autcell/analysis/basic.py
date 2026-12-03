"""Indicatori semplici per distinguere dinamica morta, stazionaria, periodica o irregolare."""

from __future__ import annotations

import numpy as np

from ..config import Config


def spectral_entropy(x: np.ndarray) -> float:
    """Entropia spettrale normalizzata in [0, 1]: ~0 per una sinusoide, ~1 per rumore bianco."""
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean()
    if len(x) < 8 or not np.any(x):
        return 0.0
    psd = np.abs(np.fft.rfft(x))[1:] ** 2
    total = psd.sum()
    if total <= 0:
        return 0.0
    q = psd / total
    q = q[q > 0]
    return float(-(q * np.log(q)).sum() / np.log(len(psd)))


def find_period(x: np.ndarray, max_period: int = 200, rtol: float = 1e-5) -> int | None:
    """Più piccolo periodo P <= max_period con x(t) ≈ x(t − P) sull'intera serie."""
    x = np.asarray(x, dtype=np.float64)
    scale = max(np.abs(x).max(), 1e-12)
    for p in range(1, min(max_period, len(x) // 3) + 1):
        if np.max(np.abs(x[p:] - x[:-p])) <= rtol * scale:
            return p
    return None


def classify(global_activity: np.ndarray, alive_last: int, transient: float = 0.5) -> str:
    """'morta', 'stazionaria', 'periodica (P)' o 'irregolare' sulla parte finale della serie."""
    x = np.asarray(global_activity, dtype=np.float64)
    tail = x[int(len(x) * transient):]
    if alive_last == 0 or len(tail) == 0 or tail.max() < 1e-6 * max(alive_last, 1):
        return "morta"
    if tail.std() <= 1e-6 * max(abs(tail.mean()), 1e-12):
        return "stazionaria"
    p = find_period(tail)
    if p is not None:
        return f"periodica (P={p})"
    return "irregolare"


def summarize(results: dict[str, np.ndarray], transient: float = 0.5) -> dict[str, float | str]:
    x = np.asarray(results["global_activity"], dtype=np.float64)
    alive = np.asarray(results["alive"])
    tail = x[int(len(x) * transient):]
    n0 = int(alive[0]) if len(alive) else 0
    return {
        "cicli": int(len(x)),
        "neuroni_vivi_finali": int(alive[-1]) if len(alive) else 0,
        "neuroni_morti": n0 - int(alive[-1]) if len(alive) else 0,
        "attivita_media": float(tail.mean()) if len(tail) else 0.0,
        "attivita_dev_std": float(tail.std()) if len(tail) else 0.0,
        "entropia_spettrale": spectral_entropy(tail),
        "dinamica": classify(x, int(alive[-1]) if len(alive) else 0, transient),
    }


def lyapunov_twin(config: Config, steps: int, eps: float = 1e-4, transient: int = 0) -> float:
    """Stima dell'esponente di Lyapunov massimo (per ciclo) con due copie della rete.

    La copia B parte da A perturbata di ``eps`` nelle attività; a ogni ciclo si misura
    la distanza nello spazio di stato (attività, soglie, pesi) e si riporta B a
    distanza ``eps`` da A (metodo di Benettin). > 0 indica sensibilità alle
    condizioni iniziali, cioè caos.
    """
    from ..simulation import Simulation  # import locale per evitare cicli

    a = Simulation(config)
    for _ in range(transient):
        a.step()
    b = Simulation(config, a.state.copy())
    rng = np.random.default_rng(12345)
    pert = rng.standard_normal(b.state.buf.shape).astype(np.float32)
    b.state.buf += (eps / np.linalg.norm(pert)) * pert

    # tutte le variabili continue dello stato; i contatori interi e i neuroni vivi di B
    # vengono riallineati ad A a ogni ciclo, altrimenti una differenza discreta resta
    # per sempre e la stima esplode (es. +12 per ciclo in modalità frequenza)
    keys = ("buf", "theta", "w", "conc") + (("v",) if config.neuron.membrane_alpha < 1 else ())
    log_sum = 0.0
    for _ in range(steps):
        a.step()
        b.step()
        diffs = [getattr(b.state, k).astype(np.float64) - getattr(a.state, k) for k in keys]
        d = np.sqrt(sum(float((x * x).sum()) for x in diffs))
        if d == 0.0:
            return float("-inf")
        log_sum += np.log(d / eps)
        for k, x in zip(keys, diffs):
            setattr(b.state, k, (getattr(a.state, k) + x * (eps / d)).astype(np.float32))
        b.state.active_count = a.state.active_count.copy()
        b.state.quiet_count = a.state.quiet_count.copy()
        b.state.alive = a.state.alive.copy()
    return log_sum / steps
