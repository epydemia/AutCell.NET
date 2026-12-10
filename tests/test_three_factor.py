"""Hebb a tre fattori con tracce di eleggibilità (docs/model.md §4.6)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation


def _cfg(backend="numpy", hebb=True, **tf):
    d = dict(enabled=True, rate=0.05, tau_e=10.0, tau_y=20.0)
    d.update(tf)
    return Config.from_dict({"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3},
                             "init": {"seed": 6}, "neuron": {"membrane_alpha": 0.5},
                             "plasticity": {"three_factor": d, "hebb": {"enabled": hebb}},
                             "run": {"steps": 10, "backend": backend}})


def test_off_is_bit_identical():
    a = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 6}}))
    b = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 6},
                                     "plasticity": {"three_factor": {"enabled": False, "rate": 1.0}}}))
    assert b.state.elig is None
    a.run(5); b.run(5)
    np.testing.assert_array_equal(a.state.w, b.state.w)


def test_without_modulator_weights_follow_hebb_only():
    a, ref = Simulation(_cfg()), Simulation(_cfg(enabled=False))
    a.run(6); ref.run(6)
    np.testing.assert_array_equal(a.state.w, ref.state.w)
    assert np.abs(a.state.elig).max() > 0


def test_modulator_sign_moves_weights_along_trace():
    base = Simulation(_cfg(hebb=False, trace="linear"))
    base.run(5)
    up, down = Simulation(base.config, base.state.copy()), Simulation(base.config, base.state.copy())
    up.modulator, down.modulator = 1.0, -1.0
    up.step(); down.step()
    e, w0 = up.state.elig, base.state.w
    du, dd = up.state.w - w0, down.state.w - w0
    m = (np.abs(w0) > 0.05) & (np.abs(w0) < 0.95) & (np.abs(e) > 1e-4)
    m &= np.broadcast_to(base.state.alive, w0.shape)
    assert m.sum() > 100
    np.testing.assert_array_equal(np.sign(du[m]), np.sign(e[m] * np.sign(w0[m])))
    np.testing.assert_allclose(du[m], -dd[m], rtol=1e-4, atol=1e-7)


def test_checkpoint_roundtrip(tmp_path):
    from autcell.io import load_checkpoint, save_checkpoint
    a = Simulation(_cfg())
    a.run(4)
    save_checkpoint(a, tmp_path / "c.npz")
    b = load_checkpoint(tmp_path / "c.npz")
    for s in (a, b):
        s.modulator = 0.5
        s.run(7)
    np.testing.assert_array_equal(a.state.w, b.state.w)
    np.testing.assert_array_equal(a.state.elig, b.state.elig)


@pytest.mark.parametrize("bad", [dict(tau_e=0.5), dict(rate=-1.0), dict(trace="quadratica")])
def test_validation(bad):
    with pytest.raises(ConfigError):
        _cfg(**bad)


@pytest.mark.parametrize("hebb", [True, False])
def test_numba_matches_numpy(hebb):
    pytest.importorskip("numba")
    a = Simulation(_cfg(hebb=hebb))
    a.run(3)
    b = Simulation(_cfg(hebb=hebb, backend="numba"), a.state.copy())
    for t in range(5):
        a.modulator = b.modulator = [0.0, 1.0, -0.5, 0.0, 2.0][t]
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v", "elig", "ybar"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=3e-5, rtol=3e-5, err_msg=k)


def test_jax_batch_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_cfg(), _cfg()]
    cfgs[1].init.seed = 9
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    mods = [[0.0, 1.0], [1.0, -0.5], [0.0, 0.0], [2.0, 1.0]]
    for md in mods:
        bs.step(modulator=np.array(md))
        for s, m in zip(sims, md):
            s.modulator = m
            s.step()
    res = bs.run(3, modulator=np.array([[1.0, 0.0], [0.5, 0.5], [0.0, -1.0]]), chunk=2)
    for t, md in enumerate([[1.0, 0.0], [0.5, 0.5], [0.0, -1.0]]):
        for s, m in zip(sims, md):
            s.modulator = m
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v", "elig", "ybar"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=3e-5, rtol=3e-5, err_msg=f"{i} {k}")


# --- traccia "noise": perturbazione dei nodi (Williams 1992; Fiete e Seung 2006) ---------------

def _ncfg(backend="numpy", sigma=0.05):
    return Config.from_dict({"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3},
                             "init": {"seed": 6}, "neuron": {"membrane_alpha": 0.5, "noise_sigma": sigma},
                             "plasticity": {"three_factor": dict(enabled=True, rate=0.05, tau_e=10.0, tau_y=20.0,
                                                                 trace="noise")},
                             "run": {"steps": 10, "backend": backend}})


def test_noise_trace_requires_noise():
    with pytest.raises(ConfigError):
        _cfg(trace="noise")


def test_noise_trace_is_presyn_times_own_noise():
    from autcell import dynamics, noise
    a = Simulation(_ncfg())
    a.run(4)
    e0, s = a.state.elig.copy(), a.state
    p = dynamics.presynaptic(a.topo, s.buf, s.t)
    z = noise.for_config(a.config, s.t, a.topo.shape)
    a.step()
    tf = a.config.plasticity.three_factor
    np.testing.assert_allclose(a.state.elig, (1 - 1 / tf.tau_e) * e0 + p * z, atol=1e-6)


def test_noise_trace_numba_matches_numpy():
    pytest.importorskip("numba")
    a = Simulation(_ncfg())
    a.run(3)
    b = Simulation(_ncfg("numba"), a.state.copy())
    for t in range(5):
        a.modulator = b.modulator = [0.0, 1.0, -0.5, 0.0, 2.0][t]
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v", "elig"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=3e-5, rtol=3e-5, err_msg=k)


def test_noise_trace_jax_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_ncfg(), _ncfg(sigma=0.02)]
    cfgs[1].init.seed = 9
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for md in [[0.0, 1.0], [1.0, -0.5], [0.0, 0.0], [2.0, 1.0]]:
        bs.step(modulator=np.array(md))
        for s, m in zip(sims, md):
            s.modulator = m
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v", "elig"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=3e-5, rtol=3e-5, err_msg=f"{i} {k}")
