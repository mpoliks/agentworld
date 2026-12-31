"""The World Lab archive gives every word, whole."""

import json
from pathlib import Path

import pytest

from scripts.swarm.native.console_archive import Archive, answer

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
    game = json.loads((Path(__file__).resolve().parents[2] / "outputs/native/whole/free-live-shared-1600.json").read_text())
    a = Archive(game)
    rows = a.agents()["agents"]
    assert sum(r["say"] for r in rows) == 2625 and sum(r["wrote"] for r in rows) == 423
    assert sum(len(a.book(r["name"])["entries"]) for r in rows) == 4331
    assert sum(p["lines"] for p in a.pages()["pages"]) == 423
