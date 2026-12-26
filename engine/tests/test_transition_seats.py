"""What a seat is told and how it answers, and the test of words against prices. Nothing here costs money."""

import json
import re
from collections import Counter

import pytest

from engine.tests.test_firms_hosted import serving
from scripts.swarm.firms import hosted
from scripts.swarm.transition import seats, wording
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

    assert do("Ada", do="offer", give="promise 20 coin from day 6 to 41 every 5 days", want="promise 4 hours from day 2 to 41", units=2, to="Axel, Amos", text="Come and work") == "offer 1 is up"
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


def test_kinds_of_business():
    promise = Bundle(promise=(1.0, Terms("1", 2, 3), ""))
    work = Bundle(promise=(1.0, Terms("8", 2, 3, what="hours"), ""))
    for gives, gets, kind in ((Bundle(coin=1), promise, "lends"), (promise, Bundle(coin=1), "borrows"), (promise, work, "takes people on"), (work, promise, "takes a job"), (Bundle(coin=1), Bundle(coin=1, of="Esk"), "changes coin"), (Bundle(land={"Ada": None}), promise, "gives land")):
        assert wording.side(gives, gets) == kind
