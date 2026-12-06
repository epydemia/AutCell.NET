"""Ritardi assonali: "level" (un ciclo per livello, l'originale) contro "unit" (1 per tutte)."""
import numpy as np
import pytest

from autcell import Simulation
from autcell.config import Config, ConfigError
from autcell.dynamics import presynaptic
from autcell.topology import Topology


def test_unit_delay_reads_last_slot_for_every_synapse():
    topo = Topology.build((6, 6, 6), 2, delays="unit")
    L = topo.levels + 1
    buf = np.stack([np.full((6, 6, 6), s + 1, np.float32) for s in range(L)])
    t = 7
    p = presynaptic(topo, buf, t)
    assert np.all(p == float((t - 1) % L + 1))


def test_level_delay_is_default_and_unchanged():
    a, b = Topology.build((6, 6, 6), 2), Topology.build((6, 6, 6), 2, delays="level")
    assert np.array_equal(a.delay_of, a.level_of) and np.array_equal(a.delay_of, b.delay_of)


def _sim(backend, levels, delays, n=40):
    cfg = Config.from_dict({"grid": {"shape": [7, 7, 7], "levels": levels, "delays": delays},
                            "init": {"seed": 2}, "neuron": {"gain": 3.0}, "run": {"backend": backend}})
    sim = Simulation(cfg); u = np.random.default_rng(1).uniform(-1, 1, n)
    m = np.zeros(sim.topo.shape, np.float32); m[0] = 1.0
    for t in range(n):
        sim.ext = 2.0 * u[t] * m; sim.step()
    return sim.state.theta.copy(), sim.state.last_activity.copy()


@pytest.mark.parametrize("backend", ["numpy", "numba", "mlx"])
def test_one_level_unit_equals_level(backend):
    if backend != "numpy": pytest.importorskip(backend)
    a, b = _sim(backend, 1, "level"), _sim(backend, 1, "unit")
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])


def test_two_levels_unit_differs_and_backends_agree():
    pytest.importorskip("numba")
    lv, un = _sim("numpy", 2, "level"), _sim("numpy", 2, "unit")
    assert not np.allclose(lv[1], un[1])
    nb = _sim("numba", 2, "unit")
    assert np.allclose(un[1], nb[1], atol=1e-4) and np.allclose(un[0], nb[0], rtol=1e-3, atol=1e-5)


def test_mlx_agrees_with_numpy_two_levels():
    pytest.importorskip("mlx")
    for delays in ("level", "unit"):
        a, b = _sim("numpy", 2, delays), _sim("mlx", 2, delays)
        assert np.allclose(a[1], b[1], atol=1e-4) and np.allclose(a[0], b[0], rtol=1e-3, atol=1e-5)


def test_validation():
    with pytest.raises(ConfigError):
        Config.from_dict({"grid": {"shape": [5, 5, 5], "delays": "boh"}})
