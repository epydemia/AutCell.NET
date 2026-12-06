"""Il backend MLX deve fare lo stesso modello del backend NumPy."""
import numpy as np
import pytest

pytest.importorskip("mlx")

from autcell import Config, ConfigError, Simulation  # noqa: E402

CASES = {
    "default": {},
    "membrana": {"neuron": {"gain": 18.0, "slope": 3.27, "refractory": 2.61, "membrane_alpha": 0.35},
                 "init": {"excitatory_inhibitory": [0.35, 0.65]}},
    "frequenza_2livelli": {"neuron": {"mode": "frequency"}, "grid": {"levels": 2}},
    "additiva_aperta": {"neuron": {"threshold_rule": "additive", "membrane_alpha": 0.5},
                        "grid": {"boundary": "open"}, "plasticity": {"hebb": {"every": 3}}},
    "apoptosi": {"neuron": {"gain": 1.0}, "apoptosis": {"cycles": 3, "net_level": 50.0, "theta_level": 5.0}},
    "senza_preserve_sign": {"plasticity": {"preserve_sign": False}},
    "senza_hebb": {"plasticity": {"hebb": {"enabled": False}}},
    "alfa_eterogeneo": {"neuron": {"gain": 6.0, "membrane_alpha": 0.9, "membrane_alpha_min": 0.05}},
}


def _config(extra, backend):
    d = {"grid": {"shape": [7, 8, 9]}, "init": {"seed": 5}, "run": {"steps": 20, "backend": backend}}
    for k, v in extra.items():
        d.setdefault(k, {}).update(v)
    return Config.from_dict(d)


def _pair(extra, warm=0):
    """Due simulazioni con lo stesso stato: una NumPy e una MLX."""
    a = Simulation(_config(extra, "numpy"))
    for _ in range(warm):
        a.step()
    b = Simulation(_config(extra, "mlx"), a.state.copy())
    return a, b


@pytest.mark.parametrize("name", list(CASES))
def test_steps_match_numpy(name):
    """Pochi cicli dallo stesso stato: stessi valori entro gli errori di arrotondamento."""
    a, b = _pair(CASES[name], warm=4)
    for _ in range(3):
        a.step()
        b.step()
    # in modalità frequenza l'argomento del coseno (2π·p·c) è grande e NumPy lo arrotonda
    # in float32: differenze relative fino a ~1e-3 sul potenziale
    tol = 2e-3 if CASES[name].get("neuron", {}).get("mode") == "frequency" else 2e-5
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=tol, rtol=tol, err_msg=k)
    for k in ("active_count", "quiet_count", "alive"):
        np.testing.assert_array_equal(getattr(b.state, k), getattr(a.state, k), err_msg=k)
    assert b.state.t == a.state.t
    np.testing.assert_allclose(b.recorder.data["global_activity"], a.recorder.data["global_activity"][-3:], rtol=1e-4)


def test_apoptosis_kills_the_same_neurons():
    a, b = _pair(CASES["apoptosi"])
    for _ in range(12):
        a.step()
        b.step()
    assert not a.state.alive.all()  # il caso di test uccide davvero dei neuroni
    np.testing.assert_array_equal(b.state.alive, a.state.alive)


def test_long_run_statistics_match():
    """Su run più lunghi le traiettorie divergono (caos), ma le statistiche no."""
    a, b = _pair(CASES["membrana"])
    for _ in range(300):
        a.step()
        b.step()
    ga = np.array(a.recorder.data["mean_activity"][100:])
    gb = np.array(b.recorder.data["mean_activity"][100:])
    assert gb.mean() == pytest.approx(ga.mean(), rel=0.1)
    assert float(np.abs(b.state.w).mean()) == pytest.approx(float(np.abs(a.state.w).mean()), rel=0.05)


def test_unsupported_rules_are_rejected():
    with pytest.raises(ValueError, match="kandel"):
        Simulation(_config({"plasticity": {"kandel": {"enabled": True}}}, "mlx"))


def test_invalid_backend():
    with pytest.raises(ConfigError):
        _config({}, "gpu")


def test_external_current_matches_numpy():
    a, b = _pair(CASES["membrana"], warm=3)
    ext = np.random.default_rng(7).normal(0, 2, a.topo.shape).astype(np.float32)
    for _ in range(3):
        a.ext = b.ext = ext
        a.step()
        b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_state_edits_reach_next_step():
    """Lo stato NumPy è una vista degli array MLX: modifiche sul posto e sostituzioni contano."""
    a, b = _pair(CASES["membrana"], warm=2)
    b.step(); a.step()
    a.state.buf += 0.01; b.state.buf += 0.01           # sul posto (come la perturbazione di λ)
    a.state.w = a.state.w * 0.9; b.state.w = b.state.w * 0.9  # sostituzione (gemelli, checkpoint)
    for _ in range(2):
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(b.state, k), getattr(a.state, k), atol=2e-5, rtol=2e-5, err_msg=k)


def test_lyapunov_matches_numpy():
    """λ con i gemelli (sostituisce lo stato a ogni ciclo): stessa stima del backend NumPy."""
    from autcell.analysis.basic import lyapunov_twin
    la = lyapunov_twin(_config(CASES["membrana"], "numpy"), 150, transient=50)
    lb = lyapunov_twin(_config(CASES["membrana"], "mlx"), 150, transient=50)
    assert lb == pytest.approx(la, abs=0.03)
