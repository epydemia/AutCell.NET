import numpy as np
import pytest

from autcell.topology import Topology


@pytest.mark.parametrize("levels,K", [(1, 26), (2, 124), (3, 342)])
def test_neighbour_count_and_levels(levels, K):
    topo = Topology.build((8, 8, 8), levels)
    assert topo.K == K
    assert topo.level_of.min() == 1 and topo.level_of.max() == levels
    # numero di vicini per livello: (2l+1)^3 - (2l-1)^3
    for lvl in range(1, levels + 1):
        assert (topo.level_of == lvl).sum() == (2 * lvl + 1) ** 3 - (2 * lvl - 1) ** 3


@pytest.mark.parametrize("levels", [1, 2, 3])
def test_opposite_offset(levels):
    topo = Topology.build((8, 8, 8), levels)
    for a in range(topo.K):
        np.testing.assert_array_equal(topo.offsets[topo.opposite(a)], -topo.offsets[a])


def test_lexicographic_order():
    topo = Topology.build((4, 4, 4), 1)
    assert [tuple(d) for d in topo.offsets] == sorted(tuple(d) for d in topo.offsets)


@pytest.mark.parametrize("periodic", [True, False])
def test_shift_matches_naive(periodic):
    topo = Topology.build((4, 5, 6), 2, periodic)
    rng = np.random.default_rng(0)
    arr = rng.random((2, 4, 5, 6))
    for d in [(1, 0, 0), (-2, 1, 2), (0, -1, -2), (2, 2, 2)]:
        out = topo.shift(arr, d)
        for i, j, k in np.ndindex(4, 5, 6):
            src = (i + d[0], j + d[1], k + d[2])
            if periodic:
                src = (src[0] % 4, src[1] % 5, src[2] % 6)
                expected = arr[(slice(None), *src)]
            elif all(0 <= s < n for s, n in zip(src, (4, 5, 6))):
                expected = arr[(slice(None), *src)]
            else:
                expected = np.zeros(2)
            np.testing.assert_array_equal(out[:, i, j, k], expected)


def test_kandel_matrix():
    topo = Topology.build((4, 4, 4), 1)
    m = topo.kandel_matrix()
    assert m.shape == (26, 26)
    np.testing.assert_array_equal(np.diag(m), 0)
    np.testing.assert_allclose(m, m.T)
    a, b = 0, 1  # (-1,-1,-1) e (-1,-1,0): distanza 1
    assert m[a, b] == pytest.approx(1.0)
