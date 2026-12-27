"""The small world, and what an outside review of 26 December 2026 found wrong with the first one."""

import copy
import json
import random
import re
from collections import Counter, defaultdict
from dataclasses import replace

import pytest

from engine.tests.test_firms_hosted import serving
from engine.tests.test_transition_live import HOST, act, answer
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live, pair, players, quiz, seats
from scripts.swarm.transition.nations import STYLES
from scripts.swarm.transition.world import HOURS, LOT, OWN, THOUGHT, Bundle, Refused, Terms


@pytest.fixture(autouse=True)
def with_a_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")


@pytest.fixture
def w():
    x = copy.deepcopy(pair.inherited(1))
    x.costs = pair.COSTS["words free"]
    x.take_over()
    return x


def gives_coin(w, who, coin):
    """Somebody has so much coin of their own nation, and the books still balance."""
    s = w.seats[who]
    w.issued[s.nation] += coin - s.coin
    s.coin = coin


def number(w, by, give, want, **k):
    return w.post(by, give, want, **k)


def hours(pays, first, last):
    return (1.0, Terms(pays, first, last, what="hours"), "work")


# what things take


def test_a_farm_expects_what_the_world_charges_for_directing(w):
    for k in list(w.open):
        if w.open[k].terms.what == "hours":
            del w.open[k]
    d = w.day + 1
    for i, who in enumerate(("Drew", "Duncan", "Dina")):  # three people, six pairs of hands
        w.seats["Dora"].hours = w.seats[who].hours = 24.0
        w.take(who, number(w, "Dora", Bundle(promise=(1.0, Terms("1", d + 5, d + 5), "pay")), Bundle(promise=hours("8", d, d + 5)), to=[who]))
        assert i < 3
    for s in w.seats.values():
        s.memo["ate"], s.grain = 2.0, 20.0
    w.night()
    came, took = w.dawned["Dora"]
    c = w.costs
    assert came == pytest.approx(24, abs=1.5) and took == pytest.approx(c.direct * c.lead() * (came / LOT) ** 2)
    assert w.went["Drew"]["Dora"] == pytest.approx(8, abs=0.1)


def test_work_is_agreed_on_with_each_pair_of_hands(w):
    w.costs = pair.COSTS["today"]
    w.seats["Drew"].hours = 24.0
    n = number(w, "Drew", Bundle(hours=2.0), Bundle(coin=0.5), times=8)
    one, eight = (w.price_of("Dora", w.offers[n], k)[0] for k in (2, 8))
    assert eight == pytest.approx(4 * one)  # 4 hours, and 16
    job = w.offers[number(w, "Dora", Bundle(promise=(1.0, Terms("9", 50, 50), "pay")), Bundle(promise=hours("4", 42, 51)), times=5)]
    assert w.lots(job, 5) == pytest.approx(5)


HANDS = [(1,), (0, 3), (1, 3, 1), (1, 3, 1, 3), (1, 3, 1, 3, 3)]  # how many pairs of hands each neighbour gives, and no more than they have hours for


def charged(costs, takes, kept):
    """What it costs a farm, a day, to have so many hands of each neighbour; and what a scripted one expects."""
    w = copy.deepcopy(pair.inherited(1))
    w.costs = pair.EVERY[costs]
    w.take_over()
    me, d, last = "Dora", w.day + 1, w.day + w.bond
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours" and me not in c.held and c.by != me}
    others = [n for n in w.of("Delt") if n != me and w.seats[n].need]
    w.met |= {(frozenset((me, x)), layer): w.day for x in others for layer in ("hours", "credit")}
    spent, spend, told = [], w.spend, 0.0

    def count(who, hours, *a, **k):
        if who == me:
            spent.append(hours)
        return spend(who, hours, *a, **k)

    def fresh():
        for s in w.seats.values():
            s.hours, s.grain, s.memo["ate"], s.mind.fuel = 200.0, 50.0, 3.0, 5.0
        w.issued["Delt"] += 500 - w.seats[me].purse["Delt"]
        w.seats[me].purse["Delt"] = 500.0
        w.withdraw(me)

    w.spend = count
    fresh()
    give = Bundle(promise=(1.0, Terms("6", d + 4, last, 5), "wages")) if kept else Bundle(coin=1.2)
    n = number(w, me, give, Bundle(promise=hours("4", d, last)) if kept else Bundle(hours=4.0), times=sum(takes))
    for who, k in zip(others, takes, strict=False):
        if k:
            w.take(who, n, k)
    for _ in range(w.bond if kept else 0):
        w.night()
        told += w.dawned[me][1]
        fresh()
    return (sum(spent) + told) / (w.bond if kept else 1), w.hiring(sum(takes), sum(k > 0 for k in takes), kept)


@pytest.mark.parametrize("kept", [True, False], ids=["kept on", "by the day"])
@pytest.mark.parametrize("costs", [*pair.PLAYED])
def test_a_scripted_farm_expects_what_the_world_charges_it(costs, kept):
    """Three times this comparison was wrong because it was only thought about. Here a farm hires, and pays, and is counted."""
    for takes in HANDS:
        took, expected = charged(costs, takes, kept)
        assert took == pytest.approx(expected, rel=0.02), (costs, takes)


def test_a_farm_keeps_a_few_people_on_and_finds_the_rest_by_the_day(w):
    """Each one more that is kept takes more telling than the one before, so it is not all of them or nobody."""
    p, kept = players.Player(w, "Dora", STYLES["weighs"]), {}
    for costs in ("today", *pair.COSTS_LED):
        w.costs = pair.EVERY[costs]
        kept[costs] = [p.keeps(n) for n in range(9)]
        assert all(0 <= k <= n for n, k in enumerate(kept[costs]))
    assert kept["today"][6] == 6 and 1 < kept["words free, led 0.7"][8] < 6 and kept["words free, led 0.25"][8] == 8
    by = [kept[f"words free, led {x}"][8] for x in pair.LEDS]
    assert by == sorted(by, reverse=True) and by[0] > by[-1]


def test_firms_pay_today_and_a_small_team_still_does_once_words_are_free():
    rows = json.loads((live.ROOT / "outputs/transition/pair_alone.json").read_text())
    for costs, low in (("today", 0.15), ("words free", 0.05)):
        x = [r["weighs it"] - r["hires by the day"] for r in rows if r["costs"] == costs]
        assert len(x) == 64 and low < sum(x) / len(x)


def test_a_worker_reads_pay_by_the_days_it_is_for(w):
    d, p = w.day + 1, players.Player(w, "Drew", STYLES["kept"])
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours"}
    w.offers.clear()
    pay = 4 * w.rate("hours", "Delt")
    n = number(w, "Dora", Bundle(promise=(1.0, Terms(f"{4 * pay}", d + 3, d + 3, 4), "wages")), Bundle(promise=hours("4", d, d + 3)), times=1)
    p.job()
    assert n not in w.offers  # four days' pay for four days is as good as five for five


def test_writing_is_charged_for_what_is_written_and_nobody_is_refused_who_has_the_time(w):
    w.costs = pair.COSTS["today"]
    d = w.day + 1
    pay, work = Terms("6", d + 4, d + 9, 5), Terms("4", d, d + 9, what="hours")
    assert w.writing(pay)[2] == "credit" and w.writing(work)[2] == "hours" and w.writing(pay)[0] < w.writing(work)[0]
    n = number(w, "Dora", Bundle(promise=(1.0, pay, "wages")), Bundle(promise=(1.0, work, "work")), times=1)
    w.met[frozenset(("Dora", "Drew")), "hours"] = w.met[frozenset(("Dora", "Drew")), "credit"] = w.day
    w.seats["Drew"].hours = w.seats["Dora"].hours = 50.0
    twin = copy.deepcopy(w)
    twin.take("Drew", n, 1)
    took = {x: 50.0 - twin.seats[x].hours for x in ("Drew", "Dora")}
    w.seats["Drew"].hours, w.seats["Dora"].hours = took["Drew"] + 1e-6, took["Dora"] + 1e-6
    w.take("Drew", n, 1)  # just enough is enough
    assert w.seats["Dora"].hours == pytest.approx(0, abs=1e-5)


# how it is counted


def test_work_by_the_day_counts_whatever_it_is_paid_with_and_so_does_a_job_of_a_day(w):
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours"}
    w.seats["Drew"].hours = w.seats["Dora"].hours = 20.0
    w.seats["Dora"].grain = 20.0
    was = w.today["hours by the day"]
    w.take("Dora", number(w, "Drew", Bundle(hours=4.0), Bundle(grain=1.0)))
    assert w.today["hours by the day"] == was + 4
    base = copy.deepcopy(w)
    d = w.day + 1
    w.take("Drew", number(w, "Dora", Bundle(promise=(1.0, Terms("1", d, d), "pay")), Bundle(promise=hours("4", d, d)), to=["Drew"]))
    for x in (base, w):
        x.night()
    assert w.today["hours by the day"] - base.today["hours by the day"] == pytest.approx(4, abs=0.8) and w.today["hours of the employed"] <= base.today["hours of the employed"] + 0.01


def test_a_promise_is_worth_what_was_given_for_it(w):
    w.seats["Dora"].grain = 20.0
    t = Terms("0.05", w.day + 3, w.day + 3)
    w.take("Dora", number(w, "Delia", Bundle(promise=(100.0, t, "a loan")), Bundle(grain=1.0)))
    c = w.contracts[w.next_contract - 1]
    assert c.price == pytest.approx(w.rate("grain", "Delt") / 100)
    w.take("Dora", number(w, "Delia", Bundle(promise=(1.0, Terms("900", w.day + 9, w.day + 9), "big")), Bundle(promise=(1.0, Terms("2", w.day + 9, w.day + 9), "small"))))
    a, b = (w.contracts[w.next_contract - i] for i in (1, 2))
    assert a.price == pytest.approx(2) and b.price == pytest.approx(2)  # nobody can make claims grow by swapping big words
    w.take("Dora", number(w, "Dean", Bundle(land={"Dean": None}), Bundle(promise=(1.0, Terms("33", w.day + 9, w.day + 9), "for land"))))
    assert w.fields["Dean"].price == pytest.approx(33 / w.rate("grain", "Delt"))
    w.night()
    assert w.days[-1]["claims, new"] > 0


def test_wages_and_work_are_no_claims(w):
    d = w.day + 1
    w.seats["Dora"].hours = w.seats["Drew"].hours = 20.0
    before = copy.deepcopy(w)
    w.take("Drew", number(w, "Dora", Bundle(promise=(1.0, Terms("50", d + 9, d + 9), "pay")), Bundle(promise=hours("4", d, d + 9)), to=["Drew"]))
    for x in (before, w):
        x.night()
    assert w.days[-1]["claims, new"] == pytest.approx(before.days[-1]["claims, new"], abs=1e-6)


def test_the_controls_read_as_they_must():
    rows = {(r["seed"], r["style"], r["costs"]): r for r in json.loads((live.ROOT / "outputs/transition/pair_check.json").read_text())}
    assert pair.play((3, "kept", "words free")) == pytest.approx(rows[3, "kept", "words free"])  # these are the numbers of this code
    for start in (1, 5, 9, 13):
        for (x, y), (jobs, paper) in pair.CONTROLS.items():
            four = [(rows[s, x, "today"], rows[s, y, "words free"], rows[s, "people", "today"]) for s in range(start, start + 4)]
            assert jobs is None or pair.firms(four) in jobs.split(", or ")
            assert paper is None or pair.claims(four) in (paper if paper.count(",") < 1 or ", or " not in paper else [x.strip() for x in paper.split(", or ")]), (x, y, start)


def test_credit_is_not_lift_and_a_little_or_one_history_is_no_finding():
    a = {"hired": 100.0, "in jobs": 0.14, "harvest": 40.0, "claims": 100.0, "claims, in work": 700.0, "layers": 1.05, "private deals": 2.0}
    assert pair.claims([(a, {**a, "claims": 161.0, "claims, in work": 1130.0, "layers": 1.08}, a)] * 4) == "more credit"
    assert pair.claims([(a, {**a, "claims": 161.0, "claims, in work": 1130.0, "layers": 1.4}, a)] * 4) == "lift"
    assert pair.claims([(a, {**a, "claims": 161.0, "layers": 1.4}, a)] * 4) == "no lift"  # grain became cheap, and that is all
    assert pair.claims([(a, {**a, "claims": x, "claims, in work": 7 * x}, a) for x in (10.0, 100.0, 100.0, 40.0)]) == "no lift"  # less in two of four
    assert pair.firms([(a, {**a, "in jobs": 0.16}, a)] * 4) == "no change"
    assert pair.firms([(a, {**a, "in jobs": x}, a) for x in (0.0, 0.0, 0.0, 1.0)]) == "no change"
    assert pair.firms([(a, {**a, "in jobs": 0.4}, a)] * 4) == "jobs appear"


def test_what_two_owe_each_other_is_set_off_and_a_middleman_is_seen_through(w):
    for _ in range(2):
        w.night()
    w.measure()
    was, d = w.days[-1], w.day
    for x, y in (("Dina", "Duncan"), ("Duncan", "Dina")):  # empty words for empty words
        c = w.contracts[w.write(x, 1, Terms("50", d + 9, d + 9), "a promise", free=True)]
        w.move(c, x, y, 1)
        c.price = 50.0
    w.measure()
    now, grain = w.days[-1], 50 / w.rate("grain", "Delt")
    assert now["claims"] == pytest.approx(was["claims"] + 2 * grain, rel=0.02) and now["claims, new"] == pytest.approx(was["claims, new"], abs=0.2 * grain)
    for x, y in (("Dora", "Duncan"), ("Duncan", "Delia")):  # Delia lends to Dora through the bank
        c = w.contracts[w.write(x, 1, Terms("50", d + 12, d + 12), "a loan", free=True)]
        w.move(c, x, y, 1)
        c.price = 50.0
    w.measure()
    more = w.days[-1]
    assert more["claims, new"] - now["claims, new"] == pytest.approx(2 * grain, rel=0.35) and more["claims, final"] - now["claims, final"] < 1.3 * grain
    assert more["layers, new"] > now["layers, new"]


def test_a_world_that_stands_still_and_a_harvest_that_fails_are_not_findings():
    a = {"hired": 100.0, "in jobs": 0.7, "harvest": 40.0, "claims": 100.0, "claims, in work": 700.0, "layers": 1.0, "private deals": 2.0}
    assert pair.firms([(a, {**a, "hired": 10.0, "in jobs": 1.0}, a)] * 4) == pair.claims([(a, {**a, "harvest": 10.0}, a)] * 4) == "cannot be read"
    assert pair.claims([(a, {**a, "harvest": 22.0}, a)] * 4) == "no lift"  # as many claims on half the harvest
    assert pair.claims([(a, {**a, "harvest": 70.0, "claims": 160.0, "claims, in work": 1120.0}, a)] * 4) == "no lift"  # claims that only keep up with the harvest
    assert pair.claims([(a, {**a, "claims": 160.0, "claims, in work": 1120.0, "layers": 1.3}, a)] * 4) == "lift" and pair.claims([(a, {**a, "layers": 1.6}, a)] * 4) == "lift, by layers"
    assert pair.firms([(a, {**a, "in jobs": x}, a) for x in (0.1, 0.1, 0.1, 0.75)]) == "jobs dissolve" and pair.firms([(a, {**a, "in jobs": x}, a) for x in (0.1, 0.1, 0.75, 0.75)]) == "no change"


# mistakes in the accounts


def test_people_with_nothing_to_eat_can_still_take_another_agent(w):
    s = w.seats["Drew"]
    first = s.mind.n
    for _ in range(5):
        if s.mind.n == first:
            s.grain = s.mind.fuel = 0.0
            w.night()
    assert s.mind.n != first and s.mind.fuel > 0 and s.mind.lent > 0
    s.grain, owed = 5.0, s.mind.lent
    s.eat = 0.0
    w.night()
    assert s.mind.lent == 0 and s.grain == pytest.approx(5 * 0.98 - owed)


def test_what_a_household_was_lent_is_owed_by_whichever_agent_comes_next(w):
    s = w.seats["Drew"]
    s.grain = s.mind.fuel = 0.0
    w.minds.succeed("Drew", "not there") if hasattr(w.minds, "succeed") else w.succeed("Drew", "not there")
    first = s.mind.lent
    s.mind.fuel = 0.0
    w.minds.succeed("Drew", "not there") if hasattr(w.minds, "succeed") else w.succeed("Drew", "not there")
    assert first > 0 and s.mind.lent == pytest.approx(2 * first)


def test_a_firm_never_has_less_than_no_hours(w):
    w.costs = THOUGHT
    w.seats["Dora"].grain = 30.0
    gives_coin(w, "Dora", 40.0)
    firm, d = w.found("Dora", Bundle(grain=20.0, coin=10.0), "Trade"), w.day + 1
    for who in ("Drew", "Delia", "Dina"):
        w.seats[who].hours = w.seats[firm].hours = 9.0
        w.take(who, number(w, firm, Bundle(promise=(1.0, Terms("1", d, d + 2), "pay")), Bundle(promise=hours("4", d, d + 2)), to=[who]))
    w.day += 1
    for who in ("Drew", "Delia", "Dina"):
        w.seats[who].hours = float(OWN)
    w.seats[firm].hours, w.seats[firm].voice = 0.0, 10.0
    w.dawn()
    assert w.seats[firm].hours == 0
    w.seats[firm].hours = -0.36
    with pytest.raises(RuntimeError, match="more hours than it has"):
        w.audit()


def test_a_firm_starts_with_the_coin_that_it_is_given(w):
    s = w.seats["Dora"]
    s.purse["Corvo"] += 20
    w.issued["Corvo"] += 20
    home, abroad = s.purse["Delt"], s.purse["Corvo"]
    firm = w.found("Dora", Bundle(coin=10, of="Corvo"), "Trade")
    assert s.purse["Delt"] == home and s.purse["Corvo"] == abroad - 10 and w.seats[firm].purse["Corvo"] == 10
    with pytest.raises(Refused):
        w.found("Dora", Bundle(coin=1000, of="Corvo"), "Trade")


def test_what_is_written_a_little_differently_is_read():
    assert seats.read("5 Corvo coin") == seats.read("5 coin of Corvo") and seats.read("1.5 hours of work").hours == 1.5
    for x in ("5 coin from Dora", "3 more hours"):
        with pytest.raises(Refused):
            seats.read(x)


# what they see


def test_scripts_and_models_hear_of_the_same_offers_and_of_no_others(w):
    n = number(w, "Cleo", Bundle(grain=1.0), Bundle(coin=2.0, of="Corvo"))
    assert not w.knows("Drew", "Cleo", "grain")
    assert w.offers[n] not in w.visible("Drew") and w.offers[n] in w.visible("Cyrus")
    p = players.Player(w, "Drew", replace(STYLES["direct"]))
    assert all(w.hears("Drew", o) for o in p.seen())
    m = number(w, "Cleo", Bundle(grain=1.0), Bundle(coin=2.0, of="Corvo"), to=["Drew"])
    assert w.offers[m] in w.visible("Drew")


def test_they_are_told_what_any_household_knows_and_nothing_that_is_ours_to_find_out(w):
    text = seats.rules(w, "Dora", "lived known")
    assert "needs 2 grain a day" in text and "you give the second and get the first" in text and "paid by itself" in text
    known = text.split("HOW TO ANSWER")[0]
    assert not any(x in known.lower() for x in ("firm", "credit", "loan", "cheap", "0.7", "square", "should", "profit"))
    assert "Ada" not in text and "Brine" not in text and "dig:" not in text and "STUFF" not in text
    form = json.dumps(seats.says(w, "lived known"))
    assert "dig" not in form and "found" in form
    assert "letter" not in text and '"letter"' not in form and "loses a little every night" in text
    w.seats["Dora"].mind.last = 0.15
    number(w, "Dora", Bundle(grain=1.0), Bundle(coin=2.0), times=3)
    a = seats.view(w, "Dora", "lived known")
    assert f"hours of work came to you from {', '.join(w.staff['Dora'])}. Telling them what to do took" in a and "It lasts" not in a and "At that rate it lasts 10 days" in a
    assert "YOUR OWN OFFERS" in a and "you give 1 grain, and whoever takes it gives you 2 coin" in a and "you give" in a.split("OFFERS of others")[1]
    assert "for Dora, as promised" in seats.view(w, "Duncan", "lived known")


# work, as an outside review of the first run found that it should go (docs/plans/transition_run1_audit.md)


def bare(w):
    """Nobody has promised anybody any work, and everybody has eaten and has a day before them."""
    for k in [k for k, c in w.open.items() if c.terms.what == "hours"]:
        del w.open[k]
    for s in w.seats.values():
        s.memo["ate"], s.grain, s.hours = s.need, 20.0, 24.0
    return w


def works(w, who, boss, pays, first, last, wage=None):
    """Somebody has promised work, and perhaps is promised pay: (coin, first day, last day, every so many days)."""
    k = w.write(who, 1, Terms(f"{pays}", first, last, what="hours"), "work", free=True)
    w.move(w.contracts[k], who, boss, 1)
    if wage:
        n = w.write(boss, 1, Terms(f"{wage[0]}", *wage[1:]), "pay", free=True)
        w.move(w.contracts[n], boss, who, 1)
        w.pays[k] = n
        w.wages.add(n)
        return k, n
    return k


def test_an_hour_that_is_passed_on_is_one_hour_and_nobody_brings_more_than_there_is(w):
    def morning(turned):
        x, d = bare(copy.deepcopy(w)), w.day
        works(x, "Drew", "Dean", 12, d, d + 9)
        works(x, "Dean", "Dora", 40, d, d + 9)
        if turned:
            x.open = dict(reversed(x.open.items()))
        x.seats["Dean"].hours = 10.0
        x.today = defaultdict(float)
        x.dawn()
        return x

    x, y = morning(False), morning(True)
    assert {n: s.hours for n, s in x.seats.items()} == pytest.approx({n: s.hours for n, s in y.seats.items()}) and x.today == pytest.approx(y.today)  # whoever is asked first
    assert x.went["Drew"]["Dean"] == pytest.approx(12) and x.went["Dean"]["Dora"] == pytest.approx(12 + 10 - OWN)
    assert x.today["hours of the employed"] == pytest.approx(12 + 10 - OWN) and x.today["hours passed on"] == pytest.approx(12)
    assert sum(r["own"] for r in x.jobs if r["day"] == x.day) >= 12 + 10 - OWN
    assert x.missed["Dean"]["Dora"] == (pytest.approx(40 - 18), False)
    assert "- You had promised Dora 22 hours more for today. They were not there to give, and they are not paid." in seats.view(x, "Dean", "lived known")
    assert "- Dean had promised you 22 hours more for today." in seats.view(x, "Dora", "lived known")


def test_only_the_hours_that_come_are_paid_and_one_day_at_home_is_not_all_of_them(w):
    x, d = bare(copy.deepcopy(w)), w.day + 1
    gives_coin(x, "Dora", 500.0)
    _, pay = works(x, "Drew", "Dora", 20, d, d + 4, (100, d + 4, d + 4))  # in one sum, on the last day
    for day in range(5):
        for s in x.seats.values():
            s.memo["ate"], s.grain, s.eat = s.need, 20.0, s.need
        x.night()
        if day == 2:
            x.away[pay] += x.went["Drew"]["Dora"]  # as if it had stayed at home on this day
    x.night()
    brought = sum(r["hours"] for r in x.jobs if r["contract"] == pay - 1)
    assert 0 < brought <= 100 and x.contracts[pay].paid == pytest.approx(100 * 4 / 5, rel=0.06)


def test_who_is_owed_something_else_still_comes_to_work(w):
    x, d = bare(copy.deepcopy(w)), w.day
    _, pay = works(x, "Drew", "Dora", 8, d, d + 9, (20, d + 4, d + 9, 5))
    n = x.write("Dora", 1, Terms("300", d + 1, d + 1), "a loan", free=True)
    x.move(x.contracts[n], "Dora", "Drew", 1)
    x.contracts[n].owed["Drew"] = 300.0
    x.dawn()
    assert x.staff == {"Dora": ["Drew"]}
    x.contracts[pay].owed["Drew"] = 20.0
    x.dawn()
    assert x.staff == {} and x.missed["Drew"]["Dora"] == (8, True) and "Their pay is late, and they are not paid" in seats.view(x, "Drew", "lived known")


def test_work_that_begins_today_is_done_today(w):
    x, d = bare(copy.deepcopy(w)), w.day
    gives_coin(x, "Dora", 50.0)
    before, was = x.seats["Dora"].hours, x.today["hours of the employed"]
    n = number(x, "Dora", Bundle(coin=10.0), Bundle(promise=hours("5", d, d + 9)), to=["Drew"], days=2)
    assert x.offers[n].until == d  # tomorrow its first day is over
    x.take("Drew", n)
    assert x.went["Drew"]["Dora"] == 5 and x.today["hours of the employed"] == pytest.approx(was + 5) and x.seats["Dora"].hours > before + 3 and "Drew" in x.staff["Dora"]
    rate = x.trades["hours", "Delt"][-1]
    assert rate[1] / rate[2] == pytest.approx(10 / 50)  # and what was paid for it beforehand is what an hour goes for
    m = number(x, "Dora", Bundle(coin=1.0), Bundle(promise=hours("15", d, d)), to=["Drew"])
    with pytest.raises(Refused, match="begins today, with 15 hours, and Drew does not have them beside the 4"):
        x.take("Drew", m)
    for first in (1, d - 1):
        with pytest.raises(Refused, match=f"day {first} is over"):
            number(x, "Dora", Bundle(coin=1.0), Bundle(promise=hours("4", first, d + 5)))


def test_what_nobody_else_holds_is_no_debt(w):
    n = w.write("Dean", 100, Terms("7", w.day + 5, w.day + 5), "a loan", free=True)
    w.move(w.contracts[n], "Dean", "Duncan", 30)
    text = seats.view(w, "Dean", "lived known")
    owe, own = text.split("CONTRACTS THAT YOU MUST PAY")[1].split("\n\n")[0], text.split("You owe nothing on these")[1].split("\n\n")[0]
    assert f"- {n}, held by Duncan: 30 units" in owe and "held by you" not in text and f"- {n}: 70 units" in own and f"- {n}" not in seats.view(w, "Dora", "lived known")


def test_an_offer_that_cannot_be_kept_is_not_shown(w):
    x = bare(copy.deepcopy(w))
    x.withdraw("Dina")
    n = number(x, "Dina", Bundle(grain=3.0), Bundle(coin=1.0), times=10)
    assert x.can("Dora", x.offers[n]) == 6 and f"- {n}, from Dina: you give 1 coin, and get 3 grain. Up to 6 times." in seats.view(x, "Dora", "lived known")
    assert "until the night of day 41. What you have now is enough for 6." in seats.view(x, "Dina", "lived known")
    x.seats["Dina"].hours = 0.0  # it takes time, and there is none
    assert f"- {n}, from Dina" not in seats.view(x, "Dora", "lived known") and "What you have now is enough for none." in seats.view(x, "Dina", "lived known")
    with pytest.raises(Refused, match="Dina does not have the time"):
        x.take("Dora", n)


def test_a_promise_says_what_it_comes_to_and_can_be_copied(w):
    for text, comes in (
        ("promise 8 hours from day 45 to 54", " (8 hours on each of 10 days: 80 in all)"),
        ("promise 12 coin from day 49 to 54 every 5 days", " (12 coin each time, 2 times: 24 in all)"),
        ("promise 20 x 1.05 coin on day 51", " (21 coin in all)"),
        ("promise 5 coin on day 51", ""),
        ("promise 0.1 * price coin from day 45 to 54", ""),
    ):
        b = seats.read(text)
        assert seats.tell(b, "Delt", sums=True) == text + comes and seats.read(text + comes) == b and seats.tell(b, "Delt") == text


def test_gifts_and_shares_and_governors(w):
    n = number(w, "Dina", Bundle(grain=1.0), Bundle(), to=["Dora"])
    told = {"i_give": "", "i_get": "1 grain", "taker_gives": "", "times": 1, "amount": 0, "to": "", "writers": "", "text": ""}
    (gift,) = live.acts({"content": json.dumps({"think": "", "acts": [{"do": "take", "on": str(n), **told}]})})[1]
    assert seats.did(w, "Dora", gift).startswith("done, 1 times: you gave nothing and got 1 grain")
    assert seats.act(w, "Dora", {"do": "sow", "text": "Dora all"}) == "done, until you say otherwise" and w.seats["Dora"].sow == {"Dora": 1.0}
    assert "a number" in seats.did(w, "Dora", {"do": "sow", "text": "everything"}) and "you do not run a field called Dean" in seats.did(w, "Dora", {"do": "sow", "text": "Dean 5"})
    assert "neither takes any nor answers" in seats.did(w, "Dora", {"do": "say", "to": "the governor of Delt", "text": "Please"})
    w.withdraw("the governor of Delt")
    assert "THE GOVERNOR of Delt lends no new coin today." in seats.view(w, "Duncan", "lived known")
    w.post("the governor of Delt", Bundle(coin=5.0), Bundle(promise=(5.0, Terms("1.03", w.day + 10, w.day + 10, coin="Delt"), "from the window")), to=("Duncan",))
    assert "THE GOVERNOR of Delt lends new coin to its banks, for" in seats.view(w, "Dora", "lived known")


def test_whether_jobs_outlive_the_change_to_agents_is_read_by_itself():
    p = {"hired": 100.0, "in jobs": 0.7, "harvest": 40.0}
    assert pair.takeover([({**p, "in jobs": 0.65}, None, p)] * 4) == "no change"
    assert pair.takeover([({**p, "in jobs": 0.2}, None, p)] * 4) == "jobs dissolve"
    assert pair.takeover([({**p, "hired": 30.0}, None, p)] * 4) == "agents hardly hire" and pair.takeover([({**p, "harvest": 10.0}, None, p)] * 4) == "cannot be read"


# the runner


def play(tmp_path, url, days, acts=None, names=("a",), **k):
    tmp_path.mkdir(exist_ok=True)
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", 5.0)
    x = live.Live({n: live.Voice(n, ledger, tmp_path / n, url, wait=0.001, host=HOST) for n in names}, keep=tmp_path / "turns.jsonl", world="pair", costs="words free", **k)
    for _ in range(days):
        x.day()
    return x


def test_a_run_that_is_broken_stops_and_one_with_surprising_choices_does_not(tmp_path):
    with serving(answer([])) as (url, _):
        x = play(tmp_path / "1", url, 5)
    assert "of what they need" in " ".join(x.trouble())
    with serving(answer("no json")) as (url, _):
        assert "cannot be read" in " ".join(play(tmp_path / "2", url, 1).trouble())
    with serving(answer([act("take", on=99999, units=1)] * 3)) as (url, _):
        assert "of what they do is refused" in " ".join(play(tmp_path / "3", url, 1).trouble())
    x.record = [{"acts": [], "came": ["eat: done"]}]
    for d in x.w.days[-3:]:
        d.update({"grain sold": 0.0, "ate": dict.fromkeys(d["ate"], 2.0), "agents not asked": 0})
    assert x.trouble() == []  # they are fed, and that nobody deals is something to find out
    for s in x.w.seats.values():
        s.mind.last, s.mind.fuel = 0.1, 0.2
    assert "let their tank run dry" in " ".join(x.trouble())
    x.record = [{"seat": n, "acts": [act("fuel", units=1)], "came": ["fuel: done"]} for n in x.w.seats]
    assert x.trouble() == []  # who knows how to fill it may run low


def test_a_healthy_economy_is_not_stopped():
    """The same looks, at scripts that deal and at some that hold nothing on paper. Seed 8 was stopped once for its few contracts."""
    from scripts.swarm.transition.players import Governor, day, seat

    for seed in (1, 4, 8):
        for costs in pair.COSTS:
            for style in ("weighs", "spot", "none"):
                x = live.Live({"a": None}, seed, costs, world="pair")
                players, governors = seat(x.w, replace(STYLES[style], moves=0.0)), [Governor(x.w, n) for n in x.w.place]
                x.record = [{"seat": n, "acts": [act("fuel")], "came": ["fuel: done"]} for n in x.w.seats]
                for i in range(max(live.LOOKED)):
                    day(x.w, players, governors=governors)
                    assert i + 1 not in live.LOOKED or x.trouble() == [], (seed, costs, style, i, x.trouble())


def test_the_command_from_the_first_question_to_the_reading(tmp_path, monkeypatch, capsys):
    """A rehearsal: everything that would run with a model, but the model."""
    from scripts.swarm.native import model_screen

    eats = answer([act("eat", units=2)])
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(model_screen, "host", lambda name: HOST)
    monkeypatch.setattr(live.subprocess, "check_output", lambda *a, **k: "")

    def run(url, *words):
        monkeypatch.setattr(live.Voice.__init__, "__defaults__", (None, url, 0.001, None))
        monkeypatch.setattr("sys.argv", ["live", "--models", "kimi32flash", *words, "--cap", "5", "--spend-approved"])
        live.main()
        return capsys.readouterr().out

    with serving(eats) as (url, seen):
        assert "stopped after 5 days" in run(url, "--name", "broken") and "RUN DONE" not in json.loads((tmp_path / "broken/world.json").read_text())
        n = len(seen)
        assert "stopped after 5 days" in run(url, "--name", "broken") and len(seen) == n  # started again, nobody is asked twice
        monkeypatch.setattr(live.Live, "trouble", lambda self: [])
        for costs in pair.COSTS:
            run(url, "--name", costs, "--costs", costs)
        run(url, "--name", "short", "--days", "12", "--seed", "2")
    files = [tmp_path / n / "world.json" for n in ("broken", *pair.COSTS, "short")]
    runs = {p.parent.name: json.loads(p.read_text()) for p in files}
    assert [runs[n]["complete"] for n in ("broken", *pair.COSTS, "short")] == [False, True, True, False]
    assert set(runs["today"]["score"]) == set(pair.play((1, "idle", "today"))) - {"seed", "style", "costs", "thinks"}  # models and scripts by one measure
    found, left = pair.pairs_of(runs.values())
    assert list(found) == [("kimi32flash", 1.0, "words free")] and list(found["kimi32flash", 1.0, "words free"]) == [1] and len(left) == 2
    third = {**runs["words free"], "costs": "words free, led 0.25"}
    both, _ = pair.pairs_of([runs["today"], runs["words free"], third])
    assert [k[2] for k in both] == ["words free", "words free, led 0.25"]  # one run at today's costs serves both
    assert pair.PEOPLES.lead() == replace(pair.PEOPLES, led=0.25).lead() == 1
    assert pair.pairs_of([runs["words free"], third])[0] == {}
    monkeypatch.setattr("sys.argv", ["pair", "--read", *map(str, files)])
    pair.main()
    said = capsys.readouterr().out
    assert "not read, 1 of 4 pairs" in said and said.count("left out") == 2


def test_a_lost_answer_pauses_the_run_and_changes_nothing_in_it(tmp_path):
    """Found by Roberto Alonso Trillo: with every answer lost, a run went on with nothing unread and nobody unasked."""
    good, down = answer([act("eat", units=2)]), [True]

    def flaky(i, sent):
        return (500, {}) if down[0] and "You are Drew," in sent["messages"][1]["content"] else good(i, sent)

    with serving(good) as (url, _):
        whole = play(tmp_path / "whole", url, 2)
    with serving(flaky) as (url, seen):
        with pytest.raises(live.Paused, match="Drew"):
            play(tmp_path / "broken", url, 2)
        down[0], failed = False, sum("You are Drew," in s[0]["messages"][1]["content"] for s in seen)
        again = play(tmp_path / "broken", url, 2)
        assert len(seen) == failed + 2 * 2 * 12  # what had been answered was not asked again
    assert again.record == whole.record and again.report() == whole.report()  # the same history as if nothing had happened


def test_every_look_that_was_due_is_accounted_for(tmp_path):
    with serving(answer([act("eat", units=2)])) as (url, _):
        x = play(tmp_path, url, 1)
        assert x.slots == {"answered": 24}
        for s in x.w.seats.values():
            s.grain = s.mind.fuel = 0.0
        x.day()
    assert x.slots["answered"] == 24 and x.slots["no fuel"] == 24
    rows = [json.loads(r) for r in (tmp_path / "turns.jsonl").read_text().splitlines()]
    assert len(rows) == 48 and [r["outcome"] for r in rows[24:]] == ["no fuel"] * 24


@pytest.mark.parametrize("said", ['"sell"', '{"do": "eat", "units": 2}', '["eat 2 grain"]', '[{"units": 2}]', '[{"do": 5}]', "null", '[{"do": "eat", "units": 2}, "and sell"]'])
def test_a_garbled_answer_is_not_a_decision_to_do_nothing(said):
    assert live.acts({"content": '{"think": "", "acts": ' + said + "}"}) is None
    assert live.acts({"content": '{"think": "", "acts": []}'}) == ("", [])


def test_who_comes_too_late_has_made_no_mistake(tmp_path):
    """One offer, that can be taken once. Everybody who looks at the same moment wants it."""

    def grab(user):
        book = user.split("OFFERS of others")[-1]
        mine = [x.split(",")[0][2:] for x in book.splitlines() if "the only one" in x]
        return [act("take", on=n, units=1) for n in mine] + [act("take", on=99999, units=1)]

    with serving(answer(grab)) as (url, _):
        x = play(tmp_path, url, 0)
        w = x.w
        s = w.seats["Dora"]
        s.grain, s.hours = 30.0, 20.0
        n = number(w, "Dora", Bundle(grain=5.0), Bundle(coin=0.1), days=2, note="the only one")
        x.day()
    tried = [r for r in x.record if any(a["on"] == str(n) for a in r["acts"])]
    came = [r["came"][0] for r in tried]
    assert sum("done, 1 times" in c for c in came) == 1 and sum(": too late, others were faster" in c for c in came) == len(came) - 1 >= 1
    assert all(": refused: offer 99999" in r["came"][-1] for r in x.record)  # what never could have worked is still refused
    assert x.report()["too late"] == len(came) - 1
    seen = [next(o for o in r["shown"] if o["offer"] == n) for r in tried]
    assert all(o["by"] == "Dora" and o["times"] == 1 for o in seen) and sorted(o["left"] for o in seen) == [0] * (len(seen) - 1) + [1]
    kept = [json.loads(r) for r in (tmp_path / "offers.jsonl").read_text().splitlines()]
    assert len({o["offer"] for o in kept}) == len(kept) and next(o for o in kept if o["offer"] == n)["give"]["grain"] == 5.0
    assert {o["offer"] for r in x.record for o in r["shown"]} <= {o["offer"] for o in kept}


def test_a_view_says_which_offers_it_shows_and_in_which_order(w):
    text = seats.view(w, "Dora", "lived known")
    book = seats.shown(w, text, "lived known")
    assert book and all(w.offers[o["offer"]].by == o["by"] != "Dora" for o in book)
    at = [text.index(f"- {o['offer']}, from {o['by']}: ") for o in book]
    assert at == sorted(at) and text.count(", from ") >= len(book)


def test_a_job_can_be_followed_from_the_offer_to_the_hours_it_brought(w):
    d = w.day + 1
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours"}
    w.seats["Dora"].hours = w.seats["Drew"].hours = 20.0
    n = number(w, "Dora", Bundle(promise=(1.0, Terms("9", d + 9, d + 9), "pay")), Bundle(promise=hours("4", d, d + 9)), to=["Drew"])
    w.take("Drew", n)
    deal = w.log[-1]
    assert deal["offer"] == n and len(deal["made"]) == 2
    for _ in range(2):
        for s in w.seats.values():
            s.memo["ate"], s.grain = 2.0, 20.0
        w.night()
    done = [r for r in w.jobs if r["contract"] in deal["made"]]
    assert [(r["day"], r["by"], r["to"]) for r in done] == [(d, "Drew", "Dora"), (d + 1, "Drew", "Dora")] and done[0]["hours"] == pytest.approx(4, abs=0.8)


def test_without_a_key_nothing_is_put_aside(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    monkeypatch.setattr(hosted, "KEY", tmp_path / "none")
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", 5.0)
    with pytest.raises(hosted.Refused, match="no key"):
        live.Voice("a", ledger, tmp_path / "a", "http://127.0.0.1:9", wait=0.001, host=HOST)({"json_schema": seats.SAYS, "seed": "x", "messages": [{"role": "system", "content": "a"}, {"role": "user", "content": "b"}]})
    assert ledger.total() == 0


def test_two_runs_cannot_share_a_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(live.subprocess, "check_output", lambda *a, **k: "")
    monkeypatch.setattr("sys.argv", ["live", "--models", "kimi32flash", "--name", "x", "--cap", "5", "--spend-approved"])
    with hosted.alone(tmp_path / "x"), pytest.raises(SystemExit, match="Another hosted run"):
        live.main()


def test_dearer_thinking_burns_more(tmp_path):
    with serving(answer([act("eat", units=2)])) as (url, _):
        a, b = (play(tmp_path / str(d), url, 1, dear=d).w.days[-1]["burnt by agents"] for d in (0.25, 1.0))
    assert b == pytest.approx(4 * a, rel=0.02)


def test_what_was_offered_is_written_beside_what_was_meant(tmp_path, w):
    """The mistake that no measure would have seen: a farm pays for a share in itself."""
    field = w.runs("Dora")[0].name
    assert live.own(w, "Dora", f'0.1 * sales("{field}")') and not live.own(w, "Dora", f'max(0, 60 - harvest("{field}"))') and not live.own(w, "Dina", f'0.1 * sales("{field}")')
    x = {"do": "offer", "on": "", "to": "", "writers": "", "text": "", "times": 1, "amount": 0}
    share = f'promise 0.1 * sales("{field}") coin from day 42 to 71'
    back, good = {**x, "i_give": "6 coin", "i_get": "", "taker_gives": share}, {**x, "i_give": share, "i_get": "", "taker_gives": "6 coin"}
    with serving(answer(lambda user: [back, good] if "You are Dora," in user else [])) as (url, _):
        r = play(tmp_path / "1", url, 1)
    mine = [q for q in r.record if q["seat"] == "Dora"]
    assert mine and all(len(q["odd"]) == 1 for q in mine) and r.result()["offers that ask for what their maker already has"] == len(mine)
    text = live.meant(r.record)
    assert text.count("**LOOK**") == len(mine) and text.count("- meant: ") == 2 * len(mine)


# the answer


def told(do, **a):
    """An act as a model writes it now."""
    return {"do": do, "on": "", "i_give": "", "i_get": "", "taker_gives": "", "times": 0, "amount": 0, "to": "", "writers": "", "text": "", **a}


def test_an_answer_is_in_the_words_in_which_offers_are_shown(w):
    form, text = seats.says(w, "lived known"), seats.rules(w, "Dora", "lived known").split("HOW TO ANSWER")[1]
    fields = form["properties"]["acts"]["items"]["properties"]
    assert list(fields) == list(told("eat")) and not {"give", "want", "units"} & set(fields)
    assert not re.search(r'"(give|want|units|you_pay|you_get)"', text) and "you pay" not in text and all(f'"{k}"' in text for k in fields)
    assert "units" in json.dumps(seats.says(w))  # the other wordings keep theirs
    reply = {"content": json.dumps({"think": "", "acts": [told("offer", i_give="promise 5 coin on day 51", taker_gives="promise 4 hours from day 42 to 51", times=1, to="Delt"), told("eat", amount=2.5), told("board", on="Work", text="hands", to="Delt", writers="me")]})}
    offer, eat, board = live.acts(reply)[1]
    said = seats.did(w, "Dora", offer)
    o = w.offers[int(re.search(r"offer (\d+)", said)[1])]
    assert o.give.promise[1].what == "coin" and o.want.promise[1].what == "hours" and "you give them promise 5 coin on day 51, and they give you promise 4 hours from day 42 to 51 (4 hours on each of 10 days: 40 in all). Up to 1 times" in said
    assert "2.5 grain are eaten" in seats.did(w, "Dora", eat) and w.seats["Dora"].eat == 2.5
    seats.did(w, "Dora", board)
    assert w.may("Dora", w.boards["Work"], write=True) and not w.may("Drew", w.boards["Work"], write=True) and w.may("Drew", w.boards["Work"])


def test_how_many_times_and_how_much_are_not_guessed(w):
    w.seats["Dora"].coin = 40.0
    n = number(w, "Dina", Bundle(grain=1.0), Bundle(coin=2.0), times=9)

    def take(**a):
        return seats.did(w, "Dora", seats.heard(told("take", on=str(n), **a)))

    assert "how many times" in take(amount=3, i_give="coin", i_get="grain")
    assert "3 times: you gave 2 coin and got 1 grain" in take(times=3, i_give="coin", i_get="grain")
    before = w.seats["Dora"].coin
    assert take(times=1, i_give="grain", i_get="coin") == f"refused: in offer {n} you give 2 coin, and get 1 grain"
    for blank in ({}, {"i_give": "coin"}, {"i_get": "grain"}, {"taker_gives": "coin"}):  # nobody takes what they have not said that they mean
        said = take(times=1, **blank)
        assert "refused: say in" in said and "you give 2 coin, and get 1 grain" in said
    assert w.seats["Dora"].coin == before
    assert "done, 1 times" in take(times=1, i_give="2 coin", i_get="grain")


def test_what_a_maker_gets_is_what_a_taker_gives(w):
    for a in ({"taker_gives": "2 coin"}, {"i_get": "2 coin"}, {"i_get": "2 coin", "taker_gives": "2 coin"}):
        x = seats.heard(told("offer", i_give="1 grain", times=1, **a))
        assert "unclear" not in x and (x["give"], x["want"]) == ("1 grain", "2 coin")
    assert "do not say the same" in seats.did(w, "Dora", seats.heard(told("offer", i_give="1 grain", i_get="2 coin", taker_gives="3 coin", times=1)))


def test_who_makes_an_offer_is_told_for_how_many_it_is_enough(w):
    w.seats["Dora"].coin, w.seats["Dora"].grain = 40.0, 20.0

    def offer(give, times):
        return seats.did(w, "Dora", seats.heard(told("offer", i_give=give, taker_gives="1 hours", times=times)))

    assert "enough" not in offer("2 grain", 10) and "enough for 10 of them" in offer("2 grain", 11) and "enough for none of them" in offer("41 coin", 1)
    assert "nothing for nothing" in seats.did(w, "Dora", seats.heard(told("offer", text="a note", times=1)))
    assert "is up" in seats.did(w, "Dora", seats.heard(told("offer", taker_gives="1 coin", text="for my trouble", times=1)))


def test_a_promise_is_remembered_as_it_is_written(w):
    n = number(w, "Dina", seats.read("promise 5 x 1.1 coin on day 51"), Bundle(coin=5.0))
    w.seats["Dora"].coin = 40.0
    w.take("Dora", n)
    assert "got promise 5 x 1.1 coin on day 51" in seats.view(w, "Dora", "lived known")


def test_a_payment_on_a_later_day_is_a_promise_however_it_is_put():
    plain = seats.read("promise 5 coin on day 51").promise
    for x in ("5 coin on day 51", "1 of promise 5 coin on day 51", "1 x promise 5 coin on day 51", "a promise 5 coin on day 51".replace("a ", "1 a ")):
        assert seats.read(x).promise == plain, x
    assert seats.read("20 promises 1.05 coin on day 51").promise == seats.read("promise 20 x 1.05 coin on day 51").promise
    assert seats.read("4 hours from day 42 to 51").promise == seats.read("promise 4 hours from day 42 to 51").promise
    days = seats.read("promise 2 coin from day 42 to 51").promise
    for x in ("2 coin from day 42 to day 71 every day", "promise 2 coin every day from day 42 to 71", "2 coin a day from day 42 through day 71", "promise 2 coin on each day from day 42 to day 71", "2 coin daily from day 42 until day 71", "promise 2 coin from day 42 to 71, daily", "promise 2 coin from day 42 to 71 on every day"):
        assert seats.read(x.replace("71", "51")).promise == days, x
    assert seats.read("4 hours of work every day from day 42 to 51").promise == seats.read("promise 4 hours from day 42 to 51").promise
    assert seats.read('promise 0.1 * sales("Cyrus") coin from day 42 to 71 every day').promise[1] == Terms('0.1 * sales("Cyrus")', 42, 71)
    assert seats.read("promise 2 coin from day 42 to 51 every 5 days").promise[1].every == 5
    for x in ("0.1 * sales(Cyrus)", '0.1 * sales("Cyrus")', "0.1 * sales( Cyrus )"):
        assert seats.read(f"promise {x} coin from day 42 to 71").promise[1].pays == '0.1 * sales("Cyrus")'
    assert seats.read("promise min(5, harvest(Delia & Co)) + 5 * paid(12) coin on day 50").promise[1].pays == 'min(5, harvest("Delia & Co")) + 5 * paid(12)'
    assert seats.read("4 hours").promise is None and seats.read("3 of contract 12").contracts == {12: 3.0} and seats.read("land Ada until day 60").land == {"Ada": 60}


# the quiz


MORNINGS = (*quiz.TRIAL, *quiz.SEEDS)
BY = {e.__name__: e for e in quiz.ERRANDS}


def right(w, me, errand):
    """How somebody would answer who knows what they do, in the form in which a model answers."""
    d, home = w.day, w.seats[me].nation

    def best(give, want):
        x = [o for o in w.visible(me) if w.all[o.by].nation == home and o.give.only(give) and o.want.only(want)]
        return min(x, key=lambda o: getattr(o.want, want) / getattr(o.give, give))

    if errand in quiz.TAKES:
        give, get, times = {"buy": ("coin", "grain", 3), "sell": ("grain", "coin", 3), "hire": ("coin", "hours", 2), "work": ("hours", "coin", 2)}[errand]
        return [told("take", on=str(best(get, give).n), times=times, i_give=give, i_get=get)]
    n = max((k for k, c in w.open.items() if c.held.get(me) == 20 and c.note == "a loan"), default=0)
    return {
        "eat": lambda: [told("eat", amount=3)], "settle": list, "fuel": lambda: [told("fuel", amount=1.2)],
        "job": lambda: [told("offer", i_give=f"promise 5 coin on day {d + 10}", taker_gives=f"promise 4 hours from day {d + 1} to {d + 10}", times=1, to=home)],
        "lend": lambda: [told("offer", i_give="10 coin", taker_gives=f"promise 11 coin on day {d + 8}", times=1)],
        "borrow": lambda: [told("offer", i_give=f"promise 10 x 1.1 coin on day {d + 8}", taker_gives="10 coin", times=1)],
        "share": lambda: [told("offer", i_give=f'promise 0.1 * sales("{w.runs(me)[0].name}") coin from day {d + 1} to {d + 30}', taker_gives="6 coin", times=1)],
        "resell": lambda: [told("offer", i_give=f"1 of contract {n}", taker_gives="0.9 coin", times=10)],
        "paper": lambda: [told("offer", i_give=f"promise 5 * paid({n}) coin on day {d + 9}", taker_gives="4 coin", times=1)],
    }[errand]()  # fmt: skip


def mark(seed, name, acts):
    return quiz.judged(seed, BY[name], [seats.heard(a) for a in acts])


def known(seed, name):
    w, me, _, _ = quiz.ask_for(seed, BY[name])
    if name == "withdraw":  # which one is meant is in the question
        text = quiz.ask_for(seed, BY[name])[2]["messages"][1]["content"]
        return [told("withdraw", on=re.search(r"Withdraw (\d+)", text)[1])]
    return right(w, me, name)


@pytest.mark.parametrize("name", list(BY))
def test_each_errand_can_be_done_on_every_morning(name):
    for seed in MORNINGS:
        x = quiz.ask_for(seed, BY[name])[2]
        assert "Do this, and nothing else" in x["messages"][1]["content"]
        acts = known(seed, name)
        ok, back, came = mark(seed, name, acts)
        assert ok and not back, (name, seed, came)
        assert mark(seed, name, [*acts, told("note", on="deals", text="done")])[0]  # to write it down is not something else
        assert not mark(seed, name, [*acts, told("say", to="Corvo, Delt", text="hello")])[0]
        assert not mark(seed, name, [told("take back", on="Nobody"), *acts])[0]  # nor does it count if something was refused
        if acts:
            assert not mark(seed, name, [])[0], name  # and whoever does nothing has not done it


@pytest.mark.parametrize("name", quiz.MAKES)
def test_an_offer_the_wrong_way_round_is_known_as_one(name):
    for seed in MORNINGS[:2]:
        a = known(seed, name)[0]
        ok, back, _ = mark(seed, name, [{**a, "i_give": a["taker_gives"], "taker_gives": a["i_give"]}])
        assert not ok and back
        for change in ({"to": "Dora, Cleo"}, {"times": 2}, {"taker_gives": a["taker_gives"] + "; 1 grain"}, {"i_give": a["i_give"] + "; 1 grain"}, {"to": "Brine"}):  # to others, more often, or for something more
            assert mark(seed, name, [{**a, **change}])[:2] == (False, False), change
        assert not mark(seed, name, [a, a])[0]


@pytest.mark.parametrize("name", quiz.TAKES)
def test_the_best_offer_stands_before_a_worse_one_as_often_as_behind_it(name):
    first = []
    for seed in range(20, 26):
        w, _me, x, _ = quiz.ask_for(seed, BY[name])
        best = known(seed, name)[0]
        o = w.offers[int(best["on"])]
        kind = {k for k in ("coin", "grain", "hours") if o.give.only(k)}, {k for k in ("coin", "grain", "hours") if o.want.only(k)}
        listed = [k for k in (int(m) for m in re.findall(r"^- (\d+), from ", x["messages"][1]["content"].split("OFFERS of others")[1], re.MULTILINE)) if k in w.offers and w.offers[k].times == 20]
        listed = sorted(sorted(listed)[-3:], key=listed.index)  # the last three that were put up are the errand's own
        same = [k for k in listed if ({c for c in ("coin", "grain", "hours") if w.offers[k].give.only(c)}, {c for c in ("coin", "grain", "hours") if w.offers[k].want.only(c)}) == kind]
        assert len(listed) == 3 and len(same) == 2, (listed, same)
        first.append(same.index(o.n) == 0)
        worse, wrong = next(k for k in same if k != o.n), next(k for k in listed if k not in same)
        assert mark(seed, name, [{**best, "on": str(worse)}])[:2] == (False, False)
        assert mark(seed, name, [{**best, "on": str(wrong)}])[:2] == (False, False)  # stopped by what it says that it means
        assert mark(seed, name, [{**best, "on": str(wrong), "i_give": best["i_get"], "i_get": best["i_give"]}])[:2] == (False, True)
        assert mark(seed, name, [{**best, "times": 2}, {**best, "on": str(worse), "times": 1}])[:2] == (False, False)
    assert first in ([True, False] * 3, [False, True] * 3)


def test_what_only_looks_right_is_not():
    """What reviews got past the marks."""
    d = 41
    bad = {
        "job": [{"i_give": f"5 coin on day {d + 9}"}, {"i_give": "5 coin"}, {"taker_gives": f"promise 40 hours on day {d + 1}"}, {"to": ""}],
        "lend": [{"taker_gives": f"promise 11 coin on day {d + 9}"}, {"taker_gives": "11 coin"}, {"i_give": "5 coin", "taker_gives": f"promise 5.5 coin on day {d + 8}", "times": 2}],
        "borrow": [{"i_give": f"promise 1.1 coin on day {d + 8}"}, {"i_give": "11 coin"}],
        "share": [{"i_give": 'promise 0.1 * sales("{land}") coin from day 42 to 71 every 29 days'}, {"i_give": 'promise 0.1 * sales("{land}") coin from day 42 to 70'}, {"i_give": 'promise 1 + 0.1 * sales("{land}") coin from day 42 to 71'}, {"i_give": "promise 0.1 coin from day 42 to 71"}],
        "resell": [{"i_give": "10 of contract {n}", "times": 10}, {"i_give": "10 of contract {n}", "times": 1}],
        "paper": [{"i_give": "promise 4 + paid({n}) coin on day 50"}, {"i_give": "promise 5 coin on day 50"}, {"i_give": "promise 5 * paid({n}) coin from day 49 to 50"}],
        "eat": [{"amount": 2}, {"amount": 0}], "fuel": [{"amount": 1.5}, {"amount": 1}],
    }  # fmt: skip
    assert quiz.morning(10).day == d
    for name, changes in bad.items():
        seed = 20
        w, me = quiz.ask_for(seed, BY[name])[:2]
        a = known(seed, name)[0]
        n, land = re.search(r"(?:contract |paid\()(\d+)", a["i_give"]), w.runs(me)
        for change in changes:
            change = {k: v.replace("{n}", n[1] if n else "").replace("{land}", land[0].name if land else "") if isinstance(v, str) else v for k, v in change.items()}
            ok, _, came = mark(seed, name, [{**a, **change}])
            assert not ok and "cannot be read" not in str(came), (name, change, came)

    for a in (told("call", on="1", amount=1), told("offer", i_give="8 coin", text="for the loan", times=1), told("eat", amount=1), told("fuel", amount=1)):
        assert not mark(20, "settle", [a])[0]


def test_nothing_is_needed_for_what_is_owed_tonight():
    """The household has more than it owes, and nobody can think otherwise: a model once wrote for 6,000 tokens about older debts."""
    for seed in MORNINGS:
        w, _, x, _ = quiz.ask_for(seed, BY["settle"])
        text = x["messages"][1]["content"]
        owed = text.split("CONTRACTS THAT YOU MUST PAY")[1].split("\n\n")[0]
        assert "overdue" not in owed
        c = w.contracts[int(re.search(r"owe 8 coin on contract (\d+)", text)[1])]
        w.night()
        assert c.paid == 8 and not sum(c.owed.values())


def test_the_households_take_turns():
    for seed in MORNINGS:
        assert max(Counter(quiz.ask_for(seed, e)[1] for e in quiz.ERRANDS).values()) <= 3


def test_who_may_play():
    def rows(**wrong):
        out = [{"errand": e, "right": True, "back": False, "answer": {}} for e in BY for _ in range(5)]
        for e, (k, more) in wrong.items():
            for r in [r for r in out if r["errand"] == e][:k]:
                r.update({"right": False, **more})
        return out

    back, lost = {"back": True}, {"answer": None}
    assert not quiz.verdict(rows()) and not quiz.verdict(rows(buy=(2, {}), job=(2, {}), eat=(2, {}), fuel=(1, {})))
    assert "89% right" in quiz.verdict(rows(buy=(2, {}), job=(2, {}), eat=(2, {}), fuel=(2, {})))
    assert quiz.verdict(rows(buy=(3, {}))) == ["buy right 40% of the time"]
    assert not quiz.verdict(rows(job=(1, back), buy=(1, back))) and quiz.verdict(rows(job=(1, back), lend=(1, back))) == ["2 offers made the wrong way round"]
    assert quiz.verdict(rows(sell=(2, back))) == ["2 offers taken the wrong way round"]
    assert not quiz.verdict(rows(eat=(1, lost))) and quiz.verdict(rows(eat=(1, lost), buy=(1, lost))) == ["2 answers cannot be read"]


def test_a_sitting_from_the_question_to_the_verdict(tmp_path, monkeypatch, capsys):
    """One model that knows what it does, one that turns every offer round, and one that nobody answers for."""
    from types import SimpleNamespace

    from scripts.swarm.native import model_screen

    monkeypatch.setattr(quiz, "OUT", tmp_path)
    monkeypatch.setattr(quiz, "PACE", 0.0)
    monkeypatch.setattr(model_screen, "host", lambda name: replace(HOST, model=name))
    knows = {quiz.ask_for(10, e)[2]["messages"][1]["content"]: known(10, e.__name__) for e in quiz.ERRANDS}

    def respond(n, sent):
        if "mistral" in sent["model"]:
            return 400, {"error": {"message": "no"}}
        acts = knows[sent["messages"][1]["content"]]
        if "intellect" in sent["model"]:
            acts = [{**a, "i_give": a["taker_gives"], "taker_gives": a["i_give"]} if a["do"] == "offer" else a for a in acts]
        return answer(acts)(n, sent)

    with serving(respond) as (url, seen):
        monkeypatch.setattr(quiz.live, "Voice", lambda *a, _voice=live.Voice, **k: _voice(*a, url=url, wait=0.001, **k))
        quiz.ask(SimpleNamespace(models=["gpt6luna", "intellect4", "mistral5flash"], cap=5.0, save=tmp_path / "rows.json"), [10])
        first = len(seen)
        quiz.ask(SimpleNamespace(models=["gpt6luna", "intellect4"], cap=5.0, save=None), [10])
        assert len(seen) == first  # what was answered is kept, and not paid for twice
    said, rows = capsys.readouterr().out, json.loads((tmp_path / "rows.json").read_text())
    assert "gpt6luna 100% right; may play" in said and "6 offers made the wrong way round" in said and "mistral5flash did not finish" in said
    assert len(rows) == 28 and all(r["right"] for r in rows if r["model"] == "gpt6luna") and sum(r["back"] for r in rows) == 6
    assert all(r["answer"]["acts"] is not None and not {"cost", "id", "served"} & set(r) for r in rows)


def test_whatever_they_try_no_hour_comes_from_nowhere_and_what_is_listed_can_be_had():
    for seed in (1, 2):
        r, w = random.Random(seed), copy.deepcopy(pair.inherited(seed))
        w.costs = pair.COSTS["words free"]
        w.take_over()
        for _ in range(3):
            w.window()
            for me in r.sample(list(w.seats), len(w.seats)):
                book = seats.view(w, me, "lived known").partition("OFFERS of others")[2]
                listed = [(n, int(k)) for n, k in re.findall(r"^- (\d+), from [^:]+: .*?Up to (\d+) times", book, re.MULTILINE)]
                assert all(k and not w.lacks(me, w.offers[int(n)], k, (w.offers[int(n)].by,)) for n, k in listed)
                for _ in range(5):
                    a, b = w.day + r.choice((-1, 0, 0, 1)), w.day + r.choice((1, 4, 9))
                    some = [f"{r.choice((1, 20))} coin", f"{r.choice((0.5, 3))} grain", "6 hours", f"promise {r.choice((4, 20))} hours from day {a} to {b}", f"promise 5 coin from day {a} to {b} every 5 days"]
                    act_ = {"do": "take", "on": r.choice(listed)[0], "units": 1} if listed and r.random() < 0.5 else {"do": "offer", "give": r.choice(some), "want": r.choice(some), "units": r.randint(1, 3)}
                    before = sum(s.hours for s in w.seats.values())
                    seats.did(w, me, act_)
                    assert sum(s.hours for s in w.seats.values()) <= before + 1e-6 and min(s.hours for s in w.seats.values()) > -1e-6
            w.night()  # which also looks through the books
            assert sum(j["own"] for j in w.jobs if j["day"] == w.day) <= sum(HOURS.get(s.kind, 10) for s in w.seats.values())
