from scripts.swarm.factory import AGENTS, ENERGY, START
from scripts.swarm.factory_v2 import baselines as b
from scripts.swarm.factory_v2.mechanisms import Rules
from scripts.swarm.factory_v2.stage2 import Arm, run_seed, scripted


def test_same_game_as_the_study_runner(tmp_path):
    for funding, buyers in (("closed", "leave"), ("funded", "stay")):
        # The study runner always warms up under `closed`, which is the same for turns 1-8.
        got = run_seed(tmp_path / funding, 5, lambda arm: scripted("direct"), {},
                       (Arm("x", Rules(), funding),), b.END2, log=lambda s: None)["x"]["windows"]["post"]  # fmt: skip
        mine = b.game(("direct", buyers, 5))
        assert {k: got[k] for k in b.KEEP} == {k: mine[k] for k in b.KEEP}


def test_never_has_no_outside_money_or_orders():
    m = b.Baseline(3)
    for _ in range(12):
        m.begin("never")
        m.observe()
        assert not m.board and m.stipend == 0
        m.settle({a: {"op": "idle"} for a in AGENTS})
    assert m.external == 0 and m.money() == START * len(AGENTS)


def test_random_players_only_choose_legal_moves_and_repeat():
    for player in ("random", "careful"):
        first = b.game((player, "leave", 7))
        assert first == b.game((player, "leave", 7))
        assert first["units_made"] > 0
    m = b.Baseline(7)
    for _ in range(b.END2):
        m.begin("closed")
        m.observe()
        actions = {a: b.move("random", m, a) for a in AGENTS}
        assert all(x["op"] in b.options(m, a) for a, x in actions.items())
        before = len(m.events)
        m.settle(actions)
        # A legal choice fails only if someone else moved first; a cancel does if its offer was just taken.
        bad = {e["reason"] for e in m.events[before:]
               if e["type"] == "invalid" and actions[e["agent"]]["op"] != "cancel"}  # fmt: skip
        assert not bad & {"invalid action", "need energy or storage", "invalid price", "missing input"}


def test_careful_never_rests_when_full():
    m = b.Baseline(9)
    for _ in range(20):
        m.begin("closed")
        m.observe()
        actions = {a: b.move("careful", m, a) for a in AGENTS}
        legal = {a: [o for o in b.options(m, a) if o not in ("say", "cancel", "leave", "idle")] for a in AGENTS}
        assert all(m.energy[a] < ENERGY or not legal[a] for a in AGENTS if actions[a]["op"] == "idle")
        m.settle(actions)


def test_ceiling_bounds_the_cycler():
    # One agent, 40 turns: 24 units, 12 builds, 3 rests is 39 turns; 25 would need 25 + 13 + 4.
    assert b.ceiling(40, 1) == 24
    assert 0.8 * b.ceiling() < b.game(("cycler", "leave", 1))["made_then_used"] <= b.ceiling()
    assert b.game(("idle", "leave", 1))["made_then_used"] == 0
