"""Rumore di fondo intrinseco (docs/model.md §3.6) con un generatore a contatore.

Il numero casuale del neurone ``i`` al ciclo ``t`` è un hash intero di (seme, t, i): non c'è
uno stato del generatore, quindi la ripresa da checkpoint è esatta, e lo stesso codice gira
con NumPy e con JAX (``xp`` è il modulo degli array) dando gli stessi interi. L'hash è
``lowbias32`` di Chris Wellons (tre moltiplicazioni e tre xor-shift su 32 bit), applicato in
cascata a seme, ciclo e indice.

- ``gauss``: ξ gaussiano standard con Box–Muller su due uniformi a 24 bit (indici 2i e 2i+1);
  i float32 di log e cos possono differire nell'ultima cifra fra backend.
- ``poisson``: impulso di ampiezza σ_n con probabilità ``noise_rate`` (uniforme dell'indice
  2i); identico bit per bit fra backend.
"""

from __future__ import annotations

import numpy as np

_SALT = 0x9E3779B9      # parte frazionaria del rapporto aureo, per separare seme e ciclo


def _mix(xp, x):
    """lowbias32: hash a 32 bit senza segno (operazioni modulo 2³²)."""
    u = lambda v: xp.asarray(v, dtype=xp.uint32)
    x = x ^ (x >> u(16))
    x = x * u(0x7FEB352D)
    x = x ^ (x >> u(15))
    x = x * u(0x846CA68B)
    return x ^ (x >> u(16))


def hash_u32(xp, seed, t, idx):
    """Hash di (seme, ciclo, indice). ``seed`` e ``t`` scalari o array che si allineano con ``idx``."""
    u32 = xp.uint32
    s = _mix(xp, xp.asarray(seed).astype(u32) ^ xp.asarray(_SALT, dtype=u32))
    s = _mix(xp, s ^ xp.asarray(t).astype(u32))
    return _mix(xp, s ^ _mix(xp, xp.asarray(idx).astype(u32)))


def _unit(xp, h):
    """Uniforme in [0, 1) a 24 bit, esatta in float32."""
    return (h >> xp.asarray(8, dtype=xp.uint32)).astype(xp.float32) * xp.float32(2.0 ** -24)


def sample(xp, seed, t, n: int, kind: str, sigma, rate=0.0):
    """Rumore dei neuroni 0..n−1 al ciclo ``t``: array float32 (..., n).

    ``seed``, ``sigma`` e ``rate`` possono essere array (B, 1) per un batch di reti.
    """
    i2 = xp.arange(n, dtype=xp.uint32) * xp.asarray(2, dtype=xp.uint32)
    u1 = _unit(xp, hash_u32(xp, seed, t, i2))
    if kind == "poisson":
        return xp.where(u1 < xp.asarray(rate, dtype=xp.float32), xp.asarray(sigma, dtype=xp.float32),
                        xp.float32(0.0)).astype(xp.float32)
    u2 = _unit(xp, hash_u32(xp, seed, t, i2 + xp.asarray(1, dtype=xp.uint32)))
    r = xp.sqrt(xp.float32(-2.0) * xp.log(xp.float32(1.0) - u1))       # 1 − u1 in (0, 1]
    z = r * xp.cos(xp.float32(2.0 * np.pi) * u2)
    return (xp.asarray(sigma, dtype=xp.float32) * z).astype(xp.float32)


def for_config(cfg, t: int, shape) -> np.ndarray | None:
    """Rumore della griglia al ciclo ``t`` per una configurazione (NumPy), o None se spento."""
    nc = cfg.neuron
    if not nc.has_noise:
        return None
    n = int(np.prod(shape))
    return sample(np, cfg.init.seed, t, n, nc.noise, nc.noise_sigma, nc.noise_rate).reshape(shape)
