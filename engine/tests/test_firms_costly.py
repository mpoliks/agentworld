import json
import random

import pytest

from engine.tests.test_firms_economy import noise, offer
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms.costly import Costly


def test_thinking_is_billed_to_the_firm_at_night():
    free, dear = Costly(1), Costly(1, rate=1.0)
    for e in (free, dear):
        e.used("Elm boss", 2500)
        assert "used 2500 tokens" in e.view("Elm boss")
        for _ in range(3):
            e.step()
    assert free.firms["Elm"].cash - dear.firms["Elm"].cash == 250
    assert dear.meter["Elm"] == 0 and "thinking 2.50" in " ".join(dear.news["Elm boss"])
    assert "costs the firm nothing" in free.rules("Elm boss") and "pays 1.00 for every 1,000" in dear.rules("Elm boss")


def test_lines_open_after_two_nights_and_a_firm_can_do_everything():
    e = Costly(1, pool=True, change=True)
    e.act("Cobalt boss", {"lines": [{"line": "shop", "do": "open"}]})
    f = e.firms["Cobalt"]
    assert f.cash == 6000 and "opening a storefront" in " ".join(e.news["Elm boss"])
    e.act("Cobalt boss", {"settings": [{"make_goods": 14, "price": 7}]})
    sold = []
    for _ in range(9):
        e.step()
        sold = [s["shops"].get("Cobalt", {}).get("sold") for s in e.sales]
    assert sold[:2] == [None, None] and sold[2] > 0
    e.act("Cobalt boss", {"lines": [{"line": "goods", "do": "close"}, {"line": "shop", "do": "close"}]})
    assert list(f.lines) == ["shop"] and "make_goods" not in e.schema("Cobalt boss")["properties"]["settings"]["items"]["properties"]
    fixed = Costly(1)
    fixed.act("Elm boss", {"lines": [{"line": "goods", "do": "open"}]})
    assert list(fixed.firms["Elm"].lines) == ["shop"] and "lines" not in fixed.schema("Elm boss")["properties"]


def test_shared_customers_follow_price_and_do_not_grow_with_shops():
    def day(prices, stock=99):
        total = dict.fromkeys(prices, 0)
        for seed in range(150):
            e = Costly(seed, pool=True)
            for name, p in prices.items():
                f = e.firms[name]
                f.lines, f.plan, f.goods = {"shop": 0}, {"shop": p}, stock
            for f in e.firms.values():
                if f.name not in prices:
                    f.lines = {"parts": 0}
            for n, s in e.shared([e.firms[n] for n in prices])[1].items():
                total[n] += s / 150
        return total

    two, four = day({"Elm": 1000, "Flint": 1000}), day(dict.fromkeys(("Elm", "Flint", "Dune", "Cobalt"), 1000))
    assert abs(sum(two.values()) - sum(four.values())) < 0.5 and 13 < sum(two.values()) < 17
    cut = day({"Elm": 900, "Flint": 1000})
    assert 0.6 < cut["Elm"] / sum(cut.values()) < 0.73
    assert max(day({"Elm": 900, "Flint": 1000}, stock=3).values()) < 3.001


def test_the_boss_sets_the_size_of_the_firm():
    e = Costly(1, staffed=True, rate=1.0)
    e.act("Elm floor", {"staff": [{"person": "Elm buyer", "working": False}]})
    assert len(e.people()) == 24
    e.act("Elm boss", {"staff": [{"person": "Elm buyer", "working": False}, {"person": "Elm boss", "working": False}]})
    assert "Elm buyer" not in e.people() and e.firms["Elm"].jobs["buyer"] == "Elm boss" and len(e.people()) == 23
    e.act("Elm boss", offer("Dune", give_money=5, get_goods=1))
    assert len(e.offers) == 1
    before = e.own["Elm buyer"]
    for _ in range(3):
        e.step()
    assert e.own["Elm buyer"] == before and e.own["Elm floor"] == before + 50
    e.act("Elm boss", {"staff": [{"person": "Elm buyer", "working": True}]})
    assert e.firms["Elm"].jobs["buyer"] == "Elm buyer" and "called you back" in e.view("Elm buyer")


def test_a_dividend_is_no_secret():
    e = Costly(1, staffed=True)
    e.act("Elm boss", {"settings": [{"dividend": 5, "dividend_firm": "Elm"}]})
    assert "pay a dividend of 5.00" in e.view("Elm floor")


def busy(person, e, rng):
    plain = noise(person, e, rng)

    def ask(payload):
        got = plain(payload)
        props = payload["json_schema"]["properties"]
        if not got["content"] or "name" in props:
            return {**got, "tokens": 50}
        said = json.loads(got["content"])
        if "settings" in props:
            keys = props["settings"]["items"]["properties"]
            said["settings"] = [{k: rng.randint(0, 12) if k in ("price", "make_parts", "make_goods") else rng.choice([0, 1])
                                 if k == "dividend" else rng.choice(keys[k]["enum"]) for k in keys}]  # fmt: skip
        for key in ("lines", "staff"):
            if key in props and rng.random() < 0.3:
                items = props[key]["items"]["properties"]
                said[key] = [{k: rng.choice(v.get("enum", [True, False])) for k, v in items.items()}]
        if "budget" in props:
            names = props["budget"]["items"]["properties"]["person"]["enum"]
            said["budget"] = [{"person": p, "tokens_a_day": rng.choice([0, 4000, 20000])} for p in names]
            said["wait_turns"] = rng.choice([0, 0, 0, 1, 2])
        return {"content": json.dumps(said), "cost": 0.0, "tokens": rng.randint(50, 5000)}

    return ask


@pytest.mark.parametrize("arm", cr.ARMS)
@pytest.mark.parametrize("staffed", [False, True])
def test_books_balance_in_every_arm(arm, staffed):
    seen = set()
    for seed in range(2):
        e = Costly(seed, 2, staffed, **cr.ARMS[arm])
        w, turns = cr.play(e, 12, {p: busy(p, e, random.Random(p + str(seed))) for p in e.home})
        seen |= {r["kind"] for r in w.log}
        g = {"log": w.log, "turns": turns, "home": w.home, "seats": cr.seats(w, 0), "identity": w.identity, "layers": 2, "staffed": staffed}
        m = cr.measures(g)
        assert (m["thinking_bill"] > 0) == (arm in ("cheap", "dear"))
        assert cr.er.lines(g)
    assert ("line" in seen) == (arm not in ("before", "shared")) and ("staff" in seen) == staffed


def test_a_firm_decides_together_who_may_think():
    e = Costly(1, staffed=True, rate=1.0)
    team = e.firms["Elm"].people

    def wish(**n):
        return {"budget": [{"person": f"Elm {j}", "tokens_a_day": t} for j, t in n.items()]}

    e.act("Elm boss", wish(boss=5000, buyer=1000))
    e.act("Elm buyer", wish(buyer=21000))
    e.act("Elm floor", {"budget": [{"person": "Dune boss", "tokens_a_day": 1}]})
    now = e.agreed(e.firms["Elm"])  # the seller and the floor want the usual 9000 each
    assert now == {"Elm boss": 5750, "Elm buyer": 10000, "Elm seller": 4500, "Elm floor": 4500}
    assert "Refused (budget)" in e.view("Elm floor") and "Elm buyer: 10000" in e.view("Elm seller")
    e.used("Elm seller", 9500)
    assert "Elm seller" not in e.ready() and "Elm boss" in e.ready()
    for _ in range(3):
        e.step()
    assert "Elm seller" in e.ready() and e.left["Elm seller"] == 4000 and e.left["Elm buyer"] == 10000
    for p in team:
        e.act(p, wish(boss=0))
    assert e.agreed(e.firms["Elm"])["Elm boss"] == 3000
    e.act("Elm boss", {"wait_turns": 2})
    seen = []
    for _ in range(4):
        e.step()
        seen.append("Elm boss" in e.ready())
    assert seen == [False, False, True, True]


def test_free_thinking_has_no_budget():
    e = Costly(1, staffed=True)
    e.used("Elm boss", 10**6)
    assert "Elm boss" in e.ready() and "budget" not in e.schema("Elm boss")["properties"] and "budget" not in e.view("Elm boss")
