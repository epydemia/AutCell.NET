"""Compiti non lineari: capacità quadratica e incrociata, NARMA-10, XOR ritardato."""
import numpy as np
import pytest

from autcell import Config
from autcell.analysis.memory import delayed
from autcell.analysis.tasks import (capacity_scores, narma10, nonlinear_tasks, nrmse, short_score_v2, task_scores,
                                    xor_scores)


def _u(n=4000, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, n)


def test_narma10_is_bounded_and_has_memory():
    y = narma10((_u(20000) + 1) / 4)
    assert np.all(np.isfinite(y)) and 0 < y.mean() < 1


def test_linear_states_have_no_quadratic_capacity():
    u = _u()
    lin = np.stack([delayed(u, k) for k in range(10)], axis=1)
    r = task_scores(lin, u, 100, max_delay=20, nl_delay=10)
    assert r["mc"] == pytest.approx(9.0, abs=0.1)
    assert r["qc"] < 0.1 and r["xc"] < 0.1


def test_quadratic_and_cross_states_are_detected():
    u = _u()
    feats = [delayed(f, k) for k in range(5) for f in (u, u * u, u * delayed(u, 1))]
    r = task_scores(np.stack(feats, axis=1), u, 100, max_delay=20, nl_delay=10)
    assert r["qc"] == pytest.approx(5.0, abs=0.1)
    assert r["xc"] == pytest.approx(5.0, abs=0.1)


def test_narma_nrmse_noise_vs_ideal_features():
    u = _u(6000)
    s = (u + 1) / 4
    noise = np.random.default_rng(3).random((6000, 50))
    assert task_scores(noise, u, 100, max_delay=10, nl_delay=5)["narma_nrmse"] > 0.95
    y = narma10(s)
    good = np.stack([delayed(y, 1), y * 0] + [delayed(s, k) for k in range(10)] +
                    [delayed(s, 9) * s], axis=1)
    assert task_scores(good, u, 100, max_delay=10, nl_delay=5)["narma_nrmse"] < 0.75
    assert nrmse(np.ones(3), np.ones(3)) != nrmse(np.ones(3), np.ones(3))  # varianza 0: NaN


def test_xor_needs_nonlinearity():
    ub = np.where(np.random.default_rng(4).random(4000) < 0.5, -1.0, 1.0)
    bits = np.stack([delayed(ub, k) for k in range(6)], axis=1)
    r_lin = xor_scores(bits, ub, 50, max_delay=3)
    # lo XOR non è separabile linearmente: r² ≈ 0. L'accuratezza con soglia arriva fino a
    # 0,75 anche così (una soglia lineare classifica bene 3 casi su 4): non è la misura giusta
    assert r_lin["xor_cap"] < 0.05 and max(r_lin["xor_acc"]) <= 0.8
    prods = np.stack([delayed(ub * delayed(ub, 1), k) for k in range(6)], axis=1)
    r_nl = xor_scores(prods, ub, 50, max_delay=3)
    assert min(r_nl["xor_acc"]) > 0.99 and r_nl["xor_cap"] > 3.9


def test_nonlinear_tasks_on_a_small_network():
    c = Config.from_dict({"grid": {"shape": [8, 8, 8]}, "init": {"excitatory_inhibitory": [0.35, 0.65]},
                          "neuron": {"gain": 6.0, "slope": 3.27, "refractory": 2.61}})
    r = nonlinear_tasks(c, steps=2000, washout=300, amplitude=2.0, max_delay=20, nl_delay=5, xor_delay=3)
    for k in ("mc", "qc", "xc", "narma_nrmse", "xor_cap"):
        assert np.isfinite(r[k])
    assert r["mc"] > 1.0 and len(r["xor_acc"]) == 4


def test_capacity_scores_long_delays_and_degree_two():
    u = _u(6000)
    feats = [delayed(u, k) for k in range(80)] + [delayed(u * u, k) for k in range(3)] + [u * delayed(u, 2)]
    r = capacity_scores(np.stack(feats, axis=1), u, 100, max_delay=120, nl_delay=5)
    assert r["mc50"] == pytest.approx(50.0, abs=0.2)
    assert r["mc300"] == pytest.approx(79.0, abs=0.5)        # ritardi 1–79 oltre il vecchio tetto di 50
    assert r["c2_p2"] == pytest.approx(3.0, abs=0.1)
    assert r["c2_cross"] == pytest.approx(1.0, abs=0.1)
    assert 0 <= short_score_v2(r) <= 1


def test_capacity_scores_noise_is_near_zero():
    u = _u(6000)
    noise = np.random.default_rng(5).standard_normal((6000, 50))
    r = capacity_scores(noise, u, 100, max_delay=100, nl_delay=5)
    assert r["mc300"] < 1.0 and r["c2"] < 0.5 and r["narma_nrmse"] > 0.95
