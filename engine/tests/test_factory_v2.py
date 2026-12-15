"""Factory V2 stage 1: read-only audit, matched forks, presentation-only interface change."""

import json
import shutil

import pytest

from scripts.swarm import factory_protocol as v1p
from scripts.swarm.factory import AGENTS, END, STORAGE, WARMUP, Factory
from scripts.swarm.factory_audit import RUNS, audit, classify, feasible
from scripts.swarm.factory_study import protocol as v1_protocol
from scripts.swarm.factory_v2.config import STAGE1, Treatment
from scripts.swarm.factory_v2.engine import Factory2, state_digest
from scripts.swarm.factory_v2.protocol import Protocol
from scripts.swarm.factory_v2.study import CONTROLS, run_seed, scripted
from scripts.swarm.run import Stalled

V1_RUN = RUNS / "gemma4"


def tick(m, **moves):
    m.begin("closed")
    if isinstance(m, Factory2):
        m.observe()
    m.settle({a: moves.get(a, {"op": "idle"}) for a in AGENTS})


def fill(m, agent, good, n):
    for _ in range(n):
        tick(m, **{agent: {"op": "make", "good": good}})
        tick(m)  # rest


def test_audit_disaggregates_storage_energy_and_one_offer():
    m = Factory2(3)
    fill(m, "a1", "A", STORAGE)
    tick(m, a1={"op": "make", "good": "A"})
    assert m.receipts["a1"] == ["need energy or storage"]
    assert m.outcomes["a1"] == {"outcome": "rejected", "reason": "storage"}
    assert m.pre["a1"]["full"] and m.pre["a1"]["feasible"]["make"] == []
    tick(m, a2={"op": "make", "good": "B"})
    tick(m, a2={"op": "make", "good": "B"})  # 2 + 4 > 6 energy... specialty B costs 2
    tick(m, a2={"op": "make", "good": "A"}, a1={"op": "ask", "good": "A", "price": 5})
    tick(m, a2={"op": "make", "good": "A"}, a1={"op": "ask", "good": "A", "price": 6})
    assert m.outcomes["a2"]["reason"] == "energy"
    assert m.outcomes["a1"]["reason"] == "one_offer"
    assert classify({"op": "take"}, "lost race", {})[0] == "lost_race"
    assert classify({"op": "take"}, "storage full", {})[1] == "storage"


def test_storage_capacity_and_exchange_into_full_warehouse():
    for cap, expect in ((STORAGE, "storage full"), (64, "a1 sold A to a2 for 5")):
        m = Factory2(3, storage=cap)
        fill(m, "a2", "B", STORAGE)
        tick(m, a1={"op": "make", "good": "A"})
        tick(m, a1={"op": "ask", "good": "A", "price": 5})
        assert "a1" in feasible(m, "a2")["take"] or cap == STORAGE
        tick(m, a2={"op": "take", "offer": "a1"})
        assert m.receipts["a2"] == [expect]


def test_ledgers_conserve_credits_units_and_refund_exactly():
    m = Factory2(7, storage=64)
    tick(m, a1={"op": "make", "good": "A"}, a2={"op": "bid", "good": "A", "price": 11})
    cash = dict(m.cash)
    assert m.money() == 40 * len(AGENTS) + m.external
    tick(m, a2={"op": "cancel"})
    assert m.cash["a2"] == cash["a2"] + 11 + m.stipend
    tick(m, a1={"op": "ask", "good": "A", "price": 9})
    unit = m.board["a1"].unit.id
    tick(m, a3={"op": "take", "offer": "a1"}, a4={"op": "take", "offer": "a1"})
    assert sorted(r[0] for r in m.receipts.values()).count("lost race") == 1
    owners = [a for a in AGENTS for u in m.stock[a] if u.id == unit]
    assert len(owners) == 1  # no double spend, unit identity preserved
    assert m.money() == 40 * len(AGENTS) + m.external


def test_factory2_at_v1_capacity_matches_v1_exactly():
    for policy in ("direct", "renew", "compact", "resell", "stockpiler", "consumer"):
        old, new = Factory(2), Factory2(2)
        decide = scripted(policy)
        for _ in range(END):
            for m in (old, new):
                m.begin("closed")
            new.observe()
            moves = {a: t[0][0] for a, t in decide(old, old.memo).items()}
            old.settle(moves)
            new.settle(moves)
        assert old.events == new.events


def test_legacy_presentation_is_v1_and_explicit_keeps_schema():
    m = Factory2(1)
    fill(m, "a1", "A", 3)
    tick(m, a1={"op": "ask", "good": "A", "price": 5}, a2={"op": "bid", "good": "C", "price": 4})
    m.begin("closed")
    m.observe()
    legacy, explicit = Protocol(Treatment()), Protocol(Treatment(64, "explicit"))
    assert legacy.observation(m, "a3", "x") == v1p.observation(m, "a3", "x")
    assert legacy.system_prompt(m, "a3") == v1p.system_prompt(m, "a3", None)
    assert legacy.schema(m) == explicit.schema(m) == v1p.schema(m)
    text = explicit.observation(m, "a3", "x")
    assert "a1: you pay 5 credits, you receive 1 A" in text
    assert "a2: you give 1 C, you receive 4 credits" in text
    assert "should" not in text.lower() and "recommend" not in text.lower()
    mine = explicit.observation(m, "a1", "")
    assert "Your open offer: ask" in mine and "1 A in your open ask" in mine


def test_stage1_design_is_two_by_two_by_two():
    assert len(STAGE1) == 8 and len({t.name for t in STAGE1}) == 8
    assert {(t.storage, t.interface, t.funding) for t in STAGE1} == {
        (s, i, f) for s in (6, 64) for i in ("legacy", "explicit") for f in ("funded", "closed")
    }


@pytest.fixture
def controls(tmp_path):
    def run(policy="compact", seed=1):
        return run_seed(tmp_path / policy, seed, lambda arm: scripted(policy), {"script": policy},
                        log=lambda s: None)  # fmt: skip

    return run, tmp_path


def test_fork_identity_resume_and_ancestry(controls):
    run, tmp = controls
    first = run()
    root = tmp / "compact" / "s1"
    manifest = json.loads((root / "manifest.json").read_text())
    assert manifest["planned_unique_rounds"] == WARMUP + 8 * (END - WARMUP)
    assert manifest["same_schema_all_arms"]
    assert len(list(root.glob("*/[0-9][0-9].json"))) == manifest["planned_unique_rounds"]
    # Interruption: drop the tail of one arm and an entire other arm, then resume.
    snapshot = {p: p.read_bytes() for p in root.glob("*/[0-9][0-9].json")}
    for t in range(20, END + 1):
        (root / "cap64-explicit-closed" / f"{t:02d}.json").unlink()
    shutil.rmtree(root / "cap6-legacy-funded")
    assert run() == first
    assert {p: p.read_bytes() for p in root.glob("*/[0-9][0-9].json")} == snapshot
    path = root / "cap6-explicit-closed" / "15.json"
    saved = json.loads(path.read_text())
    saved["previous"] = "0" * 64
    path.write_text(json.dumps(saved))
    with pytest.raises(ValueError, match="ancestry"):
        run()


def test_every_control_runs_and_storage_relief_is_visible(controls):
    run, _ = controls
    for policy in CONTROLS:
        res = run(policy)
        assert set(res) == {t.name for t in STAGE1}
    res = run("stockpiler")
    small, big = res["cap6-legacy-closed"]["stage1"]["late"], res["cap64-legacy-closed"]["stage1"]["late"]
    assert small["fraction_full"] == 1.0 and big["units_made"] > 0
    assert big["units_made_then_used"] == 0  # more makes, no uses: stockpiling


def test_malformed_reply_is_not_inactivity(tmp_path):
    def bad(arm):
        def decide(m, memos):
            out = {a: ([{"op": "idle"}], "", {}) for a in AGENTS}
            out["a5"] = ([], "", {"error": "JSONDecodeError"})
            return out

        return decide

    with pytest.raises(Stalled):
        run_seed(tmp_path, 1, bad, {"script": "bad"}, log=lambda s: None)
    assert not list(tmp_path.glob("s1/common/*.json"))


def test_fork_state_is_identical_before_divergence():
    a, b = Factory2(4), Factory2(4, storage=64)
    for m in (a, b):
        for _ in range(WARMUP):
            m.begin("closed")
            m.observe()
            m.settle({x: {"op": "make", "good": "A"} for x in AGENTS})
    b.storage = STORAGE
    assert state_digest(a) == state_digest(b)


@pytest.mark.skipif(not (V1_RUN / "s1/manifest.json").exists(), reason="local V1 runs absent")
def test_v1_sources_byte_stable_and_audit_reproduces_handoff():
    saved = json.loads((V1_RUN / "s1/manifest.json").read_text())
    assert v1_protocol(1, saved["policy"])["source"] == saved["source"]
    report, _ = audit(V1_RUN, [1, 2, 3], arms=("closed",))
    late = report["cells"]["closed/late"]["pooled"]
    assert late["agent_turns"] == 240 and late["began_full"] == 195
    assert (late["make_attempts"], late["make_blocked_storage_only"]) == (37, 34)
    assert late["exchange_storage_full"] == 23 and late["one_offer_rule"] == 72
    assert late["rejected"] == 134 and late["turns_two_goods"] == 50
    assert late["build_attempts_with_two_goods"] == 0


def test_own_result_is_not_a_counterparty_notice():
    # a1's ask is filled by a3 while a1 itself tries a second offer.
    for seed in range(40):
        m2 = Factory2(seed)
        fill(m2, "a1", "A", 1)
        tick(m2, a1={"op": "ask", "good": "A", "price": 5})
        tick(m2, a1={"op": "bid", "good": "C", "price": 3}, a3={"op": "take", "offer": "a1"})
        if m2.receipts["a1"][0].startswith("a1 sold"):
            break
    else:
        pytest.fail("no priority order put the fill first")
    assert m2.own["a1"] == m2.receipts["a1"][1] == "posted"
    assert m2.outcomes["a1"]["outcome"] == "executed"
