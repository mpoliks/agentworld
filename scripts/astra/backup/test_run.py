import numpy as np

from scripts.astra.invention.run import LIMITS

from .run import CHALLENGER, play, private, project, run, tape


def test_threshold_only():
    r = np.random.default_rng(926000)
    pop = r.integers(0, LIMITS, (1, 24, 5))
    scene = tape([r], 24)
    for cut in ("intact", "board"):
        s, m = play(pop, scene, "team", cut)
        a, b = project.play(pop, scene, "team", cut, 1)
        assert np.array_equal(s, a) and np.array_equal(m, b)
        c, d = project.play(pop, scene, "team", cut, 2)
        assert np.all(c <= a) and np.array_equal(b[:, 3:], d[:, 3:])


def test_competing_rules():
    x = (
        np.arange(24).reshape(1, 8, 3),
        np.tile(np.arange(6) % 3, (1, 8, 1)),
        np.ones((1, 8, 6), dtype=bool),
    )
    for rule, pay in [([3, 1, 3, 15, 10], -1.14), (CHALLENGER, 2.82)]:
        p = np.tile(rule, (1, 24, 1))
        assert private(p).all() == (rule[0] == 1)
        assert np.isclose(project.play(p, x, "team", need=2)[1][0, 0], pay)


def test_replay():
    a, b = run([926000])
    c, d = run([926000, 926001])
    assert a[0] == c[0] and np.array_equal(b[:, 0], d[:, 0])
