"""Rapporto di ramificazione m con lo stimatore a regressione multipla (MR) di Wilting e
Priesemann (2018, Nature Communications 9:2325).

Per un processo di ramificazione con ingresso esterno, ``A(t+1) = m·A(t) + h + rumore``, la
pendenza della regressione di A(t+k) su A(t) vale ``r_k = b·m^k``. La regressione semplice
(k = 1) sottostima m quando si osserva solo una parte dei neuroni (b < 1); adattando
``b·m^k`` su più ritardi il fattore b assorbe il sotto-campionamento e m resta corretto.

- m ≈ 1: regime critico (le perturbazioni non si spengono);
- m ≈ 0,98–0,995: **riverberante**, quello della corteccia a riposo (τ di decine o centinaia
  di cicli);
- m ≪ 1: irregolare, le perturbazioni si spengono in pochi cicli.

Il nostro neurone è a tasso, non a impulsi: applicato all'attività media della rete, m misura
quanto lentamente si spegne una perturbazione collettiva (τ = −1 / ln m cicli). La
calibrazione su processi sintetici con m noto è nei test.
"""

from __future__ import annotations

import numpy as np


def regression_slopes(a, kmax: int) -> np.ndarray:
    """r_k, k = 1..kmax: pendenza della regressione lineare di a(t+k) su a(t)."""
    a = np.asarray(a, np.float64)
    out = np.empty(kmax)
    for k in range(1, kmax + 1):
        x, y = a[:-k], a[k:]
        x = x - x.mean()
        v = (x * x).sum()
        out[k - 1] = (x * (y - y.mean())).sum() / v if v > 0 else np.nan
    return out


def _fit(r, ks, m):
    mk = m ** ks
    d = (mk * mk).sum()
    b = (r * mk).sum() / d if d > 0 else 0.0
    return b, ((r - b * mk) ** 2).sum()


def mr_estimate(a, kmax: int | None = None, discard: int = 0) -> dict:
    """Stima di m sulla serie ``a`` (attività per ciclo), scartati i primi ``discard`` cicli.

    ``kmax``: ritardo massimo (default: len/20, fra 10 e 500). Restituisce ``m``, ``tau``
    (cicli; inf se m ≥ 1), ``b`` (fattore di sotto-campionamento) e ``r`` (le pendenze).
    Con una serie costante restituisce m = nan; senza correlazioni fra cicli (rumore bianco) m = 0.
    """
    a = np.asarray(a, np.float64)[discard:]
    if kmax is None:
        kmax = int(min(500, max(10, len(a) // 20)))
    if len(a) <= kmax + 2 or a.std() == 0:
        return dict(m=float("nan"), tau=float("nan"), b=float("nan"), r=np.full(kmax, np.nan))
    r = regression_slopes(a, kmax)
    ks = np.arange(1, kmax + 1, dtype=np.float64)
    ok = np.isfinite(r)
    r, ks = r[ok], ks[ok]
    # griglia fitta vicino a 1, dove cade il regime interessante, poi sezione aurea
    grid = np.unique(np.concatenate([np.linspace(0.0, 0.9, 91), 1.0 - np.logspace(-5, -1, 400),
                                     1.0 + np.logspace(-5, -1.3, 100)]))
    err = np.array([_fit(r, ks, m)[1] for m in grid])
    i = int(np.argmin(err))
    if err[i] > 0.5 * (r * r).sum():
        # nessuna correlazione che b·m^k spieghi (rumore bianco): le perturbazioni si spengono subito
        return dict(m=0.0, tau=0.0, b=0.0, r=regression_slopes(a, kmax))
    lo, hi = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
    g = (np.sqrt(5) - 1) / 2
    for _ in range(60):
        c, d = hi - g * (hi - lo), lo + g * (hi - lo)
        if _fit(r, ks, c)[1] < _fit(r, ks, d)[1]:
            hi = d
        else:
            lo = c
    m = 0.5 * (lo + hi)
    b, _ = _fit(r, ks, m)
    tau = -1.0 / np.log(m) if 0 < m < 1 else float("inf")
    return dict(m=float(m), tau=float(tau), b=float(b), r=regression_slopes(a, kmax))


def branching_process(m: float, h: float, T: int, seed: int = 0, q: float = 1.0) -> np.ndarray:
    """Processo di ramificazione sintetico, per la calibrazione: A(t+1) ~ Poisson(m·A(t) + h),
    osservato con sotto-campionamento binomiale di frazione ``q``."""
    rng = np.random.default_rng(seed)
    A = np.empty(T, np.int64)
    x = int(round(h / max(1 - m, 1e-3)))
    for t in range(T):
        x = rng.poisson(m * x + h)
        A[t] = x
    return rng.binomial(A, q) if q < 1 else A
