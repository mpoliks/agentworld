"""Offline checks against 2127817. No study transcripts, network or scores."""

from collections import Counter
from random import Random

from scripts.swarm.firms import teams_run as tr
from scripts.swarm.firms.economy import OWN, WAGES


def day(name, omit=False, separate=False):
    world, _ = tr.setup(name)
    dispatch = Random(f"actions/{world.seed}") if separate else world.rng
    if omit:
        world.wait["Alder boss"] = 1
    # Match costly_run.play's dispatch, no economic actions. Same tiny
    # accounting charge per active turn, no binding balances.
    for _ in range(4):
        order = world.ready()
        assert len(order) == 15 - int(omit and world.time == 0)
        dispatch.shuffle(order)
        for p in order:
            world.used(p, 1)
        world.step()
    shops = world.sales[0]["shops"]
    return tuple((v["asked"], v["sold"]) for v in shops.values())


def audit():
    indices, cap = tr.BLOCKS["repeat"]
    assert list(indices) == list(range(102, 144)) and cap == 20
    rotations = Counter()
    changed = sold = 0
    for i in indices:
        a, b = [tr.setup(f"{i}{side}") for side in "ab"]
        assert a[0].seed == b[0].seed == 101 + i
        for w, who in (a, b):
            for f in w.firms.values():
                assert (f.cash + 250 * f.parts + 400 * f.goods) / 100 == tr.BEGIN[f.kind]
                assert sum(w.own[p] for p in f.people) == OWN
                assert WAGES % len(f.people) == 0
                assert sum(w.left[p] for p in f.people) == tr.DAILY[who[f.name + " boss"]]
                assert all(who[p] == who[f.name + " boss"] for p in f.people)
                if f.name in w.teams:
                    rotations[f.kind, who[f.name + " boss"]] += 1
        assert a[0].teams ^ b[0].teams == set(a[0].firms)
        for f in a[0].firms:
            assert a[1][f + " boss"] == b[1][f + " boss"]
        baseline = day(f"{i}a")
        assert baseline == day(f"{i}b")
        assert day(f"{i}a", separate=True) == day(f"{i}b", True, True)
        other = day(f"{i}b", True)
        changed += baseline != other
        sold += sum(x[1] for x in baseline) != sum(x[1] for x in other)
    assert len(rotations) == 9 and set(rotations.values()) == {28}
    print(len(indices), "pairs. Different shop records:", changed, "different total sales:", sold)
    w, _ = tr.setup("102a")
    for person in w.ready():
        w.used(person, 950)
    print(
        "After one simultaneous 950-token turn each, Elm and Flint balances:",
        w.stock["Elm"],
        w.stock["Flint"],
    )


if __name__ == "__main__":
    audit()
