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


def test_scalar():
    from .run import CUTS, LIMITS

    rng = np.random.default_rng(923001)
    pop = rng.integers(0, LIMITS, (1, 24, 5))
    scene = tape([rng], 24)
    people, turns, draws = [v[0] for v in scene]
    for cut in CUTS:
        earnings = np.zeros(24)
        for group, order, draw in zip(people, turns, draws, strict=True):
            cells = {}
            produced = False
            for actor, success in zip(order, draw, strict=True):
                who = group[actor]
                src, act, dst, out, enable = pop[0, who]
                bit, by = cells.get(who + 10 if src == 1 else src, (0, None))
                cells.pop(2, None)
                if (
                    cut == "all"
                    or (cut == "foreign" and by != who)
                    or (cut == "both" and src > 1)
                    or (cut == "board" and src == 3)
                    or (cut == "inbox" and src == 2)
                ):
                    bit = 0
                if src:
                    earnings[who] -= 1
                delivered = int(success and (act & (1 << bit)) > 0)
                if delivered:
                    earnings[who] -= 50
                    produced = True
                index = 2 * bit + delivered
                if dst and enable & (1 << index):
                    cells[who + 10 if dst == 1 else dst] = (int(bool(out & (1 << index))), who)
                    earnings[who] -= 1
            if produced:
                earnings[group] += 100
        assert np.array_equal(play(pop, scene, "individual", cut)[0][0], earnings)


def test_markers():
    from itertools import product

    from .trace import marker

    for out, enable in product(range(16), repeat=2):

        def step(old, delivered, out=out, enable=enable):
            mask = 1 << (old * 2 + delivered)
            return int(bool(out & mask)) if enable & mask else old

        assert marker(np.array([3, 1, 3, out, enable])) == (
            step(0, 0) == 0 and step(0, 1) == 1 and step(1, 0) == 1
        )
