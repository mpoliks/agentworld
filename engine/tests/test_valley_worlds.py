"""Worlds that differ in one circumstance, larger valleys, and what is recognised in them (scripts/swarm/valley/first.py, forms.py)."""

import json

import pytest

from scripts.swarm.firms import hosted
from scripts.swarm.valley import first, forms, ground, live, page, quiz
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
    assert is_(x("Cleo", "3 grain", "Penn", "day 1"), x("Penn", "a day's work", "Cleo", "day 1"), x("Cleo", "3 grain", "Penn", on), x("Penn", "a day's work", "Cleo", on), ends=("Cleo", "Penn"))[0] == {"people hired for a job", "people kept on"}
    assert is_(x("Dean", "6 coin", "Penn"), x("Penn", "1 guld", "Dean"), x("Penn", "a day's work", "Dean", on), x("Dean", "4 grain", "Penn", on), ends=("Dean", "Penn"))[0] == {"people kept on"}
    assert is_(x("Moss", "8 skild", "Dean", "day 1"), x("Dean", "5 grain", "Moss", "day 1", "has('Dean', 'grain') >= 5"))[0] == set()
    assert is_(x("Hale", "2 grain", "Wren"), *(x("Wren", "10 coin", "Hale", f"day {i}") for i in (1, 2, 3, 4)))[0] == {"credit"}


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


def test_every_new_sentence_of_the_quiz_is_played_out():
    g = first.morning(quiz.VALLEY, f"dear {quiz.WORLD}").g
    did = {}
    farm = next(r for r in g.grounds.values() if r.brings == "grain")
    job = next(j for j in g.jobs(farm.name) if not j.hard)
    stuff = next(s for s in g.stuffs if g.has(s, "moves") > 20)
    brought = []
    for size in (40.0, 160.0):
        w = first.morning(quiz.VALLEY, f"dear {quiz.WORLD}").g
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
    tells(g, "Penn", "come and see", "the north field")
    did["a hamlet"] = set(next(e for e in reversed(g.log) if e["kind"] == "said")["to"]) == set(HAMLETS[1][0])
    assert did == {k: v[1] for k, v in quiz.MORE.items()}


def test_nobody_plays_in_a_new_world_before_the_new_sentences_are_known():
    asked = quiz.sentences(1, quiz.WORLD)
    assert sorted(asked[0]) == sorted(quiz.SAYS | quiz.MORE) and "twenty-four" in asked[1]["messages"][1]["content"] and "twelve" not in asked[1]["messages"][1]["content"]
    halves = [quiz.sentences(1, quiz.WORLD, h) for h in (0, 1)]
    assert sorted(halves[0][0] + halves[1][0]) == sorted(asked[0]) and halves[0][1]["seed"] != halves[1][1]["seed"]
    assert all('"wait"' in x["messages"][0]["content"] and '"tell"' in x["messages"][0]["content"] for _, x in halves), "whoever is asked about it has to have read it"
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
