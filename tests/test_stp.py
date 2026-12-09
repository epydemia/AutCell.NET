"""Plasticità a breve termine di Tsodyks e Markram (docs/model.md §4.4)."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.dynamics import stp_step


def _cfg(stp=True, backend="numpy", **syn):
    d = {"grid": {"shape": [7, 8, 9], "long_range": 2, "long_min": 2, "long_max": 3, "delay_jitter": 2},
         "init": {"seed": 3}, "neuron": {"membrane_alpha": 0.5, "membrane_alpha_min": 0.1},
         "synapse": dict(stp=stp, **syn), "run": {"steps": 10, "backend": backend}}
    return Config.from_dict(d)


def test_off_is_bit_identical():
    a = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 3}}))
    b = Simulation(Config.from_dict({"grid": {"shape": [7, 8, 9]}, "init": {"seed": 3},
                                     "synapse": {"stp": False, "U": 0.5}}))
    assert b.state.sbuf is None and b.stp is None
    a.run(6); b.run(6)
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_array_equal(getattr(a.state, k), getattr(b.state, k))


def test_single_synapse_depression_and_facilitation():
    """Un treno di impulsi: con τ_d lungo e U alto la trasmissione cala (depressione), con U basso e
    τ_f lungo cresce (facilitazione); a riposo il segnale trasmesso è y."""
    f32 = np.float32
    def train(U, tf, td, n=8):
        u, x = np.array([U], f32), np.array([1.0], f32)
        out = []
        for _ in range(n):
            u, x, s = stp_step(u, x, np.array([1.0], f32), f32(U), f32(1 / tf), f32(1 / td))
            out.append(float(s[0]))
        return out
    dep = train(0.5, 2, 200)
    assert dep[-1] < 0.3 * dep[0]
    fac = train(0.05, 500, 2)
    assert fac[-1] > 2 * fac[0]
    u, x, s = stp_step(np.array([0.2], f32), np.array([1.0], f32), np.array([0.3], f32), f32(0.2), f32(0.01), f32(0.05))
    assert abs(s[0] - 0.3 * (0.2 + 0.2 * 0.8 * 0.3) / 0.2) < 1e-6


def test_stp_changes_dynamics_and_resumes():
    a, ref = Simulation(_cfg()), Simulation(_cfg(stp=False))
    a.run(5); ref.run(5)
    assert not np.allclose(a.state.v, ref.state.v)
    assert a.state.stp_x.min() < 1.0 and a.state.stp_u.max() > 0.2
    b = Simulation(a.config, a.state.copy())
    a.run(10); b.run(10)
    for k in ("buf", "sbuf", "stp_u", "stp_x", "w"):
        np.testing.assert_array_equal(getattr(a.state, k), getattr(b.state, k))


def test_checkpoint_roundtrip(tmp_path):
    from autcell.io import load_checkpoint, save_checkpoint
    a = Simulation(_cfg())
    a.run(4)
    save_checkpoint(a, tmp_path / "c.npz")
    b = load_checkpoint(tmp_path / "c.npz")
    np.testing.assert_array_equal(a.state.sbuf, b.state.sbuf)
    a.run(8); b.run(8)
    np.testing.assert_array_equal(a.state.buf, b.state.buf)


def test_population_stp_params():
    d = {"grid": {"shape": [8, 8, 8]}, "init": {"seed": 1}, "synapse": {"stp": True, "U": 0.5, "tau_f": 10.0},
         "populations": [{"name": "facilitanti", "region": "slab", "stop": 0.5, "stp_U": 0.05, "stp_tau_f": 300.0}]}
    s = Simulation(Config.from_dict(d))
    U, itf, itd = s.stp
    assert np.allclose(U[:4], 0.05) and np.allclose(U[4:], 0.5)
    assert np.allclose(itf[:4], 1 / 300) and np.allclose(itf[4:], 1 / 10)
    np.testing.assert_array_equal(s.state.stp_u, U)
    with pytest.raises(ConfigError):
        Config.from_dict(dict(d, synapse={"stp": False}))


@pytest.mark.parametrize("bad", [dict(U=0.0), dict(U=1.5), dict(tau_f=0.5), dict(tau_d=0.0)])
def test_validation(bad):
    with pytest.raises(ConfigError):
        _cfg(**bad)


def test_numba_matches_numpy():
    pytest.importorskip("numba")
    a = Simulation(_cfg(U=0.3, tau_f=20.0, tau_d=5.0))
    a.run(3)
    b = Simulation(_cfg(U=0.3, tau_f=20.0, tau_d=5.0, backend="numba"), a.state.copy())
    for _ in range(5):
        a.step(); b.step()
    for k in ("buf", "sbuf", "stp_u", "stp_x", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_jax_batch_matches_numpy():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [_cfg(U=0.3, tau_f=20.0, tau_d=5.0), _cfg(U=0.1, tau_f=100.0, tau_d=40.0)]
    cfgs[1].init.seed = 4
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    for _ in range(5):
        bs.step()
        for s in sims:
            s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "sbuf", "stp_u", "stp_x", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=2e-5, rtol=2e-5, err_msg=f"{i} {k}")
