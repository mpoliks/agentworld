"""The World Lab archive gives every word, whole."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native.console_archive import Archive, answer, room, shorten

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
    assert rows["Ada"]["public"] == 2 and rows["Ada"]["private"] == 1 and rows["Cy"]["died"] == 3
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
