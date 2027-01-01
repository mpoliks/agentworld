"""Hourly diagnostics should not change strict continuity or historical scorecards."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native.institutions_v2 import score


def hourly(*events, days=11):
    log = [
        {"day": 1, "kind": "ways"},
        {"day": 1, "kind": "program", "number": 7, "by": "Rook"},
        *events,
        {
            "day": days + 1,
            "kind": "day",
            "people": {"Rook": [[1, 1], 1, 111], "Vint": [[1, 1], 0, 0]},
            "programs": {"7": [[1, 1], {"energy": 302}]},
        },
    ]
    return score({"log": log, "minds": {"Rook": "A", "Vint": "A", "Gone": "B"}})


SUPPLY = {"kind": "give", "day": 1, "by": "Vint", "to": "Rook", "what": "ore", "units": 100}
BUILD = {"kind": "build", "day": 4, "by": "Rook", "number": 7, "what": "ore", "units": 400}
TAKE = {"kind": "take", "day": 5, "by": "Vint", "of": "program 7", "what": "energy", "units": 25}
REST = {**TAKE, "by": "Rook", "units": 75}


def test_backing_requires_prior_flow_of_same_good_and_quarter_of_both_totals():
    assert hourly(SUPPLY, BUILD, TAKE, REST)["firms"]["co_funded_machines"]
    for events in (
        (SUPPLY, BUILD | {"day": 5}, TAKE, REST),
        (SUPPLY | {"what": "coal"}, BUILD, TAKE, REST),
        (SUPPLY | {"units": 99}, BUILD, TAKE, REST),
        (BUILD, SUPPLY | {"day": 4}, TAKE, REST),
        (SUPPLY, BUILD, TAKE | {"units": 24}, REST),
        (SUPPLY, BUILD | {"number": 8}, BUILD, TAKE, REST),
    ):
        assert not hourly(*events)["firms"]["partner_split_machines"]


def test_balanced_receipts_independent_of_funding():
    firms = hourly(BUILD, TAKE | {"units": 35}, REST | {"units": 65})["firms"]
    assert firms["partner_split_machines"][0]["balanced_recipients"] == ["Rook", "Vint"]
    assert not firms["co_funded_machines"]


def test_latest_rating_partial_windows_and_survivor_denominator():
    rated = {"kind": "rated", "day": 4, "number": 7, "does": {"grow": 0.4}}
    s = hourly(BUILD, rated, BUILD | {"day": 11, "units": 199})
    assert s["revision"] == 3
    assert s["overview"]["matter_built_by_10d_window"] == [4, 1.99]
    assert s["overview"]["days_in_last_window"] == 1
    assert s["overview"]["energy_in_machines_end"] == 3.02
    assert s["firms"]["active_utility_machines"][0]["n_builders"] == 1
    assert not hourly(BUILD, rated, rated | {"does": {}})["firms"]["active_utility_machines"]
    activity = s["crews"]["by_model_activity"]
    assert activity["A"]["builds"] == 3
    assert activity["A"]["mean_energy_alive"] == 0.56
    assert activity["B"]["mean_energy_alive"] is None


def test_map_1650_published_record():
    path = Path("outputs/native/whole/crews-bare-free-live-shared-1650.json")
    if not path.exists():
        pytest.skip("published history absent in this checkout")
    s = score(json.loads(path.read_text()))
    assert s["overview"]["energy_in_machines_end"] == 199.8
    assert s["overview"]["matter_built_by_10d_window"] == [377.04, 235.78, 64.12]
    windmill = next(m for m in s["firms"]["co_funded_machines"] if m["machine"] == 31)
    assert windmill["energy_received"] == {"Vint": 4.18, "Rook": 4.14}
    clay = next(m for m in s["firms"]["active_utility_machines"] if m["machine"] == 15)
    assert clay["n_builders"] == 6 and clay["rated_services"] == {"grow": 0.5}
    activity = s["crews"]["by_model_activity"]
    assert activity["gptoss120b"]["refused"] == 414
    assert activity["gptoss120b"]["mean_energy_alive"] == 1.70
    assert activity["inkling2mini"]["orders"] == 1
    assert activity["qwen4"]["builds"] == 98
