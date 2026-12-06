"""Ritardi eterogenei (grid.delay_jitter): un ritardo per ogni sinapsi di ogni neurone."""
import numpy as np
import pytest

from autcell import Simulation
from autcell.config import Config, ConfigError
from autcell.dynamics import presynaptic
from autcell.topology import Topology


def _cfg(backend="numpy", **grid):
    g = {"shape": [7, 8, 9], **grid}
    return Config.from_dict({"grid": g, "init": {"seed": 4}, "neuron": {"gain": 3.0}, "run": {"backend": backend}})


def test_delay_map_range_and_slots():
    t = Topology.build((6, 7, 8), 2, delay_jitter=3, delay_seed=1)
    assert t.delay_map.shape == (t.K, 6, 7, 8)
    base = t.delay_of.reshape(-1, 1, 1, 1)
    assert (t.delay_map >= base).all() and (t.delay_map <= base + 3).all()
    assert t.n_slots == 2 + 3 + 1
    assert len(np.unique(t.delay_map[0])) == 4          # i valori 0..3 compaiono tutti
    assert np.array_equal(t.delay_map, Topology.build((6, 7, 8), 2, delay_jitter=3, delay_seed=1).delay_map)
    assert Topology.build((6, 7, 8), 2).delay_map is None


def test_presynaptic_reads_each_neurons_own_delay():
    topo = Topology.build((5, 6, 7), 1, delay_jitter=2, long_range=3, long_min=2, long_max=2)
    L = topo.n_slots
    buf = np.random.default_rng(0).random((L, *topo.shape)).astype(np.float32)
    t = 11
    p = presynaptic(topo, buf, t)
    for a, d in enumerate(topo.offsets):
        for dv in np.unique(topo.delay_map[a]):
            want = topo.shift(buf[(t - dv) % L], d)
            m = topo.delay_map[a] == dv
            np.testing.assert_array_equal(p[a][m], want[m])


def test_zero_jitter_is_unchanged():
    a, b = Simulation(_cfg()), Simulation(_cfg(delay_jitter=0))
    for _ in range(5):
        a.step(); b.step()
    assert np.array_equal(a.state.buf, b.state.buf)


@pytest.mark.parametrize("backend", ["numba", "mlx"])
@pytest.mark.parametrize("extra", [{}, {"boundary": "open"}, {"long_range": 4, "long_min": 2, "long_max": 3}])
def test_backends_match_numpy(backend, extra):
    pytest.importorskip(backend)
    a = Simulation(_cfg("numpy", delay_jitter=3, **extra))
    for _ in range(6):
        a.step()
    b = Simulation(_cfg(backend, delay_jitter=3, **extra), a.state.copy())
    for _ in range(4):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_negative_jitter_rejected():
    with pytest.raises(ConfigError):
        _cfg(delay_jitter=-1)
