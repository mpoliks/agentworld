from fractions import Fraction as Q
from itertools import product

import pytest

from scripts.astra.property.coalition import RULES, allocation, cell, series
from scripts.astra.property.ledger import ledger


def test_independent_bit_enumeration():
    for k, c, p in product((2, 4, 6, 8), (1, 2, 4, 8), (Q(1, 4), Q(1, 2), Q(3, 4))):
        allserved = members = 0
        for bits in product((0, 1), repeat=8):
            n = sum(bits)
            w = p**n * (1 - p) ** (8 - n)
            allserved += min(n, c) * w
            members += min(sum(bits[:k]), c) * w
        assert allocation(k, c, p, "open") == (allserved * k / 8, allserved * (8 - k) / 8)
        assert allocation(k, c, p, "priority") == (members, allserved - members)
        assert allocation(k, c, p, "closed") == (members, 0)
        if k == 8 or c == 8:
            assert members == allserved * k / 8


def test_ties_and_refund():
    assert cell(8, 8, Q(1, 2), 1, 0, 0)[1:] == ("open", "open")
    assert cell(4, 1, Q(1, 2), 2, 0, 0)[1:] == ("none", "none")
    assert cell(4, 2, Q(1, 2), Q(3, 4), Q(1, 8), 0)[1:] == ("priority", "open")


def test_pairing():
    a, b = series(0, False), series(0, True)
    for s in (a, b):
        assert set(s) == set(RULES)
        assert sum(s["open"]["net"]) - sum(s["priority"]["net"]) == 12.5
        assert all(x >= y for x, y in zip(s["priority"]["net"], s["closed"]["net"], strict=True))
    assert a["open"]["hhi"] == b["open"]["hhi"]


def example(depositor):
    return {
        "minds": dict.fromkeys("ABC"),
        "log": [
            {"day": 1, "kind": "program", "number": 1, "by": "A"},
            {
                "day": 1,
                "kind": "give",
                "to": "program 1",
                "by": depositor,
                "what": "energy",
                "units": 1500,
            },
            {
                "day": 2,
                "kind": "take",
                "by": "B",
                "of": "program 1",
                "what": "energy",
                "units": 1500,
            },
            {"day": 2, "kind": "build", "number": 1, "by": "B", "what": "clay", "units": 300},
            {"day": 3, "kind": "lock", "by": "A", "number": 1, "on": True},
            {"day": 3, "kind": "open", "by": "C", "number": 1, "good": False},
            {
                "day": 3,
                "kind": "refused",
                "by": "C",
                "what": "take",
                "why": "program 1 is locked, and you have not opened it today",
            },
            {"day": 4, "kind": "lock fell", "by": "A", "number": 1},
        ],
    }


def test_identification():
    a, b = [ledger(example(x))["program 1"] for x in "BA"]
    assert a["out"] == b["out"] and a["gross_receipt_hhi"] == b["gross_receipt_hhi"] == 1
    assert a["net_energy"]["B"] == 0 and b["net_energy"]["B"] == 1500
    assert a["events"][1][-2:] == [False, True]
    assert b["events"][1][-2:] == [False, False]
    assert a["net_energy"]["C"] == 0
    assert [e[2] for e in a["events"][-3:]] == ["open_failed", "denied", "lock fell"]
    assert not a["status"]


def test_order():
    g = example("B")
    g["log"].reverse()
    with pytest.raises((KeyError, ValueError)):
        ledger(g)


def test_machine_to_machine():
    g = example("B")
    g["log"] += [
        {"day": 5, "kind": "program", "number": 2, "by": "C"},
        {"day": 5, "kind": "give", "by": "A", "to": "program 1", "what": "energy", "units": 25},
        {
            "day": 5,
            "kind": "give",
            "by": "program 1",
            "to": "program 2",
            "what": "energy",
            "units": 25,
        },
    ]
    d = ledger(g)
    assert d["program 1"]["out"]["program 2"] == d["program 2"]["in"]["program 1"] == 25
