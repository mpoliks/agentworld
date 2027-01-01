"""Tests for Phase 2 Coasean contrast plumbing (--think-scale, --legend, coase_compare split gate)."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native import coase_compare
from scripts.swarm.native.crews import Crews
from scripts.swarm.native.crews_comprehension import LegendCrews


def test_crews_rules_reflect_think_scale_and_preserve_default():
    base = Crews(seed=9101, people=4)
    assert "about 0.20 for an answer" in base.rules()

    low = Crews(seed=9101, people=4)
    low.think_scale = 0.25
    assert "about 0.05 for an answer" in low.rules()
    assert "about 0.20 for an answer" not in low.rules()

    leg = LegendCrews(seed=9101, people=4)
    leg.think_scale = 0.25
    assert "about 0.05 for an answer" in leg.rules()


def test_split_gate_and_compare_on_map_1650():
    src = Path("outputs/native/whole/crews-bare-free-live-shared-1650.json")
    if not src.exists():
        pytest.skip("Map 1650 record unavailable")
    game = json.loads(src.read_text())

    gate = coase_compare.check_split_gate(game)
    assert gate["days_checked"] == 3
    assert gate["checks"]["unread_zero"] is True
    assert gate["checks"]["lost_zero"] is True
    assert gate["checks"]["survival_ok"] is True
    # Map 1650 had both format and state refusals in Days 1-3; both buckets must be tracked cleanly.
    total_d1_3 = sum(r["refused_total"] for r in gate["window"])
    split_d1_3 = sum(r["format_refusals"] + r["state_refusals"] + r["other_refusals"] for r in gate["window"])
    assert total_d1_3 == split_d1_3 > 0

    # Comparing a recording against itself yields exact zero deltas and clean Markdown.
    rep = coase_compare.compare_pairs([(game, game)])
    assert rep["pairs"] == 1
    assert all(v == 0 for v in rep["comparisons"][0]["delta"].values())
    md = coase_compare.format_markdown(rep)
    assert "| 1650 |" in md
    assert "377" not in md or "676.9" in md
