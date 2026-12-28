"""Worlds that differ in one circumstance, larger valleys, and what is recognised in them (scripts/swarm/valley/first.py, forms.py)."""

import json

import pytest

from scripts.swarm.valley import first, forms, live, page, quiz
from scripts.swarm.valley.game import CHEAP, DEAR, HAMLETS, NEED, Refused, Valley, again
from scripts.swarm.valley.players import Style


def x(who, gives, to, when="now", if_="", asks=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": if_, "asks": asks}


def deal(g, by, rows, *signers, **how):
    o = g.offer(by, rows, **how)
    for s in signers:
        o = g.sign(s, o.n) or o
    return o


def world():
    g = Valley(1, CHEAP)
    for n in g.seats:
        g.move("coin", "*before", n, 500, "test")
        g.move("grain", "*before", n, 60, "test")
    return g


def test_everything_that_is_not_said_is_as_it_was():
    a, b = first.morning(207, "dear").g, first.morning(207, "dear lean big kept old daily plain x1").g
    assert a.books == b.books and page.rules(a) == page.rules(b) and all(page.view(a, n) == page.view(b, n) for n in a.seats)
    for wrong in ("lean", "dear cheap", "dear lean plenty", "dear rich", "dear dear", "dear x3"):
        with pytest.raises(ValueError):
            first.terms(wrong)


def test_each_circumstance_changes_its_own_sentences_and_no_other():
    base = page.rules(first.morning(207, "dear").g).split("\n")
    for word, says in {"cheap": "0.00012", "plenty": "needs 1 grain", "small": "size/40 times", "loose": "hold it back", "vast": "up to 160", "waits": "let go by"}.items():
        now = page.rules(first.morning(207, word if word == "cheap" else f"dear {word}").g).split("\n")
        other = [b for b in now if b not in base]
        assert 1 <= len(other) <= 2 and says in " ".join(other), word


def test_plenty_means_that_households_need_half():
    a, b = first.morning(207, "dear").g, first.morning(207, "dear plenty").g
    assert all(b.needs(n, d) == a.needs(n, d) / 2 for n in a.seats for d in range(21, 60)) and {n: s.table for n, s in live.Table(None, 207, "dear plenty").g.seats.items()} == dict.fromkeys(a.seats, NEED / 2)


def test_an_engine_can_start_small_or_grow_vast():
    def does(version, size):
        g = first.morning(207, version).g
        t = next(t for t in g.things.values() if t.shape == "engine")
        t.size = size
        return g.good(t) / (g.has(t.stuff, "moves") / 100)

    assert [round(does("dear", s), 3) for s in (20, 40, 160)] == [0.125, 1, 1]
    assert [round(does("dear small", s), 3) for s in (20, 40, 160)] == [0.5, 1, 1]
    assert [round(does("dear vast", s), 2) for s in (20, 40, 160, 500)] == [0.12, 1, 5.66, 5.66]


def test_with_nothing_inherited_nobody_owes_or_works_for_anybody():
    g = first.morning(207, "dear bare").g
    assert not any(d.alive(g.day) for d in g.deals.values()) and not g.owed and not any(g.work_of(n) for n in g.seats)
    assert {n: (r.owner, r.run) for n, r in g.grounds.items()} == {n: (w, w) for n, _, _, w in HAMLETS[0][1]}
    before = {n: g.stock(n, "coin") for n in g.seats}
    for _ in range(12):
        g.night()
        g.audit()
    assert {n: g.stock(n, "coin") for n in g.seats} == before and again(g).books == g.books


def test_a_promise_can_be_held_back_only_where_promises_can_be_broken():
    for version, broken in (("dear", False), ("dear loose", True)):
        g = first.morning(207, version).g
        for n in ("Fern", "Cora"):
            g.move("coin", "*before", n, 100, "test")
        d = deal(g, "Fern", [x("Cora", "20 coin", "Fern"), x("Fern", "25 coin", "Cora", f"day {g.day + 1}")], "Cora")
        since = len(g.log)
        came = page.carry(g, "Fern", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "hold back", "on": str(d.n), "line": "2"}], [])[0]
        assert (": refused: " in came) != broken and ("Fern holds back" in " ".join(page.news(g, "Cora", since))) == broken
        for _ in range(3):
            g.night()
            g.audit()
        assert d.kept[2] != broken and d.paid[2] == (0 if broken else 25) and [o["left"] for o in g.owed if o["deal"] == d.n] == [25] * broken
        if broken:
            with pytest.raises(Refused):
                g.hold("Cora", d.n, 2)
            assert not g.hold("Fern", d.n, 2)
            g.night()
            assert d.paid[2] == 25


def test_a_history_in_which_a_promise_was_held_back_plays_out_the_same():
    g = first.morning(207, "dear loose").g
    n, k = next((n, k) for n, d in g.deals.items() if d.alive(g.day) for k, a in enumerate(d.lines, 1) if a.kind == "amount" and a.last is not None and a.last > g.day + 5 and a.who in g.seats and not a.asks)
    assert g.hold(g.deals[n].lines[k - 1].who, n, k)
    for _ in range(4):
        g.night()
    g.audit()
    assert again(g).books == g.books and again(g).held == g.held == {(n, k)}


def test_what_a_deal_is_is_seen_from_what_it_does():
    def is_(*rows, signers=("Cora",), by="Fern", **how):
        g = world()
        if how.pop("purse", None):
            g.open_purse("Nye", "Box", ["Nye"])
        return forms.kinds(g, deal(g, by, list(rows), *signers, **how).n), g

    both = {"ends": ("Fern", "Cora")}
    assert is_(x("Fern", "5 coin", "Cora"), x("Cora", "2 grain", "Fern"))[0] == set()
    assert is_(x("Fern", "a day's work", "Cora", "every day from 1"), x("Cora", "9 coin", "Fern", "every day from 1", "kept(1)"), **both)[0] == {"people kept on"}
    assert is_(x("Fern", "a day's work on upper 3", "Cora", "today"), x("Cora", "9 coin", "Fern", "today", "kept(1)"))[0] == {"people hired for a job"}
    assert is_(x("Cora", "50 coin", "Fern"), x("Fern", "3 coin", "Cora", "every day from 5 to 24"))[0] == {"credit"}
    assert is_(x("Cora", "50 coin", "Fern"), x("Fern", "0.1*sold('Fern') coin", "Cora", "every 5 days from 5 to 60"))[0] == {"a part in what comes"}
    assert is_(x("Cora", "50 coin", "Fern"), x("Fern", "min(asked(2), 50 - paid(2)) coin", "Cora", "every day from 2 to 60", asks="Cora"))[0] == {"a deposit"}
    assert is_(x("Cora", "1 coin", "Fern", "every day from 1 to 60"), x("Fern", "6 grain", "Cora", "every day from 1 to 60", asks="Cora"))[0] == {"cover"}
    assert is_(x("Cora", "1 coin", "Fern", "every day from 1 to 60"), x("Fern", "6 grain", "Cora", "every day from 1 to 60", "brought('upper field') < 9"))[0] == {"cover"}
    assert is_(x("Cleo", "the upper field until day 40", "Cora"), x("Cora", "2 coin", "Cleo", "every day from 1 to 40"), by="Cleo")[0] == {"letting"}
    assert "a pledge" in is_(x("Cora", "50 coin", "Cleo"), x("Cleo", "60 coin", "Cora", "day 20"), x("Cleo", "the upper field", "Cora", "day 21", "behind('Cleo', 'coin') > 0"), by="Cleo")[0]
    assert "a vote" in is_(x("Cora", "50 coin", "Fern", "once from 2 to 9", "most('Moss', 'Dean', 'Nye')"), x("Fern", "1 coin", "Cora"))[0]
    assert "a common purse" in is_(x("Cora", "5 coin", "Box"), x("Fern", "5 coin", "Box"), signers=("Cora", "Nye"), purse=True)[0]
    _, g = is_(x("Cora", "50 coin", "Fern"), x("Fern", "3 coin", "Cora", "every day from 5 to 24"))
    a = deal(g, "Cora", [x("Cora", "what Cora gets from deal 1", "Lark"), x("Lark", "40 coin", "Cora")], "Lark")
    b = deal(g, "Lark", [x("Lark", "what Cora gets from deal 1", "Dean"), x("Dean", "45 coin", "Lark")], "Dean")
    assert forms.kinds(g, a.n) == {"a claim sold"} and forms.kinds(g, b.n) == {"a claim sold", "a claim sold on"}
    d = deal(g, "Reed", [x("Reed", "a day's work", "Cleo", "every day from 1"), x("Cleo", "9 coin", "Reed", "every day from 1", "kept(1)")], "Cleo", ends=("Reed", "Cleo"))
    g.end("Cleo", d.n)
    assert forms.kinds(g, d.n) == {"people kept on"}, "that it was ended on its first day does not make it something else"


def test_what_people_left_behind_is_recognised():
    f = forms.forms(first.morning(207).g)
    assert {k: v["deals"] for k, v in f.items() if k in forms.KINDS} == {"people kept on": 5, "credit": 4, "a part in what comes": 1, "a deposit": 3, "letting": 1}


@pytest.mark.parametrize("many", [2, 4])
def test_larger_valleys_hold_together(many):
    s = first.morning(5, f"cheap plenty x{many} waits")
    s.style = Style("keep", "lend")
    for _ in range(15):
        s.day()
    g = s.g
    g.audit()
    assert len(g.seats) == 12 * many and len(g.grounds) == 4 * many and again(g).books == g.books
    text = page.rules(g)
    assert all(n in text for n in g.seats) and "None" not in text and {2: "Twenty-four", 4: "Forty-eight"}[many] in text
    one = [Valley(5, DEAR, False, n) for n in (1, many)]
    assert all(one[0].effort(n, f, d) == one[1].effort(n, f, d) and one[0].needs(n, d) == one[1].needs(n, d) for n in one[0].seats for f in one[0].grounds for d in range(1, 9))


def test_whoever_waits_is_left_alone_until_something_calls():
    t = live.Table(None, 207, "cheap waits")
    asked = []

    def ask(p):
        _, day, look, who = p["seed"].rsplit(" ", 3)
        asked.append((int(day), int(look), who))
        acts = [{"do": "wait", "days": "5"}] if who not in ("Cleo", "Dean", "Moss", "Wren") else []
        if (day, who, look) == ("23", "Cleo", "1"):
            acts = [{"do": "tell", "to": "Penn", "text": "come"}, {"do": "tell", "to": "all", "text": "listen"}]
        return {"content": json.dumps({"think": "", "acts": acts}), "raw": "", "tokens": 0, "prompt_tokens": 0, "finish": "stop"}

    t.ask = ask
    for n in t.g.seats:
        t.g.move("grain", "*before", n, 200, "test")
    t.play(6)
    seen = {n: [d for d, look, w in asked if w == n and look == 1] for n in t.g.seats}
    assert seen["Lark"] == [21, 26] and 23 in seen["Penn"] and seen["Cleo"] == [21, 22, 23, 24, 25, 26]
    with pytest.raises(Refused):
        live.Table(None, 207, "cheap").g.wait("Penn", 3)


def tells(g, who, what, to):
    return page.carry(g, who, [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "tell", "to": to, "text": what}], [])


def test_every_new_sentence_of_the_quiz_is_played_out():
    g = first.morning(quiz.VALLEY, f"dear {quiz.WORLD}").g
    did = {}
    farm = next(r for r in g.grounds.values() if r.brings == "grain")
    job = next(j for j in g.jobs(farm.name) if not j.hard)
    stuff = next(s for s in g.stuffs if g.has(s, "moves") > 20)
    brought = []
    for size in (40.0, 160.0):
        w = first.morning(quiz.VALLEY, f"dear {quiz.WORLD}").g
        u = next(iter(w.things.values()))
        u.shape, u.stuff, u.size, u.owner, u.run = "engine", stuff, size, farm.run, farm.run
        w.move("grain", "*before", farm.run, 50, "test")
        w.plan(farm.run, job.name, engine=u.n)
        w.night()
        brought.append([e for e in w.log if e["kind"] == "work" and e["who"] == f"engine {u.n}" and e["day"] > first.BEFORE])
    did["a vast engine"] = brought[1][0]["units"] / brought[0][0]["units"] > 5
    did["one job each"] = len(brought[1]) == 4
    for n in ("Lark", "Penn"):
        g.move("grain", "*before", n, 80, "test")
    page.carry(g, "Lark", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": do, "days": "5"} for do in ("stay home", "wait")], [])
    home = []
    for _ in range(6):
        home.append(g.seats["Lark"].away)
        g.night()
    did["waits at home"] = home == [True] * 5 + [False]
    for name, to in (("waits, and all are told", "all"), ("waits, and is told", "Lark")):
        g.wait("Lark", 10)
        g.night()
        g.night()
        since = len(g.log)
        assert not page.calls(g, "Lark", since)
        assert ": refused: " not in tells(g, "Penn", "come and see", to)[0]
        did[name] = page.calls(g, "Lark", since)
        g.look("Lark")
    assert did == {k: v[1] for k, v in quiz.MORE.items()}


def test_nobody_plays_in_a_new_world_before_the_new_sentences_are_known():
    asked = quiz.sentences(1, quiz.WORLD)
    assert sorted(asked[0]) == sorted(quiz.SAYS | quiz.MORE) and "forty-eight" in asked[1]["messages"][1]["content"] and "twelve" not in asked[1]["messages"][1]["content"]
    s = live.STAGES["who_needs_it"]
    assert "nobody has been asked" in quiz.missing(s["models"], ["dear vast"])
    for v in s["versions"]:
        assert " ".join(v.split()[1:]) == quiz.WORLD
