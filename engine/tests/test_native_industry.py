"""The world with a longer way from the ground to energy: every power, every source, and that thinking is a thing that has to be built and fed."""

import json
import pickle
import re

import pytest

from scripts.swarm.native import industry as I
from scripts.swarm.native.sandbox import BODY, E
from scripts.swarm.native.sandbox_run import HOW

GOOD = {
    "fire": {"clay": 50, "stone": 50},
    "wind": {"fibre": 50, "stone": 30, "clay": 20},
    "sun": {"glass": 40, "copper": 30, "stone": 30},
    "deep": {"iron": 50, "stone": 50},
    "wire": {"copper": 50, "glass": 20, "stone": 30},
    "build": {"iron": 40, "fibre": 40, "copper": 20},
    "mind": {"copper": 30, "glass": 40, "iron": 30},
}


def stock(w, holder, **units):
    """Matter out of nothing, but booked, for the world counts everything each night."""
    for t, n in units.items():
        w.made[t] += n - holder.has[t]
        holder.has[t] = n


def world(seed=3, people=20):
    w = I.Industry(seed, people=people)
    p = w.awake()[0]
    stock(w, p, **dict.fromkeys((*w.matter, E), 40000))
    return w, p


def machine(w, p, kind, size=72):
    """Built through the acts of a being, as a model would."""
    assert w.act(p.name, {"do": "place", "what": kind, "text": "pass"}).startswith("Program")
    z = w.programs[len(w.programs)]
    for t, share in GOOD[kind].items():
        while z.body[t] < size * share:
            p.works = 3
            said = w.act(p.name, {"do": "build", "to": z.name, "what": t, "units": size * share / 100 - z.body[t] / 100})
            assert said.startswith("You fitted"), said
    z.works = z.strength()
    stock(w, z, **dict.fromkeys((E, "coal", "ore", "sand", "salt"), 3000))
    return z


@pytest.mark.parametrize("kind", GOOD)
def test_every_power_can_be_built_and_seen(kind):
    w, p = world()
    z = machine(w, p, kind)
    assert z.power(kind) == pytest.approx(1, abs=0.01)
    assert z.strength() == 3
    assert f"{kind} 100%" in w.show(p, z)
    assert w.sight(z)["powers"][kind] == pytest.approx(1, abs=0.01)


def test_no_body_is_good_at_everything():
    for kind, shares in GOOD.items():
        z = I.Works(1, (0, 0), "x", "pass", "x", 1)
        z.body.update({t: n * 100 for t, n in shares.items()})
        assert sum(v > 0.8 for v in z.powers().values()) <= 2, kind


def test_every_source_gives_energy_and_only_to_its_own_body():
    w, p = world()
    for kind, act in (("wind", {"do": "gather", "what": "wind"}), ("sun", {"do": "gather", "what": "sun"}), ("fire", {"do": "burn"})):
        z = machine(w, p, kind)
        before = z.has[E]
        assert not w.program_act(z, act).startswith("not done"), kind
        assert z.has[E] > before, kind
        other = machine(w, p, "deep")
        assert w.program_act(other, act).startswith("not done"), kind
    at = next(a for a, s in w.sites.items() if s.get("deep"))
    p.at, p.gone_today = at, 0
    z, deep = machine(w, p, "deep"), w.sites[at]["deep"]
    before = z.has[E]
    w.program_act(z, {"do": "gather"})
    assert w.sites[at]["deep"] < deep
    assert z.has[E] > before


def test_fire_turns_ore_to_iron_and_sand_to_glass():
    w, p = world()
    z = machine(w, p, "fire")
    for raw, made in I.FROM.items():
        coal = z.has["coal"]
        w.program_act(z, {"do": "smelt", "what": raw})
        assert z.has[made] == round(I.FEED * I.YIELD)
        assert z.has[raw] == 3000 - I.FEED
        assert z.has["coal"] == coal - I.FEED / 3
    assert w.program_act(z, {"do": "smelt", "what": "clay"}).startswith("not done")


def test_a_being_can_put_its_whole_day_into_gathering():
    w, p = world()
    p.at = next(a for a, s in w.sites.items() if s["what"] == "clay")
    before = p.has["clay"]
    said = w.act(p.name, {"do": "gather", "units": 3})
    assert said.count("You gathered") == 3
    assert p.works == 0
    assert p.has["clay"] > before + 2 * 60
    p.works = 2
    assert "Then no more" in w.act(p.name, {"do": "gather", "units": 9})
    p.works = 1
    assert w.act(p.name, {"do": "gather", "units": 0}).count("You gathered") == 1
    assert "This is your only look today" in w.view(p.name)


def test_a_wire_reaches_further_and_loses_on_the_way():
    w, p = world()
    q = w.awake()[1]
    p.at = (2, 2)
    z = machine(w, p, "wire")
    q.at, before = (10, 2), q.has[E]
    said = w.program_act(z, {"do": "give", "to": q.name, "what": E, "units": 10})
    assert "lost on the way" in said
    assert q.has[E] == before + 1000 - 160
    plain = machine(w, p, "fire")
    assert w.program_act(plain, {"do": "give", "to": q.name, "what": E, "units": 10}).startswith("not done")


def test_hands_get_better_at_building():
    w, p = world()
    w.act(p.name, {"do": "place", "what": "x", "text": "pass"})
    fits = []
    for _ in range(12):
        p.works, before = 1, w.programs[1].body["clay"]
        w.act(p.name, {"do": "build", "to": "program 1", "what": "clay", "units": 50})
        fits.append(w.programs[1].body["clay"] - before)
    assert fits[0] == I.FIT * 0.2
    assert fits[-1] > 2 * fits[0]
    p.works = 0
    assert "takes a piece of work" in w.act(p.name, {"do": "build", "to": "program 1", "what": "clay", "units": 1})


def test_looks_are_thought_by_machines():
    w, p = world()
    assert w.looks(p) == 1
    z = machine(w, p, "mind")
    held, whole = z.has[E], sum(z.body.values())
    for n in (2, 3, 4):
        assert "thinks for you" in w.act(p.name, {"do": "think", "to": z.name})
        assert w.looks(p) == n
    assert z.has[E] == held - 3 * I.LOOK
    assert sum(z.body.values()) < whole
    assert "0 pieces of work left" in w.act(p.name, {"do": "think", "to": z.name})
    assert "cannot think" in w.act(p.name, {"do": "think", "to": machine(w, p, "fire").name})
    w.boxed = lambda code, given=None: ('{"acts": []}', "")
    w.end_day()
    assert w.looks(p) == 1


def test_bodies_rust_slowly_and_not_in_one_night():
    w, p = world()
    z = machine(w, p, "fire", size=24)
    w.boxed = lambda code, given=None: ('{"acts": []}', "")
    w.end_day()
    assert sum(z.body.values()) < BODY
    assert z.strength() == 1
    for _ in range(25):
        w.end_day()
    assert z.strength() == 0


def test_the_ground_holds_the_same_with_and_without_regions():
    what = lambda w: sorted(json.dumps(s, sort_keys=True) for s in w.sites.values())
    assert what(I.Industry(5, pull=0.7)) == what(I.Industry(5, pull=0))


def test_the_rules_tell_the_physics_and_nothing_of_what_to_do_with_it():
    w, _ = world()
    text = (w.rules() + w.how(HOW)).lower()
    for word in ("trade", "market", "price", "firm", "company", "hire", "wage", "job", "credit", "loan", "invest", "specialis", "region of", "share of the"):
        assert not re.search(rf"\b{word}", text), word
    for t in w.matter:
        assert t in text
    assert "one look" in text or "1 look a day" in text


def test_a_world_can_be_kept_and_taken_up_again():
    w, p = world()
    machine(w, p, "mind")
    w.boxed = None
    del w.boxed
    v = pickle.loads(pickle.dumps(w))
    assert v.programs[1].powers() == w.programs[1].powers()
    assert v.wind((3, 3)) == w.wind((3, 3))


def test_a_day_of_models_with_made_up_answers():
    """The runner as it is, no calls: one look from the head, more from a machine, and the last acts are told the next morning."""
    w, p = world(people=6)
    z = machine(w, p, "mind")
    w.boxed = lambda code, given=None: ('{"acts": []}', "")
    asked = []

    class Minds:
        usual, matter = {"x": 100}, ()

        def of(self, w, n):
            return "x"

        @property
        def ask(self):
            return {"x": self.reply}

        def reply(self, payload):
            who = re.search(r"You are (\w+)", payload["messages"][1]["content"])[1]
            asked.append((who, payload["json_schema"]["properties"]["acts"]["items"]["properties"]["do"]["enum"], payload["messages"][-1]["content"]))
            acts = [{"do": "think", "to": z.name, "what": "", "units": 0, "text": ""}] if who == p.name else [{"do": "gather", "to": "", "what": "", "units": 0, "text": ""}]
            return {"content": json.dumps({"think": "", "acts": acts, "more": True}), "tokens": 100}

    from concurrent.futures import ThreadPoolExecutor

    from scripts.swarm.native.sandbox_run import one_day

    with ThreadPoolExecutor(4) as pool:
        one_day(w, Minds(), pool, whole=True)
    looks = [who for who, _, _ in asked]
    assert looks.count(p.name) == 4
    assert all(looks.count(q.name) == 1 for q in w.awake() if q is not p)
    assert all("think" in acts for _, acts, _ in asked)
    assert "Look 2 of 2 today" in next(text for who, _, text in asked if who == p.name and "Look 2" in text)
    other = next(q for q in w.awake() if q is not p)
    assert "What came of your last acts: 1. gather: " in w.view(other.name)


def test_a_day_awake_costs_half_here_and_the_rules_say_so():
    w, p = world()
    assert "Each morning you use 0.50 to be awake" in w.rules()
    p.memory, before = "", p.has["energy"]
    w.end_day()
    assert before - p.has["energy"] == 50


def test_who_sees_only_what_is_near_can_live_and_still_try_things():
    from scripts.swarm.native.industry_blind import one

    now, then = (one((201, "what it saw", "free", {"live": v})) for v in (50, 100))
    assert now["awake"] > 0.8
    assert then["awake"] < 0.2
