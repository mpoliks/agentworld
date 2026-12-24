"""Public offices in the self-governed economy, with scripted agents."""

import json
import random

import pytest

from engine.tests.test_firms_commons import act, lawmaking, next_day, propose
from scripts.swarm.firms import commons_run as run
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms import state_run as sr
from scripts.swarm.firms.commons import Commons
from scripts.swarm.firms.offices import Offices

NAME, WHO = "Exchange office", "Exchange office officer"


def fresh():
    w = Offices(7, lr.STAFFED)
    w.assembly, w.listed = True, False
    w.laws[1] = {"title": "Exchange", "text": "An exchange.", "by": "Dune 1", "since": 1}
    return w


def opened(**more):
    w = fresh()
    w.carry_out({"acts": [act("office", to="Exchange", text="Buy spare parts and sell them on.", what="base_rate, storage", value=3, amount=60, **{"from": "public"}, **more)]}, 0)
    w.audit()
    return w


def test_a_law_opens_an_office_with_money_duty_powers_and_a_new_person():
    w = opened()
    assert w.firms[NAME].cash == 6000 and WHO in w.ready() and WHO not in w.voters() and "Exchange boss" not in w.home
    assert "Buy spare parts" in w.rules(WHO) and "base_rate, storage" in w.rules(WHO) and f"{NAME}, run by {WHO} (law 1, paid 3.00 a night)" in w.view("Birch boss")
    assert not {"lines", "votes", "bank", "investors", "capacity"} & set(w.schema(WHO)["properties"]) and "votes" in w.schema("Birch boss")["properties"]
    assert "Buy spare parts" in w.file_of_state()


def test_an_office_trades_lends_and_sets_only_what_the_law_allows():
    w = opened()
    side = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}
    w.firms["Birch"].parts = 9
    w.act("Birch boss", {"offers": [{"to": NAME, **side, "give_parts": 5, "get_money": 9, "days": 1, "note": ""}]})
    w.act(WHO, {"answers": [{"offer": max(w.offers), "accept": True}], "lines": [{"line": "shop", "do": "open"}], "bank": [{"do": "borrow", "amount": 50}],
                "office_sets": [{"what": "base_rate", "who": "", "value": 0.02, "why": "prices"}, {"what": "rent", "who": "", "value": 0, "why": "x"}],
                "office_report": [{"text": "Five parts for sale."}], "votes": [{"proposal": 1, "yes": True}]})  # fmt: skip
    f = w.firms[NAME]
    assert (f.parts, f.cash, f.lines, w.debt[NAME]) == (5, 5100, {}, 0) and w.base() == 0.02 and w.charge("rent", "Birch") == 300
    assert "Five parts for sale." in w.view("Flint boss") and "no power over rent" in w.view(WHO)
    w.act("Birch boss", {"investors": [{"firm": NAME, "buy": 1, "sell": 0}]})
    assert "no shares" in w.view("Birch boss")
    w.audit()


def test_officers_are_paid_pay_no_bills_and_can_be_dismissed_and_repealed_away():
    w = opened()
    for _ in range(5):
        next_day(w)
    macro = [r for r in w.log if r["kind"] == "macro"][-1]
    assert w.own[WHO] == 1500 and w.firms[NAME].open and w.firms[NAME].cash == 6000 == macro["offices"]
    assert macro["firms"] == sum(f.cash for n, f in w.firms.items() if n != NAME)
    w.carry_out({"acts": [act("dismiss", to=NAME)]}, 0)
    assert WHO not in w.people() and WHO + " 2" in w.people() and w.own[WHO + " 2"] == 0
    treasury = w.treasury
    w.laws.clear()
    w.keep_prices()
    w.audit()
    assert not w.firms[NAME].open and w.treasury == treasury + 6000 and "has closed, because its law was repealed" in w.view("Birch boss")
    next_day(w)
    assert (w.day, NAME) not in w.dead


def test_a_saved_world_goes_on_with_offices_and_an_office_can_move_to_a_new_law():
    w = Offices.take_over(Commons(7, lr.STAFFED))
    w.laws |= fresh().laws
    w.carry_out({"acts": [act("office", to="Bank", text="Lend."), act("office", 1, to="Bank office", text="Lend more."), act("office", to="Birch", text=""),
                          act("office", to="Rate", text="x", what="gravity")]}, 0)  # fmt: skip
    assert list(w.offices) == ["Bank office"] and w.offices["Bank office"]["duty"] == "Lend more." and sum(r["kind"] == "act_refused" for r in w.log) == 2


@pytest.mark.parametrize("seed", [1, 2])
def test_sixty_days_with_offices_balance(seed):
    w, model = run.setup("long")
    w = Offices.take_over(w)
    w.assembly, w.listed, w.convene = True, False, (10, 20)
    base, rng, kept = lawmaking(seed), random.Random(seed), {}

    def ask(payload):
        got, props = base(payload), payload["json_schema"]["properties"]
        if "acts" in props:
            said = json.loads(got["content"])
            laws = [a["law"] for a in said["acts"]]
            said["acts"] += [act("office", laws[0], to=rng.choice("ABC"), text="Do.", what="rent", value=2, amount=20, **{"from": rng.choice(["mint", "public"])}),
                             act("dismiss", laws[0], to="A office")]  # fmt: skip
            return got | {"content": json.dumps(said)}
        return got

    count = w.count

    def helped():
        for p in w.proposals.values():
            p["votes"] |= dict.fromkeys(w.voters(), True)
        count()

    w.count, w.judge, w.clerk = helped, sr.judge(ask), run.clerk(ask)
    w.act("Dune 1", propose())
    lr.play(w, model, 60, dict.fromkeys(lr.MODELS, ask), kept.update, workers=1)
    w.audit()
    assert w.day == 61 and w.offices and any(t["person"].endswith("office officer") for t in kept["turns"]) and run.digest(kept)
