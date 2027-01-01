import json

import pytest

from scripts.swarm.native.crews_freeze import PUBLIC
from scripts.swarm.native.crews_long import freight, refusals, summarize


def test_denominators_unknowns_and_private_fields():
    events = [{"kind": "refused", "why": w} for w in (
        "no energy left", 'say in "text" what you write', "private new unknown name",
    )]
    assert refusals(events)["per_100_looks"]["total"] is None
    r = refusals([*events, {"kind": "look"}])
    assert r["refused"] == {"state": 1, "format": 1, "unknown": 1, "total": 3}
    assert r["per_100_looks"]["total"] == 300
    assert r["causes_per_100_looks"]["unknown"] == 100
    assert "private" not in json.dumps(r)


def test_same_day_machine_motion_is_only_a_lead():
    give = {"day": 1, "kind": "give", "by": "program 4", "what": "coal", "units": 80, "by_orders": True}
    way = {"day": 1, "kind": "ways", "ways": {"program 4": [[0, 1, 2], [1, 2, 2]]}}
    r = freight([give, way, {**give, "day": 2}, {**give, "by": "Other"}, {**give, "what": "iron"}])
    assert r["moving_machine_days"] == 1
    assert r["ore_coal_given"] == {"machine": 1.6, "moving_machine": 0.8, "body_orders": 0.8}


def test_mornings_must_be_contiguous_and_complete():
    first = {"day": 2, "kind": "day"}
    with pytest.raises(ValueError, match="consecutive"):
        summarize({"log": [first, first]})
    with pytest.raises(ValueError, match="partial"):
        summarize({"log": [first, {"day": 2, "kind": "look"}]})


def test_observed_days_and_extension_are_separate():
    log = []
    for day in range(1, 12):
        log.extend([
            {"kind": "look", "day": day, "by": "A"},
            {"kind": "ways", "day": day, "ways": {}},
            {"kind": "day", "day": day + 1, "people": {"A": [[0, 0], True, 400]}, "programs": {}},
        ])
    r = summarize({"seed": 1751, "log": log, "minds": {"A": "fixture"}})
    assert r["already_seen"]["looks"] == 3
    assert r["extension"]["looks"] == 8
    assert [w["days"] for w in r["ten_day_windows"]] == [10, 1]


def test_published_map():
    if not PUBLIC.exists():
        pytest.skip("published record unavailable")
    r = summarize(json.loads(PUBLIC.read_text()))
    assert r["already_seen"] is r["extension"] is None
    assert r["total"]["refused"] == {"total": 897, "state": 587, "format": 295, "unknown": 15}
    assert r["total"]["looks"] == 5273
    assert r["total"]["recurring_pairs_within_period"] == 20
    assert r["candidate_machine_ids"]["co_funded_machines"] == [31]
    assert [w["gross_matter"] for w in r["ten_day_windows"]] == [377.04, 235.78, 64.12]
    assert sum(w["swaps"] for w in r["ten_day_windows"]) == 159
    assert sum(d["refused"]["total"] for d in r["daily"]) == 897
