"""Strato d'uscita plastico che impara da un premio (docs/model.md §4.8, passo M6b).

Un piccolo gruppo di unità d'uscita **fuori dal cubo** legge l'attività di tutti i neuroni e la
traduce in una risposta. I suoi pesi cambiano con la regola a tre fattori nella forma della
perturbazione dei nodi (Williams 1992; Fiete e Seung 2006; Legenstein e colleghi 2010; Hoerzer e
colleghi 2014), e il cubo resta com'è (con i suoi Hebb, soglia e ritardi).

A ogni ciclo, con y l'attività del cubo:

    x  = y − ȳ                         ingresso centrato (ȳ media mobile lenta per neurone, τ_x)
    a  = W · x + ξ                     ξ ~ N(0, σ²) per unità se l'esplorazione è accesa, sennò 0;
                                       lo stesso ξ resta per `hold` cicli (1: nuovo a ogni ciclo)
    e  ← (1 − 1/τ_e) · e + ξ ⊗ x        traccia di eleggibilità (stessa forma di W)

Quando arriva il neuromodulatore M (premio meno la sua media):

    W ← W + η · M · e / (σ² · s)        s = media mobile di |x|² nei cicli con esplorazione, così η
                                       non dipende da n e da σ

Non c'è un termine costante: l'ingresso è centrato, e un termine costante imparato con passi grandi
quanto quelli di W va alla deriva più in fretta di W e decide da solo (provato il 10 dicembre).
`hold` serve quando la decisione è la somma di più cicli: con ξ nuovo a ogni ciclo l'esplorazione
sulla decisione si riduce di √hold e, se la rete sbaglia sempre allo stesso modo, il premio meno la
sua media va a 0 e l'apprendimento si ferma.

Perché fuori dal cubo e perché così (prova 40): dentro il cubo la regola ha poca leva, Hebb con
l'oblio cancella quello che scrive, e i passi casuali portano i pesi allo zero assorbente. Qui i
pesi possono avere qualunque segno, nessun'altra legge li tocca, e la varianza della perturbazione
dei nodi cresce con il numero di unità perturbate (2–10), non con quello delle sinapsi.
"""

from __future__ import annotations

import numpy as np


class RewardOutput:
    """Unità d'uscita lineari con pesi plastici a tre fattori (perturbazione dei nodi)."""

    def __init__(self, n_in: int, n_out: int, *, rate: float = 0.05, sigma: float = 0.5,
                 tau_e: float = 10.0, tau_x: float = 1000.0, hold: int = 1, seed: int = 0):
        if n_in <= 0 or n_out <= 0:
            raise ValueError("n_in e n_out devono essere positivi")
        if sigma <= 0 or tau_e < 1 or tau_x < 1 or hold < 1:
            raise ValueError("sigma > 0, tau_e ≥ 1, tau_x ≥ 1, hold ≥ 1")
        self.hold = int(hold)
        self._k = 0                        # cicli con esplorazione dall'ultimo reset_trace
        self._xi = np.zeros(n_out)
        self.n_in, self.n_out = n_in, n_out
        self.rate, self.sigma, self.tau_e, self.tau_x = float(rate), float(sigma), float(tau_e), float(tau_x)
        self.W = np.zeros((n_out, n_in))
        self.e = np.zeros((n_out, n_in))
        self.xbar: np.ndarray | None = None
        self.s = None                      # media mobile di |x|²
        self.rng = np.random.default_rng(seed)
        self.a = np.zeros(n_out)

    def step(self, y: np.ndarray, explore: bool = True) -> np.ndarray:
        """Legge l'attività del cubo (qualunque forma, n_in valori) e restituisce le uscite a."""
        y = np.asarray(y, dtype=float).reshape(-1)
        if self.xbar is None:
            self.xbar = y.copy()
        x = y - self.xbar
        self.xbar += (y - self.xbar) / self.tau_x
        if explore:                        # |x|² solo nei cicli che scrivono nella traccia
            q = float(x @ x)
            self.s = q if self.s is None else self.s + (q - self.s) / self.tau_x
        if explore:
            if self._k % self.hold == 0:
                self._xi = self.rng.normal(0.0, self.sigma, self.n_out)
            self._k += 1
            xi = self._xi
        else:
            xi = np.zeros(self.n_out)
        self.a = self.W @ x + xi
        self.e *= 1.0 - 1.0 / self.tau_e
        self.e += np.outer(xi, x)
        return self.a

    def reward(self, M: float) -> None:
        """Applica il neuromodulatore M ai pesi (una volta per premio)."""
        if M == 0.0:
            return
        self.W += self.rate * M * self.e / (self.sigma ** 2 * max(self.s or 0.0, 1e-12))

    def reset_trace(self) -> None:
        self.e[:] = 0.0
        self._k = 0
