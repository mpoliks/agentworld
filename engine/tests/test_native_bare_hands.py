"""Hands get less energy out of the ground, and nothing counts how many are there. No model is asked."""

import inspect
import pickle
import re

import pytest

from scripts.swarm.native import (
    anything,
    free_words,
    industry,
    live,
    recorded,
    regions,
    sandbox,
    shared,
    written,
)
from scripts.swarm.native.bare_hands import BareGround, BareHands
from scripts.swarm.native.free_words import FreeWords
from scripts.swarm.native.sandbox import BODY, FULL, E


def act(do, to="", what="", units=0, text=""):
    return {"do": do, "to": to, "what": what, "units": units, "text": text}


def spring(w):
    """One being at a full place of energy, and everybody else far from it."""
    at = min(a for a, s in w.sites.items() if s["what"] == E)
    w.sites[at]["left"] = 5000
    p, *others = w.awake()
    for q in others:
        q.at = (w.size - 1, w.size - 1) if at[0] < w.size // 2 else (0, 0)
    p.at = at
    return p, others, at


def stands(w, at, does, matter=BODY, by="somebody"):
    """A machine at a place, as if it had been built and judged."""
    w.engineer = lambda text, shares: (does, "")
    p = w.awake()[-1]
    was, p.at = p.at, at
    w.bring(p, "ore", matter)
    w.bring(p, E, 10**5)
    p.works = 3
    before = set(w.programs)
    had = p.has["ore"] - matter
    while p.has["ore"] > had:
        z = next((z for n, z in w.programs.items() if n not in before), None)
        w.act(p.name, act("build", z.name if z else "new", f"{(p.has['ore'] - had) / 100} ore", text="" if z else "a machine"))
        p.works = 3
    p.at = was
    return next(z for n, z in w.programs.items() if n not in before)


def test_all_hands_get_the_same_energy_however_practised():
    got = []
    for practice in (0, 10, 100):
        w = BareGround(7)
        p, _, at = spring(w)
        p.habit[E] = practice
        w.act(p.name, act("gather"))
        got.append(5000 - w.sites[at]["left"])
    assert got == [round(0.6 * FULL)] * 3


def test_matter_is_dug_as_before():
    for new, old in ((BareHands, FreeWords), (BareGround, shared.Shared)):
        a, b = new(7), old(7)
        at = min(x for x, s in a.sites.items() if s["what"] == "ore")
        said = []
        for w in (a, b):
            p = w.awake()[0]
            p.at = at
            p.habit["ore"] = 25
            said.append(w.act(p.name, act("gather")))
        assert said[0] == said[1]


@pytest.mark.parametrize("others", [0, 1, 7, 40])
def test_what_a_piece_of_work_brings_does_not_ask_who_else_is_there(others):
    """The same hands, the same place, the same machines: alone or in a crowd."""
    w = BareGround(7)
    p, rest, at = spring(w)
    stands(w, at, {"move": 0.5, "live": 0.5, "build": 0.5})
    for q in rest[:others]:
        q.at = at
    assert [w.help(p, k) for k in ("move", "live", "build")] == [(50, "program " + str(len(w.programs)))] * 3
    assert w.reaches(p, w.sites[at]) == ("left", 0.6)
    before = w.sites[at]["left"]
    w.act(p.name, act("gather"))
    assert before - w.sites[at]["left"] == 180


@pytest.mark.parametrize("others", [0, 7, 40])
def test_what_machines_bring_at_night_does_not_ask_who_is_there(others):
    w = BareGround(7)
    _, rest, _ = spring(w)
    at = min(a for a, s in w.sites.items() if s.get("deep"))
    z = stands(w, at, {"deep": 0.6}, matter=5 * BODY)
    w.bring(z, "salt", 1000)
    for q in rest[:others]:
        q.at = at
    w.end_day()
    assert z.has[E] == 1691  # five pieces of work at 6.00, 60% of it, less 0.20 for each


def test_a_machine_has_so_much_help_a_day_and_whoever_comes_first_gets_it():
    w = BareGround(7)
    p, rest, at = spring(w)
    z = stands(w, at, {"move": 1})
    assert z.strength() == pytest.approx(1)
    q = rest[0]
    q.at = at
    assert w.help(p, "move")[0] == w.help(q, "move")[0] == 100
    to = (at[0] + (4 if at[0] < w.size // 2 else -4), at[1])
    w.act(p.name, act("move", f"{to[0]} {to[1]}"))
    assert p.works == 2  # four tiles for the work that two take
    for _ in range(2):
        w.helps(z.name, 1)
    assert w.help(q, "move") == (0, None)  # three pieces of work are all it has
    w.day += 1
    assert w.help(q, "move")[0] == 100


def test_no_rule_counts_beings_while_the_world_runs():
    """Anywhere in the engine: how many are awake or near may be told, and set the size of the land at the start, but goes into no amount."""
    counts = re.compile(r"sum\([^\n]* for (\w+) in self\.(living|awake|people)|len\(self\.(living|awake|people)|\busers\b")
    found = {}
    for m in (sandbox, regions, industry, anything, written, recorded, shared, live, free_words):
        for n, line in enumerate(inspect.getsource(m).split("\n"), 1):
            if counts.search(line):
                found.setdefault(m.__name__.split(".")[-1], []).append(line.strip()[:40])
    assert set(found) == {"anything"} and len(found["anything"]) == 2  # the old rule for help near by, which this world does not use
    assert "users" not in inspect.getsource(BareGround.help) and BareHands.help is BareGround.help is not anything.Anything.help


def test_the_rules_and_the_page_say_what_holds():
    w = BareHands(7)
    text = w.rules()
    assert "or 1.80 energy in any hands" in text and "only at gathering energy they do not" in text and "whoever comes first: with 3 pieces of work a day for each 24.00 of matter" in text
    p, _, _ = spring(w)
    page = w.view(p.name)
    assert "your hands get 1.80 energy" in page and "Of what can be gathered" not in page
    assert not any("practised in it" in q.memory and "gathering energy" in q.memory for q in w.people.values())


def test_the_first_day_is_told_in_a_world_of_200_as_well():
    w = BareHands(1700, people=200)
    assert all("your hands get 1.80 energy" in w.view(p.name) for p in w.awake()[:20])


def test_nothing_is_lost_or_made_up_and_a_saved_world_goes_on_alike():
    w = BareHands(11)
    _, _, at = spring(w)
    stands(w, at, {"live": 0.8, "grow": 0.5, "move": 0.5}, matter=3 * BODY)
    for _ in range(4):
        for p in w.awake():
            w.act(p.name, act("gather"))
        w.end_day()
    w.audit()
    del w.engineer  # the stand-in for the judge cannot be saved
    again = pickle.loads(pickle.dumps(w))
    for v in (w, again):
        for p in v.awake():
            v.act(p.name, act("gather"))
        v.end_day()
        v.audit()
    assert {n: dict(p.has) for n, p in w.people.items()} == {n: dict(p.has) for n, p in again.people.items()}


def test_worlds_from_before_are_not_touched():
    w = FreeWords(7)
    p, _, at = spring(w)
    p.habit[E] = 25
    w.act(p.name, act("gather"))
    assert 5000 - w.sites[at]["left"] == FULL and "gives 3.00 for a piece of work in practised hands" in w.rules()
