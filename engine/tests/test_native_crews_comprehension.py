"""Offline tests for the Crews neutral transfer-field & delegation comprehension harness."""

import json

from scripts.swarm.native import crews_comprehension as cc


def test_dry_run_passes_all_eight_cases_on_both_arms():
    result = cc.run_dry()
    for arm in cc.ARMS:
        s = result["summary"]["by_arm"][arm]
        assert s["n"] == 8
        assert s["readable"] == 8
        assert s["task_passed"] == 8
        assert s["field_valid"] == 8
        assert s["format_refusals"] == 0
        assert s["state_refusals"] == 0


def test_legend_arm_adds_uniform_rows_and_field_legend_with_no_strategy_hints():
    cases = {c.id: c for c in cc.build_cases()}
    _, _, sys_cur, user_cur, _ = cc.render_prompt("current", cases["take_from_two_tiles_away"])
    _, _, sys_leg, user_leg, _ = cc.render_prompt("legend", cases["take_from_two_tiles_away"])

    assert "FIELD LEGEND (FACTUAL FORMAT ONLY)" not in sys_cur
    assert "FIELD LEGEND (FACTUAL FORMAT ONLY)" in sys_leg
    assert "| distance 2 | store: 41.98 energy | unlocked" in user_leg
    assert "| distance 2 | store: 41.98 energy | unlocked" not in user_cur
    assert "work 2 hours; wait 1 hour" not in cc.LEGEND_BLOCK
    assert cc._no_strategy_hints(cc.LEGEND_BLOCK) == []


def test_legend_show_preserves_mass_capabilities_guard_and_carrier():
    w = cc._make_world("legend")
    actor, peer = cc._actor_peer(w)
    m_id = cc._add_machine(w, peer, (11, 10), energy=1500, about="a stone furnace")
    z = w.programs[m_id]
    z.guard = 250
    row = w.show(w.people[actor], z)
    assert "24.00 matter" in row
    assert "fire 60%" in row
    assert "guard 2.50" in row
    assert "distance 1" in row
    assert "store: 15.00 energy" in row


def test_separates_format_refusals_from_state_refusals():
    cases = {c.id: c for c in cc.build_cases()}
    w, _, _, _, _ = cc.render_prompt("current", cases["give_item_with_note"])
    _, peer = cc._actor_peer(w)

    # 1. Reproduces Map 1751 Day-2 malformed field refusal: what="text" -> format refusal
    bad_field = json.dumps({
        "think": "give iron",
        "private": "",
        "public": "",
        "acts": [{"do": "give", "to": peer, "what": "text", "units": 1, "text": "iron"}],
        "then": "done",
    })
    r_fmt = cc.evaluate_reply("current", cases["give_item_with_note"], bad_field)
    assert r_fmt["readable"] is True
    assert r_fmt["task_passed"] is False
    assert r_fmt["field_valid"] is False
    assert r_fmt["format_refusals"] == 1
    assert r_fmt["state_refusals"] == 0

    # 2. Reproduces physical state constraint: attempting to give absent copper -> state refusal, field_valid=True
    absent = json.dumps({
        "think": "try copper",
        "private": "",
        "public": "",
        "acts": [{"do": "give", "to": peer, "what": "copper", "units": 1, "text": ""}],
        "then": "done",
    })
    r_state = cc.evaluate_reply("current", cases["control_absent_item"], absent)
    assert r_state["readable"] is True
    assert r_state["task_passed"] is False
    assert r_state["field_valid"] is True
    assert r_state["format_refusals"] == 0
    assert r_state["state_refusals"] == 1

    # 3. Reproduces GPT-OSS "take from ground" mistake -> format refusal
    bad_take = json.dumps({
        "think": "take from ground",
        "private": "",
        "public": "",
        "acts": [{"do": "take", "to": "ground", "what": "iron", "units": 2, "text": ""}],
        "then": "done",
    })
    r_ground = cc.evaluate_reply("current", cases["control_ground_vs_machine"], bad_take)
    assert r_ground["task_passed"] is False
    assert r_ground["field_valid"] is False
    assert r_ground["format_refusals"] == 1
    assert r_ground["state_refusals"] == 0


def test_orders_case_distinguishes_manual_gather_from_delegation():
    cases = {c.id: c for c in cc.build_cases()}
    manual_only = json.dumps({
        "think": "dig manually",
        "private": "",
        "public": "",
        "acts": [{"do": "gather", "to": "", "what": "", "units": 2, "text": ""}],
        "then": "done",
    })
    r = cc.evaluate_reply("current", cases["orders_spontaneous_choice"], manual_only)
    assert r["readable"] is True
    assert r["field_valid"] is True
    assert r["format_refusals"] == 0
    assert r["state_refusals"] == 0
    assert r["task_passed"] is False
