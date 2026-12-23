import json
import random
import re

import pytest

from scripts.swarm.firms import economy_run as er
from scripts.swarm.firms.economy import Economy

SIDES = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}


def offer(to, days=1, **sides):
    return {"offers": [{"to": to, **SIDES, **sides, "days": days, "note": ""}]}


def yes(n):
    return {"answers": [{"offer": n, "accept": True}]}


def pay(to, amount, source="own"):
    return {"payments": [{"to": to, "from_account": source, "amount": amount}]}


def test_deals_say_what_was_settled_and_bosses_can_help_their_firm():
    e = Economy(1)
    e.act("Alder boss", offer("Cobalt", days=2, give_parts=5, get_money=20))
    e.act("Cobalt boss", yes(1))
    assert e.firms["Alder"].cash == 14000 and e.firms["Cobalt"].parts == 13
    assert "gave 20.00 money and received 5 parts. Nothing more is owed" in e.news["Cobalt boss"][-1]
    e.act("Birch boss", pay("Birch", 4))
    assert e.firms["Birch"].cash == 12400 and e.own["Birch boss"] == 600
    e.act("Birch boss", pay("Birch boss", 4, "firm"))
    assert "cannot pay yourself" in e.news["Birch boss"][-1]


def test_jobs_are_enforced_and_can_be_moved():
    e = Economy(1, staffed=True)
    e.act("Cobalt seller", offer("Birch", give_money=5, get_parts=1))
    e.act("Cobalt buyer", offer("Elm", give_goods=1, get_money=5))
    e.act("Cobalt buyer", pay("Dune", 5, "firm"))
    e.act("Cobalt buyer", {"settings": [{"make": 3}], "jobs": [{"job": "buyer", "person": "Cobalt boss"}]})
    assert not e.offers and sum(r["kind"] == "refused" for r in e.log) == 5
    e.act("Cobalt boss", {"jobs": [{"job": "buyer", "person": "Cobalt floor"}]})
    e.act("Cobalt floor", {**offer("Birch", give_money=5, get_parts=1), "settings": [{"make": 3}]})
    assert len(e.offers) == 1 and e.firms["Cobalt"].lever == 3
    assert "offers" in e.schema("Cobalt floor")["properties"] and "offers" not in e.schema("Cobalt buyer")["properties"]
    e.act("Birch seller", yes(1))
    assert e.firms["Cobalt"].parts == 9


def test_an_offer_to_a_person_reaches_the_firm_and_no_open_firm_is_called_closed():
    e = Economy(1)
    e.act("Elm boss", offer("Dune boss", give_money=5, get_goods=1))
    e.act("Elm boss", offer("Dunes", give_money=5, get_goods=1))
    e.act("Elm boss", offer("Elm boss", give_money=5, get_goods=1))
    assert [d["to"] for d in e.offers.values()] == ["Dune"]
    assert "no firm called Dunes" in e.news["Elm boss"][0] and "your own firm" in e.news["Elm boss"][1]


def test_shares_dividends_control():
    e = Economy(1)
    e.own["Elm boss"] = 100000
    e.start += 99000
    e.act("Elm boss", {"investors": [{"firm": "Dune", "buy": 51, "sell": 0}]})
    assert e.head(e.firms["Dune"]) == "Elm boss" and "You also control Dune" in e.view("Elm boss")
    e.act("Dune boss", {"settings": [{"make": 5, "dividend": 10, "dividend_firm": "Dune"}]})
    assert e.firms["Dune"].cash == 12000
    e.act("Elm boss", {"settings": [{"price": 9, "dividend": 100, "dividend_firm": "Dune"}]})
    assert e.firms["Dune"].cash == 2000 and e.own["Dune boss"] == 1000 + 3000
    e.act("Elm boss", {"investors": [{"firm": "Dune", "buy": 30, "sell": 0}]})  # only 19 are left
    assert e.firms["Dune"].shares["Elm boss"] == 51
    e.step()


def test_a_firm_that_cannot_pay_closes_and_its_deals_end():
    e = Economy(1)
    dune = e.firms["Dune"]
    e.start -= dune.cash
    dune.cash = dune.lever = dune.goods = 0
    e.act("Dune boss", offer("Elm", give_goods=1, get_money=1))
    for _ in range(9):
        e.step()
    assert not dune.open and "Dune boss" not in e.people() and not e.offers
    assert "Dune has closed for good" in " ".join(e.news["Elm boss"])
    e.act("Elm boss", pay("Dune", 1))
    assert e.own["Elm boss"] == 1000 + 3 * 200


def test_private_things_stay_private():
    e = Economy(1, staffed=True)
    e.act("Cobalt buyer", {"messages": [{"to": "Birch seller", "text": "SECRET"}, {"to": "team", "text": "TEAMTALK"},
                                        {"to": "Elm", "text": "TOFIRM"}], "memory": "PLAN"})  # fmt: skip
    e.step()
    seen = {p: e.rules(p) + e.view(p) for p in e.people()}

    def who(word):
        return {p for p in seen if word in seen[p]}

    assert who("SECRET") == {"Cobalt buyer", "Birch seller"} and who("PLAN") == {"Cobalt buyer"}
    assert who("TEAMTALK") == {p for p in seen if p.startswith("Cobalt")}
    assert who("TOFIRM") == {"Cobalt buyer", *(p for p in seen if p.startswith("Elm"))}


def noise(person, e, rng):
    def ask(payload):
        props = payload["json_schema"]["properties"]
        if "name" in props:
            return {"content": json.dumps({"name": "X", "identity": "y"})}
        if rng.random() < 0.03:
            return {"content": ""}
        firms, people = list(e.firms), list(e.home)
        text = payload["messages"][1]["content"]
        said = {"messages": [{"to": rng.choice([*firms, *people, "team", "everyone", "nobody"]), "text": "hi"}], "memory": "m" * 3000,
                "payments": [{"to": rng.choice([*firms, *people]), "from_account": rng.choice(["own", "firm"]), "amount": rng.choice([0, 1.5, 9])}],
                "investors": [{"firm": rng.choice(firms), "buy": rng.randint(0, 3), "sell": rng.choice([0, 0, 2])}]}  # fmt: skip
        if "offers" in props:
            a, b = rng.choice([("give_parts", "get_money"), ("give_goods", "get_money"), ("give_money", "get_parts")])
            said |= offer(rng.choice(firms), rng.randint(0, 5), **{a: rng.randint(1, 4), b: rng.randint(1, 4)})
            open_ = text.split("OFFERS TO")[1].split("OPEN OFFERS")[0]
            said["answers"] = [{"offer": int(n), "accept": rng.random() < 0.7} for n in re.findall(r"- (\d+)\. ", open_)]
            said["cancel"] = [rng.randint(1, 60)] if rng.random() < 0.2 else []
        if "settings" in props:
            keys = props["settings"]["items"]["properties"]
            said["settings"] = [{k: rng.randint(0, 14) if k in ("make", "price") else rng.choice([0, 3]) if k == "dividend"
                                 else rng.choice(keys[k].get("enum", [1])) for k in keys}]  # fmt: skip
        if "jobs" in props:
            said["jobs"] = [{"job": "floor", "person": rng.choice(e.firms[e.home[person]].people)}]
        return {"content": json.dumps(said), "cost": 0.0}

    return ask


@pytest.mark.parametrize("layers,staffed", [(2, False), (2, True), (6, False), (4, True)])
def test_books_balance_through_random_play(layers, staffed):
    e = Economy(3, layers, staffed)
    asks = {p: noise(p, e, random.Random(p)) for p in e.home}
    w, turns = er.play(e, 12, asks)  # audits itself after every turn
    kinds = {r["kind"] for r in w.log}
    assert {"deal", "payment", "dividend", "missed", "sales", "refused", "unreadable", "shares", "unpaid"} <= kinds
    g = {"log": w.log, "turns": turns, "home": w.home, "seats": er.seats(w, 0), "identity": w.identity,
         "layers": layers, "staffed": staffed}  # fmt: skip
    assert er.measures(g)["deals"] and er.lines(g)


def test_every_model_sits_in_every_seat_once():
    rows = [er.seats(Economy(1), i) for i in range(6)]
    for p in rows[0]:
        assert len({r[p] for r in rows}) == 6
    staffed = er.seats(Economy(1, staffed=True), 0)
    assert len({m for p, m in staffed.items() if p.startswith("Cobalt")}) == 4
