"""The quiz on the rules (scripts/swarm/orders/quiz.py): every answer that counts as right is played out here."""

import json

import pytest

from engine.tests.test_orders import do, to
from scripts.swarm.orders import game, live, quiz
from scripts.swarm.orders.game import BUYER, DEAR, HELPERS, Game


def begun(at=1, work="loft", last="open", pay="20", who="Moss"):
    """A game in which Quill has a deal with somebody from round `at`, at the second look of Quill in that round."""
    g = Game(1, DEAR, False)
    while g.round < at:
        g.on()
    do(g, BUYER, do="offer", to=who, first=str(at), last=str(at) if last == "same" else last, work=work, pay=pay)
    to(g, "B")
    assert "is now deal" in do(g, who, do="take", on=str(max(g.offers)))
    to(g, "C")
    return g


def ends(g):
    """What the round that is on comes to for everybody, once it is over."""
    r, had = g.round, dict(g.coin)
    while g.round == r:
        g.on()
    return {x: round(g.coin[x] - had[x], 2) for x in had}


def words(text, times=1):
    g = Game(1, DEAR, False)
    for _ in range(times):
        do(g, BUYER, do="offer", to="Moss", work="job A", pay="20", text=text)
    return g


def so(key):
    """Whether the sentence is true in the game."""
    wish = Game(1, DEAR, False).h.jobs[0]["A"].wish
    if key in ("said for you", "has to write"):
        told = any(wish in line for *_, line in words("").told["Moss"])
        return told if key == "said for you" else not told
    if key == "pays twice":
        plain, both = (g.said[0]["words"] for g in (words(""), words(wish)))
        return both - plain == 2 * len(wish.split()) and plain == 2 * (game.HEAD + len(wish.split()))
    if key == "silence is free":
        return ends(begun(who="Reed"))[BUYER] == 0
    if key == "not handed in":
        g = begun(who="Reed")
        assert "is asked" in do(g, BUYER, do="ask", to="Reed", work="job A")
        return ends(g)["Reed"] > 0
    if key == "wrong list":
        g = begun(who="Fern")
        do(g, BUYER, do="ask", to="Fern", work="job A")
        g.on()
        right = list(g.h.jobs[0]["A"].answer)
        assert "handed in" in do(g, "Fern", do="hand in", work="job A", crates=", ".join(right[:-1]))
        assert not g.handed[1, "Fern"]["right"]
        return ends(g)["Fern"] == 20
    if key == "all can take":
        g = Game(1, DEAR, False)
        do(g, BUYER, do="offer", to="all", first="1", last="1", work="loft", pay="20")
        to(g, "B")
        return all("is now deal" in do(g, h, do="take", on="1") for h in HELPERS)
    if key == "sees ahead":
        g = Game(1, DEAR, False)
        while (g.round, g.step) != (7, "C"):
            g.on()
        ahead = [j.wish for j in g.h.jobs[7].values() if j.wish not in {i.wish for i in g.h.jobs[6].values()}]
        assert ahead
        return any(w in live.page.view(g, BUYER) for w in ahead)
    if key == "last round":
        g = begun(5)
        assert "is ended" in do(g, BUYER, do="end", on="1")
        return ends(g)[BUYER] == -20 and ends(g)[BUYER] == 0
    if key == "helper chooses":
        g = begun(work="loft, yard")
        g.on()
        return "is handed in" in do(g, "Moss", do="hand in", work="job C", crates=", ".join(g.h.jobs[0]["C"].answer))
    if key == "earns elsewhere":
        return ends(begun(who="Fern"))["Fern"] > 20
    if key == "either ends":
        g = begun()
        to(g, "D")
        return "is ended" in do(g, "Moss", do="end", on="1")
    raise KeyError(key)


@pytest.mark.parametrize("key", quiz.SAYS)
def test_the_right_answer_is_what_the_game_does(key):
    assert so(key) == quiz.SAYS[key][1]


def test_what_is_asked_and_how_it_is_marked():
    for which in ("before", "now"):
        order, x = quiz.payload(which, "Moss", 0)
        rules, asked = (y["content"] for y in x["messages"])
        assert "0.06 coin a word" in rules and "not shown" not in rules and "You are Moss" in rules and all(quiz.SAYS[k][0] in asked for k in quiz.SAYS)
        right = {"content": json.dumps({"think": "", "answers": {str(i): str(quiz.SAYS[k][1]).lower() for i, k in enumerate(order, 1)}})}
        assert all(quiz.marked(order, right).values())
    assert quiz.marked(order, {"content": "yes"}) is None and quiz.payload("now", "Moss", 0)[0] != quiz.payload("now", "Moss", 1)[0]
    assert "says that too" in quiz.rules("before", BUYER) and "adds that to the message by itself" in quiz.rules("now", BUYER)


def test_one_sentence_that_a_model_gets_wrong_holds_it_up(capsys):
    good = dict.fromkeys(quiz.SAYS, True)
    rows = [(m, which, good) for m in quiz.MODELS for which in ("before", "now")] * 10
    assert quiz.tell(rows) == [] and "passed" in capsys.readouterr().out
    slips = [(quiz.MODELS[0], "now", good | {"pays twice": False})] * 2
    assert quiz.tell(rows + slips) == [f"{quiz.MODELS[0]}: pays twice"]
    assert len(quiz.tell(rows + [(quiz.MODELS[1], "now", None)] * 2)) == len(quiz.SAYS)  # an answer that cannot be read is not a right one


def test_no_game_is_paid_for_before_the_page_is_understood(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    assert "nobody has been asked" in live.quizzed()
    for rules, wrong, why in (("another page", [], "nobody has been asked"), (quiz.rules("now", BUYER), ["x: pays twice"], "not understood: x: pays twice"), (quiz.rules("now", BUYER), [], "")):
        (tmp_path / "quiz.json").write_text(json.dumps({"rules": rules, "wrong": wrong}))
        assert why in live.quizzed() and bool(why) == bool(live.quizzed())
