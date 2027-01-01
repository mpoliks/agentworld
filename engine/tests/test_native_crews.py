"""Bodies work by the hour, and machines walk and follow orders. No model is asked."""

import json
import pickle
import re
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts.swarm.native import live, sandbox_run
from scripts.swarm.native.crews import JOBS, SHIFT, Crews, CrewsGround
from scripts.swarm.native.orders import read, told
from scripts.swarm.native.sandbox import E, No, dist


def act(do, to="", what="", units=0, text=""):
    return {"do": do, "to": to, "what": what, "units": units, "text": text}


def world(kind=CrewsGround, seed=5, people=30):
    """A world, two beings in it, and everybody else far away and with nothing to do."""
    w = kind(seed, people=people)
    w.engineer = lambda text, shares: ({k: 0.5 for k in JOBS if k in text.split()}, "")
    a, b, *rest = w.awake()
    a.at, b.at = (2, 2), (4, 2)
    for p in (a, b):  # what they begin with is out of the way
        for t in w.matter:
            w.used[t] += p.has.pop(t, 0)
    for q in rest:
        q.at = (w.size - 1, w.size - 1)
    w.sites = {k: v for k, v in w.sites.items() if dist(k, (2, 2)) > 10}
    w.of = {k: i for k, i in w.of.items() if k in w.sites}
    return w, a, b


def place(w, at, what, left=5000, deep=0):
    w.sites[at] = {"what": what, "left": left, "flow": 0, "most": max(left, 1), "deep": deep}
    if what == E:
        w.of[at] = 0


def machine(w, p, text, matter=800, energy=500):
    w.bring(p, "iron", matter)
    w.bring(p, E, 5000)
    said = w.act(p.name, act("build", "new", f"{matter / 100} iron", text=text))
    z = w.programs[len(w.programs)]
    assert said.startswith("You put in"), said
    while z.mass() < matter:
        p.until = 0
        w.act(p.name, act("build", z.name, f"{(matter - z.mass()) / 100} iron"))
    p.until = 0
    w.bring(z, E, energy)
    return z


def hours(w, n):
    w.pass_time(w.clock + n - 1)


# ---------------------------------------------------------------- orders
def test_orders_are_read_as_they_would_be_said():
    w, a, b = world()
    z = machine(w, a, "a cart to go")
    said = {
        f"go to 5 7; work until 12 copper; go to program {z.n}; give all copper to program {z.n}": ["go to 5 7", "work until copper >= 12", f"go to {z.name}", f"give all copper to {z.name}"],
        f"1. Go to (5, 7)\n2. dig copper for 6 hours\n3. go back to {b.name}\n4. give everything to {b.name.lower()}, then repeat": ["go to 5 7", "work 6 hours", f"go to {b.name}", f"give all to {b.name}"],
        f"if energy < 2: take 3 energy from program {z.n}; wait until given 3 copper, then give 1 energy to giver": [f"if energy < 2: take 3 energy from {z.name}", "wait until given 3 copper", "give 1 energy to giver"],
        f"build 6 iron, 4 stone into new like program {z.n}; stop": [f"build 6 iron, 4 stone into new like {z.name}", "stop"],
        "go to 3 3, take 2 salt from ground, and wait 3 hours": ["go to 3 3", "take 2 salt from ground", "wait 3 hours"],
    }
    for text, steps in said.items():
        assert [told(s) for s in read(w, a, text)] == steps
        assert read(w, a, "; ".join(steps)) == read(w, a, text)  # told again it means the same


@pytest.mark.parametrize("text", ["fly away", "go to Nobody", "give 5 gold to ground", "go to 99 99", "work until full", "", "; ".join(["wait"] * 21)])
def test_what_is_not_understood_is_refused_and_changes_nothing(text):
    w, a, _ = world()
    z = machine(w, a, "a cart to go")
    w.act(a.name, act("orders", z.name, text="wait"))
    before = z.orders
    said = w.do_orders(a, act("orders", z.name, text=text)) if not text else w.act(a.name, act("orders", z.name, text=text))
    if text:
        assert said.startswith("Not done") and z.orders == before
    else:
        assert z.orders is None


def test_a_machine_fetches_matter_by_itself_all_day():
    w, a, _ = world()
    place(w, (6, 2), "copper")
    z = machine(w, a, "a digger to dig and go")
    w.act(a.name, act("orders", "all", text=f"go to 6 2; work 4; go to {a.name}; give all copper to {a.name}"))
    w.end_day()
    way = next(e for e in w.log if e["kind"] == "ways")["ways"][z.name]
    assert [6, 2] in [x[1:] for x in way] and len(way) > 8
    got = next(e for e in w.log if e["kind"] == "gather" and e["by"] == z.name and e["what"] == "copper")
    gave = next(e for e in w.log if e["kind"] == "give" and e["by"] == z.name)
    assert got["times"] >= 8 and gave["to"] == a.name and gave["times"] >= 2
    assert a.has["copper"] == gave["units"] == a.brought[z.name, "copper"] > 0


def test_ten_small_ones_do_as_much_as_one_that_is_ten_times_as_big():
    def dug(n, matter):
        w, a, _ = world()
        place(w, (2, 2), "copper", left=10**6)
        some = [machine(w, a, "a digger to dig", matter) for _ in range(n)]
        w.end_day()
        return sum(z.has["copper"] for z in some)

    small, big = dug(5, 480), dug(1, 2400)
    assert abs(small - big) <= 10 and big > 300


def test_it_does_not_matter_how_many_beings_there_are():
    def day(people):
        w, a, _ = world(people=people)
        for q in w.awake()[2:]:
            q.at = (3, 3)  # all of them stand around
        place(w, (2, 2), "copper", left=10**6)
        z = machine(w, a, "a digger to dig")
        w.end_day()
        return z.has["copper"], z.mass()

    assert day(5) == day(60)


def test_what_is_heavier_goes_slower_and_takes_more():
    def way(load):
        w, a, _ = world()
        z = machine(w, a, "a cart to go", energy=5000)
        w.bring(z, "stone", load)
        w.act(a.name, act("orders", z.name, text="go to 2 17; stop"))
        hours(w, 6)
        return z.at[1] - 2, 5000 - z.has[E]

    (far, took), (near, more) = way(0), way(800)
    assert far == 9 and near == 4 and more / near > 1.5 * took / far


def test_without_energy_it_stands_still_and_says_so():
    w, a, _ = world()
    z = machine(w, a, "a cart to go", energy=3)
    w.act(a.name, act("orders", z.name, text="go to 2 12; go to 2 2"))
    hours(w, 20)
    stood = z.at
    assert "no energy" in z.trouble and z.step == 0 and stood != (2, 12)
    w.bring(z, E, 100)
    hours(w, 2)
    assert z.at != stood and not z.trouble


def test_the_record_holds_what_programs_order_and_what_each_machine_weighs():
    w, a, _ = world()
    z = machine(w, a, "a digger to dig")
    assert w.program_act(z, act("orders", "self", text="work 2; wait")) == "orders: done"
    w.end_day()
    said = [e for e in w.log if e["kind"] == "orders"][-1]
    assert (said["by"], said["to"], said["text"]) == (z.name, ["self"], "work 2 hours; wait 1 hours")
    assert [z.n, z.mass()] in next(e for e in w.log if e["kind"] == "ways")["mass"] and z.mass() < 800


def test_a_cart_without_orders_has_no_trouble_and_a_day_that_is_over_is_told_in_hours():
    w, a, _ = world()
    cart, digger = machine(w, a, "a cart to go"), machine(w, a, "a digger to dig")
    hours(w, 3)
    assert not cart.trouble and "nothing for it to work on" in digger.trouble
    a.works, a.until = 0, 24
    w.bring(a, "iron", 400)
    assert w.act(a.name, act("build", "new", "4 iron", text="a box")) == "Not done: the day is too short for that."


def test_it_takes_from_who_ordered_it_and_from_nobody_else():
    w, a, b = world()
    z = machine(w, a, "a cart to go", energy=10)
    had = b.has[E]
    w.act(a.name, act("orders", z.name, text=f"take 2 energy from {b.name}; wait"))
    hours(w, 3)
    assert b.has[E] == had and "did not give this order" in z.trouble
    w.act(a.name, act("orders", z.name, text=f"if energy < 2: take 2 energy from {a.name}; wait"))
    had = a.has[E]
    hours(w, 3)
    assert a.has[E] == had - 200 and z.has[E] == 210


def test_from_afar_it_listens_to_who_built_or_locked_it_or_knows_the_word():
    w, a, b = world()
    z = machine(w, a, "a cart to go")
    a.at = (0, 14)
    order = act("orders", z.name, text="wait")
    assert w.act(a.name, order).startswith("program")
    assert w.act(b.name, order).startswith("program")  # near by, and it is not locked
    assert w.act(a.name, act("lock", z.name, text="heron")).endswith("opens only to that word.")
    assert w.act(b.name, order).startswith("Not done")
    assert w.act(b.name, act("open", z.name, text="crane")).startswith("Not done")
    assert "until its word is changed" in w.act(b.name, act("open", z.name, text="heron"))
    b.at = (14, 0)
    w.end_day()
    assert w.act(b.name, order).startswith("program")  # and the next day too
    w.act(a.name, act("lock", "all", text="amber"))
    assert w.act(b.name, order).startswith("Not done")


def test_a_locked_store_is_open_to_the_machines_of_the_same_being_only():
    w, a, b = world()
    full, cart, thief = machine(w, a, "a box"), machine(w, a, "a cart to go"), machine(w, b, "a cart to go")
    w.bring(full, "salt", 400)
    w.act(a.name, act("lock", full.name, text="heron"))
    w.act(b.name, act("orders", thief.name, text=f"take 1 salt from {full.name}; stop"))
    w.act(a.name, act("orders", cart.name, text=f"take 1 salt from {full.name}; stop"))
    hours(w, 2)
    assert cart.has["salt"] == 100 and thief.has["salt"] == 0 and "locked" in thief.trouble


def test_something_for_something_else():
    """A machine can hand out one thing for another. Nobody is told of it."""
    w, a, b = world()
    shop = machine(w, a, "a box")
    w.bring(b, "copper", 1000)
    w.act(a.name, act("orders", shop.name, text="wait until given 3 copper; give 1 energy to giver"))
    hours(w, 2)
    had = b.has[E]
    w.act(b.name, act("give", shop.name, "copper", 2))
    hours(w, 2)
    assert b.has[E] == had
    w.act(b.name, act("give", shop.name, "copper", 4))
    hours(w, 3)
    assert b.has[E] == had + 200
    for text in (Crews(5, people=10).rules(), Crews(5, people=10).how(sandbox_run.HOW)):
        for word in ("trade", "price", "wage", "shop", "firm", "debt", "loan", "market", "profit", "hire", "contract", "money", "sell", "buy", "fleet", "crew"):
            assert not re.search(rf"\b{word}s?\b", text.lower()), word


def test_a_machine_builds_another_like_itself():
    w, a, _ = world()
    z = machine(w, a, "a fitter to build and go", energy=2000)
    w.bring(z, "iron", 800)
    w.act(a.name, act("lock", z.name, text="heron"))
    w.act(a.name, act("orders", z.name, text=f"build 8 iron into new like {z.name}; stop"))
    for _ in range(4):
        w.end_day()
    child = w.programs[len(w.programs)]
    assert child.by == z.name and child.about == z.about and child.does == z.does and child.mass() > 750
    assert child.lock == "heron" and child in w.mine(a) and [told(s) for s in child.orders] == [told(s) for s in z.orders]


def test_a_body_goes_on_with_its_orders_but_its_own_acts_come_first():
    w, a, _ = world()
    place(w, (2, 2), "copper", left=10**6)
    w.hour = 1
    w.pass_time(1)
    w.act(a.name, act("orders", "self", text="work"))
    said = w.act(a.name, act("gather", units=5))
    assert "in 5 hours" in said
    dug = a.has["copper"]
    w.pass_time(5)
    assert a.has["copper"] == dug  # its hands were busy until hour 6
    w.pass_time(8)
    assert a.has["copper"] > dug
    w.end_day()
    one = next(e for e in w.log if e["kind"] == "gather" and e["by"] == a.name and not e.get("by_orders"))
    assert (one["hour"], one["till"]) == (1, 6)


def test_hands_bring_in_a_day_about_what_three_pieces_of_work_brought():
    w, a, _ = world()
    place(w, (2, 2), "copper", left=10**6)
    a.habit = {"copper": 25}
    w.act(a.name, act("orders", "self", text="work"))
    w.end_day()
    assert SHIFT * 3 == 24 and 850 <= a.has["copper"] <= 900


def test_small_ones_that_wear_out_fall_to_pieces_and_nothing_gets_lost():
    w, a, _ = world()
    place(w, (2, 2), "copper", left=10**6)
    z = machine(w, a, "a digger to dig", matter=60)
    for _ in range(20):
        w.end_day()  # it checks every time that nothing came from nothing
    assert z.gone and z.at in w.ground


def test_orders_given_ahead_of_the_bodies_wait_for_their_hour():
    w, a, _ = world()
    z = machine(w, a, "a cart to go")
    w.act(a.name, act("orders", z.name, text="wait"))
    w.pass_time(2)
    w.hour = 5.5  # somebody else is still at hour 2
    w.act(a.name, act("orders", z.name, text="go to 2 17"))
    w.pass_time(4)
    assert z.at == (2, 2)
    w.pass_time(7)
    assert z.at != (2, 2)


# ---------------------------------------------------------------- with minds
class Minds:
    """Everybody builds one machine, gives it orders and rests."""

    def __init__(self):
        self.usual, self.ask, self.pages = {"m": 1000}, {"m": self.reply}, []

    def of(self, w, n):
        return "m"

    def reply(self, x):
        n, page = x["seed"].split(":")[3], x["messages"][-1]["content"]
        self.pages.append((n, page))
        if len(x["messages"]) > 2:
            acts = []
        elif "WHAT LISTENS TO YOU" in page:
            acts = [act("orders", "self", text="work")]
        else:
            acts = [act("build", "new", "2 iron, 2 stone", text="a walker to dig and go"), act("give", "program 7", E, 0.5), act("orders", "all", text=f"work 2; go to {n}; give all to {n}")]
        return {"content": json.dumps({"think": "", "private": "I am here.", "public": "", "acts": acts, "then": "go on" if acts else "done"}), "tokens": 100, "cost": 0}


def test_days_with_minds_and_a_world_that_can_be_put_away():
    w = Crews(905, people=20)
    w.engineer = lambda text, shares: ({"dig": 0.5, "go": 0.5}, "")
    for p in w.awake():
        w.bring(p, "iron", 300)
        w.bring(p, "stone", 300)
    minds = Minds()
    with ThreadPoolExecutor(8) as pool:
        w.one_day(w, minds, pool, whole=True)
        w.engineer = None
        w = pickle.loads(pickle.dumps(w))
        w.engineer = lambda text, shares: ({"dig": 0.5, "go": 0.5}, "")
        w.one_day(w, minds, pool, whole=True)
    assert w.day == 3 and sum(z.by in w.people for z in w.programs.values() if not z.gone) >= 18
    morning = [p for _, p in minds.pages if "WHAT LISTENS TO YOU" in p and p.startswith("DAY 2")]
    assert len(morning) >= 18 and sum("orders: 1. work 2 hours" in p for p in morning) >= 16  # the others owned a machine before
    later = [p for _, p in minds.pages if "What listens to you:" in p]
    assert later and all("hours of the day left" in p for p in later)
    assert minds.matter == w.matter and minds.jobs is JOBS
    looks = [e for e in w.log if e["kind"] == "look"]
    assert all(0 <= e["hour"] < live.DAY for e in looks)


def test_whoever_loses_an_answer_hears_the_next_morning_what_its_machines_did_on_both_days():
    w = Crews(905, people=20)
    w.engineer = lambda text, shares: ({"go": 0.5}, "")
    a = w.awake()[0]
    w.bring(a, "iron", 400)
    w.act(a.name, act("build", "new", "4 iron", text="a cart"))
    z = w.programs[len(w.programs)]
    w.bring(z, E, 3000)
    w.act(a.name, act("orders", z.name, text=f"give 1 energy to {a.name}; take 0.50 energy from {a.name}; wait 24 hours"))
    minds, lost = Minds(), []

    def reply(x, answers=minds.reply):
        day, _, n = x["seed"].split(":")[1:4]
        if n != a.name:
            return answers(x)
        if day == "2":
            lost.append(x["messages"][-1]["content"])
            return {"content": "", "tokens": 0, "cost": 0}
        minds.pages.append((n, x["messages"][-1]["content"]))
        return {"content": json.dumps({"think": "", "private": "I am here.", "public": "", "acts": [], "then": "done"}), "tokens": 100, "cost": 0}

    minds.ask["m"] = reply
    with ThreadPoolExecutor(8) as pool:
        for _ in range(3):
            w.one_day(w, minds, pool, whole=True)
    told = [p for n, p in minds.pages if n == a.name and p.startswith("DAY 3")]
    got = lambda page: (float(re.search(rf"([\d.]+) energy \({z.name}\)", page)[1]), float(re.search(rf"took ([\d.]+) energy from {a.name}", page)[1]))
    assert lost and len(told) == 1
    first, both = got(lost[0]), got(told[0])
    assert first[0] >= 1 and both[0] > first[0] and both[1] > first[1], (first, both)


def test_what_is_told_names_every_ability_and_every_act():
    w = Crews(905, people=20)
    rules, how = w.rules(), w.how(sandbox_run.HOW)
    assert all(f"  {k}: {v}" in rules for k, v in JOBS.items()) and "remember" not in JOBS
    for do in [*sandbox_run.DOES, *w.more_acts]:
        assert re.search(rf"(?:^- |\. |, |use ){do}\b", how, re.MULTILINE), do
    assert "pieces of work" not in rules + how + w.view(w.awake()[0].name)
    assert len(rules) < 14000


def test_nobody_reads_a_locked_store():
    w = Crews(905, people=20)
    w.engineer = lambda text, shares: ({"go": 0.5}, "")
    a, b, *_ = w.awake()
    b.at = a.at
    w.bring(a, "iron", 400)
    w.act(a.name, act("build", "new", "4 iron", text="a cart"))
    z = w.programs[len(w.programs)]
    w.bring(z, "salt", 777)
    assert "7.77 salt" in w.view(b.name)
    w.act(a.name, act("lock", z.name, text="heron"))
    assert "7.77 salt" not in w.view(b.name) and "7.77 salt" in w.view(a.name) and "locked" in w.view(b.name)
    with pytest.raises(No):
        w.holds(b, (z.name, "salt", ">", 1))


def test_an_idle_machine_says_what_it_lacks():
    w, a, _ = world()
    place(w, (2, 2), E, deep=5000)
    w.stores[0]["left"] = w.stores[0]["most"] // 10
    pump, oven = machine(w, a, "a pump for the deep"), machine(w, a, "an oven with fire")
    hours(w, 3)
    lies, reach = re.search(r"the energy lies ([\d.]+) deep and it reaches ([\d.]+)", pump.trouble).groups()
    assert float(lies) > float(reach) > 0
    assert "it has no coal to burn" in oven.trouble


def test_what_was_meant_is_understood_or_it_is_said_what_to_do():
    w, a, _ = world()
    place(w, (2, 2), "clay")
    assert w.act(a.name, act("move", "self", text="to 4 2")).startswith("You are at 4,2")
    assert w.act(a.name, act("move", "")) == 'Not done: say where to in "to", like "3 5", or the name of a being or a machine.'
    for to in ("ground", "here", "2,2"):
        assert '"gather"' in w.act(a.name, act("take", to, "clay", 2))
    w.act(a.name, act("orders", "self", text="take 1 clay from ground"))
    a.until = 0
    hours(w, 3)
    assert 'by "work"' in a.trouble


def test_who_gives_matter_to_a_machine_is_told_that_it_lies_in_its_store():
    w, a, _ = world(Crews)
    z, oven = machine(w, a, "a machine that helps to live"), machine(w, a, "an oven with fire")
    w.bring(a, "clay", 500)
    w.bring(a, "coal", 500)
    said = w.act(a.name, act("give", z.name.replace("program", "Machine"), "clay", 5))
    assert f"It lies in the store of {z.name}" in said and "8.00 of matter" in said and '"build"' in said
    assert z.mass() == 800 and z.has["clay"] == 500
    assert w.act(a.name, act("give", oven.name, "coal", 5)) == f"You gave {oven.name} 5.00 coal."
    assert "does not make it bigger" in w.how(sandbox_run.HOW)


def test_matter_written_where_the_name_belongs_does_not_rename_a_machine():
    w, a, _ = world()
    z = machine(w, a, "a machine to grow")
    w.bring(a, "clay", 500)
    w.act(a.name, act("build", z.name, text="1.39 clay"))
    assert z.about == "a machine to grow" and z.does == {"grow": 0.5} and z.body["clay"] == 139
    a.until = 0
    w.act(a.name, act("build", z.name, "1 clay", text="4 clay and 2 iron"))
    assert z.about == "a machine to grow" and z.body["clay"] == 239
    assert "say in" in w.act(a.name, act("build", "new", "2 clay", text="2 clay"))


@pytest.mark.parametrize("words", ["expanding shaft casing with stone", "Build all held copper into machine mass", "A PUMP for the  deep"])
def test_adding_matter_never_changes_what_a_machine_is(words):
    """On map 1650 the first two made a pump a casing, and a sun catcher nothing at all."""
    w, a, _ = world()
    z = machine(w, a, "a pump for the deep")
    w.bring(a, "stone", 500)
    said = w.act(a.name, act("build", z.name, "1 stone", text=words))
    assert z.about == "a pump for the deep" and z.does == {"deep": 0.5} and z.body["stone"] == 100
    assert ("It stays what it was" in said) == ("PUMP" not in words)


def test_what_a_machine_is_can_be_said_anew_on_purpose():
    w, a, b = world()
    z = machine(w, a, "a pump for the deep")
    had = z.mass(), a.has["iron"]
    for what in ("", "none"):
        said = w.act(a.name, act("build", z.name, what, text="an oven with fire"))
        assert z.about == "an oven with fire" and z.does == {"fire": 0.5} and (z.mass(), a.has["iron"]) == had
        assert 'Until now it was: "a pump for the deep".' in said
        w.act(a.name, act("build", z.name, what, text="a pump for the deep"))
        assert z.does == {"deep": 0.5}
    w.act(a.name, act("lock", z.name, text="heron"))
    b.at = a.at
    assert w.act(b.name, act("build", z.name, text="a toy")).startswith("Not done") and z.about == "a pump for the deep"


# ---------------------------------------------------------------- what bodies did
def its_line(page, start):
    return next(x for x in page.split("\n") if x.startswith(f"- {start}"))


def test_a_being_is_told_once_what_its_body_did():
    """On map 1650 a body emptied a pump on standing orders, and its being took the pump for broken."""
    w, a, _ = world(Crews)
    z = machine(w, a, "a pump for the deep", energy=700)
    place(w, (2, 2), "clay")
    a.has[E] = 1000
    w.view(a.name)
    w.act(a.name, act("orders", z.name, text="wait"))
    w.act(a.name, act("orders", "self", text=f"take all energy from {z.name}; work 2 hours; give 0.10 clay to {z.name}; wait 30 hours"))
    w.pass_time(w.clock + 3)
    line = its_line(w.view(a.name), "Your own body")
    took = re.search(rf"took ([\d.]+) energy from {z.name}", line)[1]
    assert float(took) > 5 and re.search(r"got [\d.]+ clay", line) and f"gave 0.10 clay to {z.name}" in line, line
    assert line.index("since you last looked") < line.index("TROUBLE") if "TROUBLE" in line else True
    assert "since you last looked" not in its_line(w.view(a.name), "Your own body")


def test_what_hands_do_in_an_answer_is_not_told_twice():
    w, a, _ = world(Crews)
    place(w, (2, 2), "clay")
    w.act(a.name, act("orders", "self", text="wait"))
    assert "You gathered" in w.act(a.name, act("gather", units=3))
    assert "since you last looked" not in its_line(w.view(a.name), "Your own body")


def test_machines_tell_what_they_did_to_whoever_they_listen_to():
    w, a, b = world(Crews)
    place(w, (2, 2), E, deep=9000)
    w.stores[0]["left"] = w.stores[0]["most"]
    pump, oven = machine(w, a, "a pump for the deep", matter=2400), machine(w, a, "an oven with fire", matter=2400)
    w.bring(pump, "salt", 500)
    w.bring(oven, "coal", 900)
    w.act(a.name, act("orders", pump.name, text=f"work 3 hours; give 0.20 energy to {b.name}; give 0.10 energy to {a.name}; wait 4 hours"))
    w.pass_time(w.clock + 5)
    page = w.view(a.name)
    up, fire = its_line(page, pump.name), its_line(page, oven.name)
    assert re.search(r"since you last looked it brought up [\d.]+ energy", up) and f"0.20 energy to {b.name}" in up and "10 energy to" not in up, up
    assert re.search(r"burnt [1-9][\d.]* coal for [\d.]+ energy", fire), fire
    assert f"0.10 energy ({pump.name})" in page  # this is told where it says what machines gave
    assert "since you last looked it" not in its_line(w.view(a.name), pump.name)
    w.act(a.name, act("lock", pump.name, text="heron"))
    assert not w.act(b.name, act("open", pump.name, text="heron")).startswith("Not done")  # who gets to know the word hears of it from now on
    assert "since you last looked it" not in its_line(w.view(b.name), pump.name)
    w.pass_time(w.clock + 5)
    assert "since you last looked it brought up" in its_line(w.view(b.name), pump.name)


def test_what_was_told_with_a_lost_answer_is_told_again():
    w, a, _ = world(Crews)
    z = machine(w, a, "a cart", energy=900)
    w.act(a.name, act("orders", z.name, text=f"give 1 energy to {a.name}; wait 30 hours"))
    w.act(a.name, act("orders", "self", text=f"take 2 energy from {z.name}; wait 30 hours"))
    w.pass_time(w.clock + 1)
    for look in (w.view, w.glance):
        page = look(a.name)
        assert "took 2.00 energy" in page and f"1.00 energy ({z.name})" in page
        w.not_read(a)
    assert "took 2.00 energy" in w.glance(a.name)
    page = w.glance(a.name)
    assert "took 2.00 energy" not in page and f"1.00 energy ({z.name})" not in page


def test_a_body_can_be_ordered_to_pick_up_all_energy_that_lies_on_the_ground():
    w, a, _ = world()
    w.bring(a, E, 900)
    w.bring(a, "clay", 300)
    had = a.has[E], a.has["clay"]
    w.hand(a, 400, E, "ground")
    w.hand(a, 200, "clay", "ground")
    w.fetch(a, None, E, "ground")
    assert a.has[E] == had[0] and w.ground[a.at].has["clay"] == 200
    w.hand(a, 400, E, "ground")
    w.fetch(a, None, None, "ground")
    assert (a.has[E], a.has["clay"]) == had


def robbers():
    w, a, b = world()
    b.at = (3, 2)
    w.hour = 9.0
    for p in (a, b):
        w.used[E] += p.has.pop(E, 0)
        w.bring(p, E, 1000)
    return w, a, b


def test_force_lands_at_once_and_the_one_who_is_struck_is_told():
    w, a, b = robbers()
    said = w.act(a.name, act("force", b.name, "take energy", 2))
    assert said == f"Your force against {b.name}: took 4.00 energy."
    assert a.has[E] == 1200 and b.has[E] == 600
    assert b.news[-1] == f"{a.name} used force against you: took 4.00 energy." and not any("force" in t for t in a.news)
    assert [(e["hour"], e["did"]) for e in w.log if e["kind"] == "blow"] == [(9.0, "took 4.00 energy")]
    w.audit()
    had = a.has[E], b.has[E]
    w.end_day()
    assert sum(e["kind"] == "blow" for e in w.log) == 1 and b.has[E] <= had[1]


def test_a_blow_takes_the_body_an_hour_and_there_is_one_in_an_hour():
    w, a, b = robbers()
    w.act(a.name, act("force", b.name, "take energy", 1))
    assert a.until == 10.0
    assert "once an hour" in w.act(a.name, act("force", b.name, "take energy", 1)) and b.has[E] == 800
    w.hour = 10.0
    assert "took 2.00" in w.act(a.name, act("force", b.name, "take energy", 1))
    a.until = 15.0
    w.hour = 11.0
    assert "busy until hour 15" in w.act(a.name, act("force", b.name, "take energy", 1))
    w.hour, a.until = 23.5, 0.0
    assert "too short" in w.act(a.name, act("force", b.name, "take energy", 1))


def test_guard_is_worn_away_by_force_and_what_goes_beyond_it_lands():
    w, a, b = robbers()
    w.act(b.name, act("guard", "self", units=3))
    assert w.act(a.name, act("force", b.name, "take energy", 2)).endswith(": nothing.") and b.guard == 100
    w.hour = 10.0
    assert "took 2.00 energy" in w.act(a.name, act("force", b.name, "take energy", 2)) and b.guard == 0


def test_who_is_held_cannot_walk_for_a_day_and_then_can():
    w, a, b = robbers()
    assert "holds it for a day" in w.act(a.name, act("force", b.name, "hold", 1))
    assert "held until hour 9 of day 2" in w.act(b.name, act("move", "4 2"))
    w.act(b.name, act("orders", "self", text="go to 6 2"))
    w.end_day()
    assert b.at == (3, 2)
    w.pass_time(8.0)
    assert b.at == (3, 2)
    w.pass_time(12.0)
    assert b.at != (3, 2)


@pytest.mark.parametrize("had", [False, True])
def test_orders_for_a_body_begin_also_when_the_others_are_behind(had):
    """On map 1650 a first order that came before everybody had got to that hour was taken down and never begun."""
    w, a, _ = world()
    w.bring(a, E, 2000)
    if had:
        w.act(a.name, act("orders", "self", text="wait 1 hour"))
    w.pass_time(5.0)
    w.hour = 8.5
    w.act(a.name, act("orders", "self", text="go to 2 6; stop"))
    w.pass_time(6.0)
    assert a.at == (2, 2)
    w.pass_time(13.0)
    assert a.at == (2, 6) and not a.later


def test_orders_that_came_too_late_for_a_day_begin_in_the_next_morning():
    w, a, _ = world()
    w.bring(a, E, 2000)
    w.hour = 20.0
    w.act(a.name, act("orders", "self", text="go to 2 6; stop"))
    a.until = 24.0
    w.end_day()
    assert a.at == (2, 2) and a.later
    w.pass_time(4.0)
    assert a.at == (2, 6)


def test_a_machine_breaks_at_once_and_leaves_its_matter():
    w, a, b = robbers()
    z = machine(w, b, "a machine to grow", matter=800, energy=0)
    w.bring(a, E, 2000)
    w.hour, a.until, z.guard = 12.0, 0.0, 0
    assert "broke 5.00" in w.act(a.name, act("force", z.name, "break", 5))
    assert z.gone and w.ground[z.at].has["iron"] >= 700
    assert next(e for e in w.log if e["kind"] == "broken")["hour"] == 12.0


class Answers:
    """Answers made up by a function of who is asked and how often it was asked before."""

    def __init__(self, answer):
        self.answer, self.usual, self.ask, self.asked = answer, {"m": 1000}, {"m": self.reply}, []

    def of(self, w, n):
        return "m"

    def reply(self, x):
        n = x["seed"].split(":")[3]
        acts, then = self.answer(n, sum(m == n for m, _ in self.asked))
        self.asked.append((n, x["messages"][-1]["content"]))
        return {"content": json.dumps({"think": "", "private": "", "public": "", "acts": acts, "then": then}), "tokens": 100, "cost": 0}


@pytest.mark.parametrize("how", ["done", "wait"])
def test_who_is_struck_answers_on_the_same_day_even_if_its_day_was_over(how):
    w, a, b = world(Crews)
    b.at = (3, 2)
    for p in (a, b):
        w.bring(p, E, 2000)

    def answer(n, k):
        if n == a.name:  # by the time it is back, the other has long been asked
            return ([act("move", ("2 8", "2 2")[k])], "go on") if k < 2 else ([act("force", b.name, "take energy", 2)], "done") if k == 2 else ([], "done")
        return ([act("force", a.name, "take energy", 2)], "done") if n == b.name and k else ([], how)

    minds = Answers(answer)
    with ThreadPoolExecutor(4) as pool:
        w.one_day(w, minds, pool)
    blows = [(e["by"], e["on"], e["hour"]) for e in w.log if e["kind"] == "blow"]
    assert [(x, y) for x, y, _ in blows] == [(a.name, b.name), (b.name, a.name)], blows
    assert blows[0][2] < blows[1][2] < blows[0][2] + 1
    page = [t for n, t in minds.asked if n == b.name][1]
    assert f"{a.name} used force against you: took 4.00 energy." in page


# ---------------------------------------------------------------- one thing after another
def told_to(w, name, kind="say"):
    return [e for e in w.log if e["kind"] == kind and name in (e["to"] if isinstance(e["to"], list) else [e["to"]])]


def test_who_is_on_foot_is_not_there_before_the_way_is_over():
    """As on map 1752: one is paid, and then robbed, hours before it has come."""
    w, a, b = world(Crews)
    b.at = (2, 9)
    for p in (a, b):
        w.bring(p, E, 2000)
    w.bring(b, "copper", 400)

    def answer(n, k):
        if n == b.name:
            return ([act("say", a.name, text="I am coming"), act("move", "2 3"), act("give", a.name, "copper", 4), act("say", a.name, text="here it is")], "done") if k == 0 else ([], "done")
        if n == a.name and k == 1:
            return [act("give", b.name, E, 8), act("force", b.name, "take copper", 2), act("say", b.name, text="where are you?")], "wait"
        return [], "wait" if n == a.name else "done"

    minds = Answers(answer)
    with ThreadPoolExecutor(4) as pool:
        w.one_day(w, minds, pool)
    way = next(e for e in w.log if e["kind"] == "move")
    assert way["till"] - way["hour"] == pytest.approx(7) and not [e for e in w.log if e["kind"] in ("blow", "force")]
    assert sorted(e["what"] for e in w.log if e["kind"] == "refused" and e["by"] == a.name) == ["force", "give"]
    gift, words = told_to(w, a.name, "give"), told_to(w, a.name)
    assert [e["hour"] for e in gift] == [way["till"]] and [e["hour"] for e in words] == [way["hour"], way["till"]]
    assert a.has["copper"] == 400 and b.at == (2, 3)
    pages = [t for n, t in minds.asked if n == a.name]
    assert len(pages) == 3 and f"{b.name} at 2,9" not in pages[2] and f"{b.name} at 2,3" in pages[2]


def test_a_way_is_gone_tile_by_tile_with_what_is_carried():
    w, a, b = world(Crews)
    z = machine(w, a, "a stove", matter=100)
    w.act(a.name, act("pick up", what=z.name))
    a.until = a.own = 0.0
    w.hour = 1.5
    said = w.act(a.name, act("move", "2 8"))
    assert a.at == (2, 2) and said.startswith("On foot to 2,8, until hour "), said
    begun, done, seen = 1.5, a.own, []
    for i in range(50):
        w.hour = begun + (done - begun) * i / 49
        assert z.at == a.at and b.at == (4, 2)
        seen.append(a.at[1])
    assert seen == sorted(seen) and set(seen) == set(range(2, 9))
    w.hour = begun + 1.5 * (done - begun) / 6  # what happened a little earlier elsewhere finds everybody where they were then
    assert a.at == z.at == (2, 3)
    w.end_day()
    assert a.at == z.at == (2, 8) and a.trip is None


def test_who_is_struck_on_the_way_is_asked_at_once_and_then_goes_on():
    w, a, b = world(Crews)
    b.at = (3, 2)
    for p in (a, b):
        w.bring(p, E, 2000)

    def answer(n, k):
        if n == b.name:
            return ([act("say", a.name, text="bye"), act("move", "3 8"), act("say", a.name, text="I am there")], "done") if k == 0 else ([act("say", a.name, text="why?")], "done")
        return ([act("force", b.name, "take energy", 2)], "done") if n == a.name and k == 1 else ([], "wait" if n == a.name else "done")

    minds = Answers(answer)
    with ThreadPoolExecutor(4) as pool:
        w.one_day(w, minds, pool)
    way, blow = (next(e for e in w.log if e["kind"] == kind) for kind in ("move", "blow"))
    asked = [e["hour"] for e in w.log if e["kind"] == "look" and e["by"] == b.name]
    assert way["hour"] < blow["hour"] < asked[1] < blow["hour"] + 1 < way["till"]
    page = [t for n, t in minds.asked if n == b.name][1]
    assert "You are on the way to 3,8 and get there at hour" in page and "Still to come, from hour" in page and "3. say" in page and f"{a.name} used force against you" in page
    assert [(e["text"], e["hour"]) for e in told_to(w, a.name)][1:] == [("I am there", way["till"]), ("why?", way["till"])] and b.at == (3, 8)


def test_orders_go_on_from_where_the_way_ended():
    w, a, _b = world(Crews)
    w.bring(a, E, 2000)
    w.act(a.name, act("move", "2 5"))
    done = a.own
    w.act(a.name, act("orders", "self", text="go to 2 9; wait 24 hours"))
    for i in range(1, 97):
        w.pass_time(i / 4)
        w.hour = i / 4
        if i / 4 < done:
            assert a.at[1] <= 5
    assert a.at == (2, 9)
    w.hour = float(int(done) + 1)
    assert a.at == (2, 9)  # the way on foot is over and does not count any more


def test_who_is_held_on_the_way_gets_no_further():
    w, a, b = world(Crews)
    b.at = (3, 2)
    for p in (a, b):
        w.bring(p, E, 2000)
    w.act(b.name, act("move", "3 8"))
    w.hour = b.trip[2] + 1.01
    at = b.at
    assert at == (3, 3) and "holds it for a day" in w.act(a.name, act("force", b.name, "hold", 3))
    assert b.trip is None and b.own == w.hour and any("no further than 3,3" in t for t in b.news)
    w.hour = 20.0
    assert b.at == at and [e["at"] for e in w.log if e["kind"] == "stopped"] == [[3, 3]]


def test_what_comes_after_work_waits_until_it_is_done_also_at_the_end_of_the_day():
    w, a, b = world(Crews)
    w.bring(a, E, 2000)
    place(w, (2, 2), "stone", 20000)

    def answer(n, k):
        return ([act("gather", units=8), act("give", b.name, "stone", 1), act("gather", units=12), act("gather", units=12), act("gather", units=12), act("say", b.name, text="enough")], "go on") if n == a.name and k == 0 else ([], "done")

    with ThreadPoolExecutor(4) as pool:
        w.one_day(w, Answers(answer), pool)
    dug = [e for e in w.log if e["kind"] == "gather" and e["by"] == a.name]
    assert told_to(w, b.name, "give")[0]["hour"] == dug[0]["till"] == dug[1]["hour"] and dug[-1]["till"] - 1e-6 <= told_to(w, b.name)[0]["hour"] <= live.DAY
    assert w.hour == 0.0 == a.own


def test_the_page_says_how_force_works():
    w = Crews(5)
    assert "Force takes effect at once" in w.rules() and "on the same day adds up" not in w.rules()
    assert "or somebody uses force against you" in w.how(sandbox_run.HOW)


# ---------------------------------------------------------------- weapons
def armed(reach=4, beings=0.5, machines=1.0, guard=0.5, good=0.6, matter=2400, at=(2, 3), kind=CrewsGround):
    """Two beings and a machine that is a weapon, next to the first."""
    w, a, b = world(kind)
    w.engineer = lambda text, shares: ({"force": good} if "weapon" in text else {}, "")
    asked = []
    w.weapon = lambda text, shares, held: (asked.append((text, shares, held)), ({"reach": reach, "beings": beings, "machines": machines, "guard": guard}, "why"))[1]
    z = machine(w, a, "a weapon", matter=matter)
    z.at = at
    return w, a, b, z, asked


def test_the_engineer_is_asked_about_weapons_only_and_once_for_each_design():
    w, a, _b, z, asked = armed()
    machine(w, a, "a stove")
    again = machine(w, a, "a weapon", matter=2400)
    assert asked == [("a weapon", {"iron": 100}, False)]
    assert w.arm(again) == w.arm(z) == {"reach": 4, "beings": 0.5, "machines": 1.0, "guard": 0.5}
    assert [e["number"] for e in w.log if e["kind"] == "weapon"] == [z.n]


def test_a_weapon_reaches_as_far_as_it_does_and_a_small_one_less_far():
    w, a, b, z, _ = armed(reach=4)
    b.at = (6, 2)
    a.until = 0
    assert w.act(a.name, act("force", b.name, "wound", 2)).startswith(f"Your force against {b.name}: cut")
    e = next(e for e in w.log if e["kind"] == "force")
    assert e["with"] == z.name and e["far"] == 4
    w, a, b, z, _ = armed(reach=4, matter=1200)  # half as big
    assert w.arm(z)["reach"] == 3
    b.at, a.until = (6, 2), 0
    before = a.has[E]
    assert "reaches that far" in w.act(a.name, act("force", b.name, "wound", 2))
    assert a.has[E] == before and not [e for e in w.log if e["kind"] in ("force", "blow")]


@pytest.mark.parametrize("aim", ["take energy", "hold"])
def test_from_afar_nothing_is_taken_and_nobody_is_held(aim):
    w, a, b, _z, _ = armed()
    b.at, a.until = (5, 2), 0
    assert "within 1 tile" in w.act(a.name, act("force", b.name, aim, 2))


def test_what_a_weapon_is_good_against_decides_how_much_it_adds():
    w, a, b, _z, _ = armed(good=0.6, beings=0.5, machines=1.0)
    b.at = (3, 2)
    w.bring(b, E, 5000)
    a.until, had = 0, b.has[E]
    w.act(a.name, act("force", b.name, "take energy", 2))
    assert had - b.has[E] == 2 * 260  # 2.00 and 30% more
    y = machine(w, b, "a stove")
    y.at, a.until, a.struck = (3, 3), 0, -1
    w.act(a.name, act("force", y.name, "break", 2))
    assert y.whole == 500 - 320


def test_a_weapon_good_against_guard_wears_it_away_faster():
    for guard, left in ((0.0, 100), (1.0, 0)):
        w, a, b, _z, _ = armed(good=1.0, beings=0.0, guard=guard, machines=1.0)
        b.at, b.guard, a.until = (3, 2), 300, 0
        w.bring(b, E, 1000)
        had = b.has[E]
        w.act(a.name, act("force", b.name, "take energy", 2))
        assert b.guard == left
        assert had - b.has[E] == (0 if left else 2 * 50)  # 2.00 does 4.00 against the guard of 3.00, and a quarter of the 2.00 is left


def test_without_a_weapon_and_without_an_answer_force_is_as_it_was():
    w, _a, _b, z, _ = armed()
    w.arms.clear()
    assert w.arm(z) == {"reach": 1, "beings": 1.0, "machines": 1.0, "guard": 1.0}
    for n, guard, more in ((200, 0, 0), (200, 150, 0), (200, 200, 0.5), (200, 500, 1), (137, 61, 0.37)):
        whole = round(n * (1 + more))
        assert w.hit(n, guard, more, w.arm(z), "beings") == (pytest.approx(max(0, whole - guard), abs=1), min(guard, whole))


def test_the_best_weapon_at_hand_is_used_and_one_that_adds_nothing_is_not():
    w, a, b, _z, _ = armed(beings=0.0, machines=1.0)
    b.at, a.until = (3, 2), 0
    w.bring(b, E, 1000)
    w.act(a.name, act("force", b.name, "take energy", 1))
    assert "with" not in next(e for e in w.log if e["kind"] == "force")


def test_a_thing_to_hold_can_be_a_weapon_too():
    w, a, b = world()
    asked = []
    w.judge = lambda name, text, parts: {"helps": "force", "good": 10, "why": ""}
    w.weapon = lambda text, shares, held: (asked.append((text, shares, held)), ({"reach": 3, "beings": 1.0, "machines": 0.2, "guard": 0.3}, ""))[1]
    for t in ("fibre", "iron"):
        w.bring(a, t, 1000)
    w.bring(a, E, 1000)
    said = w.act(a.name, act("make", "3 fibre, 1 iron", "bow", 1, "a bow with iron arrows"))
    assert asked == [("a bow with iron arrows", {"fibre": 75, "iron": 25}, True)]
    assert "better at: force (reaches 3 tiles; 50% against beings, 10% against machines, 15% against guard)" in said
    b.at, a.until = (5, 2), 0
    assert "cut" in w.act(a.name, act("force", b.name, "wound", 1))
    assert next(e for e in w.log if e["kind"] == "force")["with"] == "bow"


def test_when_nobody_can_tell_how_a_weapon_works_it_is_asked_again_in_the_night():
    w, _a, _b, z, _ = armed()
    w.arms.clear()

    def nobody(*_):
        raise No("no")

    w.weapon = nobody
    w.judged(z)
    assert z.asked_again and z.does["force"] and w.arm(z)["reach"] == 1
    w.weapon = lambda *_: ({"reach": 3, "beings": 1.0, "machines": 1.0, "guard": 1.0}, "")
    w.end_day()
    assert not z.asked_again and w.arm(z)["reach"] == 3


def test_what_is_told_of_a_weapon():
    w, _a, _b, z, _ = armed(kind=Crews)
    assert "force 60% (reaches 4 tiles; 30% against beings, 60% against machines, 30% against guard)" in w.frame(z)
    rules = Crews(5).rules()
    assert "or further with a weapon that reaches further" in rules and "to take or to hold you have to be within 1 tile" in rules
    assert not [word for word in ("catapult", "cannon", "bow", "spear", "club") if re.search(rf"\b{word}\b", rules)]


def test_the_answers_of_the_engineer_about_weapons():
    from scripts.swarm.native import weapons

    said = lambda **k: {"content": json.dumps({"reach": 9, "beings": 4, "machines": 8, "guard": 12, "why": "x"} | k)}
    one = weapons.ask_about(lambda payload: said(), "a thing", {"iron": 100}, False)
    assert one == ({"reach": 4, "beings": 0.4, "machines": 0.8, "guard": 1.0}, "x")
    assert weapons.middle([one, one, one])[0] == {"reach": 4, "beings": 0.4, "machines": 0.8, "guard": 1.0}
    low = ({"reach": 2, "beings": 0.0, "machines": 0.2, "guard": 0.1}, "y")
    assert weapons.middle([low, low, one])[0] == {"reach": 2, "beings": 0.0, "machines": 1.0, "guard": 0.5}
    with pytest.raises(No):
        weapons.ask_about(lambda payload: {"content": "no"}, "a thing", {"iron": 100}, False)
    assert weapons.test(lambda payload: said(reach=1))["passed"] is False
