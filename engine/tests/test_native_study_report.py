"""Tests for the multi-world Phase 1 study report aggregator."""

import json
from pathlib import Path

from scripts.swarm.native import cost_ledger, study_report


def test_aggregate_and_render_with_cost_ledger(tmp_path):
    p1600 = Path("outputs/native/whole/free-live-shared-1600.json")
    p1401 = Path("outputs/native/whole/anything-1401.json")
    targets = [str(p) for p in (p1600, p1401) if p.exists()]
    assert targets, "expected at least one committed whole record"

    # Provide a synthetic matching cost ledger for the first world
    costs_dir = tmp_path / "costs"
    costs_dir.mkdir()
    first_game = json.loads(Path(targets[0]).read_text())
    c = cost_ledger.summary(first_game, cap_usd=15.0, world_class="FreeWords", git_commit="b98c06c", git_dirty=False)
    c["total_usd"] = 4.25
    c["look_events_usd"] = 3.90
    c["non_look_usd"] = 0.35
    (costs_dir / f"{first_game['name']}.cost.json").write_text(json.dumps(c))

    rep = study_report.aggregate(targets, costs_dir=costs_dir)
    assert rep["schema_version"] == "study_report_v1"
    assert rep["n_worlds"] == len(targets)
    assert rep["cost_ledgers_present"] == 1
    assert rep["total_recorded_usd"] == 4.25
    assert "deepseek41" in rep["panel_summary"]

    md = study_report.render_markdown(rep)
    assert "## 1. World overview" in md
    assert "## 2. Revised continuity funnel" in md
    assert "## 3. Firms, enterprises, and markets" in md
    assert "## 4. Credit, clearing, and lift candidates" in md
    assert "## 5. Model-tier panel stratification (aggregated)" in md
    assert "## 6. Reconciled cost & provenance ledger" in md
    assert "$4.25" in md

    s_csv, p_csv = study_report.write_csvs(rep, tmp_path / "csv")
    assert s_csv.exists() and p_csv.exists()
    assert "enterprise_hubs" in s_csv.read_text()
    assert "gptoss120b" in p_csv.read_text()
