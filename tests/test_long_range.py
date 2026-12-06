"""Connessioni lontane con ritardo (grid.long_range, docs/model.md §1.1)."""
import numpy as np
import pytest

from autcell import Simulation
from autcell.config import Config, ConfigError
from autcell.dynamics import presynaptic
from autcell.state import init_state
from autcell.topology import Topology, long_offsets

LONG = {"long_range": 6, "long_min": 2, "long_max": 3}


def _cfg(backend="numpy", **grid):
    g = {"shape": [7, 8, 9], **grid}
    return Config.from_dict({"grid": g, "init": {"seed": 3}, "neuron": {"gain": 3.0}, "run": {"backend": backend}})


def test_offsets_distinct_in_range_and_deterministic():
    a = long_offsets(40, 4, 7, seed=1)
    d = np.abs(a).max(axis=1)
    assert a.shape == (40, 3) and d.min() >= 4 and d.max() <= 7
    assert len({tuple(x) for x in a}) == 40
    assert np.array_equal(a, long_offsets(40, 4, 7, seed=1))
    assert not np.array_equal(a, long_offsets(40, 4, 7, seed=2))


def test_topology_appends_long_synapses_with_distance_delay():
    t0 = Topology.build((16, 16, 16), 1)
    t = Topology.build((16, 16, 16), 1, long_range=8, long_min=4, long_max=7)
    assert t.K == 26 + 8 and t.n_local == 26 and t0.n_local == 26
    assert np.array_equal(t.offsets[:26], t0.offsets)
    far = np.abs(t.offsets[26:]).max(axis=1)
    assert np.array_equal(t.delay_of[26:], far) and np.array_equal(t.delay_of[:26], t0.delay_of)
    assert t.n_slots == far.max() + 1 and t.reach == far.max() and t0.n_slots == 2
    tu = Topology.build((16, 16, 16), 1, long_range=8, long_min=4, long_max=7, long_delays="unit")
    assert np.all(tu.delay_of == 1) and tu.n_slots == 2


def test_presynaptic_reads_the_right_slot_and_place():
    topo = Topology.build((10, 11, 12), 1, long_range=5, long_min=2, long_max=4)
    L = topo.n_slots
    rng = np.random.default_rng(0)
    buf = rng.random((L, *topo.shape)).astype(np.float32)
    t = 13
    p = presynaptic(topo, buf, t)
    for a, (d, dl) in enumerate(zip(topo.offsets, topo.delay_of)):
        src = buf[(t - dl) % L]
        np.testing.assert_array_equal(p[a], topo.shift(src, d))


def test_local_network_unchanged_by_long_range():
    """Pesi locali e primi slot del buffer identici con e senza connessioni lontane."""
    a, b = _cfg(), _cfg(**LONG)
    sa = init_state(a, Topology.from_grid(a.grid))
    sb = init_state(b, Topology.from_grid(b.grid))
    assert np.array_equal(sa.w, sb.w[:26]) and np.array_equal(sa.buf, sb.buf[:2])
    assert np.all(sb.buf[2:] == 0) and sb.w.shape[0] == 32


def test_default_is_unchanged():
    s1 = Simulation(_cfg()); s2 = Simulation(_cfg(long_range=0))
    for _ in range(5):
        s1.step(); s2.step()
    assert np.array_equal(s1.state.buf, s2.state.buf) and s1.topo.K == 26


@pytest.mark.parametrize("backend", ["numba", "mlx"])
@pytest.mark.parametrize("boundary", ["periodic", "open"])
def test_backends_match_numpy(backend, boundary):
    pytest.importorskip(backend)
    a = Simulation(_cfg("numpy", boundary=boundary, **LONG))
    for _ in range(4):
        a.step()
    b = Simulation(_cfg(backend, boundary=boundary, **LONG), a.state.copy())
    for _ in range(3):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_signal_arrives_after_the_delay():
    """Un impulso in un neurone arriva al postsinaptico lontano esattamente dopo d cicli."""
    topo = Topology.build((12, 12, 12), 1, long_range=1, long_min=5, long_max=5)
    L, d = topo.n_slots, topo.offsets[26]
    buf = np.zeros((L, 12, 12, 12), np.float32)
    src = (6, 6, 6)
    t_spike = 20
    buf[t_spike % L][src] = 1.0
    post = tuple((np.array(src) - d) % 12)          # il neurone che legge src con la sinapsi lontana
    seen = [presynaptic(topo, buf, t)[26][post] for t in range(t_spike + 1, t_spike + L)]
    assert seen.index(1.0) + 1 == 5 and sum(seen) == 1.0


@pytest.mark.parametrize("bad", [
    {"long_range": 4, "long_min": 1, "long_max": 3},     # long_min <= levels
    {"long_range": 4, "long_min": 3, "long_max": 2},
    {"long_range": 4, "long_min": 2, "long_max": 4},     # >= metà del lato 7
    {"long_range": 4, "long_min": 2, "long_max": 3, "long_delays": "x"},
    {"long_range": -1},
])
def test_invalid_configs(bad):
    with pytest.raises(ConfigError):
        _cfg(**bad)


def test_kandel_incompatible():
    with pytest.raises(ConfigError, match="Kandel"):
        Config.from_dict({"grid": {"shape": [7, 8, 9], **LONG}, "plasticity": {"kandel": {"enabled": True}}})
