"""Corrente esterna e memory capacity."""
import numpy as np
import pytest

from autcell import Config, Simulation
from autcell.analysis.memory import input_weights, memory_capacity, ridge_capacity


def test_ridge_capacity_on_a_known_memory():
    """Uno 'stato' che contiene esattamente gli ultimi 10 ingressi ha MC ≈ 9 (ritardi 1..9)."""
    u = np.random.default_rng(0).uniform(-1, 1, 4000)
    states = np.stack([np.roll(u, k) for k in range(10)], axis=1)
    r2 = ridge_capacity(states, u, max_delay=30, washout=100)
    assert r2[:10] == pytest.approx(np.ones(10), abs=0.02)
    assert r2[11:].sum() < 0.2


def test_ridge_capacity_of_noise_is_zero():
    rng = np.random.default_rng(1)
    u = rng.uniform(-1, 1, 4000)
    assert ridge_capacity(rng.random((4000, 100)), u, 30, 100)[1:].sum() < 0.1


def test_input_weights_fraction_and_sign():
    w = input_weights((20, 20, 20), 0.25, 3)
    assert set(np.unique(w)) <= {-1.0, 0.0, 1.0}
    assert (w != 0).mean() == pytest.approx(0.25, abs=0.02)


def test_external_current_enters_the_potential():
    c = Config.from_dict({"grid": {"shape": [4, 4, 4]}, "plasticity": {"hebb": {"enabled": False}}})
    a, b = Simulation(c), Simulation(c)
    ext = np.zeros((4, 4, 4), np.float32)
    ext[1, 2, 3] = 5.0
    b.ext = ext
    a.step()
    b.step()
    np.testing.assert_allclose(b.state.v - a.state.v, ext, atol=1e-5)
    with pytest.raises(ValueError):
        b.ext = np.zeros((3, 3, 3))
        b.step()


def _small(alpha=1.0):
    return Config.from_dict({"grid": {"shape": [8, 8, 8]}, "init": {"excitatory_inhibitory": [0.35, 0.65]},
                             "neuron": {"gain": 6.0, "slope": 3.27, "refractory": 2.61, "membrane_alpha": alpha}})


def test_memory_capacity_needs_an_input():
    r0 = memory_capacity(_small(), steps=2500, washout=500, amplitude=0.0, max_delay=20)
    r1 = memory_capacity(_small(), steps=2500, washout=500, amplitude=2.0, max_delay=20)
    assert r0["mc"] < 0.3
    assert r1["mc"] > 1.0 and r1["r2_0"] > 0.9
    assert r1["mc"] <= r1["n_readout"]
