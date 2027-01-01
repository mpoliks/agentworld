"""Tests for Phase 2 protocol plumbing (--think-scale, coase_compare split gate & strict pair checks)."""

import copy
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


def test_split_gate_and_strict_pair_validation_on_map_1650():
    src = Path("outputs/native/whole/crews-bare-free-live-shared-1650.json")
    if not src.exists():
        pytest.skip("Map 1650 record unavailable")
    game = json.loads(src.read_text())

    gate = coase_compare.check_split_gate(game)
    assert gate["days_checked"] == 3
    assert gate["checks"]["exact_days"] is True
    assert gate["checks"]["window_unread_zero"] is True
    assert gate["checks"]["window_lost_zero"] is True
    assert gate["checks"]["exposure_ok"] is True
    assert gate["checks"]["morning_survival_ok"] is True
    assert gate["morning_source"] == "morning_4_snapshot"
    assert gate["passed"] is True  # Map 1650 max format rate Days 1-3 is 9.01 <= 10.0

    # Strict pair validation rejects mismatched seeds and reversed think scales.
    other_seed = copy.deepcopy(game)
    other_seed["seed"] = 9999
    with pytest.raises(ValueError, match="unmatched seeds"):
        coase_compare.compare_pairs([(game, other_seed)])

    low_mock = copy.deepcopy(game)
    low_mock["think_scale"] = 0.25
    with pytest.raises(ValueError, match="expected baseline think_scale=1.0"):
        coase_compare.compare_pairs([(low_mock, game)])

    # Valid matched pair yields exact zero deltas and clean Markdown + social/solo attribution.
    rep = coase_compare.compare_pairs([(game, low_mock)])
    assert rep["pairs"] == 1
    comp = rep["comparisons"][0]
    assert comp["matched_horizon"] is True
    assert all(v == 0 for v in comp["delta_low_minus_base"].values())
    assert comp["baseline"]["machine_energy_share"] == pytest.approx(0.311, abs=0.01)
    assert comp["baseline"]["turns"]["total_looks"] == 5273
    assert comp["baseline"]["turns"]["social_looks"] > 0
    md = coase_compare.format_markdown(rep)
    assert "| 1650 |" in md
    assert "Primary (≥2 Contrib Paid)" in md
    # v1 recordings have zero v2 relay/leak telemetry
    assert comp["baseline"]["relay_completions"] == 0
    assert comp["baseline"]["energy_leaked_total"] == 0.0

    # Synthetic v2 relay + leak + machine freight events are aggregated cleanly.
    v2 = copy.deepcopy(game)
    v2["log"].extend([
        {"kind": "relay", "day": 5, "hour": 12.0, "id": 1, "at": [10, 10], "by": "Mirt", "need": {"iron": 400, "salt": 400}, "reward": 2400},
        {"kind": "relay", "day": 8, "hour": 9.5, "id": 2, "at": [20, 4], "by": "program 13", "need": {"iron": 400, "glass": 300}, "reward": 4800},
        {"kind": "give", "day": 8, "hour": 9.0, "by": "program 13", "to": "relay 2", "what": "iron", "units": 400},
        {"kind": "leak", "day": 5, "beings": 320, "machines": 1450},
    ])
    s_v2 = coase_compare.summarize_run(v2)
    assert s_v2["relay_completions"] == 2
    assert s_v2["relay_energy_paid"] == 72.0
    assert s_v2["relay_deliverers_distinct"] == 2
    assert s_v2["machine_freight_deliveries"] >= 1
    assert s_v2["energy_leaked_beings"] == 3.2
    assert s_v2["energy_leaked_machines"] == 14.5
    assert s_v2["energy_leaked_total"] == 17.7
