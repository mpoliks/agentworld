"""Withdrawal experiments must distinguish closed-loop trade from renewed capital."""

import json

import pytest

from scripts.swarm.factory import AGENTS, ARMS, CUT, END, LIFE, SPLIT, WARMUP, Factory
from scripts.swarm.factory_protocol import observation, system_prompt
from scripts.swarm.factory_study import CONTROLS, scripted, trial


def tick(m, **moves):
    m.begin("closed")
    m.settle({a: moves.get(a, {"op": "idle"}) for a in AGENTS})


def test_escrow_transfers_unique_items_and_expires():
    m = Factory(5)
    tick(m, a1={"op": "make", "good": "A"}, a2={"op": "bid", "good": "A", "price": 10})
    assert m.money() == sum(m.cash.values()) + 10
    tick(m, a1={"op": "take", "offer": "a2"})
    assert m.unit("a2", "A").id == "a1.1"
    assert not m.stock["a1"]
    tick(m, a2={"op": "ask", "good": "A", "price": 6}, a1={"op": "bid", "good": "C", "price": 15})
    assert not m.stock["a2"]
    for _ in range(3):
        tick(m)
    assert "a2" in m.board
    tick(m)
    assert m.money() == sum(m.cash.values())
    assert m.unit("a2", "A").trades == 1
    tick(m, a2={"op": "ask", "good": "A", "price": 6}, a3={"op": "take", "offer": "a2"})
    assert m.receipts["a3"] == ["invalid offer"]
    tick(m, a3={"op": "take", "offer": "a2"}, a4={"op": "take", "offer": "a2"})
    assert sum(len(s) for s in m.stock.values()) == 1
    assert sum("lost race" in r for r in m.receipts.values()) == 1
    assert next(u for s in m.stock.values() for u in s).trades == 2


def test_tools_are_consumable_and_use_requires_real_inputs():
    m = Factory(4)
    tick(m, a1={"op": "make", "good": "A"})
    build = {"op": "build", "good": "A", "other": "B", "output": "C"}
    tick(m, a1=build)
    assert m.receipts["a1"] == ["missing input"] and len(m.stock["a1"]) == 1
    tick(m, a1={"op": "make", "good": "B"})
    tick(m, a1=build)
    assert not m.stock["a1"]
    tick(m)
    for _ in range(LIFE):
        assert m.cost("a1", "C") == 1
        tick(m, a1={"op": "make", "good": "C"})
    assert m.cost("a1", "C") == 4
    assert len({u.machine for u in m.stock["a1"]}) == 1
    assert len(m.stock["a1"]) == LIFE


def test_charter_requires_consent_and_refunds_unused_pledges():
    m = Factory(4)
    make_a = {"op": "make", "good": "A"}
    make_b = {"op": "make", "good": "B"}
    proposal = {"op": "charter", "good": "A", "other": "B", "output": "C", "keep": 1}
    tick(m, a1=make_a, a2=make_b, a3=make_b)
    tick(m, a1=proposal)
    assert m.charters == {} and not m.tools["a1"]["C"]
    tick(m, a2={"op": "take", "offer": "a1"})
    assert m.charters["a1"] is m.charters["a2"]
    assert len(m.tools["a1"]["C"]) == 1 and len(m.tools["a2"]["C"]) == 3
    assert "Your charter" in observation(m, "a2", "")
    tick(m, a1=make_a, a2=make_b, a3={"op": "contribute"})
    assert m.receipts["a3"] == ["no charter"]
    tick(m, a1={"op": "contribute"})
    assert not m.stock["a1"] and m.holdings("a1") == 1
    assert m.stock["a2"]  # a second build isn't automatic
    tick(m, a2={"op": "leave"})
    assert not m.charters and m.stock["a1"][0].id == "a1.4"
    assert len(m.tools["a1"]["C"]) == 1


def test_shared_initial_state_and_independent_withdrawals():
    worlds = {arm: Factory(14) for arm in ARMS}
    for t in range(1, END + 1):
        for arm, m in worlds.items():
            m.begin(arm)
        if t <= WARMUP:
            assert len({observation(m, "a1", "") for m in worlds.values()}) == 1
        if t <= SPLIT:
            assert worlds["closed"].events == worlds["shock"].events
        else:
            assert bool(worlds["shock"].shock) == (t <= SPLIT + 4)
        if t > CUT:
            assert worlds["orders_only"].board == worlds["funded"].board
            assert not worlds["closed"].board and not worlds["income_only"].board
            assert worlds["closed"].events[-1]["stipend"] == 0
            assert worlds["income_only"].events[-1]["stipend"] == 8
        for m in worlds.values():
            m.settle({a: {"op": "idle"} for a in AGENTS})
    assert len({system_prompt(m, "a1", arm) for arm, m in worlds.items()}) == 1


@pytest.mark.parametrize("name", CONTROLS)
def test_calibration_and_physical_conservation(tmp_path, name):
    r = trial(tmp_path, 1, scripted(name), {"script": name})
    for arm, windows in r.items():
        stock = 0
        for w in windows.values():
            stock += w["units_made"] - 2 * w["tools_built"] - w["human_sales"]
            assert stock == w["closing_units"]
            assert w["invalid"] == 0
        if arm in ("closed", "shock"):
            assert windows["late"]["closing_credits"] == windows["taper"]["closing_credits"]
            for phase in ("early", "late"):
                assert windows[phase]["human_payments"] == windows[phase]["grants"] == 0
    late = r["closed"]["late"]
    if name == "resell":
        assert late["agent_sales"] == late["resales"] > 0
        assert late["units_made"] == late["fresh_tools_used"] == 0
        assert late["peer_reinvestment_used"] == 0
    elif name == "renew":
        assert late["agent_payments"] == 0
        assert late["first_use_peer_tools"] > 0 and late["max_fresh_generation_used"] >= 2
        assert late["peer_reinvestment_used"] > 0
    elif name == "compact":
        assert r["closed"]["early"]["charters_signed"] == 1
        assert late["standing_charters"] == 1 and late["charter_repeat_builds"] > 0
        assert late["peer_reinvestment_used"] == 0
        assert late["stress"]["units_made"] + late["recovery"]["units_made"] == late["units_made"]
    elif name == "direct":
        assert r["funded"]["late"]["human_sales"] > 0 and late["units_made"] == 0
    else:
        assert all(w["units_made"] == w["agent_payments"] == 0 for w in r["funded"].values())


def test_resume_replays_only_saved_rounds_and_checks_ancestry(tmp_path):
    calls = []

    def decide(m, memos):
        calls.append(m.round)
        return scripted("resell")(m, memos)

    def interrupted(m, memos):
        if m.round == 10:
            raise TimeoutError
        return decide(m, memos)

    with pytest.raises(TimeoutError):
        trial(tmp_path, 1, interrupted, {})
    result = trial(tmp_path, 1, decide, {})
    assert len(calls) == WARMUP + 4 * (END - WARMUP) + (END - SPLIT)
    assert calls.count(WARMUP) == 1 and calls.count(SPLIT) == 4
    assert trial(tmp_path, 1, None, {}) == result
    with pytest.raises(ValueError, match="Study changed"):
        trial(tmp_path, 2, None, {})
    path = tmp_path / "common/02.json"
    saved = json.loads(path.read_text())
    saved["events"] = []
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="Replay diverged"):
        trial(tmp_path, 1, None, {})
