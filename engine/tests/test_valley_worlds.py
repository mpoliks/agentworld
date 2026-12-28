"""Worlds that differ in one circumstance, larger valleys, and what is recognised in them (scripts/swarm/valley/first.py, forms.py)."""

import json
import re

import pytest

from scripts.swarm.firms import hosted
from scripts.swarm.valley import first, forms, gap, ground, live, page, quiz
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
    for word, says in {"cheap": "0.00012", "plenty": "needs 1 grain", "small": "size/40 times", "loose": "hold it back", "vast": "up to 160", "turning": "Each ground has its own times", "waits": "let go by"}.items():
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


def test_what_a_deal_is_is_seen_from_what_it_does_by_the_reviewers_examples():
    def is_(*rows, purse=(), **how):
        g, by = world(), rows[0]["who"]
        for name in purse:
            g.open_purse("Nye", name, ["Nye"])
        some = sorted({p for r in rows for p in (r["who"], r["to"]) if p in g.seats} | ({"Nye"} if purse else set()))
        d = deal(g, by, list(rows), *[p for p in some if p != by], **how)
        return set(forms.kinds(g, d.n)), g, d

    days = "every day from 1 to 60"
    assert is_(x("Wren", "a day's work", "Cleo", "every day from 1 to 5"), x("Cleo", "0.2*brought('upper field') grain", "Wren", days))[0] >= {"people kept on", "a part in what comes"}, "work for a share"
    assert is_(x("Cora", "10 coin", "Dean", "every day from 1 to 5"), x("Dean", "60 coin", "Cora", "day 25"))[0] == {"credit"}, "paid out bit by bit"
    assert is_(x("Cora", "30 coin", "Dean", "day 5"), x("Dean", "36 coin", "Cora", "day 25"))[0] == {"credit"}, "it starts later"
    assert is_(x("Nye", "min(asked(1), 50 - paid(1) + paid(2)) coin", "Dean", days, asks="Dean"), x("Dean", "0.1*(paid(1) - paid(2)) coin", "Nye", days))[0] == {"credit"}, "as much as somebody likes, when they like"
    assert is_(x("Cora", "20 coin", "Fund"), x("Lark", "20 coin", "Fund"), x("Fund", "40 coin", "Cleo"), x("Cleo", "0.1*sold('Cleo') coin", "Cora", days), x("Cleo", "0.1*sold('Cleo') coin", "Lark", days), purse=["Fund"])[0] == {"a common purse", "a part in what comes"}
    assert is_(x("Cora", "20 coin", "Fund"), x("Fund", "0.2*has('Fund', 'coin') coin", "Cora", "every 5 days from 5 to 60"), purse=["Fund"])[0] == {"a part in what comes"}
    assert is_(x("Cora", "5 coin", "Cleo"), x("Lark", "5 coin", "Cleo"), x("Cleo", "2 grain", "Cora"), x("Cleo", "2 grain", "Lark"))[0] == set(), "two who buy grain have no common purse"
    assert is_(x("Cora", "15 coin", "Dean"), x("Dean", "20 grain", "Cora", "once from 2 to 60", asks="Cora"))[0] == {"cover"}
    assert is_(x("Cora", "3 coin", "Dean"), x("Dean", "10 grain", "Cora", "once from 2 to 60", asks="Cora"), x("Cora", "20 coin", "Dean", "once from 2 to 60", "done(2) > 0"))[0] >= {"an option"}
    assert is_(x("Cora", "10 coin", "Cleo", "every day from 1 to 5"), x("Cleo", "0.1*brought('upper field') grain", "Cora", days, "brought('upper field') > 5"))[0] == {"a part in what comes"}
    assert is_(x("Dean", "2 grain", "Cora", "every day from 1", ), x("Cora", "6 coin", "Dean", "every day from 1", "kept(1)"), ends=("Cora", "Dean"))[0] == set(), "a standing order is no credit"
    # four deals from the worlds that go on: we took the first three for two loans and a cover, and the last is a loan
    on = "every day from 4"
    assert is_(x("Cleo", "3 grain", "Penn", "day 1"), x("Penn", "a day's work", "Cleo", "day 1"), x("Cleo", "3 grain", "Penn", on), x("Penn", "a day's work", "Cleo", on), ends=("Cleo", "Penn"))[0] == {"people kept on"}
    assert is_(x("Dean", "6 coin", "Penn"), x("Penn", "1 guld", "Dean"), x("Penn", "a day's work", "Dean", on), x("Dean", "4 grain", "Penn", on), ends=("Dean", "Penn"))[0] == {"people kept on"}
    assert is_(x("Moss", "8 skild", "Dean", "day 1"), x("Dean", "5 grain", "Moss", "day 1", "has('Dean', 'grain') >= 5"))[0] == set()
    assert is_(x("Hale", "2 grain", "Wren"), *(x("Wren", "10 coin", "Hale", f"day {i}") for i in (1, 2, 3, 4)))[0] == {"credit"}
    # what the tenth review found
    assert is_(x("Dean", "1 grain", "Cora", "today"), x("Cora", "10 coin", "Dean", "today"))[0] == set()
    assert is_(x("Dean", "3 grain", "Reed"), x("Reed", "a day's work", "Dean", "day 3"))[0] >= {"credit"}, "work can pay a loan back"
    assert is_(*(y for i in range(2, 6) for y in (x("Penn", "a day's work", "Dean", f"day {i}"), x("Dean", "3 grain", "Penn", f"day {i}"))))[0] == {"people kept on"}, "days written one by one"
    assert is_(x("Dean", "3 grain", "Penn", "every day from 1 to 6"), *(x("Penn", "a day's work", "Dean", f"day {i}") for i in range(1, 7)))[0] == {"people kept on"}, "and paid every day"
    assert is_(x("Hale", "2 grain", "Wren"), x("Wren", "2.4 grain", "Hale", "day 3"))[0] == {"credit"}, "two days are enough"


def test_who_never_came_or_came_once_is_not_counted_as_staff():
    g = world()
    long = [x("Penn", "a day's work", "Dean", "every day from 3"), x("Dean", "3 grain", "Penn", "every day from 3", "kept(1)")]
    d = deal(g, "Dean", long, "Penn", ends=("Dean", "Penn"))
    g.end("Dean", d.n)
    assert forms.kinds(g, d.n) == {}, "it was over before it began"
    e = deal(g, "Dean", [r | {"when": "every day from 1"} for r in long], "Penn", ends=("Dean", "Penn"))
    g.night()
    assert "people kept on" in forms.kinds(g, e.n) and forms.forms(g)["people kept on"]["pairs"] == 0
    g.night()
    assert forms.forms(g)["people kept on"]["pairs"] == 1


def test_an_institution_is_there_only_when_what_makes_it_one_was_carried_out():
    g = world()
    for a, b in (("Cora", "Dean"), ("Lark", "Cleo"), ("Penn", "Moss")):
        deal(g, a, [x(a, "20 coin", b), x(b, "24 coin", a, "day 6"), x(b, "a day's work", a, "day 9", "behind('Dean', 'coin') > 0")], b)
    f = forms.forms(g)
    assert f["credit"]["deals"] == 3 and not forms.there(f, "credit"), "paid out, and nothing has come back"
    for _ in range(7):
        g.night()
    assert forms.there(forms.forms(g), "credit")
    g = world()
    five = ("Cora", "Lark", "Penn", "Nye", "Fern")
    deal(g, "Cleo", [y for n in five for y in (x(n, "10 coin", "Cleo"), x("Cleo", "0.05*brought('upper field') grain", n, "every day from 1 to 30"))], *five)
    g.plan("Cleo", next(j.name for j in g.jobs("upper field") if not j.hard))
    g.night()
    g.night()
    f = forms.forms(g)
    assert forms.there(f, "a part in what comes") and f["a part in what comes"]["deals"] == 1, "one deal among six is enough"
    g = world()
    g.open_purse("Nye", "Box", ["Nye"])
    for n in ("Cora", "Lark", "Fern"):
        deal(g, n, [x(n, "5 coin", "Box")], "Nye")
        deal(g, n, [x(n, "20 coin", "Nye"), x("Nye", "21 coin", n, "day 4")], "Nye")
    deal(g, "Nye", [x("Nye", "50 coin", "Cleo"), x("Cleo", "60 coin", "Nye", "day 5")], "Cleo")
    for _ in range(6):
        g.night()
    f = forms.forms(g)
    assert forms.there(f, "a common purse") and forms.there(f, "a go-between") and f["a go-between"]["who"] == ["Nye"]


def test_what_a_deal_is_is_seen_from_what_it_does():
    def is_(*rows, signers=("Cora",), by="Fern", **how):
        g = world()
        if how.pop("purse", None):
            g.open_purse("Nye", "Box", ["Nye"])
        return set(forms.kinds(g, deal(g, by, list(rows), *signers, **how).n)), g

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
    assert set(forms.kinds(g, a.n)) == {"a claim sold"} and set(forms.kinds(g, b.n)) == {"a claim sold", "a claim sold on"}
    deal(g, "Dean", [x("Dean", "what Cora gets from deal 1", "Penn", "day 9"), x("Penn", "44 coin", "Dean")], "Penn")
    c = deal(g, "Penn", [x("Penn", "what Penn gets from deal 4", "Fern"), x("Fern", "46 coin", "Penn")], "Fern")
    assert "a claim sold on" in forms.kinds(g, c.n), "a claim on a claim"
    d = deal(g, "Reed", [x("Reed", "a day's work", "Cleo", "every day from 1"), x("Cleo", "9 coin", "Reed", "every day from 1", "kept(1)")], "Cleo", ends=("Reed", "Cleo"))
    g.end("Cleo", d.n)
    assert set(forms.kinds(g, d.n)) == {"people kept on"}, "that it was ended on its first day does not make it something else"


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


@pytest.mark.parametrize("version", [quiz.WORLD, quiz.GAP])
def test_every_new_sentence_of_the_quiz_is_played_out(version):
    g = first.morning(quiz.VALLEY, quiz.named(version)).g
    did = {}
    farm = next(r for r in g.grounds.values() if r.brings == "grain")
    job = next(j for j in g.jobs(farm.name) if not j.hard)
    stuff = next(s for s in g.stuffs if g.has(s, "moves") > 20)
    brought = []
    for size in (40.0, 160.0):
        w = first.morning(quiz.VALLEY, quiz.named(version)).g
        u = w.things[1] = ground.Thing(1, "engine", stuff, size, farm.run, farm.run)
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
    page.carry(g, "Lark", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "wait", "days": "10", "to": "all"}], [])
    since = len(g.log)
    tells(g, "Penn", "come and see", "all")
    did["waits, and wants to hear"] = page.calls(g, "Lark", since)
    paid = lambda n: sum(q for _, what, a, b, q, _, _ in g.books if a == n and b == "*talk")
    page.carry(g, "Penn", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "board", "name": "news"}], [])
    a, b = paid("Penn"), paid("Cora")
    page.carry(g, "Penn", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "write", "name": "news", "text": "come and see"}], [])
    page.carry(g, "Cora", [dict.fromkeys(page.FIELDS, "") | {"lines": [], "do": "read", "name": "news"}], [])
    did["boards are read"] = paid("Penn") - a > g.word * 40 * 10 or paid("Cora") == b
    if version == quiz.WORLD:
        tells(g, "Penn", "come and see", "the north field")
        did["a hamlet"] = set(next(e for e in reversed(g.log) if e["kind"] == "said")["to"]) == set(HAMLETS[1][0])
    assert did == {k: v[1] for k, v in quiz.MORE.items() if k in did} and len(did) == len(quiz.MORE) - (version != quiz.WORLD)


def test_the_sentences_about_the_two_worlds_are_played_out():
    def life(much):
        g = first.morning(quiz.VALLEY, quiz.GAP).g
        n = next(n for n in g.seats if g.needs(n) == 1)
        g.move("grain", "*before", n, 50, "test")
        g.set(n, table=much)
        day = g.day
        g.night()
        return g.lived(n, day) if hasattr(g, "lived") else g.days[-1]["eaten"][n]

    did = {"eats too much": life(20) > life(16) + 1e-9, "eats a lot": life(8) > life(4)}
    g = first.morning(quiz.VALLEY, quiz.GAP).g
    s = next(iter(g.stuffs))
    g.move(s, "*test", "Moss", 2.0, "test")
    g.make("Moss", "vessel", s, 2.0)
    g.move("grain", "*before", "Moss", 9, "test")
    n = max(g.things)
    deal(g, "Moss", [x("Moss", f"thing {n}", "Cora", f"day {g.day}"), x("Cora", "1 coin", "Moss")], "Cora")
    g.live_with("Moss", n)
    g.night()
    did["pledged"] = g.things[n].owner == "Cora"
    farm = next(r for r in g.grounds.values() if r.run == "Dean")
    u = g.things[max(g.things) + 1] = ground.Thing(max(g.things) + 1, "engine", s, 40.0, "Dean", "Dean")
    g.move("grain", "*before", "Dean", 20, "test")
    g.plan("Dean", next(j for j in g.jobs(farm.name) if not j.hard).name, engine=u.n)
    g.night()
    did["engines are seen"] = not any("Dean's of 40 units" in page.view(g, n) for n in g.seats if n != "Dean")
    assert did == {k: v[1] for k, v in (quiz.MEALS | quiz.NEWER).items()}


def test_no_page_shows_what_only_the_code_should_see():
    for v in {v for s in live.STAGES.values() for v in s["versions"]}:
        t = live.Table(None, 207, v)
        assert not any(c in page.rules(t.g) for c in ("{", "}", "game.", "None")), v
        assert not any(c in t.payload("Cleo", 1)["messages"][1]["content"] for c in ("{", "}", "None")), v


def test_nobody_plays_in_a_new_world_before_the_new_sentences_are_known():
    asked = quiz.sentences(1, quiz.WORLD)
    assert sorted(asked[0]) == sorted(quiz.SAYS | quiz.MORE) and "twenty-four" in asked[1]["messages"][1]["content"] and "twelve" not in asked[1]["messages"][1]["content"]
    halves = [quiz.sentences(1, quiz.WORLD, h) for h in (0, 1)]
    assert sorted(halves[0][0] + halves[1][0]) == sorted(asked[0]) and halves[0][1]["seed"] != halves[1][1]["seed"]
    assert all('"wait"' in x["messages"][0]["content"] and '"tell"' in x["messages"][0]["content"] for _, x in halves), "whoever is asked about it has to have read it"
    a, b = (page.rules(first.morning(quiz.VALLEY, v).g) for v in live.STAGES["gap"]["versions"])
    assert a == b == page.rules(first.morning(quiz.VALLEY, quiz.GAP).g), "one page for both"
    halves = [quiz.sentences(1, quiz.GAP, h)[0] for h in (0, 1)]
    assert sorted(halves[0] + halves[1]) == sorted(quiz.asked(quiz.GAP)) and "a hamlet" not in halves[0] + halves[1]
    s = live.STAGES["who_needs_it"]
    assert quiz.missing(s["models"], ["dear vast"]) and quiz.missing(["nobody"], s["versions"])
    assert {" ".join(v.split()[1:]) for v in s["versions"]} == {quiz.WORLD, quiz.PLAIN}
    a, b = (page.rules(first.morning(quiz.VALLEY, f"dear {w}").g).split("\n") for w in (quiz.WORLD, quiz.PLAIN))
    assert len(a) == len(b) and 1 <= sum(i != j for i, j in zip(a, b, strict=True)) <= 2


def test_a_world_has_no_last_day_and_goes_on_from_where_the_money_ran_out():
    version, answers = "dear vast plenty bare waits x2", {}
    assert version in live.STAGES["goes_on"]["versions"]

    def played(days, most=None):
        t = live.Table(None, 207, version)
        someone, asked = live.stand_in(t), []
        assert "The valley has no last day." in page.rules(t.g)

        def ask(x):
            k = json.dumps(x)
            if k not in answers:
                if most is not None and len(answers) >= most:
                    raise hosted.OverBudget
                asked.append(k)
                answers[k] = someone(x)
            return answers[k]

        t.ask = ask
        try:
            t.play(days)
        except hosted.OverBudget:
            pass
        return t.g.day, t.g.log, len(asked)

    stopped, log, n = played(6, most=70)
    end, whole, more = played(6)
    assert 21 < stopped < end == 27 and more and n + more == len(answers), "nobody is asked twice"
    assert [e for e in whole if e["day"] < stopped] == [e for e in log if e["day"] < stopped]


# --- what an outside review found wrong with the engine, each once


def test_coin_that_is_lent_is_not_a_sale():
    g = world()
    deal(g, "Cleo", [x("Cora", "100 coin", "Cleo"), x("Cleo", "40 grain", "Cora", "day 10")], "Cora")
    assert g.cum["sold", "Cleo"] == g.cum["spent", "Cora"] == 0
    deal(g, "Cleo", [x("Cora", "10 coin", "Cleo"), x("Cleo", "4 grain", "Cora", if_="kept(1)")], "Cora")
    assert g.cum["sold", "Cleo"] == 10, "and one that waits for the coin is"
    deal(g, "Cleo", [x("Cora", "7 coin", "Cleo"), x("Cleo", "3 grain", "Cora", "day 2")], "Cora")
    assert g.cum["sold", "Cleo"] == 17
    deal(g, "Cleo", [x("Cora", "50 coin", "Cleo"), x("Cleo", "the upper field", "Cora", "day 9", "behind('Cleo', 'coin') > 0")], "Cora")
    assert g.cum["sold", "Cleo"] == 17, "a pledge is not a sale"


def test_today_is_the_day_on_which_the_last_one_signs():
    g = world()
    a = g.offer("Cleo", [x("Cleo", "10 coin", "Fern", "today", "kept(2)"), x("Fern", "a day's work", "Cleo")], days=3)
    b = g.offer("Dean", [x("Cora", "10 coin", "Dean"), x("Dean", "4 grain", "Cora", "today")], days=3)
    assert "on the day on which the last one signs" in " ".join(g.said_back(a.lines))
    g.night()
    a, b = g.sign("Fern", a.n), g.sign("Cora", b.n)
    assert "on day 2" in " ".join(g.said_back(a.lines)) and g.work_of("Fern")[0] is a
    g.night()
    assert a.paid[1] == 10 and b.paid[2] == 4 and g.last["grain"] == 2.5, "and it sets the price"
    assert "last one signs" not in " ".join(g.said_back(g.offer("Cleo", [x("Cleo", "1 coin", "Fern", "today")]).lines)), "an offer for one day says which"


def test_what_nobody_asked_for_was_not_kept():
    g = world()
    d = deal(g, "Dean", [x("Dean", "2 grain", "Cora", "every day from 1 to 5", asks="Cora"), x("Cora", "10 coin", "Dean", "every day from 1 to 5", "kept(1)")], "Cora")
    g.ask("Cora", d.n, 1)
    for _ in range(3):
        g.night()
    assert d.paid == {1: 2.0, 2: 10.0}


def test_purses_bring_only_what_they_can_pay_to_bring_and_do_not_speak():
    g = world()
    for n in ("A", "B"):
        g.open_purse("Cora", n, ["Cora"])
    with pytest.raises(Refused):
        g.offer("Cora", [x("Cora", "the say over A", "B")])
    s = g.raw[0]
    g.move(s, "*before", "A", 5, "test")
    d = deal(g, "Cora", [x("A", f"5 {s}", "Dean", "day 2")], "Dean")
    g.night()
    g.night()
    g.audit()
    assert g.stock("A", "grain") == 0 and not d.kept[1] and g.stock("A", s) == 5
    g.move("grain", "Cora", "A", 1, "test")
    g.night()
    g.audit()
    assert g.stock("A", s) == 0 and g.stock("A", "grain") < 1


def test_what_somebody_gets_is_not_given_at_once_when_it_was_to_wait_for_something():
    g = world()
    d = deal(g, "Cora", [x("Cora", "5 coin", "Fern"), x("Fern", "6 coin", "Cora", "day 9")], "Fern")
    with pytest.raises(Refused):
        g.offer("Cora", [x("Cora", f"what Cora gets from deal {d.n}", "Lark", "every day from 1", "price('grain') > 9")], ends=())


def test_whoever_is_called_on_the_day_on_which_they_began_to_wait_is_awake_the_next_morning():
    t = live.Table(None, 207, "cheap plenty bare waits")
    asked = []

    def ask(p):
        _, day, look, who = p["seed"].rsplit(" ", 3)
        asked.append((int(day), int(look), who))
        acts = [{"do": "work", "text": "make bowl of 1 xxx"}, {"do": "wait", "days": "9"}] if who == "Lark" and look == "1" and day == "21" else []
        if (day, who, look) == ("21", "Penn", "1"):
            acts = [{"do": "tell", "to": "Lark", "text": "come"}]
        return {"content": json.dumps({"think": "", "acts": acts}), "raw": "", "tokens": 0, "prompt_tokens": 0, "finish": "stop"}

    t.ask = ask
    t.play(3)
    assert [(d, look) for d, look, w in asked if w == "Lark"] == [(21, 1), (21, 2), (22, 1), (23, 1)]


def test_whoever_waits_makes_a_thing_once_and_can_ask_to_be_called():
    g = first.morning(207, "cheap plenty bare waits").g
    s = next(s for s in g.stuffs if g.stock("Moss", s) >= 6)
    g.plan("Moss", f"make bowl of 2 {s}")
    g.wait("Moss", 6, ["Penn"])
    for _ in range(3):
        g.night()
    assert len(g.things) == 1
    since = len(g.log)
    tells(g, "Cora", "come and see", "all")
    assert not page.calls(g, "Moss", since)
    tells(g, "Penn", "come and see", "all")
    assert page.calls(g, "Moss", since)


def test_in_a_larger_valley_one_can_speak_to_those_who_live_by_a_ground():
    g = first.morning(207, "cheap plenty bare x2").g
    assert ": refused" not in tells(g, "Cora", "good morning", "the north field")[0]
    heard = next(e for e in reversed(g.log) if e["kind"] == "said")["to"]
    assert heard == list(HAMLETS[1][0])
    assert "or a ground, for all who live by it" in page.rules(g) and "or a ground" not in page.rules(first.morning(207, "cheap").g)


def test_a_clean_start_is_clean():
    t = live.Table(None, 207, "cheap plenty vast bare waits x2")
    g = t.g
    assert not (g.deals or g.offers or g.things or g.told or g.days or g.owed or g.last) and g.day == first.BEFORE + 1
    text = page.view(g, "Cleo", 1, t.seen["Cleo"])
    assert "deal 1" not in text and "day 20" not in text and "words" not in text.split("NEW SINCE")[1]
    assert g.stock("Cleo", "coin") == g.stock("Dean", "coin") == 60
    for shape in ground.SHAPES:
        assert shape in text.split("YOUR NOTES")[1], "no one shape is spoken for"


def test_grounds_have_better_and_worse_times_of_weeks():
    a, b = first.morning(3, "dear bare").g, first.morning(3, "dear bare turning").g
    for name in ("upper field", "lower field", "pit"):
        now = [b.time_of(name, d) for d in range(1, 200)]
        spans, start = [], 0
        for d in range(1, len(now)):
            if now[d] != now[d - 1]:
                spans.append(d - start)
                start = d
        assert set(now) == set(ground.LEVELS) and min(spans) >= ground.TIMES[0] and max(spans) <= ground.TIMES[1]
        d = next(d for d in range(21, 90) if b.time_of(name, d) == 1.4 and a.jobs(name, d))
        assert abs(sum(j.units for j in b.jobs(name, d)) / sum(j.units for j in a.jobs(name, d)) - 1.4) < 0.05
    assert [j.units for j in a.jobs("pit", 30)] == [j.units for j in first.morning(3, "dear bare").g.jobs("pit", 30)] and a.time_of("pit", 30) == 1


def test_a_deal_can_only_name_work_that_can_be_read():
    g = first.morning(207, "cheap plenty bare").g
    s, t = g.raw[:2]
    for job in ("dance", "upper 99", "the lower field", f"blend 0.000 {s} 0.000 {t} at 15", f"blend 1 {s}", "blend 1 zzz 2 qqq at 3", "make engine of 3 zzz"):
        with pytest.raises(Refused):
            g.offer("Cleo", [x("Fern", f"a day's work on {job}", "Cleo", "today")])
    d = deal(g, "Cleo", [x("Fern", f"a day's work on add 3 {s} to thing 9", "Cleo", "today"), x("Cleo", "1 coin", "Fern", "today", "kept(1)")], "Fern")
    g.night()
    assert not d.kept[1] and any(e["kind"] == "could not" and "add 3" in e["task"] for e in g.log), "what cannot be done is not kept, and the night goes on"
    assert g.offer("Cleo", [x("Fern", "a day's work on upper field 3", "Cleo", "today")]).lines[0].job == "upper 3"


def test_a_board_shows_only_offers_that_stand_and_nobody_pays_for_others():
    g = world()
    g.board("Dean", "market")
    rows = [x("Dean", "1 grain", "you"), x("you", "5 coin", "Dean")]
    old = g.offer("Dean", rows, days=1, board="market")
    g.night()
    new = g.offer("Dean", rows, days=3, board="market")
    g.put_up("Dean", "market", "I sell grain")
    had = g.stock("Cora", "grain")
    assert [r[3] for r in g.read("Cora", "market")] == [new.n, None] and old.n not in g.offers
    assert had - g.stock("Cora", "grain") < 0.012 * 60 and not g.read("Cora", "market")


def test_an_offer_that_nobody_would_hear_of_is_refused():
    g = world()
    had = g.stock("Dean", "grain")
    with pytest.raises(Refused, match="nobody would hear"):
        g.offer("Dean", [x("you", "1 grain", "Dean"), x("Dean", "20 coin", "you")])
    assert g.stock("Dean", "grain") == had


def test_a_day_is_given_to_one_thing_and_who_plans_two_is_told():
    g = world()
    came = page.carry(g, "Dean", [{"do": "work", "text": "lower 1"}, {"do": "work", "text": "lower 2"}, {"do": "work", "text": "lower 1"}], [])
    assert "planned" in came[0] and "refused: you have one day's work" in came[1] and "planned" in came[2]
    assert g.seats["Dean"].doing.job == "lower 1"


def test_a_thing_that_was_promised_is_given_also_out_of_the_home():
    g = world()
    g.move(next(iter(g.stuffs)), "*test", "Moss", 2.0, "test")
    g.make("Moss", "vessel", next(iter(g.stuffs)), 2.0)
    n = max(g.things)
    deal(g, "Cora", [x("Cora", "50 coin", "Moss"), x("Moss", "60 coin", "Cora", "day 2"), x("Moss", f"thing {n}", "Cora", "once from 2 to 9", "behind('Moss', 'coin') > 0")], "Moss")
    g.move("coin", "Moss", "Reed", g.stock("Moss", "coin"), "test")
    g.live_with("Moss", n)
    for _ in range(3):
        g.night()
    assert g.things[n].owner == "Cora" and n not in g.homes


def test_grain_counts_as_pay_and_as_a_price():
    g = world()
    s = next(iter(g.stuffs))
    g.move(s, "*test", "Moss", 5.0, "test")
    d = deal(g, "Dean", [x("Moss", "0.1*sold('Moss', 'grain') grain", "Dean", "every day from 1 to 3")], "Moss")
    deal(g, "Dean", [x("Dean", "10 grain", "Moss"), x("Moss", f"5 {s}", "Dean")], "Moss")
    assert g.last[s, "grain"] == 2.0 and s not in g.last and g.cum["sold", "Moss", "grain"] == g.cum["spent", "Dean", "grain"] == 10 and g.cum["sold", "Moss"] == 0
    g.night()
    assert abs(d.paid[1] - 1.0) < 1e-9
    deal(g, "Cora", [x("Cora", "4 coin", "Dean"), x("Dean", "1 grain", "Cora")], "Dean")
    assert g.cum["sold", "Dean"] == 4 and g.cum["spent", "Dean", "grain"] == 10, "grain that is sold for coin is no pay"
    with pytest.raises(Refused):
        g.offer("Dean", [x("Dean", f"sold('Dean', '{s}') coin", "Cora")])


def test_eight_can_put_coin_together_in_one_deal():
    g = world()
    some = ["Cora", "Lark", "Nye", "Penn", "Fern", "Reed", "Hale", "Iris"]
    g.open_purse("Cora", "fund", say=some, need=5)
    rows = [x(p, "2 coin", "fund") for p in some] + [x("fund", "0.125*sold('fund') coin", p, "every day from 2 to 60") for p in some]
    assert "a common purse" in forms.kinds(g, deal(g, "Cora", rows, *some[1:]).n)


def test_everybody_sees_engines_at_work_and_debts():
    s = first.morning(3, "dear")
    g = s.g
    for _ in range(4):
        s.day()
    engines = [e for e in g.log if e["kind"] == "work" and e["day"] == g.day - 1 and str(e["who"]).startswith("engine")]
    assert engines and all(f"{engines[0]['whose']}'s of" in page.view(g, n).split("engines at work yesterday")[1][:80] for n in g.seats)
    d = deal(g, "Cora", [x("Moss", "9999 coin", "Cora", f"day {g.day}")], "Moss")
    g.night()
    assert "owed from earlier days" in page.view(g, "Iris") and "coin to Cora" in page.view(g, "Iris") and d.kept[1] is False


@pytest.mark.parametrize("many", ["", " x2"])
def test_two_worlds_differ_only_in_who_has_the_grain(many):
    a, b = (first.morning(5, f"cheap plenty vast bare waits hungry {w}{many}").g for w in ("apart", "together"))
    whole = [sum(g.stock(n, w) for n in g.seats) for g in (a, b) for w in ("grain", "coin")]
    assert abs(whole[0] - whole[2]) < 1e-9 and abs(whole[1] - whole[3]) < 1e-9
    runs = {x.run for x in a.grounds.values()}
    assert all(a.stock(n, "grain") == 10 and b.stock(n, "grain") == 100 for n in runs)
    assert all(a.stock(n, "grain") == 100 and b.stock(n, "grain") == 10 for n, s in a.seats.items() if n not in runs and s.kind != "work")
    assert page.rules(a) == page.rules(b) and "up to 16 times" in page.rules(a) and a.jobs("upper field") == b.jobs("upper field")
    for g in (a, b):
        g.set("Cora", table=40)
        g.night()
        assert g.days[-1]["eaten"]["Cora"] <= 16 * g.days[-1]["needs"]["Cora"]
        g.audit()


def test_loans_between_those_who_know_only_their_own_page_are_paid_back():
    """scripts/swarm/valley/gap.py: grain that is lent comes back with more, and the books are right to the last grain."""
    w = gap.Folk(3, *gap.WORLDS["apart, with loans"])
    lent = [n for n, d in w.g.deals.items() if "credit" in forms.kinds(w.g, n)]
    assert len(lent) == 4
    for _ in range(gap.FROM + gap.TIMES + 1):
        w.day()
    w.g.audit()
    assert sum(abs(w.g.deals[n].paid[2] - gap.BACK * gap.TIMES) < 1e-6 for n in lent) >= 3
    assert all(w.engine(f) for f in w.farms)


def test_a_wide_pit_has_more_jobs_of_the_same_kind():
    a, b = (first.morning(5, f"cheap plenty vast bare waits hungry apart{w}").g for w in ("", " wide"))
    one, two = a.jobs("pit"), b.jobs("pit")
    assert len(two) == ground.WIDE * len(one) and len({j.name for j in two}) == len(two)
    assert sum(j.hard > 0 for j in two) == ground.WIDE * sum(j.hard > 0 for j in one)
    assert a.jobs("upper field") == b.jobs("upper field") and page.rules(a) == page.rules(b)


def test_names_with_numbers_and_two_works_in_one():
    """The rehearsal of the two worlds: six trials of a blend at different heats were refused, since their names had a number in them."""
    g = first.morning(207, quiz.GAP).g
    for do in ("blend 0.8 tesh 0.2 trat at 9 as probe9; blend 0.8 tesh 0.2 trat at 12 as probe12", "blend 1 probe9 1 nex and 1 murn at 15 as probe 9 b", "make vessel of 0.5 probe12", "add 0.5 probe12 to thing 1"):
        t = ground.task(do, {*g.stuffs, "probe9", "probe12"})
        assert t.kind == do.split()[0] and (t.kind != "blend" or [b[2] for b in t.blends] == re.findall("as ([a-z0-9 ]+)", do)) and t.stuff in ("", "probe12")
    g.plan("Penn", "blend 0.8 tesh 0.2 trat at 9 as probe9; blend 0.8 tesh 0.2 trat at 12 as probe12")
    g.night()
    assert g.stock("Penn", "probe9") == g.stock("Penn", "probe12") == 1
    deal(g, "Penn", [x("Penn", "0.5 probe12", "Cora"), x("Cora", "price('probe9') + 2 coin", "Penn")], "Cora")
    assert 0.45 < g.stock("Cora", "probe12") <= 0.5
    with pytest.raises(Refused, match="another day's"):
        ground.task("blend 2.4 trat 9.6 nex at 12 as edgestuff; make edge of 12 edgestuff", g.stuffs)


def test_an_offer_says_what_is_not_there():
    g = first.morning(207, quiz.GAP).g
    g.offer("Fern", [x("Fern", "500 coin", "you"), x("you", "2 nex", "Fern")], to=["Cora", "Moss"])
    g.offer("Penn", [x("Penn", "3 nex", "Moss"), x("Moss", "5 coin", "Penn", "day 25")])
    a, b, c = (next(r for r in page.stands(g, n) if "Fern" in r) for n in ("Cora", "Moss", "Fern"))
    assert "Fern does not have 500 coin and you do not have 2 nex, so it cannot be signed" in a
    assert "Fern does not have 500 coin, so" in b and "you do not have 500 coin, so" in c
    assert not any("cannot be signed" in r for r in page.stands(g, "Penn"))


def test_the_strong_model_plays_the_same_world_and_has_to_pass_the_quiz_first():
    s = live.STAGES["strong"]
    assert s["versions"] == live.STAGES["gap"]["versions"][:1] and s["days"] == live.STAGES["gap"]["days"]
    assert not set(live.STRONG) & set(live.MODELS) and quiz.missing(("nobody",), s["versions"])
    assert not quiz.missing(live.STAGES["gap"]["models"], live.STAGES["gap"]["versions"]), "the page is as it was when the quiz was taken"
