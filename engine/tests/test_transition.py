"""The inherited economy: contracts as formulas, what a deal costs, and what reaches people."""

from dataclasses import replace

import pytest

from scripts.swarm.transition.check import average, branch, inherited, measures, verdict
from scripts.swarm.transition.nations import firms, play
from scripts.swarm.transition.players import DIRECT, NONE, PEOPLE, SPIRAL, TOWER, day, seat
from scripts.swarm.transition.world import (
    AGENTS,
    BANK,
    CHEAP,
    EIGHT,
    HEARD,
    LAYERS,
    LOT,
    PAPERS,
    ROAD,
    SLOPE,
    STILL,
    TODAY,
    VOICE,
    WAIT,
    Bundle,
    Refused,
    Terms,
    World,
    parse,
)


def fresh(costs=CHEAP):
    w = World(1, costs)
    w.offers.clear()
    return w


@pytest.mark.parametrize("bad", ["__import__('os')", "harvest('Nobody')", "paid(x)", "(1).real", "[1]", "day.real", "harvest", "lambda: 1", "9 ** 9", "1e9", "'a'", "min()", "paid(1.5)", "open('x')"])
def test_a_formula_can_speak_only_of_the_world(bad):
    with pytest.raises(Refused):
        parse(bad)


def test_a_loan_pays_what_it_says_and_the_rest_is_owed():
    w = fresh()
    n = w.write("Hale", 10, Terms("2", 1, 1))
    w.move(w.contracts[n], "Hale", "Iris", 10)
    w.seats["Hale"].coin, w.seats["Iris"].coin = 15.0, 35.0  # it owes 20
    w.issued["Here"] = sum(s.coin for s in w.seats.values())
    before = w.seats["Iris"].coin
    w.night()
    assert w.seats["Iris"].coin == pytest.approx(before + 15)
    assert w.contracts[n].owed["Iris"] == pytest.approx(5)
    w.seats["Hale"].coin += 8
    w.issued["Here"] += 8
    w.night()
    assert w.contracts[n].owed["Iris"] == pytest.approx(0) and w.seats["Hale"].coin == pytest.approx(3)


def test_a_contract_on_a_contract_passes_on_what_comes_in_also_when_it_is_late():
    w = fresh()
    a = w.write("Hale", 10, Terms("1", 1, 1))
    w.move(w.contracts[a], "Hale", "Iris", 10)
    b = w.write("Iris", 1, Terms(f"10 * paid({a})", 1, 9))
    w.move(w.contracts[b], "Iris", "Jory", 1)
    w.seats["Hale"].coin = 4.0
    w.issued["Here"] = sum(s.coin for s in w.seats.values())
    start = w.seats["Jory"].coin
    w.night()
    assert w.seats["Jory"].coin == pytest.approx(start + 4)
    w.seats["Hale"].coin += 6
    w.issued["Here"] += 6
    w.night()
    w.night()
    assert w.seats["Jory"].coin == pytest.approx(start + 10)
    assert w.contracts[b].level == 2
    with pytest.raises(Refused):
        w.write("Iris", 1, Terms("paid(999)", 1, 9))


def test_a_deal_moves_both_sides_or_nothing():
    w = fresh()
    n = w.post("Oak", Bundle(grain=5), Bundle(coin=10), times=3)
    grain, coin = w.seats["Hale"].grain, w.seats["Hale"].coin
    w.take("Hale", n, 2)
    assert (w.seats["Hale"].grain, w.seats["Hale"].coin) == (grain + 10, coin - 20)
    w.seats["Iris"].coin = 3.0
    with pytest.raises(Refused):
        w.take("Iris", n)
    assert w.seats["Iris"].coin == 3.0 and w.offers[n].times == 1
    with pytest.raises(Refused):
        w.take("Oak", n)


def test_whoever_pays_looks_into_the_other_and_that_is_quicker_with_somebody_known_to_many():
    w = fresh(TODAY)
    dealer = w.offers[w.post("Oak", Bundle(grain=1), Bundle(coin=2))]
    farm = w.offers[w.post("Ash", Bundle(grain=1), Bundle(coin=2))]
    assert w.price_of("Hale", dealer) == (TODAY.sign, TODAY.sign)  # an old acquaintance
    assert w.price_of("Hale", farm)[0] == pytest.approx(TODAY.sign + TODAY.meet / 3)  # only the two dealers buy there
    assert w.price_of("Hale", farm)[1] == TODAY.sign  # who is paid need not look
    w.day += 20
    w.met = {(frozenset(("Ash", x)), "grain"): w.day for x in ("Iris", "Jory", "Kell", "Lark")}
    assert w.price_of("Hale", farm)[0] == pytest.approx(TODAY.sign + TODAY.meet / 5)


def test_a_new_kind_of_contract_takes_long_until_it_is_in_common_use():
    w = fresh(TODAY)
    left = w.seats["Hale"].hours
    w.write("Hale", 1, Terms('0.5 * harvest("Ash") + min(price, 3)', 1, 5))
    assert w.seats["Hale"].hours == pytest.approx(left - TODAY.draft)
    w.write("Hale", 1, Terms("1.3", 4, 4))
    assert w.seats["Hale"].hours == pytest.approx(left - TODAY.draft - TODAY.sign)
    assert Terms("1.3", 4, 4).kind() == Terms("7", 9, 9).kind() != Terms("7", 1, 9).kind()
    assert Terms("0.1 * paid(1) + 0.2 * paid(2)", 4, 4).kind() == Terms("3 * paid(9) + 0.2 * paid(2) + 5 * paid(4)", 8, 8).kind()


def test_layers_count_what_lies_between_a_holder_and_a_real_thing():
    w = fresh()
    live = w.live()
    depth = w.layers(live)
    loan = next(c for c in live if c.by == "Birch" and BANK in c.held)
    note = next(c for c in live if c.by == BANK)
    assert depth[loan.n] == pytest.approx(1.0)
    assert 1.1 < depth[note.n] < 2.0  # the bank holds loans, but coin too


def test_welfare_counts_what_people_eat_and_a_missed_meal_more_than_an_extra_one():
    w = fresh()
    need = w.seats["Ash"].need

    def eats(rows):
        w.days = [{"day": i + 1, "ate": {n: need * x[k % len(x)] for k, n in enumerate(w.seats)}} for i, x in enumerate(rows)]
        return w.welfare()

    even = eats([[1.0], [1.0]])
    assert even["welfare"] == pytest.approx(1) and even["steady"] == pytest.approx(1)
    swing, unequal = eats([[1.5], [0.5]]), eats([[1.5, 0.5], [1.5, 0.5]])
    assert swing["food"] == unequal["food"] == pytest.approx(1)
    assert swing["welfare"] < 0.9 and swing["shared evenly"] == pytest.approx(1)
    assert unequal["welfare"] < 0.9 and unequal["steady"] == pytest.approx(1)
    for x in (swing, unequal):
        assert x["food"] * x["shared evenly"] * x["steady"] == pytest.approx(x["welfare"])


def test_one_past_and_many_futures():
    """The same inherited day, and this world can end as Coase or as lift would have it. The books balance every night."""
    past = inherited(1)
    again = inherited(1)
    assert past.days[-1] == again.days[-1]
    end = {}
    for name, style, costs in (("today", PEOPLE, "today"), ("none", NONE, "cheap"), ("direct", DIRECT, "cheap"), ("tower", TOWER, "cheap"), ("spiral", SPIRAL, "cheap")):
        w = branch(past, costs)
        start, since = {n: w.net(n) for n in w.seats}, w.day
        players = seat(w, style)
        for _ in range(60):
            day(w, players)
        end[name] = measures(w, since, start)
    assert len(past.days) == 40  # a branch leaves the past alone
    assert verdict(end["direct"], end["today"]) == "coasean"
    assert verdict(end["tower"], end["today"]) == "lift"
    assert verdict(end["none"], end["today"]) == "withered"
    assert end["spiral"]["welfare"] < end["direct"]["welfare"]


def test_the_reading_rules():
    base = {"claims": 1.0, "layers": 1.0, "harvest": 30.0, "take": 0.06}
    assert verdict(base, base) == "neither"
    assert verdict({**base, "take": 0.03}, base) == "coasean"
    assert verdict({**base, "take": 0.0, "claims": 1.5}, base) == "lift"
    assert verdict({**base, "claims": 1.4, "harvest": 36.0}, base) == "neither"  # there was more to claim, and claims are for each grain
    assert verdict({**base, "claims": 1.6, "harvest": 18.0}, base) == "neither"  # as many claims as before on a harvest that failed
    assert verdict({**base, "take": 0.0, "claims": 0.4}, base) == "withered"
    assert average([{"take": 0.1, "style": "x"}, {"take": 0.3, "style": "x"}]) == {"take": pytest.approx(0.2)}


# eight nations


def eight(costs=AGENTS):
    w = World(1, costs, EIGHT)
    w.offers.clear()
    return w


def test_each_nation_has_its_own_coin_and_a_contract_pays_in_one():
    w = eight()
    assert len(w.place) == 8 and len(w.seats) == 48 and len(w.offices) == 8
    n = w.write("Ada", 10, Terms("1", 1, 1, coin="Brine"))
    w.move(w.contracts[n], "Ada", "Bella", 10)
    had = w.seats["Bella"].purse["Brine"], w.seats["Bella"].purse["Arden"]
    w.night()  # Ada has no coin of Brine, so the court takes coin of Arden at what it goes for
    assert w.seats["Bella"].purse["Arden"] == pytest.approx(had[1] + 10)
    assert w.contracts[n].owed["Bella"] == pytest.approx(0)
    with pytest.raises(Refused):
        w.write("Ada", 1, Terms("1", 2, 2, coin="Atlantis"))


def test_money_is_changed_by_a_deal_and_that_sets_the_rate():
    w = eight()
    assert w.change("Arden", "Brine") == pytest.approx(1)
    n = w.post("Amos", Bundle(coin=1, of="Brine"), Bundle(coin=1.5), times=10)
    w.take("Alma", n, 4)
    assert w.seats["Alma"].purse["Brine"] == 4
    assert w.change("Brine", "Arden") == pytest.approx(1.5) and w.change("Arden", "Brine") == pytest.approx(1 / 1.5)
    assert w.offers == {} or all(o.kind == "coin" for o in w.offers.values())


def test_the_road_takes_its_part_and_strangers_abroad_take_longer():
    w = eight()
    assert w.far("Ada", "Bea") == 1 and w.far("Ada", "Hana") == 1 and w.far("Ada", "Edna") == 4
    w.seats["Edna"].grain = 20.0
    n = w.post("Edna", Bundle(grain=10), Bundle(coin=1, of="Arden"))
    had = w.seats["Alma"].grain
    w.take("Alma", n)
    assert w.seats["Alma"].grain == pytest.approx(had + 10 * (1 - 4 * ROAD))


def test_words_get_cheap_and_matter_does_not():
    bottom, top = ("hours", "grain"), ("credit", "paper", "coin")
    for x in top:
        assert AGENTS.at(x) == pytest.approx(0.01 * SLOPE.at(x))
    for x in bottom:
        assert SLOPE.at(x) > AGENTS.at(x) >= LAYERS[x][0] > 0
    assert min(AGENTS.at(x) for x in bottom) / max(AGENTS.at(x) for x in top) > 10 * min(SLOPE.at(x) for x in bottom) / max(SLOPE.at(x) for x in top)


def test_the_employed_come_every_day_without_a_deal_until_they_are_not_paid():
    w = eight(SLOPE)
    w.contracts.clear()
    w.open.clear()
    work = (1.0, Terms("8", 2, 30, what="hours"), "work")
    n = w.post("Ada", Bundle(promise=(1.0, Terms("6", 2, 30), "wages")), Bundle(promise=work))
    w.take("Axel", n)
    w.night()
    assert w.staff == {"Ada": ["Axel"]}
    assert w.seats["Ada"].hours == pytest.approx(10 * (0.7 + 0.3 * min(1, w.seats["Ada"].memo["ate"] / 2)) + w.today["hours of the employed"] - SLOPE.direct * (w.today["hours of the employed"] / LOT) ** 2)
    assert w.dawned["Ada"] == pytest.approx((w.today["hours of the employed"], w.today["hours directing"]))
    assert w.today["hours of the employed"] == pytest.approx(8, rel=0.31)
    assert sum(v for k, v in w.today.items() if k == "hours on deals") <= 1.01  # collecting the wages, nothing else
    w.seats["Ada"].purse.clear()
    w.issued = {k: sum(s.purse[k] for s in w.all.values()) for k in w.place}
    w.night()
    assert w.staff == {}  # wages are late, so nobody comes


def test_a_governor_makes_its_own_coin_and_no_other():
    w = eight()
    w.decree("Arden", 0.05, 100, 0, "Prices should not rise.", "A first try.")
    w.window()
    loan = next(o for o in w.offers.values() if o.to == ("Amos",) and o.give.coin)
    out = -w.offices["Arden"].seat.purse["Arden"]
    w.take("Amos", loan.n, 4)
    assert -w.offices["Arden"].seat.purse["Arden"] == pytest.approx(out + 20)
    owed = next(c for c in w.live() if c.by == "Amos" and c.note == "from the window")
    assert w.worth(owed.n) == pytest.approx(1.05)
    w.audit()
    w.all["the governor of Arden"].purse["Brine"] = -1.0
    w.issued["Brine"] -= 1
    with pytest.raises(RuntimeError):
        w.audit()


def test_who_has_much_is_heard_and_the_small_are_heard_together():
    w = eight()
    w.seats["Axel"].grain += 20
    share = w.shares("Arden")
    assert sum(share.values()) == pytest.approx(1)
    small = sorted((n for n in w.of("Arden") if 0 < share[n] < HEARD), key=share.get)
    n = w.letter(small[0], "Arden", "Lend more.", 0.0)
    assert w.hearing("Arden") == []
    for x in small[1:]:
        w.sign(x, n)
    heard = w.hearing("Arden")
    assert [x["n"] for x, _ in heard] == [n] and heard[0][1] >= HEARD
    w.decree("Arden", 0.0, 100, 0)
    assert w.offices["Arden"].past[-1]["heard"] == [n]


def test_moving_takes_papers_and_a_wait_and_land_stays():
    w = eight()
    with pytest.raises(Refused):
        w.leave("Ada", "Brine")
    w.leave("Axel", "Brine")
    for _ in range(WAIT - 1):
        w.night()
        assert w.today["hours on papers"] == PAPERS
    assert w.seats["Axel"].nation == "Arden"
    w.night()
    assert w.seats["Axel"].nation == "Brine" and w.seats["Axel"].purse["Arden"] > 0  # its old coin comes along
    w.audit()


def test_eight_nations_keep_their_books_and_firms_go_when_matter_is_cheap_too():
    end = {k: play((1, *k, "steady", False)) for k in (("people", "today"), ("kept", "agents"), ("direct", "matter too"))}
    base = end["people", "today"]
    assert base["bottom"] > 3 * base["top"] > 0  # dear towards matter
    assert firms(end["kept", "agents"], base) != "dissolve"
    assert firms(end["direct", "matter too"], base) == "dissolve"


# land, and firms apart from any household


def owed_by(w, land):
    return next(c for c in w.open.values() if f'sales("{land}")' in c.terms.pays)


def test_land_is_sold_with_what_was_promised_out_of_it():
    w = eight()
    share = owed_by(w, "Abel")
    with pytest.raises(Refused):
        w.take("Ada", w.post("Axel", Bundle(land={"Abel": None}), Bundle(coin=1)))  # not Axel's to give
    n = w.post("Abel", Bundle(land={"Abel": None}), Bundle(promise=(1.0, Terms('0.2 * sales("Abel")', 2, 300), "for the land")))
    w.take("Ada", n)
    assert [f.name for f in w.runs("Ada")] == ["Ada", "Abel"] and w.runs("Abel") == []
    assert share.by == "Ada" and share.held == {"Alma": 100}  # the investor still has its share, and now Ada owes it
    w.fields["Abel"].last = w.fields["Ada"].last = 30.0
    w.seats["Ada"].grain += 10
    w.take("Axel", w.post("Ada", Bundle(grain=5), Bundle(coin=10)))
    assert w.from_land == {"Ada": pytest.approx(5), "Abel": pytest.approx(5)}
    w.night()
    w.leave("Abel", "Brine")  # who has no land can go


def test_land_is_let_until_a_day_and_comes_back():
    w = eight()
    w.take("Ada", w.post("Bea", Bundle(land={"Bea": 3}), Bundle(coin=5, of="Arden")))
    f = w.fields["Bea"]
    assert (f.owner, f.run, f.until) == ("Bea", "Ada", 3) and w.reach("Axel", "Ada") == 0 == w.reach("Bram", "Ada")
    with pytest.raises(Refused):
        w.take("Ada", w.post("Bea", Bundle(land={"Bea": 5}), Bundle(coin=1, of="Arden")))  # it is let already
    for _ in range(3):
        assert w.fields["Bea"].run == "Ada"
        w.night()
    assert w.fields["Bea"].run == "Bea"


def test_a_firm_is_a_tool_or_left_alone_for_a_time_or_closed_for_good():
    w = eight()
    w.seats["Ada"].grain = w.seats["Abel"].grain = 20.0
    tool = w.found("Ada", Bundle(coin=10, grain=2, land={"Ada": None}), "Work the land.", promises=[(1.0, Terms("1", 2, 300), "my living")])
    assert tool == "Ada & Co" and w.fields["Ada"].run == tool and w.root(tool) == "Ada" and not w.closed(tool)
    assert owed_by(w, "Ada").by == tool
    w.orders("Ada", tool, "Sell everything.")
    w.recall("Ada", tool)
    assert tool not in w.seats and w.fields["Ada"].owner == "Ada" and owed_by(w, "Ada").by == "Ada"
    w.audit()
    alone = w.found("Ada", Bundle(coin=5, grain=2), back=3)
    assert alone == "Ada & Co 2" and w.closed(alone)
    with pytest.raises(Refused):
        w.recall("Ada", alone)
    w.night()
    w.night()
    assert not w.closed(alone)
    w.orders("Ada", alone, "Now do as I say.")
    gone = w.found("Abel", Bundle(coin=5, grain=9, land={"Abel": None}), "Grow.", master=False)
    for x in (lambda: w.recall("Abel", gone), lambda: w.orders("Abel", gone, "Stop."), lambda: w.found("Abel", Bundle(land={"Abel": None}))):
        with pytest.raises(Refused):
            x()
    w.orders(gone, gone, "Grow faster.")
    w.night()
    assert w.closed(gone) and w.days[-1]["firms closed"] == 1 and gone not in w.days[-1]["ate"]
    assert w.days[-1]["land closed"] == pytest.approx(1.7 / sum(w.land(f) for f in w.fields), abs=1e-3)
    assert w.welfare()["welfare"] > 0  # it has no mouth, so it does not count


def test_an_agent_talks_and_needs_hands_for_the_rest():
    w = eight()
    w.seats["Ada"].grain = 40.0
    firm = w.found("Ada", Bundle(coin=20, grain=30), master=False)
    assert w.seats[firm].hours == 0 and w.seats[firm].voice == VOICE
    n = w.post(firm, Bundle(grain=5), Bundle(coin=5))  # saying it is only words
    with pytest.raises(Refused):
        w.take("Axel", n)  # but nobody is there to hand it over
    w.take(firm, w.post("Axel", Bundle(hours=2), Bundle(coin=0.5), times=3))
    assert 0 < w.seats[firm].hours < 6
    w.take("Axel", n)
    w.night()
    assert w.seats[firm].hours == 0 and w.seats[firm].grain < 25


def test_a_firm_with_nothing_to_burn_ends_and_goes_to_whoever_it_owes_most():
    w = eight()
    firm = w.found("Ada", Bundle(coin=7, land={"Ada": None}), master=False)
    n = w.write(firm, 1, Terms("50", 90, 90), free=True)
    w.move(w.contracts[n], firm, "Alma", 1)
    w.contracts[n].price = 40.0
    owed_by(w, "Ada").price = 0.0
    w.sowing, w.fields["Ada"].ground = 0, 0.0  # nothing grows here
    for _ in range(STILL):
        assert firm in w.seats
        w.seats[firm].grain = 0.0
        w.night()
    assert firm not in w.seats and w.fields["Ada"].owner == "Alma"
    assert w.contracts[n].terms.last < w.day  # and what it promised is worth nothing now
    assert w.found("Ada", Bundle()) == "Ada & Co 2"  # a name is not used twice
    w.night()


def test_somebody_must_stand_for_what_a_deal_could_lose():
    w = eight()
    loan = (100.0, Terms("1.05", 9, 9), "a loan")
    n = w.post("Amos", Bundle(coin=100), Bundle(promise=loan))
    m = w.post("Amos", Bundle(coin=1), Bundle(coin=1, of="Brine"))
    before = w.price_of("Ada", w.offers[n]), w.price_of("Ada", w.offers[m])
    w.costs = replace(AGENTS, stake=0.02)
    (mine, theirs), same = w.price_of("Ada", w.offers[n]), w.price_of("Ada", w.offers[m])
    assert theirs - before[0][1] == pytest.approx(0.02 * 100 / 0.3) and mine == before[0][0] and same == before[1]


def test_who_stays_home_unpaid_is_not_owed_for_it():
    w = eight(SLOPE)
    w.contracts.clear()
    w.open.clear()
    w.take("Axel", w.post("Ada", Bundle(promise=(1.0, Terms("10", 6, 30, 5), "wages")), Bundle(promise=(1.0, Terms("8", 2, 30, what="hours"), "work"))))
    pay = next(c for c in w.open.values() if c.by == "Ada")
    pay.owed["Axel"] = 500.0  # more than Ada has, and so late from the first morning on
    before = w.seats["Axel"].coin + pay.owed["Axel"]
    for _ in range(6):
        w.night()  # so Axel never comes
    assert w.staff == {} and w.seats["Axel"].coin + pay.owed["Axel"] == pytest.approx(before)


def test_firms_can_grow_over_many_farms_or_close():
    base = {"in firms": 0.7, "team": 2.5, "largest": 0.08, "land closed": 0.0}
    assert firms(base, base) == "persist" and firms({**base, "in firms": 0.3, "land closed": 0.6}, base) == "dissolve, closed"
    big, shut = play((1, "giant", "agents", "steady", False)), play((1, "closed", "agents", "steady", False))
    assert firms(big, base) == "grow" and big["largest"] > 0.25
    assert firms(shut, base) == "persist, closed" and shut["they eat"] > 0.5


def test_hours_are_shared_out_as_said_and_else_by_the_land():
    w = eight()
    w.hand_over("Abel", "Ada")
    ground = {f: w.fields[f].ground for f in ("Ada", "Abel")}
    w.seats["Ada"].hours, w.seats["Ada"].sow = 12.0, {"Ada": 1, "Abel": 2}
    w.night()
    got = {f: w.fields[f].ground - ground[f] for f in ground}
    assert got == {"Ada": pytest.approx(4), "Abel": pytest.approx(8)}
    w.seats["Ada"].hours, w.seats["Ada"].sow = 12.0, {"Bea": 1}  # of land that it does not run
    w.night()
    assert w.fields["Ada"].ground - ground["Ada"] == pytest.approx(4 + 6)  # both are as good
