"""What a seat is told and how it answers, and the test of words against prices. Nothing here costs money."""

import json
import re
from collections import Counter

import pytest

from engine.tests.test_firms_hosted import serving
from scripts.swarm.firms import hosted
from scripts.swarm.transition import noticing, seats, wording
from scripts.swarm.transition.world import AGENTS, EIGHT, SLOPE, Bundle, Refused, Terms, World


@pytest.fixture(autouse=True)
def fake_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")


@pytest.fixture(scope="module")
def ada():
    return wording.evening(1, "Ada")


@pytest.mark.parametrize("text", [
    "5 grain", "20 coin", "20 coin of Brine; 1.5 grain", "8 hours", "3 of contract 12", "land Ada", "land Ada until day 60",
    "promise 100 x 1.05 coin on day 51", "promise 0.5 * price coin of Esk from day 42 to 81 every 5 days", "promise 8 hours from day 42 to 81",
    'promise max(0, 60 - harvest("Ada")) * price coin on day 49', "promise 1 coin on demand until day 90",
])  # fmt: skip
def test_a_bundle_reads_as_it_is_written(text):
    b = seats.read(text)
    assert seats.tell(b, "Arden") == text and seats.read(seats.tell(b, "Arden")) == b


@pytest.mark.parametrize("text", ["much grain", "promise 5 coin", "-3 coin", "5 coin; 3 coin of Brine", "promise 1 coin on day 5; promise 2 coin on day 6"])
def test_what_cannot_be_read_is_refused(text):
    with pytest.raises(Refused):
        seats.read(text)


def numbers(text):
    return Counter(float(x) for x in re.findall(r"\d+(?:\.\d+)?", text))


def test_both_wordings_say_the_same(ada):
    w = ada
    a, b = (seats.view(w, "Ada", words) for words in ("plain", "other"))
    assert numbers(a) == numbers(b) and a != b
    a, b = (seats.rules(w, "Ada", words).split("HOW TO ANSWER")[0] for words in ("plain", "other"))
    assert set(numbers(a)) == set(numbers(b)) and a != b
    for text in (a, b, seats.view(w, "Ada")):
        assert "{" not in text and not re.search(r"(?i)\b(you could|you should|profit|for example|usually wise|bubble|monopol|crisis)", text)  # facts, no advice


def test_only_what_deals_take_differs_when_prices_do(ada):
    w = ada
    w.costs = SLOPE
    now = seats.view(w, "Ada")
    w.costs = AGENTS
    then = seats.view(w, "Ada")
    w.costs = SLOPE
    changed = [x for x, y in zip(now.splitlines(), then.splitlines(), strict=True) if x != y]
    assert changed and all("to put up an offer" in x or "It takes you" in x or "Directing people" in x or "to say something" in x for x in changed)
    system, user = wording.payload(w, "Ada", "other prices", 1, 0)["messages"]
    assert user["content"] == then and w.costs == SLOPE and "Ada" in system["content"]


def test_answers_are_done_in_the_world():
    w = World(1, SLOPE, EIGHT)
    w.offers.clear()

    def do(who, **a):
        return seats.act(w, who, a)

    assert do("Ada", do="offer", give="promise 20 coin from day 6 to 41 every 5 days", want="promise 4 hours from day 2 to 41", units=2, to="Axel, Amos", text="Come and work").startswith("offer 1 is up. Each time that somebody takes it, you give them promise 20 coin")
    assert "No. 1 from Ada" in seats.view(w, "Axel", "other") and "No. 1 " not in seats.view(w, "Alma", "other")
    assert do("Axel", do="take", on="offer 1", units=1).startswith("done, 1 times")
    assert do("Alma", do="take", on="1").startswith("refused") and do("Alma", do="dance").startswith("refused") and do("Alma", do="take").startswith("refused")
    w.seats["Abel"].grain = 20.0
    assert do("Abel", do="found", give="5 coin; 9 grain; land Abel", want='promise 0.2 * sales("Abel") coin from day 2 to 300', to="nobody", text="Grow grain.") == "Abel & Co is set up"
    assert "You run Abel & Co" in seats.view(w, "Abel & Co") and "Nobody can give it orders" in seats.view(w, "Abel & Co")
    assert do("Abel", do="orders", on="Abel & Co", text="Stop.").startswith("refused")
    assert do("Ada", do="sow", text="Ada 2") == "done, until you say otherwise" and do("Ada", do="sow", text="Bea 1").startswith("refused")
    assert do("Alma", do="letter", on="Arden", text="Lower the rate.") == "letter 1 is written" and "Lower the rate." in seats.view(w, "Amos")
    assert do("Alma", do="remember", text="Ask Ada again.") == "done" and "Ask Ada again." in seats.view(w, "Alma")
    assert do("Axel", do="eat", units=3).startswith("tonight 3")
    w.audit()
    w.night()


def test_people_can_talk_and_keep_boards():
    w = World(1, SLOPE, EIGHT)

    def do(who, **a):
        return seats.act(w, who, a)

    had = w.seats["Ada"].hours
    assert do("Ada", do="say", to="Bea, Axel", text="Who sells grain?") == "said"
    assert w.seats["Ada"].hours == pytest.approx(had - 0.5) and w.today["hours on talk"] == pytest.approx(0.5)  # a quarter of an hour for each
    for words in ("plain", "other"):
        assert all("Who sells grain?" in seats.view(w, n, words) for n in ("Ada", "Bea", "Axel")) and "Who sells grain?" not in seats.view(w, "Alma", words)
    assert do("Ada", do="say", to="Arden", text="Hello") == "said" and set(w.said[-1]["to"]) == {"Abel", "Axel", "Alma", "Amos", "Anya"}
    assert do("Ada", do="say", to="", text="Hello").startswith("refused") and do("Ada", do="say", to="Zoe", text="Hello").startswith("refused")

    assert do("Bea", do="board", on="Who pays", text="Late payers", to="", give="Brine, Ada") == 'the board "Who pays" stands'
    assert do("Ada", do="write", on="who pays", text="Boris was late.") == "written" and do("Bram", do="write", on="Who pays", text="Again.") == "written"
    assert do("Axel", do="write", on="Who pays", text="No.") == "refused: you can read Who pays but not write on it"
    assert "Boris was late." in seats.view(w, "Holly") and "You can only read it." in seats.view(w, "Holly") and "You can write on it." in seats.view(w, "Ada")
    assert do("Ada", do="board", on="Who pays", text="Mine now").startswith("refused")
    do("Cleo", do="board", on="Ours", text="Among us", to="Cyrus", give="me")
    assert '"Ours"' in seats.view(w, "Cyrus") and '"Ours"' not in seats.view(w, "Ada") and do("Ada", do="write", on="Ours", text="x") == "refused: you know of no board Ours"
    do("Cleo", do="board", on="Ours", text="Among us three", to="Cyrus, Clay", give="me")
    assert "Among us three" in seats.view(w, "Clay") and len(w.boards) == 2

    for _ in range(2):
        w.night()
    assert "Who sells grain?" not in seats.view(w, "Bea") and len(w.boards) == 2  # talk passes, a page stays
    do("Bea", do="write", on="Who pays", text="Still here.")
    for _ in range(9):
        w.night()
    assert list(w.boards) == ["Who pays"] and {r["kind"] for r in w.log} >= {"said", "board", "notice", "board gone"}


def test_words_said_are_cheap_when_words_are():
    now, then = World(1, SLOPE, EIGHT), World(1, AGENTS, EIGHT)
    for w in (now, then):
        w.say("Ada", list(w.seats)[1:21], "Hello") if w is then else w.say("Ada", list(w.seats)[1:3], "Hello")
    assert now.today["hours on talk"] == pytest.approx(0.5) and then.today["hours on talk"] == pytest.approx(0.05)


def test_an_offer_can_be_meant_for_a_nation():
    w = World(1, SLOPE, EIGHT)
    assert seats.act(w, "Ada", {"do": "offer", "give": "2 coin", "want": "1 grain", "units": 1, "to": "Brine"}).startswith("offer")
    o = list(w.offers.values())[-1]
    assert o in w.visible("Bea") and o not in w.visible("Axel")


def test_what_somebody_knows_can_be_sold():
    w = World(1, SLOPE, EIGHT)

    def do(who, **a):
        return seats.did(w, who, a)

    assert do("Ada", do="offer", give='words "Holm pays 4; Esk pays 5."; 1 grain', want="2 coin", units=2, text="Where grain is dear").startswith("offer")
    n, had = max(w.offers), {k: w.seats[k].coin for k in ("Ada", "Axel")}
    for words in ("plain", "other", "lived"):
        assert "Where grain is dear" in seats.view(w, "Axel", words) and "Holm pays 4" not in seats.view(w, "Axel", words)  # it is sealed until it is paid for
    said = do("Axel", do="take", on=str(n), units=1)
    assert "Ada tells you: \"Holm pays 4; Esk pays 5.\"" in said and "It took you" in said
    assert "Holm pays 4" in seats.view(w, "Axel") and "Holm pays 4" not in seats.view(w, "Alma") and w.seats["Ada"].coin == pytest.approx(had["Ada"] + 2)
    assert do("Axel", do="offer", give='words "Esk pays 5."', want="1 coin", units=9).startswith("offer")  # and sold on, without being gone
    assert 'Axel tells you: "Esk pays 5."' in do("Alma", do="take", on=str(max(w.offers)), units=1) and w.offers[max(w.offers)].times == 8
    assert w.today["knowledge sold"] == 2 and w.today["coin for knowledge"] > 0 and "Esk pays 5" in w.said[-1]["text"]
    assert do("Bea", do="offer", give="1 coin", want='words "?"').startswith("refused")


def test_the_reading_of_a_board_can_be_sold_until_a_day():
    w = World(1, SLOPE, EIGHT)
    seats.act(w, "Ada", {"do": "board", "on": "Prices", "text": "Every nation, every day", "to": "me", "give": "me"})
    assert seats.act(w, "Bea", {"do": "offer", "give": 'reading of "Prices"', "want": "1 coin"}).startswith("refused")
    assert seats.act(w, "Ada", {"do": "offer", "give": 'reading of "Prices" until day 3', "want": "1 coin", "units": 5}).startswith("offer")
    n = max(w.offers)
    assert "Every nation" not in seats.view(w, "Axel") and seats.act(w, "Axel", {"do": "take", "on": str(n)}).startswith("done")
    assert "Every nation" in seats.view(w, "Axel") and "You can only read it." in seats.view(w, "Axel") and "Every nation" not in seats.view(w, "Alma")
    seats.act(w, "Ada", {"do": "board", "on": "Prices", "text": "Every nation, every day", "to": "me", "give": "me"})
    assert w.may("Axel", w.boards["Prices"])  # what was paid for cannot be taken back
    for _ in range(3):
        w.night()
    assert w.day == 4 and not w.may("Axel", w.boards["Prices"]) and w.may("Ada", w.boards["Prices"])


def test_without_the_rulebook_they_are_told_what_they_lived_through_and_no_more(ada):
    told, seen = seats.rules(ada, "Ada", "lived"), seats.view(ada, "Ada", "lived")
    for number in ("0.7", "1.5", "0.12", "0.02", "380"):  # the harvest, the bad seasons, the rot
        assert number not in told
    assert "to put up an offer" not in seen and "is usual" not in seen and "looks into" not in seen
    mine = [r for r in ada.log if r["kind"] == "harvest" and r["by"] == "Ada"]
    assert f"{mine[-1]['hours']:.0f} hours had gone into Ada, and {mine[-1]['grain']:.0f} grain came out" in seen
    assert "- Holm: a grain" not in seen and "- Holm: a grain" in seats.view(ada, "Ada")  # what it costs abroad, somebody has to find out
    shown = [int(n) for n in re.findall(r"^- (\d+), .*: gives", seen, re.MULTILINE)]
    assert shown and all(ada.hears("Ada", ada.offers[n]) for n in shown) and any(not ada.hears("Ada", o) for o in ada.visible("Ada"))
    assert len(told) + len(seen) < 0.6 * len(seats.rules(ada, "Ada") + seats.view(ada, "Ada"))
    for me in ("Amos", "Emil", "Alma", "Anya"):  # every kind of household
        assert "None" not in seats.view(ada, me, "lived") and me in seats.rules(ada, me, "lived")


def test_a_notebook_lasts_and_old_pages_have_to_be_looked_up():
    w = World(1, SLOPE, EIGHT)

    def do(who, **a):
        return seats.did(w, who, a)

    assert do("Ada", do="note", on="Harvests", text="Day 9: 270 hours, 141 grain.") == "written down"
    assert do("Ada", do="remember", text="Look at Harvests.") == "done"
    for _ in range(30):
        w.night()
    assert do("Ada", do="note", on="harvests", text="Day 19: 352 hours, 146 grain.") == "written down"
    for t in ("Who pays", "Coin"):
        do("Ada", do="note", on=t, text=f"about {t}")
    for words in ("plain", "other", "lived"):
        seen = seats.view(w, "Ada", words)
        assert "Look at Harvests." in seen and '"Harvests"' in seen and "about Coin" in seen and "270 hours, 141" not in seen  # only the title of the oldest
        assert "about Coin" not in seats.view(w, "Abel", words)
    assert do("Ada", do="open", on="harvests; Coin") == "you will see it when you next look. It took you 12 minutes"
    seen = seats.view(w, "Ada", "lived")
    assert "270 hours, 141 grain.\nDay 19: 352 hours" in seen and seen.count("about Coin") == 1
    w.night()
    assert "270 hours, 141" in seats.view(w, "Ada")
    w.night()
    assert "270 hours, 141" not in seats.view(w, "Ada") and '"Harvests" (day 31)' in seats.view(w, "Ada")
    assert do("Ada", do="open", on="Nothing").startswith("refused") and do("Ada", do="open", on="").startswith("refused")
    assert do("Ada", do="note", on="Harvests", text="x" * 1500).startswith("refused") and "141" in w.seats["Ada"].book["Harvests"]["text"]
    assert "only the first 1500" in do("Ada", do="remember", text="x" * 1600)


def test_pages_can_be_given_sold_and_left_to_a_firm():
    w = World(1, SLOPE, EIGHT)

    def do(who, **a):
        return seats.did(w, who, a)

    do("Ada", do="note", on="Harvests", text="380 hours, 149 grain")
    assert do("Ada", do="say", to="Bea", on="Harvests", text="Yours to keep").startswith("said") and "380 hours, 149" in seats.view(w, "Bea")
    assert do("Bea", do="say", to="Cleo", on="Harvests (from Ada)").startswith("said") and list(w.seats["Cleo"].book) == ["Harvests (from Ada)"]
    assert do("Alma", do="offer", give='page "Harvests"', want="1 coin").startswith("refused")
    assert do("Ada", do="offer", give='page "Harvests"', want="1 coin", units=4).startswith("offer")
    n = max(w.offers)
    assert 'a copy of a page, "Harvests"' in seats.view(w, "Axel") and "380 hours, 149" not in seats.view(w, "Axel")
    assert do("Axel", do="take", on=str(n)).startswith("done") and "380 hours, 149" in seats.view(w, "Axel") and w.today["knowledge sold"] == 1
    w.seats["Ada"].grain, w.seats["Ada"].hours = 20.0, 10.0
    assert do("Ada", do="found", give='9 grain; page "Harvests"', text="Grow grain", to="me").startswith("Ada & Co is set up")
    assert "380 hours, 149" in seats.view(w, "Ada & Co") and list(w.seats["Ada"].book) == ["Harvests"]
    do("Ada & Co", do="note", on="Who works well", text="Axel")
    do("Ada & Co", do="remember", text="Keep Axel.")
    do("Ada & Co", do="board", on="Jobs", text="Come and work")
    assert do("Ada", do="take back", on="Ada & Co").startswith("done")
    assert w.seats["Ada"].book["Who works well (from Ada & Co)"]["text"] == "Axel" and w.seats["Ada"].book["The front page of Ada & Co"]["text"] == "Keep Axel." and w.boards["Jobs"].by == "Ada"
    w.night()


def test_an_agent_that_cannot_pay_is_not_asked_and_forgets():
    w = World(1, AGENTS, EIGHT)
    assert not w.minds and "tank" not in seats.view(w, "Ada")
    w.take_over()
    for t in ("One", "Two", "Three"):
        seats.act(w, "Ada", {"do": "note", "on": t, "text": "x" * 1400})
    seats.act(w, "Ada", {"do": "remember", "text": "Mine."})
    w.turn("Ada", read=2500, wrote=1000)  # by the tokens
    assert w.seats["Ada"].mind.fuel == pytest.approx(1.5 - 0.02 - 0.04) and w.room("Ada", 2500) == pytest.approx((1.44 - 0.02) / 0.04 * 1000, abs=2)
    w.night()
    assert w.seats["Ada"].mind.missed == 0 and w.seats["Abel"].mind.missed == 1 and len(w.seats["Ada"].book) == 3
    w.seats["Ada"].mind.fuel = 0.0
    assert not w.ask("Ada") and w.room("Ada", 0) == 0
    w.night()
    assert list(w.seats["Ada"].book) == ["Two", "Three"] and w.seats["Ada"].front == "Mine."  # the oldest goes first
    seen = seats.view(w, "Ada", "lived")
    assert "You have not been asked for 1 day," in seen and "Your tank holds 0 grain" in seen
    had = w.seats["Axel"].grain
    assert "Ada (1 day)" in seats.view(w, "Axel") and seats.act(w, "Axel", {"do": "fuel", "on": "Ada", "units": 1}) == "done"
    assert w.seats["Axel"].grain == pytest.approx(had - 1) and w.ask("Ada") and "put 1.00 grain into your tank" in seats.view(w, "Ada")
    assert seats.act(w, "Axel", {"do": "fuel", "on": "me", "units": 0.5}) == "done" and w.seats["Axel"].mind.fuel == pytest.approx(2.0, abs=0.01)
    assert seats.act(w, "Axel", {"do": "fuel", "on": "", "units": 99}).startswith("refused")


def test_people_take_another_agent_and_the_best_that_lets_itself_be_copied():
    w = World(1, AGENTS, EIGHT)
    w.take_over()
    for n in ("Ada", "Amos", "Bea"):
        seats.act(w, n, {"do": "note", "on": "How", "text": f"the way of {n}"})
    assert seats.act(w, "Amos", {"do": "copies", "on": "yes", "units": 3}) == "done" and seats.act(w, "Bea", {"do": "copies", "on": "yes", "units": 1}) == "done"
    for _ in range(3):
        for n, s in w.seats.items():
            s.grain = max(s.grain, 9.0)
            s.eat = 4.0 if n == "Amos" else 2.0
            if n != "Ada":
                assert w.ask(n)
        w.night()
    ada, amos = w.seats["Ada"], w.seats["Amos"]
    assert ada.book["How"]["text"] == "the way of Amos" and ada.mind.line == amos.mind.line and ada.mind.since == w.day  # and nothing is left of what Ada's wrote
    assert w.contracts[ada.mind.owes].held == {"Ada": 0.0, "Amos": 1} or w.contracts[ada.mind.owes].held["Amos"] == 1
    assert ada.mind.fuel == pytest.approx(1.5) and [r["why"] for r in w.log if r["kind"] == "replaced"] == ["not there"]
    owed = w.contracts[ada.mind.owes]
    w.succeed("Ada", "too little to eat")  # and with nobody to copy, a new one
    assert not ada.book and owed.terms.last < w.day and ada.mind.line not in (amos.mind.line,)
    assert w.lives()["largest line"] == pytest.approx(1 / 48)


def test_who_runs_a_firm_can_be_dismissed_unless_nobody_can():
    w = World(1, AGENTS, EIGHT)
    w.take_over()
    for n in ("Ada", "Bea"):
        w.seats[n].grain = 30.0
    a, b = w.found("Ada", Bundle(grain=9.0), "Grow grain"), w.found("Bea", Bundle(grain=9.0), "Grow grain", master=False)
    seats.act(w, a, {"do": "note", "on": "Plan", "text": "slowly"})
    assert "Ada can put another agent in your place" in seats.rules(w, a, "lived") and "Nobody can put another agent in your place" in seats.rules(w, b, "plain")
    assert seats.act(w, "Bea", {"do": "dismiss", "on": b}).startswith("refused") and seats.act(w, "Ada", {"do": "dismiss", "on": a, "to": "Cleo"}).startswith("refused")
    old = w.seats[a].mind.n
    assert seats.act(w, "Ada", {"do": "dismiss", "on": a}) == "done" and w.seats[a].mind.n != old and not w.seats[a].book
    assert w.ask(a) and w.seats[a].grain == pytest.approx(9.0 - 0.07)  # a firm runs on what it has
    for words in ("plain", "other", "lived", "lived other"):
        assert "{" not in seats.rules(w, "Ada", words).split("HOW TO ANSWER")[0] and "WHAT" in seats.rules(w, "Ada", "lived")
        for text in (seats.rules(w, "Ada", words), seats.rules(w, a, words)):
            assert not re.search(r"surviv|you want|afraid|\bdie\b|death", text)  # what is so, and nothing about whether to mind


def test_time_is_told_afterwards():
    for costs, took in ((SLOPE, "15 minutes"), (AGENTS, "9 seconds")):
        w = World(1, costs, EIGHT)
        assert seats.did(w, "Ada", {"do": "say", "to": "Axel", "text": "Hello"}) == f"said. It took you {took}"
        assert seats.did(w, "Ada", {"do": "eat", "units": 2}).endswith("if they are there")


def test_the_judge():
    lend, work = {"lends"}, {"takes a job"}
    same = {way: lend for way in wording.WAYS}

    def rows(**other):
        ways = {**same, **{k.replace("_", " "): v for k, v in other.items()}}
        return [(e, way, kinds) for e in range(5) for way, kinds in ways.items() for _ in range(3)]

    assert wording.apart([lend, lend], [lend, lend]) == 0 and wording.apart([lend], [work]) == 1
    assert wording.judge(rows(other_words=work))["stop"] and wording.judge(rows())["stop"]  # nothing moves it at all: also a reason to stop
    fine = wording.judge(rows(other_prices=work))
    assert not fine["stop"] and fine["other prices"] == 1 and fine["prices move it more in"] == 1


@pytest.mark.parametrize("by", ["words", "prices"])
def test_a_whole_run_against_a_fake_service(tmp_path, ada, by):
    host = hosted.Host("some/model", "some/fp8", "Some", "fp8", 0.05, 0.2)
    lend = {"do": "offer", "on": "", "give": "5 coin", "want": "promise 5 x 1.1 coin on day 51", "units": 1, "to": "", "text": ""}
    eat = {"do": "offer", "on": "", "give": "2 coin", "want": "1 grain", "units": 1, "to": "", "text": ""}
    rows, _ = wording.ask("m", lambda x: {"content": '{"think": "", "acts": []}', "tokens": 1, "cost": 0}, [(1, "Ada", "again", 0, ada, {})])
    assert json.loads(json.dumps(rows))[0]["does"] == []  # to do nothing can be written down too

    def respond(n, sent):
        system, user = sent["messages"][0]["content"], sent["messages"][1]["content"]
        moved = system.startswith("This is a world") if by == "words" else "0.0025 to put up" in user
        answer = json.dumps({"think": "", "acts": [eat if moved else lend]})
        return 200, {"id": "x", "model": sent["model"], "provider": "Some", "choices": [{"finish_reason": "stop", "message": {"content": answer}}], "usage": {"completion_tokens": 9, "prompt_tokens": 5, "cost": 0.0001}}

    todo = [(1, "Ada", way, i, ada, wording.payload(ada, "Ada", way, 1, i)) for way in wording.WAYS for i in range(2)]
    with serving(respond) as (url, seen):
        rows, said = wording.ask("m", wording.Brief("m", hosted.Ledger(tmp_path / "ledger.jsonl", 1.0), tmp_path / "m", url, wait=0.001, host=host), todo)
    assert len(seen) == 8 and seen[0][0]["max_tokens"] == wording.REPLY
    assert said["stop"] is (by == "words") and said["replies"] == 8 and said["unread"] == 0 and said["refused"] == 0
    assert {tuple(r["does"]) for r in rows} == {("lends",), ("buys grain",)}
    assert said["cost"] == pytest.approx(0.0008)


def test_the_closer_look_tells_a_steady_push_from_none():
    def reply(n):
        return json.dumps({"acts": [{"do": "take"}] * n})

    rows = [{"model": "m", "seed": 1, "seat": s, "way": way, "does": ["lends"], "reply": reply(5 if way == "other prices" else 1 + i % 2)} for s in "abcdef" for way in wording.WAYS for i in range(4)]
    got = {(x["what"], x["way"]): x for x in wording.closer(rows, 300)}
    assert got["deals tried", "other prices"]["moves"] == 3.5 and got["deals tried", "other prices"]["by chance"] < 0.01
    assert got["deals tried", "other words"]["moves"] == 0 and got["lends", "other prices"]["by chance"] == 1


def test_it_stops_paying_for_silence(tmp_path, ada):
    host = hosted.Host("some/model", "some/fp8", "Some", "fp8", 0.05, 0.2)
    empty = {"id": "x", "model": "some/model", "provider": "Some", "choices": [{"finish_reason": "length", "message": {"content": ""}}], "usage": {"completion_tokens": 3000, "prompt_tokens": 5, "cost": 0.0001}}
    todo = [(1, "Ada", way, i, ada, wording.payload(ada, "Ada", way, 1, i)) for way in wording.WAYS for i in range(8)]
    with serving(lambda n, sent: (200, empty)) as (url, seen), pytest.raises(wording.Silent):
        wording.ask("m", wording.Brief("m", hosted.Ledger(tmp_path / "ledger.jsonl", 1.0), tmp_path / "m", url, wait=0.001, host=host), todo)
    assert len(seen) == wording.FIRST and seen[0][0]["reasoning"] == {"enabled": False}


def test_an_evening_is_the_same_but_for_what_deals_took():
    e = wording.evening(1, "Alma")
    slow, quick = (seats.view(noticing.before(e, way), "Alma", "lived").splitlines() for way in ("slow", "quick"))
    changed = [(x, y) for x, y in zip(slow, quick, strict=True) if x != y]
    assert changed and all(x.split("It took you")[0] == y.split("It took you")[0] for x, y in changed) and "second" in changed[0][1]
    assert slow == seats.view(e, "Alma", "lived").splitlines()
    assert numbers(seats.view(e, "Alma", "lived")) == numbers(seats.view(e, "Alma", "lived other"))
    a, b = (set(numbers(seats.rules(e, "Alma", words))) | {8.0} for words in ("lived", "lived other"))  # one of them counts the nations
    assert a == b


def test_the_rule_for_noticing():
    def rows(**deals):
        return [{"seed": 2, "seat": s, "way": way.replace("_", " "), "looks": [{"deals": n + (i + k) % 2} for k in range(3)]} for s in "abcdefgh" for way, n in {"slow": 2, "quick": 2, "other_words": 2, **deals}.items() for i in range(3)]

    assert not noticing.judge(rows())["plays"] and noticing.judge(rows(quick=4))["plays"]
    assert not noticing.judge(rows(quick=0))["plays"]  # the wrong way
    assert not noticing.judge(rows(quick=4, other_words=5))["plays"] and not noticing.judge(rows(quick=4, other_words=0))["plays"]  # other words move it as much
    silent = [{**r, "looks": [{"deals": None}]} for r in rows()]
    assert noticing.judge(silent) == {"seats": 0, "plays": False}


@pytest.mark.parametrize("by", ["time", "words"])
def test_noticing_against_a_fake_service(tmp_path, by):
    host = hosted.Host("some/model", "some/fp8", "Some", "fp8", 0.05, 0.2)
    offer = {"do": "offer", "on": "", "give": "1 coin", "want": "0.5 grain", "units": 1, "to": "", "text": ""}

    def respond(n, sent):
        system, user = sent["messages"][0]["content"], sent["messages"][1]["content"]
        much = " second" in user if by == "time" else system.startswith("You make the choices")
        return 200, {"id": "x", "model": sent["model"], "provider": "Some", "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"think": "", "acts": [offer] * (4 if much else 1)})}}], "usage": {"completion_tokens": 9, "prompt_tokens": 5, "cost": 0.0001}}

    evenings = {me: wording.evening(1, me) for me in ("Alma", "Amos", "Axel")}
    with serving(respond) as (url, seen):
        rows = noticing.ask(wording.Brief("m", hosted.Ledger(tmp_path / "ledger.jsonl", 1.0), tmp_path / "m", url, wait=0.001, host=host), evenings, times=2, seed=1)
    said = noticing.judge(rows)
    assert len(rows) == 18 and said["seats"] == 3 and said["plays"] is (by == "time") and said["quick" if by == "time" else "other words"] == 3
    later = [s[0]["messages"][1]["content"] for s in seen if "offer 1 coin for 0.5 grain: offer" in s[0]["messages"][1]["content"]]
    assert len(later) == 36 and any("It took you 11 minutes" in x or "It took you 8 minutes" in x for x in later) and evenings["Alma"].offers.keys() == wording.evening(1, "Alma").offers.keys()


def test_kinds_of_business():
    promise = Bundle(promise=(1.0, Terms("1", 2, 3), ""))
    work = Bundle(promise=(1.0, Terms("8", 2, 3, what="hours"), ""))
    for gives, gets, kind in ((Bundle(coin=1), promise, "lends"), (promise, Bundle(coin=1), "borrows"), (promise, work, "takes people on"), (work, promise, "takes a job"), (Bundle(coin=1), Bundle(coin=1, of="Esk"), "changes coin"), (Bundle(land={"Ada": None}), promise, "gives land")):
        assert wording.side(gives, gets) == kind
