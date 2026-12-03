import numpy as np

from autcell import Config, Simulation, io


def test_run_is_deterministic(small_config):
    a, b = Simulation(small_config), Simulation(small_config)
    a.run()
    b.run()
    np.testing.assert_array_equal(a.state.w, b.state.w)
    assert a.recorder.data["global_activity"] == b.recorder.data["global_activity"]


def test_recorder_shapes(small_config):
    sim = Simulation(small_config)
    sim.run()
    r = sim.recorder.to_arrays()
    assert r["global_activity"].shape == (20,)
    assert r["weight_hist"].shape == (4, 1, 21)
    assert r["weight_hist"][0].sum() == 5 * 6 * 7 * 26
    assert r["electrode_y"].shape == (20, 2)
    assert r["electrode_w"].shape == (20, 2, 26)
    np.testing.assert_array_equal(r["hist_steps"], [4, 9, 14, 19])


def test_checkpoint_resume_equals_continuous(small_config, tmp_path):
    full = Simulation(small_config)
    full.run()
    part = Simulation(small_config)
    part.run(8)
    io.save_checkpoint(part, tmp_path / "ck.npz")
    resumed = io.load_checkpoint(tmp_path / "ck.npz")
    assert resumed.state.t == 8
    resumed.run()
    np.testing.assert_array_equal(resumed.state.w, full.state.w)
    np.testing.assert_array_equal(resumed.state.buf, full.state.buf)
    assert resumed.recorder.data["global_activity"] == full.recorder.data["global_activity"]


def test_dead_neurons_are_silent_and_frozen():
    c = Config.from_dict({"grid": {"shape": [4, 4, 4]}, "run": {"steps": 10}})
    sim = Simulation(c)
    sim.state.alive[1, 1, 1] = False
    w_before = sim.state.w[:, 1, 1, 1].copy()
    sim.run()
    assert sim.state.buf[:, 1, 1, 1].max() <= 1.0
    assert np.all(sim.state.buf[:, 1, 1, 1] == 0.0)  # tutti gli slot sovrascritti con 0
    np.testing.assert_array_equal(sim.state.w[:, 1, 1, 1], w_before)


def test_isolated_network_dies_by_apoptosis():
    """Senza sinapsi l'ingresso è nullo: con soglia bassa i neuroni muoiono dopo `cycles` cicli."""
    c = Config.from_dict({
        "grid": {"shape": [3, 3, 3]},
        "init": {"weight_mean": 0.0, "theta0": 0.01},
        "neuron": {"refractory": 1.0},
        "apoptosis": {"cycles": 5},
        "run": {"steps": 12},
    })
    sim = Simulation(c)
    sim.run()
    alive = sim.recorder.data["alive"]
    assert alive[3] == 27 and alive[4] == 0
    assert sim.recorder.data["global_activity"][-1] == 0.0


def test_all_rules_and_frequency_mode_run():
    c = Config.from_dict({
        "grid": {"shape": [4, 4, 4], "levels": 2, "boundary": "open"},
        "neuron": {"mode": "frequency"},
        "plasticity": {"kandel": {"enabled": True, "every": 2}, "retro": {"enabled": True}},
        "run": {"steps": 6},
    })
    sim = Simulation(c)
    sim.run()
    assert np.all(np.isfinite(sim.state.w))
    assert np.abs(sim.state.w).max() <= 1.0


def test_weight_stats_every_skips_mean_abs_w(small_config):
    d = small_config.to_dict()
    d["run"]["weight_stats_every"] = 5
    a, b = Simulation(small_config), Simulation(Config.from_dict(d))
    a.run()
    b.run()
    wa, wb = np.array(a.recorder.data["mean_abs_w"]), np.array(b.recorder.data["mean_abs_w"])
    np.testing.assert_array_equal(wb[::5], wa[::5])
    assert np.isnan(wb[1::5]).all()
    np.testing.assert_array_equal(a.state.w, b.state.w)  # la dinamica non cambia
