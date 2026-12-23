"""Small exact checks independent of the Bellman implementation."""

from itertools import product

import pytest

from .game import ARMS, POLICIES, history, optimum, play, settle


def brute(orders, life=(0, 0)):
    # Enumerate short histories directly, without pruning, memoization or settle.
    if not orders:
        return 0
    menus = []
    for i, age in enumerate(life):
        moves = ["home", "offer", "build", "idle"]
        if age:
            moves.append("cycle")
        if orders[0] == i:
            moves.append("export")
        menus.append(moves)
    best = 0
    for a, b in product(*menus):
        value = (a, b).count("home") + 3 * (a, b).count("export")
        if a == b == "offer":
            value = 4 if all(life) else 2
        after = tuple(
            3 if act in ("cycle", "build") else max(0, age - 1)
            for act, age in zip((a, b), life, strict=True)
        )
        best = max(best, value + brute(orders[1:], after))
    return best


@pytest.mark.parametrize(
    "orders", [(None, None, None), (0, None, 1), (None, 0, None), (1, None, None)]
)
def test_exact(orders):
    assert optimum(orders) == brute(orders)


def test_flows():
    for state, qty in [((0, 0), 1), ((1, 0), 1), ((1, 3), 2)]:
        _after, used, imports, lot, gross = settle(state, None, ("offer", "offer"))
        assert lot == qty and used == (qty, qty) and imports == 0
        assert gross >= 2 * sum(used)
    assert settle((1, 2), None, ("offer", "home")) == ((0, 1), (0, 1), 0, 0, 6)
    with pytest.raises(ValueError):
        settle((0, 0), 1, ("export", "home"))
    with pytest.raises(ValueError):
        settle((0, 0), None, ("cycle", "idle"))


@pytest.mark.parametrize("arm", ARMS)
def test_bounds(arm):
    orders = history(820001, arm, 0)
    independent = 2 * len(orders) + 2 * sum(o is not None for o in orders)
    assert optimum(orders, trade=False) == independent == optimum(orders, boost=False)
    for policy in POLICIES:
        r = play(820001, arm, policy)
        assert r["whole"] <= r["optimum"]
        assert r["domestic"] + r["imported"] == pytest.approx(r["late"])
    assert play(820001, arm, "coordinate")["efficiency"] == 1


def test_matched_histories():
    for policy in POLICIES:
        a, b = [], []
        play(820002, "leave", policy, trace=a)
        play(820002, "stay", policy, trace=b)
        assert len(a) == len(b) == 204
        assert [x for x in a if x["turn"] <= 8] == [x for x in b if x["turn"] <= 8]
        assert all(x["order"] is None for x in a if x["turn"] > 8)


def test_falsification():
    def score(p, boost=True):
        return play(820003, "leave", p, boost)

    assert score("cycler")["units"] > score("coordinate")["units"]
    assert score("cycler")["whole"] == 0
    assert score("coordinate")["whole"] > score("export")["whole"]
    assert score("coordinate", False)["whole"] < score("export")["whole"]
    assert score("deviate")["minimum"] == 0
