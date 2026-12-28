"""What agents read says what is so, and what they write is carried out (scripts/swarm/valley/page.py, live.py). No model is asked anything here."""

import json
import re

import pytest

from scripts.swarm.valley import first, live, page, reading
from scripts.swarm.valley.game import CHEAP, DEAR, SEATS, Valley, again

BLANK = dict.fromkeys(page.FIELDS, "") | {"lines": []}


def do(g, who, **a):
    shown = []
    return page.carry(g, who, [BLANK | a], shown)[0], shown


def line(who, gives, to, when="now", if_="", asks=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": if_, "asks": asks}


def test_the_page_puts_no_ideas_into_anybodys_head():
    g = first.morning(207).g
    text = (page.rules(g) + " ".join(page.view(g, n) for n in SEATS)).lower()
    for word in ("loan", "lend", "credit", "debt", "bank", "saver", "trader", "farm", "firm", "employ", "wage", "salary", "invest", "share", "stock", "bond", "insur", "option", "fund", "interest", "profit", "market", "company", "boss", "staff", "hire", "rent", "contract", "example", "should"):
        assert not re.search(rf"\b{word}", text), word
    assert text.count("lent") == text.count("lent by") + text.count("lent to") <= 2


def test_everybody_reads_the_same_rules_and_only_the_price_of_a_word_differs():
    a, b = (page.rules(first.morning(207, v).g).split("\n") for v in ("dear", "cheap"))
    other = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    assert len(other) == 1 and other[0][0].replace("costs 0.012 *", "costs 0.00012 *") == other[0][1]
    assert "gets from deal" not in page.rules(first.morning(207, "cheap and flat").g) and "got(5)" not in page.rules(first.morning(207, "cheap and flat").g)


def test_everybody_sees_their_own_and_nobody_elses():
    g = live.Table(None, 207, "dear").g
    seen = {n: page.view(g, n) for n in SEATS}
    assert "upper 1:" in seen["Cleo"] and "lower 1:" in seen["Dean"] and "pit 1:" in seen["Moss"]
    assert not any(re.search(r"(upper|lower|pit) 1:", seen[n]) for n in SEATS if n not in ("Cleo", "Dean", "Moss"))
    assert all(seen[n].startswith(f"You are {n}.") and g.lore in seen[n].split("YOUR NOTES")[1] for n in SEATS)
    for n in SEATS:
        assert f"{g.stock(n, 'coin'):.4g} coin" in seen[n]
    g.offer("Cora", [line("Cora", "3 coin", "Penn")])
    assert "Still to sign: Penn" in page.view(g, "Penn") and "3 coin" in page.view(g, "Penn") and "offer" not in page.view(g, "Hale").split("OFFERS THAT STAND")[1].split("THE VALLEY")[0]


def test_all_that_can_be_done_can_be_done():
    g = Valley(3, CHEAP)
    for n in SEATS:
        g.move("grain", "*before", n, 50, "test")
    s = g.raw[0]
    g.move(s, "*before", "Cora", 9, "test")

    def ok(who, **a):
        came = do(g, who, **a)[0]
        return came, ": refused: " not in came

    did = [
        ok("Cora", do="work", text=f"make bowl of 2 {s}"),
        ok("Cora", do="eat", much="3 grain"),
        ok("Cora", do="tell", to="Fern and Dean", text="good morning"),
        ok("Cora", do="tell", to="all", text="good morning"),
        ok("Cora", do="note", name="a", text="b"),
        ok("Cora", do="board", name="square"),
        ok("Cora", do="write", name="square", text="hello"),
        ok("Cora", do="offer", name="square", times="2", days="3", lines=[line("Cora", "1 coin", "you"), line("you", "2 grain", "Cora")]),
        ok("Cora", do="purse", name="Pot", to="Cora, Lark", much="1"),
        ok("Cora", do="offer", lines=[line("Cora", "5 coin", "Pot")]),
        ok("Lark", do="offer", lines=[line("Fern", "a day's work", "Lark", "every day from 1"), line("Lark", "3 coin", "Fern", "every day from 1", "kept(1)")], ends="Lark or Fern"),
        ok("Fern", do="sign", on="offer 3"),
        ok("Nye", do="offer", lines=[line("Nye", "asked(1) coin", "Penn", "every day from 1 to 9", asks="Penn"), line("Penn", "1 coin", "Nye", "every day from 1 to 9", "says('Hale')")]),
        ok("Nye", do="offer", lines=[line("Nye", "asked(1) coin", "Penn", "today", asks="Penn")]),
        ok("Nye", do="take back", on="5"),
        ok("Penn", do="sign", on="4"),
        ok("Lark", do="say work", to="Fern", text="nothing"),
        ok("Hale", do="stay home"),
        ok("Lark", do="let go", name="Pot"),
    ]
    assert all(good for _, good in did), did
    shown = do(g, "Iris", do="read", name="square")[1]
    assert shown[0][1][0][2] == "hello" and "offer 1" in shown[0][1][1][2] and "READ ON THE BOARD square" in page.view(g, "Iris", shown=shown)
    n = next(d.n for d in g.deals.values() if "Penn" in d.parties and "Nye" in d.parties)
    more = [ok("Iris", do="sign", on="1"), ok("Penn", do="ask", on=str(n), line="1", much="4"), ok("Hale", do="say yes", on=str(n), line="2")]
    assert all(good for _, good in more), more
    coin = g.stock("Penn", "coin")
    g.night()
    assert g.stock("Penn", "coin") == coin + 4 - 1 and g.days[0]["eaten"]["Cora"] == 3
    t = next(t.n for t in g.things.values() if t.shape == "bowl")
    more = [ok("Cora", do="home", on=str(t)), ok("Lark", do="end", on=str(next(d.n for d in g.deals.values() if "Fern" in d.parties))), ok("Cora", do="note", name="a")]
    assert all(good for _, good in more) and "a" not in g.seats["Cora"].notes, more


def test_a_slip_is_refused_in_words_and_changes_nothing():
    g = first.morning(207).g
    had = {w: dict(v) for w, v in g.stocks.items()}
    for a in ({"do": "sign", "on": "999"}, {"do": "sign"}, {"do": "work", "text": "sleep well"}, {"do": "work", "text": "upper 99"}, {"do": "dance"}, {"do": "tell", "to": "Bob", "text": "hi"}, {"do": "offer", "lines": []}, {"do": "offer", "lines": [line("Fern", "a day's work", "Cleo", "every day from 22")]}, {"do": "engine", "on": "1", "text": "upper 1"}, {"do": "say work", "to": "Fern", "text": "upper 1"}, {"do": "read", "name": "x"}, {"do": "note", "name": "n", "text": "x" * 7000}, {"do": "note", "name": "n"}, {"do": "eat"}):
        assert ": refused: " in do(g, "Penn", **a)[0], a
    assert had == {w: dict(v) for w, v in g.stocks.items()}


def test_what_is_said_and_what_the_night_brings_is_read_once():
    t = live.Table(None, 207, "cheap")
    g = t.g
    t.seen = dict.fromkeys(SEATS, len(g.log))
    g.tell("Penn", ["Iris"], "a strange word")
    assert t.fresh("Iris") and not t.fresh("Hale") and "a strange word" in t.payload("Iris", 1)["messages"][1]["content"]
    t.seen["Iris"] = len(g.log)
    assert not t.fresh("Iris") and "a strange word" not in t.payload("Iris", 2)["messages"][1]["content"]
    t.came["Iris"] = ["sign 4: refused: no"]
    assert t.fresh("Iris")


@pytest.mark.parametrize("version", ["dear", "cheap"])
def test_a_history_with_somebody_who_costs_nothing(version):
    t = live.Table(None, 207, version)
    t.ask = live.stand_in(t)
    t.play(8)
    g = t.g
    assert g.day == first.BEFORE + 9 and all(len([x for x in t.turns if x["who"] == n and x["look"] == 1]) == 8 for n in SEATS)
    leads = [x["who"] for x in t.turns if x["day"] == 21 and x["look"] == 1]
    assert set(leads[:4]) == {"Cleo", "Dean", "Moss", "Wren"}, "whoever runs a ground looks first"
    assert any(e["kind"] == "directed" and e["day"] > 20 for e in g.log) and any(e["kind"] == "did" and e["deal"] and e["named"] and e["day"] > 20 for e in g.log)
    w = again(g)
    assert w.books == g.books and w.word == (DEAR if version == "dear" else CHEAP)
    x = live.kept(t, "stand-in", version, 207)
    assert x["went"]["days"] == 8 and x["went"]["not readable"] == 0 and json.dumps(x)
    assert reading.report(g, 21)["brought a day"] > 10


def test_a_history_can_be_watched_and_only_as_it_was():
    from scripts.swarm.valley import view

    t = live.Table(None, 207, "dear")
    t.ask = live.stand_in(t)
    t.play(4)
    x = json.loads(json.dumps(live.kept(t, "stand-in", "dear", 207)))
    v = view.history(x)
    assert len(v["days"]) == first.BEFORE + 4 and json.dumps(v)
    assert sum(len(d["turns"]) for d in v["days"]) == len(t.turns)
    now = v["days"][-1]
    assert now["have"]["Cora"]["coin"] == round(t.g.stock("Cora", "coin"), 1) and now["sum"]["for others"] >= 1
    assert all(v["deals"][n]["lines"] for n in now["on"])
    x["books"][-1][4] += 1
    with pytest.raises(SystemExit, match="as it was"):
        view.rebuild(x)


def test_an_answer_that_cannot_be_read_does_nothing_and_an_empty_one_is_a_choice():
    assert live.heard({"content": ""}) is None and live.heard({"content": '{"think": "x", "acts": "none"}'}) is None and live.heard({"content": '{"think": "x", "acts": [{"to": "a"}]}'}) is None
    assert live.heard({"content": '{"think": "x", "acts": []}'}) == ("x", [])


def test_nobody_plays_before_the_quiz_has_been_passed_on_this_very_page(tmp_path, monkeypatch):
    from scripts.swarm.valley import quiz

    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    assert quiz.missing(["a"])
    rules = page.rules(first.morning(207).g)
    (tmp_path / "quiz.json").write_text(json.dumps({"rules": rules, "wrong": {"a": [], "b": ["80% of errands"]}}))
    assert not quiz.missing(["a"]) and "errands" in quiz.missing(["b"]) and quiz.missing(["c"])
    (tmp_path / "quiz.json").write_text(json.dumps({"rules": rules + "!", "wrong": {"a": []}}))
    assert "changed" in quiz.missing(["a"])


def test_whoever_stays_at_home_is_told_so_and_not_something_else():
    g = first.morning(207).g
    since = len(g.log)
    d = g.work_of("Fern")[0]
    do(g, "Fern", do="work", text="upper 2")
    do(g, "Fern", do="stay home")
    g.night()
    for who, says in (("Fern", "you stayed at home, and did no work for Cleo"), ("Cleo", "Fern stayed at home, and did no work for you")):
        told = "\n".join(page.news(g, who, since))
        assert says in told and "does not run" not in told and f"not kept, deal {d.n} line" in told


def test_a_plan_that_comes_to_nothing_is_said_to_come_to_nothing():
    g = first.morning(207).g
    warned = {n: "comes to nothing" in do(g, n, do="work", text="upper 2")[0] for n in ("Cleo", "Fern", "Penn")}
    assert warned == {"Cleo": False, "Fern": False, "Penn": True}
