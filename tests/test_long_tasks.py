"""Compiti di tempi lunghi: accumulo, memoria di lavoro, ritmo, contesto nascosto."""
import numpy as np
import pytest

from autcell import Simulation
from autcell.analysis.long_tasks import (channel_masks, clicks, context, cues, drive_channels, rhythm,
                                         score_accumulation, score_context, score_rhythm, score_rhythm_v2,
                                         score_working_memory, window_sum, sequence_order,
                                         score_sequence_order, second_order, score_second_order)


def _noise(T, n=40, seed=9):
    return np.random.default_rng(seed).standard_normal((T, n))


def test_channel_masks_are_disjoint_with_right_sizes():
    ms = channel_masks((10, 10, 10), (0.2, 0.05, 0.05), 0, signed=(True, False, False))
    sel = [m != 0 for m in ms]
    assert [int(s.sum()) for s in sel] == [200, 50, 50]
    assert not (sel[0] & sel[1]).any() and not (sel[1] & sel[2]).any()
    assert set(np.unique(ms[0][sel[0]])) == {-1.0, 1.0} and set(np.unique(ms[1][sel[1]])) == {1.0}
    with pytest.raises(ValueError):
        channel_masks((4, 4, 4), (0.7, 0.5), 0)


def test_balanced_accuracy_of_constant_guess_is_chance():
    from autcell.analysis.long_tasks import balanced_acc
    true = np.array([0] * 90 + [1] * 10)
    assert balanced_acc(np.zeros(100), true) == 0.5
    assert balanced_acc(true, true) == 1.0


def test_window_sum():
    x = np.array([1, 0, 2, 0, 0, 3], float)
    assert window_sum(x, 2).tolist() == [1, 1, 2, 2, 0, 3]


def test_accumulation_ideal_vs_noise():
    T = 6000; U = clicks(T, np.random.default_rng(0)); d = U[:, 1] - U[:, 0]
    windows = (25, 100)
    ideal = np.stack([window_sum(d, W) for W in windows], axis=1)
    r = score_accumulation(ideal, U, 200, windows=windows)
    assert r["acc_r2"][100] > 0.99 and r["acc_sign"][100] > 0.99
    r = score_accumulation(_noise(T), U, 200, windows=windows)
    assert r["acc_r2"][100] < 0.05 and abs(r["acc_sign"][100] - 0.5) < 0.1


def test_working_memory_ideal_vs_noise():
    T = 30000; U, label, since = cues(T, np.random.default_rng(1))
    assert U.sum() == pytest.approx(5 * (since == 0).sum(), abs=5)
    ideal = np.eye(4)[np.maximum(label, 0)] + 0.1 * _noise(T, 4)
    r = score_working_memory(ideal, label, since, 500)
    assert r["wm_acc"] > 0.99
    r = score_working_memory(_noise(T), label, since, 500)
    assert abs(r["wm_acc"] - 0.25) < 0.1


def test_rhythm_ideal_vs_noise():
    T = 12000; U, phase, part = rhythm(T, 60, np.random.default_rng(2))
    assert set(np.unique(part)) == {0, 1, 2}
    ideal = np.stack([np.sin(phase), np.cos(phase)], axis=1) + 0.05 * _noise(T, 2)
    r = score_rhythm(ideal, phase, part, 500)
    assert r["rhythm_R_on"] > 0.95 and r["rhythm_R_off"] > 0.95
    r = score_rhythm(_noise(T), phase, part, 500)
    assert r["rhythm_R_off"] < 0.3


def test_rhythm_v2_oscillator_passes_clocks_fail():
    """Calibrazione della v2 (esperimento 36): un oscillatore vero passa; un orologio del tempo
    trascorso dall'ultimo battito (cellule del tempo), piccolo o grande, no; il rumore no."""
    T, P, n = 13200, 60, 200
    U, phase, part = rhythm(T, P, np.random.default_rng(1003))
    since = np.zeros(T); last = -10**6
    for t in range(T):
        last = t if U[t, 0] > 0 else last
        since[t] = t - last
    rng = np.random.default_rng(0)
    osc = 0.3 + 0.02 * np.cos(phase[:, None] + rng.uniform(0, 2 * np.pi, n))
    c, w, sg = rng.uniform(0, 260, n), rng.uniform(5, 30, n), rng.choice([-1, 1], n)
    clock = lambda A: 0.3 + A * sg * np.tanh((since[:, None] - c) / w)
    r = score_rhythm_v2(osc, phase, part, 2000)
    assert r["rhythm_R_off_v2"] > 0.8 and r["rhythm_R_on_v2"] > 0.95
    for A in (1e-3, 0.05):
        assert score_rhythm(clock(A), phase, part, 2000)["rhythm_R_off"] > 0.9      # la v1 ci casca
        assert score_rhythm_v2(clock(A), phase, part, 2000)["rhythm_R_off_v2"] < 0.15
    assert score_rhythm_v2(0.3 + 0.05 * rng.standard_normal((T, n)), phase, part, 2000)["rhythm_R_off_v2"] < 0.1


def test_context_ideal_vs_noise():
    T = 20000; U, regime, since = context(T, np.random.default_rng(3))
    lo, hi = U[regime == 0].mean(), U[regime == 1].mean()
    assert lo == pytest.approx(0.01, abs=0.005) and hi == pytest.approx(0.03, abs=0.007)
    r = score_context(regime[:, None] + 0.1 * _noise(T, 1), regime, since, 500)
    assert r["ctx_acc"] > 0.99
    assert abs(score_context(_noise(T), regime, since, 500)["ctx_acc"] - 0.5) < 0.1


def test_drive_channels_shapes_and_input(small_config):
    sim = Simulation(small_config)
    shape = sim.topo.shape
    ms = channel_masks(shape, (0.2, 0.1), 0, signed=(True, False))
    quiet = np.flatnonzero((ms[0] == 0) & (ms[1] == 0)).ravel()
    pick = quiet[:20]
    U = np.zeros((30, 2), np.float32); U[5:8, 1] = 1.0
    states, mq = drive_channels(sim, U, ms, (1.0, 5.0), pick, quiet)
    assert states.shape == (30, 20) and mq.shape == (30,) and sim.ext is None
    assert np.all(np.isfinite(states))


def test_sequence_order_ideal_vs_noise():
    T = 30000; U, order, part, since = sequence_order(T, np.random.default_rng(4), step=10)
    v = part == 1
    assert (np.sort(order[v], axis=1) == np.arange(4)).all()        # ogni prova: tutti i simboli
    assert U.sum() == pytest.approx(4 * 5 * (since == 0).sum(), abs=20)  # 4 simboli × 5 cicli per prova
    ideal = np.concatenate([np.eye(4)[np.maximum(order[:, k], 0)] for k in range(4)], axis=1) + 0.1 * _noise(T, 16)
    r = score_sequence_order(ideal, order, part, since, 500)
    assert r["ord_acc"] > 0.99
    # sapere solo quali simboli sono arrivati (sempre tutti e 4) non serve
    r = score_sequence_order(_noise(T), order, part, since, 500)
    assert abs(r["ord_acc"] - 0.25) < 0.1


def test_second_order_ideal_first_order_and_noise():
    T = 30000; U, nxt, cur, since, amb = second_order(T, np.random.default_rng(5))
    assert set(np.unique(cur[amb])) == {0}                             # ambiguo solo dopo A
    assert set(np.unique(nxt[amb])) == {1, 2}
    r = score_second_order(np.eye(3)[nxt] + 0.1 * _noise(T, 3), nxt, since, amb, 500)
    assert r["seq2_acc"] > 0.99 and r["seq_next_acc"] > 0.99
    # un lettore che vede solo il simbolo corrente (memoria di primo ordine) resta al caso dopo A
    r = score_second_order(np.eye(3)[cur] + 0.1 * _noise(T, 3), nxt, since, amb, 500)
    assert abs(r["seq2_acc"] - 0.5) < 0.1 and r["seq_next_acc"] > 0.6
    r = score_second_order(_noise(T), nxt, since, amb, 500)
    assert abs(r["seq2_acc"] - 0.5) < 0.1
