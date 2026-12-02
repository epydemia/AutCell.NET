import numpy as np
import pytest

from autcell.plasticity import apply_delta, hebb, kandel, retro
from autcell.topology import Topology


def random_fields(topo, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.random((topo.K, *topo.shape)).astype(np.float32)
    w = rng.uniform(-1, 1, (topo.K, *topo.shape)).astype(np.float32)
    y = rng.random(topo.shape).astype(np.float32)
    return p, w, y


def test_hebb_formula_and_equilibrium():
    w = np.array([0.5, -0.5, 0.0], np.float32)
    p = np.array([1.0, 1.0, 1.0], np.float32)
    y = np.float32(0.5)
    d = hebb.delta(p, y, w, rate=0.01, forget=0.5)
    np.testing.assert_allclose(d, [0.01 * (0.5 - 0.125), 0.01 * (-0.5 + 0.125), 0.0], rtol=1e-6)
    # equilibrio |w| = p·y/λ
    w_eq = np.array([2.0], np.float32)
    assert hebb.delta(np.array([1.0]), np.float32(0.5), w_eq, 0.01, 0.5)[0] == pytest.approx(0.0, abs=1e-7)


def test_kandel_matches_naive_loops():
    topo = Topology.build((3, 3, 4), 1)
    p, w, _ = random_fields(topo, 1)
    m = topo.kandel_matrix()
    d = kandel.delta(p, w, m, rate=0.7)
    K = topo.K
    for i in [(0, 0, 0), (1, 2, 3)]:
        for a in [0, 5, 25]:
            total = 0.0
            for b in range(K):
                if b == a:
                    continue
                dist2 = float(((topo.offsets[a] - topo.offsets[b]) ** 2).sum())
                total += abs(p[(b, *i)] * w[(b, *i)]) / dist2
            expected = 0.7 / K * np.sign(w[(a, *i)]) * abs(p[(a, *i)]) * total
            assert d[(a, *i)] == pytest.approx(expected, rel=1e-5)


def test_retro_diffusion_and_delta():
    topo = Topology.build((5, 5, 5), 1)
    conc = np.zeros(topo.shape, np.float32)
    conc[2, 2, 2] = 1.0
    c_hat = retro.diffuse(topo, conc)
    assert c_hat[2, 2, 2] == pytest.approx(1.0)
    assert c_hat[3, 2, 2] == pytest.approx(1.0)  # distanza 1
    assert c_hat[3, 3, 2] == pytest.approx(0.5)  # distanza √2
    assert c_hat[3, 3, 3] == pytest.approx(1 / 3)  # distanza √3
    assert c_hat[0, 0, 0] == 0.0
    new = retro.update_concentration(np.float32(1.0), np.float32(0.2), 1.2)
    assert new == pytest.approx(1.0)
    p, w, _ = random_fields(topo, 2)
    d = retro.delta(p, w, c_hat, rate=0.5)
    np.testing.assert_allclose(d, 0.5 / topo.K * np.sign(w) * c_hat * p, rtol=1e-6)


def test_apply_delta_clips_preserves_sign_and_skips_dead():
    w = np.array([[0.9, -0.9, 0.1, -0.1]], np.float32).reshape(4, 1, 1, 1)
    dw = np.array([0.5, -0.5, -0.5, 0.5], np.float32).reshape(4, 1, 1, 1)
    alive = np.ones((1, 1, 1), bool)
    out = apply_delta(w, dw, alive, 1.0, preserve_sign=True).ravel()
    np.testing.assert_allclose(out, [1.0, -1.0, 0.0, 0.0])
    out = apply_delta(w, dw, alive, 1.0, preserve_sign=False).ravel()
    np.testing.assert_allclose(out, [1.0, -1.0, -0.4, 0.4], rtol=1e-6)
    out = apply_delta(w, dw, ~alive, 1.0, preserve_sign=True)
    np.testing.assert_array_equal(out, w)
