import numpy as np

from .run import advance, evaluate, initial, project, tape


def test_quality():
    p, q = initial([928000, 928001])
    assert len(set(q[0, :, 3])) == 8
    for draws in (6, 24):
        scene = tape([np.random.default_rng(s) for s in (928000, 928001)], draws)
        for need in [1, 2]:
            a, b = project.play(p, scene, "team", need=need)
            c, d = project.play(q, scene, "team", need=need)
            assert np.array_equal(a, c) and np.array_equal(b, d)
        for arm in ("uniform", "individual", "fee", "risk", "prize"):
            _, m = evaluate(p, arm, scene, np.ones((2, 24), bool), np.zeros((2, 24)))
            expected = {"fee": 0.5, "risk": 3.5, "prize": 3.5}.get(arm, 0)
            assert np.allclose(m[:, 0], b[:, 0] - expected * 24 / (8 * draws))


def test_common_source():
    _, p = initial([928000])
    shocks = np.zeros((8, 1, 24))
    shocks[0] = 0.999
    shocks[2] = 0.99
    new, _, trials = advance(p, np.full((1, 24), 2), np.arange(24)[None, :], shocks, "central")
    assert not trials.any() and np.all(new == p[0, -1])
