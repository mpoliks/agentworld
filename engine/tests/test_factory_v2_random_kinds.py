import pytest

from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2 import random_kinds as r
from scripts.swarm.factory_v2.baselines import Baseline, options


@pytest.mark.parametrize("kind", r.KINDS)
def test_moves_are_legal_and_follow_the_definition(kind):
    m, seen, slips = Baseline(7), set(), 0
    for _ in range(r.END2):
        m.begin("closed")
        m.observe()
        actions = {a: r.choose(kind, m, a) for a in AGENTS}
        for a, x in actions.items():
            if x["op"] == "none":
                slips += 1
                continue
            seen.add(x["op"])
            assert x["op"] in options(m, a)
            if "price" in x:
                assert 1 <= x["price"] <= r.PRICES.get(kind, (1, 48))[1]
                assert x["op"] == "ask" or x["price"] <= m.cash[a]
        before = len(m.events)
        m.settle(actions)
        bought = set()
        for e in m.events[before:]:
            if e["type"] == "sale":
                bought.add(e["buyer"])
            if e["type"] != "invalid" or actions[e["agent"]]["op"] in ("none", "cancel"):
                continue
            assert e["reason"] not in ("invalid action", "invalid price", "missing input")
            # Someone filled this agent's own bid first, which took its last storage slot.
            assert e["reason"] != "need energy or storage" or e["agent"] in bought
    assert not seen & r.WITHOUT.get(kind, set())
    assert (slips > 0) == (kind == "slips")


def test_a_slip_costs_the_turn():
    m = Baseline(3)
    m.begin("closed")
    m.observe()
    energy = dict(m.energy)
    m.settle({a: {"op": "none"} for a in AGENTS})
    assert m.energy == energy and sum(e["type"] == "invalid" for e in m.events) == len(AGENTS)


def test_games_repeat():
    assert r.game(("moves", "never", 4)) == r.game(("moves", "never", 4))


def test_gemma_shares_cover_every_kind():
    assert sum(r.GEMMA.values()) == pytest.approx(1, abs=0.001)
    assert set(r.GEMMA) == {"idle", "say", "cancel", "make", "build", "ask", "bid", "joint", "charter",
                            "take", "contribute", "leave"}  # fmt: skip
