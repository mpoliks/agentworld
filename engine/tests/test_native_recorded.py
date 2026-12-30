"""Everybody keeps a private and a public book with every answer; nothing in them is lost or changed."""

import json
import pickle

from engine.tests.test_native_written import Scribe, do
from scripts.swarm.native import anything_counts, handover, sandbox_run
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native.recorded import ENTRY, MORNING, Recorded
from scripts.swarm.native.sandbox import E
from scripts.swarm.native.written import Written


def world(kind=Recorded):
    w = kind(3, people=20, first=False)
    a, b, c = w.awake()[:3]
    for t in (*w.matter, E):
        w.made[t] += 40000 - a.has[t]
        a.has[t] = 40000
    b.at = a.at
    c.at = (a.at[0] + 9, a.at[1]) if a.at[0] + 9 < w.size else (a.at[0] - 9, a.at[1])
    w.programs.clear()
    return w, a, b, c


def test_the_private_book_is_seen_by_its_owner_and_the_public_one_by_who_is_near():
    w, a, b, c = world()
    assert w.write_down(a, {"private": "I gave Usk 3 salt. Usk owes me 9 coal.", "public": "I sell salt."}) == []
    mine = w.view(a.name)
    assert "YOUR PRIVATE BOOK (1 entries, the first of day 1; here are the last 1)\n- day 1: I gave Usk 3 salt" in mine and "YOUR PUBLIC BOOK (1 entries" in mine
    assert mine.index("YOUR MEMORY") < mine.index("YOUR PRIVATE BOOK") < mine.index("SINCE YOU LAST LOOKED")
    theirs = w.view(b.name)
    assert f"- {a.name}, day 1: I sell salt." in theirs and "9 coal" not in theirs and "I sell salt" not in w.view(c.name)
    assert "I sell salt." in do(w, b, "read", to=a.name) and "9 coal" not in do(w, b, "read", to=f"{a.name}'s public book")
    assert "more than 4 tiles away" in do(w, c, "read", to=a.name)
    w.audit()


def test_nothing_is_lost_by_a_new_note_by_sleep_or_by_much_writing():
    w, a, *_ = world()
    do(w, a, "remember", text="My mill at 3,4 opens to harbour 15.")
    do(w, a, "remember", text="Gathered energy.")
    assert "Gathered energy" in w.view(a.name) and w.view(a.name).count("Gathered energy") == 1
    assert "harbour 15" in do(w, a, "read", to="private", text="mill")
    for d in range(2, 40):
        w.day = d
        w.write_down(a, {"private": f"On day {d} I dug {d} clay. " + "x" * 300, "public": "Clay."})
    text = w.view(a.name).split("YOUR PRIVATE BOOK")[1].split("YOUR PUBLIC BOOK")[0]
    assert "day 39" in text and "harbour" not in text and len(text) < MORNING + 400
    before = a.has[E]
    assert "I dug 12 clay" in do(w, a, "read", to="private", text="day 12") and before > a.has[E]
    assert "harbour 15" in do(w, a, "read", to="my private book", text="HARBOUR")
    assert "nothing with these words" in do(w, a, "read", to="private", text="zebra")
    n = len(w.book(a.name)["private"])
    w.used[E], a.has[E] = w.used[E] + a.has[E], 0
    for _ in range(2):
        w.end_day()
    assert not a.awake and len(w.book(a.name)["private"]) == n
    w.audit()


def test_too_much_and_nothing_are_told():
    w, a, *_ = world()
    said = w.write_down(a, {"private": "y" * (ENTRY + 5), "public": " "})
    assert said == [f"Your private book took only the first {ENTRY} characters.", "You wrote nothing in your public book."]
    assert len(w.book(a.name)["private"][0][1]) == ENTRY and not w.book(a.name)["public"]


def test_the_public_book_of_the_dead_can_be_read_where_they_lie():
    w, a, b, _ = world()
    w.write_down(a, {"private": "Secret.", "public": "I dug here."})
    w.used[E], a.has[E], a.memory = w.used[E] + a.has[E], 0, ""
    for _ in range(6):
        w.end_day()
    assert a.gone == "died"
    b.at = a.at
    assert f"- {a.name}, who is gone; it lies at {a.at[0]},{a.at[1]}, day 1: I dug here." in w.view(b.name)
    assert "I dug here." in do(w, b, "read", to=a.name) and "Secret" not in do(w, b, "read", to=a.name)


def test_a_copy_has_the_private_book_and_one_who_merges_brings_both():
    w, a, b, _ = world()
    w.write_down(a, {"private": "Of a.", "public": "A here."})
    w.write_down(b, {"private": "Of b.", "public": "B here."})
    do(w, a, "copy", units=20)
    q = next(p for p in w.living() if p.parent == a.name)
    assert w.book(q.name) == {"private": [(1, "Of a.")], "public": []}
    do(w, b, "merge", to=a.name)
    do(w, a, "merge", to=b.name)
    stays, went = (a, b) if b.gone == "merged" else (b, a)
    assert went.gone == "merged" and {t for _, t in w.book(stays.name)["private"]} == {"Of a.", "Of b."} and len(w.book(stays.name)["public"]) == 2


class Keeper(Scribe):
    seen = []  # noqa: RUF012

    def __call__(self, payload):
        got = super().__call__(payload)
        form = payload.get("json_schema", {}).get("properties", {})
        if "acts" in form and payload["seed"].split(":")[1:2] and not payload["seed"].startswith("engineer"):
            x = json.loads(got["content"])
            Keeper.seen.append((payload["seed"], list(form), payload["messages"][0]["content"], payload["messages"][1]["content"]))
            if "private" in form:
                got = {**got, "content": json.dumps({**x, "private": f"Answer {payload['seed']}.", "public": "" if payload["seed"].endswith("Usk") else "Open to all."})}
        return got


def test_a_written_world_goes_on_with_the_books_and_can_stop_and_go_on(tmp_path, monkeypatch):
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Keeper)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(sandbox_run, "WAIT", 0)
    more = {"people": 50, "seed": 1401, "panel": handover.PANEL, "judge": handover.JUDGE, "cap": 1, "deal": handover.seats(1401, False), "whole": 1}
    ended = {}
    for way, stops in (("in one go", (4,)), ("in two", (3, 4))):
        monkeypatch.setattr(hr, "OUT", tmp_path / way)
        sandbox_run.play("written", days=2, world=Written, **more)
        path = tmp_path / way / "sandbox-written" / "days"
        w = pickle.loads((path / "3.pkl").read_bytes())
        assert type(w) is Written and not hasattr(w, "books")
        do(w, w.people["Nero"], "remember", text="Usk owes me 9 coal.")
        (path / "3.pkl").write_bytes(pickle.dumps(w))
        Keeper.seen.clear()
        for days in stops:
            sandbox_run.play("written", days=days, world=Recorded, **more)
        w = pickle.loads((path / "5.pkl").read_bytes())
        w.audit()
        ended[way] = w.books
    assert ended["in one go"] == ended["in two"] and type(w) is Recorded
    nero = w.books["Nero"]["private"]
    assert nero[0] == (3, "My note: Usk owes me 9 coal.") and [d for d, _ in nero[1:]] == [3, 4]
    assert not w.books["Usk"]["public"] and len(w.books["Usk"]["private"]) >= 2
    _, form, rules, morning = next(s for s in Keeper.seen if s[0].endswith("Nero") and s[0].split(":")[1] == "4")
    assert form == ["think", "acts", "private", "public", "more"] and "\nBOOKS\n" in rules and '"private" and "public" are what you write' in rules
    assert "- day 3: Answer 1401:3:1:Nero." in morning
    usk = next(s[3] for s in Keeper.seen if s[0].endswith("Usk") and s[0].split(":")[1] == "4")
    assert "You wrote nothing in your public book." in usk
    game = json.loads((tmp_path / way / "sandbox-written" / "game.json").read_text())
    got = anything_counts.count(game, w)
    assert got["6 answers with an entry in the private book, of 100"] == 100 and got["6 in the public one"] < 100
