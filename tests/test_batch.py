"""BatchSimulation (più reti insieme, MLX e JAX) deve fare, rete per rete, il modello NumPy."""
import importlib

import numpy as np
import pytest

from autcell import Config, Simulation
from autcell.analysis.long_tasks import channel_masks, drive_channels


@pytest.fixture(params=["mlx", "jax"])
def BatchSimulation(request):
    """La classe BatchSimulation di ciascun backend; si salta se il pacchetto manca."""
    pytest.importorskip(request.param)
    return importlib.import_module(f"autcell.{request.param}_batch").BatchSimulation

SHAPE = [7, 8, 9]


def _config(seed, **extra):
    d = {"grid": {"shape": SHAPE}, "init": {"seed": seed}, "run": {"steps": 20}}
    for k, v in extra.items():
        d.setdefault(k, {}).update(v)
    return Config.from_dict(d)


# reti diverse nello stesso batch: seme, guadagno, α (anche eterogeneo), η, λ, Hebb
MIXED = [
    _config(1),
    _config(2, neuron={"gain": 6.0, "membrane_alpha": 0.9, "membrane_alpha_min": 0.05}),
    _config(3, neuron={"threshold_rate": 0.5, "threshold_leak": 0.01, "membrane_alpha": 0.5}),
    _config(4, neuron={"gain": 18.0, "slope": 3.27, "refractory": 2.61, "membrane_alpha": 0.35},
            init={"excitatory_inhibitory": [0.35, 0.65]}, plasticity={"hebb": {"rate": 0.02}}),
]

STRUCT = {
    "frequenza_2livelli": dict(neuron={"mode": "frequency"}, grid={"levels": 2}),
    "additiva_aperta": dict(neuron={"threshold_rule": "additive", "membrane_alpha": 0.5},
                            grid={"boundary": "open"}, plasticity={"hebb": {"every": 3}}),
    "apoptosi": dict(neuron={"gain": 1.0}, apoptosis={"cycles": 3, "net_level": 50.0, "theta_level": 5.0}),
    "senza_preserve_sign": dict(plasticity={"preserve_sign": False}),
    "senza_hebb": dict(plasticity={"hebb": {"enabled": False}}),
    "ritardi_unitari": dict(grid={"levels": 2, "delays": "unit"}),
    "rumore_gauss": dict(neuron={"noise_sigma": 0.5, "membrane_alpha": 0.5}),
    "rumore_poisson": dict(neuron={"noise": "poisson", "noise_sigma": 2.0, "noise_rate": 0.05}),
}


def _compare(bs, sims, tol=2e-5):
    for b, s in enumerate(sims):
        st = bs.state(b)
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=tol, rtol=tol, err_msg=f"{b} {k}")
        for k in ("active_count", "quiet_count", "alive"):
            np.testing.assert_array_equal(getattr(st, k), getattr(s.state, k), err_msg=f"{b} {k}")
        assert st.t == s.state.t


def test_mixed_batch_matches_numpy(BatchSimulation):
    sims = [Simulation(c) for c in MIXED]
    bs = BatchSimulation(MIXED)
    for _ in range(4):
        m = bs.step()
        for s in sims:
            s.step()
    _compare(bs, sims)
    np.testing.assert_allclose(m, [s.state.last_activity.mean() for s in sims], rtol=1e-4)


@pytest.mark.parametrize("name", list(STRUCT))
def test_structures_match_numpy(BatchSimulation, name):
    if name.startswith("rumore") and BatchSimulation.__module__.endswith("mlx_batch"):
        pytest.skip("rumore intrinseco non ancora in mlx_batch")
    cfgs = [_config(seed, **STRUCT[name]) for seed in (5, 6)]
    sims = [Simulation(c) for c in cfgs]
    for s in sims:   # parte da uno stato già avviato, passato al batch
        for _ in range(3):
            s.step()
    bs = BatchSimulation(cfgs, [s.state.copy() for s in sims])
    for _ in range(4):
        bs.step()
        for s in sims:
            s.step()
    tol = 2e-3 if name.startswith("frequenza") else 2e-5
    _compare(bs, sims, tol)


def test_run_with_channels_matches_drive_channels(BatchSimulation):
    """Ingresso a canali, letture e media dei quieti: come drive_channels, a blocchi."""
    rng = np.random.default_rng(0)
    T = 23
    U = np.stack([rng.uniform(-1, 1, T), (rng.random(T) < 0.2)], axis=1).astype(np.float32)
    masks = channel_masks(tuple(SHAPE), [0.2, 0.05], seed=3, signed=[True, False])
    amps = [2.0, 1.0]
    N = int(np.prod(SHAPE))
    pick = rng.permutation(N)[:40]
    quiet = np.flatnonzero((masks[0] == 0) & (masks[1] == 0))[:100]
    cfgs = MIXED[:3]
    ref = [drive_channels(Simulation(c), U, masks, amps, pick, quiet) for c in cfgs]
    bs = BatchSimulation(cfgs)
    out = bs.run(T, U, masks, amps, pick=pick, quiet=quiet, chunk=7)
    assert out["states"].shape == (3, T, 40) and out["mean_q"].shape == (3, T) and out["mean"].shape == (3, T)
    for b, (states, mean_q) in enumerate(ref):
        np.testing.assert_allclose(out["states"][b], states, atol=1e-4)
        np.testing.assert_allclose(out["mean_q"][b], mean_q, atol=1e-5)
    assert bs.t == T


def test_per_network_inputs_and_masks(BatchSimulation):
    """Ingresso e maschere diversi per rete (B × C × N): come due drive_channels separati."""
    rng = np.random.default_rng(1)
    T, N = 12, int(np.prod(SHAPE))
    U = rng.uniform(-1, 1, (T, 2, 1)).astype(np.float32)
    M = np.stack([np.stack(channel_masks(tuple(SHAPE), [0.3], seed=s, signed=[True])).reshape(1, N) for s in (1, 2)])
    pick = np.arange(0, N, 11)
    cfgs = MIXED[:2]
    bs = BatchSimulation(cfgs)
    out = bs.run(T, U, M, [1.5], pick=pick, chunk=5)
    for b, c in enumerate(cfgs):
        states, _ = drive_channels(Simulation(c), U[:, b], [M[b, 0].reshape(SHAPE)], [1.5], pick, pick[:3])
        np.testing.assert_allclose(out["states"][b], states, atol=1e-4)


def test_run_without_input_equals_steps(BatchSimulation):
    a, b = BatchSimulation(MIXED[:2]), BatchSimulation(MIXED[:2])
    for _ in range(9):
        a.step()
    b.run(9, chunk=4)
    for i in range(2):
        np.testing.assert_array_equal(a.state(i).buf, b.state(i).buf)


def test_incompatible_configs_rejected(BatchSimulation):
    with pytest.raises(ValueError, match="levels"):
        BatchSimulation([_config(1), _config(2, grid={"levels": 2})])
    with pytest.raises(ValueError, match="kandel"):
        BatchSimulation([_config(1, plasticity={"kandel": {"enabled": True}})])


# --- MLX e JAX: ritardi eterogenei, mappe per neurone, reti costruite a mano ---------------------

@pytest.fixture(params=["mlx", "jax"])
def MLXBatch(request):
    """Funzioni dell'esperimento 36 (prima solo MLX, ora anche JAX)."""
    pytest.importorskip(request.param)
    return importlib.import_module(f"autcell.{request.param}_batch").BatchSimulation


@pytest.mark.parametrize("grid", [{"delay_jitter": 3},
                                  {"delay_jitter": 2, "long_range": 3, "long_min": 2, "long_max": 3}])
def test_mlx_delay_jitter_matches_numpy(MLXBatch, grid):
    cfgs = [_config(seed, grid=dict(grid, delay_seed=1)) for seed in (5, 6)]
    sims = [Simulation(c) for c in cfgs]
    bs = MLXBatch(cfgs)
    for _ in range(8):
        bs.step()
        for s in sims:
            s.step()
    _compare(bs, sims)


def test_mlx_jitter_seeds_must_match(MLXBatch):
    with pytest.raises(ValueError, match="delay_jitter"):
        MLXBatch([_config(1, grid={"delay_jitter": 2}), _config(2, grid={"delay_jitter": 2, "delay_seed": 9})])


def test_mlx_from_simulations_with_maps_matches_numpy(MLXBatch):
    """Due popolazioni a mano (guadagno, η, α per neurone, pesi cambiati), con ingresso a canali
    scalato per neurone nelle maschere: come drive_channels sulle simulazioni NumPy."""
    rng = np.random.default_rng(4)
    cfgs = [MIXED[1], MIXED[2]]
    sims = []
    for c in cfgs:
        s = Simulation(c)
        half = np.zeros(s.topo.shape, bool); half[:3] = True
        s.gain_map = np.where(half, 2.5, c.neuron.gain).astype(np.float32)
        s.th_rate_map = np.where(half, 0.3, c.neuron.threshold_rate).astype(np.float32)
        s.alpha = rng.uniform(0.1, 1, s.topo.shape).astype(np.float32)
        s.state.w[-1][half] = 0.0
        sims.append(s)
    bs = MLXBatch.from_simulations(sims)
    T, N = 15, int(np.prod(SHAPE))
    U = rng.uniform(-1, 1, (T, 1)).astype(np.float32)
    m = channel_masks(tuple(SHAPE), [0.3], seed=2, signed=[True])[0]
    scale = [s.gain_map / np.float32(s.config.neuron.gain) for s in sims]
    M = np.stack([(m * sc).reshape(1, N) for sc in scale])
    pick = np.arange(0, N, 7)
    out = bs.run(T, U, M, [1.2], pick=pick, chunk=4)
    for b, s in enumerate(sims):
        states, _ = drive_channels(s, U, [m * scale[b]], [1.2], pick, pick[:3])
        np.testing.assert_allclose(out["states"][b], states, atol=1e-4)
    _compare(bs, sims, 1e-4)
