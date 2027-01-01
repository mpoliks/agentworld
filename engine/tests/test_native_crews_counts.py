"""The counts behind docs/findings, on a small made-up history."""

from scripts.swarm.native.crews_counts import by_day, idle, svg, trade

E = "energy"
LOG = [
    {"day": 1, "hour": 1.0, "kind": "gather", "by": "Ada", "what": E, "got": 150, "till": 4.0},
    {"day": 1, "hour": 1.0, "kind": "gather", "by": "program 1", "what": E, "got": 200, "times": 9},
    {"day": 1, "hour": 2.0, "kind": "gather", "by": "Bo", "what": "clay", "got": 90, "by_orders": True, "times": 5},
    {"day": 1, "hour": 3.0, "kind": "burn", "by": "program 1", "got": 100, "times": 2},
    {"day": 1, "hour": 4.0, "kind": "give", "by": "Bo", "to": "Ada", "what": "clay", "units": 90},
    {"day": 1, "hour": 4.0, "kind": "give", "by": "Ada", "to": "Bo", "what": E, "units": 60},
    {"day": 1, "hour": 5.0, "kind": "give", "by": "Cy", "to": "Bo", "what": E, "units": 50},
    {"day": 1, "hour": 5.0, "kind": "refused", "by": "Cy", "what": "move", "why": "no energy left"},
    {"day": 2, "hour": 24.0, "kind": "day", "people": {"Ada": [[1, 1], 1, 900, 0], "Bo": [[1, 1], 1, 300, 0], "Cy": [[1, 1], 0, 0, 0]}, "programs": {"1": [[1, 1], {E: 4200}, 1, 0, None], "2": [[1, 1], {"clay": 5}, 1, 0, None]}},
]


def test_a_day_is_counted():
    (row,) = by_day(LOG)
    assert row == {"day": 1, "awake": 2, "held": 12, "ten richest": 12, "the rest": 0, "hands bring": 2, "machines bring": 3, "done by hand": 6, "by body orders": 5, "by machines": 11, "refused": 1}


def test_trade_needs_both_sides():
    rows, pairs = trade(LOG, {"Ada": "x", "Bo": "x", "Cy": "x"})
    assert pairs == 1 and rows == [{"seller": "Bo", "buyer": "Ada", "paid": 0.6, "on days": 1, "for": {"clay": 0.9}}]


def test_what_lies_in_machines_and_the_picture():
    assert idle(LOG) == {1: 42.0}
    assert svg(by_day(LOG), (250, 1000)).count("<polyline") == 2
