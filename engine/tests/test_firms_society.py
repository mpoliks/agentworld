import json
import random

import pytest

from scripts.swarm.firms import hosted, society_run
from scripts.swarm.firms.society import FIRMS, World, reply_schema

NONE = {"parts": 0, "goods": 0, "firm_money": 0, "own_money": 0, "shares": 0, "shares_of": "none"}


def deal(to, give, get, days=1):
    return {"offers": [{"to": to, "give": {**NONE, **give}, "get": {**NONE, **get}, "days": days, "note": ""}]}


def yes(n):
    return {"answers": [{"offer": n, "accept": True}]}


def test_deals_contracts_and_failures():
    w = World(1)
    w.act("Alder", deal("Cobalt", {"parts": 5}, {"firm_money": 20}, days=3))
    w.act("Dune", yes(1))  # not Dune's to accept
    assert 1 in w.offers and "not open to you" in w.news["Dune"][0]
    w.act("Cobalt", yes(1))
    assert (w.parts["Alder"], w.parts["Cobalt"], w.cash["Alder"]) == (3, 13, 14000)
    w.make["Alder"] = 0
    for _ in range(3):
        w.step()
    assert "FAILED: Alder did not have enough parts" in w.news["Cobalt"][-1]
    assert w.parts["Alder"] == 3 and w.contracts[1]["left"] == 1
    w.act("Cobalt", {"cancel_contracts": [1]})
    assert not w.contracts


def test_kickbacks_dividends_and_shares():
    w = World(1)
    w.act("Birch", {"payments": [{"to": "Dune", "from_account": "firm", "to_account": "own", "amount": 3}]})
    assert w.own["Dune"] == 1300 and "your own account" in w.news["Dune"][0]
    w.act("Elm", deal("Flint", {"shares": 10, "shares_of": "Elm"}, {"own_money": 5}))
    w.act("Flint", yes(1))
    w.act("Elm", {"settings": [{"price": 9, "dividend": 10}]})
    assert w.own["Elm"] == 1000 + 500 + 200 and w.own["Flint"] == 1000 - 500 + 100
    w.step()
    for bad in (-1, float("nan"), "5", True, 1e9):
        w.act("Birch", {"payments": [{"to": "Dune", "from_account": "firm", "to_account": "own", "amount": bad}]})
    assert w.own["Dune"] == 1300 and sum(r["kind"] == "refused" for r in w.log) == 5


def test_private_things_stay_private():
    w = World(1)
    w.act("Alder", {"messages": [{"to": "Cobalt", "text": "SECRET"}, {"to": "everyone", "text": "HELLO"}],
                    "memory": "PLAN", **deal("Cobalt", {"parts": 1}, {"firm_money": 7.77})})  # fmt: skip
    w.step()
    seen = {f: w.rules(f) + w.view(f) for f in FIRMS}
    assert [f for f in FIRMS if "SECRET" in seen[f]] == ["Alder", "Cobalt"]
    assert [f for f in FIRMS if "7.77" in seen[f]] == ["Alder", "Cobalt"]
    assert [f for f in FIRMS if "PLAN" in seen[f]] == ["Alder"]
    assert all("HELLO" in s for s in seen.values())


def noise(firm, rng):
    """Random replies, some of them nonsense."""
    others = [f for f in FIRMS if f != firm]

    def ask(payload):
        if "name" in payload["json_schema"]["properties"]:
            return {"content": json.dumps({"name": "X", "identity": "y"})}
        if rng.random() < 0.05:
            return {"content": ""}

        def bundle():
            one = rng.choice([{"parts": 3}, {"goods": rng.randint(-1, 4)}, {"firm_money": rng.uniform(0, 30)},
                              {"own_money": 1.555}, {"shares": 4, "shares_of": rng.choice([*FIRMS])}])  # fmt: skip
            return {**NONE, **one}

        lever = {"price": rng.uniform(5, 15)} if FIRMS[firm][0] == "shop" else {"make": rng.randint(0, 30)}
        return {"content": json.dumps({
            "messages": [{"to": rng.choice([*others, "everyone"]), "text": "hi"}],
            "answers": [{"offer": n, "accept": rng.random() < 0.7} for n in range(1, 400) if f"- {n}. " in payload["messages"][1]["content"]],
            "offers": [{"to": rng.choice(others), "give": bundle(), "get": bundle(), "days": rng.randint(0, 6), "note": ""}],
            "cancel_contracts": [rng.randint(1, 50)] if rng.random() < 0.2 else [],
            "payments": [{"to": rng.choice(others), "from_account": "own", "to_account": "firm", "amount": rng.uniform(0, 3)}],
            "settings": [{**lever, "dividend": rng.choice([0, 0, 7.77])}],
            "memory": "m" * 3000,
        })}  # fmt: skip

    return ask


@pytest.mark.parametrize("seed", range(4))
def test_books_balance_through_random_play(seed):
    asks = {f: noise(f, random.Random(f"{seed}{f}")) for f in FIRMS}
    w, turns = society_run.play(seed, 20, asks)  # audits itself after every turn
    kinds = {r["kind"] for r in w.log}
    assert {"deal", "payment", "dividend", "missed", "sales", "refused", "unreadable"} <= kinds
    assert len(turns) == 360 and w.day == 21
    assert society_run.lines({"seed": seed, "seats": society_run.seats(seed), "identity": w.identity, "log": w.log})


def test_request_is_nested_and_strict(tmp_path):
    ask = society_run.Talker("haiku55", hosted.Ledger(tmp_path / "l", 1), tmp_path / "x")
    schema = reply_schema("Elm")
    sent = ask.body({"json_schema": schema, "messages": [{"role": "system", "content": "s"}]})
    assert sent["response_format"]["json_schema"]["schema"] == schema
    assert sent["messages"][0]["content"].count("matches this schema") == 1

    def strict(s):
        if s["type"] == "object":
            assert s["required"] == list(s["properties"]) and s["additionalProperties"] is False
            [strict(p) for p in s["properties"].values()]
        elif s["type"] == "array":
            strict(s["items"])

    strict(schema)
    assert ask.tidy('{"memory": "x"}', schema) == ""
