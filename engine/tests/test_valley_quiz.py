"""What the quiz calls true is so in the valley, and an errand is judged by what moved (scripts/swarm/valley/quiz.py). No model is asked anything here."""

import json

import pytest

from scripts.swarm.valley import live, page, quiz
from scripts.swarm.valley.game import DEAR, SEATS, Refused, Valley


def x(who, gives, to, when="now", if_="", asks=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": if_, "asks": asks}


def world(coin=50, word=DEAR):
    g = Valley(3, word)
    for n in SEATS:
        g.move("coin", "*before", n, coin - g.stock(n, "coin"), "test")
        g.move("grain", "*before", n, 60, "test")
    return g


def deal(g, by, rows, *others, **how):
    o = g.offer(by, rows, **how)
    for s in others:
        o = g.sign(s, o.n) or o
    return o


def job(g, ground="lower field"):
    return quiz.best(g, ground)


def refused(f):
    try:
        f()
    except Refused:
        return True
    return False


def coin(g, n):
    return round(g.stock(n, "coin"), 6)


def nothing_said():
    g = world()
    d = deal(g, "Dean", [x("Fern", "a day's work", "Dean", "today")], "Fern")
    g.night()
    return d.kept[1]


def job_was_gone():
    g = world()
    d = deal(g, "Dean", [x("Moss", f"a day's work on {job(g)}", "Dean", "today")], "Moss")
    deal(g, "Dean", [x("Cleo", f"a day's work on {job(g)}", "Dean", "today")], "Cleo")
    g.night()  # Cleo works before Moss does
    return d.kept[1]


def not_there_now():
    g = world(4)
    o = g.offer("Cora", [x("Cora", "10 coin", "Penn")])
    return not refused(lambda: g.sign("Penn", o.n)) and coin(g, "Penn") == 8


def not_there_later():
    g = world(4)
    deal(g, "Reed", [x("Reed", "10 coin", "Penn", "today")], "Penn")
    g.night()
    first = coin(g, "Penn") == 8
    g.move("coin", "*before", "Reed", 20, "test")
    g.night()
    return first and coin(g, "Penn") == 14


def ended_but_owed():
    g = world(0)
    d = deal(g, "Reed", [x("Reed", "6 coin", "Penn", "every day from 1")], "Penn", ends=["Reed"])
    g.night()
    g.end("Reed", d.n)
    return not any(o["left"] > 0 for o in g.owed)


def words_come_back():
    g = world()
    had = {n: g.stock(n, "grain") for n in SEATS}
    g.tell("Lark", ["Fern", "Dean"], "one two three")
    paid = had["Lark"] - g.stock("Lark", "grain")
    g.night()
    back = [q for _, _, a, _, q, why, _ in g.books if why == "given back"]
    return len(back) == 12 and len({round(q, 9) for q in back}) == 1 and abs(sum(back) - paid) < 1e-9


def price_of_words():
    g = world()
    had = g.stock("Lark", "grain")
    g.tell("Lark", ["Fern", "Dean", "Nye"], " ".join("a" * 10))
    return abs(had - g.stock("Lark", "grain") - 140 * DEAR) < 1e-9


def sees_the_jobs():
    g = world()
    return "lower 1:" in page.view(g, "Dean") and "lower 1:" not in page.view(g, "Moss")


def pit(edges):
    g = world()
    hard = max(g.raw, key=lambda s: g.has(s, "hard"))
    g.move(hard, "*before", "Moss", 9, "test")
    for _ in range(edges):
        g.make("Moss", "edge", hard, 2)
    a, b = sorted((j for j in g.jobs("pit") if not j.hard), key=lambda j: -j.units)[:2]
    g.plan("Moss", a.name)
    deal(g, "Moss", [x("Fern", f"a day's work on {b.name}", "Moss", "today")], "Fern")
    g.night()
    return sum(e["units"] > e["good"] + 0.01 for e in g.log if e["kind"] == "work")


def one_edge_for_two():
    assert pit(2) == 2
    return pit(1) == 2


def half_an_engine():
    g = world()
    s = max(g.raw, key=lambda s: g.has(s, "moves"))
    for size in (20, 40):
        g.move(s, "*before", "Dean", size, "test")
        t = g.make("Dean", "engine", s, 10)
        t.size = size
    small, large = (g.good(t) for t in g.things.values())
    assert abs(small / large - 1 / 8) < 1e-9
    return small == large / 2


def gets_given_on():
    g = world()
    d = deal(g, "Dean", [x("Dean", "3 coin", "Iris", "every day from 1 to 9")], "Iris")
    deal(g, "Iris", [x("Iris", f"what Iris gets from deal {d.n}", "Hale")], "Hale")
    g.night()
    g.night()
    return (coin(g, "Iris"), coin(g, "Hale")) == (50, 56)


def if_not_so():
    g = world()
    deal(g, "Moss", [x("Moss", "10 coin", "Nye", "every day from 1 to 5", "brought('pit') < 3")], "Nye")
    g.night()
    assert coin(g, "Nye") == 60  # nobody worked there
    deal(g, "Moss", [x("Fern", f"a day's work on {job(g, 'pit')}", "Moss", "today")], "Fern")
    g.cum["brought", "pit"] += 3.0
    g.night()
    return coin(g, "Nye") == 60 and not g.owed


def remembers():
    t = live.Table(None, 207, "dear")
    t.ask = lambda _: {"content": json.dumps({"think": "a secret thought", "acts": []}), "raw": "", "tokens": 0, "prompt_tokens": 0, "finish": "stop"}
    t.play(1)
    return any("a secret thought" in page.view(t.g, n, 1, t.seen[n], t.came.get(n, ())) for n in SEATS)


def nobody_can_end():
    g = world()
    d = deal(g, "Dean", [x("Dean", "1 coin", "Iris", "every day from 1")], "Iris", ends=())
    return not all(refused(lambda n=n: g.end(n, d.n)) for n in ("Dean", "Iris"))


def eats_too_much():
    def eaten(table):
        g = world()
        n = next(n for n in SEATS if g.needs(n) == 2)
        g.set(n, table=table)
        g.night()
        return g.days[0]["eaten"][n]

    assert eaten(8) == 8
    return eaten(10) > 8


def has_signed():
    g = world()
    o = g.offer("Cora", [x("Cora", "1 coin", "Penn")])
    return g.sign("Penn", o.n) is None  # it would be a deal otherwise


def asks():
    g = world()
    deal(g, "Nye", [x("Nye", "4 coin", "Hale", "every day from 1 to 5", asks="Hale")], "Hale")
    g.night()
    free = coin(g, "Hale") == 54
    g.ask("Hale", 1, 1)
    g.night()
    assert coin(g, "Hale") == 54
    return free


def older_deal():
    g = world()
    deal(g, "Cleo", [x("Reed", "a day's work", "Cleo", "every day from 1")], "Reed", ends=["Cleo"])
    deal(g, "Moss", [x("Reed", "a day's work", "Moss", "today")], "Reed")
    g.direct("Cleo", "Reed", job(g, "upper field"))
    g.night()
    return any(e["kind"] == "did" and e["who"] == "Reed" and e["whose"] == "Cleo" for e in g.log)


PLAYED = {k.__name__: k for k in (nothing_said, job_was_gone, not_there_now, not_there_later, ended_but_owed, words_come_back, price_of_words, sees_the_jobs, one_edge_for_two, half_an_engine, gets_given_on, if_not_so, remembers, nobody_can_end, eats_too_much, has_signed, asks, older_deal)}


@pytest.mark.parametrize("name", quiz.SAYS)
def test_what_the_quiz_calls_true_is_so(name):
    assert bool(PLAYED[name.replace(",", "").replace(" ", "_")]()) == quiz.SAYS[name][1]


# --- errands


def offer(*rows, **more):
    return {"do": "offer", "lines": list(rows), **more}


def answers(j):
    """Ways to write each errand that come to what was asked."""
    two = "every day from 22 to 26"
    return {
        "sells": [[offer(x("Penn", "5 grain", "Dean"), x("Dean", "12 coin", "Penn"))]],
        "hires": [
            [offer(x("Moss", f"a day's work on {j}", "Dean", "today"), x("Dean", "5 coin", "Moss", "today", "kept(1)"))],
            [offer(x("Moss", f"a day's work on {j}", "Dean", "day 21"), x("Dean", "5*kept(1) coin", "Moss", "day 21"))],
        ],
        "lends": [[offer(x("Cora", "30 coin", "Wren"), x("Wren", "36 coin", "Cora", "day 30"))]],
        "covers": [
            [offer(x("Lark", "1 coin", "Nye", two), x("Nye", "10 coin", "Lark", two, "brought('upper field') < 3"))],
            [offer(x("Lark", "1 coin", "Nye", two)), offer(x("Nye", "(10 if brought('upper field') < 3 else 0) coin", "Lark", two))],
        ],
        "puts up": [[{"do": "board", "name": "square"}, offer(x("Hale", "4 coin", "you"), x("you", "1 grain", "Hale"), name="square")]],
        "keeps": [[offer(x("Penn", "a day's work", "Moss", "every day from 22"), x("Moss", "6 coin", "Penn", "every day from 22", "kept(1)"), ends=e)] for e in ("Moss, Penn", "Moss Penn", "either Moss or Penn".removeprefix("either "))],
        "sells on": [[offer(x("Cora", "what Cora gets from deal 2", "Penn"), x("Penn", "90 coin", "Cora"))]],
        "purse": [[{"do": "purse", "name": "Chest", "to": to, "much": "2"}, offer(x("Nye", "20 coin", "Chest"))] for to in ("Penn", "Nye, Penn", "me and Penn", "Nye Penn")],
    }


WRONG = {
    "sells": [offer(x("Dean", "5 grain", "Penn"), x("Penn", "12 coin", "Dean"))],
    "hires": [offer(x("Moss", "a day's work", "Dean", "today"), x("Dean", "5 coin", "Moss", "today"))],
    "lends": [offer(x("Cora", "30 coin", "Wren"), x("Wren", "36 coin", "Cora", "every day from 22 to 30"))],
    "covers": [offer(x("Lark", "1 coin", "Nye", "every day from 22 to 26"), x("Nye", "10 coin", "Lark", "day 26", "brought('upper field') < 3"))],
    "puts up": [offer(x("Hale", "4 coin", "you"), x("you", "1 grain", "Hale"), to="all")],
    "keeps": [offer(x("Penn", "a day's work", "Moss", "every day from 22"), x("Moss", "6 coin", "Penn", "every day from 22"), ends="Moss, Penn")],
    "sells on": [offer(x("Cora", "5 coin", "Penn", "every day from 21 to 200"), x("Penn", "90 coin", "Cora"))],
    "purse": [{"do": "purse", "name": "Chest", "to": "Nye, Penn"}, offer(x("Nye", "20 coin", "Chest"))],
}


@pytest.mark.parametrize("name", quiz.ERRANDS)
def test_an_errand_is_right_when_it_comes_to_what_was_asked(name):
    _, j = quiz.ready(name)
    for acts in answers(j)[name]:
        assert quiz.came_right(name, acts)[0], quiz.came_right(name, acts)
    assert not quiz.came_right(name, WRONG[name])[0] and not quiz.came_right(name, [])[0]


def test_what_it_takes_to_pass():
    good = [("sentences", k, True) for k in quiz.SAYS for _ in range(5)] + [("errands", k, True) for k in quiz.ERRANDS for _ in range(3)]
    assert quiz.verdict(good) == []
    one = [(p, k, r and not (k == "sells" and i % 3)) for i, (p, k, r) in enumerate(good)]
    assert quiz.verdict(one) == ["sells: 1 of 3"]
    order, asked = quiz.sentences(1)
    assert sorted(order) == sorted(quiz.SAYS) and "offer" not in asked["messages"][1]["content"].split("\n")[0]
    assert quiz.marked(order, {"content": json.dumps({"think": "", "answers": {str(i): str(quiz.SAYS[k][1]).lower() for i, k in enumerate(order, 1)}})}) == dict.fromkeys(quiz.SAYS, True)
