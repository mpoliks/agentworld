"""Tests for the sanitized cost and provenance ledger."""

import json

from scripts.swarm.native import cost_ledger


def _sample_game():
    return {
        "name": "bare-free-live-shared-1701-of-200",
        "seed": 1701,
        "days": 2,
        "minds": {"Ada": "deepseek41", "Boro": "inkling2mini"},
        "designs": {},
        "log": [
            {"day": 1, "kind": "look", "by": "Ada", "look": 1, "tokens": 1200, "cost": 0.012, "think": "secret thought", "read": True, "lost": None},
            {"day": 1, "kind": "look", "by": "Boro", "look": 1, "tokens": 300, "cost": 0.002, "think": "another secret", "read": False, "lost": None},
            {"day": 1, "kind": "day", "people": {"Ada": [[1, 1], 1, 500, 10], "Boro": [[2, 2], 1, 400, 5]}},
            {"day": 2, "kind": "look", "by": "Ada", "look": 1, "tokens": 1000, "cost": 0.010, "think": "private", "read": True, "lost": None},
            {"day": 2, "kind": "day", "people": {"Ada": [[1, 1], 1, 600, 10], "Boro": [[2, 2], 0, 0, 5]}},
        ],
    }


def test_summary_reconciles_ledger_jsonl_and_omits_secrets(tmp_path):
    ledger_file = tmp_path / "ledger.jsonl"
    rows = [
        {"call": 0, "name": "deepseek41", "worst": 0.05},
        {"call": 0, "cost": 0.012},
        {"call": 1, "name": "inkling2mini", "worst": 0.02},
        {"call": 1, "cost": 0.002},
        {"call": 2, "name": "engineer", "worst": 0.03},
        {"call": 2, "cost": 0.006},
        {"call": 3, "name": "deepseek41", "worst": 0.05},
        {"call": 3, "cost": 0.010},
    ]
    ledger_file.write_text("\n".join(json.dumps(r) for r in rows) + "\n")

    out = cost_ledger.summary(
        _sample_game(),
        ledger_path=ledger_file,
        cap_usd=25.0,
        world_class="BareHands",
        git_commit="abc1234",
        git_dirty=False,
    )
    assert out["schema_version"] == "cost_ledger_v1"
    assert out["source"] == "ledger_jsonl+game_log"
    assert out["total_usd"] == 0.03
    assert out["look_events_usd"] == 0.024
    assert out["non_look_usd"] == 0.006
    assert out["days_completed"] == 2
    assert out["stop_reason"] == "completed"
    assert out["total_looks"] == 3
    assert out["total_unread"] == 1
    assert out["by_model"]["deepseek41"]["looks"] == 2
    assert out["by_model"]["deepseek41"]["tokens"] == 2200
    assert out["ledger_by_component"]["engineer"] == 0.006

    blob = json.dumps(out)
    assert "secret thought" not in blob
    assert "another secret" not in blob


def test_summary_handles_unsettled_open_reservation_and_game_log_only(tmp_path):
    game = _sample_game()
    out_log_only = cost_ledger.summary(game, cap_usd=10.0, git_commit="deadbeef", git_dirty=True)
    assert out_log_only["source"] == "game_log_only"
    assert out_log_only["total_usd"] == 0.024
    assert out_log_only["non_look_usd"] == 0.0

    ledger_file = tmp_path / "ledger.jsonl"
    ledger_file.write_text(json.dumps({"call": 0, "name": "deepseek41", "worst": 0.5}) + "\n")
    out_open = cost_ledger.summary(game, ledger_path=ledger_file, cap_usd=0.5, git_commit="deadbeef", git_dirty=False)
    assert out_open["open_reserved_usd"] == 0.5
    assert out_open["total_usd"] == 0.5
