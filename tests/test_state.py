import numpy as np
import pytest

from autcell import Config
from autcell.state import init_state
from autcell.topology import Topology


def make(sign_mode, boundary="periodic", seed=0, shape=(8, 8, 8), levels=1):
    c = Config.from_dict({
        "grid": {"shape": list(shape), "levels": levels, "boundary": boundary},
        "init": {"seed": seed, "sign_mode": sign_mode, "inhibitory_fraction": 0.3},
    })
    topo = Topology.build(c.grid.shape, levels, boundary == "periodic")
    return c, topo, init_state(c, topo)


@pytest.mark.parametrize("sign_mode", ["neuron", "synapse"])
def test_weight_range_and_inhibitory_fraction(sign_mode):
    c, topo, s = make(sign_mode, shape=(12, 12, 12))
    mag = np.abs(s.w)
    assert mag.min() >= 0.25 - 1e-6 and mag.max() <= 0.75 + 1e-6
    assert (s.w < 0).mean() == pytest.approx(0.3, abs=0.03)
    assert s.buf.shape == (2, 12, 12, 12) and 0 <= s.buf.min() and s.buf.max() < 1


def test_dale_principle():
    """Con sign_mode='neuron' tutte le sinapsi efferenti di un neurone hanno lo stesso segno."""
    c, topo, s = make("neuron", shape=(5, 6, 7))
    n0, n1, n2 = topo.shape
    for j in np.ndindex(topo.shape):
        signs = set()
        for a, d in enumerate(topo.offsets):
            post = ((j[0] - d[0]) % n0, (j[1] - d[1]) % n1, (j[2] - d[2]) % n2)
            signs.add(np.sign(s.w[(a, *post)]))
        assert len(signs) == 1


def test_open_boundary_has_no_outside_synapses():
    c, topo, s = make("synapse", boundary="open", shape=(4, 4, 4))
    a = next(a for a, d in enumerate(topo.offsets) if tuple(d) == (-1, 0, 0))
    assert np.all(s.w[a, 0] == 0)
    assert np.all(s.w[a, 1:] != 0)


def test_seed_determinism():
    _, _, s1 = make("neuron", seed=5)
    _, _, s2 = make("neuron", seed=5)
    _, _, s3 = make("neuron", seed=6)
    np.testing.assert_array_equal(s1.w, s2.w)
    assert not np.array_equal(s1.w, s3.w)
