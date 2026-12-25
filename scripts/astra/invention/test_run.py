import numpy as np

from .run import START, mutations, play, tape, update


def example(rule, cut="intact"):
    scene = (
        np.arange(24).reshape(1, 8, 3),
        np.tile(np.arange(6) % 3, (1, 8, 1)),
        np.ones((1, 8, 6), dtype=bool),
    )
    return play(np.tile(rule, (1, 24, 1)), scene, "individual", cut)[1][0]


def test_constructions():
    assert np.allclose(example(START), [0, 1, 5, 0, 0, 0, 0])
    # Attempt on zero, write a one to board only on delivery.
    rule = [3, 1, 3, 15, 10]
    assert np.allclose(example(rule), [4.86, 1, 0, 0.14, 4, 4, 1])
    assert np.allclose(example(rule, "foreign"), [-0.24, 1, 5, 0.24, 5, 0, 6])
    assert np.allclose(example([1, 1, 1, 15, 10]), [2.82, 1, 2, 0.18, 0, 0, 3])
    assert np.allclose(example([2, 1, 2, 15, 10]), [2.82, 1, 2, 0.18, 3, 3, 3])


def test_schedule():
    streams = [np.random.default_rng(s) for s in [923000, 923001]]
    scene = tape(streams, 6)
    assert np.all(np.sort(scene[0].reshape(-1, 24)) == np.arange(24))
    assert np.all(np.sort(scene[1]) == [0, 0, 1, 1, 2, 2])
    pop = np.tile(START, (2, 24, 1))
    score, v = play(pop, scene, "individual")
    assert np.allclose(score.sum(axis=1) / 50 / 48, v[:, 0])
    assert np.array_equal(pop, update(pop, score, mutations(streams), "frozen"))
