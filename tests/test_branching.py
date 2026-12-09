"""Stimatore MR del rapporto di ramificazione: calibrazione su processi con m noto."""
import numpy as np
import pytest

from autcell.analysis.branching import branching_process, mr_estimate, regression_slopes


@pytest.mark.parametrize("m", [0.9, 0.98, 0.995])
@pytest.mark.parametrize("seed", [1, 2, 3])
def test_mr_recovers_m_with_subsampling(m, seed):
    a = branching_process(m, h=2000 * (1 - m), T=40_000, seed=seed, q=0.05)
    est = mr_estimate(a, kmax=200 if m > 0.95 else 40)
    assert abs(est["m"] - m) < 0.02
    assert 0 < est["b"] < 1                 # il sotto-campionamento abbassa b, non m


def test_mr_low_m_fully_observed():
    a = branching_process(0.5, h=1000, T=40_000, seed=1)
    assert abs(mr_estimate(a, kmax=20)["m"] - 0.5) < 0.02


def test_conventional_estimator_is_biased_mr_is_not():
    m = 0.98
    a = branching_process(m, h=2000 * (1 - m), T=40_000, seed=2, q=0.02)
    r1 = regression_slopes(a, 1)[0]          # stima "convenzionale" (k = 1)
    est = mr_estimate(a, kmax=200)
    assert r1 < m - 0.1
    assert abs(est["m"] - m) < 0.01


def test_white_noise_and_constant():
    rng = np.random.default_rng(0)
    assert mr_estimate(rng.normal(size=20_000), kmax=20)["m"] < 0.1
    assert np.isnan(mr_estimate(np.ones(1000))["m"])


def test_ar1_tau():
    rng = np.random.default_rng(3)
    x = np.zeros(60_000)
    for t in range(1, len(x)):
        x[t] = 0.99 * x[t - 1] + rng.normal()
    est = mr_estimate(x, kmax=300)
    assert abs(est["m"] - 0.99) < 0.005
    assert 70 < est["tau"] < 140
