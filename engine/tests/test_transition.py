"""The inherited economy: contracts as formulas, what a deal costs, and what reaches people."""

import pytest

from scripts.swarm.transition.check import average, branch, inherited, measures, verdict
from scripts.swarm.transition.players import DIRECT, NONE, PEOPLE, SPIRAL, TOWER, day, seat
from scripts.swarm.transition.world import BANK, CHEAP, TODAY, Bundle, Refused, Terms, World, parse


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
    w.coin = sum(s.coin for s in w.seats.values())
    before = w.seats["Iris"].coin
    w.night()
    assert w.seats["Iris"].coin == pytest.approx(before + 15)
    assert w.contracts[n].owed["Iris"] == pytest.approx(5)
    w.seats["Hale"].coin += 8
    w.coin += 8
    w.night()
    assert w.contracts[n].owed["Iris"] == pytest.approx(0) and w.seats["Hale"].coin == pytest.approx(3)


def test_a_contract_on_a_contract_passes_on_what_comes_in_also_when_it_is_late():
    w = fresh()
    a = w.write("Hale", 10, Terms("1", 1, 1))
    w.move(w.contracts[a], "Hale", "Iris", 10)
    b = w.write("Iris", 1, Terms(f"10 * paid({a})", 1, 9))
    w.move(w.contracts[b], "Iris", "Jory", 1)
    w.seats["Hale"].coin = 4.0
    w.coin = sum(s.coin for s in w.seats.values())
    start = w.seats["Jory"].coin
    w.night()
    assert w.seats["Jory"].coin == pytest.approx(start + 4)
    w.seats["Hale"].coin += 6
    w.coin += 6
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
    assert verdict({**base, "claims": 1.5, "harvest": 36.0}, base) == "neither"  # there was more to claim
    assert verdict({**base, "take": 0.0, "claims": 0.4}, base) == "withered"
    assert average([{"take": 0.1, "style": "x"}, {"take": 0.3, "style": "x"}]) == {"take": pytest.approx(0.2)}
