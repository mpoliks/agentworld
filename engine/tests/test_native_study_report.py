"""Tests for the multi-world Phase 1 study report aggregator."""

import csv
import json
from pathlib import Path

import pytest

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


def test_report_keeps_kinds_of_writing_apart_and_names_word_counts_as_mentions(tmp_path):
    name = "free-live-shared-1600"
    if not Path(f"outputs/native/whole/{name}.json").exists():
        pytest.skip("history not here")
    rep = study_report.aggregate([name], costs_dir=tmp_path)
    gptoss = rep["panel_summary"]["gptoss120b"]
    assert gptoss["lines_on_shared_pages"] == 0 and gptoss["entries_in_public_books"] == 870
    md = study_report.render_markdown(rep)
    for column in ("Shared-page lines/Seat", "Public-book entries/Seat", "Private-book entries/Seat"):
        assert column in md
    assert "pub lines" not in md.lower() and "public lines" not in md.lower()
    assert "30/30" in md  # days played, not the number of the last morning
    assert "undefined (0 testable)" in md  # no builder was lost, so there is no rate of nought
    assert "Words are not proof of an institution." in md
    s_csv, p_csv = study_report.write_csvs(rep, tmp_path / "csv")
    with s_csv.open() as f:
        row = next(csv.DictReader(f))
    assert row["scorecard_revision"] == "2" and row["days"] == "30" and row["strict_conditional_persistence"] == "undefined"
    assert "public_lines" not in p_csv.read_text()


def test_strict_cell_says_when_a_run_is_not_final():
    rule = {"passes": 1, "losses_with_full_window": 3, "final": False}
    assert study_report._strict({"strict_rule": rule}) == "1 of 3 (not final)"
    assert study_report._strict({"strict_rule": rule | {"final": True}}) == "1 of 3"
