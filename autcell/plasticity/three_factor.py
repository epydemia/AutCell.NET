"""Hebb a tre fattori con tracce di eleggibilità (docs/model.md §4.6).

Ogni sinapsi tiene una traccia ``e`` della coincidenza fra presinaptico e deviazione del
postsinaptico dalla sua media; i pesi cambiano solo quando arriva un neuromodulatore globale
``M(t)`` (premio meno la sua media), impostato da fuori come ``Simulation.modulator``
(Frémaux e Gerstner 2016; Miconi 2017, con f cubica):

    e[a, i] ← (1 − 1/τ_e) · e[a, i] + f(p[a, i] · (y(i) − ȳ(i)))
    ȳ(i)    ← ȳ(i) + (y(i) − ȳ(i)) / τ_y
    Δw[a, i] = η₃ · M(t) · e[a, i] · sgn(w[a, i])

Con ``trace = "noise"`` (perturbazione dei nodi, Williams 1992; Fiete e Seung 2006) la traccia usa
il rumore intrinseco del neurone postsinaptico invece della sua deviazione dalla media:

    e[a, i] ← (1 − 1/τ_e) · e[a, i] + p[a, i] · z(i)

dove z(i) = σ_n · ξ(i, t) è il termine di rumore sommato a net nello stesso ciclo (§3.6). È la
stima del gradiente del premio atteso rispetto a w (REINFORCE): conta solo la parte dell'attività
che il rumore ha cambiato, non quella che lo stimolo e la dinamica cambiano comunque.
"""

from __future__ import annotations

import numpy as np


def trace_step(e, ybar, p, y, tau_e: float, tau_y: float, fn: str, z=None):
    """Aggiorna (traccia, media del postsinaptico); float32. ``z``: rumore del ciclo (solo per "noise")."""
    if fn == "noise":
        x = (p * (np.float32(0.0) if z is None else z)).astype(np.float32)
    else:
        x = (p * (y - ybar)).astype(np.float32)
    if fn == "cubic":
        x = (x * x * x).astype(np.float32)
    e = (np.float32(1.0 - 1.0 / tau_e) * e + x).astype(np.float32)
    ybar = (ybar + (y - ybar) * np.float32(1.0 / tau_y)).astype(np.float32)
    return e, ybar


def delta(e, w, rate: float, modulator: float) -> np.ndarray:
    return (np.float32(rate * modulator) * e * np.sign(w)).astype(np.float32)
