import json
import random

import pytest

from scripts.swarm.native import run
from scripts.swarm.native.world import CELL, World, dist


def two(**more):
    w = World(3, people=2, size=5, sites=4, **more)
    a, b = w.people.values()
    a.at = b.at = w.sites[1].at
    return w, a, b


def nothing():
    return {}


def test_same_seed_same_world_on_unequal_ground():
    a, b = World(1), World(1)
    assert [p.at for p in a.people.values()] == [p.at for p in b.people.values()]
    assert len({s.rich for s in a.sites.values()}) > 5
    assert len({(p.charge, p.cells) for p in a.people.values()}) == 1


def test_exact_setting_gives_most_and_opens_the_site():
    w, a, _ = two()
    s, best = w.sites[1], w.best(w.sites[1])
    slots, cells, before = s.slots, a.cells, len(w.sites)
    w.act(a.name, {"work": [" ".join(map(str, best))]})
    w.end_day()
    got = next(r for r in w.log if r["kind"] == "shift")
    assert got["off"] == 0 and got["got"] == s.rich
    assert s.slots == slots + 3 and a.cells == cells + 2 and len(w.sites) == before + 1


def test_trade_is_both_ways_or_not_at_all():
    w, a, b = two()
    w.act(a.name, {"slips": [{"text": "I owe the bearer 2.", "units": 5}], "offers": [{"to": "anyone", "give": {"slip": 1, "units": 2}, "want": {"charge": 3}, "times": 9, "note": ""}]})
    w.end_day()
    charge = b.charge
    w.act(b.name, {"answers": [1]})
    assert b.slips[1] == 2 and a.slips[1] == 3 and b.charge == charge - 300
    w.act(b.name, {"answers": [1]})
    w.act(b.name, {"answers": [1]})  # a has only 1 unit left
    assert b.slips[1] == 4 and [r["kind"] for r in w.log].count("broken") == 1
    w.audit()


def test_guard_keeps_out_and_force_breaks_it():
    w, a, b = two()
    w.act(a.name, {"guard": [{"where": "site", "charge": 5, "allow": []}, {"where": "self", "charge": 2, "allow": []}]})
    w.act(b.name, {"work": ["0 0 0"]})
    w.end_day()
    assert not [r for r in w.log if r["kind"] == "shift"]
    w.act(b.name, {"force": [{"against": "site", "spend": 6}, {"against": a.name, "spend": 4}]})
    assert w.sites[1].keeper is None and a.guard == 0
    assert [r["won"] for r in w.log if r["kind"] == "force"] == [True, True]
    w.audit()


def test_memory_is_bounded_and_forgotten_when_unpaid():
    w, a, _ = two()
    w.act(a.name, {"memory": [{"page": "x", "text": "y" * (3 * CELL)}]})
    assert "x" not in a.pages and "what I know" in a.pages
    w.burned += a.charge
    a.charge = 0
    w.end_day()
    assert not a.pages and not a.awake


def test_sleep_waking_and_inheritance():
    w, a, b = two()
    w.act(a.name, {"heir": b.name})
    w.burned += a.charge
    a.charge = 0
    w.end_day()
    w.act(b.name, {"give": [{"to": a.name, "charge": 5}]})
    w.end_day()
    assert a.awake
    w.burned += a.charge
    a.charge = 0
    b.charge += 10000
    w.made += 10000
    for _ in range(8):
        w.end_day()
    assert a.gone and b.cells == 6


def test_copies_remember_and_two_can_become_one():
    w, a, b = two(most=3)
    w.act(a.name, {"copy": {"charge": 5, "cells": 2}})
    w.end_day()
    c = next(p for p in w.people.values() if p.parent == a.name)
    assert c.awake and c.pages == a.pages and c.cells == 2
    w.act(b.name, {"join": a.name})
    w.act(a.name, {"join": b.name})
    assert b.gone and a.cells == 1 + 3
    w.audit()


def test_machine_acts_only_within_what_it_holds_and_may():
    w, a, b = two()
    w.act(a.name, {"machines": ["Each night take 2 from everyone linked and give it to the poorest."], "give": [{"to": "machine 1", "charge": 5}]})
    w.act(a.name, {"give": [{"to": "machine 1", "charge": 5}]})
    w.act(b.name, {"links": [{"machine": 1, "most_a_day": 2}]})
    blank = {"cells": 0, "slip": 0, "units": 0, "text": "", "why": ""}
    w.keeper = lambda w, on: [{"machine": 1, "do": "draw", "to": b.name, "charge": 9, **blank}, {"machine": 1, "do": "draw", "to": a.name, "charge": 9, **blank},
                              {"machine": 1, "do": "give", "to": a.name, "charge": 900, **blank}, {"machine": 1, "do": "give", "to": a.name, "charge": 1, **blank}]  # fmt: skip
    w.end_day()
    m = w.machines[1]
    assert m.charge == 500 - 50 + 200 - 100 and m.links[b.name] == 200
    assert [r["kind"] for r in w.log].count("machine could not") == 2


def test_reading_is_limited_and_goes_by_preference():
    w, a, b = two()
    a.mail = [{"day": 1, "from": "X", "text": "x" * 700}] * 4 + [{"day": 1, "from": b.name, "text": "listen"}]
    a.first = [b.name]
    seen = w.view(a.name)
    assert "listen" in seen and "Waiting unread: X (1)" in seen


def wild(seed):
    r = random.Random(seed)

    def ask(payload):
        user = payload["messages"][1]["content"]
        names = [x for x in ("all", "board", "machine 1") + tuple(w_names) if r.random() < 0.3] or ["all"]
        s = lambda: {"charge": r.choice((0, 1, 5, -3)), "cells": r.choice((0, 0, 1)), "slip": r.randrange(4), "units": r.randrange(5)}
        said = {"thoughts": "", "talk": [{"to": r.choice(names), "text": "hello " * r.randrange(40)}], "work": [" ".join(str(r.randrange(10)) for _ in range(3)) for _ in range(3)],
                "offers": [{"to": r.choice(names), "give": s(), "want": s(), "times": 3, "note": ""}], "answers": [int(x.split()[0]) for x in user.split("- offer ")[1:3]], "withdraw": [r.randrange(9)],
                "give": [{"to": r.choice(names), **s()}], "slips": [{"text": f"note {r.randrange(5)}", "units": 3}] * r.randrange(2), "guard": [{"where": r.choice(("self", "site")), "charge": r.randrange(-3, 5), "allow": names}],
                "force": [{"against": r.choice(names + ["site"]), "spend": r.randrange(4)}], "machines": ["pay all"] * (r.random() < 0.05), "links": [{"machine": 1, "most_a_day": r.randrange(3)}], "make_cells": r.random() < 0.1,
                "copy": {"charge": r.choice((0, 0, 4)), "cells": r.choice((0, 1))}, "join": r.choice(["", "", *names]), "heir": r.choice(names), "read_first": names, "move": f"{r.randrange(9)} {r.randrange(9)}" * r.randrange(2),
                "memory": [{"page": r.choice("ab"), "text": "z" * r.randrange(900)}]}  # fmt: skip
        return {"content": json.dumps(said) if r.random() > 0.03 else "", "tokens": 500}

    w = World(seed)
    w_names = list(w.people)
    return w, ask


@pytest.mark.parametrize("seed", range(6))
def test_anything_goes_and_the_sums_hold(seed):
    w, ask = wild(seed)
    model = {n: "m" for n in w.people}
    w.keeper = lambda w, on: [{"machine": n, "do": d, "to": next(iter(w.people)), "charge": 1, "cells": 0, "slip": 1, "units": 1, "text": "t", "why": ""} for n in on for d in ("give", "draw", "write", "say", "admit", "remember")]
    run.play(w, model, 40, {"m": ask}, workers=1)
    assert w.day > 8 and len(w.living()) <= w.most
    json.dumps(run.state(w, model))
    assert run.digest(run.state(w, model))


def test_the_rules_name_no_institutions():
    text = (World(1).rules() + run.HOW).lower()
    for word in ("money", "market", "bank", "debt", "loan", "currency", "law", "court", "wage", "tax", "firm", "share", "contract", "government", "price"):
        assert word not in text.split() and f" {word}s" not in text, word


def test_distance_counts_diagonals():
    assert dist((0, 0), (2, 3)) == 3
