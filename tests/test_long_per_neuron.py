"""Connessioni lontane diverse per ogni neurone (grid.long_mode = "per_neuron", §1.1)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation, Topology


def _grid(**g):
    d = dict(shape=[10, 11, 12], long_range=4, long_min=2, long_max=4, long_mode="per_neuron")
    d.update(g)
    return d


def _cfg(backend="numpy", **g):
    return Config.from_dict({"grid": _grid(**g), "init": {"seed": 2}, "neuron": {"membrane_alpha": 0.5},
                             "run": {"steps": 10, "backend": backend}})


def test_shared_default_unchanged():
    t = Topology.from_grid(Config.from_dict({"grid": _grid(long_mode="shared")}).grid)
    assert t.long_src is None and t.delay_map is None


def test_offsets_distinct_in_range_and_varied():
    c = _cfg()
    t = Topology.from_grid(c.grid)
    src = t.long_src
    assert src.shape == (4, 10, 11, 12)
    N = t.n_neurons
    coords = np.stack(np.unravel_index(np.arange(N), t.shape), axis=1)
    sh = np.array(t.shape)
    offs = []
    for m in range(4):
        s = src[m].reshape(-1)
        d = (np.stack(np.unravel_index(s, t.shape), axis=1) - coords + sh // 2) % sh - sh // 2
        cheb = np.abs(d).max(axis=1)
        assert (cheb >= 2).all() and (cheb <= 4).all()
        assert (t.delay_map[t.n_local + m].reshape(-1) == cheb).all()     # ritardo = distanza
        offs.append(d)
    offs = np.stack(offs, 1)                                              # (N, 4, 3)
    assert all(len({tuple(o) for o in offs[n]}) == 4 for n in range(0, N, 37))
    assert len({tuple(offs[n, 0]) for n in range(N)}) > 50                # diversi fra neuroni


def test_lambda_prefers_short_distances():
    near = Topology.from_grid(_cfg(long_lambda=0.3).grid).delay_map[-4:].mean()
    flat = Topology.from_grid(_cfg().grid).delay_map[-4:].mean()
    assert near < flat - 0.5


def test_presynaptic_reads_the_right_neuron():
    s = Simulation(_cfg())
    t = s.topo
    buf = np.random.default_rng(0).random(s.state.buf.shape).astype(np.float32)
    from autcell.dynamics import presynaptic
    T = 7
    p = presynaptic(t, buf, T)
    a = t.n_local + 2
    flat = buf.reshape(buf.shape[0], -1)
    src = t.long_src[2].reshape(-1)
    slot = (T - t.delay_map[a].reshape(-1)) % buf.shape[0]
    np.testing.assert_array_equal(p[a].reshape(-1), flat[slot, src])


def test_dale_sign_of_presynaptic():
    c = _cfg()
    s = Simulation(c)
    t, w = s.topo, s.state.w
    # il segno di ogni sinapsi lontana è quello del suo presinaptico, come le locali
    sign = np.sign(w[: t.n_local])
    neuron_sign = np.zeros(t.shape)
    for a in range(t.n_local):
        neuron_sign += t.shift(sign[a], tuple(-int(x) for x in t.offsets[a]))
    neuron_sign = np.sign(neuron_sign)
    for a in range(t.n_local, t.K):
        np.testing.assert_array_equal(np.sign(w[a]), t.presyn(neuron_sign, a))


def test_open_boundaries():
    s = Simulation(_cfg(boundary="open"))
    t = s.topo
    out = t.long_src < 0
    assert out.any()
    assert (s.state.w[t.n_local:][out] == 0).all()
    s.run(3)


def test_validation():
    with pytest.raises(ConfigError):
        _cfg(long_mode="ognuno")
    with pytest.raises(ConfigError):
        _cfg(long_lambda=-1.0)


def test_numba_matches_numpy():
    pytest.importorskip("numba")
    for g in (dict(), dict(delay_jitter=2, boundary="open")):
        a = Simulation(_cfg(**g))
        a.run(3)
        b = Simulation(_cfg(backend="numba", **g), a.state.copy())
        for _ in range(4):
            a.step(); b.step()
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_jax_batch_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_cfg(delay_jitter=1), _cfg(delay_jitter=1)]
    cfgs[1].init.seed = 7
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for _ in range(4):
        bs.step()
        for s in sims:
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=2e-5, rtol=2e-5, err_msg=f"{i} {k}")
