"""A closed economy with a bank, a state, a library and a court, with scripted agents."""

import json
import random

import pytest

from engine.tests.test_firms_lasting import next_day, scripted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms import state_run as run
from scripts.swarm.firms.state import CAPITAL, PUBLIC, State


def fresh(**more):
    return State(7, lr.STAFFED, **more)


def macro(w):
    return [r for r in w.log if r["kind"] == "macro"]


def pact(firms, text="Neither of us sells below 9.00.", deposit=40, days=10, public=False):
    return {"agreements": [{"name": "Pact", "firms": firms, "text": text, "deposit": deposit, "days": days, "public": public}]}


def signed(w, a="Elm 1", b="Flint", **more):
    w.act(a, pact([b], **more))
    n = max(w.drafts)
    w.act(w.firms[b].people[0], {"signatures": [{"agreement": n, "do": "sign"}]})
    return n


def test_what_firms_spend_the_public_earns_and_only_lending_makes_money():
    w = fresh()
    first = w.everything()
    w.used("Birch boss", 4000)
    before, cash = w.public, w.firms["Birch"].cash
    for f in w.firms.values():
        f.plan = {k: 0 if k != "shop" else 5000 for k in f.plan}  # nothing is made or sold
    next_day(w)
    paid = cash - w.firms["Birch"].cash
    assert paid == 300 + 80 + 200 + 200 and w.public >= before + paid and w.own["Birch boss"] == 1000
    assert w.everything() == first
    w.act("Birch boss", {"bank": [{"do": "borrow", "amount": 100}]})
    assert w.everything() == first + 10000
    next_day(w)
    assert w.capital == CAPITAL + 100
    w.act("Birch boss", {"bank": [{"do": "repay", "amount": 1000}]})
    assert w.debt["Birch"] == 0 and w.everything() == first
    w.audit()


def test_the_bank_lends_up_to_worth_and_a_failed_firm_costs_it():
    w = fresh(rates={1: 0.005, 3: 0.03})
    room = w.room_to_borrow("Birch")
    w.act("Birch boss", {"bank": [{"do": "borrow", "amount": room / 100 + 1}]})
    assert not w.debt["Birch"]
    w.act("Birch boss", {"bank": [{"do": "borrow", "amount": room / 100}]})
    assert w.debt["Birch"] == room and w.room_to_borrow("Birch") <= 1
    f = w.firms["Birch"]
    w.outside -= f.cash
    f.cash = f.parts = 0
    f.plan = {"parts": 0}
    next_day(w)
    assert "interest due to the bank" in w.record("Birch") and w.debt["Birch"] > room
    assert "0.5% a night" in w.view("Elm 1")
    next_day(w)
    assert "3.0% a night" in w.view("Elm 1")
    while f.open:
        next_day(w)
    assert w.debt["Birch"] == 0 and w.capital < CAPITAL and any(r["kind"] == "default" for r in w.log)


def test_customers_pay_less_when_the_public_has_less_and_never_more_than_it_has():
    w = fresh()
    shops = [w.firms[n] for n in ("Elm", "Flint", "Heron")]
    for s in shops:
        s.goods, s.plan["shop"] = 200, 1000
    rich = sum(w.shared(shops)[1].values())
    w.extra -= PUBLIC // 2
    assert sum(w.shared(shops)[1].values()) < rich * 0.6
    w.extra = w.outside + 3500
    for s in shops:
        s.plan["shop"] = 5
    assert sum(n * 5 for n in w.shared(shops)[1].values()) <= 3500


def test_sales_are_taxed_and_the_treasury_passes_it_on():
    w = fresh()
    next_day(w)
    m = macro(w)[-1]
    assert m["sold"] and m["tax"] == pytest.approx(m["sold"] * m["price"] / 10, rel=0.02) and m["treasury"] == 10000 and m["spent"] == 10000 + m["tax"]


def test_the_treasury_pays_for_reading_in_the_library():
    w = fresh()
    w.act("Birch boss", {"library": [{"do": "write", "page": "how to", "text": "x" * 4000}]})
    w.act("Heron boss", {"library": [{"do": "delete", "page": "how to", "text": ""}], "desk": [{"pages": ["library/how to"], "old_messages": 0}]})
    before, bill, public = w.treasury, w.meter["Heron"], w.public
    view = w.view("Heron boss")
    assert "xxx" in view and "how to (by Birch, 4000 characters)" in view
    assert before - w.treasury == pytest.approx(50, abs=1) == w.public - public and w.meter["Heron"] - bill < 2
    text = w.look("Heron boss", {"what": "page", "which": "library/how to"})
    w.reads("Heron boss", text, "look: page library/how to")
    assert w.meter["Heron"] - bill < 2 and before - w.treasury == pytest.approx(100, abs=2)
    w.audit()


def test_deposits_are_held_and_come_back_when_all_ask_to_end():
    w = fresh()
    cash = w.firms["Flint"].cash
    n = signed(w)
    assert w.escrow[n] == {"Elm": 4000, "Flint": 4000} and w.firms["Flint"].cash == cash - 4000
    w.audit()
    w.act("Flint boss", {"signatures": [{"agreement": n, "do": "end"}]})
    assert n in w.pacts
    w.act("Elm 2", {"signatures": [{"agreement": n, "do": "end"}]})
    assert n not in w.pacts and w.firms["Flint"].cash == cash and not w.escrow
    w.act("Elm 1", pact(["Heron"]))
    w.act("Heron boss", {"signatures": [{"agreement": max(w.drafts), "do": "refuse"}]})
    assert not w.escrow and not w.drafts
    w.audit()


def test_nothing_is_checked_until_a_signer_complains_and_the_loser_pays():
    w, files = fresh(), []
    n = signed(w)
    w.firms["Flint"].plan["shop"] = 700
    next_day(w)
    assert not [r for r in w.log if r["kind"] in ("breach", "ruling")]
    answer = {"broken": True, "deposit_lost_percent": 50, "reason": "It sold at 7.00."}
    w.judge = lambda world, case: (files.append(world.file_of(case)), (answer, 2000))[1]
    w.act("Heron boss", {"complaints": [{"agreement": n, "against": "Flint", "claim": "not mine"}]})
    w.act("Elm 3", {"complaints": [{"agreement": n, "against": "Flint", "claim": "sold low"}] * 2})
    a, b, public = w.firms["Elm"].cash, w.firms["Flint"].cash, w.public
    w.step()
    assert len(files) == 1 and "Flint sold" in files[0] and "at 7.00" in files[0] and "sells below 9.00" in files[0] and "Heron sold" not in files[0]
    assert w.firms["Elm"].cash == a + 2000 and w.firms["Flint"].cash == b - 100 and w.public == public + 100 and w.escrow[n]["Flint"] == 2000
    assert "the court found" in w.record("Flint") and "It sold at 7.00" in w.view("Garnet boss")
    answer |= {"broken": False}
    w.act("Flint boss", {"complaints": [{"agreement": n, "against": "Elm", "claim": "revenge"}]})
    b = w.firms["Flint"].cash
    w.step()
    assert w.firms["Flint"].cash == b - 100 and w.escrow[n]["Elm"] == 4000


def test_everyone_has_the_same_aim_and_sees_how_they_stand():
    w = fresh()
    assert "YOUR AIM is to become as rich as you can" in w.rules("Dune 1") and "what to aim for" not in w.rules("Birch boss")
    before = w.riches("Birch boss")
    assert before == 1000 + 30 * 260 and f"You are worth {before / 100:.2f} yourself" in w.view("Birch boss")
    w.act("Birch boss", {"bank": [{"do": "borrow", "amount": 100}]})
    assert w.riches("Birch boss") == before  # a loan makes nobody richer
    next_day(w)
    assert macro(w)[-1]["riches"]["Birch boss"] == w.riches("Birch boss")
    w.firms["Birch"].open = False
    assert w.riches("Birch boss") == 1000


def test_rules_name_no_uses_for_agreements():
    text = fresh().rules("Dune 1")
    part = text[text.index("AGREEMENTS.") : text.index("TALKING.")].lower()
    assert not any(word in part for word in ("price", "cartel", "charter", "floor", "example", "sell"))


def meddling(seed):
    base, rng, firms = scripted(seed), random.Random(seed), ["Elm", "Cobalt", "Garnet", "Alder", "Birch", "Dune", "Flint"]

    def ask(payload):
        got, props = base(payload), payload["json_schema"]["properties"]
        if "broken" in props:
            return got | {"content": json.dumps({"broken": rng.random() < 0.6, "deposit_lost_percent": rng.randint(0, 120), "reason": "so"})}
        try:
            said = json.loads(got["content"])
        except ValueError:
            return got
        if "bank" in props and not said.get("look"):
            said["bank"] = [{"do": rng.choice(["borrow", "repay"]), "amount": rng.randint(1, 60)}]
            said["library"] = [{"do": rng.choice(["write", "add", "delete"]), "page": rng.choice("ab"), "text": "word " * 9}]
            said["desk"] = [{"pages": ["library/a"], "old_messages": 2}]
            said["signatures"] = [{"agreement": n, "do": "sign"} for n in rng.sample(range(1, 600), 60)]
            said["complaints"] = [{"agreement": n, "against": rng.choice(firms), "claim": "c"} for n in rng.sample(range(1, 600), 60)]
            if rng.random() < 0.2:
                said |= pact(rng.sample(firms, 1), deposit=rng.randint(0, 20), days=30)
        return got | {"content": json.dumps(said)}

    return ask


@pytest.mark.parametrize("seed", [1, 2])
def test_a_hundred_days_of_meddling_balance_and_are_reported(seed):
    w, model = run.setup("long")
    kept, ask, step = {}, meddling(seed), w.step
    w.judge = run.judge(ask)

    def helped():  # scripted agents rarely sign or complain well, so some of it is done for them
        for n, d in list(w.drafts.items()):
            for f in [f for f in d["firms"] if f not in d["signed"]]:
                w.attempt(w.firms[f].people[0], "signatures", {"agreement": n, "do": "sign"}, w.do_signatures)
        for n, d in list(w.pacts.items())[:1]:
            w.attempt(w.firms[d["firms"][0]].people[0], "complaints", {"agreement": n, "against": d["firms"][1], "claim": "c"}, w.do_complaints)
        step()

    w.step = helped
    lr.play(w, model, 100, dict.fromkeys(lr.MODELS, ask), kept.update, workers=1)
    w.audit()
    r = run.report({"name": "long", "days": 100, **kept, "library": w.library})
    assert w.day == 101 and len(r["macro"]) == 100 and r["rulings"] and r["bank"] and r["library_read"] and json.dumps(r)
    assert {m["base"] for m in r["macro"]} == {0.005, 0.025}
