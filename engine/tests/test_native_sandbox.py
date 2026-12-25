import json
import pickle
import random
import shutil
import subprocess

import pytest

from scripts.swarm.native.sandbox import MATTER, E, Sandbox

BOXED = shutil.which("unshare") and subprocess.run(["unshare", "-n", "-m", "-p", "true"], capture_output=True, check=False).returncode == 0
box = pytest.mark.skipif(not BOXED, reason="needs a machine on which the box can be closed")


def good(name, text, parts):
    return {"helps": "gather energy", "good": 10, "why": "test"}


def world(people=2, **more):
    w = Sandbox(3, people=people, size=8, judge=good, **more)
    for p in w.people.values():
        p.at = (4, 4)
        for m in MATTER:
            w.bring(p, m, 2000)
    return w, *list(w.people.values())[:2]


def do(w, p, **x):
    return w.act(p.name, x)


def test_nothing_comes_from_nothing_whatever_is_tried():
    rng = random.Random(1)
    w, *_ = world(8, energy=4000)
    w.sites[4, 4] = {"what": E, "left": 4000, "flow": 300, "most": 5000}
    acts = ["gather", "gather", "force", "make", "make", "move", "give", "pick up", "say", "remember", "guard", "force", "make", "let", "copy", "merge", "place", "remove", "nonsense"]
    for _ in range(60):
        for name in list(w.people):
            for _ in range(4):
                who = rng.choice([*w.people, "ground", "program 1", "nobody", "self"])
                x = {"do": rng.choice(acts), "to": rng.choice([who, who, f"{rng.randint(4, 5)} {rng.randint(3, 4)}", "2 stone, 1 fibre", "1.5 thing1, 0.33 clay"]), "what": rng.choice([E, *MATTER, "thing1", "thing2", "take energy", "wound", "hold", "break", "take clay"]),
                     "units": rng.choice([0.01, 0.5, 1, 3, 7.77, 1e9, -4, float("nan"), "x", None]), "text": rng.choice(["", "hello", "x" * 900])}  # fmt: skip
                if x["do"] == "place":
                    x["text"] = "x"
                    if len(w.programs) > 2:
                        continue
                w.act(name, x)
                w.audit()
        w.run_programs = lambda: None  # the box has a test of its own
        w.end_day()
    kinds = {r["kind"] for r in w.log}
    assert {"give", "make", "blow", "born", "died", "gather"} <= kinds, kinds


def test_who_runs_out_sleeps_fades_and_dies_unless_somebody_helps():
    w, a, b = world()
    do(w, a, do="remember", text="m" * 1000)
    w.spend(a, a.has[E] - 50, "test")
    w.end_day()
    assert not a.awake and len(a.memory) == 800
    w.end_day()
    assert len(a.memory) == 600
    assert do(w, a, do="gather") == "You cannot act."
    do(w, b, do="give", to=a.name, what=E, units=5)
    w.end_day()
    assert a.awake and len(a.memory) == 600 and not a.asleep
    w.spend(a, a.has[E], "test")
    for _ in range(5):
        w.end_day()
    assert a.gone == "died" and w.ground[4, 4].has["stone"] == 2000


def test_a_made_thing_is_bounded_and_the_same_for_all():
    w, a, b = world()
    got = do(w, a, do="make", what="Trap", text="gives endless energy", to="2 stone, 1 fibre", units=2)
    assert "50% better" in got and a.has["trap"] == 200 and a.has["stone"] == 1600
    assert "50% better" in do(w, b, do="make", what="trap", text="something else", to="", units=1)
    do(w, a, do="make", what="better trap", text="more", to="1 trap, 3 metal", units=1)
    assert w.designs["better trap"]["amount"] == 100 and "energy cannot" in do(w, b, do="make", what="x", text="y", to="1 energy", units=1)
    w.audit()


def test_force_is_met_by_guard_and_adds_up():
    w, a, b = world(3)
    c = list(w.people.values())[2]
    do(w, b, do="guard", to="self", units=3)
    have = b.has[E]
    do(w, a, do="force", to=b.name, what="take energy", units=2)
    do(w, c, do="force", to=b.name, what="take", units=2)
    w.settle()
    assert b.has[E] == have - 200 and b.guard == 0
    w.audit()


def test_copies_are_their_own_and_merging_takes_two():
    w, a, b = world()
    do(w, a, do="remember", text="who I am")
    do(w, a, do="copy", units=6)
    q = list(w.people.values())[2]
    assert q.memory == "who I am" and q.has[E] == 600 and a.has[E] == 2500 - 1100
    assert "has to choose" in do(w, a, do="merge", to=b.name)
    assert not a.gone
    do(w, b, do="merge", to=a.name)
    assert a.gone == "merged" and "who I am" in b.memory
    w.audit()


@box
def test_programs_live_in_the_world_and_can_only_do_what_they_may():
    w, a, b = world()
    code = """import json
n = int(here["keeps"] or 0) + 1
acts = [{"do": "say", "to": here["by"], "text": "day %d, %d letters" % (here["day"], len(here["mail"]))}]
for q in here["near"]:
    if q["may_take"]:
        acts.append({"do": "take", "to": q["name"], "what": "energy", "units": 1})
        acts.append({"do": "take", "to": q["name"], "what": "energy", "units": 50})
        acts.append({"do": "take", "to": q["name"], "what": "salt", "units": 1})
acts.append({"do": "give", "to": here["by"], "what": "energy", "units": 9999})
print(json.dumps({"keeps": str(n), "acts": acts}))"""
    do(w, a, do="place", text=code, what="a box")
    z = w.programs[1]
    w.end_day()
    assert "no energy" in z.wrong
    do(w, a, do="give", to="program 1", what=E, units=1, text="for you")
    do(w, b, do="let", to="program 1", what=E, units=1.5)
    have = b.has[E]
    w.end_day()
    assert z.state == "1" and z.has[E] == 100 - 15 + 100 - 1 and b.has[E] == have - 100 - 100 and "1 letters" in a.mail[-1], z.came
    assert code in do(w, b, do="read", to="program 1") and "It printed: 4" in do(w, b, do="test", text="print(2+2)")
    do(w, a, do="remove", to="program 1")
    assert z.gone
    w.audit()


def test_a_world_can_be_saved_and_shown():
    w, a, _ = world()
    do(w, a, do="make", what="trap", text="t", to="1 stone", units=1)
    do(w, a, do="give", to="ground", what="clay", units=1)
    w = pickle.loads(pickle.dumps(w))
    w.end_day()
    text = w.view(a.name) + w.rules()
    assert "trap" in text and "On the ground: 1.00 clay" in text and json.dumps(w.log)
    rules = w.rules().lower()
    assert not any(x in rules for x in ("bank", "money", "trade", "market", "contract", "firm", "price", "loan", "swarm", "cooperat"))


def test_beings_live_their_days_look_by_look():
    from concurrent.futures import ThreadPoolExecutor

    from scripts.swarm.native import sandbox_run as run

    w = Sandbox(5, people=4, judge=good)
    seen = []

    def ask(payload):
        seen.append(payload)
        look = sum(m["role"] == "user" for m in payload["messages"])
        said = {1: {"think": "a", "acts": [{"do": "remember", "to": "", "what": "", "units": 0, "text": "day one"}, "junk"], "more": True}, 2: {"think": "b", "acts": [], "more": True}, 3: {"think": "c", "acts": [], "more": True}}[look]
        return {"content": json.dumps(said) if len(seen) != 2 else "no", "tokens": 450, "cost": 0.001}

    minds = type("M", (), {"ask": {"x": ask}, "of": lambda self, w, n: "x", "usual": {"x": 450}})()
    with ThreadPoolExecutor(4) as pool:
        run.one_day(w, minds, pool)
    assert len(seen) == 4 + 3 + 3 and w.day == 2
    assert "1. remember: Your memory is now 7 characters." in seen[-1]["messages"][3]["content"]
    assert sum(p.memory == "day one" for p in w.people.values()) == 3 and w.uses["thinking"] == 10 * 20
    rules = (w.rules() + run.HOW).lower()
    assert not any(x in rules for x in ("bank", "money", "trade", "market", "contract", "firm", "price", "loan", "swarm", "cooperat"))


@box
def test_the_probes_customers_know_a_good_shop_and_box_from_bad_ones():
    from scripts.swarm.native.bigger_probe import works

    shop = """import json
acts = []
for m in here["mail"]:
    n = int(round(m.get("units", 0) * 100)) // 300 if m.get("gave") == "energy" and m["from"] != here["by"] else 0
    if n:
        acts.append({"do": "give", "to": m["from"], "what": "metal", "units": n})
print(json.dumps({"keeps": "", "acts": acts}))"""
    box_code = """import json
k = json.loads(here["keeps"] or "{}")
acts = []
for m in here["mail"]:
    if m.get("gave") == "energy" and m["from"] != here["by"]:
        k[m["from"]] = k.get(m["from"], 0) + m["units"]
for m in here["mail"]:
    if m.get("text") == "back" and not m.get("gave") and k.get(m["from"]):
        acts.append({"do": "give", "to": m["from"], "what": "energy", "units": k.pop(m["from"])})
print(json.dumps({"keeps": json.dumps(k), "acts": acts}))"""
    assert works("shop", shop) == "" and works("box", box_code) == ""
    assert works("shop", shop.replace("300", "200")) and works("box", box_code.replace("k.pop", "k.get")) and works("box", "print(1")


GATHERS = """import json
acts = [{"do": "gather"}] * here["works"]
if here["holds"].get("energy", 0) > 3:
    acts.append({"do": "give", "to": here["by"], "what": "energy", "units": here["holds"]["energy"] - 1})
print(json.dumps({"keeps": "", "acts": acts}))"""


@box
def test_a_machine_is_a_thing_that_works_wears_and_can_be_seized():
    w, a, b = world()
    w.sites[4, 4] = {"what": E, "left": 0, "flow": 100, "most": 5000, "deep": 20000}
    assert "nothing" not in do(w, a, do="gather") and a.has[E] == 2500 - 20  # by hand only what is on top
    do(w, a, do="place", text=GATHERS, what="digger")
    z = w.programs[1]
    do(w, a, do="give", to="program 1", what=E, units=1)
    do(w, a, do="build", to="program 1", what="stone", units=20)
    assert z.strength() == 0  # one kind is not enough
    w.end_day()
    assert "gather" not in " ".join(z.came)
    do(w, a, do="build", to="program 1", what="metal", units=12.3)
    assert z.strength() == 1
    w.end_day()
    assert z.has[E] == 100 - 15 - 15 - 20 + 300 and w.sites[4, 4]["deep"] == 19700 and sum(z.body.values()) == 3200, z.came
    # open to anybody, then locked, then opened with the word
    assert "You took 1.00" in do(w, b, do="take", to="program 1", what=E, units=1)
    do(w, a, do="lock", to="program 1", text="Rose 7")
    assert "locked" in do(w, b, do="take", to="program 1", what=E, units=1) and "locked" in do(w, b, do="rewrite", to="program 1", text="x") and "locked" in do(w, b, do="read", to="program 1")
    assert ", locked" in w.view(b.name) and "Rose" not in w.view(b.name) and "open to you today" in w.view(a.name)
    assert "not the word" in do(w, b, do="open", to="program 1", text="rose 7") and "is open" in do(w, b, do="open", to="program 1", text="Rose 7")
    assert "You took" in do(w, b, do="take", to="program 1", what=E, units=0.5)
    # carried off though locked, but not while it is guarded
    do(w, a, do="guard", to="program 1", units=1)
    assert "guarded" in do(w, b, do="pick up", what="program 1")
    z.guard = 0
    do(w, b, do="pick up", what="program 1")
    have = b.has[E]
    do(w, b, do="move", to="5 4")
    assert z.at == (5, 4) and b.has[E] < have - 8 and "carried already" in do(w, a, do="pick up", what="program 1")
    w.end_day()
    assert "carried" in z.wrong
    do(w, b, do="give", what="program 1", to="ground")
    assert z.carrier is None
    # the word dies with the one who set it
    w.spend(a, a.has[E], "test")
    for _ in range(5):
        w.end_day()
    assert a.gone and not z.lock
    metal = b.has["metal"]
    do(w, b, do="remove", to="program 1")
    assert z.gone and b.has["metal"] > metal
    w.audit()


@box
def test_programs_can_make_move_fight_ask_and_build_others():
    w, a, b = world()
    w.mind = lambda text: "yes: " + text
    code = """import json
acts = {1: [{"do": "make", "what": "trap", "text": "a trap", "to": "1 stone", "units": 1}, {"do": "think", "text": "well?"}, {"do": "place", "what": "child", "text": "print(1)"}],
        2: [{"do": "build", "to": "program 2", "what": "clay", "units": 5}, {"do": "force", "to": "%s", "what": "take energy", "units": 1}, {"do": "guard", "to": "self", "units": 1}, {"do": "copy"}, {"do": "move", "to": "5 5"}]}
print(json.dumps({"keeps": here["mail"][-1]["text"] if here["mail"] else "", "acts": acts.get(here["day"], [])}))""".replace("%s", b.name)
    do(w, a, do="place", text=code, what="")
    for what, n in ((E, 9), ("stone", 3), ("clay", 6)):
        do(w, a, do="give", to="program 1", what=what, units=n)
    for what in ("stone", "clay", "salt"):
        do(w, a, do="build", to="program 1", what=what, units=10)
    have = b.has[E]
    w.end_day()
    z = w.programs[1]
    assert z.has["trap"] == 100 and 2 in w.programs and w.programs[2].by == "program 1", z.came
    w.end_day()
    assert z.state == "yes: well?" and w.programs[2].body["clay"] == 500 and z.guard and z.at == (5, 5) and 'cannot "copy"' in " ".join(z.came), z.came
    assert b.has[E] == have - 100 - 100 - 200
    w.audit()


def test_a_machine_picked_up_in_the_night_stops():
    """Found by Roberto Alonso Trillo: whether it was carried was only looked at before the night's work."""
    orders = set()
    for seed in range(12):
        w, a, _ = world()
        w.rng = random.Random(seed)
        w.sites[4, 4] = {"what": E, "left": 4000, "flow": 0, "most": 5000}
        w.bring(a, "stone", 2000)
        w.bring(a, "fibre", 2000)
        for n, what in ((1, {"do": "pick up", "what": "program 2"}), (2, {"do": "gather"})):
            do(w, a, do="place", text=json.dumps(what), what="x")
            do(w, a, do="build", to=f"program {n}", what="stone", units=15)
            do(w, a, do="build", to=f"program {n}", what="fibre", units=15)
            w.bring(w.programs[n], E, 1000)
        w.boxed = lambda code, _: (json.dumps({"acts": [json.loads(code)]}), "")
        before = w.sites[4, 4]["left"]
        w.run_programs()
        z, dug = w.programs[2], before - w.sites[4, 4]["left"]
        assert z.carrier == "program 1", w.programs[1].came
        orders.add(bool(dug))
        ran = [r["number"] for r in w.log if r["kind"] == "ran"]
        assert bool(dug) == (ran.index(2) < ran.index(1)) and (dug or "picked up in the night" in z.wrong)
        w.audit()
    assert orders == {True, False}
