"""Rumore di fondo intrinseco (docs/model.md §3.6): generatore a contatore e simulazione."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell import noise


def _cfg(**neuron):
    return Config.from_dict({"grid": {"shape": [6, 7, 8]}, "init": {"seed": 3}, "neuron": neuron, "run": {"steps": 10}})


def test_default_is_off_and_bit_identical():
    a, b = Simulation(_cfg()), Simulation(_cfg(noise="poisson", noise_sigma=0.0, noise_rate=0.3))
    assert not a.config.neuron.has_noise and not b.config.neuron.has_noise
    a.run(8); b.run(8)
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_array_equal(getattr(a.state, k), getattr(b.state, k))


def test_gauss_statistics():
    z = noise.sample(np, 7, 11, 400_000, "gauss", 1.0)
    assert z.dtype == np.float32
    assert abs(z.mean()) < 0.01 and abs(z.std() - 1.0) < 0.01
    assert abs((np.abs(z) > 2).mean() - 0.0455) < 0.002
    z2 = noise.sample(np, 7, 12, 400_000, "gauss", 1.0)          # ciclo dopo: indipendente
    assert abs(np.corrcoef(z, z2)[0, 1]) < 0.01
    assert abs(np.corrcoef(z[:-1], z[1:])[0, 1]) < 0.01          # neuroni vicini: indipendenti


def test_poisson_rate_and_amplitude():
    z = noise.sample(np, 1, 0, 400_000, "poisson", 0.7, 0.05)
    assert set(np.unique(z)) <= {np.float32(0.0), np.float32(0.7)}
    assert abs((z > 0).mean() - 0.05) < 0.002


def test_counter_based_reproducible_and_seeded():
    a = noise.sample(np, 2, 100, 50, "gauss", 1.0)
    np.testing.assert_array_equal(a, noise.sample(np, 2, 100, 50, "gauss", 1.0))
    assert not np.allclose(a, noise.sample(np, 3, 100, 50, "gauss", 1.0))
    # il valore del neurone i non dipende da quanti neuroni ci sono
    np.testing.assert_array_equal(a, noise.sample(np, 2, 100, 80, "gauss", 1.0)[:50])


def test_noise_changes_dynamics_and_resumes_exactly():
    c = _cfg(noise_sigma=0.3, membrane_alpha=0.5)
    a, ref = Simulation(c), Simulation(_cfg(membrane_alpha=0.5))
    a.run(6); ref.run(6)
    assert not np.allclose(a.state.v, ref.state.v)
    b = Simulation(c, a.state.copy())       # ripresa da "checkpoint": nessuno stato del generatore
    a.run(12); b.run(12)
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_array_equal(getattr(a.state, k), getattr(b.state, k))


def test_noise_adds_to_external_current():
    c = _cfg(noise_sigma=0.5)
    s = Simulation(c)
    s.ext = np.full(s.topo.shape, 0.25, np.float32)
    np.testing.assert_allclose(s._ext(), 0.25 + noise.for_config(c, 0, s.topo.shape), rtol=1e-6)


def test_noise_keeps_quiet_network_alive():
    """Senza ingresso una rete a guadagno basso si spegne; con il rumore resta attiva e varia."""
    base = dict(gain=1.0, membrane_alpha=0.3)
    a, b = Simulation(_cfg(**base)), Simulation(_cfg(noise_sigma=1.0, **base))
    ya, yb = [], []
    for _ in range(60):
        a.step(); b.step()
        ya.append(a.state.last_activity.copy()); yb.append(b.state.last_activity.copy())
    da = np.abs(np.diff(ya[-10:], axis=0)).mean()
    db = np.abs(np.diff(yb[-10:], axis=0)).mean()
    assert db > 10 * max(da, 1e-9)


@pytest.mark.parametrize("bad", [dict(noise="uniforme"), dict(noise_sigma=-1.0), dict(noise_rate=1.5)])
def test_validation(bad):
    with pytest.raises(ConfigError):
        _cfg(**bad)


def test_jax_generator_matches_numpy():
    jnp = pytest.importorskip("jax.numpy")
    for kind in ("gauss", "poisson"):
        a = noise.sample(np, 5, 42, 10_000, kind, 0.8, 0.1)
        b = np.asarray(noise.sample(jnp, 5, 42, 10_000, kind, 0.8, 0.1))
        if kind == "poisson":
            np.testing.assert_array_equal(a, b)
        else:
            np.testing.assert_allclose(a, b, atol=1e-5)
    # batch: seme e σ per rete (B × 1)
    zb = np.asarray(noise.sample(jnp, jnp.array([[5], [6]], jnp.uint32), 42, 100, "gauss", jnp.array([[0.8], [0.0]])))
    np.testing.assert_allclose(zb[0], noise.sample(np, 5, 42, 100, "gauss", 0.8), atol=1e-5)
    assert (zb[1] == 0).all()
