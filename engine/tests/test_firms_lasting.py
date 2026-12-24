"""An economy that lasts: notebooks, looking things up, paying for both, loans, and new firms, with scripted agents."""

import json
import random

import pytest

from scripts.swarm.firms import lasting_run as run
from scripts.swarm.firms.lasting import DESK, PAGE, PAGES, Lasting

STAFF = run.STAFFED


def fresh(read=0.5):
    return Lasting(7, STAFF, 0.5, read, 0.5)


def next_day(w):
    day = w.day
    while w.day == day:
        w.step()


def test_credits_buy_context_and_time_for_the_whole_firm_until_it_stops_paying():
    w = fresh()
    w.pages["Elm 2"] = {"a": "x" * 3000, "b": "y" * 3000}
    both = {"desk": [{"pages": ["a", "b"], "old_messages": 0}]}
    w.act("Elm 2", both)
    assert w.desk["Elm 2"] == []
    w.act("Elm 1", {"capacity": [{"extra_desk_spaces": 1, "noon_turn": True}]})
    w.act("Elm 2", both)
    assert w.desk["Elm 2"] == ["a", "b"] and "y" * 3000 in w.view("Elm 2")
    w.step()
    assert w.times[w.time] == "noon" and set(w.ready()) == set(w.firms["Elm"].people)
    w.meter["Elm"] = 0
    next_day(w)
    assert w.spent["Elm"][-1] == 50 + 150 and w.spent["Birch"][-1] == 0
    w.act("Elm 3", {"capacity": [{"extra_desk_spaces": 0, "noon_turn": False}]})
    assert "y" * 3000 not in w.view("Elm 2") and w.desk["Elm 2"] == ["a"]
    w.step()
    assert w.ready() == []


def test_opening_a_line_costs_150_and_customers_are_twice_as_many():
    w = fresh()
    w.act("Birch boss", {"lines": [{"line": "shop", "do": "open"}, {"line": "goods", "do": "open"}]})
    f = w.firms["Birch"]
    assert f.cash == 24000 - 15000 and set(f.lines) == {"parts", "shop"}
    w.audit()
    shops = [w.firms[n] for n in ("Elm", "Flint", "Heron")]
    for s in shops:
        s.goods = 200
    asked, _ = w.shared(shops)
    assert 25 <= sum(asked.values()) <= 65
    shops[0].plan["shop"], shops[1].goods, shops[2].goods = 2300, 0, 0
    asked, sold = w.shared(shops)
    assert asked["Elm"] == sold["Elm"] == 0 < asked["Flint"]
    shops[0].plan["shop"] = 1625
    total = [0, 0]
    for w.day in range(1, 60):
        asked, sold = w.shared(shops)
        total[0] += sold["Elm"]
        total[1] += w.wave() * 6
    w.day = 1
    assert 0.4 < total[0] / total[1] < 0.6 and w.layers == 3 and "30 to 60 customers" in w.rules("Elm 1")


def test_notebook_keeps_only_what_is_written_and_shows_only_the_desk():
    w = fresh()
    me = "Birch boss"
    w.act(me, {"notebook": [{"page": "prices", "do": "write", "text": "parts 2.00"}, {"page": "Cobalt", "do": "write", "text": "pays late"}],
               "desk": [{"pages": ["prices"], "old_messages": 0}]})  # fmt: skip
    view = w.view(me)
    assert "parts 2.00" in view and "pays late" not in view and "Cobalt (9 characters)" in view
    assert w.look(me, {"what": "page", "which": "Cobalt"}) == "pays late" and "no page" in w.look(me, {"what": "page", "which": "x"})
    w.act(me, {"notebook": [{"page": "prices", "do": "add", "text": "goods 5"}, {"page": "big", "do": "write", "text": "x" * (PAGE + 1)}]})
    assert w.pages[me] == {"prices": "parts 2.00\ngoods 5", "Cobalt": "pays late"}
    w.act(me, {"notebook": [{"page": "prices", "do": "delete", "text": ""}]})
    assert w.desk[me] == [] and "prices" not in w.pages[me]
    w.pages[me] = {str(i): "y" * PAGE for i in range(PAGES)}
    w.act(me, {"notebook": [{"page": "one more", "do": "write", "text": "z"}], "desk": [{"pages": [str(i) for i in range(DESK // PAGE + 1)], "old_messages": 0}]})
    assert "one more" not in w.pages[me] and w.desk[me] == []


def test_firms_pay_for_what_they_write_and_reread():
    bills = {}
    for read in (0.0, 0.5):
        w = fresh(read)
        me = "Birch boss"
        w.act(me, {"notebook": [{"page": "a", "do": "write", "text": "x" * 4000}], "desk": [{"pages": ["a"], "old_messages": 0}]})
        w.view(me)
        w.used(me, 2000)
        before = w.seen["Birch", "read"]
        next_day(w)
        bills[read] = w.spent["Birch"][-1]
        assert before == pytest.approx(1000, abs=3) and any("attention" in x for x in w.news[me])
    assert bills[0.0] == 100 and bills[0.5] == pytest.approx(150, abs=1)


def test_new_messages_are_seen_once_and_old_ones_by_choice():
    w = fresh()
    w.act("Cobalt boss", {"messages": [{"to": "Birch", "text": "need parts"}]})
    w.step()
    first = w.view("Birch boss")
    assert "need parts" in first.split("OLD MESSAGES")[0]
    w.act("Birch boss", {"desk": [{"pages": [], "old_messages": 0}]})
    w.step()
    assert "need parts" not in w.view("Birch boss")
    assert "need parts" in w.look("Birch boss", {"what": "messages", "which": "cobalt"}) and "need parts" not in w.look("Heron boss", {"what": "messages", "which": ""})


def test_loans_move_money_are_repaid_and_failures_are_public():
    w = fresh()
    w.act("Birch boss", {"loans": [{"to": "Cobalt", "lend": 50, "repay_a_day": 10, "days": 6}]})
    n = next(iter(w.asks))
    a, b = w.firms["Birch"].cash, w.firms["Cobalt"].cash
    w.act("Heron boss", {"loan_answers": [{"loan": n, "accept": True}]})
    assert n in w.asks
    w.act("Cobalt boss", {"loan_answers": [{"loan": n, "accept": True}]})
    assert (w.firms["Birch"].cash, w.firms["Cobalt"].cash) == (a - 5000, b + 5000)
    next_day(w)
    assert w.loans[n]["left"] == 5 and "none" in w.record("Cobalt")
    w.outside -= w.firms["Cobalt"].cash - 300
    w.firms["Cobalt"].cash = 300
    next_day(w)
    assert "repaid 3.00 of 10.00 due to Birch" in w.look("Elm 1", {"what": "firm", "which": "Cobalt"})


def test_a_failed_firm_is_replaced_by_new_people():
    w = fresh()
    for name in ("Cedar", "Heron"):
        w.outside -= w.firms[name].cash
        w.firms[name].cash = 0
        w.firms[name].parts = w.firms[name].goods = 0
        w.firms[name].plan = dict.fromkeys(w.firms[name].plan, 0)
    for _ in range(3 * 8):
        w.step()
    new = [r for r in w.log if r["kind"] == "founded"]
    assert [(r["after"], len(r["people"])) for r in new] == [("Cedar", 4), ("Heron", 1)]
    for r in new:
        f = w.firms[r["firm"]]
        assert f.open and all(p in w.ready() and p in w.view(p) + w.rules(p) for p in f.people) and w.schema(f.people[0])
    assert w.firms[new[0]["firm"]].plant == w.firms["Birch"].plant and not set(w.firms["Cedar"].people) & set(w.people())


def scripted(seed):
    rng = random.Random(seed)

    def ask(payload):
        props = payload["json_schema"]["properties"]
        out = {"tokens": rng.randint(100, 900), "prompt_tokens": 10, "cost": 0.0, "reasoning": "r"}
        if "identity" in props:
            return out | {"content": json.dumps({"name": "x", "identity": "y"})}
        if rng.random() < 0.02:
            return out | {"content": "cut off"}
        said = {k: [] for k in props} | {"wait_turns": rng.choice([0, 0, 0, 3])}
        if "look" in props and rng.random() < 0.3:
            return out | {"content": json.dumps(said | {"look": [{"what": rng.choice(["page", "deals", "messages", "firm", "prices"]), "which": "a"}]})}
        side = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}
        to = rng.choice(["Elm", "Cobalt", "Garnet", "Alder", "Birch", "Topaz", "Oak"])
        said["offers"] = [{"to": to, **side, "give_parts": 3, "get_money": 7, "days": 4, "note": ""}]
        said["answers"] = [{"offer": n, "accept": True} for n in range(1, 40)]
        said["messages"] = [{"to": rng.choice(["team", to, "everyone"]), "text": "hello"}]
        said["notebook"] = [{"page": rng.choice("abc"), "do": rng.choice(["write", "add", "add"]), "text": "note " * rng.randint(1, 60)}]
        said["desk"] = [{"pages": rng.sample("abc", 2), "old_messages": 5}]
        said["loans"] = [{"to": to, "lend": 5, "repay_a_day": 1, "days": 6}]
        said["capacity"] = [{"extra_desk_spaces": rng.randint(0, 2), "noon_turn": rng.random() < 0.3}] if rng.random() < 0.05 else []
        said["loan_answers"] = [{"loan": n, "accept": True} for n in range(1, 40)]
        if rng.random() < 0.05:
            said["lines"] = [{"line": rng.choice(["parts", "goods", "shop"]), "do": "open"}]
        return out | {"content": json.dumps(said)}

    return ask


def test_a_hundred_days_with_scripted_agents_balance_and_are_reported():
    for name in run.WORLDS:
        w, model = run.setup(name)
        assert {model[f] for f in STAFF} == set(run.MODELS)
        kept = {}
        run.play(w, model, 100, dict.fromkeys(run.MODELS, scripted(3)), kept.update, workers=1)
        w.audit()
        assert w.day == 101 and any(r["kind"] == "founded" for r in w.log) and any(r["kind"] == "loan" for r in w.log)
        assert len(w.open_firms()) >= 5 and set(model) == set(w.firms)
        r = run.report({"name": name, "days": 100, **kept})
        assert len(r["stretches"]) == 10 and r["stretches"][-1]["notebook"] > 0 and (w.seen["Birch", "read"] > 0)


def test_a_turn_takes_at_most_three_steps_and_only_the_last_one_acts():
    w, _ = run.setup("paid")
    asked = []

    def ask(payload):
        asked.append(payload)
        props = payload["json_schema"]["properties"]
        said = {k: [] for k in props} | {"wait_turns": 0}
        if "look" in props:
            said |= {"look": [{"what": "firm", "which": "Elm"}]}
        return {"content": json.dumps(said), "tokens": 1}

    said, steps = run.turn_of(ask, w, "Birch boss", "rules", "view")
    assert len(steps) == 3 and "look" not in said and "in business since day 1" in asked[1]["messages"][-1]["content"]
    assert "Now act" in asked[2]["messages"][-1]["content"] and [len(a["messages"]) for a in asked] == [2, 4, 6]
