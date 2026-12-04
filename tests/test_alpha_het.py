"""α eterogeneo: ogni neurone con una sua costante di tempo di membrana."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.config import NeuronConfig
from autcell.dynamics import activation, alpha_map


def test_alpha_map_off_by_default():
    assert alpha_map(NeuronConfig(), (4, 4, 4), 0) is None
    assert alpha_map(NeuronConfig(membrane_alpha=0.5, membrane_alpha_min=0.5), (4, 4, 4), 0) is None
    assert not NeuronConfig(membrane_alpha=0.5, membrane_alpha_min=0.5).heterogeneous_alpha


def test_alpha_map_log_uniform_and_deterministic():
    cfg = NeuronConfig(membrane_alpha=1.0, membrane_alpha_min=0.01)
    a = alpha_map(cfg, (20, 20, 20), 3)
    assert a.dtype == np.float32 and a.shape == (20, 20, 20)
    assert a.min() >= 0.01 * (1 - 1e-6) and a.max() <= 1.0
    # log-uniforme: la mediana è la media geometrica degli estremi (0,1), un quarto sotto 0,0316
    assert abs(np.median(a) - 0.1) < 0.01
    assert abs((a < 10 ** -1.5).mean() - 0.25) < 0.02
    np.testing.assert_array_equal(a, alpha_map(cfg, (20, 20, 20), 3))
    assert not np.array_equal(a, alpha_map(cfg, (20, 20, 20), 4))


def test_activation_uses_per_neuron_alpha():
    cfg = NeuronConfig(gain=1.0, slope=1.0, membrane_alpha=1.0, membrane_alpha_min=0.1)
    w = np.ones((1, 2, 1, 1), np.float32); u = np.ones((1, 2, 1, 1), np.float32)
    v = np.zeros((2, 1, 1), np.float32); th = np.zeros((2, 1, 1), np.float32)
    al = np.array([1.0, 0.25], np.float32).reshape(2, 1, 1)
    net, _ = activation(w, u, th, cfg, v, alpha=al)
    np.testing.assert_allclose(net.ravel(), [1.0, 0.25])


def test_validation():
    with pytest.raises(ConfigError):
        Config.from_dict({"neuron": {"membrane_alpha": 0.5, "membrane_alpha_min": 0.6}}).validate()
    with pytest.raises(ConfigError):
        Config.from_dict({"neuron": {"membrane_alpha_min": -0.1}}).validate()


def test_heterogeneity_does_not_change_initial_state(small_config):
    base = Simulation(small_config)
    het = Simulation(Config.from_dict({"grid": {"shape": [5, 6, 7], "levels": 1}, "init": {"seed": 3},
                                       "neuron": {"membrane_alpha_min": 0.1}}))
    for k in ("buf", "w", "theta"):
        np.testing.assert_array_equal(getattr(base.state, k), getattr(het.state, k))
    assert base.alpha is None and het.alpha is not None


def test_twin_copy_gets_same_alpha():
    cfg = Config.from_dict({"grid": {"shape": [5, 6, 7], "levels": 1}, "init": {"seed": 3},
                            "neuron": {"membrane_alpha": 0.8, "membrane_alpha_min": 0.05}})
    a = Simulation(cfg)
    for _ in range(5):
        a.step()
    b = Simulation(cfg, a.state.copy())
    np.testing.assert_array_equal(a.alpha, b.alpha)
    for _ in range(5):
        a.step(); b.step()
    np.testing.assert_array_equal(a.state.buf, b.state.buf)
