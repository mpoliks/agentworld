"""Words cost nothing and reach everywhere; matter does not. No model is asked."""

import json
import pickle
import re
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts.swarm.native.free_words import POST, SAID, FreeWords
from scripts.swarm.native.live import Live
from scripts.swarm.native.sandbox import E
from scripts.swarm.native.sandbox_run import HOW, say


def act(do, to="", what="", units=0, text=""):
    return {"do": do, "to": to, "what": what, "units": units, "text": text}


@pytest.fixture
def far():
    """Two at opposite ends of the world, and a third."""
    w = FreeWords(7, people=30)
    a, b, c, *_ = w.awake()
    a.at, b.at, c.at = (0, 0), (w.size - 1, w.size - 1), (w.size - 1, 0)
    return w, a, b, c


def leave(w, p, n):
    """Only so much energy is left to it; the rest is used up."""
    w.used[E] += p.has[E] - n
    p.has[E] = n


def test_words_take_no_energy_and_no_matter(far):
    w, a, b, _ = far
    leave(w, a, 5)
    held = {p.name: dict(p.has) for p in w.living()}
    long = "ore " * 290
    for x in (act("say", b.name, text=long), act("write", "new", text=long), act("write", "writing 1", text=long), act("read", "writing 1"), act("read", "all", text="ore"), act("read", b.name), act("remember", text=long)):
        assert not w.act(a.name, x).startswith("Not done"), x
    assert {p.name: dict(p.has) for p in w.living()} == held
    w.audit()


def test_a_long_note_does_not_keep_anybody_from_waking(far):
    w, a, b, _ = far
    leave(w, a, w.live)
    leave(w, b, w.live)
    a.memory = "I must look after the furnace. " * 60
    w.end_day()
    assert a.awake and b.awake


def test_whoever_is_far_away_can_find_read_and_add_and_each_line_is_told_once(far):
    w, a, b, c = far
    w.act(a.name, act("write", "new", text="PRICES of ore. Write below what you ask."))
    assert "Begun since yesterday by others: writing 1 by " + a.name in w.view(b.name)
    assert "PRICES of ore" in w.act(b.name, act("read", "all", text="ore prices"))
    assert "1 of 1 lines" in w.act(b.name, act("read", "writing 1"))
    w.act(b.name, act("write", "writing 1", text="I ask 1.20 energy for one of ore."))
    assert "writing 1" not in w.glance(b.name)  # its own line is not news to it
    first = w.glance(a.name)
    assert "1 new:" in first and f"day 1, {b.name}: I ask 1.20" in first
    assert "I ask 1.20" not in w.glance(a.name)
    page = w.view(a.name)
    assert "Nothing new in writing 1" in page and "I ask 1.20" not in page
    assert "WRITINGS" not in w.view(c.name).replace("Begun since", "") or "I ask 1.20" not in w.view(c.name)


def test_one_who_adds_without_having_read_is_still_told_what_stood_there(far):
    w, a, b, _ = far
    w.act(a.name, act("write", "new", text="Who has salt?"))
    w.act(b.name, act("write", "writing 1", text="I have."))
    assert f"{a.name}: Who has salt?" in w.glance(b.name)


def test_who_is_named_is_told(far):
    w, a, b, c = far
    w.act(a.name, act("write", "new", text=f"{b.name} owes me 44.13 energy."))
    assert any("named you in writing 1" in m for m in b.mail) and not c.mail


def test_a_writing_cannot_be_owned_or_taken_out_of_the_world(far):
    w, a, b, _ = far
    w.act(a.name, act("write", "new", text="Here."))
    for x in (act("give", b.name, "writing 1"), act("pick up", what="writing 1"), act("remove", "writing 1")):
        assert "a writing is no thing" in w.act(a.name, x)
    a.gone = "died"
    w.fall(a)
    assert "Here." in w.act(b.name, act("read", "writing 1"))


def test_things_are_still_handed_over_by_hand(far):
    w, a, b, _ = far
    assert "tiles away" in w.act(a.name, act("give", b.name, E, 1))


def test_what_is_too_long_is_cut_and_said_to_be(far):
    w, a, b, _ = far
    assert "Only the first" in w.act(a.name, act("write", "new", text="x" * (POST + 1)))
    assert "Only the first" in w.act(a.name, act("say", b.name, text="x" * (SAID + 1)))


def test_one_can_add_to_ones_own_books_as_an_act_too(far):
    w, a, b, _ = far
    for to, book in (("public", "public"), ("my book", "private")):
        assert w.act(a.name, act("write", to, text=f"In the {book} one.")) == f"It is written in your {book} book."
        assert w.book(a.name)[book][-1] == (1, f"In the {book} one.")
    assert "In the public one." in w.act(b.name, act("read", "all", text="public one")) and not w.writings


def test_long_words_are_no_thinking(far):
    w, *_ = far
    x = {"private": "a" * 10, "public": "b" * 10, "acts": [act("write", "new", text="c" * 400), act("say", "all", text="d" * 80), act("build", text="e" * 999), "odd"]}
    assert w.unthought(x) == 500
    assert Live(7, people=30).unthought(x) == 20
    assert w.unthought({"acts": None}) == 0


def test_a_machine_can_keep_a_log_for_all(far):
    w, a, b, _ = far
    leave(w, a, a.has[E] + 500)
    code = 'import json; print(json.dumps({"keeps": "", "acts": [{"do": "write", "to": "writing 1", "text": f"night {here[\'day\']}"}]}))'
    w.act(a.name, act("write", "new", text="Log of my machine"))
    w.act(a.name, act("place", what="a log", text=code))
    z = max(w.programs.values(), key=lambda z: z.n)
    w.act(a.name, act("give", z.name, E, 2))
    w.end_day()
    assert "night 1" in w.act(b.name, act("read", "writing 1")), z.came


def test_the_rules_name_no_price_of_words_and_no_way_that_is_closed(far):
    w, *_ = far
    text = w.rules() + w.how(HOW)
    assert not re.search(r"for each 400|characters of memory|\n  remember:|lay it down|takes 1\.00 of any matter", text)
    assert "0.50 to be awake" in text and "write" in json.dumps(say(w))


def test_a_world_goes_on_from_its_file(far):
    w, a, b, _ = far
    w.act(a.name, act("write", "new", text="Before the night"))
    w = pickle.loads(pickle.dumps(w))
    assert "Before the night" in w.act(b.name, act("read", "writing 1"))


def test_one_that_was_cut_off_is_asked_again_to_answer_at_once(monkeypatch):
    from scripts.swarm.native import sandbox_run

    monkeypatch.setattr(sandbox_run.Brief, "body", lambda self, payload: {"reasoning": {"effort": "low"}, "max_tokens": 1})
    asked = []

    class Minds:
        usual, ask = {"m": 1000}, {"m": lambda x: asked.append(x) or {"content": "" if len(asked) == 1 else json.dumps({"think": "", "acts": [], "then": "done"}), "tokens": 50, "cost": 0}}

        def of(self, w, n):
            return "m"

    for kind, plain in ((FreeWords, True), (Live, False)):
        asked.clear()
        w = kind(7, people=30)
        for p in w.awake()[1:]:
            p.awake = False
        with ThreadPoolExecutor(1) as pool:
            w.one_day(w, Minds(), pool, whole=True)
        assert [bool(x.get("plain")) for x in asked] == [False, plain]
        p, look = w.people[next(e["by"] for e in w.log if e["kind"] == "look")], next(e for e in w.log if e["kind"] == "look")
        assert look["tokens"] == (100 if plain else 50)  # what was thought before it was cut off is paid for too
        assert any("Thinking this answer over took 0.02 energy" in t for t in p.news) == plain
        for name, thinks in (("deepseek41", not plain), ("gptoss120b", True)):
            room = object.__new__(sandbox_run.Room)
            room.name, room.most = name, 5000
            assert room.body(asked[1]) == {"reasoning": {"effort": "low"} if thinks else {"enabled": False}, "max_tokens": 5000}


def test_two_at_opposite_ends_agree_within_a_day(far):
    w, a, b, _ = far

    class Minds:
        usual = {"m": 1000}  # noqa: RUF012

        def __init__(self):
            self.ask = {"m": self.reply}

        def of(self, w, n):
            return "m"

        def reply(self, x):
            n, page = x["seed"].split(":")[3], x["messages"][-1]["content"]
            acts, then = [], "done"
            if n == a.name:
                acts, then = ([act("say", b.name, text="WILL YOU SELL?")], "wait") if len(x["messages"]) == 2 else ([act("say", b.name, text="AGREED")], "done") if "FOR 5" in page else ([], "wait")
            elif n == b.name:
                acts, then = ([act("say", a.name, text="FOR 5")], "wait") if "WILL YOU SELL?" in page else ([], "wait")
            return {"content": json.dumps({"think": "", "private": "", "public": "", "acts": acts, "then": then}), "tokens": 50, "cost": 0}

    with ThreadPoolExecutor(8) as pool:
        w.one_day(w, Minds(), pool, whole=True)
    said = [(e["by"], e["text"]) for e in w.log if e["kind"] == "say"]
    assert said == [(a.name, "WILL YOU SELL?"), (b.name, "FOR 5"), (a.name, "AGREED")]


def test_a_world_is_played_counted_and_published(tmp_path, monkeypatch):
    from scripts.swarm.native import anything_counts, handover, sandbox_run, whole_record
    from scripts.swarm.native import hive_run as hr

    class Scripted:
        def __init__(self, m, *a, **k):
            self.m, self.most = m, 0

        def __call__(self, payload):
            assert self.most == FreeWords.thinks == sandbox_run.hosted.LIMIT
            first = payload["seed"].split(":")[2] == "1"
            acts = [act("write", "writing 1" if ":2:" in payload["seed"] else "new", text="I sell ore for 1.2 energy."), act("read", "all", text="ore")] if first else [act("read", "writing 1")]
            return {"content": json.dumps({"think": "", "private": "a", "public": "b", "acts": acts, "then": "go on" if first else "done"}), "tokens": 200, "cost": 0}

    monkeypatch.setattr(hr, "OUT", tmp_path)
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scripted)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    sandbox_run.play("free", days=2, people=100, seed=3, panel=handover.PANEL, judge=handover.JUDGE, cap=1, deal=handover.seats(3, False, 100), whole=1, world=FreeWords)
    sandbox_run.play("free", days=3, people=100, seed=3, panel=handover.PANEL, judge=handover.JUDGE, cap=1, deal=handover.seats(3, False, 100), whole=1, world=FreeWords)  # and goes on
    game = json.loads((tmp_path / "sandbox-free" / "game.json").read_text())
    w = pickle.loads((tmp_path / "sandbox-free" / "days" / "4.pkl").read_bytes())
    n = anything_counts.count(game, w)
    assert n["5 pieces of writing"] > 100 and n["5 pieces in several hands"] == 1 and n["5 read by another than who wrote"] > 0 and n["6 looked up and found"] > 0
    assert "I sell ore for 1.2 energy." in json.dumps(whole_record.plain(game))


def test_every_price_in_the_rules_is_what_the_world_takes(far):
    w, a, *_ = far
    text = w.rules()

    def took(x, works=0):
        had, left = a.has[E], a.works
        said = w.act(a.name, x)
        assert not said.startswith("Not done"), said
        assert left - a.works == works, said
        return had - a.has[E]

    for t in list(a.has):  # it carries nothing
        if t != E:
            w.used[t] += a.has[t]
            a.has[t] = 0
    a.at, a.works, a.gone_today = (3, 5), 3, 0
    assert "from 3,5 to 7,8 it is 4 tiles, not 7" in text and "Every tile of way takes 0.08" in text
    assert took(act("move", "7 8"), works=2) == 4 * 8
    assert "one for a single tile left over" in text
    assert took(act("move", "8 8"), works=1) == 8 and took(act("move", "9 9")) == 8  # the sixth tile is in the same piece as the fifth
    a.at = next(at for at, s in w.sites.items() if s["what"] == "stone" and s["left"] > 3000)
    a.works = 3
    assert "0.20 for each piece of gathering, 0.20 for each of building, 0.40 for making a thing" in text
    assert took(act("gather", units=2), works=2) == 40
    a.works = 1
    assert took(act("build", "new", "2 stone", text="a heap of stone"), works=1) == 20
    a.works = 1
    assert took(act("make", "0.5 stone", "pebble", 1, "a small stone"), works=1) == 40
    assert "To place a program takes 1.00" in text
    assert took(act("place", "", "a log", text="print('{}')")) == 100
    w.audit()


def test_what_is_carried_makes_the_way_dearer_as_the_rules_say(far):
    w, a, *_ = far
    a.at, a.works, a.gone_today = (3, 5), 3, 0
    load = sum(n for t, n in a.has.items() if t != E)
    w.used["stone"] -= 2500 - load
    a.has["stone"] += 2500 - load
    had = a.has[E]
    w.act(a.name, act("move", "9 5"))
    assert had - a.has[E] == 6 * (8 + 2) and "0.01 more for each full 10.00 of matter that you carry" in w.rules()


def test_how_far_away_things_are_stands_beside_them(far):
    w, a, b, _ = far
    at, s = next((at, s) for at, s in w.sites.items() if 3 < at[0] < w.size - 3 and 3 < at[1] < w.size - 3)
    a.at, b.at = (at[0] - 2, at[1] - 3), (at[0] - 1, at[1] - 3)
    line = next(x for x in w.view(a.name).split("\n") if x.startswith("Places:"))
    assert f"{s['what']} at {at[0]},{at[1]}, 3 tiles away (" in line
    assert f"{b.name} at {b.at[0]},{b.at[1]}, 1 tile away" in w.glance(a.name)
    a.at = at
    assert f"{at[0]},{at[1]} (" in w.view(a.name) and ") HERE" in w.view(a.name)


def test_nothing_changes_hands_if_there_is_less_than_was_named(far):
    w, a, b, _ = far
    b.at = a.at
    had = a.has[E]
    assert w.act(a.name, act("give", b.name, E, 1000)).startswith("Not done") and a.has[E] == had
    assert "If there is less than the number you name, nothing changes hands." in w.rules()


def test_a_sleeper_does_not_seem_to_wake_by_itself(far):
    w, a, b, _ = far
    b.at = a.at
    leave(w, b, 29)
    w.end_day()
    first = w.day
    assert not b.awake
    line = next(x for x in w.view(a.name).split("\n") if x.startswith("Beings:"))
    assert f"{b.name} at {b.at[0]},{b.at[1]}, asleep since day {first} for want of energy: does not wake unless it is given 0.21 or more, and is gone for good on the morning of day {first + 4}" in line
    assert "only if somebody gives it the energy to wake" in w.act(a.name, act("say", b.name, text="hello"))
    assert "nobody wakes by themselves" in w.rules() and "gone for good 4 days after the morning" in w.rules()
    twin = pickle.loads(pickle.dumps(w))
    w.act(a.name, act("give", b.name, E, 0.21))
    assert f"asleep since day {first}, has been given enough energy to wake tomorrow" in w.view(a.name)
    w.end_day()
    assert b.awake  # 0.21 was enough
    q = twin.people[b.name]
    while not q.gone:
        assert twin.day < first + 4
        twin.end_day()
    assert twin.day == first + 4  # and without it the end comes on the day that was named


def test_what_a_machine_is_built_of_is_told_apart_from_its_store(far):
    w, a, *_ = far
    w.used["stone"] -= 1500
    a.has["stone"] += 1500
    a.works = 3
    w.act(a.name, act("build", "new", "10 stone", text="a heap of stone"))
    n = len(w.programs)
    whole = sum(w.programs[n].body.values())
    w.act(a.name, act("give", f"program {n}", "stone", 2))
    assert f"open to anybody, built of {whole / 100:.2f} matter, and loose in its store: 2.00 stone" in w.view(a.name)
