"""Stuff, things, and a firm that works with nobody in it."""

import copy
import re

import pytest

from scripts.swarm.native.matter import Stuff
from scripts.swarm.transition import seats
from scripts.swarm.transition.world import AGENTS, EIGHT, SLOPE, Bundle, Refused, World


@pytest.fixture
def w():
    w = World(1, SLOPE, EIGHT)
    w.take_over()
    w.open_ground()
    return w


def give(w, who, name, units, **has):
    """A stuff with just these properties, for a test."""
    w.stuffs[name] = Stuff({p: float(has.get(p, 5)) for p in ("hard", "tough", "melts", "burns", "carries", "keeps", "moves", "minds")}, [0.1] * 4)
    w.seats[who].stock[name] += units


def test_every_nation_has_other_stuffs_and_shares_some(w):
    top = {n: set(x[0]) for n, x in w.lies.items()}
    assert len(set().union(*top.values())) == 8 and all(len(t) == 2 for t in top.values())
    assert all(sum(t in x for x in top.values()) == 2 for t in set().union(*top.values()))  # two nations have each of them
    assert [t.shape for t in w.things.values()] == ["edge"] * 16 and all(w.has(t, "hard") < 22 for t in w.things.values())
    assert World(1, SLOPE, EIGHT).goods is False


def test_digging_takes_hours_and_deeper_ground_a_harder_edge(w):
    a, b = w.lies["Arden"][0]
    deep = w.lies["Arden"][1][0]
    had = w.seats["Ada"].hours
    said = seats.did(w, "Ada", {"do": "dig", "on": a, "units": 5})
    assert re.match(rf"[\d.]+ {a} came up: hard \d+", said) and w.seats["Ada"].hours == pytest.approx(had - 5)
    assert 5 < w.seats["Ada"].stock[a] < 6 and w.under["Ada"][0][a] == pytest.approx(60 - w.seats["Ada"].stock[a])  # with the edge, an hour is worth more than one
    assert "hardness 22" in seats.act(w, "Ada", {"do": "dig", "on": deep, "units": 1})
    assert seats.act(w, "Axel", {"do": "dig", "on": a, "units": 1}).startswith("refused")  # who runs no field has no ground
    assert f"60 {b}" in seats.view(w, "Ada", "lived") and deep not in seats.view(w, "Ada", "lived")
    give(w, "Ada", "test steel", 3, hard=40, tough=60)
    seats.act(w, "Ada", {"do": "make", "on": "edge", "give": "3 test steel"})
    assert deep in seats.view(w, "Ada", "lived") and "came up" in seats.act(w, "Ada", {"do": "dig", "on": deep, "units": 3})


def test_a_blend_is_found_once_and_is_the_same_for_all(w):
    a, b = w.lies["Arden"][0]
    for n in ("Ada", "Bea"):
        w.seats[n].stock[a] += 9.0
        w.seats[n].stock[b] += 9.0
    said = seats.act(w, "Ada", {"do": "blend", "give": f"3 {a}; 1 {b}", "units": 15, "text": "Ada's Best!"})
    assert said.startswith("it became 4 adas best: hard") and w.recipes and w.seats["Ada"].stock["adas best"] == 4
    assert "it became 2 adas best" in seats.act(w, "Bea", {"do": "blend", "give": f"0.5 {b}; 1.5 {a}", "units": 15, "text": "mine"})  # the name is of whoever was first
    assert "the hottest" in seats.act(w, "Ada", {"do": "blend", "give": f"1 {a}; 1 {b}", "units": 90, "text": ""})
    most, fuel = w.fire("Ada")
    assert most > 18.5
    had, give_ = w.seats["Ada"].stock[fuel], {a: 1.0, b: 1.0}
    w.blend("Ada", give_, most, "")
    assert w.seats["Ada"].stock[fuel] == pytest.approx(had - give_.get(fuel, 0) - 0.2)  # the fire takes some besides
    assert seats.act(w, "Ada", {"do": "blend", "give": f"1 {a}", "units": 5}).startswith("refused")


def test_stuff_and_things_change_hands_and_can_be_let(w):
    a = w.lies["Arden"][0][0]
    w.seats["Ada"].stock[a] = 6.0
    for n in ("Ada", "Abel", "Axel"):
        w.seats[n].hours = 90.0
    assert seats.act(w, "Ada", {"do": "offer", "give": f"2 {a}", "want": "1 coin", "units": 2}).startswith("offer")
    n = max(w.offers)
    assert w.offers[n].kind == "stuff" and f"gives 2 {a}" in seats.view(w, "Axel").replace(":", "") or f"2 {a}" in seats.view(w, "Axel")
    assert "2 times" in seats.act(w, "Axel", {"do": "take", "on": str(n), "units": 2}) and w.seats["Axel"].stock[a] == 4.0
    edge = next(t.n for t in w.things.values() if t.run == "Ada")
    seats.act(w, "Ada", {"do": "offer", "give": f"thing {edge} until day 3", "want": "2 coin"})
    n = max(w.offers)
    assert w.offers[n].kind == "things" and "an edge of 4" in seats.view(w, "Abel") and seats.act(w, "Abel", {"do": "take", "on": str(n)}).startswith("done")
    t = w.things[edge]
    assert (t.owner, t.run, t.until) == ("Ada", "Abel", 3) and f"let to you by Ada until day {t.until}" in seats.view(w, "Abel") and "let to Abel until day 3" in seats.view(w, "Ada")
    assert seats.act(w, "Abel", {"do": "offer", "give": f"thing {edge}", "want": "2 coin"}).startswith("offer")
    assert "not Abel's to give" in seats.act(w, "Axel", {"do": "take", "on": str(max(w.offers))})
    for _ in range(3):
        w.night()
    assert (t.owner, t.run, t.until) == ("Ada", "Ada", None) and t.size < 4  # it comes home, and is worn
    assert seats.act(w, "Ada", {"do": "offer", "give": "5 apples", "want": "1 coin"}) == "refused: there is no apples"


def test_a_firm_with_nobody_in_it_brings_in_a_harvest():
    crops = {}
    for engine in (0, 60):
        w = World(1, AGENTS, EIGHT)
        w.take_over()
        w.open_ground()
        give(w, "Ada", "goer", float(engine), moves=60, tough=60)
        w.seats["Ada"].grain, w.seats["Ada"].hours = 200.0, 200.0
        for c in w.open.values():  # nobody works for anybody here
            c.held.clear()
            c.units = 0.0
        w.open.clear()
        w.dawn()
        stake = {}
        if engine:
            stake = {w.make("Ada", "engine", "goer", 60.0): None}
        co = w.found("Ada", Bundle(grain=120.0, land={"Ada": None}, things=stake), "Grow grain", master=False)
        if engine:
            assert w.things[next(iter(stake))].on == 0 and seats.act(w, co, {"do": "run", "on": str(next(iter(stake))), "units": 30}) == "done, from tomorrow on"
        for _ in range(22):
            assert w.closed(co)
            w.ask(co)
            w.night()
        crops[engine] = sum(r["grain"] for r in w.log if r["kind"] == "harvest" and r["by"] == "Ada" and r["day"] > 12)
        assert sum(d.get("hours of the employed", 0) for d in w.days[1:]) == 0 and (sum(d.get("engine hours", 0) for d in w.days) > 300) is bool(engine)
    assert crops[0] == 0 and crops[60] > 40


def test_what_things_do(w):
    for name, has in (("thinker", {"minds": 80}), ("keeper", {"keeps": 80}), ("carrier", {"carries": 80})):
        give(w, "Ada", name, 6.0, **has)
    w.seats["Ada"].hours, w.seats["Ada"].grain = 60.0, 50.0
    far = copy.deepcopy(w)
    for shape, name in (("core", "thinker"), ("vessel", "keeper"), ("cart", "carrier")):
        w.make("Ada", shape, name, 6.0)
    had = w.tank("Ada")
    assert w.thinks_at("Ada") == pytest.approx(1 - 0.9 * 0.8) and w.ask("Ada", 0.1) and w.tank("Ada") == pytest.approx(had - 0.028) and w.room("Ada", 0) > far.room("Ada", 0)
    assert w.rots("Ada", 50.0) == pytest.approx(0.02 * 0.2) and far.rots("Ada", 50.0) == 0.02
    got = {}
    for k, x in (("cart", w), ("none", far)):
        x.seats["Dora"].grain, x.seats["Dora"].hours = 0.0, 20.0
        n = x.post("Ada", Bundle(grain=20.0), Bundle(coin=1.0, of="Delt"))
        x.take("Dora", n)
        got[k] = x.seats["Dora"].grain
    assert got["none"] == pytest.approx(20 * (1 - 0.03 * 3)) and got["cart"] == pytest.approx(20 * (1 - 0.03 * 3 * 0.2))
    with pytest.raises(Refused):
        w.run("Ada", next(t.n for t in w.things.values() if t.shape == "core"), 3)


def test_a_firm_that_ends_leaves_its_things(w):
    a = w.lies["Arden"][0][0]
    w.seats["Ada"].stock[a], w.seats["Ada"].grain = 5.0, 20.0
    edge = next(t.n for t in w.things.values() if t.run == "Ada")
    co = w.found("Ada", Bundle(grain=5.0, stuff={a: 4.0}, things={edge: None}), "Dig")
    assert w.seats[co].stock[a] == 4 and w.things[edge].owner == co and w.seats["Ada"].stock[a] == 1
    w.recall("Ada", co)
    assert w.seats["Ada"].stock[a] == 5 and w.things[edge].owner == w.things[edge].run == "Ada"
    w.night()


def test_the_rules_say_what_can_be_done_and_not_what_for(w):
    for words in ("plain", "other", "lived"):
        told = seats.rules(w, "Ada", words)
        assert "THINGS. A thing is some stuff" in told and "- dig:" in told and "{" not in told.split("HOW TO ANSWER")[0]
        assert "{" not in seats.GROUND_ACTS and not re.search(r"you should|try to|worth making|profit", told)
    assert "THINGS" not in seats.rules(World(1, SLOPE, EIGHT), "Ada", "lived")
