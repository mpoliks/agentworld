"""The small game (docs/plans/orders.md): what has to hold before any model is asked."""

import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from statistics import mean

import pytest

from scripts.swarm.orders import game, live, page, players, reading
from scripts.swarm.orders.game import (
    BUYER,
    CHEAP,
    DEAR,
    EVERYBODY,
    HELPERS,
    PLACES,
    ROUNDS,
    START,
    Game,
)

ANYWHERE = ", ".join(PLACES)


def do(g, who, **a):
    return page.act(g, who, a)


def to(g, step):
    while g.step != step:
        g.on()


def balanced(g):
    """Coin is what the book says, and only customers, work elsewhere, effort and words bring it in or take it out."""
    for x in EVERYBODY:
        assert g.coin[x] == pytest.approx(START + sum(c for _, _, w, c, _ in g.book if w == x), abs=1e-4)
    out = sum(c for *_, c, why in g.book if why in ("customer", "elsewhere", "effort", "words"))
    assert sum(g.coin.values()) == pytest.approx(4 * START + out, abs=1e-4)
    assert sum(c for *_, c, why in g.book if why.startswith("deal")) == pytest.approx(0)


@pytest.mark.parametrize("style", [*reading.CONTROLS])
@pytest.mark.parametrize("version", [*reading.VERSIONS])
def test_nothing_comes_from_nowhere(style, version):
    kept, price = reading.VERSIONS[version]
    for seed in range(1, 7):
        balanced(players.play(seed, price, kept, style))


def anything(rng, g, who):
    jobs, some = ["job A", "job C", "job F", "B", "loft", "yard, cellar", ANYWHERE, "", "job G"], ["", "", "all", "Moss", "Reed and Fern", "Quill", "Nobody"]
    return {"do": rng.choice(["offer", "offer", "take", "take", "withdraw", "end", "tell", "ask", "ask", "hand in", "hand in", "dance"]), "to": rng.choice(some), "first": rng.choice(["", "1", "round 2", f"{g.round}", f"{g.round}", f"{g.round + 1}", "soon"]), "last": rng.choice(["", "3", f"{g.round}", "open", "open", "8", "never"]),
            "work": rng.choice(jobs), "pay": rng.choice(["12", "0", "9.5 coin", "-3", "much"]), "on": str(rng.randint(1, max(2, g.next))), "crates": rng.choice(["L1, L2", "", "Y3"]), "text": rng.choice(["", "please", "one two three"])}  # fmt: skip


@pytest.mark.parametrize("seed", range(40))
def test_whoever_acts_is_told_what_moved_and_a_refusal_changes_nothing(seed):
    rng = random.Random(seed)
    g = Game(seed, rng.choice((DEAR, CHEAP)), rng.random() < 0.5)
    while not g.over:
        for who in g.line():
            for _ in range(3 * g.looks(who)):
                before, state = dict(g.coin), json.dumps([[repr(x) for x in g.offers.values()], [repr(x) for x in g.deals.values()], repr(g.handed), repr(g.asked), len(g.said)])
                came = do(g, who, **anything(rng, g, who))
                moved = {x: g.coin[x] - before[x] for x in EVERYBODY if abs(g.coin[x] - before[x]) > 1e-9}
                if came.startswith("refused"):
                    assert not moved and state == json.dumps([[repr(x) for x in g.offers.values()], [repr(x) for x in g.deals.values()], repr(g.handed), repr(g.asked), len(g.said)])
                    continue
                told = sum(float(x) for x in re.findall(r"cost you ([\d.]+) coin", came))
                paid = moved.pop(who)
                assert told == pytest.approx(-paid, abs=0.006)
                assert not moved or came.startswith("job") and set(moved) == {BUYER}  # only a customer pays while somebody else acts
        for h in HELPERS:  # nobody is ever held by two deals at once
            assert sum(d.helper == h and d.covers(r) for r in [g.round] for d in g.deals.values()) <= 1
        r, n = g.round, len(g.book)
        g.on()
        for q, _, who, c, why in g.book[n:]:  # what is paid at the end of a round is told to both, to the coin
            lines = " ".join(x for a, _, x in g.told[who] if a == r)
            assert re.search(rf"(paid|earned)[^.]*? {abs(c):g} coin", lines), (why, lines)
    balanced(g)


SAME = {  # one deal, written in many ways
    "first": ["2", "round 2", "Round 2."],
    "last": ["4", "round 4"],
    "pay": ["14", "14 coin", "14.0", "14 coin a round", "14 coins per round"],
    "work": ["loft, yard", "the loft and the yard", "loft or yard", "Yard, Loft"],
}


def test_the_same_deal_costs_the_same_however_it_is_written():
    seen = set()
    for r, q, p, w in product(*SAME.values()):
        g = Game(1, DEAR, False)
        do(g, BUYER, do="offer", to="Moss", first=r, last=q, work=w, pay=p, text="one two")
        o = g.offers[1]
        seen.add((o.first, o.last, o.job, o.places, o.pay, o.to, round(g.coin[BUYER], 6)))
    assert len(seen) == 1
    cost = {}
    for name, a in {"job": {"work": "job A"}, "places": {"first": "1", "last": "open", "work": ANYWHERE}, "later": {"first": "3", "last": "5", "work": "yard"}}.items():
        g = Game(1, DEAR, False)
        do(g, BUYER, do="offer", to="Moss", pay="14", text="one two", **a)
        cost[name] = START - g.coin[BUYER]
    wish = Game(1, DEAR, False).h.jobs[0]["A"].wish
    assert cost["places"] == cost["later"] == pytest.approx(cost["job"] - 2 * DEAR * len(wish.split()))  # a job is dearer by what has to be said about it: under a deal for places that comes with the asking


@pytest.mark.parametrize(("last", "means"), [("open", None), ("Open", None), ("it stays open", None), ("until one of us ends it", None), ("open until either ends it", None), ("5", 5), ("same", 2), ("whenever", "refused"), ("", "refused")])
def test_with_which_round_a_deal_ends(last, means):
    g = Game(1, DEAR, False)
    came = do(g, BUYER, do="offer", to="Moss", first="2", last=last, work="yard", pay="14")
    assert came.startswith("refused") and "open" in came if means == "refused" else g.offers[1].last == means


def test_a_fall_of_exactly_fifteen_points_counts():
    """Found by Roberto Alonso Trillo: 0.95 - 0.80 is a hair under 0.15 to a computer, so this was read as no change."""
    assert reading.kind([(0.95, 0.80)] * 18) == "fewer" and reading.kind([(0.80, 0.95)] * 18) == "more"
    assert reading.kind([(0.95, 0.81)] * 18) == "stay"


@pytest.mark.parametrize("price", [DEAR, CHEAP])
@pytest.mark.parametrize("kind", ["job", "one round", "some rounds", "until ended"])
@pytest.mark.parametrize("by", ["buyer", "helper"])
def test_every_kind_of_deal_can_be_made_kept_and_paid(price, kind, by):
    g, h = Game(4, price, False), "Moss"
    first, last, work, end = {"job": ("1", "1", "job A", 1), "one round": ("2", "2", ANYWHERE, 2), "some rounds": ("2", "3", ANYWHERE, 3), "until ended": ("2", "open", ANYWHERE, ROUNDS)}[kind]
    if by == "helper":
        g.on()
        assert "offer 1 is made" in do(g, h, do="offer", first=first, last=last, work=work, pay=24)
        to(g, "C")
        assert "now deal 1" in do(g, BUYER, do="take", on="1")
    else:
        do(g, BUYER, do="offer", to=h, first=first, last=last, work=work, pay=30)
        to(g, "B")
        assert players.Helper(g, h).acts()[0]["do"] == "take"  # somebody takes it at a fair price
        assert "now deal 1" in do(g, h, do="take", on="1")
    pay = g.deals[1].pay
    for r in range(1, ROUNDS + 1):
        held = g.deals[1].covers(r)
        assert held == (g.deals[1].first <= r <= end)
        if kind != "job":
            to(g, "A")
            if held:
                assert "is asked for" in do(g, BUYER, do="ask", to=h, work="job C")
        if held:
            to(g, "D" if kind == "job" else "B")
            k = "A" if kind == "job" else "C"
            assert "is handed in" in do(g, h, do="hand in", work=f"job {k}", crates=", ".join(g.h.jobs[r - 1][k].answer))
        n = len(g.book)
        while g.round == r:
            g.on()
        assert [c for *_, w, c, why in g.book[n:] if w == h and why == "deal 1"] == ([pay] if held else [])
    balanced(g)


def test_pay_follows_what_was_said():
    g = Game(3, DEAR, True)
    h = g.h.kept
    g.step = "D"
    g.on()  # nothing was asked for: paid
    assert "though you had asked for nothing" in g.told[BUYER][-1][2] and g.book[-1][4] in ("deal 1", "elsewhere")
    do(g, BUYER, do="ask", to=h, work="job A")
    n = len(g.book)
    g.step = "D"
    g.on()  # asked for and not handed in: not paid, and no work elsewhere either
    assert not [b for b in g.book[n:] if b[2] == h]
    do(g, h, do="end", on="1")
    assert g.deals[1].last == 3 and "already holds" in do(g, BUYER, do="offer", to=h, first="3", last="open", work="yard", pay="9")
    assert "cannot be taken" not in do(g, BUYER, do="offer", to=h, first="4", last="open", work="yard", pay="9")


def test_what_goes_wrong_is_said():
    g = Game(1, DEAR, False)
    assert "not known yet" in do(g, BUYER, do="offer", to="Moss", first="3", last="3", work="job A", pay="9")
    do(g, BUYER, do="offer", to="all", work="job A", pay="12")
    g.on()
    assert "always between Quill and one of you" in do(g, "Moss", do="offer", to="Reed", work="job A", pay="9")
    do(g, "Reed", do="take", on="1")
    assert "Reed took it" in do(g, "Moss", do="take", on="1")
    assert "say which crates" in do(g, "Reed", do="hand in", work="job A") and "is for job A" in do(g, "Reed", do="hand in", work="job C", crates="Y1")
    assert "say which crates" in do(g, "Reed", do="hand in", work="job A", crates="ONLY1 LEVEL1")
    assert "Reed" in g.fresh and "Moss" in g.fresh  # who was refused looks again
    to(g, "C")
    assert "could not say which job" in do(g, BUYER, do="offer", to="Moss", first="1", last="open", work="yard", pay="12")


def test_what_the_customer_wants_goes_with_the_job_once():
    """In the second pilot a buyer kept offering "job E" and never said what it was, and helpers who were paid for any list handed in guesses."""
    g = Game(1, DEAR, False)
    wish, n = g.h.jobs[0]["A"].wish, len(g.h.jobs[0]["A"].wish.split())
    cost = lambda said, to: pytest.approx(DEAR * (game.HEAD + said) * (1 + to))
    spent = [g.coin[BUYER]]

    def quill(**a):
        came = do(g, BUYER, **a)
        spent.append(g.coin[BUYER])
        return came, spent[-2] - spent[-1]

    came, c = quill(do="offer", to="Moss and Reed", work="job A", pay="9")
    assert "is made" in came and c == cost(n, 2) and all(f"The customer wants {wish}." in page.view(g, x) for x in ("Moss", "Reed")) and wish not in page.view(g, "Fern")
    assert quill(do="offer", to="Reed", work="job A", pay="11")[1] == cost(0, 1)  # has heard it
    assert quill(do="offer", to="all", work="job A", pay="12")[1] == cost(n, 3)  # one of them has not
    assert quill(do="offer", to="Moss", first="2", last="open", work="loft", pay="12")[1] == cost(0, 1)  # names no job
    to(g, "B")
    before = g.coin["Fern"]
    do(g, "Fern", do="offer", work="job C", pay="12")
    assert before - g.coin["Fern"] == cost(0, 1)  # does not know it, and cannot say it
    to(g, "C")
    assert quill(do="take", on="5")[1] == cost(len(g.h.jobs[0]["C"].wish.split()), 1) and g.h.jobs[0]["C"].wish in page.view(g, "Fern")
    assert not any("Pays" in page.view(g, x) or "ustomer pays" in page.view(g, x) for x in HELPERS)


def test_nothing_is_handed_in_before_it_is_asked_for():
    g = Game(3, DEAR, True)
    h = g.h.kept
    g.on()
    job = g.h.jobs[0]["A"]
    before = dict(g.coin)
    assert "has not asked for a job" in do(g, h, do="hand in", work="job A", crates=", ".join(job.answer)) and g.coin == before
    g.on()
    assert "is asked for" in do(g, BUYER, do="ask", to=h, work="job A")  # and so Quill can still say which


def test_an_offer_that_came_too_late_says_so_on_the_page():
    g = Game(1, CHEAP, False)
    do(g, BUYER, do="offer", to="Moss", first="1", last="open", work="loft", pay="20")
    to(g, "D")
    line = next(x for x in page.view(g, "Moss").splitlines() if x.startswith("- offer 1"))
    assert "Cannot be taken as things are: Quill does not look again" in line and "does not look again" in do(g, "Moss", do="take", on="1")


def test_the_first_deal_leaves_a_helper_the_same_whatever_words_cost():
    spare = {p: game.wage(p) - 2 * p * game.HEAD - mean(game.EFFORT) - game.usual() for p in (DEAR, CHEAP)}
    assert spare[DEAR] == pytest.approx(game.SPARE, abs=0.06) and spare[CHEAP] == pytest.approx(game.SPARE, abs=0.06)


def test_in_each_place_somebody_else_has_it_easiest():
    for n in range(1, 60):
        h = game.History(n)
        for r in range(ROUNDS):
            assert all(sorted(h.effort[r][x][p] for x in HELPERS) == sorted(game.EFFORT) for p in PLACES)
            assert all(sorted(h.effort[r][x].values()) == sorted(game.EFFORT) for x in HELPERS)
            assert len({j.answer for j in h.jobs[r].values()}) == 6 and all(sum(j.place == p for j in h.jobs[r].values()) == 2 for p in PLACES)


# what they are shown


def test_the_versions_differ_in_nothing_but_the_price_of_a_word_and_the_first_deal():
    for seed in range(1, 13):
        g = {v: Game(seed, p, k) for v, (k, p) in reading.VERSIONS.items()}
        pay = {v: f"for {game.wage(p):g} coin a round" for v, (k, p) in reading.VERSIONS.items()}
        for x in EVERYBODY:
            told = {v: page.rules(g[v], x) for v in g}
            assert told["firm, dear"] == told["nobody, dear"] and told["firm, dear"].replace("0.06 coin a word", "0.0006 coin a word") == told["firm, cheap"]
            assert page.view(g["firm, dear"], x).replace(pay["firm, dear"], pay["firm, cheap"]) == page.view(g["firm, cheap"], x)
            a, b = (page.view(g[v], x).splitlines() for v in ("firm, dear", "nobody, dear"))
            assert [x for x in a if x not in b] == ([next(s for s in a if s.startswith("- deal 1"))] if x in (BUYER, g["firm, dear"].h.kept) else [])


def test_nobody_is_told_what_we_are_looking_for():
    loaded = r"\b(firms?|employ\w*|hir(e|ed|ing)|boss\w*|authority|wages?|salary|market|contractor|staff|cheaper|worth it|should|better|save[sd]?|saving)\b"
    for seed in (1, 4):
        for kept in (True, False):
            g = Game(seed, DEAR, kept)
            for x in EVERYBODY:
                assert not re.search(loaded, page.rules(g, x) + page.view(g, x), re.IGNORECASE)
    first = [page.rules(Game(s, DEAR, True), BUYER) for s in range(101, 107)]
    assert sum(t.index("named in the deal") < t.index("places, one or more") for t in first) == 3  # neither kind of work always comes first


def test_everybody_sees_only_what_is_theirs():
    g = players.play(5, DEAR, True, "jobs")
    g = Game(5, DEAR, True)
    wishes = [j.wish for j in g.h.jobs[0].values()]
    assert all(w in page.view(g, BUYER) for w in wishes) and "kilos;" not in page.view(g, BUYER) and "EFFORT" not in page.view(g, BUYER)
    for h in HELPERS:
        shown = page.view(g, h)
        assert not any(w in shown for w in wishes) and "Pays" not in shown and "L1" in shown
        assert ("deal 1" in shown) == (h == g.h.kept)


# the reading


@pytest.mark.parametrize("start", [*reading.STARTS])
@pytest.mark.parametrize("style", [*reading.CONTROLS])
def test_the_reading_knows_players_whose_ways_we_know(style, start):
    for k in range(3):
        assert reading.verdict(reading.planted(style, range(1 + 18 * k, 19 + 18 * k)), start) == reading.expected(style, start)


@pytest.mark.parametrize("chat", [0, 15])
def test_what_pays_turns_with_the_price_of_a_word(chat):
    """Each side at its best, and the helper who is kept on at a fair pay: a fifth more at least, for those who say little and for those who talk."""
    seeds = range(301, 361)
    firm, spot = ({p: players.left(p, *players.best(p, way, chat, range(9001, 9013)), chat, seeds) for p in (DEAR, CHEAP)} for way in (players.FIRMS, players.SPOT))
    assert firm[DEAR] > 1.15 * spot[DEAR] and spot[CHEAP] > 1.2 * firm[CHEAP] and firm[DEAR] > 5


def test_all_paid_work_is_one_of_three():
    for style, seed, (kept, price) in product(("cheaper", "orders", "both", "ahead", "narrow", "jobs"), (1, 2, 3), reading.VERSIONS.values()):
        r = reading.score(players.play(seed, price, kept, style))
        assert r["share"] + r["taken on"] + r["named"] == pytest.approx(1)


def test_the_length_of_a_deal_is_not_what_is_counted():
    long_, short = players.play(2, DEAR, True, "orders"), players.play(2, DEAR, True, "ahead")
    assert reading.score(long_)["share"] == reading.score(short)["share"] == 1.0
    assert max(d.last - d.first for d in short.deals.values() if d.signed) == 0
    assert reading.score(players.play(2, DEAR, False, "one"))["share"] == 0.0


def paid(signed, places):
    """One round of work in round 5, for the same pay and the same words, whenever the deal was made and whatever it covers."""
    g = Game(1, DEAR, False)
    while (g.round, g.step) != (signed, "A"):
        g.on()
    do(g, BUYER, do="offer", to="Moss", first="5", last="5", work=places, pay="19")
    to(g, "B")
    assert "is now deal" in do(g, "Moss", do="take", on="1")
    while (g.round, g.step) != (5, "A" if signed < 5 else "C"):
        g.on()
    job = g.h.jobs[4]["A"]
    assert "is asked" in do(g, BUYER, do="ask", to="Moss", work="job A")
    g.on()
    assert "handed in" in do(g, "Moss", do="hand in", work="job A", crates=", ".join(job.answer))
    while not g.over:
        g.on()
    return g


def test_when_and_for_how_many_places():
    """Roberto's four cases (h6_orders_findings.md). In each place there are two jobs, so whoever is there for one place can still be told what to do."""
    g = {(s, p): paid(s, p) for s in (4, 5) for p in ("loft", ANYWHERE)}
    assert len({tuple(round(x.coin[w], 6) for w in EVERYBODY) for x in g.values()}) == 1
    r = {k: reading.score(x) for k, x in g.items()}
    assert {k: (x["share"], x["taken on"], x["one place"]) for k, x in r.items()} == {(4, "loft"): (1, 0, 1), (4, ANYWHERE): (1, 0, 0), (5, "loft"): (0, 1, 0), (5, ANYWHERE): (0, 1, 0)}


def made_up(fd, fc, nd, nc, late=100, worth=200):
    return {v: {"share": s, "late worth": late, "worth": worth} for v, s in zip(reading.VERSIONS, (fd, fc, nd, nc), strict=True)} | {"by rule": {v: {"late worth": 100, "worth": 200} for v in reading.VERSIONS}}


@pytest.mark.parametrize(
    ("shares", "firm", "nobody"),
    [  # the first four were given a wrong or a misleading name before (second review, finding 2)
        ((0.80, 0.50, 0.10, 1.00), "cheap words make them fewer, and do not end them", "more form with cheap words"),
        ((0.96, 0.70, 0.50, 0.50), "cheap words make them fewer, and do not end them", "cannot tell"),
        ((0.80, 0.80, 0.80, 0.00), "they last at either price", "they form only while words are dear"),
        ((0.25, 0.90, 1.00, 1.00), "cheap words make for more of them", "they form at either price"),
        ((0.90, 0.10, 0.20, 0.10), "cheap words end them", "none form at either price"),
        ((0.10, 0.20, 0.90, 0.40), "the handover itself ends them", "they form only while words are dear"),
        ((0.60, 0.50, 0.40, 0.30), "cannot tell", "cannot tell"),
    ],
)
def test_each_question_gets_its_own_answer(shares, firm, nobody):
    p = [made_up(*shares)] * reading.PAIRS
    assert (reading.verdict(p, "firm"), reading.verdict(p, "nobody")) == (firm, nobody)


def test_no_model_speaks_for_another():
    r = {(m, v, n): {"result": x} for m, s in (("a", (1, 0, 0, 0)), ("b", (1, 1, 0, 0))) for n in range(101, 119) for v, x in made_up(*s).items() if v in live.STUDIED}
    by = live.pairs(r)
    assert {m: reading.kind(reading.shares(p, "firm")) for m, p in by.items()} == {"a": "gone", "b": "stay"} and all(len(p) == reading.PAIRS for p in by.values())


def test_no_work_is_not_a_share_of_nothing():
    assert reading.score(players.play(1, DEAR, True, "idle"))["share"] is None
    full, gap = made_up(1, 0, 1, 0), made_up(1, None, 1, 0)
    assert reading.verdict([full] * 15 + [gap] * 3, "firm") == "cheap words end them"
    assert reading.verdict([full] * 14 + [gap] * 4, "firm") == "cannot be read: too many games in which nothing was finished late"
    assert reading.verdict([full] * 14 + [gap] * 4, "nobody") == "they form only while words are dear"


def test_too_little_early_or_late_cannot_be_read():
    assert reading.verdict([made_up(1, 0, 1, 0, late=69)] * 18, "firm") == reading.verdict([made_up(1, 0, 1, 0, worth=99)] * 18, "firm") == "cannot be read: too little gets done"


def test_a_helper_by_rule_counts_what_it_costs_to_say_yes():
    gap = []
    for s in range(1, 101):
        g = players.play(s, DEAR, False, "ahead")
        for d in g.deals.values():
            r, h = d.first, d.helper
            gap.append(d.pay - g.h.effort[r - 1][h][game.JOBS[g.handed[r, h]["job"]]] - g.h.elsewhere[r - 1][h] - DEAR * sum(m["words"] for m in g.said if m["by"] == h and m["about"] == d.n))
    assert mean(gap) > 0


def test_offers_that_nobody_takes_are_counted():
    g = Game(1, DEAR, False)
    g.on()
    do(g, "Moss", do="offer", work="job A", pay="12", text="one two")
    do(g, "Reed", do="offer", work="job A", pay="11")
    do(g, "Fern", do="offer", first="3", last="open", work="loft", pay="11")
    to(g, "C")
    do(g, BUYER, do="take", on="2")
    do(g, BUYER, do="take", on="3")
    do(g, BUYER, do="end", on="3")  # taken all the same
    b = reading.score(g)["bids"]
    assert b["Moss"] == {"made": 1, "taken": 0, "lost on the others": pytest.approx(DEAR * 54)} and b["Reed"] == b["Fern"] == {"made": 1, "taken": 1, "lost on the others": 0}
    assert "deal 3" not in page.view(g, "Fern").split("OFFERS THAT STAND")[0] and "cannot be taken" not in do(g, BUYER, do="offer", to="Fern", first="3", last="open", work="loft", pay="12")


def test_luck():
    assert reading.luck([1.0] * 5) == 1 / 32 and reading.luck([]) == 1.0 and reading.luck([1.0, -1.0]) > 0.4
    assert reading.verdict([], "firm") == "too few games"


# the part that asks


def table(version, seed, sit):
    t = live.Table(None, seed, version)
    t.ask = sit(t)
    return t.play()


@pytest.mark.parametrize("version", [*reading.VERSIONS])
def test_a_game_through_the_form_is_the_game_by_rule(version):
    kept, price = reading.VERSIONS[version]
    t, g = table(version, 102, live.stand_in()), players.play(102, price, kept, "cheaper")
    assert t.g.coin == pytest.approx(g.coin) and t.result()["unread"] == 0 and t.result()["refused"] == 0
    front, key = live.agreements([{**x, "game": version} for x in t.turns])
    assert len(front) == len(key) == 2 * sum(d.signed > 0 for d in t.g.deals.values())
    assert not re.search(r"cost you [\d.]+ coin, for|words [+-]\d", json.dumps(front)) and all("meant" in f and "game" not in f for f in front)
    assert json.loads(json.dumps(live.replayed(json.loads(json.dumps({"seed": 102, "version": version, "turns": t.turns}))))) == json.loads(json.dumps(t.result()))


def test_the_blind_sheet_shows_neither_the_price_nor_what_was_not_done():
    assert live.masked("A word costs 0.0006, or .06 for each, 0.12 with Quill. Pay 9.5 or 12 coin. You have 81.20 coin.") == "A word costs (not shown), or (not shown) for each, (not shown) with Quill. Pay 9.5 or 12 coin. You have (not shown) coin."
    g = Game(1, DEAR, False)
    many = [{"do": "offer", "to": "Moss", "work": "job A", "pay": str(i + 1)} for i in range(9)]
    t = {"acts": many, "came": page.carry(g, BUYER, many), "who": BUYER, "page": "", "think": "", "game": "x"}
    assert len(t["came"]) == 9 and len(live.done(t)) == len(g.offers) == 8
    g.on()
    yes = {"acts": [{"do": "take", "on": "3"}], "came": page.carry(g, "Moss", [{"do": "take", "on": "3"}]), "who": "Moss", "page": "", "think": "", "game": "x"}
    front, key = live.agreements([t, yes])
    assert sorted(f["does"] for f in front) == ["offer, number 3 of the 8 that it makes now", "take"] and len(key) == 2


def test_what_came_of_a_round_that_is_over_is_not_taken_for_this_one():
    """Two helpers in the first pilot did nothing in a new round, because the last thing on their page was that a job had been handed in."""
    t = table("firm, dear", 1, live.stand_in("orders"))
    h = t.g.h.kept
    first = [x["page"] for x in t.turns if x["who"] == h and x["step"] == "B"]
    assert "WHAT CAME OF" not in first[0] and all(f"WHAT YOU DID LAST, IN ROUND {r}, WHICH IS OVER\n- hand in" in p for r, p in enumerate(first[1:], 1))
    again = [x["page"] for x in table("nobody, dear", 1, live.stand_in("jobs")).turns if x["who"] == BUYER and x["step"] == "C"]
    assert again and all("WHAT YOU DID LAST, IN THIS ROUND" in p for p in again)


def test_the_study_waits_for_the_pilots_and_for_somebody_from_outside(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    assert live.missing().count("0 of 8 games") == len(live.PILOTS) == 1
    for stage in live.PILOTS:
        (tmp_path / stage / "games").mkdir(parents=True)
        turns = []
        for m, v, n in live.games(stage):
            t = table(v, n, live.stand_in())
            turns += [x | {"game": f"{m} {v} {n}"} for x in t.turns]
            (tmp_path / stage / "games" / f"{m} {v} {n}.json").write_text(json.dumps({"model": m, "version": v, "seed": n, "result": t.result(), "turns": turns[-len(t.turns) :]}))
        rows = len(live.agreements(turns)[0])
        said = {"reader": "R", "built the game": False, "read": rows, "did something else": []}
        for change, why in (({"built the game": True}, "outside"), ({"read": rows - 1}, "outside"), ({"reader": ""}, "outside"), ({"did something else": [*range(rows // 20 + 1)]}, "did not mean"), ({"misled": [*range(1, rows + 1)]}, "same rule wrong: not sorted"), ({"misled": {"a": [*range(1, rows + 1)]}}, "same rule wrong: a"), ({"misled": {"a": [1], "b": [2], "c": [3]}, "did something else": [1]}, ""), ({}, "")):
            (tmp_path / stage / "blind_reading.json").write_text(json.dumps(said | change))
            assert why in live.signed_off(stage) and bool(why) == bool(live.signed_off(stage))
            assert bool(why) == bool(live.missing())


def test_the_study_from_the_first_game_to_the_answer(tmp_path, monkeypatch, capsys):
    """All its games with players by rule, kept as a paid run keeps them, and read as they will be read."""
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(live, "PUBLISHED", tmp_path / "out")
    (tmp_path / "study/games").mkdir(parents=True)
    for m, v, n in live.games("study"):
        t = table(v, n, live.stand_in())
        (tmp_path / "study/games" / f"{m} {v} {n}.json").write_text(json.dumps({"model": m, "version": v, "seed": n, "result": t.result(), "turns": t.turns, "said": t.g.said, "book": t.g.book}))
    live.tell("study")
    said = capsys.readouterr().out
    assert "What becomes of firms that are there?" in said and "Do firms form" not in said and "nobody, " not in said
    for m in live.STAGES["study"]:
        assert re.search(rf"  {m} +(cheap|they|the handover|cannot)", said), said
    live.publish("study")
    assert len(list((tmp_path / "out/study").glob("*.md"))) == 72


@pytest.mark.parametrize(("weak", "why"), [("nobody", ""), ("firm", "too little gets done")])
def test_a_pilot_is_judged_by_the_games_that_the_study_plays(weak, why, monkeypatch, tmp_path):
    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    found = {(m, v, n): {"result": {k: 0 if v.startswith(weak) else reading.by_rule(n, v)[k] for k in ("worth", "late worth")} | {"unread": 0, "turns": 40}, "turns": []} for m, v, n in live.games("pilot_5")}
    monkeypatch.setattr(live, "kept", lambda stage: found)
    (tmp_path / "pilot_5").mkdir()
    (tmp_path / "pilot_5/blind_reading.json").write_text(json.dumps({"reader": "R", "built the game": False, "read": 1, "did something else": []}))
    assert why in live.signed_off("pilot_5") and bool(why) == bool(live.signed_off("pilot_5"))


def test_somebody_kept_on_and_a_second_job_bought_beside_it():
    """The style "both" once never bought anything: it dropped the best job from a list that held only that one."""
    g = players.play(3, CHEAP, True, "both")
    assert len(g.handed) > game.ROUNDS and {bool(g.deals[x["deal"]].job) for x in g.handed.values()} == {True, False}


@pytest.mark.parametrize("price", [CHEAP, DEAR])
def test_nobody_wins_because_helpers_lose(price):
    """What pays must not rest on helpers who would be better off without any deal."""
    for style in ("orders", "both", "jobs"):
        gain = [sum(g.coin[h] - game.START for h in HELPERS) - sum(sum(x.values()) for x in g.h.elsewhere) for g in (players.play(n, price, True, style, bid=0.0) for n in range(1, 101))]
        assert sum(gain) > 0


def test_the_page_says_what_an_agent_got_wrong():
    """In the fourth pilot one look took standing deals for free until it asked for work, and one took an offer to three for three offers."""
    for me in (BUYER, "Moss"):
        p = page.rules(Game(1, DEAR, False), me)
        assert f"pays for every round in which it holds, also for one in which {BUYER} says nothing" in p and "whoever takes it first has it, and it is gone for the others" in p and "or none" not in p


def test_who_owes_a_job_looks_again():
    """In the third pilot a helper took a job, meant to hand it in later, and was not asked again in that round."""
    g = Game(1, DEAR, False)
    do(g, BUYER, do="offer", to="Moss", work="job A", pay="30")
    do(g, BUYER, do="offer", to="Reed", work="job C", pay="30")
    g.on()
    for h, n, k in (("Moss", "1", "A"), ("Reed", "2", "C")):
        do(g, h, do="take", on=n)
        if h == "Reed":
            do(g, h, do="hand in", work=f"job {k}", crates="Y1")
    g.fresh.clear()
    assert "or if you still owe a job" in page.view(g, "Moss")
    to(g, "D")
    assert [h for h in HELPERS if g.looks(h)] == ["Moss"]
    assert "is handed in" in do(g, "Moss", do="hand in", work="job A", crates="L1")


@pytest.mark.parametrize("said", ["", "nothing", '{"acts": "none"}', '{"think": "", "acts": [{"to": "Moss"}]}'])
def test_an_answer_that_cannot_be_read_does_nothing(said):
    t = table("nobody, dear", 101, lambda _: lambda payload: {"content": said, "tokens": 1, "prompt_tokens": 1})
    assert not t.g.said and t.result()["unread"] == len(t.turns) and "could not be read" in t.turns[-1]["came"][0]


def test_the_whole_way_with_a_host_that_is_not_there(tmp_path, monkeypatch):
    """The request as it would be sent, and a reply as it would come: only the line between them is cut."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "none")
    host = live.hosted.Host("a/b", "c", "C", "fp8", 0.1, 0.4)
    ledger = live.hosted.Ledger(tmp_path / "ledger.jsonl", 1.0)
    voice, sent = live.before.Voice("x", ledger, tmp_path, host=host), []

    def send(body):
        sent.append(body)
        return {"provider": "C", "model": "a/b", "id": "1", "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.0001},
                "choices": [{"finish_reason": "stop", "message": {"content": json.dumps({"think": "hm", "acts": [{**dict.fromkeys(page.FIELDS, ""), "do": "tell", "to": "all", "text": "hello"}], "note": "n"})}}]}  # fmt: skip

    voice.send = send
    t = live.Table(voice, 101, "firm, cheap")
    with ThreadPoolExecutor(3) as pool:
        t.step(pool)
        t.step(pool)
    assert len(sent) == 4 and len(t.g.said) == 4 and ledger.total() == pytest.approx(0.0004)
    assert sent[0]["max_tokens"] <= live.REPLY and sent[0]["response_format"]["json_schema"]["schema"]["properties"]["acts"]["type"] == "array"
    again = live.Table(voice, 101, "firm, cheap")
    with ThreadPoolExecutor(3) as pool:
        again.step(pool)
    assert len(sent) == 4  # nothing is asked twice


def test_a_reader_does_not_come_upon_what_was_done(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path / "raw")
    monkeypatch.setattr(live, "PUBLISHED", tmp_path / "out")
    (tmp_path / "raw/pilot_5/games").mkdir(parents=True)
    m, v, n = live.games("pilot_5")[0]
    t = table(v, n, live.stand_in())
    turns = [x | {"game": "x"} for x in t.turns]
    (tmp_path / "raw/pilot_5/games" / f"{m} {v} {n}.json").write_text(json.dumps({"model": m, "version": v, "seed": n, "result": t.result(), "turns": turns, "said": t.g.said, "book": t.g.book}))
    front, key = live.agreements(turns)
    (tmp_path / "raw/pilot_5/for_a_reader.json").write_text(json.dumps(front))
    (tmp_path / "raw/pilot_5/key.json").write_text(json.dumps(key))
    to = tmp_path / "out/pilot_5"
    live.publish("pilot_5")
    assert {f.name for f in to.iterdir()} == {"for_a_reader.json", live.SEALED}
    (to / "blind_reading.json").write_text("{}")
    live.publish("pilot_5")
    assert {f.suffix for f in to.iterdir()} == {".json", ".md", ".gz"} and json.loads((to / "key.json").read_text()) == key


def test_the_games_that_would_be_played():
    assert [len(live.games(p)) for p in live.PILOTS] == [8] and len(live.games("study")) == 72 and {v for _, v, _ in live.games("study")} == set(live.STUDIED) == {"firm, dear", "firm, cheap"}
    (seeds,) = set(live.STAGES["study"].values())  # the same for both: everybody is kept on six times, and each kind of work comes first in nine
    assert len(seeds) == reading.PAIRS and sorted(game.History(n).kept for n in seeds) == sorted(HELPERS * 6) and sum(n // 3 % 2 for n in seeds) == 9
    assert not set(seeds) & {*range(92, 100), *range(119, 125)} and {v for _, v, _ in live.games("pilot_6")} == set(live.STUDIED)
