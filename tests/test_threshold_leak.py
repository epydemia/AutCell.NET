"""Soglia moltiplicativa: velocità η e perdita λ (esperimento 22)."""
import numpy as np
import pytest

from autcell import Simulation
from autcell.config import Config, ConfigError

BASE = {"grid": {"shape": [6, 6, 6], "levels": 1}, "init": {"seed": 4}, "neuron": {"gain": 6.0}}


def _cfg(backend="numpy", **neuron):
    d = {k: dict(v) for k, v in BASE.items()}
    d["neuron"].update(neuron); d["run"] = {"backend": backend}
    return Config.from_dict(d)


def _run(cfg, n=60):
    sim = Simulation(cfg); u = np.random.default_rng(0).uniform(-1, 1, n)
    m = np.zeros(sim.topo.shape, np.float32); m[0] = 1.0
    for t in range(n):
        sim.ext = 3.0 * u[t] * m; sim.step()
    return sim.state.theta.copy(), sim.state.last_activity.copy()


@pytest.mark.parametrize("backend", ["numpy", "numba", "mlx"])
def test_defaults_are_bit_identical(backend):
    pytest.importorskip(backend) if backend != "numpy" else None
    a = _run(_cfg(backend)); b = _run(_cfg(backend, threshold_rate=1.0, threshold_leak=0.0))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_rate_and_leak_change_dynamics():
    th0 = _run(_cfg())[0]
    assert not np.allclose(_run(_cfg(threshold_rate=0.5))[0], th0)
    assert not np.allclose(_run(_cfg(threshold_leak=0.05))[0], th0)


def test_strong_leak_pulls_theta_to_theta0():
    th = _run(_cfg(threshold_leak=0.9), 200)[0]
    assert np.allclose(np.log(th[th > 2e-3]), np.log(0.1), atol=0.5)


@pytest.mark.parametrize("kw", [dict(threshold_leak=0.01), dict(threshold_rate=0.5)])
def test_numba_matches_numpy(kw):
    pytest.importorskip("numba")
    a = _run(_cfg("numpy", **kw)); b = _run(_cfg("numba", **kw))
    assert np.allclose(a[0], b[0], rtol=1e-3, atol=1e-5) and np.allclose(a[1], b[1], atol=1e-4)


def test_validation():
    with pytest.raises(ConfigError):
        _cfg(threshold_rate=0.0)
    with pytest.raises(ConfigError):
        _cfg(threshold_leak=1.0)
    with pytest.raises(ConfigError):
        Config.from_dict({**BASE, "neuron": {"threshold_rule": "additive", "threshold_leak": 0.1}})


def test_mlx_matches_numpy_with_rate_and_leak():
    pytest.importorskip("mlx")
    for kw in ({"threshold_rate": 0.5}, {"threshold_leak": 0.05}):
        a, b = _run(_cfg("numpy", **kw)), _run(_cfg("mlx", **kw))
        # 60 cicli: gli arrotondamenti crescono fino a ~1e-4, come con Numba
        assert np.allclose(np.log(a[0]), np.log(b[0]), atol=1e-3) and np.allclose(a[1], b[1], atol=1e-3)
