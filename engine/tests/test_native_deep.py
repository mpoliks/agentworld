"""The deep world: what a thing does follows from its parts, and nothing comes from nothing."""

import hashlib
import json
import random
import re

import pytest

from scripts.swarm.native.deep import SHAPES, Deep, E
from scripts.swarm.native.deep_run import HOW, Thinkers, act, one_day, plain, workshop
from scripts.swarm.native.matter import PROPERTIES, Stuff


def world(**more):
    """Two beings side by side, with some good stuffs in their hands, which no beginner would have."""
    w = Deep(3, people=2, size=20, **more)
    for name, has in {"iron": {"hard": 60, "tough": 80, "melts": 70}, "mover": {"moves": 90, "tough": 80, "hard": 10}, "jar": {"keeps": 95, "hard": 12, "melts": 60, "carries": 60}, "wire": {"carries": 95, "hard": 5}, "brain": {"minds": 90, "hard": 5}, "chalk": {"hard": 20, "burns": 40}}.items():
        w.stuffs[name] = Stuff({p: float(has.get(p, 5)) for p in PROPERTIES}, [0.1, 0.2, 0.3, 0.4])
    a, b = w.people.values()
    a.at = b.at = (10, 10)
    w.springs.pop((10, 10), None)
    for p in (a, b):
        w.bring(p, E, 20000)
    return w, a, b


def have(w, p, **stuffs):
    for t, n in stuffs.items():
        w.bring(p, t, n * 100)


def do(w, p, **x):
    p.works = max(p.works, 1)
    said = w.act(p.name, x)
    w.audit()
    return said


def night(w):
    w.end_day()
    for p in w.living():
        w.bring(p, E, 500)


def only(w):
    return w.things[max(w.things)]


def test_a_harder_edge_gets_through_harder_ground():
    w, a, _ = world()
    w.column(a.at)[0]["left"] = 100
    assert "You cut" in do(w, a, do="cut", on="ground")
    assert "Not done" in do(w, a, do="cut", on="ground")  # bare hands stop at the second layer
    have(w, a, iron=5)
    do(w, a, do="join", name="x", parts=[["iron", "edge", 2], ["iron", "rod", 1]], joins=[[0, 1]])
    assert "more than 0" not in do(w, a, do="take", what="thing 1") and "You cut" in do(w, a, do="cut", on="ground", **{"with": "thing 1"})


DIG = 'import json\nprint(json.dumps({"keeps": "", "acts": [{"do": "drive", "by": 2, "energy": 0.4, "on": "ground"}] * 5}))'


def test_a_thing_can_dig_and_store_by_itself():
    w, a, _ = world()
    have(w, a, iron=5, mover=20, jar=20, brain=5)
    w.column(a.at)[0]["left"], w.column(a.at)[1]["energy"] = 10, 30000
    do(w, a, do="join", name="x", parts=[["jar", "vessel", 20], ["mover", "lump", 20], ["iron", "edge", 3], ["brain", "lump", 5]], joins=[[0, 1], [1, 2], [0, 2], [1, 3]])
    do(w, a, do="put", what=E, units=5, to="thing 1")
    assert do(w, a, do="write", on="thing 1", which=3, text=DIG) == "Written."
    before = only(w).parts[0].has[E]
    night(w)
    z = only(w)
    assert z.wrong == "" and z.parts[0].has[E] > before * 3, z.came
    assert z.parts[1].n < 2000 and z.parts[2].n < 300  # and it wears


def safe(w, a, code):
    """A vessel and what it follows, both under one sheet that a mover can slide."""
    have(w, a, iron=40, mover=5, jar=20, brain=20)
    do(w, a, do="join", name="x", parts=[["jar", "vessel", 10], ["brain", "lump", 10], ["mover", "lump", 3], ["jar", "vessel", 2]], joins=[[0, 1], [1, 2], [2, 3]])
    do(w, a, do="put", what=E, units=30, to="thing 1", which=0)
    do(w, a, do="put", what=E, units=4, to="thing 1", which=3)
    assert do(w, a, do="write", on="thing 1", which=1, text=code) == "Written."
    return "thing 1"


PLAIN = 'import json\nok = "glow" in here["heard"]\nprint(json.dumps({"acts": [{"do": "drive", "by": 4, "energy": 0.5, "open": ok}]}))'
HASHED = f'import json, hashlib\nok = any(hashlib.sha256(t.encode()).hexdigest() == "{hashlib.sha256(b"glow").hexdigest()}" for t in here["heard"])\nprint(json.dumps({{"acts": [{{"do": "drive", "by": 4, "energy": 0.5, "open": ok}}]}}))'


@pytest.mark.parametrize("code", [PLAIN, HASHED])
def test_a_store_can_be_shut_and_opened_with_a_word(code):
    w, a, b = world()
    name = safe(w, a, code)
    look = do(w, b, do="look", at=name)
    assert ("glow" in look) is (code == PLAIN)  # whoever can get at a text can read it
    assert "You took" in do(w, b, do="take", what=E, units=1, **{"from": name, "which": 0})
    do(w, a, do="join", onto=name, parts=[["iron", "sheet", 20]], joins=[[0, 4], [2, 4]])  # over the store and its mover
    assert "lies under" in do(w, b, do="take", what=E, units=1, **{"from": name, "which": 0})
    assert "shut over" in do(w, b, do="part", of=name, which=4)
    do(w, b, do="say", text="open", to=name)
    night(w)
    assert only(w).parts[4].shut and "lies under" in do(w, b, do="take", what=E, units=1, **{"from": name, "which": 0})
    do(w, a, do="say", text="glow", to=name)
    night(w)
    assert not only(w).parts[4].shut and "You took" in do(w, a, do="take", what=E, units=1, **{"from": name, "which": 0})
    night(w)
    assert only(w).parts[4].shut


def test_a_shut_store_gives_way_to_a_harder_edge_only():
    w, a, b = world()
    name = safe(w, a, PLAIN)
    do(w, a, do="join", onto=name, parts=[["chalk", "sheet", 4]] if have(w, a, chalk=4) is None else [], joins=[[0, 4], [2, 4]])
    have(w, b, jar=5, iron=5)
    do(w, b, do="join", name="soft", parts=[["jar", "edge", 2]])
    do(w, b, do="take", what="thing 2")
    assert "and the edge has" in do(w, b, do="cut", on=name, **{"with": "thing 2"})
    do(w, b, do="join", name="sharp", parts=[["iron", "edge", 3], ["iron", "rod", 1]], joins=[[0, 1]])
    do(w, b, do="take", what="thing 3")
    for _ in range(6):
        do(w, b, do="cut", on=name, which=4, **{"with": "thing 3"})
        if 4 not in w.things[1].parts:
            break
    assert 4 not in w.things[1].parts and "You took" in do(w, b, do="take", what=E, units=5, **{"from": name, "which": 0})


def test_a_thing_can_walk_and_a_thread_carries_energy_far():
    w, a, b = world()
    have(w, a, iron=5, mover=30, jar=10, wire=10, brain=5)
    do(w, a, do="join", name="x", parts=[["jar", "vessel", 4], ["mover", "lump", 25], ["iron", "rod", 1], ["wire", "thread", 9], ["brain", "lump", 5]], joins=[[0, 1], [1, 2], [0, 3], [1, 4]])
    do(w, a, do="put", what=E, units=18, to="thing 1")
    b.at = (17, 10)
    do(w, a, do="write", on="thing 1", which=4, text=f'import json\nprint(json.dumps({{"acts": [{{"do": "drive", "by": 0, "energy": 0.5, "what": "energy", "units": 5, "to": "{b.name}"}}, {{"do": "drive", "by": 2, "energy": 0.4, "on": [10, 12]}}]}}))')
    w.end_day()
    w.audit()
    assert only(w).at == (10, 12), only(w).came
    assert any(r["kind"] == "give" and r["to"] == b.name and 480 <= r["units"] < 500 for r in w.log), only(w).came


def test_what_a_being_carries_can_hold_off_an_edge():
    w, a, b = world()
    have(w, b, iron=10)
    have(w, a, iron=5, jar=5)
    do(w, a, do="join", name="x", parts=[["iron", "edge", 2]])
    do(w, a, do="take", what="thing 1")
    had = b.has[E]
    do(w, a, do="cut", on=b.name, **{"with": "thing 1"})
    assert b.has[E] < had and w.lie(b.at).has[E] == had - b.has[E]
    do(w, b, do="join", name="y", parts=[["iron", "sheet", 5]])
    do(w, b, do="take", what="thing 2")
    had = b.has[E]
    assert "did not go through" in do(w, a, do="cut", on=b.name, **{"with": "thing 1"}) and b.has[E] == had - 0


def test_lumps_stand_in_the_way_and_sheets_make_the_way_easy():
    w, a, b = world()
    have(w, a, iron=60, chalk=20)
    do(w, a, do="join", name="x", parts=[["iron", "lump", 55]])
    b.at = (10, 9)
    assert "in the way" in do(w, b, do="move", to=[10, 12])
    w2, c, _ = world()
    for y in range(11, 19):
        have(w2, c, chalk=2)
        do(w2, c, do="join", name="x", parts=[["chalk", "sheet", 2]])
        only(w2).at = (10, y)
    assert "You are at 10,18" in do(w2, c, do="move", to=[10, 18])


def test_a_thing_can_build_another_like_itself():
    w, a, _ = world()
    have(w, a, iron=9, mover=40, jar=20, brain=40)
    code = 'import json\nme=here["parts"]\nh=me["0"]["has"]\np=[[me[k]["stuff"],me[k]["shape"],me[k]["units"]//1 or 1] for k in sorted(me)]\nc=here["keeps"]\nprint(json.dumps({"keeps":c,"acts":[{"do":"join","in":0,"name":"child","parts":p,"joins":[[0,1],[1,2],[1,3]],"which":3,"text":c}] if c and len(here["things"])<1 else []}))'
    do(w, a, do="join", name="x", parts=[["jar", "vessel", 9], ["mover", "lump", 9], ["iron", "rod", 1], ["brain", "lump", 9]], joins=[[0, 1], [1, 2], [1, 3]])
    for t, n in (("jar", 9), ("mover", 9), ("iron", 1), ("brain", 9), (E, 10)):
        do(w, a, do="put", what=t, units=n, to="thing 1")
    do(w, a, do="write", on="thing 1", which=3, text=code)
    w.things[1].keeps = code
    night(w)
    assert len(w.things) == 2 and w.things[2].by == "thing 1" and w.things[2].parts[3].text == code, w.things[1].came


def test_energy_leaks_by_what_holds_it():
    w, a, _ = world()
    have(w, a, jar=5, chalk=5)
    for t in ("jar", "chalk"):
        do(w, a, do="join", name=t, parts=[[t, "vessel", 5]])
        do(w, a, do="put", what=E, units=20, to=f"thing {len(w.things)}")
    night(w)
    jar, chalk = (z.parts[0].has[E] for z in w.things.values())
    assert 1980 <= jar < 2000 and chalk < 1750


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_no_sequence_of_acts_makes_anything_from_nothing(seed):
    w, r = Deep(seed, people=16), random.Random(seed)
    code = 'import json,random\nR=random.Random(str(here["day"])+here["me"])\nn=lambda:R.randint(0,3)\nprint(json.dumps({"keeps":"x","acts":[{"do":R.choice(["drive","drive","blend","join","say"]),"by":n(),"in":n(),"energy":R.random()*2,"text":"a","on":R.choice(["ground",[R.randint(0,9),3]]+[t["name"] for t in here["things"]]+[b["name"] for b in here["beings"]]),"what":"energy","units":R.random()*9,"open":R.random()<.5,"to":R.choice(["ground",0,1,2]),"from":R.choice(["","","ground",2]),"of":{"energy":1},"parts":[],"joins":[]} for _ in range(8)]}))'
    for t in list(w.stuffs):
        w.stuffs[t].has["minds"] = 90.0
    for _ in range(12):
        for p in list(w.living()):
            for _ in range(8):
                hold = [k for k, n in p.has.items() if n > 100 and k != E] or [w.raws[0][0]]
                near = [f"thing {z.n}" for z in w.whole() if max(abs(z.at[0] - p.at[0]), abs(z.at[1] - p.at[1])) <= 2] or ["thing 1"]
                n = lambda: round(r.uniform(0.1, 6), 2)
                w.act(p.name, r.choice([
                    {"do": "move", "to": [p.at[0] + r.randint(-3, 3), p.at[1] + r.randint(-3, 3)]}, {"do": "cut", "on": "ground"}, {"do": "cut", "on": r.choice([*near, "ground"]), "with": r.choice(near)},
                    {"do": "take", "what": E, "units": 3}, {"do": "take", "what": r.choice(near)}, {"do": "put", "what": r.choice(near)}, {"do": "put", "what": r.choice([*hold, E]), "units": n(), "to": r.choice([*near, "ground"])},
                    {"do": "take", "what": r.choice([*hold, E]), "units": n(), "from": r.choice([*near, "ground"])}, {"do": "blend", "of": {t: n() for t in r.sample(hold, min(2, len(hold)))}, "heat": r.uniform(0, 18), "fuel": r.choice([*hold, ""]), "in": r.choice([*near, ""])},
                    {"do": "join", "name": "a", "parts": [[r.choice(hold), r.choice(SHAPES), n() / 3] for _ in range(4)], "joins": [[0, 1], [1, 2], [2, 3], [0, 3]]}, {"do": "join", "onto": r.choice(near), "parts": [[r.choice(hold), r.choice(SHAPES), n()]], "joins": [[0, 4]]},
                    {"do": "part", "of": r.choice(near), "which": r.randint(0, 3)}, {"do": "write", "on": r.choice(near), "which": r.randint(0, 3), "text": code}, {"do": "copy", "units": 5}, {"do": "say", "text": "x"},
                ]))  # fmt: skip
                w.audit()
            w.bring(p, E, 300)
        for p in w.living()[:5]:  # and some things that can do something, put together anyhow
            t = r.choice(list(w.stuffs))
            w.stuffs[t].has["moves"] = 80.0
            w.bring(p, t, 4000)
            p.works, p.awake = 3, True
            w.act(p.name, {"do": "join", "name": "b", "parts": [[t, "vessel", 9], [t, "lump", 9], [t, r.choice(SHAPES), 3], [t, r.choice(SHAPES), 3]], "joins": [[0, 1], [1, 2], [1, 3], [0, 3]]})
            for i, x in enumerate(({"do": "put", "what": E, "units": 9}, {"do": "write", "which": 1, "text": code})):
                w.act(p.name, x | {("to", "on")[i]: f"thing {max(w.things, default=1)}"})
        w.end_day()
    ran = [d for x in w.log if x["kind"] == "ran" for d in x["did"]]
    assert len(ran) > 100 and any(not d.startswith("not done") for d in ran)
    json.dumps(w.log)


def test_what_beings_are_told_names_no_purpose():
    w = Deep(1, people=5)
    told = (w.rules() + HOW).lower()
    for word in ("lock", "tool", "wall", "machine", "weapon", "money", "trade", "market", "road", "door", "password", "armour", "invent", "technology", "bank", "for example"):
        assert not re.search(rf"\b{word}", told), word
    for p in w.living():
        assert p.name in w.view(p.name) and "The ground under you" in w.view(p.name)


def test_what_lies_under_a_shut_sheet_is_not_shown():
    w, a, b = world()
    name = safe(w, a, PLAIN)
    do(w, a, do="join", onto=name, parts=[["iron", "sheet", 20]], joins=[[0, 4], [1, 4], [2, 4]])
    assert "glow" not in do(w, b, do="look", at=name) and "30.00" not in w.view(b.name) and "has room" not in do(w, b, do="write", on=name, which=1, text="x")
    assert "lies under" in do(w, b, do="write", on=name, which=1, text="x")


def test_what_a_mind_writes_becomes_an_act():
    w, a, b = world()
    have(w, a, iron=9, jar=9, chalk=9)
    say = {"on": "", "what": "", "units": 0, "with": "", "text": ""}
    said = lambda **x: do(w, a, **plain({**say, **x}))
    assert "is there" in said(do="join", what="iron edge 2; iron rod 1", text="x", **{"with": "0-1"})
    assert "You carry" in said(do="take", what="thing 1")
    assert "You cut" in said(do="cut", on="ground", **{"with": "thing 1"})
    assert "is there" in said(do="join", what="jar vessel 4", text="pot") and "went to" in said(do="put", what="energy", units=3, on="thing 2 part 0")
    assert "You took 1.00" in said(do="take", what="energy", units=1, on="thing 2")
    assert "It became 3.00" in said(do="blend", what="2 iron, 1 jar", units=30, on="thing 2", text="new", **{"with": "chalk"})
    assert "2: 1.00 iron rod" in said(do="join", on="thing 2", what="iron sheet 1; iron rod 1", **{"with": "0-1, 0-2"}) and len(w.things[2].parts) == 3
    assert "is now" in said(do="join", on="thing 2 part 1", what="iron", units=1)
    assert "came off" in said(do="part", on="thing 2 part 2")
    assert "1 heard" in said(do="say", on=b.name, text="hi") and "You are at 11,12" in said(do="move", on="11 12")
    assert "unclear" in act(w, a.name, {**say, "do": "join", "what": "iron edge", "text": "x"}) and "Not done" in act(w, a.name, {**say, "do": "blend", "units": 3})


def test_the_workshop_starts_with_all_in_sight():
    w = workshop(803, 12)
    assert len({p.at for p in w.living()}) > 1 and all(max(abs(p.at[0] - q.at[0]), abs(p.at[1] - q.at[1])) <= 5 for p in w.living() for q in w.living())


def test_a_small_sample_is_little_work():
    w, a, _ = world()
    have(w, a, iron=2, jar=2)
    a.works, before = 3, a.has[E]
    for i in range(1, 11):
        assert "It became 0.10" in do(w, a, do="blend", of={"iron": i / 100, "jar": (10 - i) / 100} if i < 10 else {"iron": 0.1}, heat=i)
    assert a.works == 2 and before - a.has[E] == 20
    assert "Not done" in do(w, a, do="blend", of={"iron": 0.09}, heat=1) and a.works == 2
    assert "It became 1.50" in do(w, a, do="blend", of={"iron": 1.0, "jar": 0.5}, heat=1) and a.works == 1


def test_what_the_rules_say_of_fire_is_so():
    w, a, _ = world()
    have(w, a, iron=5, jar=9, chalk=5)
    jar, chalk = w.stuffs["jar"].has, w.stuffs["chalk"].has
    do(w, a, do="join", parts=[["jar", "vessel", 2]], name="pot")
    for most, x in ((18, {}), (18 + min(10, chalk["burns"]), {"fuel": "chalk"}), (18 + min(jar["melts"], chalk["burns"]), {"fuel": "chalk", "in": "thing 1"})):
        a.works = 3
        assert "It became" in do(w, a, do="blend", of={"iron": 0.1}, heat=int(most), **x)
        assert "is as hot as that fire gets" in do(w, a, do="blend", of={"iron": 0.1}, heat=most + 2, **x)


def test_the_view_tells_loose_from_what_is_to_be_cut():
    w, a, _ = world()
    assert "to be cut out" in w.view(a.name) and "Loose on it, to be taken: nothing" in w.view(a.name)
    said = do(w, a, do="cut", on="ground")
    assert "and hold it now" in said
    t = next(k for k, n in a.has.items() if n and k != E)
    do(w, a, do="put", what=t, units=1, to="ground")
    assert f"to be taken: 1.00 {t}" in w.view(a.name) and f"to be taken: 1.00 {t}" in do(w, a, do="look", at="ground")
    assert "You took 1.00" in do(w, a, do="take", what=t, units=1)


def test_a_being_is_shown_what_it_did_and_when_its_memory_was_written():
    w, a, b = world()
    have(w, a, iron=5, chalk=5)
    assert "WHAT YOU DID AND WHAT YOU WERE GIVEN IN THE LAST 7 DAYS\nNothing." in w.view(a.name) and "written on" not in w.view(a.name)
    do(w, a, do="remember", text="I will blend iron and chalk half and half")
    said = do(w, a, do="blend", of={"iron": 0.2, "chalk": 0.8}, heat=12, name="gob")
    do(w, a, do="say", to=[b.name], text="long " * 60 + "13")
    do(w, a, do="take", what="gold", units=1)
    assert "blend" not in w.view(a.name).split("WHAT YOU DID")[1]  # what was done today is still before its eyes
    night(w)
    seen = w.view(a.name)
    assert "written on day 1)" in seen and f"Day 1: blend 0.2 iron + 0.8 chalk at heat 12: {said[:40]}" in seen
    assert "long (...)" in seen and "take 1 gold from None: Not done" in seen and "blend" not in w.view(b.name)
    for _ in range(6):
        night(w)
    assert "Day 1: blend" in w.view(a.name)  # day 8 shows days 1 to 7
    night(w)
    assert "Day 1" not in w.view(a.name) and "written on day 1)" in w.view(a.name)


def test_an_edge_in_sight_shows_its_hardness():
    w, a, b = world()
    have(w, a, iron=2)
    do(w, a, do="join", name="hh99", parts=[["iron", "edge", 1]])
    assert "1.00 iron edge, hard 60" in w.view(a.name) and "1.00 iron edge, hard 60" in w.view(b.name)


def test_nonsense_is_told_and_does_not_stop_the_world():
    w, a, _ = world()
    for x in ({"do": "blend", "of": 5}, {"do": "join", "parts": [5, None]}, {"do": "join", "parts": 7}, {"do": "say"}, {"do": "take", "what": None}, {"do": "fly" * 30}):
        assert "Not done" in do(w, a, **x)
    night(w)
    assert w.view(a.name).count("Not done") == 6


def test_what_a_being_was_given_stays_in_its_record():
    w, a, b = world()
    have(w, a, iron=3)
    do(w, a, do="put", what="iron", units=2, to=b.name, text="for the edge")
    do(w, a, do="join", name="x", parts=[["iron", "edge", 1]])
    do(w, a, do="take", what="thing 1")
    do(w, a, do="put", what="thing 1", to=b.name)
    w.view(b.name)  # it has heard of it, and tomorrow the news are gone
    night(w)
    told = w.view(b.name).split("WHAT YOU WERE GIVEN")[1].split("SINCE YOU")[0]
    assert f'{a.name} gave you 2.00 iron. "for the edge"' in told and f"{a.name} gave you thing 1 (x)" in told


def test_a_being_whose_thinking_runs_out_still_gets_its_day():
    from concurrent.futures import ThreadPoolExecutor

    w, _, _ = world()
    seen = []
    acts = {"think": "so", "acts": [{"do": "say", "on": "all", "what": "", "units": 0, "with": "", "text": "hello"}], "more": False}

    def long(payload):
        return {"content": "", "raw": "", "reasoning": "first this, then that, so I will say hello", "finish": "length", "tokens": 6000, "cost": 0.5}

    def short(payload):
        seen.append(payload)
        return {"content": json.dumps(acts), "finish": "stop", "tokens": 50, "cost": 0.1}

    minds = Thinkers.__new__(Thinkers)
    minds.ask, minds.answer, minds.usual, minds.panel = {"m": long}, {"m": short}, {"m": 1000}, ["m"]
    with ThreadPoolExecutor(2) as pool:
        one_day(w, minds, pool)
    looks = [r for r in w.log if r["kind"] == "look"]
    assert [(r["read"], r["ran_out"], r["tokens"], round(r["cost"], 2)) for r in looks] == [(True, True, 6050, 0.6)] * 2
    assert sum(r["kind"] == "say" for r in w.log) == 2 and all("so I will say hello" in p["messages"][-1]["content"] and p["seed"].endswith(":answer") for p in seen)


def test_a_larger_workshop_has_the_same_stuffs_and_laws_and_as_much_ground_for_each():
    small, large = workshop(902, 12), workshop(902, 36)
    assert {k: (s.has, s.layer) for k, s in small.stuffs.items()} == {k: (s.has, s.layer) for k, s in large.stuffs.items()}
    assert [r for _, r in small.regions] == [r for _, r in large.regions]
    for w, far in ((small, 2), (large, 4)):
        assert max(abs(c - w.size // 2) for p in w.living() for c in p.at) <= far
        assert 13 <= w.size**2 / len(w.people) <= 15 and 0.8 <= len(w.springs) / len(w.people) <= 1
    a, b = (w.law.work([(w.stuffs["fan"], 30), (w.stuffs["bom"], 70)], 10).has for w in (small, large))
    assert a == b


def test_a_blend_is_the_same_whoever_makes_it_however_written_and_in_whatever_amount():
    seen = []
    for parts in ("1 tol, 3 fan", "3 fan, 1 tol", "0.10 tol, 0.30 fan"):
        w = workshop(902, 12)
        p = w.living()[len(seen)]
        have(w, p, tol=3, fan=5)
        act(w, p.name, {"do": "blend", "on": "", "what": parts, "units": 18, "with": "", "text": "x"})
        seen.append(next(r["has"] for r in w.log if r["kind"] == "blend"))
    assert seen[0] == seen[1] == seen[2]


def test_another_law_turns_one_property_of_all_blends_and_nothing_else():
    import pickle

    w = workshop(902, 12)
    p = w.living()[0]
    have(w, p, tol=5, fan=5)
    for parts, name in (("1 tol, 3 fan", "one"), ("1 one, 1 tol", "two")):
        act(w, p.name, {"do": "blend", "on": "", "what": parts, "units": 18, "with": "", "text": name})
    assert "always in the same way" in w.rules()
    v = pickle.loads(pickle.dumps(w))  # a branch is made from a saved morning
    v.other_law("hard", "x")
    assert "always in the same way" not in v.rules() and v.rules().replace("on the heat.", "on the heat, always in the same way.", 1) == w.rules()
    for k, s in w.stuffs.items():
        assert {q: x for q, x in v.stuffs[k].has.items() if q != "hard"} == {q: x for q, x in s.has.items() if q != "hard"}
        assert (v.stuffs[k].has["hard"] == s.has["hard"]) == (not s.made)
    q = v.people[p.name]
    q.works = 1
    before = dict(v.stuffs["one"].has)
    act(v, p.name, {"do": "blend", "on": "", "what": "0.50 tol, 1.50 fan", "units": 18, "with": "", "text": "again"})  # the old recipe now gives what the old stuff has become
    assert v.log[-1]["out"] == "one" and v.stuffs["one"].has == before == v.law.work([(v.stuffs["tol"], 25), (v.stuffs["fan"], 75)], 18).has
    assert {n: (z.at, dict(z.has)) for n, z in v.people.items() if n != p.name} == {n: (z.at, dict(z.has)) for n, z in w.people.items() if n != p.name}


def test_a_mark_lasts_shows_its_hand_and_goes_where_the_thing_goes():
    import pickle

    w, a, b = world()
    have(w, a, iron=2)
    assert "no act" in do(w, a, do="mark", on="iron", text="x") and "marks:" not in w.rules()
    w.marks = True
    assert "marks:" in w.rules()
    n = len(w.things)
    assert "bears it now" in do(w, a, do="mark", on="iron", text="made by hand")
    z = w.things[n + 1]
    assert a.has["iron"] == 190 and z.weight() == 10 and z.carrier == a.name
    assert '"made by hand"' in w.view(a.name) and "made by hand" not in w.view(b.name)
    do(w, a, do="put", what=z.name, to=b.name)
    do(w, b, do="mark", on=z.name, text="seen")
    assert [(who, t) for who, _, t in w.marked(z)] == [(a.name, "made by hand"), (b.name, "seen")]
    assert "made by hand" in w.view(b.name) and "made by hand" not in w.view(a.name)
    assert "carries it" in do(w, a, do="mark", on=z.name, text="mine")  # what another carries is out of reach
    do(w, b, do="write", on=z.name, which=0, text="")  # what can be written over is another thing, and leaves the marks alone
    do(w, b, do="put", what=z.name, to="ground")
    assert f'by {a.name} on day {w.day}: "made by hand"' in do(w, a, do="look", at=z.name)
    a.at = (14, 10)
    assert "It bears 2 marks." in w.view(a.name) and "made by hand" not in w.view(a.name)
    assert "characters" in do(w, b, do="mark", on=z.name, text="x" * 201)
    assert "takes a thing" in do(w, b, do="mark", on="energy", text="x") and "takes a thing" in do(w, b, do="mark", on="iron", text="x")
    for i in range(20):
        do(w, b, do="mark", on=z.name, text=str(i))
    assert len(w.marked(z)) == 12
    v = pickle.loads(pickle.dumps(w))
    night(v)
    assert v.marked(v.things[z.n]) == w.marked(z)
    do(w, b, do="part", of=z.name, which=0)
    assert z not in w.whole() and b.has["iron"] == 10


def test_a_mark_as_a_mind_writes_it():
    assert plain({"do": "mark", "on": "0.10 tin", "what": "", "units": 0, "with": "", "text": "a"}) == {"do": "mark", "on": "tin", "text": "a"}
    assert plain({"do": "mark", "on": "thing 3", "what": "", "units": 0, "with": "", "text": "a"}) == {"do": "mark", "on": "thing 3", "text": "a"}
    assert plain({"do": "mark", "on": "", "what": "tin", "units": 0.1, "with": "", "text": "a"})["on"] == "tin"


def test_rules_kept_at_hand_read_the_same(tmp_path):
    from scripts.swarm.firms import hosted
    from scripts.swarm.native.deep_run import Look

    ask = {m: Look(m, hosted.Host(m, "here", "Here", "not stated", 2, 10), hosted.Ledger(tmp_path / "ledger.jsonl", 1), tmp_path / m.replace("/", "-"), "low") for m in ("anthropic/a", "openai/b")}
    said = {"json_schema": {"type": "object", "properties": {"x": {"type": "string"}}}, "seed": "1", "messages": [{"role": "system", "content": "rules"}, {"role": "user", "content": "morning"}]}
    a, b = (ask[m].body(said)["messages"] for m in ("anthropic/a", "openai/b"))
    assert [m["content"][0]["text"] for m in a] == [m["content"] for m in b] and b[1]["content"] == "morning"
    assert said["messages"][1]["content"] == "morning"


def test_a_sealed_spring_opens_for_what_it_takes_and_then_brings_it_every_day():
    import pickle

    w, a, b = world()
    before = w.rules(), w.view(a.name)
    w.seal([(1000, 400)], near=1, days=3)
    ((at, _),) = w.sealed.items()
    assert at not in w.springs and w.rules().replace(w.sealing(), "") == before[0] and "sealed" not in before[0]
    a.at = b.at = at
    for p in (a, b):
        have(w, p, energy=20)
    assert f"at {at[0]},{at[1]}, takes 10.00 and then brings 4.00 a day, 0.00 lies loose on it" in w.view(a.name)
    assert "Not done" in do(w, a, do="take", what="energy", units=3)
    do(w, a, do="put", what="energy", units=6, to="ground")
    night(w)
    assert at in w.sealed and w.loose[at].has["energy"] == 480  # a fifth got out
    do(w, b, do="put", what="energy", units=5.5, to="ground")
    assert "10.30 lies loose on it" in w.view(b.name)
    night(w)
    assert not w.sealed and w.loose[at].has["energy"] == 24 and w.springs[at]["left"] == 400 and "Sealed springs" not in w.view(a.name)
    assert "4.00 at" in w.view(a.name) and f"brings 4.00 each day up to day {w.day + 2}" in w.view(a.name)
    v = pickle.loads(pickle.dumps(w))
    had = []
    for _ in range(4):
        night(v)
        had.append(v.springs[at]["left"])
    assert had == [800, 1200, 1200, 1200] and "each day up to" not in v.view(a.name)
    do(w, b, do="take", what="energy", units=3)  # what lay loose goes first
    do(w, b, do="take", what="energy", units=3)
    assert w.springs[at]["left"] == 100
    w.audit()


def test_in_a_replay_only_one_being_thinks_and_only_for_its_first_looks():
    from concurrent.futures import ThreadPoolExecutor
    from types import SimpleNamespace

    from scripts.swarm.native.replay import One, lived

    w, a, b = world()
    asked = []

    def look(m, payload):
        asked.append((m, payload["seed"]))
        return {"content": json.dumps({"think": "t", "acts": [{"do": "say", "on": "all", "what": "", "units": 0, "with": "", "text": "mine"}], "more": True}), "tokens": 100}

    day = w.day
    with ThreadPoolExecutor(2) as pool:
        one_day(w, One(SimpleNamespace(usual={"x": 100}, look=look), "x", a.name, "broke:1"), pool)
    assert [m for m, _ in asked] == ["x", "x"] and all(s.startswith("broke:1:") and s.endswith(a.name) for _, s in asked) and len({s for _, s in asked}) == 2
    assert w.day == day + 1 and lived(w, a.name, day)["said"] == [{"to": "all", "text": "mine"}] * 2 and not lived(w, b.name, day)["thought"]
