import json
import random

import pytest

from engine.tests.test_firms_costly import busy
from scripts.swarm.firms import bidding_run as br
from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms.bidding import Bidding


def bid(tokens, price):
    return {"bid": [{"tokens": tokens, "price_per_1000": price}]}


def sell(tokens, price):
    return {"sell": [{"tokens": tokens, "price_per_1000": price}]}


def quiet(e):
    for f in e.firms:
        e.act(f"{f} boss", bid(0, 0))


def test_highest_bids_win_and_all_pay_the_best_bid_left_wanting():
    e = Bidding(1, supply=12000)
    quiet(e)
    e.act("Elm boss", bid(8000, 3))
    e.act("Dune boss", bid(8000, 2))
    e.act("Flint boss", bid(5000, 0.5))
    before, stock = {n: f.cash for n, f in e.firms.items()}, dict(e.stock)
    e.auction()
    a = e.log[-1]
    assert a["got"] == {"Elm": 8000, "Dune": 4000} and a["price"] == 200
    assert before["Elm"] - e.firms["Elm"].cash == 1600 and e.stock["Dune"] == stock["Dune"] + 4000
    e.audit()


def test_thinking_is_free_when_there_is_enough_and_firms_can_sell_theirs():
    e = Bidding(1, supply=12000)
    quiet(e)
    e.act("Elm boss", bid(5000, 3))
    e.auction()
    assert e.log[-1]["price"] == 0 and e.log[-1]["got"] == {"Elm": 5000}
    e.act("Elm boss", bid(15000, 3))
    e.stock["Alder"] = 9000
    e.act("Alder boss", sell(3000, 1))
    cash = e.firms["Alder"].cash
    e.auction()
    assert e.log[-1]["sold"] == {"Alder": 3000} and e.log[-1]["price"] == 100
    assert e.firms["Alder"].cash == cash + 300 and e.stock["Alder"] == 6000
    e.act("Birch boss", sell(999999, 1))
    assert "Refused (sell)" in e.view("Birch boss")
    e.audit()


def test_nobody_pays_more_than_they_have_or_bid():
    e = Bidding(1, supply=10000)
    quiet(e)
    e.act("Elm boss", bid(60000, 50))
    e.act("Dune boss", bid(60000, 40))
    e.auction()
    assert min(f.cash for f in e.firms.values()) >= 0
    assert e.log[-1]["got"]["Elm"] == 2400  # all that 120.00 buys at 50.00


def test_a_team_bids_the_average_and_shares_the_stock():
    e = Bidding(1, staffed=True, supply=24000)
    e.act("Elm boss", bid(8000, 2))
    e.act("Elm buyer", bid(4000, 5))
    f = e.firms["Elm"]
    assert e.order(f, e.bids) == (6000, 300)
    assert sum(e.given[p] for p in f.people) == 8000
    for p in f.people:
        e.act(p, {"budget": [{"person": "Elm buyer", "tokens_a_day": 3000}, {"person": "Elm boss", "tokens_a_day": 1000}]})
    e.stock["Elm"] = 2000
    e.divide(f)
    assert e.given["Elm buyer"] == 1500 and e.given["Elm boss"] == 500 and "Elm floor" not in e.ready()


def test_a_firm_that_cannot_think_buys_a_turn_as_soon_as_there_is_one():
    e = Bidding(1, supply=6000)
    e.act("Elm boss", bid(100, 0))  # far too little, and for nothing
    e.used("Elm boss", 3000)
    assert "Elm boss" not in e.ready()
    for _ in range(6):  # one night of silence, then a bid for a whole turn
        e.step()
    assert "Elm boss" in e.ready() and sum(r["kind"] == "silent" for r in e.log) == 1
    e = Bidding(1, supply=6000)  # with rivals who bid 0.40 for everything, the price has to climb first
    for f in e.firms:
        e.act(f"{f} boss", bid(6000, 0.4) if f != "Elm" else bid(0, 0))
    e.used("Elm boss", 5000)
    days = 0
    while "Elm boss" not in e.ready():
        e.step()
        days += 1 / 3
    assert 5 < days < 14


def test_no_firm_sits_silent_on_a_stock_that_covers_a_turn():
    e = Bidding(1, supply=6000)
    assert "budget" not in e.schema("Elm boss")["properties"]
    e.used("Elm boss", 1500)
    e.stock["Elm"] = 5550
    e.act("Elm boss", {"budget": [{"person": "Elm boss", "tokens_a_day": 300}]})
    e.share(e.firms["Elm"])
    assert "Elm boss" in e.ready() and e.left["Elm boss"] == 5550
    e = Bidding(1, staffed=True, supply=6000)
    for p in e.firms["Elm"].people:
        e.used(p, 2000)
    e.stock["Elm"] = 2400
    e.share(e.firms["Elm"])
    assert [p for p in e.ready() if p.startswith("Elm")] == ["Elm boss"]


def test_nobody_is_told_a_first_bid_and_nobody_acts_on_scraps():
    e = Bidding(1, staffed=True)
    assert "Standing bid: none" in e.view("Elm boss")
    e.auction()
    assert e.log[-1]["got"] == {}
    assert "Elm boss" in e.ready()
    e.used("Elm boss", 4000)
    e.left["Elm boss"] = 2900
    assert "Elm boss" not in e.ready()
    e.left["Elm boss"] = 3000
    assert "Elm boss" in e.ready() and "your turns take 4000 on average" in e.view("Elm boss")


def trader(person, e, rng):
    plain = busy(person, e, rng)

    def ask(payload):
        got = {**plain(payload), "tokens": rng.randint(50, 800) // len(e.firms["Elm"].everyone)}  # short turns, so that some have tokens to sell
        if got["content"] and "bid" in payload["json_schema"]["properties"]:
            said = json.loads(got["content"])
            for key in ("bid", "sell"):
                if rng.random() < 0.4:
                    said[key] = [{"tokens": rng.choice([0, 2000, 15000]), "price_per_1000": rng.choice([0, 0.3, 1, 7.5])}]
            got["content"] = json.dumps(said)
        return got

    return ask


@pytest.mark.parametrize("name", ["ample-0", "scarce-1", "tight-2", "staff-0"])
def test_money_and_tokens_balance(name):
    e = br.world(name)
    held = sum(e.stock.values())
    w, turns = cr.play(e, 20, {p: trader(p, e, random.Random(p)) for p in e.home})
    nights = [r for r in w.log if r["kind"] == "auction"]
    new = sum(sum(r["got"].values()) - sum(r["sold"].values()) for r in nights)
    assert sum(w.stock.values()) == held + new - sum(t["tokens"] for t in turns)
    assert all(sum(r["got"].values()) - sum(r["sold"].values()) <= w.supply for r in nights)
    assert name == "ample-0" or (any(r["sold"] for r in nights) and any(r["price"] for r in nights))
    arm, staffed, i = br.STUDY[name]
    g = {"log": w.log, "turns": turns, "home": w.home, "seats": cr.seats(w, i), "identity": w.identity, "layers": 2, "staffed": staffed,
         "supply": br.SUPPLY[arm]}  # fmt: skip
    m = br.measures(g)
    assert m["price"] and sum(m["used"].values()) == sum(t["tokens"] for t in turns)
