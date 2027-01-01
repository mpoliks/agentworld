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
