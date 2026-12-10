"""Popolazioni nella configurazione (§5.1): rifanno la classe Mista delle prove 31–37."""
import numpy as np
import pytest

from autcell import Config, ConfigError, Simulation
from autcell.dynamics import alpha_map

# geni della baseline 6 (prova 37, gk cb5bc76a56)
FAST = dict(gain=3.8820829500620544, inh=0.5791230733059838, alpha=0.9785664882180493,
            ratio=0.6833462725937924, eta=0.6354398976205279, long=3)
SLOW = dict(gain=4.768564383554223, inh=0.5480797865383373, eta=0.5786900782991263)
SHAPE = [12, 10, 10]


def _base(**over):
    d = {"grid": {"shape": SHAPE, "long_range": 5, "long_min": 3, "long_max": 4, "delay_jitter": 3},
         "init": {"seed": 4, "excitatory_inhibitory": [0.4519, 0.5481], "sign_mode": "neuron"},
         "neuron": {"gain": 4.7686, "threshold_rate": 0.5787, "membrane_alpha": 0.5222, "membrane_alpha_min": 0.0416,
                    "slope": 3.27, "refractory": 2.61},
         "run": {"steps": 10}}
    for k, v in over.items():
        d.setdefault(k, {}).update(v) if isinstance(v, dict) else d.__setitem__(k, v)
    return d


def _mista(cfg, kind, frac):
    """La costruzione di popolazioni.Mista (prova 31), copiata qui come riferimento."""
    sim = Simulation(cfg)
    shape, seed = sim.topo.shape, cfg.init.seed
    if kind == "moduli":
        f = np.zeros(shape, bool); f[: int(round(frac * shape[0]))] = True
    else:
        rng0 = np.random.default_rng([int(seed), 0xB0B]); n = int(np.prod(shape))
        f = np.zeros(n, bool); f[rng0.permutation(n)[: int(round(frac * n))]] = True; f = f.reshape(shape)
    rng = np.random.default_rng([int(seed), 0xB0B, 1])
    sim.gain_map = np.where(f, FAST["gain"], SLOW["gain"]).astype(np.float32)
    sim.th_rate_map = np.where(f, FAST["eta"], SLOW["eta"]).astype(np.float32)
    amin = FAST["alpha"] * FAST["ratio"]
    a_f = np.exp(rng.uniform(np.log(amin), np.log(FAST["alpha"]), shape))
    sim.alpha = np.where(f, a_f, sim.alpha).astype(np.float32)
    w, t = sim.state.w, sim.topo
    r = np.where(f, FAST["inh"], SLOW["inh"])
    sign = np.where(rng.random(shape) < r, -1.0, 1.0).astype(np.float32)
    for a, d in enumerate(t.offsets):
        w[a] = np.abs(w[a]) * t.shift(sign, d)
    for a in range(t.n_local + FAST["long"], t.K):
        w[a][f] = 0.0
    amp = (sim.gain_map / np.float32(cfg.neuron.gain)).astype(np.float32)
    return sim, amp


def _pops(kind, frac):
    fast = dict(gain=FAST["gain"], threshold_rate=FAST["eta"], membrane_alpha=FAST["alpha"],
                membrane_alpha_min=FAST["alpha"] * FAST["ratio"], inhibitory_fraction=FAST["inh"],
                long_range=FAST["long"], input_scale="gain")
    slow = dict(gain=SLOW["gain"], threshold_rate=SLOW["eta"], inhibitory_fraction=SLOW["inh"], input_scale="gain")
    if kind == "moduli":
        return [dict(name="veloce", region="slab", start=0.0, stop=frac, **fast),
                dict(name="lenta", region="slab", start=frac, stop=1.0, **slow)]
    return [dict(name="lenta", region="slab", start=0.0, stop=1.0, **slow),
            dict(name="veloce", region="random", fraction=frac, **fast)]


@pytest.mark.parametrize("kind,frac", [("moduli", 0.5), ("moduli", 0.25), ("mista", 0.5)])
def test_config_reproduces_mista_bit_for_bit(kind, frac):
    ref, amp = _mista(Config.from_dict(_base()), kind, frac)
    sim = Simulation(Config.from_dict(_base(populations=_pops(kind, frac))))
    np.testing.assert_array_equal(sim.gain_map, ref.gain_map)
    np.testing.assert_array_equal(sim.th_rate_map, ref.th_rate_map)
    np.testing.assert_array_equal(sim.alpha, ref.alpha)
    np.testing.assert_array_equal(sim.input_scale, amp)
    np.testing.assert_array_equal(sim.state.w, ref.state.w)
    rng = np.random.default_rng(0)
    for _ in range(6):
        e = rng.uniform(-1, 1, sim.topo.shape).astype(np.float32)
        sim.ext = e; ref.ext = e * amp
        sim.step(); ref.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_array_equal(getattr(sim.state, k), getattr(ref.state, k))


def test_no_populations_unchanged():
    a, b = Simulation(Config.from_dict(_base())), Simulation(Config.from_dict(_base(populations=[])))
    assert a.populations is None and a.gain_map is None and a.input_scale is None
    a.run(4); b.run(4)
    np.testing.assert_array_equal(a.state.w, b.state.w)


def test_interneurons_are_inhibitory_with_own_dynamics():
    pops = [dict(name="interneuroni", region="random", fraction=0.2, sign="inhibitory", gain=8.0,
                 membrane_alpha=1.0)]
    cfg = Config.from_dict(_base(init={"excitatory_inhibitory": [1.0, 0.0]}, populations=pops))
    sim = Simulation(cfg)
    idx = sim.populations.index
    assert abs((idx == 0).mean() - 0.2) < 0.01
    # segno del presinaptico: la sinapsi a del neurone n viene da n + d_a; con Dale il segno è del presinaptico
    t = sim.topo
    for a, d in enumerate(t.offsets[: t.n_local]):
        src_inh = t.shift((idx == 0).astype(np.float32), d) > 0.5
        w = sim.state.w[a]
        assert (w[src_inh] <= 0).all() and (w[~src_inh] >= 0).all()
    assert np.allclose(sim.gain_map[idx == 0], 8.0) and np.allclose(sim.gain_map[idx == -1], 4.7686)
    assert np.allclose(sim.alpha[idx == 0], 1.0)


def test_gradient_interpolates_along_axis():
    pops = [dict(name="gradiente", region="gradient", axis=0, gain=2.0, membrane_alpha=0.9, membrane_alpha_min=0.5)]
    sim = Simulation(Config.from_dict(_base(populations=pops)))
    g = sim.gain_map
    np.testing.assert_allclose(g[0], 4.7686, rtol=1e-6)
    np.testing.assert_allclose(g[-1], 2.0, rtol=1e-6)
    assert (np.diff(g.mean(axis=(1, 2))) < 0).all()
    a = sim.alpha
    assert a[-1].min() >= 0.5 - 1e-6 and a[0].max() <= 0.5222 + 1e-6
    assert a[-1].mean() > a[0].mean()


def test_long_range_cut_and_toml_roundtrip(tmp_path):
    pops = _pops("moduli", 0.5)
    sim = Simulation(Config.from_dict(_base(populations=pops)))
    t, f = sim.topo, sim.populations.index == 0
    for a in range(t.n_local + 3, t.K):
        assert (sim.state.w[a][f] == 0).all()
    assert (sim.state.w[t.n_local][f] != 0).any()
    toml = "\n".join(["[grid]", "shape = [12, 10, 10]", "", "[[populations]]", 'name = "veloce"', "stop = 0.5",
                      "gain = 3.0", 'input_scale = "gain"', "", "[[populations]]", 'region = "random"',
                      "fraction = 0.1", 'sign = "inhibitory"'])
    p = tmp_path / "c.toml"; p.write_text(toml)
    c = Config.load(p)
    assert c.populations[0].gain == 3.0 and c.populations[1].sign == "inhibitory"


@pytest.mark.parametrize("bad", [dict(region="cubo"), dict(start=0.6, stop=0.5), dict(sign="boh"),
                                 dict(long_range=9), dict(membrane_alpha_min=0.1), dict(gain=-1.0),
                                 dict(sign="inhibitory", inhibitory_fraction=0.3), dict(input_scale="doppio"),
                                 dict(colore="blu")])
def test_validation(bad):
    with pytest.raises(ConfigError):
        Config.from_dict(_base(populations=[dict(name="x", **bad)]))


def test_numba_matches_numpy_with_populations():
    pytest.importorskip("numba")
    d = _base(populations=_pops("moduli", 0.5))
    a = Simulation(Config.from_dict(d))
    d["run"]["backend"] = "numba"
    b = Simulation(Config.from_dict(d))
    np.testing.assert_array_equal(a.state.w, b.state.w)
    e = np.random.default_rng(1).uniform(-1, 1, a.topo.shape).astype(np.float32)
    for _ in range(4):
        a.ext = e; b.ext = e
        a.step(); b.step()
    for k in ("buf", "theta", "w", "v"):
        np.testing.assert_allclose(getattr(a.state, k), getattr(b.state, k), atol=2e-5, rtol=2e-5)


def test_jax_batch_builds_populations_from_config():
    pytest.importorskip("jax")
    from autcell.jax_batch import BatchSimulation
    cfgs = [Config.from_dict(_base(populations=_pops("moduli", 0.5))),
            Config.from_dict(_base(init={"seed": 5}, populations=_pops("mista", 0.25)))]
    sims = [Simulation(c) for c in cfgs]
    bs = BatchSimulation(cfgs)
    e = np.random.default_rng(2).uniform(-1, 1, (2, *sims[0].topo.shape)).astype(np.float32)
    for _ in range(4):
        bs.step(e)
        for i, s in enumerate(sims):
            s.ext = e[i]; s.step()
    for i, s in enumerate(sims):
        st = bs.state(i)
        for k in ("buf", "theta", "w", "v"):
            np.testing.assert_allclose(getattr(st, k), getattr(s.state, k), atol=2e-5, rtol=2e-5)
