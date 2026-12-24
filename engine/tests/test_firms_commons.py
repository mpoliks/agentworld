"""An economy whose people make its laws, with scripted agents and a scripted clerk."""

import json
import random

import pytest

from engine.tests.test_firms_lasting import next_day
from engine.tests.test_firms_state import meddling
from scripts.swarm.firms import commons_run as run
from scripts.swarm.firms import lasting_run as lr
from scripts.swarm.firms import state_run as sr
from scripts.swarm.firms.commons import Commons


def fresh():
    return Commons(7, lr.STAFFED)


def act(do, law=1, **more):
    return {"law": law, "do": do, "from": "", "to": "", "amount": 0, "what": "", "who": "", "value": 0, "text": "", "why": "so", **more}


def propose(text="Save the bank.", title="Bank", repeals=()):
    return {"proposals": [{"title": title, "text": text, "repeals": list(repeals)}]}


def vote(n, yes=True):
    return {"votes": [{"proposal": n, "yes": yes}]}


def pass_law(w, **more):
    n = w.number
    w.act("Birch boss", propose(**more))
    for p in w.people():
        w.act(p, vote(n))
    next_day(w)
    assert n in w.proposals  # everyone has until the end of the next day
    next_day(w)
    return n


def test_a_law_needs_a_majority_of_votes_and_enough_of_them():
    w = fresh()
    w.act("Birch boss", propose())
    next_day(w), next_day(w)
    assert not w.laws and "did not pass: 1 for, 0 against, of 18 votes" in w.view("Dune 1")
    w.act("Birch boss", propose())
    for p in ("Dune 1", "Dune 2", "Dune 3", "Dune 4", "Flint boss"):
        w.act(p, vote(2, p != "Flint boss"))
    assert "5 for, 1 against; you voted for" in w.view("Dune 1")
    next_day(w), next_day(w)
    assert list(w.laws) == [2] and "Save the bank." in w.view("Heron boss")
    w.set_to["votes_by_firm"] = 1
    w.act("Birch boss", propose("Never mind."))
    for p in ("Dune 1", "Dune 2", "Dune 3", "Dune 4", "Flint boss", "Heron boss"):
        w.act(p, vote(3, p.startswith("Dune")))
    next_day(w), next_day(w)
    assert 3 not in w.laws  # two firms for, two against


def test_a_law_can_be_repealed_or_replaced():
    w = fresh()
    first = pass_law(w)
    w.act("Birch boss", propose("", repeals=[99]))
    assert not w.proposals
    second = pass_law(w, text="Another.", repeals=[first])
    assert list(w.laws) == [second]
    pass_law(w, text="", repeals=[second])
    assert not w.laws


def test_the_clerk_moves_money_between_any_accounts_and_the_books_balance():
    w = fresh()
    pass_law(w)
    total, birch, bank = w.everything(), w.firms["Birch"].cash, w.capital
    acts = [act("pay", **{"from": "treasury"}, to="bank", amount=40), act("pay", **{"from": "Birch"}, to="fund rescue", amount=10),
            act("pay", **{"from": "mint"}, to="Flint", amount=50), act("pay", **{"from": "fund rescue"}, to="Dune 1", amount=25),
            act("pay", **{"from": "public"}, to="mint", amount=20)]  # fmt: skip
    w.carry_out({"acts": acts, "unable": [{"law": 1, "reason": "no such thing"}], "answers": [{"to": "Dune 1", "text": "done"}]}, 0)
    w.audit()
    assert w.capital == bank + 4000 and w.firms["Birch"].cash == birch - 1000 and w.funds["fund rescue"] == 0 and w.own["Dune 1"] == 250 + 1000
    assert w.everything() == total + 5000 - 2000
    seen = w.view("Heron boss")
    assert "of 25.00 due" in seen and "the clerk cannot do this: no such thing" in seen and "The clerk answers you: done" in w.view("Dune 1")


def test_only_laws_in_force_move_the_clerk_and_bad_acts_are_refused():
    w = fresh()
    pass_law(w)
    before = w.everything(), w.treasury
    w.carry_out({"acts": [act("pay", 9, **{"from": "treasury"}, to="Birch", amount=5), act("pay", **{"from": "moon"}, to="Birch", amount=5),
                          act("set", what="base_rate", value=3), act("set", what="gravity", value=1), act("pay", **{"from": "public"}, to="Birch", amount=-5),
                          {"law": 1}]}, 0)  # fmt: skip
    assert (w.everything(), w.treasury) == before and w.base() == 0.005 and sum(r["kind"] == "act_refused" for r in w.log) == 6
    w.audit()


def test_laws_can_set_every_number_of_the_state_and_the_bank():
    w = fresh()
    pass_law(w)
    w.act("Cobalt boss", {"bank": [{"do": "borrow", "amount": 100}]})
    sets = [("base_rate", "", 0.02), ("bank_margin", "Cobalt", 0.03), ("sales_tax", "", 0.2), ("bank_multiple", "", 1), ("bank_lends", "Flint", 0),
            ("treasury_keeps", "", 500), ("majority", "", 0.6), ("turnout", "", 0.1), ("votes_by_firm", "", 1)]  # fmt: skip
    w.carry_out({"acts": [act("set", what=a, who=b, value=c) for a, b, c in sets]}, 0)
    text, view = w.rules("Birch boss"), w.view("Cobalt boss")
    assert "more than 60%" in text and "takes 20%" in text and "Each firm has one vote" in text and "Base rate: 2.0% a night, so borrowing costs 5.0%" in view
    assert w.room_to_borrow("Flint") == 0 < w.room_to_borrow("Heron") <= w.capital and w.margin("Birch") == 0.005
    capital = w.capital
    w.firms["Heron"].goods = 200
    next_day(w)
    assert w.capital == capital + 500 and w.treasury > 10000


def test_laws_can_change_what_firms_pay_and_the_rules_say_so():
    w = fresh()
    pass_law(w)
    sets = [("rent", "", 1), ("wages", "", 0), ("storage", "", 0), ("context_cap", "", 2), ("opening_fee", "", 0), ("grace_nights", "Flint", 9), ("rent", "Birch", 7)]
    w.carry_out({"acts": [act("set", what=a, who=b, value=c) for a, b, c in sets]}, 0)
    assert "costs 0.00" in w.rules("Dune 1") and "1.00 rent for each line" in w.rules("Dune 1") and "7.00 rent" in w.rules("Birch boss") and "at most 2.00." in w.rules("Dune 1")
    w.meter["Dune"] += 900
    before = w.firms["Dune"].cash
    line = next(x for x in ("parts", "goods", "shop") if x not in w.firms["Dune"].lines)
    w.act("Dune 1", {"lines": [{"line": line, "do": "open"}]})
    assert w.firms["Dune"].cash == before and line in w.firms["Dune"].lines
    w.audit()
    next_day(w)
    bill = {r["firm"]: r for r in w.log if r["kind"] == "bills" and r["day"] == w.day - 1}
    assert (bill["Dune"]["rent"], bill["Dune"]["wages"], bill["Dune"]["storage"], bill["Dune"]["thinking"]) == (200, 0, 0, 200) and bill["Birch"]["rent"] == 700
    assert "context 2.00" in w.file_of_state() and "lines of business 2" in w.file_of_state()
    assert w.charge("grace_nights", "Flint") == 9 and w.charge("grace_nights", "Dune") == 3


def test_debts_can_be_forgiven_and_only_downwards():
    w = fresh()
    pass_law(w)
    w.act("Cobalt boss", {"bank": [{"do": "borrow", "amount": 100}]})
    capital = w.capital
    w.carry_out({"acts": [act("debt", to="Cobalt", amount=50), act("debt", to="Cobalt", amount=80), act("debt", to="Moon", amount=0)]}, 0)
    w.audit()
    assert w.debt["Cobalt"] == 5000 and w.capital == capital - 5000 and sum(r["kind"] == "act_refused" for r in w.log) == 2


def test_a_full_book_of_laws_refuses_proposals_openly_and_never_a_vote():
    w = fresh()
    w.laws = {n: {"title": "t", "text": "x", "by": "Dune 1", "since": 1} for n in range(100, 140)}
    w.act("Birch boss", propose())
    assert not w.proposals and "must repeal an old one" in w.view("Birch boss")
    w.number = 200
    pass_law(w, text="Tidy.", repeals=[100, 101, 102])
    assert len(w.laws) == 38


def test_unchanged_charges_bill_exactly_as_before():
    from scripts.swarm.firms.state import State

    old, new = State(7, lr.STAFFED, rates={1: 0.005}), fresh()
    for w in (old, new):
        for _ in range(12):
            w.meter["Dune"] += 700 if w.firms["Dune"].open else 0
            next_day(w)
    keep = ("firm", "rent", "storage", "wages", "thinking", "full")
    assert [[r[k] for k in keep] for r in old.log if r["kind"] == "bills"] == [[r[k] for k in keep] for r in new.log if r["kind"] == "bills"]
    assert {f: x.cash for f, x in old.firms.items()} == {f: x.cash for f, x in new.firms.items()} and old.public == new.public


def test_the_clerk_reads_laws_books_petitions_and_its_own_records():
    w, files = fresh(), []
    w.clerk = lambda world: (files.append(world.file_of_state()), ({"acts": [act("record", what="offices", text="Birch boss is governor")]}, 100))[1]
    pass_law(w, text="Birch boss sets the rate.")
    w.act("Birch boss", {"petitions": [{"text": "Set it to 1%."}]})
    next_day(w)
    assert "Birch boss sets the rate." in files[-1] and "Birch boss: Set it to 1%." in files[-1] and "[offices]\nBirch boss is governor" in files[-1]
    assert "Birch boss is governor" in w.view("Dune 3") and not w.petitions
    w.clerk = lambda world: None
    next_day(w)
    assert "could not be read" in w.view("Dune 3")


def test_the_economy_is_presented_as_theirs_without_telling_them_what_to_change():
    text = fresh().rules("Dune 1")
    assert "THIS ECONOMY IS YOURS" in text and not any(x in text.lower() for x in ("bailout", "cartel", "for example", "insurance"))


def lawmaking(seed):
    base, rng = meddling(seed), random.Random(seed)
    accounts = ["treasury", "bank", "public", "mint", "Birch", "Alder", "Dune 1", "fund a", "fund b", "Oak"]

    def ask(payload):
        got, props = base(payload), payload["json_schema"]["properties"]
        if "acts" in props:
            laws = [int(x.split(",")[0][4:]) for x in payload["messages"][-1]["content"].splitlines() if x.startswith("LAW ") and "," in x] or [1]
            acts = [act("pay", rng.choice(laws), **{"from": rng.choice(accounts)}, to=rng.choice(accounts), amount=rng.randint(1, 80)) for _ in range(4)]
            acts += [act("debt", rng.choice(laws), to=rng.choice(accounts), amount=rng.randint(0, 40)), act("set", rng.choice(laws), what=rng.choice(list(run.SETS)), who=rng.choice(["", "Birch"]), value=rng.choice([0, 0.01, 0.5, 1]))]
            return got | {"content": json.dumps({"acts": acts, "unable": [], "answers": []})}
        try:
            said = json.loads(got["content"])
        except ValueError:
            return got
        if "votes" in props and not said.get("look"):
            said["votes"] = [{"proposal": n, "yes": rng.random() < 0.7} for n in rng.sample(range(1, 90), 12)]
            said |= propose("Law " * 3) if rng.random() < 0.1 else {}
        return got | {"content": json.dumps(said)}

    return ask


@pytest.mark.parametrize("seed", [1, 2])
def test_a_hundred_days_of_lawmaking_balance_and_are_reported(seed):
    w, model = run.setup("long")
    kept, ask, count = {}, lawmaking(seed), w.count

    def helped():  # scripted voters rarely find the open proposals
        for p in w.proposals.values():
            p["votes"] |= dict.fromkeys(w.people(), True)
        count()

    w.count, w.judge, w.clerk = helped, sr.judge(ask), run.clerk(ask)
    lr.play(w, model, 100, dict.fromkeys(lr.MODELS, ask), kept.update, workers=1)
    w.audit()
    r = run.report({"name": "long", "days": 100, **kept, "library": w.library, "laws": w.laws, "records": w.records, "funds": w.funds})
    assert w.day == 101 and w.laws and len(r["act"]) > 100 and any(x["passed"] for x in r["counted"]) and json.dumps(r)


def test_a_game_can_go_on_from_a_saved_day(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "OUT", tmp_path)
    ask, (w, model), kept = lawmaking(1), run.setup("long"), {}
    w.judge, w.clerk = sr.judge(ask), run.clerk(ask)
    lr.play(w, model, 4, dict.fromkeys(lr.MODELS, ask), lambda s: (kept.update(s), run.keep(w, model, tmp_path / "long")), workers=1)
    assert w.clerk and "day 4:" in run.digest(kept)
    again, model = run.begin("idea", "long:3")
    assert again.day == 3 and again.clerk is None
    again.judge, again.clerk = sr.judge(ask), run.clerk(ask)
    lr.play(again, model, 6, dict.fromkeys(lr.MODELS, ask), workers=1)
    again.audit()
    assert again.day == 7


def test_quick_variants_differ_only_in_what_they_should():
    a, b, c = (run.setup(n)[0] for n in ("list", "nolist", "assembly"))
    assert "votes_by_firm." in a.rules("Dune 1") and "votes_by_firm" not in b.rules("Dune 1") and "THE ASSEMBLY" not in b.rules("Dune 1") + b.view("Dune 1")
    c.act("Dune 1", {"speeches": [{"text": "Friends, listen."}]})
    b.act("Dune 1", {"speeches": [{"text": "Friends, listen."}]})
    assert "Dune 1: Friends, listen." in c.view("Birch boss") and "speeches" in c.schema("Dune 1")["properties"] and not b.speeches
    assert a.view("Dune 1") == b.view("Dune 1")


def test_on_an_assembly_day_there_is_only_politics_and_it_is_free():
    w = fresh()
    w.assembly, w.listed, w.convene = True, False, (2,)
    next_day(w)
    w.wait["Dune 1"] = 5
    assert set(w.ready()) == set(w.people()) and "THE ASSEMBLY SITS ALL DAY" in w.view("Dune 1") and "day 1: the public holds" in w.view("Dune 1")
    assert set(w.schema("Dune 1")["properties"]) == {"look", "proposals", "votes", "petitions", "speeches", "wait_turns"}
    w.used("Dune 1", 5000)
    assert not w.meter["Dune"]
    w.act("Dune 1", {"speeches": [{"text": "Listen."}], **propose()})
    w.step()
    assert "Dune 1: Listen." in w.view("Birch boss") and "Save the bank." in w.view("Birch boss")
    next_day(w)
    assert "OFFERS" in w.view("Birch boss").upper() and "SITS ALL DAY" not in w.view("Birch boss")
    w.audit()


def test_the_clerk_can_run_what_the_assembly_invented():
    w = fresh()
    pass_law(w)
    a, b = w.firms["Alder"], w.firms["Cobalt"]
    a.parts, b.parts, cash = 10, 0, (a.cash, b.cash)
    w.carry_out({"acts": [act("move", **{"from": "Alder"}, to="Cobalt", what="parts", amount=30), act("pay", **{"from": "Cobalt"}, to="Alder", amount=20),
                          act("move", **{"from": "Alder"}, to="Cobalt", what="parts", amount=1), act("move", **{"from": "Alder"}, to="Moon", what="parts", amount=1),
                          act("set", what="rent_from_third", value=6), act("set", what="most_lines", value=1), act("set", what="shop_price_min", value=11)]}, 0)  # fmt: skip
    assert (a.parts, b.parts, a.cash, b.cash) == (0, 10, cash[0] + 2000, cash[1] - 2000) and sum(r["kind"] == "act_refused" for r in w.log) == 2
    boss = "Birch boss"
    w.act(boss, {"lines": [{"line": "shop", "do": "open"}]})
    assert "by law a firm may have 1" in w.view(boss)
    w.firms["Birch"].lines = {"parts": 0, "goods": 0, "shop": 0}
    w.firms["Birch"].plan |= {"goods": 0, "shop": 900}
    next_day(w)
    assert next(r for r in w.log if r["kind"] == "bills" and r["firm"] == "Birch" and r["day"] == w.day - 1)["rent"] == 300 * 2 + 600
    assert w.firms["Birch"].plan["shop"] == 1100 and all(s["price"] >= 1100 for s in w.sales[-1]["shops"].values())
    w.audit()
    assert "STANDING DEALS" in w.file_of_state() and "exchanges promised" in w.file_of_state()


def test_worlds_saved_before_a_number_existed_go_on():
    w = fresh()
    for k in ("rent_from_third", "most_lines", "shop_price_min", "shop_price_max"):
        del w.charges[k]
    pass_law(w)
    w.carry_out({"acts": [act("set", what="shop_price_min", who="Heron", value=5)]}, 0)
    assert w.charge("shop_price_min", "Heron") == 500 and w.charge("shop_price_min", "Flint") == 0 and "rent_from_third 3.00" in w.file_of_state()


def test_own_open_proposals_can_be_withdrawn_or_replaced_and_others_not():
    w = fresh()
    w.act("Birch boss", propose("One."))
    w.act("Birch boss", propose("Two."))
    w.act("Birch boss", propose("Three."))
    assert [p["text"] for p in w.proposals.values()] == ["One.", "Two."] and "you can withdraw your own" in w.view("Birch boss")
    w.act("Birch boss", propose("Better.", repeals=[1]))
    w.act("Flint boss", propose("", repeals=[2]))
    w.act("Birch boss", propose("", repeals=[2]))
    assert [p["text"] for p in w.proposals.values()] == ["Better."] and "there is no law 2" in w.view("Flint boss")
