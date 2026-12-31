"""A machine can be made of anything that would work; the world only sets the bounds."""

import json
import pickle

import pytest

from scripts.swarm.native import anything as A
from scripts.swarm.native import engineer as G
from scripts.swarm.native import handover, sandbox_run
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.sandbox import BODY, E, No, dist
from scripts.swarm.native.sandbox_run import HOW, say


def world(seed=3, people=20, **more):
    w = A.Anything(seed, people=people, first=False, **more)
    p = w.awake()[0]
    for t in (*w.matter, E):
        w.made[t] += 40000 - p.has[t]
        p.has[t] = 40000
    p.habit = A.Counter({"building": 25})
    return w, p


def build(w, p, text, what, to="new"):
    p.works = 3
    return w.act(p.name, {"do": "build", "to": to, "what": what, "units": 0, "text": text})


def test_the_task_and_the_designs_are_in_order():
    assert len(G.DESIGNS) == 57 and G.OLD == 40
    assert all(sum(d[1].values()) == 100 and set(d[1]) <= set(A.Anything.matter) for d in G.DESIGNS)
    assert G.fits({"wind": 0.5}, {"wind": (3, 8)}) and not G.fits({}, {"wind": (3, 8)}) and not G.fits({"wire": 0.9}, {"all": 2})
    assert G.middle([({"wind": 0.2}, "a"), ({"wind": 0.7}, "b"), ({"wind": 0.6, "wire": 0.9}, "c")]) == ({"wind": 0.6}, "a")


def test_matter_named_twice_in_one_order_is_there_only_once():
    w, p = world()
    w.made["stone"] -= p.has["stone"] - 180
    p.has["stone"] = 180
    build(w, p, "a fire box", "3 stone, 2 ore, 1.80 stone, 1 coal")
    z = list(w.programs.values())[-1]
    assert p.has["stone"] == 0 and z.body["stone"] == 180 and z.body["ore"] == 200
    w.audit()


def test_the_engineer_decides_and_is_not_asked_twice_for_the_same():
    w, p = world()
    asked = []
    w.engineer = lambda text, shares: asked.append((text, shares)) or ({"wind": 0.4}, "Glass is brittle.")
    said = build(w, p, "a windmill with a glass frame and iron fittings", "10 glass, 10 iron")
    z = w.programs[1]
    assert "wind 40%" in said and "Glass is brittle" in said
    assert asked == [("a windmill with a glass frame and iron fittings", {"glass": 50, "iron": 50})]
    build(w, p, "", "5 glass, 5 iron", "program 1")
    assert len(asked) == 1 and sum(z.body.values()) == 3000 and z.strength() == 1
    build(w, p, "", "30 copper", "machine 1")
    assert len(asked) == 2
    w.audit()


def test_when_nobody_can_tell_it_is_asked_again():
    w, p = world()

    def never(text, shares):
        raise No("busy")

    w.engineer = never
    assert "Nobody can tell yet" in build(w, p, "a mill", "24 stone")
    w.engineer = lambda text, shares: ({"wind": 0.5}, "")
    w.end_day()
    assert w.programs[1].power("wind") == 0.5


def test_a_machine_works_by_itself_and_needs_no_energy_to_begin():
    w, p = world()
    build(w, p, "wind sails", "24 copper, 12 stone")
    build(w, p, "", "12 stone", "program 1")
    z = w.programs[1]
    assert z.strength() == 2 and not z.has[E]
    w.end_day()
    got = [e for e in w.log if e["kind"] == "gather" and e.get("source") == "wind"]
    assert len(got) == 2 and z.has[E] == sum(e["got"] for e in got) - 2 * 20 > 0
    assert sum(z.body.values()) < 2 * BODY
    w.audit()


def test_a_place_has_only_so_much_wind():
    one, p = world()
    for _ in range(3):
        build(one, p, "wind sails", "36 stone")
        build(one, p, "", "36 stone", f"program {len(one.programs)}")
        build(one, p, "", "36 stone", f"program {len(one.programs)}")
    one.end_day()
    got = sum(e["got"] for e in one.log if e["kind"] == "gather")
    assert sum(z.strength() for z in one.programs.values()) >= 12
    assert got <= 6 * A.CATCH["wind"] * 1.4 + 20


def test_fire_makes_iron_and_then_burns_what_coal_is_left():
    w, p = world()
    build(w, p, "fire in a clay furnace", "36 clay")
    build(w, p, "", "36 clay", "program 1")
    z = w.programs[1]
    for t, n in (("ore", 900), ("coal", 700)):
        w.pass_on(p, z, t, n)
    w.end_day()
    assert z.has["iron"] == round(900 * A.YIELD * 0.7) and z.has["ore"] == 0 and z.has["coal"] == 0 and z.has[E] > 0
    w.audit()


def test_a_house_helps_whoever_is_near():
    w, p = world()
    p.memory = ""
    build(w, p, "live in a clay house", "36 clay")
    build(w, p, "", "36 clay", "program 1")
    far = next(q for q in w.living() if dist(q.at, p.at) > 2)
    far.memory, a, b = "", p.has[E], far.has[E]
    w.end_day()
    assert a - p.has[E] < w.live == b - far.has[E]


def test_made_things_can_go_into_a_machine_and_the_books_stay_right():
    w, p = world()
    w.judge = lambda name, text, parts: {"helps": "nothing", "good": 0, "why": ""}
    w.act(p.name, {"do": "make", "what": "sail", "text": "a woven sail", "to": "2 fibre", "units": 5})
    said = build(w, p, "wind catcher", "5 sail, 10 stone")
    assert "5.00 sail" in said and w.programs[1].body == {"fibre": 1000, "stone": 1000}
    w.audit()


def test_only_what_comes_from_the_deep_leaks_without_salt():
    w, p = world()
    p.has["salt"] = 0
    w.made["salt"] -= 40000
    p.at = next(a for a, s in w.sites.items() if s["what"] == E and s.get("deep"))
    assert "leaked" not in w.act(p.name, {"do": "gather"})
    build(w, p, "deep drill", "36 iron")
    w.end_day()
    assert next(e for e in w.log if e["kind"] == "gather" and e["deep"])["lost"] > 0


def test_a_line_carries_energy_far():
    w, p = world()
    build(w, p, "wire on posts", "36 copper")
    z = w.programs[1]
    p.at = (z.at[0] + 6, z.at[1]) if z.at[0] + 6 < w.size else (z.at[0] - 6, z.at[1])
    assert "came through" in w.act(p.name, {"do": "give", "to": "program 1", "what": "energy", "units": 5, "text": ""})
    assert "came through" in w.act(p.name, {"do": "take", "to": "program 1", "what": "energy", "units": 2})
    assert "away" in w.act(p.name, {"do": "give", "to": "program 1", "what": "copper", "units": 5, "text": ""})
    w.audit()


@pytest.mark.parametrize("seed", [1, 2, 1401])
def test_the_beginning(seed):
    w = A.Anything(seed)
    w.audit()
    began = [e for e in w.log if e["kind"] == "began"]
    owners = [e for e in began if e["trade"] == "owner"]
    assert len(began) == 50 and len(owners) == 6 and sum(e["trade"] == "building" for e in began) == 5
    assert all(sum(e["trade"] == t for e in began) == 2 for t in w.raws)
    assert all(w.sites[a]["what"] == E and f"{a[0]},{a[1]}" in w.people[n].memory for n, a in w.lives_on.items()) and len(w.lives_on) == 50
    for e in owners:
        z, p = w.programs[e["owns"]], w.people[e["name"]]
        assert z.strength() >= 2 and z.lock in p.memory and p.at == z.at
        assert "open to you" in w.act(p.name, {"do": "open", "to": z.name, "text": z.lock})
    q = next(q for q in w.living() if dist(q.at, w.programs[1].at) <= 4 and q.name != w.programs[1].by)
    assert w.programs[1].lock not in w.view(q.name) and "locked" in w.view(q.name)
    for _ in range(3):
        w.end_day()
    assert w.programs[1].has[E] > 300
    pickle.loads(pickle.dumps(w)).audit()


def test_what_a_being_is_told():
    w, _ = world()
    rules, how = w.rules(), w.how(HOW)
    assert "windmill" not in rules + how  # no recipe, and no example of one
    assert "You get 2 looks a day" in how and '"new" for a new machine' in how
    assert "think" in json.dumps(say(w))
    assert w.looks(w.awake()[0]) == 2


class Builder:
    """Stands in for every model: as a being it digs and builds, as the engineer it says what a windmill is good for, and sometimes says nothing."""

    silent, rated = 0, []

    def __init__(self, *a, **k):
        pass

    def __call__(self, payload):
        if payload["seed"].startswith("engineer"):
            if Builder.silent:
                Builder.silent -= 1
                raise RuntimeError("deepseek41: no reply after 3 tries: ['HTTP 429']")
            Builder.rated.append(payload["messages"][1]["content"])
            return {"content": json.dumps({"does": [{"job": "wind", "good": 6}], "why": "It turns."}), "tokens": 50, "cost": 0}
        act = lambda do, to="", what="", units=0, text="": {"do": do, "to": to, "what": what, "units": units, "text": text}
        acts = [act("gather", units=2), act("build", "new", "clay, stone, coal, ore, sand, copper, fibre", 0, "a wind wheel")]
        return {"content": json.dumps({"think": "I build.", "acts": acts, "more": False}), "tokens": 200, "cost": 0}


def test_a_run_can_stop_and_go_on(tmp_path, monkeypatch):
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Builder)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(sandbox_run, "WAIT", 0)
    more = {"people": 50, "seed": 1401, "panel": handover.PANEL, "judge": handover.JUDGE, "cap": 1, "deal": handover.seats(1401, False), "whole": 1, "world": A.Anything}
    ended = {}
    for way, stops in (("in one go", (3,)), ("in two", (1, 3))):
        monkeypatch.setattr(hr, "OUT", tmp_path / way)
        for days in stops:
            sandbox_run.play("anything", days=days, **more)
        w = pickle.loads((tmp_path / way / "sandbox-anything" / "days" / "4.pkl").read_bytes())
        assert w.engineer is None and w.judge is None
        w.audit()
        ended[way] = {n: (p.at, p.has, p.memory) for n, p in w.people.items()}, [(z.about, z.body, z.does) for z in w.programs.values()]
    assert ended["in one go"] == ended["in two"]
    new = [z for z in w.programs.values() if z.n > 6]
    assert len(new) >= 14 and all(z.does == {"wind": 0.6} for z in new) and Builder.rated


def test_a_silent_engineer_does_not_stop_the_world(tmp_path, monkeypatch):
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Builder)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    minds = sandbox_run.Minds(handover.PANEL, handover.JUDGE, tmp_path, 1, 1)
    monkeypatch.setattr(Builder, "silent", 1)
    w, p = world()
    w.engineer = minds.engineer
    assert "Nobody can tell yet" in build(w, p, "a wind wheel", "24 stone")
    w.end_day()
    assert w.programs[1].does == {"wind": 0.6}
