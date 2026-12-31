"""Tests for the pre-registered v2 institutional scorecard."""

import json
from pathlib import Path

from scripts.swarm.native import institutions_v2
from scripts.swarm.native.anything import FIRST


def _synthetic_world():
    # Program 1 is an initial machine; program 7 is a multi-builder deep well
    return {
        "name": "synthetic-test",
        "seed": 999,
        "days": 20,
        "minds": {
            "Usk": "deepseek41",
            "Jarl": "inkling2mini",
            "Goss": "qwen4",
            "Hode": "gptoss120b",
            "Outsider": "gemma4",
        },
        "designs": {},
        "log": [
            {"day": 1, "kind": "program", "number": 1, "by": "Usk", "at": [1, 1], "about": FIRST[0][1], "code": ""},
            {"day": 2, "kind": "program", "number": 7, "by": "Usk", "at": [5, 5], "about": "deep well", "code": ""},
            {"day": 2, "kind": "build", "by": "Usk", "number": 7, "what": "ore", "units": 2400, "strength": 1},
            {"day": 2, "kind": "build", "by": "Jarl", "number": 7, "what": "stone", "units": 2400, "strength": 2},
            {"day": 2, "kind": "build", "by": "Goss", "number": 7, "what": "copper", "units": 2400, "strength": 3},
            {"day": 3, "kind": "wrote", "by": "Usk", "number": 1, "of": "", "on": None, "line": 1,
             "text": "Jarl lends 12 stone and is owed 6 energy, paid out of what the machine brings up. Hold 4 energy for Goss as set-off."},
            # Swaps: Usk buys ore from Jarl and copper from Hode across days
            {"day": 3, "kind": "give", "by": "Jarl", "to": "Usk", "what": "ore", "units": 1000, "text": ""},
            {"day": 3, "kind": "give", "by": "Usk", "to": "Jarl", "what": "energy", "units": 2000, "text": ""},
            {"day": 4, "kind": "give", "by": "Jarl", "to": "Usk", "what": "ore", "units": 500, "text": ""},
            {"day": 4, "kind": "give", "by": "Usk", "to": "Jarl", "what": "energy", "units": 1000, "text": ""},
            {"day": 4, "kind": "give", "by": "Hode", "to": "Usk", "what": "copper", "units": 1000, "text": ""},
            {"day": 4, "kind": "give", "by": "Usk", "to": "Hode", "what": "energy", "units": 500, "text": ""},
            # Production begins day 5; Goss dies day 6; window is days 7..16
            {"day": 5, "kind": "gather", "by": "program 7", "what": "energy", "got": 1000, "lost": 0, "at": [5, 5], "source": "deep"},
            {"day": 6, "kind": "died", "name": "Goss", "day_born": 1},
            {"day": 7, "kind": "gather", "by": "program 7", "what": "energy", "got": 1200, "lost": 0, "at": [5, 5], "source": "deep"},
            {"day": 8, "kind": "open", "by": "Jarl", "number": 7, "good": True},
            {"day": 8, "kind": "take", "by": "Usk", "of": "program 7", "what": "energy", "units": 500, "maker": "Usk"},
            {"day": 9, "kind": "take", "by": "Outsider", "of": "program 7", "what": "energy", "units": 400, "maker": "Usk"},
            {"day": 9, "kind": "give", "by": "Outsider", "to": "Jarl", "what": "energy", "units": 200, "text": "share of well 7"},
            {"day": 18, "kind": "day", "people": {
                "Usk": [[5, 5], 1, 3000, 20],
                "Jarl": [[5, 5], 1, 2500, 20],
                "Hode": [[5, 5], 1, 500, 10],
                "Outsider": [[5, 5], 1, 800, 10],
            }},
        ],
    }


def test_continuity_separates_strict_single_nonbuilder_and_indirect():
    res = institutions_v2.score(_synthetic_world())
    c = res["continuity"]
    assert c["productive_new_deep_wells"] == 1
    assert c["multi_builder_deep_wells"] == 1
    assert c["three_plus_builder_deep_wells"] == 1
    assert c["eligible_10d_window"] == 1
    assert c["persisted_production_10d"] == 1
    # Only Usk withdrew directly among original builders (Outsider is non-builder) -> strict=0, single=1, non_builder=1, indirect=1
    assert c["strict_ground_pass"] == 0
    assert c["single_builder_withdrawal_10d"] == 1
    assert c["non_builder_withdrawal_10d"] == 1
    assert c["indirect_recipient_flow_10d"] == 1

    f = res["firms"]
    assert f["enterprise_hubs_count"] == 1
    assert f["enterprise_hubs"][0]["owner"] == "Usk"
    assert f["recurring_supplier_pairs_count"] == 1
    assert f["lock_shared_machines_count"] == 1

    cr = res["credit"]
    assert cr["debt_pairs_total"] >= 1
    assert cr["setoff_and_deposit_candidates_count"] >= 1
    assert res["lift"]["total_candidate_mentions"] >= 2


def test_scores_committed_map_1600_end_to_end():
    path = Path("outputs/native/whole/free-live-shared-1600.json")
    if not path.exists():
        return
    res = institutions_v2.score(json.loads(path.read_text()))
    assert res["overview"]["days_in_log"] == 31
    assert res["overview"]["deaths"] == 1
    assert res["firms"]["matter_for_energy_swaps"] >= 50
    assert any(h["owner"] == "Usk" for h in res["firms"]["enterprise_hubs"])
    assert res["credit"]["debt_pairs_total"] >= 5
    assert res["credit"]["setoff_and_deposit_candidates_count"] >= 1
    assert set(res["panel_diagnostics"]) == {"deepseek41", "gemma4", "gptoss120b", "inkling2mini", "kimi31pro", "qwen4"}
