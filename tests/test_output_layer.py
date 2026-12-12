"""Strato d'uscita plastico a tre fattori (autcell/output_layer.py, model.md §4.8)."""
import numpy as np
import pytest

from autcell.output_layer import RewardOutput


def test_parametri_non_validi():
    with pytest.raises(ValueError):
        RewardOutput(0, 2)
    with pytest.raises(ValueError):
        RewardOutput(10, 2, sigma=0.0)


def test_senza_premio_i_pesi_non_cambiano():
    o = RewardOutput(20, 2, seed=1)
    rng = np.random.default_rng(0)
    for _ in range(50):
        o.step(rng.random(20))
    o.reward(0.0)
    assert not o.W.any()


def test_formula_esatta_di_un_passo():
    o = RewardOutput(3, 2, rate=0.1, sigma=0.5, tau_e=4.0, tau_x=2.0, seed=3)
    y0, y1 = np.array([1.0, 0.0, 0.5]), np.array([0.0, 1.0, 0.5])
    xi_rng = np.random.default_rng(3)
    o.step(y0); xi0 = xi_rng.normal(0, 0.5, 2)          # x = 0 al primo passo (ȳ = y0)
    a = o.step(y1); xi1 = xi_rng.normal(0, 0.5, 2)
    x1 = y1 - y0                                        # ȳ dopo il primo passo è ancora y0
    np.testing.assert_allclose(a, xi1)                  # W e b ancora nulli
    e = 0.75 * np.outer(xi0, np.zeros(3)) + np.outer(xi1, x1)
    np.testing.assert_allclose(o.e, e / 0.25)                # traccia già divisa per σ²
    s = 0.0 + (x1 @ x1 - 0.0) / 2.0
    o.reward(2.0)
    np.testing.assert_allclose(o.W, 0.1 * 2.0 / 0.25 * e / s)


def test_scala_e_decay():
    o = RewardOutput(3, 2, rate=0.1, sigma=0.5, decay=0.1, seed=3)
    xi_rng = np.random.default_rng(3)
    o.step(np.zeros(3)); xi_rng.normal(0, 0.5, 2)
    y = np.array([1.0, 0.0, 0.0])
    a = o.step(y, scala=4.0); xi = xi_rng.normal(0, 2.0, 2)
    np.testing.assert_allclose(a, xi)                         # σ_c = σ · scala
    x = y - np.zeros(3)
    np.testing.assert_allclose(o.e, np.outer(xi / 4.0, x))    # ξ / σ_c², σ_c² = 4
    o.W[:] = 1.0
    o.reward(0.0)
    np.testing.assert_allclose(o.W, 0.9)                      # decay anche senza premio
    o.reward(0.0, gate=0.0)
    np.testing.assert_allclose(o.W, 0.9)                      # gate 0: niente decadimento
    o.reward(0.0, gate=0.5)
    np.testing.assert_allclose(o.W, 0.9 * 0.95)
    with pytest.raises(ValueError):
        RewardOutput(3, 2, decay=1.0)


def test_hold_tiene_lo_stesso_rumore():
    o = RewardOutput(4, 3, sigma=1.0, hold=3, seed=0)
    a = [o.step(np.zeros(4)) for _ in range(4)]
    np.testing.assert_allclose(a[0], a[1]); np.testing.assert_allclose(a[0], a[2])
    assert not np.allclose(a[0], a[3])
    o.reset_trace()
    assert not np.allclose(o.step(np.zeros(4)), a[3])        # dopo il reset, ξ nuovo


def test_normalizza_divide_per_la_deviazione_standard_mobile():
    o = RewardOutput(3, 2, sigma=0.5, tau_x=2.0, normalizza=True, seed=3)
    r = RewardOutput(3, 2, sigma=0.5, tau_x=2.0, seed=3)
    y0, y1 = np.array([1.0, 0.0, 0.5]), np.array([0.0, 1.0, 0.5])
    o.step(y0); r.step(y0)
    a, b = o.step(y1), r.step(y1)
    np.testing.assert_allclose(a, b)                    # W nullo: solo ξ, lo stesso
    x1 = y1 - y0
    v = 0.0 + (x1 * x1 - 0.0) / 2.0                     # al primo passo x = 0, quindi v = 0
    np.testing.assert_allclose(o.e, r.e / np.sqrt(v + 1e-4))
    np.testing.assert_allclose(o.v, v)


def _associazione(rate, prove=600):
    """Due ingressi (A, B) con una piccola differenza su molte componenti; giusto: A→0, B→1."""
    rng = np.random.default_rng(0)
    n = 400
    base = rng.random(n) * 0.3
    diff = rng.normal(0, 0.01, n)                       # differenza piccola, come nel cubo (prova 40)
    pat = {"A": base + diff, "B": base - diff}
    o = RewardOutput(n, 2, rate=rate, sigma=0.5, tau_e=5.0, tau_x=200.0, seed=1)
    Rbar = {"A": 0.0, "B": 0.0}
    ok = []
    for _ in range(prove):
        s = "AB"[rng.integers(2)]
        acc = np.zeros(2)
        o.reset_trace()
        for _ in range(5):
            acc += o.step(pat[s] + rng.normal(0, 0.002, n))
        R = 1.0 if (int(acc[1] > acc[0]) == (s == "B")) else -1.0
        o.reward(R - Rbar[s]); Rbar[s] += (R - Rbar[s]) / 20
        ok.append(R > 0)
    return np.array(ok)


def test_impara_una_associazione_da_un_premio():
    assert _associazione(0.05)[-200:].mean() > 0.95
    assert 0.35 < _associazione(0.0)[-200:].mean() < 0.65        # senza η resta al caso


def test_due_scale():
    o = RewardOutput(3, 2, rate=0.1, sigma=0.5, decay=0.1, rate_lento=0.05, seed=3)
    o.step(np.zeros(3)); o.step(np.array([1.0, 0.0, 0.0]))
    e, s = o.e.copy(), o.s
    o.reward(1.0, gate=0.0)
    np.testing.assert_allclose(o.W, 0.1 * e / s)
    np.testing.assert_allclose(o.W_lento, 0.05 * e / s)        # la lenta impara con η_lento
    W, L = o.W.copy(), o.W_lento.copy()
    o.reward(0.0, gate=1.0)                                       # decade solo la rapida
    np.testing.assert_allclose(o.W, 0.9 * W); np.testing.assert_allclose(o.W_lento, L)
    o.reward(0.0, gate=0.0, gate_lento=1.0)
    np.testing.assert_allclose(o.W_lento, 0.9 * L)
    W, L = o.W.copy(), o.W_lento.copy()
    o.reward(0.0, gate=0.0, consolida=0.5)                        # sposta, la somma non cambia
    np.testing.assert_allclose(o.W + o.W_lento, W + L)
    np.testing.assert_allclose(o.W, 0.5 * W)
    y = np.array([0.0, 1.0, 0.0]); x = y - o.xbar
    np.testing.assert_allclose(o.step(y, explore=False), (o.W + o.W_lento) @ x)   # l'uscita usa la somma
    with pytest.raises(ValueError):
        o.reward(0.0, consolida=2.0)


def test_espansione_soglia_omeostatica_e_xor():
    """La frazione di unità accese va a `frazione`; con due ingressi binari indipendenti l'uscita
    dell'espansione contiene lo XOR in una direzione lineare (d' alto), l'ingresso no."""
    import numpy as np
    from autcell.output_layer import Espansione
    rng = np.random.default_rng(0)
    n = 200
    a, b = rng.normal(size=n), rng.normal(size=n)
    E = Espansione(n, 2000, fan_in=8, frazione=0.1, tau=200, seed=1)
    H, Y, lab = [], [], []
    for t in range(6000):
        s1, s2 = rng.integers(2), rng.integers(2)
        y = 0.5 + 0.2 * (s1 - 0.5) * a + 0.2 * (s2 - 0.5) * b + 0.02 * rng.normal(size=n)
        h = E.step(y)
        if t >= 3000:
            H.append(h); Y.append(y); lab.append(s1 == s2)
    H, Y, lab = np.array(H), np.array(Y), np.array(lab)
    assert abs((H > 0).mean() - 0.1) < 0.02

    def dp(X):
        X = X - X.mean(0); d = X[:1500][lab[:1500]].mean(0) - X[:1500][~lab[:1500]].mean(0)
        p = X[1500:] @ d; l = lab[1500:]
        return (p[l].mean() - p[~l].mean()) / np.sqrt(0.5 * (p[l].var() + p[~l].var()))
    assert dp(H) > 3 and abs(dp(Y)) < 1
