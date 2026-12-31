"""Rall semplificato: attenuazione dendritica per sinapsi (docs/model.md §3.8)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.dynamics import rall_map


def _cfg(backend="numpy", **syn):
    return Config.from_dict({"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3},
                             "init": {"seed": 4}, "neuron": {"membrane_alpha": 0.5, "membrane_alpha_min": 0.1},
                             "synapse": syn, "run": {"steps": 10, "backend": backend}})


def test_off_is_bit_identical():
    a, b = Simulation(_cfg()), Simulation(_cfg(rall_base=1.0, rall_generations=5, rall_seed=9))
    assert b.rall is None
    a.run(8); b.run(8)
    np.testing.assert_array_equal(a.state.v, b.state.v)
    np.testing.assert_array_equal(a.state.w, b.state.w)


def test_map_levels_and_mean():
    c = _cfg(rall_base=2.0, rall_generations=3).synapse
    m = rall_map(c, 30, (20, 20, 20))
    e = (2 / 14 * 0.5 + 4 / 14 * 0.25 + 8 / 14 * 0.125)        # E[2^-g], p ∝ 2^g
    np.testing.assert_allclose(np.unique(m), np.array([0.125, 0.25, 0.5]) / e, rtol=1e-6)
    assert abs(m.mean() - 1) < 0.01                              # media attesa 1
    np.testing.assert_allclose((m == m.min()).mean(), 8 / 14, atol=0.01)   # i distali sono i più numerosi
    np.testing.assert_array_equal(m, rall_map(c, 30, (20, 20, 20)))         # stesso seme, stessa mappa


def test_effective_weight_is_attenuated():
    """Un ciclo con Rall = un ciclo senza Rall con i pesi già moltiplicati per il fattore."""
    a = Simulation(_cfg(rall_base=1.6))
    b = Simulation(_cfg())
    b.state.w = (a.state.w * a.rall).astype(np.float32)
    a.config.plasticity.hebb.enabled = b.config.plasticity.hebb.enabled = False
    a.config.plasticity.normalize.enabled = b.config.plasticity.normalize.enabled = False
    a.run(3); b.run(3)
    np.testing.assert_allclose(a.state.v, b.state.v, atol=1e-5)


def test_numba_matches_numpy():
    pytest.importorskip("numba")
    a, b = Simulation(_cfg(rall_base=1.6)), Simulation(_cfg("numba", rall_base=1.6))
    np.testing.assert_array_equal(a.rall, b.rall)
    a.step(); b.step()
    np.testing.assert_allclose(a.state.v, b.state.v, atol=1e-5)
    ref = Simulation(_cfg("numba"))
    ref.step()
    assert not np.allclose(ref.state.v, b.state.v)


def test_validation():
    with pytest.raises(ConfigError):
        _cfg(rall_base=0.9).validate()
    with pytest.raises(ConfigError):
        _cfg(rall_generations=0).validate()
