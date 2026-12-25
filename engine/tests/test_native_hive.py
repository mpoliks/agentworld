import json
import random
from collections import Counter

import pytest

from scripts.swarm.native import hive_run as run
from scripts.swarm.native.harsh import AIMS
from scripts.swarm.native.hive import THINK, WAKE, Hive, scripted
from scripts.swarm.native.things import RAW


def small(**more):
    w = Hive(3, members=4, **more)
    s, t, _ = w.swarms.values()
    for p in w.people.values():
        p.at = (0, 0) if p.swarm in (s, t) else (10, 10)
    return w, w.body(s), w.body(t)


def test_swarms_start_alike_in_different_quarters():
    w = Hive(1)
    assert [len(w.body(s)) for s in w.swarms.values()] == [30, 30, 30]
    assert len({w.quarter(w.body(s)[0].at) for s in w.swarms.values()}) == 3
    assert len({json.dumps(s.has) for s in w.swarms.values()}) == 1
    assert len({x for s in w.swarms.values() for x in s.lines}) == 6


def test_a_day_costs_each_member_the_same_once():
    w, _, _ = small()
    for p in w.people.values():
        w.act(p.name, {}, 1.0)
    w.end_day()
    s = next(iter(w.swarms.values()))
    after = 9000 - 4 * THINK  # blue: thinking, then the night's rot, once for the whole store
    assert s.has["blue"] == after - -(-after * 6 // 100)
    assert s.has["amber"] == 9000 - 540 - 4 * WAKE


def test_store_and_memory_are_common_and_marks_are_local():
    w, a, b = small()
    w.act(a[0].name, {"remember": ["dun is north"], "marks": ["taken, go east"], "note": "I dig"})
    w.end_day()
    assert "dun is north" in w.view(a[3].name) and "dun is north" not in w.view(b[0].name)
    assert "taken, go east" in w.view(b[0].name)
    a[1].at = (9, 9)
    assert "taken, go east" not in w.view(a[1].name)
    assert "I dig" in w.view(a[0].name) and "I dig" not in w.view(a[1].name)
    for _ in range(5):
        w.end_day()
    assert "taken, go east" not in w.view(a[0].name)


def test_memory_loses_its_oldest_lines_when_full():
    w, a, _ = small()
    w.act(a[0].name, {"remember": [f"{i} " + "x" * 150 for i in range(8)]})
    w.act(a[1].name, {"remember": [f"{i} " + "y" * 150 for i in range(8)]})
    w.act(a[2].name, {"remember": [f"{i} " + "z" * 150 for i in range(4)]})
    lines = a[0].swarm.lines
    assert sum(map(len, lines)) <= 2400 and lines[-1].startswith("3 z") and not lines[0].startswith("Joining")


def test_leaving_takes_an_even_part():
    w, a, b = small()
    w.act(a[0].name, {"leave": "alone"})
    new = a[0].swarm
    assert new.name != a[1].swarm.name and new.has["amber"] == 9000 // 4 and a[1].swarm.has["amber"] == 9000 - 9000 // 4
    w.act(a[0].name, {"leave": b[0].swarm.name})
    assert a[0].swarm is b[0].swarm and not w.body(new) and new.has["amber"] == 0
    w.audit()


def test_force_and_trade_are_between_swarms():
    w, a, b = small()
    w.act(a[0].name, {"force": [{"against": a[1].name, "aim": "take", "spend": 3}]})
    assert not w.blows
    had = a[0].has["amber"] + a[0].has["dun"]
    w.act(a[0].name, {"force": [{"against": b[0].name, "aim": "end", "spend": 4}]})
    w.act(a[1].name, {"force": [{"against": b[0].name, "aim": "end", "spend": 4}], "offers": [{"to": "anyone", "give": [{"what": "dun", "units": 2}], "want": [{"what": "amber", "units": 1}], "times": 1, "note": ""}]})
    w.end_day()
    assert b[0].gone and not b[1].gone and b[1].has["amber"] > 7000 and had
    assert not w.open_to(a[2]) and w.open_to(b[1])
    w.act(b[1].name, {"answers": [1]})
    assert [r["kind"] for r in w.log].count("trade") == 1
    w.audit()


def test_growing_and_a_poor_swarm_keeps_some_awake():
    w, a, _ = small()
    w.act(a[0].name, {"grow": 1})
    w.end_day()
    assert len(w.body(a[0].swarm)) == 5 and all(p.awake for p in w.body(a[0].swarm))
    for r in RAW:
        w.add(a[0], r, -a[0].has[r])
    w.add(a[0], "amber", 300)
    w.end_day()
    assert 1 <= sum(p.awake for p in w.body(a[0].swarm)) < 5


def test_spreading_out_beats_staying_home():
    w, v = Hive(4), Hive(4)
    for _ in range(12):
        scripted(w, "home")
        scripted(v, "spread")
    assert len(v.awake()) == 90 > 3 * len(w.awake())


@pytest.mark.parametrize("one_mind", [False, True])
@pytest.mark.parametrize("seed", range(3))
def test_anything_goes_and_the_sums_hold(seed, one_mind):
    r, w = random.Random(seed), Hive(seed, members=8, most=40)

    def acts():
        folk = list(w.people)
        s = lambda: [{"what": r.choice([*w.types, "cell", "slip 1"]), "units": r.choice((0, 1, 3))} for _ in range(r.randrange(3))]
        who = lambda: r.choice([*folk, "self", "site"])
        return {"work": r.randrange(2), "move": f"{r.randrange(11)} {r.randrange(11)}", "compose": [{"a": r.choice(list(w.types)), "b": r.choice(list(w.types)), "units": 5, "name": "x"}] * r.randrange(2), "marks": ["here"], "note": "n",
                "remember": ["z" * r.randrange(200)], "strike_out": [""], "say": "hi", "offers": [{"to": "anyone", "give": s(), "want": s(), "times": 2, "note": ""}], "answers": [r.randrange(20)], "give": [{"to": who(), "things": s()}],
                "slips": [{"text": "iou", "units": 2}] * r.randrange(2), "guard": [{"where": who(), "strength": r.randrange(2), "allow": list(w.swarms)[:1]}], "force": [{"against": who(), "aim": r.choice(AIMS), "spend": r.choice((1, 8))}],
                "take": [{"from": who(), "things": s()}], "let_go": [who()] * r.randrange(2), "open": [r.choice(list(w.types))] * r.randrange(2), "make_cells": r.randrange(2), "grow": int(r.random() < 0.1), "leave": r.choice(["", "", "", "alone", *w.swarms])}  # fmt: skip

    def ask(payload):
        said = {"orders": [{"member": n, **acts()} for n in w.people]} if one_mind else acts()
        return {"content": json.dumps(said) if r.random() > 0.02 else "", "tokens": 500}

    run.play(w, ask, 20, one_mind, workers=1)
    kinds = Counter(x["kind"] for x in w.log)
    assert w.day > 5 and kinds["left"] and kinds["force"]
    json.dumps(run.state(w))


def test_the_rules_name_no_institutions():
    for one in (False, True):
        text = (Hive(1).rules(one) + run.HOW).lower()
        assert "{" not in Hive(1).rules(one)
        for word in ("money", "market", "bank", "debt", "queen", "ant ", "worker", "army", " war ", "police", "kill", "wage", "tax", "government", "price", "trade"):
            assert f" {word}" not in text, word


def test_maps_go_on_after_a_stop_and_are_scored(tmp_path, monkeypatch):
    calls, broken = Counter(), {"on": True}

    def talker(model, ledger, folder):
        folder.mkdir(parents=True, exist_ok=True)

        def ask(payload):
            calls["n"] += 1
            if broken["on"] and calls["n"] > 200:
                raise RuntimeError("the line went dead")
            one = payload["json_schema"] is run.ORDERS
            with (folder / "replies.jsonl").open("a") as f:
                f.write(json.dumps({"reply": {"cost": 0.001}}) + "\n")
            return {"content": json.dumps({"orders": []} if one else {"work": 1}), "tokens": 600}

        return ask

    class Ledger:
        def total(self):
            return 0.0

    monkeypatch.setattr(run, "OUT", tmp_path)
    monkeypatch.setattr(run.cr, "Talker", talker)
    with pytest.raises(SystemExit, match="Nothing is lost"):
        run.maps([2, 3], Ledger(), 4, 1)
    assert run.score([2, 3], 4) == {"unfinished": 2}
    broken["on"] = False
    run.maps([2, 3], Ledger(), 4, 1)
    before = calls["n"]
    run.maps([2, 3], Ledger(), 4, 1)  # all done already: no more calls
    assert calls["n"] == before
    got = run.score([2, 3], 4)
    assert set(got["maps"]) == {2, 3} and got["maps"][2]["hive-many"]["days"] == 4 and 0 < got["p"] <= 1
    assert run.span("2-9") == list(range(2, 10)) and run.span("99") == [99]
