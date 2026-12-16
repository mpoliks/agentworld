import numpy as np

from scripts.astra.cycle2.exposure import config, path
from scripts.astra.cycle2.ledger import ledger, score
from scripts.astra.cycle2.sweep import GRID, crossing


def test_crossing_and_plateau():
    t = np.array([[[1.0, 1.0]], [[5.0, 5.0]], [[2.0, 2.0]], [[0.8, 0.8]]])
    np.testing.assert_allclose(crossing(t, np.array([1.5, 2.0])), [0.25, np.inf])
    np.testing.assert_allclose(score(t, 0.4), score(t, 0.6))


def test_nulls():
    c = config("candidate", 70998, 1, 0)
    v, cap = path(c)
    zero = ledger(c, v, cap, depth=0)
    np.testing.assert_array_equal(score(zero, 0), score(zero, 0.6))
    for mult in (1, 3):
        t = ledger(c, v, cap, depth=6, mult=mult)
        x = np.array([score(t, a) for a in GRID])
        assert (np.diff(x[:, :, 0], axis=0) >= 0).all()
        assert (np.diff(x[:, :, 1], axis=0) <= 0).all()
        assert (np.diff(x[:, :, 2], axis=0) == 0).all()
        np.testing.assert_allclose(x[0, :, 0], x[0, :, 2])
        assert (x[0, :, 0] < score(zero, 0)[:, 0]).all()
