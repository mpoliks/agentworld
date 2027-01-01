"""The comparison of two prices of thinking, on made-up histories and on recorded worlds. No model is asked."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native.price_compare import blind, chance, compare, count

WHOLE = Path(__file__).parents[2] / "outputs/native/whole"


def world(seed, scale, deals, days=2):
    """deals: (day, supplier, buyer)"""
    minds = {n: "m" for n in "abcdef"}
    log = []
    for day in range(1, days + 1):
        for d, s, b in deals:
            if d == day:
                log += [{"kind": "give", "day": d, "hour": 1.0, "by": s, "to": b, "what": "iron", "units": 200, "text": ""}, {"kind": "give", "day": d, "hour": 1.1, "by": b, "to": s, "what": "energy", "units": 300, "text": ""}]
        log.append({"kind": "day", "day": day + 1, "people": {n: [[0, 0], 1, 1000, 100] for n in minds}})
    return {"seed": seed, "think_scale": scale, "minds": minds, "log": log, "name": f"w{seed}"}


def test_pairs_and_dealing_again():
    c = count(world(1, 1.0, [(1, "a", "b"), (2, "a", "b"), (2, "c", "b"), (2, "b", "a")]), 2)
    assert (c["pairs"], c["swaps"], c["again"], c["traders"], c["energy_paid"], c["awake_mornings"]) == (3, 4, 0.25, 3, 12.0, 12)
    assert count(world(1, 1.0, [(1, "a", "b"), (2, "c", "b")]), 1)["pairs"] == 1  # later days do not count
    with pytest.raises(ValueError, match="only 2 of 3"):
        count(world(1, 1.0, []), 3)


def test_chance_is_exact_and_needs_six_maps():
    assert chance([1.0] * 3) == 0.25 and chance([1.0] * 5) == 2 / 32 and chance([1.0] * 6) == 2 / 64
    assert chance([1.0, -1.0]) == 1.0 and chance([]) is None and chance([None, 2.0]) == 1.0


def test_only_matched_worlds_are_compared():
    few, many = [(1, "a", "b")], [(1, "a", "b"), (1, "c", "d"), (2, "e", "f"), (2, "e", "b")]
    r = compare([(world(s, 1.0, few), world(s, 0.25, many)) for s in (1, 2, 3)], 2)
    assert r["pairs"] == {"times_as_many": 3.0, "chance": 0.25} and r["again"]["maps"] == 3
    for bad in ([(world(1, 1.0, few), world(2, 0.25, few))], [(world(1, 0.25, few), world(1, 1.0, few))], [(world(1, 1.0, few), world(1, 0.25, few))] * 2):
        with pytest.raises(ValueError):
            compare(bad, 2)


def test_looking_blind_tells_no_price():
    r = blind([world(1, 1.0, []), world(1, 0.25, [(1, "a", "b"), (1, "c", "d")])], 2)
    assert r == {"worlds": 2, "pairs_sorted": [0, 2], "middle": 1.0, "enough": False}


@pytest.mark.parametrize("seed, pairs, again", [(1650, 54, 0.49), (1751, 40, 0.41)])
def test_recorded_worlds(seed, pairs, again):
    c = count(json.loads((WHOLE / f"crews-bare-free-live-shared-{seed}.json").read_text()), 20)
    assert (c["pairs"], round(c["again"], 2)) == (pairs, again)
