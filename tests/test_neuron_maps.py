"""Guadagno e η della soglia per neurone (Simulation.gain_map, Simulation.th_rate_map)."""
import numpy as np
import pytest

from autcell import Config, Simulation
from autcell.config import NeuronConfig
from autcell.dynamics import activation, update_threshold


def _cfg(backend, **neuron):
    return Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 5}, "run": {"backend": backend},
                             "neuron": dict({"gain": 4.0, "threshold_rate": 0.5, "membrane_alpha": 0.9,
                                             "membrane_alpha_min": 0.1}, **neuron)})


def test_activation_per_neuron_gain():
    cfg = NeuronConfig(gain=1.0, slope=1.0)
    w = np.ones((1, 2, 1, 1), np.float32); u = np.ones((1, 2, 1, 1), np.float32)
    th = np.zeros((2, 1, 1), np.float32)
    net, _ = activation(w, u, th, cfg, gain=np.array([3.0, 0.5], np.float32).reshape(2, 1, 1))
    np.testing.assert_allclose(net.ravel(), [3.0, 0.5])


def test_threshold_per_neuron_rate():
    cfg = NeuronConfig(threshold_rate=1.0)
    th = np.ones((2, 1, 1), np.float32); y = np.ones((2, 1, 1), np.float32)
    rate = np.array([1.0, 0.25], np.float32).reshape(2, 1, 1)
    new = update_threshold(th, y, cfg, 1.0, rate)
    full = update_threshold(th, y, cfg, 1.0)[0, 0, 0]
    np.testing.assert_allclose(new.ravel(), [full, 1.0 + 0.25 * (full - 1.0)], rtol=1e-6)


@pytest.mark.parametrize("backend", ["numpy", "numba", "mlx"])
def test_uniform_maps_equal_scalars(backend):
    """Mappe costanti uguali ai valori della configurazione: stessa traiettoria, bit per bit
    (MLX: a meno dell'arrotondamento in float32, perché con le mappe usa la formula generale)."""
    if backend != "numpy":
        pytest.importorskip(backend)
    a, b = Simulation(_cfg(backend)), Simulation(_cfg(backend))
    b.gain_map = np.full(b.topo.shape, 4.0, np.float32)
    b.th_rate_map = np.full(b.topo.shape, 0.5, np.float32)
    for _ in range(15):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        if backend == "mlx":
            np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=1e-6, rtol=1e-6, err_msg=k)
        else:
            np.testing.assert_array_equal(getattr(a.state, k), getattr(b.state, k), err_msg=k)


def test_maps_change_the_dynamics():
    a, b = Simulation(_cfg("numpy")), Simulation(_cfg("numpy"))
    b.gain_map = np.full(b.topo.shape, 4.0, np.float32); b.gain_map[:3] = 8.0
    for _ in range(5):
        a.step(); b.step()
    assert not np.array_equal(a.state.v[:3], b.state.v[:3])


@pytest.mark.parametrize("backend", ["numba", "mlx"])
def test_backend_matches_numpy_with_maps(backend):
    pytest.importorskip(backend)
    rng = np.random.default_rng(0)
    a = Simulation(_cfg("numpy"))
    for _ in range(4):
        a.step()
    b = Simulation(_cfg(backend), a.state.copy())
    g = rng.uniform(2, 8, a.topo.shape).astype(np.float32); r = rng.uniform(0.3, 1, a.topo.shape).astype(np.float32)
    for s in (a, b):
        s.gain_map, s.th_rate_map = g, r
    for _ in range(3):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_mlx_maps_and_alpha_changed_between_steps():
    """Mappe cambiate sul posto e α sostituito fra un ciclo e l'altro arrivano al ciclo dopo."""
    pytest.importorskip("mlx")
    rng = np.random.default_rng(2)
    a = Simulation(_cfg("numpy")); b = Simulation(_cfg("mlx"), a.state.copy())
    g = np.full(a.topo.shape, 4.0, np.float32)
    a.gain_map, b.gain_map = g.copy(), g.copy()
    for _ in range(2):
        a.step(); b.step()
    a.gain_map[:2] = 7.0; b.gain_map[:2] = 7.0                       # sul posto
    al = rng.uniform(0.2, 1, a.topo.shape).astype(np.float32)
    a.alpha, b.alpha = al, al.copy()                                  # sostituito
    for _ in range(3):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)
