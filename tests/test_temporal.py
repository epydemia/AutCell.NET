"""Hebb temporale (docs/model.md §4.7)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.plasticity.temporal import delta


def _cfg(backend="numpy", hebb=True, **g):
    grid = {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3, "delay_jitter": 1}
    grid.update(g)
    return Config.from_dict({"grid": grid, "init": {"seed": 8}, "neuron": {"membrane_alpha": 0.5},
                             "plasticity": {"temporal": {"enabled": True, "rate": 0.05}, "hebb": {"enabled": hebb}},
                             "run": {"steps": 10, "backend": backend}})


def test_off_is_bit_identical():
    a = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 8}}))
    b = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 8},
                                     "plasticity": {"temporal": {"enabled": False, "rate": 1.0}}}))
    a.run(5); b.run(5)
    np.testing.assert_array_equal(a.state.w, b.state.w)
    assert a.state.buf.shape == b.state.buf.shape


def test_asymmetry():
    w = np.array([0.5], np.float32)
    pre_first = delta(np.float32(0.0), np.float32(1.0), np.float32(1.0), np.float32(0.0), w, 0.1)
    post_first = delta(np.float32(1.0), np.float32(0.0), np.float32(0.0), np.float32(1.0), w, 0.1)
    assert pre_first[0] > 0 and post_first[0] < 0
    assert delta(np.float32(1.0), np.float32(1.0), np.float32(1.0), np.float32(1.0), w, 0.1)[0] == 0


def test_extra_slot_and_runs():
    s = Simulation(_cfg())
    assert s.state.buf.shape[0] == s.topo.n_slots + 1
    w0 = s.state.w.copy()
    s.run(5)
    assert not np.array_equal(w0, s.state.w)


def test_validation():
    with pytest.raises(ConfigError):
        Config.from_dict({"plasticity": {"temporal": {"enabled": True, "rate": -0.1}}})


@pytest.mark.parametrize("g", [dict(), dict(long_mode="per_neuron", boundary="open")])
def test_numba_matches_numpy(g):
    pytest.importorskip("numba")
    a = Simulation(_cfg(**g))
    a.run(3)
    b = Simulation(_cfg(backend="numba", **g), a.state.copy())
    for _ in range(5):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=3e-5, rtol=3e-5, err_msg=k)


def test_jax_batch_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_cfg(hebb=False), _cfg(hebb=False)]
    cfgs[1].init.seed = 3
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for _ in range(5):
        bs.step()
        for s in sims:
            s.step()
    bs.run(3, chunk=2)
    for s in sims:
        s.run(s.state.t + 3)
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=3e-5, rtol=3e-5, err_msg=f"{i} {k}")
