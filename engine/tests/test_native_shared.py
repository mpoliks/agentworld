"""The ground that hangs together: what one lifts, all others have less of."""

import json
from collections import Counter

import pytest

from scripts.swarm.native import sandbox_run
from scripts.swarm.native.anything import DEEP, FULL
from scripts.swarm.native.sandbox import E, No
from scripts.swarm.native.shared import DEPTH, Apart, Shared
from scripts.swarm.native.shared_check import play


def well(w, body=24000, good=0.5, nth=0):
    """A machine over a deep place of the store that has the most of them."""
    most = Counter(w.of[a] for a, s in w.sites.items() if s.get("deep")).most_common(1)[0][0]
    at = [a for a, s in w.sites.items() if s.get("deep") and w.of[a] == most][nth] if w.together else [a for a, s in w.sites.items() if s.get("deep")][nth]
    p = w.living()[0]
    p.at = at
    z = w.stand(p, "a pump")
    w.made["stone"] += body
    z.body["stone"] += body
    z.does = {"deep": good}
    w.bring(z, "salt", 10000)
    z.works = z.strength()
    return z


def test_what_one_lifts_sinks_the_level_for_all_and_dries_the_springs():
    w = Shared(5)
    z, other = well(w), well(w, nth=1)
    before, spring = w.depth(other.at), w.springs(next(a for a, i in w.of.items() if i == w.of[z.at] and w.sites[a]["left"] < 4000), 500)
    for _ in range(12):
        z.works = 10
        for _ in range(10):
            w.dig(z, free=True)
    assert w.depth(other.at) > before + 1 and w.sites[other.at]["deep"] == w.sites[z.at]["deep"]
    assert w.springs(next(a for a, i in w.of.items() if i == w.of[z.at] and w.sites[a]["left"] < 4000), 500) < spring
    w.audit()


def test_where_the_ground_does_not_hang_together_nobody_else_notices():
    w = Apart(5)
    z, other = well(w), well(w, nth=1)
    before = w.depth(other.at)
    for _ in range(10):
        z.works = 10
        w.dig(z, free=True)
    assert w.depth(other.at) == before and w.depth(z.at) > before and w.springs(z.at, 500) == 500


def test_a_small_machine_does_not_reach_and_is_told_so():
    w = Shared(5)
    small, big = well(w, body=4800), well(w)
    s = w.stores[w.of[small.at]]
    s["left"] = round(s["most"] * (1 - 5 / DEPTH))
    w.level()
    with pytest.raises(No, match="5.0 deep here, and this machine reaches 2.0"):
        w.dig(small, free=True)
    w.runs_itself(small)
    assert "it reaches 2.0" in small.came[-1] and not small.has[E]
    assert w.dig(big, free=True).startswith("You gathered")


def test_a_poor_machine_loses_on_the_way_up_what_a_good_one_brings():
    w = Shared(5)
    a, b = well(w, good=0.4), well(w, good=0.8)
    s, left = w.stores[w.of[a.at]], []
    for z in (a, b):
        before = s["left"]
        w.dig(z, free=True)
        left.append(before - s["left"])
    assert left == [FULL * DEEP] * 2 and b.has[E] == 2 * a.has[E]


def test_a_heap_of_small_machines_cannot_drain_a_store_for_nothing():
    w = Shared(5)
    z = well(w, body=300)
    s = w.stores[w.of[z.at]]
    s["left"] = s["most"]
    w.dig(z, free=True)
    assert s["most"] - s["left"] == round(FULL * DEEP / 8) and z.has[E] == round(FULL * DEEP / 8 * 0.5)
    w.level()
    z.works = 1
    s["left"] = round(s["most"] * (1 - 0.5 / DEPTH))
    with pytest.raises(No, match=r"reaches 0\.1"):
        w.dig(z, free=True)


def test_an_empty_store_fills_faster_than_a_full_one():
    w = Shared(5)
    s = w.stores[0]
    gains = []
    for part in (0.9, 0.2):
        s["left"] = round(s["most"] * part)
        for a, i in w.of.items():  # the springs are full and take nothing
            if i == 0:
                w.sites[a]["left"] = w.sites[a]["most"]
        before = s["left"]
        w.end_day()
        gains.append(s["left"] - before)
    assert gains[1] > 4 * gains[0] > 0


def test_the_page_and_the_rules_say_it_and_name_no_institution():
    for World in (Shared, Apart):
        w = World(5)
        text = w.rules() + w.how(sandbox_run.HOW)
        assert ("springs" in text) == w.together
        assert "less and less as the days go by" not in text and "gets 2.00 energy from the strongest wind on a usual day, 1.00 from the sun" in text
        for word in ("compet", "rival", "credit", "loan", "firm", "share the", "invest", "market"):
            assert word not in text.lower(), word
        p = w.awake()[0]
        p.at = next(a for a, s in w.sites.items() if s.get("deep"))
        assert "the store below lies 1.2 deep" in w.view(p.name)


def test_the_books_come_before_the_acts():
    w = Shared(5)
    form = json.dumps(sandbox_run.say(w))
    assert form.index('"private"') < form.index('"acts"')
    how = w.how(sandbox_run.HOW)
    assert "before you act: what has happened since you last wrote" in how and "What you are about to do does not belong there yet" in how


def test_the_scripts_live_and_every_unit_is_accounted_for():
    got = play((3, ["one", "own"], "lend", 0))
    assert got["awake"] > 0.5 and {"one", "own", "lender", "surface"} == set(got["late"])
