import json
import random
from collections import Counter

import pytest

from scripts.swarm.native import things_run as run
from scripts.swarm.native.things import RAW, START, Things
from scripts.swarm.native.world import No


def two(**more):
    w = Things(3, people=4, **more)
    a, b, *rest = w.people.values()
    for p in rest:
        p.at = (6, 6) if a.at[0] < 3 else (0, 0)
    a.at = b.at = w.sites[1].at
    return w, a, b


def items(**k):
    return [{"what": n.replace("_", " "), "units": u} for n, u in k.items()]


def join(w, p, a, b, units, name=""):
    w.act(p.name, {"compose": [{"a": a, "b": b, "units": units, "name": name}]})


def test_start_is_equal_and_ground_is_not():
    w = Things(1)
    assert all(p.has == Counter({r: START for r in RAW} | {"cell": 300}) for p in w.people.values())
    assert sorted(Counter(w.quarter(p.at) for p in w.people.values()).values()) == [3, 3, 3, 3]
    for q in range(4):
        assert len({s.kind for s in w.sites.values() if w.quarter(s.at) == q}) == 1
    assert {n for n, _ in w.law.values()} == set(RAW)


@pytest.mark.parametrize("seed", range(5))
def test_every_law_is_known_to_someone(seed):
    w = Things(seed)
    pages = " ".join(p.pages["what I know"] for p in w.people.values())
    assert all(w.law_text(k) in pages for k in w.law if k[0] != k[1])


def test_joining_takes_a_night_and_the_first_maker_names_it():
    w, a, b = two()
    join(w, a, "amber", "dun", 5, "Glow")
    assert a.has["glow"] == 0 and a.has["amber"] <= START - 500
    w.end_day()
    assert a.has["glow"] == 500 and w.types["glow"]["by"] == a.name and w.types["glow"]["level"] == 1
    join(w, b, "dun", "amber", 2, "mine")
    w.end_day()
    assert "mine" not in w.types and b.has["glow"] == 200


def test_unlike_parts_gain_and_depth_ends():
    w, a, _ = two()
    n, s, _ = w.outcome("amber", "blue")
    assert s == pytest.approx(2 * w.law["amber", "blue"][1], rel=0.31) and n == w.law["amber", "blue"][0]
    t = "amber"
    for i in range(6):
        w.add(a, "blue", 1000)
        w.add(a, t, 1000)
        try:
            t, _ = w.compose(a, t, "blue", 100, f"x{i}", a.name)
        except No:
            break
    assert i == 5
    a.coming = []


def test_needs_use_the_right_nature_first_and_leave_saved_things():
    w, a, _ = two()
    w.act(a.name, {"save": ["dun"], "talk": [{"to": "all", "text": "x" * 500}]})
    assert a.has["dun"] == START and sum(START - a.has[r] for r in RAW) == 250  # 0.50 at a fifth
    w.act(a.name, {"save": [], "talk": [{"to": "all", "text": "x" * 500}]})
    assert a.save == [] and a.has["dun"] == START - 50
    w.act(a.name, {"save": ["amber", "chalk"]})
    w.act(a.name, {"save": ["chalk", "not made yet"]})
    assert a.save == ["chalk", "not made yet"]


def test_a_recipe_is_seen_only_by_taking_apart():
    w, a, b = two()
    join(w, a, "amber", "blue", 5, "glow")
    w.end_day()
    w.act(a.name, {"give": [{"to": b.name, "things": items(glow=2)}]})
    assert "amber joined with blue" not in w.view(b.name) and "glow (" in w.view(b.name)
    w.act(b.name, {"open": ["glow"]})
    assert "amber joined with blue" in w.view(b.name) and b.has["glow"] == 100


def test_trade_moves_any_thing_both_ways_or_not_at_all():
    w, a, b = two()
    w.act(a.name, {"slips": [{"text": "I owe the bearer 2 glow.", "units": 5}], "offers": [{"to": "anyone", "give": items(slip_1=3, cell=1), "want": items(amber=2), "times": 9, "note": ""}]})
    w.end_day()
    had = b.has["amber"]
    w.act(b.name, {"answers": [1]})
    assert b.has["slip 1"] == 300 and b.has["cell"] == 400 and b.has["amber"] == had - 200
    w.act(b.name, {"answers": [1]})
    assert [r["kind"] for r in w.log].count("broken") == 1 and b.has["amber"] == had - 200
    w.audit()


def test_guard_force_sleep_and_waking():
    w, a, b = two()
    w.act(a.name, {"guard": [{"where": "site", "strength": 5, "allow": []}, {"where": "self", "strength": 1, "allow": []}]})
    w.act(b.name, {"work": 3})
    w.end_day()
    assert not [r for r in w.log if r["kind"] == "shift" and r["by"] == b.name]
    before = w.power(a)
    w.act(b.name, {"force": [{"against": a.name, "spend": 4}]})
    assert before - w.power(a) == pytest.approx(2 * (400 - 95), abs=2)
    for r in RAW:
        w.add(a, r, -a.has[r])
    w.end_day()
    assert not a.awake and not a.pages
    w.act(b.name, {"give": [{"to": a.name, "things": items(amber=4)}]})
    w.end_day()
    assert a.awake


def test_machine_joins_draws_and_gives_within_its_bounds():
    w, a, b = two()
    w.act(a.name, {"machines": ["Join amber and blue, give it to whoever linked amber."]})
    w.act(a.name, {"give": [{"to": "machine 1", "things": items(blue=5)}]})
    w.act(b.name, {"links": [{"machine": 1, "what": "amber", "most_a_day": 2}]})
    act = lambda do, to="", text="", **k: {"machine": 1, "do": do, "to": to, "things": items(**k), "text": text, "why": ""}
    w.keeper = lambda w, on: [act("draw", b.name, amber=9), act("draw", b.name, amber=9), act("join", text="brew", amber=2, blue=2), act("join", text="more", amber=1, blue=1), act("give", b.name, blue=99), act("write", b.name, "worth one brew", slip=3)]
    w.end_day()
    m = w.machines[1]
    assert m.has["brew"] == 200 and m.has["amber"] == 0 and b.has["slip 1"] == 300
    assert [r["kind"] for r in w.log].count("machine could not") == 3


def test_copies_and_becoming_one():
    w, a, b = two(most=5)
    w.act(a.name, {"copy": {"things": items(amber=4, cell=1)}})
    w.end_day()
    c = next(p for p in w.people.values() if p.parent == a.name)
    assert c.awake and c.has["cell"] == 100
    w.act(b.name, {"become": a.name})
    w.act(a.name, {"become": b.name})
    assert b.gone and a.has["cell"] == 500
    w.audit()


def wild(seed):
    r = random.Random(seed)
    w = Things(seed)
    folk = list(w.people)

    def ask(payload):
        user = payload["messages"][1]["content"]
        names = [x for x in ("all", "board", "machine 1", *folk) if r.random() < 0.3] or ["all"]
        s = lambda: [{"what": r.choice([*w.types, "cell", "slip 1", "slip 2", "wind"]), "units": r.choice((0, 0.5, 2, -3))} for _ in range(r.randrange(3))]
        said = {"thoughts": "", "talk": [{"to": r.choice(names), "text": "hello " * r.randrange(40)}], "work": r.randrange(4), "compose": [{"a": r.choice(list(w.types)), "b": r.choice(list(w.types)), "units": r.randrange(9), "name": r.choice(["", "x", "Red Tea", "slip"])}],
                "open": [r.choice(list(w.types))] * r.randrange(2), "save": [r.choice(list(w.types))] * r.randrange(2), "offers": [{"to": r.choice(names), "give": s(), "want": s(), "times": 3, "note": ""}], "answers": [int(x.split()[0]) for x in user.split("- offer ")[1:3]],
                "withdraw": [r.randrange(9)], "give": [{"to": r.choice(names), "things": s()}], "slips": [{"text": f"note {r.randrange(5)}", "units": 3}] * r.randrange(2), "guard": [{"where": r.choice(("self", "site")), "strength": r.randrange(-1, 3), "allow": names}],
                "force": [{"against": r.choice([*names, "site"]), "spend": r.randrange(3)}], "machines": ["pay all"] * (r.random() < 0.05), "links": [{"machine": 1, "what": r.choice(RAW), "most_a_day": r.randrange(3)}], "make_cells": int(r.random() < 0.1),
                "copy": {"things": s()}, "become": r.choice(["", "", *names]), "heir": r.choice(names), "read_first": names, "move": f"{r.randrange(7)} {r.randrange(7)}" * r.randrange(2), "memory": [{"page": r.choice("ab"), "text": "z" * r.randrange(900)}]}  # fmt: skip
        return {"content": json.dumps(said) if r.random() > 0.03 else "", "tokens": 500}

    w.keeper = lambda w, on: [{"machine": n, "do": d, "to": folk[0], "things": [{"what": "amber", "units": 1}], "text": "t", "why": ""} for n in on for d in ("give", "draw", "join", "write", "say", "admit", "remember")]
    return w, ask


@pytest.mark.parametrize("seed", range(6))
def test_anything_goes_and_the_sums_hold(seed):
    w, ask = wild(seed)
    model = {n: "m" for n in w.people}
    run.play(w, model, 30, {"m": ask}, workers=1)
    assert w.day > 4 and len(w.living()) <= w.most
    json.dumps(run.state(w, model))


def test_the_rules_name_no_institutions():
    text = (Things(1).rules() + run.HOW).lower()
    for word in ("money", "market", "bank", "debt", "loan", "currency", "court", "wage", "tax", "firm", "share", "contract", "government", "price", "trade", "sell", "buy", "goods"):
        assert word not in text.split() and f" {word}s" not in text, word
