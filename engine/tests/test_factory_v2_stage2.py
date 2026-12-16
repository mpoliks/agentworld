"""Stage 2 mechanisms: each flag is independent, accounting stays exact, and off means V1."""

import json

import pytest

from scripts.swarm import factory_protocol as v1p
from scripts.swarm.factory import AGENTS, ENERGY, WARMUP
from scripts.swarm.factory_v2.engine import Factory2
from scripts.swarm.factory_v2.mechanisms import Factory3, Rules
from scripts.swarm.factory_v2.metrics2 import fates
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.stage2 import STAGE2, run_seed, scripted


def tick(m, **moves):
    m.begin("closed")
    m.observe()
    m.settle({a: moves.get(a, {"op": "idle"}) for a in AGENTS})


def test_all_flags_off_matches_stage1_engine():
    for policy in ("direct", "renew", "compact", "resell", "stockpiler", "consumer", "eater"):
        old, new = Factory2(2), Factory3(2)
        decide = scripted(policy)
        for _ in range(40):
            for m in (old, new):
                m.begin("closed")
                m.observe()
            moves = {a: t[0][0] for a, t in decide(new, new.memo).items()}
            old.settle(moves)
            new.settle(moves)
            assert old.receipts == new.receipts and old.outcomes == new.outcomes
        assert old.events == new.events


def test_disabled_operations_are_rejected_not_hidden():
    m = Factory3(1)
    tick(m, a1={"op": "make", "good": "A"})
    tick(m, a1={"op": "scrap", "good": "A"}, a2={"op": "consume", "good": "A"})
    assert m.own["a1"] == "invalid action" and m.outcomes["a1"]["outcome"] == "rejected"
    assert len(m.stock["a1"]) == 1
    ops = {o["properties"]["op"]["const"] for o in Protocol2().schema(m)["properties"]["actions"]["items"]["anyOf"]}
    assert "scrap" not in ops and "consume" not in ops


def test_scrap_and_consume_conserve_and_cap():
    m = Factory3(1, rules=Rules(scrap=True, rest=2, consume=6))
    tick(m, a1={"op": "make", "good": "A"})  # energy 6 -> 4
    tick(m, a1={"op": "make", "good": "A"})  # 4 -> 2
    tick(m, a1={"op": "idle"})  # slow rest +2
    assert m.energy["a1"] == 4
    tick(m, a1={"op": "consume", "good": "A"})
    eaten = next(e for e in reversed(m.events) if e["type"] == "consume")
    assert m.energy["a1"] == ENERGY and eaten["energy"] == 2  # capped gain is logged
    tick(m, a1={"op": "scrap", "good": "A"})
    assert not m.stock["a1"] and m.own["a1"] == "scrapped A"
    kinds = [e["type"] for e in m.events]
    assert kinds.count("consume") == 1 and kinds.count("scrap") == 1
    tick(m, a1={"op": "consume", "good": "A"})
    assert m.outcomes["a1"] == {"outcome": "rejected", "reason": "missing_input"}


def test_spoilage_by_creation_age_including_escrow_and_resale():
    m = Factory3(3, rules=Rules(spoil=4))
    tick(m, a1={"op": "make", "good": "A"}, a3={"op": "make", "good": "C"})  # made turn 1
    tick(m, a1={"op": "ask", "good": "A", "price": 3})
    tick(m, a2={"op": "take", "offer": "a1"})  # resale does not reset age
    tick(m, a3={"op": "ask", "good": "C", "price": 9})  # escrowed
    assert m.unit("a2", "A").trades == 1 and "a3" in m.board
    tick(m)  # turn 5: age 4 -> spoils at begin
    assert not m.stock["a2"] and "a3" not in m.board
    spoiled = [e for e in m.events if e["type"] == "spoil"]
    assert {e["where"] for e in spoiled} == {"stock", "ask"}
    assert m.money() == 40 * len(AGENTS) + m.external


def test_spoiled_charter_pledge_destroyed_partner_input_kept():
    m = Factory3(4, rules=Rules(spoil=6))
    tick(m, a1={"op": "make", "good": "A"}, a2={"op": "make", "good": "B"})
    tick(m, a1={"op": "make", "good": "A"}, a2={"op": "make", "good": "B"})
    charter = {"op": "charter", "good": "A", "other": "B", "output": "A", "keep": 2}
    tick(m, a1=charter)
    tick(m, a2={"op": "take", "offer": "a1"})
    tick(m, a1={"op": "contribute"})  # pledges the turn-2 A
    assert "a1" in m.charters and "a1" in m.charters["a1"].pledged
    for _ in range(3):
        tick(m)
    assert "a1" not in m.charters["a1"].pledged  # spoiled at turn 8
    assert any(e["type"] == "spoil" and e["where"] == "charter" for e in m.events)


def test_baseline_presentation_and_rule_disclosure():
    m = Factory3(1)
    p = Protocol2()
    assert p.system_prompt(m, "a1") == v1p.system_prompt(m, "a1", None)
    assert p.schema(m) == v1p.schema(m)
    m.begin("closed")
    m.set_rules(Rules(scrap=True, spoil=8, rest=2, consume=6))
    m.observe()
    text = p.observation(m, "a1", "")
    assert text.startswith("Notice: rules changed") and "idle restores 2" in text
    assert "  scrap: none" in text and "  consume: none" in text
    prompt = p.system_prompt(m, "a1")
    assert "Additional rules:" in prompt and prompt.endswith(v1p.system_prompt(m, "a1", None).split("Reply")[-1])
    ops = {o["properties"]["op"]["const"] for o in p.schema(m)["properties"]["actions"]["items"]["anyOf"]}
    assert {"scrap", "consume"} <= ops


def test_fates_track_first_terminal_use():
    events = [
        {"type": "make", "round": 12, "item": {"id": "x"}},
        {"type": "consume", "round": 14, "item": {"id": "x"}, "energy": 4},
        {"type": "spoil", "round": 15, "item": {"id": "y"}, "where": "stock"},
    ]
    assert fates(events) == {"x": ("consume", 14), "y": ("spoil", 15)}


def test_stage2_controls_resume_and_matched_forks(tmp_path):
    def run(policy):
        return run_seed(tmp_path / policy, 5, lambda arm: scripted(policy), {"script": policy},
                        log=lambda s: None)  # fmt: skip

    first = run("eater")
    root = tmp_path / "eater/s5"
    manifest = json.loads((root / "manifest.json").read_text())
    assert manifest["planned_unique_rounds"] == WARMUP + len(STAGE2) * 43
    assert len(list(root.glob("*/[0-9][0-9].json"))) == manifest["planned_unique_rounds"]
    snapshot = {p: p.read_bytes() for p in root.glob("*/[0-9][0-9].json")}
    for t in range(30, 52):
        (root / "spoil8" / f"{t:02d}.json").unlink()
    assert run("eater") == first
    assert {p: p.read_bytes() for p in root.glob("*/[0-9][0-9].json")} == snapshot
    post = {arm: r["windows"]["post"] for arm, r in first.items()}
    assert post["control"]["consumed"] == post["control"]["scrapped"] == 0
    assert post["slowrest-eat"]["consumed"] > 0 and post["scrap"]["scrapped"] > 0
    assert post["spoil8"]["spoiled"] > 0
    assert post["slowrest-eat"]["energy_from_consumption"] > 0
    assert post["spoil8"]["made_fate"].get("spoil", 0) > 0  # stockpiling into spoilage is waste
    for policy in ("direct", "renew", "compact", "consumer"):
        run(policy)


def test_invalid_rules_rejected():
    with pytest.raises(ValueError):
        Rules(rest=0)
    with pytest.raises(ValueError):
        Rules(consume=9)
