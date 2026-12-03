"""Membrana con memoria: V = (1 − α)·V_prec + α·net (docs/model.md §3.2)."""
import numpy as np
import pytest

from autcell import Config, Simulation, dynamics, io
from autcell.analysis.basic import lyapunov_twin
from autcell.config import NeuronConfig
from autcell.state import State


def _one_neuron(alpha, net_value=1.0):
    cfg = NeuronConfig(gain=1.0, slope=1.0, membrane_alpha=alpha)
    w = np.array([[[[net_value]]]], dtype=np.float32)
    u = np.ones_like(w)
    return cfg, w, u, np.zeros((1, 1, 1), np.float32)


def test_alpha_one_is_memoryless():
    cfg, w, u, theta = _one_neuron(1.0)
    v_prev = np.full((1, 1, 1), 123.0, np.float32)  # ignorato con α = 1
    v, y = dynamics.activation(w, u, theta, cfg, v_prev)
    assert v[0, 0, 0] == pytest.approx(1.0)
    assert y[0, 0, 0] == pytest.approx(1 / (1 + np.exp(-1.0)), rel=1e-6)


def test_leaky_integration_step_response():
    """Con ingresso costante V tende a net come 1 − (1 − α)^n: costante di tempo ≈ 1/α."""
    alpha = 0.2
    cfg, w, u, theta = _one_neuron(alpha)
    v = np.zeros((1, 1, 1), np.float32)
    for n in range(1, 31):
        v, _ = dynamics.activation(w, u, theta, cfg, v)
        assert v[0, 0, 0] == pytest.approx(1 - (1 - alpha) ** n, rel=1e-5)


def test_membrane_filters_alternation():
    """Un ingresso che alterna ±1 a ogni ciclo viene attenuato di α / (2 − α)."""
    alpha = 0.2
    cfg = NeuronConfig(gain=1.0, slope=1.0, membrane_alpha=alpha)
    theta = np.zeros((1, 1, 1), np.float32)
    v = np.zeros((1, 1, 1), np.float32)
    vs = []
    for n in range(200):
        w = np.array([[[[1.0 if n % 2 == 0 else -1.0]]]], np.float32)
        v, _ = dynamics.activation(w, np.ones_like(w), theta, cfg, v)
        vs.append(float(v[0, 0, 0]))
    assert max(abs(x) for x in vs[-20:]) == pytest.approx(alpha / (2 - alpha), rel=1e-3)


def test_default_network_unchanged_by_alpha_one(small_config):
    """α = 1 esplicito dà la stessa traiettoria del default."""
    d = small_config.to_dict()
    d["neuron"]["membrane_alpha"] = 1.0
    a, b = Simulation(small_config), Simulation(Config.from_dict(d))
    a.run()
    b.run()
    np.testing.assert_array_equal(a.state.buf, b.state.buf)
    np.testing.assert_array_equal(a.state.w, b.state.w)


def _leaky(small_config, alpha=0.3):
    d = small_config.to_dict()
    d["neuron"]["membrane_alpha"] = alpha
    return Config.from_dict(d)


def test_leaky_network_differs_and_is_deterministic(small_config):
    cfg = _leaky(small_config)
    a, b, base = Simulation(cfg), Simulation(cfg), Simulation(small_config)
    for s in (a, b, base):
        s.run()
    np.testing.assert_array_equal(a.state.buf, b.state.buf)
    assert not np.array_equal(a.state.buf, base.state.buf)
    assert np.all(np.isfinite(a.state.v))


def test_checkpoint_keeps_membrane(small_config, tmp_path):
    cfg = _leaky(small_config)
    full = Simulation(cfg)
    full.run()
    part = Simulation(cfg)
    part.run(8)
    io.save_checkpoint(part, tmp_path / "ck.npz")
    resumed = io.load_checkpoint(tmp_path / "ck.npz")
    np.testing.assert_array_equal(resumed.state.v, part.state.v)
    resumed.run()
    np.testing.assert_array_equal(resumed.state.buf, full.state.buf)


def test_old_state_without_membrane_gets_zero_potential():
    shape = (2, 2, 2)
    s = State(t=0, buf=np.zeros((2, *shape), np.float32), theta=np.zeros(shape, np.float32),
              active_count=np.zeros(shape, np.int32), quiet_count=np.zeros(shape, np.int32),
              alive=np.ones(shape, bool), conc=np.zeros(shape, np.float32),
              w=np.zeros((26, *shape), np.float32))
    assert s.v.shape == shape and not s.v.any()


def test_lyapunov_twin_runs_with_membrane_and_frequency_mode(small_config):
    d = _leaky(small_config).to_dict()
    d["neuron"]["mode"] = "frequency"
    d["plasticity"]["retro"]["enabled"] = True
    lam = lyapunov_twin(Config.from_dict(d), steps=30, transient=10)
    assert np.isfinite(lam)
