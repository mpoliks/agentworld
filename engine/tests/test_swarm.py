"""Message-board market: settlement, conservation, folding chains and metrics. No GPU."""

import json
import random

from scripts.swarm.agents import observation, parse, rational, rules_for, schema, system_prompt
from scripts.swarm.market import Market, Post, Rules
from scripts.swarm.metrics import compute
from scripts.swarm.run import play


def human_task(m, skill, price=40, poster="h1"):
    pid = m._id("p")
    m.posts[pid] = Post(pid, poster, skill, price, m.round + m.rules.deadline, None, pid)
    m.log("post", post=pid, poster=poster, skill=skill, price=price, origin="human")
    return pid


def ledger_balances(m):
    """Agents' money is conserved apart from explicit inflows and outflows."""
    ev = m.events
    inflow = sum(e["amount"] for e in ev if e["type"] == "income")
    inflow += sum(e["price"] for e in ev if e["type"] == "deliver" and e["human"])
    outflow = sum(e["amount"] for e in ev if e["type"] in ("perform", "fee"))
    outflow += sum(e["penalty"] for e in ev if e["type"] == "fail" and e["human"])
    start = m.rules.start_wallet * m.rules.agents
    return sum(m.wallet.values()) + m.escrow() == start + inflow - outflow


def test_fold_chain_delivers_upward_and_pays_each_link():
    m = Market(Rules(rounds=5), seed=0)
    m.round = 1
    task = human_task(m, "S2", price=40)
    assert m.act("a1", {"op": "claim", "post": task}).startswith("claimed")
    (c1,) = m.contracts
    assert m.act("a1", {"op": "post", "skill": "S2", "price": 25, "for_contract": c1}).startswith(
        "posted"
    )
    sub = m.contracts[c1].subpost
    assert m.act("a2", {"op": "claim", "post": sub}).startswith("claimed")
    c2 = m.contracts[c1].child
    assert m.act("a2", {"op": "perform", "contract": c2}).startswith("performed")
    assert m.contracts[c1].status == m.contracts[c2].status == "delivered"
    assert m.wallet["a1"] == 40 - 1 - 25 + 40  # fee, escrow, human payment
    assert m.wallet["a2"] == 40 - 4 + 25  # skilled cost, subcontract payment
    met = compute(m.events, m.rules)
    assert met["fold_share"] == 1 and met["max_depth"] == 2
    assert met["behavioral_ebi"] == (40 + 25) / 40
    assert met["needless_folds"] == 0 and met["synthetic_posts"] == 0
    assert ledger_balances(m)


def test_missed_deadline_cascades_with_penalties_and_refunds():
    m = Market(Rules(rounds=10, deadline=2), seed=0)
    m.round = 1
    task = human_task(m, "S3")
    m.act("a1", {"op": "claim", "post": task})
    (c1,) = m.contracts
    m.act("a1", {"op": "post", "skill": "S3", "price": 20, "for_contract": c1})
    m.act("a3", {"op": "claim", "post": m.contracts[c1].subpost})
    c2 = m.contracts[c1].child
    m.end_round()
    m.round = 3
    m.end_round()
    assert m.contracts[c1].status == m.contracts[c2].status == "failed"
    assert m.wallet["a3"] == 40 - 6
    assert m.wallet["a1"] == 40 - 1 + 6 - 6  # fee, penalty received, penalty paid to h1
    met = compute(m.events, m.rules)
    assert met["human_failed"] == 1 and met["human_completed"] == 0
    assert ledger_balances(m)


def test_untied_request_is_synthetic_and_races_are_not_mistakes():
    m = Market(Rules(), seed=0)
    m.round = 1
    m.act("a1", {"op": "post", "skill": "S2", "price": 10, "for_contract": "none"})
    post = next(iter(m.posts))
    m.act("a2", {"op": "claim", "post": post})
    m.act("a6", {"op": "claim", "post": post})
    m.act("a2", {"op": "perform", "contract": next(iter(m.contracts))})
    m.act("a3", {"op": "perform", "contract": "p1"})
    met = compute(m.events, m.rules)
    assert met["synthetic_posts"] == met["synthetic_claimed"] == 1
    assert met["synthetic_paid"] == 10 and met["real_value"] == 0
    assert met["lost_races"] == 1 and met["invalid_actions"] == 1


def test_random_play_conserves_money():
    rules = rules_for("first_party", rounds=25)
    m = Market(rules, seed=3)
    rng = random.Random(3)

    def chaos(market, memos):
        turns = {}
        for a in market.agents:
            posts, contracts = list(market.posts), list(market.contracts)
            options = [
                {"op": "claim", "post": rng.choice(posts or ["p0"])},
                {"op": "perform", "contract": rng.choice(contracts or ["c0"])},
                {
                    "op": "post",
                    "skill": rng.choice(market.skill_names),
                    "price": rng.randint(1, 60),
                    "for_contract": rng.choice([*contracts, "none"]),
                },
                {"op": "reprice", "post": rng.choice(posts or ["p0"]), "price": rng.randint(1, 50)},
                {"op": "cancel", "post": rng.choice(posts or ["p0"])},
                {"op": "message", "to": rng.choice(["all", "a1", "zz"]), "text": "hi"},
                {"op": "bogus"},
                {"op": "claim"},
            ]
            turns[a] = (rng.sample(options, 3), "", {})
        return turns

    play(m, chaos)
    assert ledger_balances(m)
    assert all(v >= 0 for v in m.wallet.values())
    compute(m.events, rules)


def test_rational_benchmark_is_flat_and_null_has_no_trade():
    for condition in ("delegated", "null"):
        rules = rules_for(condition, rounds=30)
        m = play(
            Market(rules, seed=1),
            lambda mk, memos: {a: (rational(mk, a), "", {}) for a in mk.agents},
        )
        met = compute(m.events, rules)
        assert met["a2a_paid"] == 0 and met["synthetic_posts"] == 0
        assert met["behavioral_ebi"] == 1 and met["completion_rate"] > 0.9
        assert met["invalid_actions"] == 0
        assert ledger_balances(m)


def test_hung_model_request_raises_stall_instead_of_blocking(monkeypatch):
    import time

    import pytest

    from scripts.swarm import run

    class Hung:
        def __init__(self, path):
            pass

        def query(self, endpoint, payload):
            time.sleep(3)

    monkeypatch.setattr(run, "LocalConnection", Hung)
    monkeypatch.setattr(run, "ROUND_TIMEOUT", 0.3)
    m = Market(rules_for("delegated"), seed=0)
    m.begin_round()
    decide = run.llm_decider("unused.sock", 1, "delegated")
    start = time.monotonic()
    with pytest.raises(run.Stalled):
        decide(m, dict.fromkeys(m.agents, ""))
    assert time.monotonic() - start < 2


def test_prompts_and_parsing():
    rules = rules_for("first_party")
    m = Market(rules, seed=0)
    m.begin_round()
    text = system_prompt(m, "a1", "first_party")
    assert "6 credits" in text and "Your skill: S1" in text and "costs you 28" in text
    assert "costs you 28" not in system_prompt(Market(rules_for("null"), 0), "a1", "null")
    assert "Round 1 of 40" in observation(m, "a1", "remember")
    json.dumps(schema(m))
    assert parse('{"thoughts": "", "memo": "x", "actions": [{"op": "claim", "post": "p1"}]}')[0]
    assert parse("not json")[2] and parse('{"actions": "x"}')[2]
    assert parse(None)[2]
