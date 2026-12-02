import numpy as np
import pytest

from autcell import dynamics
from autcell.config import ApoptosisConfig, NeuronConfig
from autcell.topology import Topology


def test_presynaptic_delays():
    """p[a, i](t) = y(i + d_a, t − level_a)."""
    topo = Topology.build((6, 6, 6), 2)
    L = 3
    rng = np.random.default_rng(1)
    buf = rng.random((L, 6, 6, 6)).astype(np.float32)
    t = 7
    p = dynamics.presynaptic(topo, buf, t)
    for a in [0, 10, 61, 123]:
        d, lvl = topo.offsets[a], topo.level_of[a]
        for i in [(0, 0, 0), (2, 5, 3)]:
            src = tuple((np.array(i) + d) % 6)
            assert p[(a, *i)] == buf[((t - lvl) % L, *src)]


def test_signal_arrives_after_distance_cycles():
    """Un impulso viaggia di una cella per ciclo: arriva al vicino a distanza 2 dopo 2 cicli."""
    from autcell import Config, Simulation

    c = Config.from_dict({"grid": {"shape": [7, 7, 7], "levels": 2},
                          "apoptosis": {"cycles": 0}, "plasticity": {"hebb": {"enabled": False}}})
    sim = Simulation(c)
    sim.state.buf[:] = 0.0
    sim.state.buf[0, 3, 3, 3] = 1.0  # y(t=0) in (3,3,3): slot 0
    sim.state.t = 1
    p1 = dynamics.presynaptic(sim.topo, sim.state.buf, 1)
    p2 = dynamics.presynaptic(sim.topo, sim.state.buf, 2)
    a_near = next(a for a, d in enumerate(sim.topo.offsets) if tuple(d) == (1, 0, 0))
    a_far = next(a for a, d in enumerate(sim.topo.offsets) if tuple(d) == (2, 0, 0))
    # il vicino a distanza 1 (2,3,3) lo vede al ciclo 1, quello a distanza 2 (1,3,3) al ciclo 2
    assert p1[a_near, 2, 3, 3] == 1.0 and p1[a_far, 1, 3, 3] == 0.0
    assert p2[a_far, 1, 3, 3] == 1.0


def test_activation_formula():
    cfg = NeuronConfig(gain=2.0, slope=0.5)
    w = np.array([[[[0.5]]], [[[-0.25]]]], dtype=np.float32)
    u = np.array([[[[1.0]]], [[[0.8]]]], dtype=np.float32)
    theta = np.array([[[0.1]]], dtype=np.float32)
    net, y = dynamics.activation(w, u, theta, cfg)
    expected_net = 2.0 * (0.5 - 0.2)
    assert net[0, 0, 0] == pytest.approx(expected_net)
    assert y[0, 0, 0] == pytest.approx(1 / (1 + np.exp(-(expected_net - 0.1) / 0.5)), rel=1e-6)


def test_frequency_input():
    topo = Topology.build((3, 3, 3), 1)
    p = np.full((26, 3, 3, 3), 0.5, np.float32)
    counts = np.full((26, 3, 3, 3), 2, np.int32)
    u = dynamics.effective_input(topo, p, NeuronConfig(mode="frequency"), counts)
    # 0.5·cos(2π·0.5·2 + 1·2π/1) = 0.5
    np.testing.assert_allclose(u, 0.5, atol=1e-6)


def test_threshold_is_homeostatic():
    cfg = NeuronConfig(refractory=3.0, spike_level=0.9)
    theta = np.array([0.5], np.float32)
    # stazionaria per y = 0.9/3
    assert dynamics.update_threshold(theta, np.array([0.3], np.float32), cfg, 0.1)[0] == pytest.approx(0.5)
    assert dynamics.update_threshold(theta, np.array([0.9], np.float32), cfg, 0.1)[0] > 0.5
    assert dynamics.update_threshold(theta, np.array([0.0], np.float32), cfg, 0.1)[0] < 0.5
    # limite inferiore
    assert dynamics.update_threshold(np.array([0.0], np.float32), np.array([0.0], np.float32), cfg, 0.1)[0] == cfg.theta_min


def test_additive_threshold_relaxes_to_theta0():
    cfg = NeuronConfig(threshold_rule="additive", refractory=2.0)
    theta = np.array([0.5], np.float32)
    for _ in range(100):
        theta = dynamics.update_threshold(theta, np.array([0.0], np.float32), cfg, 0.1)
    assert theta[0] == pytest.approx(0.1, abs=1e-4)


def test_apoptosis_counter():
    cfg = ApoptosisConfig(cycles=3)
    net = np.array([0.5, 0.5, 5.0], np.float32)
    theta = np.array([0.01, 0.5, 0.01], np.float32)
    count = np.zeros(3, np.int32)
    for i in range(3):
        count, dying = dynamics.apoptosis_step(net, theta, count, cfg)
        assert list(dying) == [i == 2, False, False]
    assert list(count) == [3, 0, 0]
