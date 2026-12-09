"""Normalizzazione sinaptica omeostatica (docs/model.md §4.5)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.plasticity.normalize import normalize, targets


def _cfg(enabled=True, backend="numpy", **nz):
    return Config.from_dict({"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3},
                             "init": {"seed": 2}, "neuron": {"membrane_alpha": 0.5},
                             "plasticity": {"normalize": dict(enabled=enabled, **nz)},
                             "run": {"steps": 10, "backend": backend}})


def test_off_is_bit_identical():
    a = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 2}}))
    b = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 2},
                                     "plasticity": {"normalize": {"enabled": False, "target_e": 3.0}}}))
    a.run(5); b.run(5)
    np.testing.assert_array_equal(a.state.w, b.state.w)


def test_sums_match_targets_and_signs_kept():
    s = Simulation(_cfg(target_e=4.0, target_i=3.0))
    w0 = s.state.w.copy()
    s.run(6)
    w = s.state.w
    np.testing.assert_allclose(np.maximum(w, 0).sum(axis=0), 4.0, rtol=1e-4)
    np.testing.assert_allclose(-np.minimum(w, 0).sum(axis=0), 3.0, rtol=1e-4)
    assert ((w0 > 0) <= (w >= 0)).all() and ((w0 < 0) <= (w <= 0)).all()
    assert ((w0 == 0) <= (w == 0)).all()


def test_auto_targets():
    c = _cfg()
    K = Simulation(c).topo.K
    te, ti = targets(c, K)
    assert abs(te - c.init.weight_mean * K * (1 - c.init.inhibitory_fraction)) < 1e-9
    assert abs(ti - c.init.weight_mean * K * c.init.inhibitory_fraction) < 1e-9


def test_dead_neurons_untouched():
    w = np.array([[[[0.5, 0.2]]], [[[-0.4, 0.1]]]], np.float32)
    alive = np.array([[[True, False]]])
    out = normalize(w, alive, 1.0, 1.0, 1.0)
    np.testing.assert_allclose(out[:, 0, 0, 0], [1.0, -1.0])
    np.testing.assert_array_equal(out[:, 0, 0, 1], w[:, 0, 0, 1])


def test_every():
    s = Simulation(_cfg(every=3, target_e=4.0))
    s.run(4)   # normalizza a t = 0 e 3
    np.testing.assert_allclose(np.maximum(s.state.w, 0).sum(axis=0), 4.0, rtol=1e-4)


@pytest.mark.parametrize("bad", [dict(every=0), dict(target_e=-1.0)])
def test_validation(bad):
    with pytest.raises(ConfigError):
        _cfg(**bad)


def test_numba_matches_numpy():
    pytest.importorskip("numba")
    a = Simulation(_cfg(target_e=4.0, every=2))
    b = Simulation(_cfg(target_e=4.0, every=2, backend="numba"), a.state.copy())
    for _ in range(5):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=3e-5, rtol=3e-5, err_msg=k)


def test_jax_batch_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_cfg(target_e=4.0, every=2), _cfg(target_i=2.0, every=2)]
    cfgs[1].init.seed = 5
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for _ in range(5):
        bs.step()
        for s in sims:
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=3e-5, rtol=3e-5, err_msg=f"{i} {k}")
