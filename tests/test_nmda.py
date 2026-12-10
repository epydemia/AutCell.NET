"""Sinapsi lente NMDA (docs/model.md §3.7)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation


def _cfg(backend="numpy", **syn):
    d = dict(nmda=True, nmda_fraction=0.5, nmda_alpha=0.1)
    d.update(syn)
    return Config.from_dict({"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3},
                             "init": {"seed": 4}, "neuron": {"membrane_alpha": 0.5, "membrane_alpha_min": 0.1},
                             "synapse": d, "run": {"steps": 10, "backend": backend}})


def test_off_is_bit_identical():
    a = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 4}}))
    b = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 4},
                                     "synapse": {"nmda": False, "nmda_fraction": 3.0}}))
    assert b.state.nmda is None
    a.run(5); b.run(5)
    np.testing.assert_array_equal(a.state.v, b.state.v)


def test_slow_current_follows_excitation():
    s = Simulation(_cfg())
    s.run(30)
    assert s.state.nmda.mean() > 0
    ref = Simulation(_cfg(nmda=False))
    ref.run(30)
    assert not np.allclose(s.state.v, ref.state.v)


def test_zero_fraction_changes_nothing_in_v():
    a, b = Simulation(_cfg(nmda_fraction=0.0)), Simulation(_cfg(nmda=False))
    a.run(5); b.run(5)
    np.testing.assert_array_equal(a.state.v, b.state.v)


def test_validation():
    with pytest.raises(ConfigError):
        _cfg(nmda_alpha=0.0)
    with pytest.raises(ConfigError):
        _cfg(nmda_fraction=-1.0)


def test_numba_matches_numpy():
    pytest.importorskip("numba")
    a = Simulation(_cfg())
    a.run(3)
    b = Simulation(_cfg(backend="numba"), a.state.copy())
    for _ in range(5):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v", "nmda"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=3e-5, rtol=3e-5, err_msg=k)


def test_jax_batch_matches_numpy_with_everything():
    """NMDA insieme a STP, tre fattori e Hebb temporale: l'ordine della coda dello stato."""
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = []
    for seed in (4, 5):
        c = _cfg(stp=True).to_dict()
        c["plasticity"].update(three_factor={**c["plasticity"]["three_factor"], "enabled": True},
                               temporal={**c["plasticity"]["temporal"], "enabled": True})
        c["init"]["seed"] = seed
        cfgs.append(Config.from_dict(c))
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for t in range(5):
        bs.step(modulator=0.5)
        for s in sims:
            s.modulator = 0.5
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "sbuf", "stp_u", "theta", "w", "v", "elig", "ybar", "nmda"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=5e-5, rtol=5e-5, err_msg=f"{i} {k}")
