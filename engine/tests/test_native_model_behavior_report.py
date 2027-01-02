"""Small public fixtures for the offline panel."""

import json
from collections import Counter

import pytest

from scripts.swarm.native import model_behavior_report as panel


def test_promises_are_directional_not_reused_and_censored():
    pledge = {
        "kind": "say",
        "day": 1,
        "hour": 1,
        "by": "A",
        "to": ["B"],
        "text": "I’ll give you 1.20 energy.",
    }
    payment = {
        "kind": "give",
        "day": 1,
        "hour": 2,
        "by": "A",
        "to": "B",
        "units": 120,
        "what": "energy",
    }
    log = [
        payment,
        pledge,
        pledge,
        {**payment, "hour": 1},
        {**payment, "by_orders": True},
        {**payment, "by": "B", "to": "A"},
        {**payment, "units": 119},
        payment,
        {**pledge, "text": "If ready, I will send 1.20 energy."},
        {**pledge, "day": 2},
    ]
    assert panel.promises(log, {"A", "B"}, 3)["A"] == {"eligible": 2, "matched": 1, "censored": 1}
    assert panel.promises(log, {"A", "B"}, 3, 1)["A"]["matched"] == 0
    assert panel.promises(log, {"A", "B"}, 3, include_offers=True)["A"]["eligible"] == 3


def test_machine_support_and_payout_threshold():
    log = [
        {"kind": "program", "number": 1, "by": "A"},
        {"kind": "build", "number": 1, "by": "B", "units": 20},
        {"kind": "give", "by": "C", "to": "A", "what": "ore", "units": 20},
        {"kind": "take", "by": "A", "of": "program 1", "what": "energy", "units": 90},
        {"kind": "give", "by": "program 1", "to": "B", "what": "energy", "units": 10},
    ]
    result = panel.capital(log, {"A", "B", "C"})["A"]
    assert result["direct_paid"] == 0
    assert result["broad_paid"] == result["broad_high"] == 1
    log[-1]["units"] += 1
    assert panel.capital(log, {"A", "B", "C"})["A"]["broad_high"] == 0


def test_cohorts_death_missing_dawn_and_public_only():
    game = {
        "minds": {"A": "model", "B": "model"},
        "days": 2,
        "log": [
            {"kind": "began", "name": "A", "day": 1},
            {"kind": "book", "by": "A", "private": "hidden " * 400, "day": 1},
            {"kind": "day", "day": 2, "people": {"A": [[], 1, 150]}},
            {"kind": "arrival", "name": "B", "day": 2},
            {"kind": "say", "day": 2, "by": "B", "text": "word " * 400, "to": ["A"]},
            {"kind": "died", "name": "A", "day": 3},
            {"kind": "day", "day": 3, "people": {"B": [[], 0, 100]}},
        ],
    }
    founders, arrivals = panel.measure(game)
    assert founders[4:] == ([-150], [])
    assert arrivals[3]["asleep"] == arrivals[3]["survive"] == len(arrivals[5]) == 1
    game["log"].pop()
    with pytest.raises(ValueError, match="dawn"):
        panel.measure(game)


@pytest.mark.parametrize(
    ("file", "expected"),
    [
        (panel.FILES[0], (5232, 736, 47, 18, 0)),
        (panel.FILES[1], (4038, 310, 46, 0, 55)),
    ],
)
def test_public_counts(file, expected):
    game = json.loads((panel.ROOT / "outputs/native/whole" / file).read_text())
    if game["days"] != 30:
        pytest.skip("30-day regression fixture only")
    total = sum((r[3] for r in panel.measure(game)), Counter())
    assert tuple(total[k] for k in ("look", "peer", "survive", "ran", "blend")) == expected
    assert total["refused"] == total["format"] + total["state"] + total["other"]
