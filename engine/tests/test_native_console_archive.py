"""The World Lab archive gives every word, whole."""

import functools
import itertools
import json
from pathlib import Path

import pytest

from scripts.swarm.native.console_archive import Archive, answer, came_of_force, room, shorten
from scripts.swarm.native.crews import Crews
from scripts.swarm.native.crews_check import GOOD, Player
from scripts.swarm.native.sandbox import E, dist

WHOLE = Path(__file__).resolve().parents[2] / "outputs/native/whole"

LONG = "word " * 900
GAME = {
    "name": "t",
    "minds": {"Ada": "x", "Bo": "y", "Cy": "y"},
    "log": [
        {"day": 1, "kind": "book", "by": "Ada", "private": "mine", "public": LONG},
        {"day": 1, "kind": "say", "by": "Ada", "to": ["Bo"], "text": LONG, "far": True},
        {"day": 1, "kind": "say", "by": "Cy", "to": ["Ada", "Bo"], "text": "to both", "far": False},
        {"day": 1, "kind": "say", "by": "Bo", "to": "2 near", "text": "anyone?", "far": False},
        {"day": 2, "kind": "give", "by": "Bo", "to": "Ada", "what": "salt", "units": 150, "text": "as agreed"},
        {"day": 2, "kind": "give", "by": "Bo", "to": "program 3", "what": "ore", "units": 100, "text": ""},
        {"day": 2, "kind": "added to book", "by": "Ada", "public": "more"},
        {"day": 2, "kind": "wrote", "by": "Bo", "number": 4, "text": "Page of Bo"},
        {"day": 3, "kind": "wrote", "by": "Cy", "number": 4, "text": "Second hand"},
        {"day": 3, "kind": "died", "name": "Cy"},
    ],
}


def test_books_and_messages_come_whole():
    a = Archive(GAME)
    book = a.book("Ada")["entries"]
    assert [e["public"] for e in book] == [LONG, "more"] and [e["private"] for e in book] == ["mine", ""]
    assert a.talk("Ada", kinds=("say",))["items"][0]["text"] == LONG


def test_talk_between_two_holds_only_what_passed_between_them():
    got = Archive(GAME).talk("Ada", "Bo")
    assert [(e["kind"], e["by"]) for e in got["items"]] == [("say", "Ada"), ("give", "Bo")]
    assert got["items"][1]["units"] == 1.5 and got["items"][1]["what"] == "salt"


def test_parts_say_how_many_there_are():
    got = Archive(GAME).talk(limit=2, offset=1)
    assert got["total"] == 7 and len(got["items"]) == 2 and got["items"][0]["by"] == "Cy"


def test_pages_counts_and_errors():
    a = Archive(GAME)
    assert a.pages()["pages"][0] == {"page": 4, "by": "Bo", "model": "y", "day": 2, "lines": 2, "hands": ["Bo", "Cy"], "last": 3}
    rows = {r["name"]: r for r in a.agents()["agents"]}
    assert rows["Ada"]["public"] == 2 and rows["Ada"]["private"] == 1 and rows["Cy"]["died"] == 2
    assert answer(a, "talk", {"q": "AGREED"})["total"] == 1
    for bad in (("book", {"agent": "Nobody"}), ("page", {"page": "9"}), ("nothing", {})):
        with pytest.raises(KeyError):
            answer(a, *bad)


def test_map_1600_is_all_there():
    game = json.loads((WHOLE / "free-live-shared-1600.json").read_text())
    a = Archive(game)
    rows = a.agents()["agents"]
    assert sum(r["say"] for r in rows) == 2625 and sum(r["wrote"] for r in rows) == 423
    assert sum(len(a.book(r["name"])["entries"]) for r in rows) == 4331
    assert sum(p["lines"] for p in a.pages()["pages"]) == 423


def walk(day: dict) -> dict:
    """Where everybody stands when the acts of a day are done."""
    at = dict(day["start"])
    for a in day["acts"]:
        if a["kind"] == "move":
            at[a["by"]] = a["at"]
        elif a["kind"] == "born":
            at[a["to"][0]] = a["at"]
        elif not a["by"].startswith("program ") and a["kind"] != "program":
            assert at[a["by"]] == a["at"], a
    return at


@pytest.mark.parametrize("name", ["free-live-shared-1600", "live-shared-1500", "anything-1401", "industry-1301c", "grown-1201"])
def test_a_played_day_ends_where_the_next_morning_begins(name):
    game = json.loads((WHOLE / f"{name}.json").read_text())
    a, mornings = Archive(game), {e["day"]: e["people"] for e in game["log"] if e["kind"] == "day"}
    wrong = []
    for day in range(1, max(mornings)):
        end = walk(a.day(day))
        wrong += [(day, who, end.get(who), v[0]) for who, v in mornings[day + 1].items() if end.get(who) != v[0]]
    assert wrong == []


def test_a_recorded_day_keeps_the_hours_of_its_answers():
    game = json.loads((WHOLE / "free-live-shared-1600.json").read_text())
    a, seen = Archive(game), set()
    for day in range(1, 31):
        got = a.day(day)
        assert got["hours"] == "recorded"
        looks: dict[str, list[float]] = {}
        for e in game["log"]:
            if e["kind"] == "look" and e["day"] == day:
                looks.setdefault(e["by"], []).append(round(e["hour"], 2))
        for act in got["acts"]:
            seen.add(act["i"])
            if act["by"].startswith("program ") or act["kind"] in ("asleep", "woke", "died"):
                assert act["hour"] == 24
            elif act["kind"] == "book" and game["log"][act["i"]]["kind"] == "book":  # written before all else in an answer
                assert act["hour"] in looks[act["by"]]
            if "till" in act:
                assert act["hour"] <= act["till"] <= min([h for h in looks.get(act["by"], []) if h > act["hour"]], default=24) or act["till"] == act["hour"]
    shown = {"gather", "move", "say", "wrote", "book", "added to book", "give", "take", "build", "program", "open", "lock", "smelt", "burn", "rewrite", "removed", "picked up", "asleep", "woke", "died"}
    assert {i for i, e in enumerate(game["log"]) if e["kind"] in shown} <= seen


def test_gathers_of_one_answer_follow_one_another_and_words_are_heard_at_once():
    log = [
        {"day": 1, "kind": "program", "number": 1, "by": "Bo", "at": [5, 5], "about": "a windmill", "code": ""},
        {"day": 1, "kind": "look", "by": "Ada", "look": 1, "hour": 2.0},
        {"day": 1, "kind": "gather", "by": "Ada", "what": "ore", "got": 200, "at": [1, 1]},
        {"day": 1, "kind": "gather", "by": "Ada", "what": "ore", "got": 200, "at": [1, 1]},
        {"day": 1, "kind": "say", "by": "Ada", "to": "8 near", "text": "ore here"},
        {"day": 1, "kind": "move", "by": "Ada", "to": [3, 1]},
        {"day": 1, "kind": "give", "by": "Ada", "to": "program 1", "what": "ore", "units": 150, "text": ""},
        {"day": 1, "kind": "look", "by": "Ada", "look": 2, "hour": 8.0},
        {"day": 1, "kind": "gather", "by": "program 1", "what": "energy", "got": 90, "at": [5, 5], "source": "wind"},
        {"day": 2, "kind": "asleep", "name": "Bo"},
        {"day": 2, "kind": "day", "people": {"Ada": [[3, 1], 1, 100, 0], "Bo": [[5, 5], 0, 0, 0]}, "programs": {}},
    ]
    got = Archive({"minds": {"Ada": "x", "Bo": "y"}, "log": log}).day(1)
    assert got["start"] == {"Ada": [1, 1], "Bo": [5, 5]}
    rows = {a["i"]: a for a in got["acts"]}
    assert [rows[i]["hour"] for i in (2, 3, 4, 5, 6)] == [2.0, 4.0, 2.0, 6.0, 8.0]  # three pieces in six hours, done before it answers again
    assert rows[4]["to"] == [] and rows[4]["label"] == "8 near"
    assert rows[6]["to"] == ["program 1"] and rows[6]["number"] == 1 and rows[6]["units"] == 1.5 and rows[6]["at"] == [3, 1]
    assert rows[0]["hour"] == 0 and rows[8]["hour"] == rows[9]["hour"] == 24
    with pytest.raises(KeyError):
        Archive({"minds": {"Ada": "x"}, "log": log}).day(2)


def test_days_without_a_clock_are_spread_and_say_so():
    got = Archive(GAME).day(2)
    assert got["hours"] == "guessed"
    assert [(a["kind"], a["hour"]) for a in got["acts"]] == [("give", 6), ("give", 11.33), ("book", 16.67), ("wrote", 22)]


def test_texts_are_shortened_between_words_only():
    assert shorten("one two three", 20) == ("one two three", False)
    assert shorten("one two three", 9) == ("one two", True)
    assert shorten("one two three", 7) == ("one two", True)
    assert shorten("incomprehensible words", 4) == ("incomprehensible", True)
    assert room([10, 10, 500], 300, 20) == 280 and room([10, 10], 300) == 10


# ------------------------------------------------------------------ worlds in which bodies work by the hour


@functools.cache
def crews_game() -> str:
    """Four days of a small world of the kind "crews", played by a script, as the text of its ``game.json``. It shows nothing but the format.

    Two beings do by hand one thing of each kind: a machine builds a machine, one brings things to another being, one is told to go and cannot,
    one is carried, one falls to pieces. Three more are moved by the script of ``crews_check.py``.
    """
    w = Crews(5, people=30)
    w.engineer = lambda text, shares: ({k: GOOD for k in w.jobs if k in text.split()}, "")
    start = {p.name: list(p.at) for p in w.living()}
    a, b, *rest = w.awake()
    able = [p.name for p in rest if any(w.sites[k]["what"] not in (E, "salt") for k in Player(w, p.name, "crew").knows) and Player(w, p.name, "crew").best(E)]
    players = [Player(w, name, "crew") for name in able[:3]]

    def do(p, do, to="", what="", units=0, text=""):
        p.until = 0
        said = w.act(p.name, {"do": do, "to": to, "what": what, "units": units, "text": text})
        assert "not understood" not in said and "unclear" not in said, said

    def new(p, text, iron, energy=500):
        w.bring(p, "iron", iron)
        w.bring(p, E, 1000)
        do(p, "build", "new", f"{iron / 100} iron", text=text)
        z = w.programs[len(w.programs)]
        w.bring(z, E, energy)
        return z

    def at(hour):
        w.pass_time(hour)
        w.hour = float(hour)

    for x in players:
        x.day()
    at(1)
    digger, builder, porter, idle, light = new(a, "dig go", 400), new(a, "build", 400), new(a, "go", 400), new(a, "dig", 400), new(a, "sun", 100)
    w.bring(builder, "iron", 900)
    do(a, "orders", digger.name, text="go to 12 12; work until 3 energy; go to 14 3")
    do(a, "orders", builder.name, text=f"build 4 iron into new like {digger.name}; stop")
    do(a, "orders", porter.name, text=f"go to {b.name}; give 0.5 energy to {b.name}; wait 3 hours")
    do(a, "orders", idle.name, text="go to 3 3; work")
    do(a, "say", "all", text="My machines walk now.")
    there = [min(w.size - 1, v + 4) if v < w.size / 2 else v - 4 for v in b.at]
    at(5)
    do(b, "move", f"{there[0]} {there[1]}")
    do(b, "say", "all", text="I have come over here.")
    at(12)
    do(b, "orders", "self", text=f"go to {start[b.name][0]} {start[b.name][1]}; work")
    w.end_day()
    for x in players:
        x.day()
    at(2)
    a.at = light.at
    do(a, "pick up", what=light.name)
    do(a, "move", "10 10")
    w.end_day()
    w.used["iron"] += light.body["iron"] - 10  # as if rust had taken it
    light.body["iron"] = 10
    w.end_day()
    at(3)
    do(a, "orders", digger.name, text="none")
    w.end_day()
    minds = dict.fromkeys(w.people, "script")
    return json.dumps({"name": "crews-made-up", "seed": 5, "days": 4, "minds": minds, "designs": {}, "log": w.log, "start": start})


def test_a_day_by_the_hour_ends_where_the_next_morning_begins():
    """Everybody and every machine, also those that walk by order, are carried or were built that day."""
    a = Archive(json.loads(crews_game()))
    mornings = {e["day"]: e for e in a.log if e["kind"] == "day"}
    walked = set()
    for day in range(1, 5):
        got = a.day(day)
        here = {f"program {n}": v[0] for n, v in mornings.get(day, {}).get("programs", {}).items()}
        here |= {x["to"][0]: x["at"] for x in got["acts"] if x["kind"] == "program"} | got["start"] | {who: way[-1][1:] for who, way in got["ways"].items()}
        after = mornings[day + 1]
        for who, v in [*after["people"].items(), *((f"program {n}", v) for n, v in after["programs"].items())]:
            assert here[who] == v[0], (day, who)
        for who, way in got["ways"].items():
            walked.add(who.split()[0] == "program")
            for (h, *p), (k, *q) in itertools.pairwise(way):
                assert 0 <= h <= k <= 24 and dist(p, q) <= 6 * (k - h) + 1e-9, (day, who, way)
        assert all(x["at"] for x in got["acts"])
    assert walked == {True, False}


def test_the_acts_of_a_day_by_the_hour():
    game = json.loads(crews_game())
    a = Archive(game)
    got, (ada, bo) = a.day(1), list(game["minds"])[:2]
    assert got["hours"] == "recorded"
    acts = {x["i"]: x for x in got["acts"]}
    summed = [x for x in acts.values() if x.get("by_orders")]
    assert summed and all(x["times"] >= 1 and x["hour"] < x["till"] <= 24 for x in summed)
    # A porter's many hand-overs are one act that says how often, and from when until when.
    porter = next(x for x in summed if x["kind"] == "give" and x["to"] == [bo])
    assert porter["times"] > 2 and porter["units"] == pytest.approx(0.5 * porter["times"]) and porter["till"] - porter["hour"] > 5
    # What a being says at the end of a way is said there and then.
    way = next(x for x in acts.values() if x["kind"] == "move" and x["by"] == bo)
    said = next(x for x in acts.values() if x["kind"] == "say" and x["by"] == bo)
    assert (way["hour"], said["hour"]) == (5, way["till"]) and said["at"] == way["at"] and way["till"] > 5
    assert [way["hour"], *got["start"][bo]] in got["ways"][bo] and [way["till"], *way["at"]] in got["ways"][bo]
    # Orders are told whole, and a machine that a machine built is there.
    told = [x for x in acts.values() if x["kind"] == "orders" and x["by"] == ada]
    assert told[0]["text"] == "go to 12 12; work until energy >= 3; go to 14 3" and told[0]["to"] == [f"program {told[0]['number']}"]
    own = next(x for x in acts.values() if x["kind"] == "orders" and x["by"] == bo)
    assert own["to"] == [bo] and own["label"] == "their own body"
    child = next(x for x in acts.values() if x["kind"] == "program" and x["by"].startswith("program "))
    assert child["number"] and child["to"] == [f"program {child['number']}"]
    idle = f"program {told[3]['number']}"
    assert "cannot go by itself" in got["trouble"][idle] and "ways" not in got["other"]
    broken = [x for day in (2, 3) for x in a.day(day)["acts"] if x["kind"] == "broken"]
    assert len(broken) == 1 and broken[0]["hour"] == 24 and broken[0]["by"] == f"program {broken[0]['number']}"


def test_the_two_words_for_a_broken_machine_mean_the_same():
    log = [{"day": 1, "kind": "program", "number": 3, "by": "Ada", "at": [4, 4], "about": "x", "code": ""}, {"day": 1, "kind": "fell apart", "number": 3}]
    acts = Archive({"minds": {"Ada": "x"}, "log": log}).day(1)["acts"]
    assert [(x["kind"], x["by"], x["at"]) for x in acts] == [("program", "Ada", [4, 4]), ("broken", "program 3", [4, 4])]


def test_what_machines_carry_by_order_is_not_among_the_gifts_unless_asked_for():
    game = json.loads(crews_game())
    a, (ada, bo) = Archive(game), list(game["minds"])[:2]
    gifts = a.talk(agent=bo, kinds=("give",))
    assert gifts["total"] == 0 and gifts["carried"] >= 1
    brought = a.talk(agent=bo, kinds=("carried",))
    assert brought["total"] == gifts["carried"] and "carried" not in brought
    assert all(x["by_orders"] and x["times"] and x["by"].startswith("program ") for x in brought["items"])
    told = answer(a, "talk", {"kind": "orders", "agent": ada})
    assert told["total"] == sum(e["kind"] == "orders" and e["by"] == ada for e in a.log) == {r["name"]: r for r in a.agents()["agents"]}[ada]["orders"]
    assert "carried" not in Archive(GAME).talk()


def test_one_machine_is_known_from_beginning_to_end():
    game = json.loads(crews_game())
    a, ada = Archive(game), next(iter(game["minds"]))
    first = next(e for e in a.log if e["kind"] == "orders" and e["by"] == ada)
    digger = int(first["to"][0].split()[1])
    got = answer(a, "machine", {"number": str(digger)})
    assert (got["by"], got["boss"], got["about"], got["day"], got["gone"]) == (ada, ada, "dig go", 1, None)
    assert got["does"] == {"dig": GOOD, "go": GOOD} and [o["text"] for o in got["orders"]] == [first["text"], ""]
    child = next(e for e in a.log if e["kind"] == "program" and e["by"].startswith("program "))
    got = a.machine(child["number"])
    assert got["by"] == child["by"] and got["boss"] == ada and got["does"] == {"dig": GOOD, "go": GOOD} and got["orders"][0] == {"i": a.log.index(first), "day": 1, "by": ada, "text": first["text"]}
    broken = next(e for e in a.log if e["kind"] == "broken")
    assert a.machine(broken["number"])["gone"] == broken["day"]
    with pytest.raises(KeyError):
        a.machine(999)


def test_force_is_shown_once_with_what_came_of_it():
    force = {"day": 1, "kind": "force", "hour": 5.2, "by": "Ada", "on": "Bo", "units": 200, "aim": "take energy"}
    blow = {"day": 1, "kind": "blow", "by": "Ada", "on": "Bo", "aim": "take", "did": "took 4.00 energy"}
    again = {**force, "hour": 9.0, "on": "program 3", "aim": "break"}
    rows = list(enumerate([force, again, {**blow, "hour": 24.0}, {**blow, "hour": 9.0, "on": "program 3", "did": "broke 1.00 of it"}]))
    assert came_of_force(rows) == {0: {"did": "took 4.00 energy", "late": True}, 1: {"did": "broke 1.00 of it", "late": False}}
    assert came_of_force(rows[:2]) == {}


def test_a_machine_that_is_a_weapon_tells_how_it_works():
    how = {"reach": 4, "beings": 0.5, "machines": 1.0, "guard": 0.8, "why": "It throws stones."}
    log = [
        {"day": 1, "kind": "program", "number": 1, "by": "Ada", "at": [1, 1], "about": "a thrower"},
        {"day": 1, "kind": "build", "number": 1, "by": "Ada", "what": "iron", "units": 2400},
        {"day": 1, "kind": "rated", "number": 1, "text": "a thrower", "shares": {"iron": 100}, "does": {"force": 0.7}, "why": "good"},
        {"day": 1, "kind": "weapon", "number": 1, "text": "a thrower", "shares": {"iron": 100}, **how},
        {"day": 1, "kind": "program", "number": 2, "by": "Bo", "at": [1, 1], "about": "a thrower"},
        {"day": 1, "kind": "build", "number": 2, "by": "Bo", "what": "iron", "units": 2400},
        {"day": 2, "kind": "rated", "number": 1, "text": "a stove", "shares": {"iron": 100}, "does": {"fire": 0.7}, "why": "warm"},
    ]
    archive = Archive({"minds": {"Ada": "x", "Bo": "x"}, "log": log})
    assert archive.machine(2)["weapon"] == how  # of the same design, and so judged with it
    assert archive.machine(1)["weapon"] is None and archive.machine(1)["does"] == {"fire": 0.7}  # it is a stove now


@pytest.mark.parametrize("name", ["written-1401"])
def test_force_in_a_played_day(name):
    game = json.loads((WHOLE / f"{name}.json").read_text())
    used = [(i, e) for i, e in enumerate(game["log"]) if e["kind"] == "force"]
    assert used
    acts = {a["i"]: a for a in Archive(game).day(used[0][1]["day"])["acts"]}
    for i, e in used:
        a = acts[i]
        assert a["to"] == [e["on"]] and a["did"] and a["spent"] == e["units"] / 100
        assert ("what" in a) == a["did"].startswith("took ")
