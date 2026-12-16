import numpy as np
import pytest

from engine.core.world import World
from scripts.astra.cycle2.exposure import accounts, config, path
from scripts.astra.cycle2.ledger import ledger, score


@pytest.mark.parametrize("reps", [1, 2, 4])
def test_enumerated(reps):
    # Three agents with masses 1,2,3. Directed counts yield unequal sampling.
    # A->B twice, B->C once (rejected), C->A three times.
    edges = np.repeat([[0, 1], [1, 2], [2, 0]], [2, 1, 3], axis=0)
    edges = np.tile(edges, (reps, 1))
    w = np.array([1.0, 2.0, 3.0]) / reps
    b = w[edges].prod(axis=1) / 6
    y = np.array([6, 0, 2])[edges[:, 0]]
    out = accounts(np.dot(b, y), y.sum(), b.sum(), len(y), 6)
    # sum b*y=(24+18)/6, sum b=19/6, sum y=18
    np.testing.assert_allclose(out, [7 / reps, 6 * 42 / 19, 18])
    np.testing.assert_allclose(accounts(b.sum(), len(y), b.sum(), len(y), 6)[1:], 6)


@pytest.mark.parametrize("name", ["candidate", "paradise", "cathedral"])
@pytest.mark.parametrize("graph", [0, 1])
def test_world(name, graph):
    c = config(name, 70999, 1, graph)
    vals, cap = path(c)
    result = score(ledger(c, vals, cap), c.topology.base_variance_absorption)
    w = World.build(c)
    w.run(progress=False)
    m = w.metrics.history.steps[-1]
    np.testing.assert_allclose(
        result[0, :2],
        [m.real_welfare_cumulative / c.population.n_humans_real, m.exo_baroque_index],
        rtol=1e-10,
    )
    np.testing.assert_allclose(
        result[0, 2],
        (m.real_welfare_cumulative - m.real_welfare_from_intermediation_cumulative)
        / c.population.n_humans_real,
        rtol=1e-10,
    )


def test_complete_directed_markets():
    # All six directed trades, then all ordered two-draw histories under two laws.
    from itertools import permutations, product

    pairs = list(permutations(range(3), 2))
    masses = [1, 2, 3]
    b = np.array([masses[a] * masses[b] / 6 for a, b in pairs])
    y = np.array([6, 0, 2, 0, 3, 7])
    for q in (np.ones(6) / 6, np.array([2, 1, 1, 2, 4, 2]) / 12):
        expected = np.zeros(3)
        for i, j in product(range(6), repeat=2):
            expected += (
                q[i]
                * q[j]
                * accounts(b[i] * y[i] + b[j] * y[j], float(y[i] + y[j]), b[i] + b[j], 2, 6)
            )
        np.testing.assert_allclose(expected[[0, 2]], [2 * np.dot(q, b * y), 6 * np.dot(q, y)])
        # Ratio normalization fixes exposure but does not remove ratio bias.
        assert not np.isclose(expected[1], 6 * np.dot(q, b * y) / np.dot(q, b))
