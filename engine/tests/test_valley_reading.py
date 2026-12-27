"""The valley's first morning, its replays and its measures (docs/plans/valley.md). No model is asked anything here."""

import pytest

from scripts.swarm.valley import first, reading
from scripts.swarm.valley.game import CHEAP, DEAR, Refused, Valley, again
from scripts.swarm.valley.players import Script, Style, play


def x(who, gives, to, when="", cond=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": cond}


def deal(g, by, rows, *others):
    o = g.offer(by, rows)
    for s in others:
        o = g.sign(s, o.n)
    return o


def state(g):
    return {w: dict(s) for w, s in g.stocks.items()}, {n: str(d) for n, d in g.deals.items()}, {n: str(t) for n, t in g.things.items()}, dict(g.recipes), g.day


@pytest.mark.parametrize("seed", [1, 2, 3, 4])
def test_every_version_starts_from_the_same_morning_with_people_kept_on_and_coin_lent(seed):
    a, b, c = (first.morning(seed, v).g for v in first.VERSIONS)
    assert state(a) == state(b) == state(c) and a.day == first.BEFORE + 1 and (a.word, b.word) == (DEAR, CHEAP) and c.flat and not b.flat
    now = first.alive(a)
    kept = [d for d in now.values() if any(l.kind == "work" and not l.job and l.last is None for l in d.lines)]
    assert len(kept) >= 3 and any(reading.funded(a, d, l) for d in now.values() for l in d.lines) and any(t.shape == "engine" for t in a.things.values())
    assert any("sold" in l.what or any(n == "sold" for n, _ in l.calls) for d in now.values() for l in d.lines) and any(l.asks for d in now.values() for l in d.lines)
    a.audit()


def test_a_history_can_be_played_again_from_its_acts_across_the_change_of_price():
    s = first.morning(3, "cheap")
    s.style = Style("job", "pool")
    for _ in range(12):
        s.day()
    w = again(s.g)
    assert w.books == s.g.books and w.word == CHEAP and state(w) == state(s.g)
    assert reading.firms(s.g, 1, 40)["kept on"] > 0 and reading.firms(s.g, 45)["kept on"] < reading.firms(s.g, 45)["named"]


def test_height_counts_what_a_promise_rests_on():
    g = Valley(2, CHEAP)
    spot = deal(g, "Cora", [x("Cora", "2 coin", "Dean"), x("Dean", "1 grain", "Cora")], "Dean")
    loan = deal(g, "Cora", [x("Cora", "20 coin", "Dean"), x("Dean", "22 coin", "Cora", "day 6")], "Dean")
    share = deal(g, "Cora", [x("Cora", f"0.5 of what Cora gets from deal {loan.n}", "Lark"), x("Lark", "9 coin", "Cora")], "Lark")
    bet = deal(g, "Nye", [x("Nye", f"0.1*got({share.n}) coin", "Penn", "day 7"), x("Penn", "1 coin", "Nye")], "Penn")
    assert [reading.height(g, d.n) for d in (spot, loan, share, bet)] == [0, 1, 2, 3]


def test_a_loan_feels_the_ground_and_a_ring_does_not():
    s = play(3, CHEAP, Style("job", "lend", "ring"), 45)
    real, empty = reading.feels(s.g)
    loans = {n for n, d in s.g.deals.items() if n not in s.tricks and any(reading.funded(s.g, d, l) for l in d.lines)}
    assert s.tricks & empty and len(s.tricks & real) <= 0.1 * len(s.tricks & empty) and loans & real and len(loans & empty) <= len(loans & real) / 5


def test_coin_that_goes_round_gains_no_hands():
    """Three who lend each other coin before one of them buys stuff: by the bare count it came through many hands, and by the count that asks what is real through none."""
    g = Valley(2, CHEAP)
    for _ in range(3):
        for a, b in (("Cora", "Lark"), ("Lark", "Nye"), ("Nye", "Cora")):
            deal(g, a, [x(a, "100 coin", b), x(b, "100 coin", a, "day 9")], b)
    deal(g, "Cora", [x("Cora", "60 coin", "Moss"), x("Moss", f"5 {g.raw[0]}", "Cora")], "Moss")
    bare, honest = reading.traced(g), reading.traced(g, real=set())
    assert sum(v for h, v in bare.items() if h > 1) > 20 and set(honest) == {0} and sum(honest.values()) == pytest.approx(60)


def test_a_new_kind_of_deal_is_seen_and_who_takes_it_up():
    g = Valley(2, CHEAP)
    deal(g, "Cora", [x("Cora", "5 coin", "Dean"), x("Dean", "6 coin", "Cora", "day 5")], "Dean")
    g.night()
    deal(g, "Lark", [x("Lark", "7 coin", "Moss"), x("Moss", "9 coin", "Lark", "day 9")], "Moss")
    for a, b in (("Nye", "Cleo"), ("Penn", "Cleo"), ("Penn", "Cleo")):
        deal(g, a, [x(a, "1 coin", b), x(b, "4 coin", a, "day 8", "brought('upper field') < 3")], b)
    assert list(reading.new(g, 2).values()) == [2]


def test_nothing_that_scripts_do_breaks_the_books():
    for style in (Style("weigh", "pool"), Style("keep", "none", "swap")):
        s = Script(Valley(5, CHEAP), style)
        for _ in range(25):
            s.day()
        s.g.audit()
    with pytest.raises(Refused):
        s.g.offer("Cleo", [x("Cleo", "1 coin", "Nobody")])
