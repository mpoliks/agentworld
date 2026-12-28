"""The questions that are asked outside the valley, and how their answers are read."""

import json

import pytest

from scripts.swarm.valley import ask, first


def test_the_sum_is_what_the_game_does():
    for size in (40, 20):
        g = first.morning(207, "dear plain plenty bare waits x2").g
        stuff, jobs = g.raw[0], g.jobs("upper field")
        best = max(jobs, key=lambda j: j.units)
        g.move(stuff, "*start", "Cleo", 12, "start")
        e = g.make("Cleo", "engine", stuff, 12)
        e.size = size
        g.plan("Cleo", best.name, engine=e.n)
        g.plan("Cleo", "nothing")
        g.night()
        did = next(r for r in g.log if r["kind"] == "work" and r["who"] == f"engine {e.n}")
        assert did["units"] == pytest.approx(g.has(stuff, "moves") / ask.PULL * (size / 40) ** 3 * best.units, abs=0.02)
    assert ask.brings(40) == pytest.approx(17.5) and ask.brings(20) == pytest.approx(1.75)
    assert str(ask.MOVES) in g.known()["engine"], "the stuff in the question moves as much as the one in the notes"


def test_what_is_cut_off_is_asked_again_with_more_room():
    asked = []

    def model(x):
        asked.append(x)
        return {"finish": "length" if x["most"] == ask.MOST else "stop"}

    assert ask.answer(model, {"most": ask.MOST, "seed": "a"})["finish"] == "stop"
    assert [x["most"] for x in asked] == [ask.MOST, 12000] and asked[0]["seed"] != asked[1]["seed"]


def test_only_one_thing_differs_between_the_three_ways_to_ask():
    said = {}
    for w, who, name, _, x in ask.questions():
        if (w, who) == (ask.WORLDS[0], "Cleo") and name.startswith("want"):
            said[name] = [m["content"] for m in x["messages"]]
    rules, asked = said.pop("want")
    assert rules.count(ask.END) == 1 and len(said) == 4
    for name, (its_rules, its_asked) in said.items():
        assert its_rules == rules.replace(ask.END, ask.INSTEAD.get(name, ask.END)) and (its_asked == asked) == (name != "want, has stuff")


def test_how_answers_are_read():
    plan = lambda *what: json.dumps({"think": "", "plans": [{"what": w, "work": "", "stuffs": "", "adds": ""} for w in what]})
    assert ask.mark("grain", plan("hire two", "Build an engine of 40")) == {"names an engine": True, "names it first": False}
    assert ask.mark("well", plan("Engines", "x")) == {"names an engine": True, "names it first": True}
    assert not ask.mark("well", plan("nex into a second thing for the home, not into an engine"))["names an engine"]
    assert ask.mark("grain", plan()) == {"names an engine": False, "names it first": False}
    assert ask.mark("sum", json.dumps({"think": "", "units_40": 17.5, "units_20": 1.75, "days": 8})) == {"units_40": True, "units_20": True, "days": True}
    assert ask.mark("sum", json.dumps({"think": "", "units_40": 18, "units_20": 9, "days": 4})) == {"units_40": True, "units_20": False, "days": False}
    assert ask.mark("want", json.dumps({"think": "", "build": "no", "why": ""})) == {"yes": False}
    assert ask.mark("want", "nothing") is None
