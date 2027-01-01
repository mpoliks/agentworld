import json
from pathlib import Path

import pytest

from scripts.swarm.native.crews_review import reason, review, screen


def test_each_day_must_pass():
    rows = [{"refused": x} for x in (0, 0, 25, 24, 24, 24)]
    assert screen(rows[:2]) == screen(rows[:3]) == 0
    assert screen(rows) == 1
    assert reason("no energy left") == "energy depleted"
    assert reason("unseen diagnostic") == "outside 1650 GPT-OSS dictionary"


def test_reference_windows_and_flows():
    src = Path("outputs/native/whole/crews-bare-free-live-shared-1650.json")
    if not src.exists():
        pytest.skip("published record unavailable")
    r = review(json.loads(src.read_text()))
    assert r["three_day_windows"] == 28 and r["windows_below_refusal_threshold"] == 0
    assert sum(d["refused"] for d in r["days"]) == 897
    assert r["cofunding_candidates"] == [31]
    assert r["unread"] == r["lost"] == 0
    assert r["enterprise_hubs"] == 7
    assert r["matter_by_window"] == [377.04, 235.78, 64.12]
    assert reason('say in "text" what you write') == "missing writing"


def test_item_name_and_message_are_different_fields():
    """Day 2 failure class on an unrelated map. No inference or history replay."""
    from scripts.swarm.native.crews import CrewsGround

    w = CrewsGround(5, people=30)
    a, b, *_ = w.awake()
    a.at = b.at = (2, 2)
    w.bring(a, "iron", 300)
    before = b.has.get("iron", 0)
    action = {"do": "give", "to": b.name, "what": "text", "units": 1, "text": ""}
    assert w.act(a.name, action) == 'Not done: there is no such thing as "text".'
    assert b.has.get("iron", 0) == before
    assert w.act(a.name, {**action, "what": "iron"}) == f"You gave {b.name} 1.00 iron."
    assert b.has["iron"] == before + 100
