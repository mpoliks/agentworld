"""The hidden law of stuff: the same for all, open to whoever tries, and bounded."""

from scripts.swarm.native.matter import LAYERS, PROPERTIES, WAYS, Matter, life


def test_the_same_try_always_gives_the_same_stuff():
    a, b = Matter(3), Matter(3)
    x, y = (m.work([(m.raw[0], 2), (m.raw[1], 1)], 25) for m in (a, b))
    assert x.has == y.has and x.nature == y.nature
    assert x.has != Matter(4).work([(Matter(4).raw[0], 2), (Matter(4).raw[1], 1)], 25).has


def test_what_was_made_can_be_worked_again_and_stays_within_bounds():
    m = Matter(5)
    s = m.raw[0]
    for i in range(60):
        s = m.work([(s, 1), (m.raw[i % len(m.raw)], 1 + i % 4)], 10 + i)
        assert set(s.has) == set(PROPERTIES) and all(0 <= v <= 100 for v in s.has.values())
    assert s.depth == 60


def test_share_and_heat_matter():
    m = Matter(6)
    a, b = m.raw[0], m.raw[4]
    assert len({round(m.work([(a, n), (b, 1)], h).has["hard"], 6) for n in (1, 3, 9) for h in (10, 25, 40)}) > 5


def test_nothing_that_lies_in_a_layer_opens_the_next():
    for seed in range(1, 40):
        for s in Matter(seed).raw:
            assert s.layer + 1 >= len(LAYERS) or s.has["hard"] < LAYERS[s.layer + 1]


def test_deep_layers_need_building_on_what_was_made():
    deep = {w: sum(life(s, w, 1500)["layer"] for s in range(1, 9)) for w in WAYS[:2]}
    assert deep[WAYS[1]] > deep[WAYS[0]]


def test_the_order_in_which_parts_are_written_changes_nothing():
    import itertools
    import random

    for seed in range(6):
        m, r = Matter(seed, 5), random.Random(seed)
        for k in (2, 3, 4):
            of = [(s, r.randint(1, 9)) for s in r.sample(m.raw, k)]
            of[0] = (m.work([(s, 1) for s in r.sample(m.raw, 2)], 20), 5)  # a blend of blends as well
            heat = r.randint(0, 60)
            come = [m.work(list(x), heat) for x in itertools.permutations(of)]
            assert all(c.has == come[0].has and c.nature == come[0].nature for c in come)
            more = m.work([(s, 10 * n) for s, n in of], heat)
            assert all(abs(more.has[p] - v) < 1e-9 for p, v in come[0].has.items())  # and neither does how much of it there is
