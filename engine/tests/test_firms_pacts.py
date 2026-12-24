"""Shared books and signed agreements between firms, with scripted agents."""

import json
import random

import pytest

from engine.tests.test_firms_lasting import next_day, scripted
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms import pacts_run as run
from scripts.swarm.firms.pacts import Pacts


def fresh(upkeep=0.3):
    return Pacts(7, lr.STAFFED, 0.5, 0.5, 0.5, upkeep)


def book(do, name="Charter", page="", text="", firm=""):
    return {"shared": [{"do": do, "book": name, "page": page, "text": text, "firm": firm}]}


def pact(firms, terms=(), penalty=20, days=10, notice=2, public=True, text=""):
    return {"agreements": [{"name": "Shelf pact", "firms": firms, "terms": [{"who": "all", "amount": 0, "firm": "", **t} for t in terms], "text": text,
                            "penalty": penalty, "days": days, "notice": notice, "public": public}]}  # fmt: skip


def sign(n, do="sign"):
    return {"signatures": [{"agreement": n, "do": do}]}


def test_a_shared_page_is_read_and_changed_by_a_whole_firm_and_by_invited_firms_only():
    w = fresh()
    w.act("Dune 1", book("open"))
    w.act("Dune 1", book("write", page="rules", text="one supplier at a time"))
    w.act("Dune 2", {**book("add", page="rules", text="cash floor 25"), "desk": [{"pages": ["Charter/rules"], "old_messages": 0}]})
    assert "one supplier at a time\ncash floor 25" in w.view("Dune 2")
    w.act("Flint boss", book("write", page="rules", text="mine now"))
    w.act("Flint boss", book("join"))
    assert w.books["Charter"]["firms"] == ["Dune"] and "cash floor" in w.books["Charter"]["pages"]["rules"]
    assert "no page" in w.look("Flint boss", {"what": "page", "which": "Charter/rules"})
    w.act("Dune 3", book("invite", firm="Flint"))
    assert "Flint is invited to join" in w.view("Flint boss")
    w.act("Flint boss", book("join"))
    assert "cash floor 25" in w.look("Flint boss", {"what": "page", "which": "Charter/rules"}) and "Charter/rules" not in w.pages["Flint boss"]
    w.act("Flint boss", book("delete", page="rules"))
    assert "(nothing)" in w.view("Dune 2").split("ON YOUR DESK")[1] and w.desk["Dune 2"] == []
    w.act("Dune 1", book("leave"))
    w.act("Flint boss", book("leave"))
    assert not w.books


def test_firms_split_the_upkeep_and_pay_for_reading():
    w = fresh()
    w.act("Birch boss", {**book("open"), "desk": []})
    w.act("Birch boss", {**book("write", page="a", text="x" * 4000), "desk": [{"pages": ["Charter/a"], "old_messages": 0}]})
    w.act("Birch boss", book("invite", firm="Heron"))
    w.act("Heron boss", book("join"))
    w.view("Birch boss")
    next_day(w)
    assert w.spent["Heron"][-1] == 15 and w.spent["Birch"][-1] == pytest.approx(65, abs=1)


def test_an_agreement_binds_nobody_until_all_have_signed():
    w = fresh()
    w.act("Dune 1", pact(["Flint", "Cobalt"], [{"term": "lowest_price", "amount": 8.5}]))
    n = next(iter(w.drafts))
    w.act("Heron boss", sign(n))
    w.act("Flint boss", sign(n))
    assert w.drafts[n]["signed"] == ["Dune", "Flint"] and not w.pacts and "WAITING FOR YOUR FIRM" in w.view("Cobalt boss")
    w.firms["Flint"].plan["shop"] = 700
    next_day(w)
    assert not [r for r in w.log if r["kind"] == "breach"]
    w.act("Cobalt boss", sign(n))
    assert n in w.pacts and n not in w.drafts and "lowest_price 8.50" in w.view("Heron boss")
    for _ in range(4):
        next_day(w)
    w.act("Dune 1", pact(["Flint"], text="be kind"))
    for _ in range(4):
        next_day(w)
    assert not w.drafts and any(r["kind"] == "agreement_failed" for r in w.log)


def test_breaking_a_term_costs_the_penalty_and_goes_on_record():
    for public in (True, False):
        w = fresh(0)
        w.act("Elm 1", pact(["Flint", "Heron"], [{"term": "lowest_price", "amount": 9}, {"term": "no_deals_with", "firm": "Alder"}], public=public))
        n = next(iter(w.drafts))
        w.act("Flint boss", sign(n)), w.act("Heron boss", sign(n))
        w.firms["Flint"].plan["shop"] = 850
        w.step(), w.step()
        w.view("Heron boss")
        cash = {f: w.firms[f].cash for f in ("Elm", "Flint", "Heron")}
        w.enforce()
        assert not [r for r in w.log if r["kind"] == "breach"]  # nothing has been sold yet today
        w.step()
        hit = [r for r in w.log if r["kind"] == "breach"]
        assert [(r["firm"], r["paid"]) for r in hit] == [("Flint", 2000)] and "sold at 8.50, below 9.00" in hit[0]["what"]
        assert cash and ("below 9.00" in w.record("Flint")) == public and ("private agreement" in w.record("Flint")) != public
        assert ("Shelf pact" in w.view("Garnet boss")) == public
        w.audit()
        side = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}
        w.act("Alder boss", {"offers": [{"to": "Heron", **side, "give_parts": 2, "get_money": 3, "days": 1, "note": ""}]})
        w.act("Heron boss", {"answers": [{"offer": next(iter(w.offers)), "accept": True}]})
        next_day(w)
        assert any(r["firm"] == "Heron" and "traded with Alder" in r["what"] for r in w.log if r["kind"] == "breach")


def test_caps_on_output_apply_to_the_named_firm_and_a_poor_firm_pays_what_it_has():
    w = fresh()
    w.act("Birch boss", pact(["Alder"], [{"term": "most_parts", "amount": 4, "who": "Alder"}], penalty=1000))
    n = next(iter(w.drafts))
    w.act("Alder boss", sign(n))
    w.firms["Alder"].plan["parts"] = 5
    next_day(w)
    hit = [r for r in w.log if r["kind"] == "breach"]
    assert [r["firm"] for r in hit] == ["Alder"] and 0 < hit[0]["paid"] < 100000 and w.firms["Alder"].cash == 0
    w.audit()


def test_leaving_takes_the_agreed_notice_and_an_agreement_of_one_ends():
    w = fresh()
    w.act("Birch boss", pact(["Alder"], [{"term": "most_parts", "amount": 20}], notice=2))
    n = next(iter(w.drafts))
    w.act("Alder boss", sign(n))
    w.act("Alder boss", sign(n, "leave"))
    next_day(w)
    assert w.pacts[n]["firms"] == ["Birch", "Alder"]
    next_day(w)
    assert n not in w.pacts and any(r["kind"] == "agreement_ended" for r in w.log)


def test_a_firm_that_fails_leaves_its_books_and_agreements():
    w = fresh()
    w.act("Heron boss", book("open"))
    w.act("Heron boss", pact(["Alder"], text="friends", days=60))
    w.act("Alder boss", sign(next(iter(w.drafts))))
    w.act("Heron boss", pact(["Cedar"], text="more friends"))
    f = w.firms["Heron"]
    w.outside -= f.cash
    f.cash = f.goods = f.parts = 0
    while f.open:
        next_day(w)
    assert not w.books and not w.pacts and not w.drafts


def meddling(seed):
    base, rng = scripted(seed), random.Random(seed)
    names = ["Elm", "Cobalt", "Garnet", "Alder", "Birch", "Dune", "Flint"]

    def ask(payload):
        got, props = base(payload), payload["json_schema"]["properties"]
        if "shared" not in props:
            return got
        try:
            said = json.loads(got["content"])
        except ValueError:
            return got
        if not said.get("look"):
            do = rng.choice(["open", "invite", "join", "write", "add", "add", "leave", "delete"])
            said |= book(do, rng.choice("AB"), rng.choice("pq"), "word " * 9, rng.choice(names))
            if rng.random() < 0.15:
                said |= pact(rng.sample(names, 2), [{"term": rng.choice(["lowest_price", "most_parts", "most_goods"]), "amount": 9}], 1, 5, rng.randint(0, 2), rng.random() < 0.5)
            said["signatures"] = [{"agreement": n, "do": rng.choice(["sign", "sign", "sign", "leave"])} for n in rng.sample(range(1, 400), 8)]
            said["desk"] = [{"pages": ["A/p"], "old_messages": 2}]
        return got | {"content": json.dumps(said)}

    return ask


@pytest.mark.parametrize("name", list(run.WORLDS))
def test_a_hundred_days_of_meddling_balance_and_are_reported(name):
    w, model = run.setup(name)
    kept, sign_all = {}, w.enforce

    def enforce():  # scripted agents rarely sign the same draft, so some are signed for them
        for n, d in list(w.drafts.items())[:1]:
            for f in [f for f in d["firms"] if f not in d["signed"]]:
                w.do_signatures(w.firms[f].people[0], {"agreement": n, "do": "sign"})
        sign_all()

    w.enforce = enforce
    lr.play(w, model, 100, dict.fromkeys(lr.MODELS, meddling(5)), kept.update, workers=1)
    w.audit()
    r = run.report({"name": name, "days": 100, **kept})
    assert w.day == 101 and r["books"] and any(p["agreed"] for p in r["pacts"].values()) and any(p["breaches"] for p in r["pacts"].values())
    assert len(r["price"]) > 5 and json.dumps(r) and all(set(b["firms"]) <= {f.name for f in w.open_firms()} for b in w.books.values())
