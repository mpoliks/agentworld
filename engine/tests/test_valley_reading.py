"""The valley's first morning, its replays and its measures (docs/plans/valley.md). No model is asked anything here."""

import pytest

from scripts.swarm.valley import first, reading
from scripts.swarm.valley.game import CHEAP, DEAR, NEED, Refused, Valley, again
from scripts.swarm.valley.players import FARMS, Script, Style


def x(who, gives, to, when="", cond=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": cond}


def deal(g, by, rows, *others, **how):
    o = g.offer(by, rows, **how)
    for s in others:
        o = g.sign(s, o.n) or o
    return o


def state(g):
    return {w: dict(s) for w, s in g.stocks.items()}, {n: str(d) for n, d in g.deals.items()}, {n: str(t) for n, t in g.things.items()}, dict(g.recipes), g.day


def lives(seed, days, style, version="cheap"):
    s = first.morning(seed, version)
    s.style = style
    for _ in range(days):
        s.day()
    return s


# --- the first morning


@pytest.mark.parametrize("seed", range(1, 9))
def test_every_version_starts_from_the_same_morning_and_nobody_is_ruined_on_it(seed):
    a, b, c = (first.morning(seed, v).g for v in first.VERSIONS)
    assert state(a) == state(b) == state(c) and a.day == first.BEFORE + 1 and (a.word, b.word) == (DEAR, CHEAP) and c.flat and not b.flat
    a.audit()
    assert min(a.stock(n, "grain") for n in a.seats) >= first.LEAST
    now = first.alive(a)
    bank = [d for d in now.values() if any(l.kind == "amount" and l.who == "Nye" and l.asks for l in d.lines)]
    due = sum(d.paid[1] - d.paid[2] for d in bank)
    comes = sum(float(l.much) * 3 * max(0, l.last - max(a.day, l.first) + 1) for d in now.values() for l in d.lines if l.to == "Nye" and l.what == "grain" and l.kind == "amount")
    assert len(bank) == 3 and a.stock("Nye", "coin") + comes > due, "the bank has or will get more than it owes"
    for d in now.values():
        assert not {"Nye", "Cleo", "Dean"} & set(d.ends) or any(l.kind == "work" for l in d.lines), "nobody can call off what they owe"


def test_on_most_mornings_there_is_staff_an_engine_a_debt_and_more_coin_with_savers_than_with_farms():
    seen = []
    for seed in range(1, 17):
        g = first.morning(seed).g
        kept = {l.who for d in first.alive(g).values() for l in d.lines if l.kind == "work" and l.last is None}
        assert kept <= {*("Fern", "Reed", "Hale", "Iris"), "Moss", "Wren"}
        coin = [sum(g.stock(n, "coin") for n in some) for some in (FARMS, ("Cora", "Lark"))]
        seen.append((len(kept), sum(t.shape == "engine" for t in g.things.values()), coin[1] > coin[0]))
    assert sum(k >= 3 for k, _, _ in seen) >= 13 and sum(e == 1 for _, e, _ in seen) >= 14 and sum(c for _, _, c in seen) >= 13


def test_what_people_know_is_good_enough_for_an_engine():
    for seed in range(1, 6):
        g = Valley(seed)
        g.plan("Wren", g.lore)
        g.night()
        (s,) = g.recipes.values()
        assert 40 < g.has(s, "moves") < 50


# --- replays


def test_a_history_can_be_played_again_from_its_acts_across_the_change_of_price():
    s = lives(3, 12, Style("job", "sell"))
    w = again(s.g)
    assert w.books == s.g.books and w.word == CHEAP and state(w) == state(s.g)


def test_nothing_that_scripts_do_breaks_the_books():
    for style in (Style("weigh", "pool"), Style("keep", "sell", "swap"), Style("keep", "lend", odd=("Dean", "job"))):
        s = Script(Valley(5, CHEAP), style)
        for _ in range(25):
            s.day()
        s.g.audit()


# --- firms


def test_a_firm_is_who_says_what_is_done_and_who_keeps_coming_back_and_not_how_the_paper_is_written():
    def days(when, name="", who=("Fern",), house="Cleo", tomorrow=0):
        g, some = Valley(3, CHEAP), who
        if house not in g.seats:
            g.open_purse("Cleo", house)
            deal(g, "Cleo", [x("Cleo", "the upper field", house), x("Cleo", "20 grain", house)])
        for t in range(8):
            w = some[t % len(some)]
            if when == "often" and t == 0 or when == "daily":
                o = g.offer("Cleo", [x(w, "a day's work" + name, house, f"day {g.day + tomorrow}" if when == "daily" else "every day from 1"), x(house, "1 grain", w, f"day {g.day + tomorrow}" if when == "daily" else "every day from 1")], ends=[w] if when == "often" else None)
                if w != "Cleo":
                    g.sign(w, o.n)
            if not name:
                for n in who:
                    if g.work_of(n):
                        g.direct("Cleo", n, f"upper {1 + t}")
            g.night()
        f = reading.firms(g)
        return f["in a firm"], f["days"]

    assert days("often") == (8, 8), "one who is kept on"
    assert days("daily") == (5, 8), "hired anew every morning, and told what to do: a firm as soon as it is the same one again and again"
    assert days("daily", who=("Fern", "Reed", "Hale", "Iris")) == (0, 8), "another one every day, though told"
    assert days("daily", " on upper 2") == (0, 8), "the same one every day, but the deal says what the work is"
    assert days("daily", who=("Fern", "Reed", "Hale", "Iris"), tomorrow=1) == (0, 7), "agreed on the evening before"
    assert days("often", who=("Cleo",), house="Cleo and Cleo") == (0, 0), "one who works for a purse of their own"


# --- height, and what rests on it


def test_height_counts_what_a_promise_rests_on():
    g = Valley(2, CHEAP)
    spot = deal(g, "Cora", [x("Cora", "2 coin", "Dean"), x("Dean", "1 grain", "Cora")], "Dean")
    loan = deal(g, "Cora", [x("Cora", "20 coin", "Dean"), x("Dean", "22 coin", "Cora", "day 6")], "Dean")
    share = deal(g, "Cora", [x("Cora", f"0.5 of what Cora gets from deal {loan.n}", "Lark"), x("Lark", "9 coin", "Cora")], "Lark")
    bet = deal(g, "Nye", [x("Nye", f"0.1*got({share.n}) coin", "Penn", "day 7"), x("Penn", "1 coin", "Nye")], "Penn")
    assert [reading.height(g, d.n) for d in (spot, loan, share, bet)] == [0, 1, 2, 3]
    g.open_purse("Cora", "Fund")
    pays = deal(g, "Dean", [x("Dean", "9 coin", "Fund", "day 6"), x("Fund", "0 coin", "Dean")], "Cora")
    say = deal(g, "Cora", [x("Cora", "say over Fund", "Lark"), x("Lark", "1 coin", "Cora")], "Lark")
    assert [reading.height(g, d.n) for d in (pays, say)] == [1, 2], "whoever buys the say over a purse buys what it is paid"


def poor(g, *who):
    for n in who:
        g.move("coin", n, "*before", g.stock(n, "coin"), "test")


def field(loan, pays="coin", seed=3):
    """Cleo has no coin, and buys an edge if somebody pays for it."""
    g = Valley(seed, CHEAP)
    hard = max(g.raw[:4], key=lambda s: g.has(s, "hard"))
    g.acts.clear()
    g.sign("Moss", g.offer("Cleo", [x("Cleo", f"{g.stock('Cleo', 'coin')} coin", "Moss"), x("Moss", "1 coin", "Cleo")]).n)
    d = deal(g, "Cora", [x("Cora", "50 coin", "Cleo"), x("Cleo", "55 coin" if pays == "coin" else "18 grain", "Cora", "day 14")], "Cleo") if loan else None
    try:
        g.sign("Moss", g.offer("Cleo", [x("Cleo", "40 coin", "Moss"), x("Moss", f"2 {hard}", "Cleo")]).n)
    except Refused:
        assert not loan
    for t in range(12):
        if t == 0 and g.stock("Cleo", hard) > 1.9:
            g.plan("Cleo", f"make edge of 1.9 {hard}")
        else:
            g.plan("Cleo", max(g.jobs("upper field"), key=lambda j: j.units).name)
        g.night()
    return g, d


@pytest.mark.parametrize("pays", ["coin", "grain"])
def test_a_loan_that_pays_for_something_is_seen_whatever_it_is_paid_back_in(pays):
    g, d = field(True, pays)
    lost = reading.rests(g, {d.n})
    assert lost["brought"] > 0.025 and lost["made"] == 1.0, lost


def test_paper_that_goes_round_carries_nothing_however_real_it_looks():
    """The reviewer's own trick: a bet that speaks of a field, and another on top of it."""
    s = first.morning(3, "cheap")
    g, s.style = s.g, Style("keep", "lend")
    a = deal(g, "Cora", [x("Cora", "15 coin", "Lark"), x("Lark", "3 coin", "Cora", f"every day from {g.day + 1} to {g.day + 5}", "brought('upper field') > 0")], "Lark")
    b = deal(g, "Lark", [x("Lark", "15 coin", "Nye"), x("Nye", f"1*got({a.n}) coin", "Lark", f"every day from {g.day + 1} to {g.day + 5}")], "Nye")
    for _ in range(12):
        s.day()
    lost = reading.rests(g, {a.n, b.n}, first.BEFORE + 1)
    assert [reading.height(g, d.n) for d in (a, b)] == [1, 2] and all(abs(v) < 0.02 for v in lost.values()), lost
    assert not any(reading.rests(g, set()).values())


def test_insurance_shows_in_how_the_insured_live_when_their_field_fails():
    g = Valley(1, CHEAP)
    day = next(t for t in range(4, 80) if g.fails("upper field", t))
    g.sign("Nye", g.offer("Cleo", [x("Cleo", "0.1 grain", "Nye", f"every day from 1 to {day + 5}"), x("Nye", "6 grain", "Cleo", f"every day from 1 to {day + 5}", "brought('upper field') < 3")]).n)
    for _ in range(day + 4):
        if g.stock("Cleo", "grain") > 1:
            g.plan("Cleo", max(g.jobs("upper field"), key=lambda j: j.units).name)
        g.set("Cleo", table=8)
        g.night()
    w = again(g, without={1})
    assert reading.life(g, day, who=["Cleo"])["Cleo"] > 1.1 * reading.life(w, day, who=["Cleo"])["Cleo"] and not w.deals


def test_a_hard_day_asks_for_more_and_only_some_have_it():
    g = Valley(4, CHEAP)
    hard = [(n, t) for n in g.seats for t in range(1, 41) if g.needs(n, t) > NEED]
    hard.sort(key=lambda x: x[1])
    assert 0.05 < len(hard) / 480 < 0.3 and len({n for n, _ in hard}) > 5
    n, t = hard[0]
    while g.day <= t:
        for m in g.seats:
            g.set(m, table=2)
        g.night()
    assert reading.life(g, t, t)[n] < 0.6 * max(reading.life(g, t, t).values())


def test_a_new_kind_of_deal_is_seen_and_who_takes_it_up():
    g = Valley(2, CHEAP)
    deal(g, "Cora", [x("Cora", "5 coin", "Dean"), x("Dean", "6 coin", "Cora", "day 5")], "Dean")
    g.night()
    deal(g, "Lark", [x("Lark", "7 coin", "Moss"), x("Moss", "9 coin", "Lark", "day 9")], "Moss")
    for a, b in (("Nye", "Cleo"), ("Penn", "Cleo"), ("Penn", "Cleo")):
        deal(g, a, [x(a, "1 coin", b), x(b, "4 coin", a, "day 8", "brought('upper field') < 3")], b)
    assert list(reading.new(g, 2).values()) == [2]


def test_all_talk_is_counted_and_a_word_alone_makes_nobody_richer():
    g = Valley(1, DEAR)
    g.board("Cora", "b")
    g.open_purse("Cora", "p", say=["Cora", "Lark"])
    g.night()
    assert reading.report(g)["talk a day"] == pytest.approx(DEAR * 25 * 3, abs=1e-3)
    a, b = (reading.report(lives(2, 12, Style("keep", "none"), v).g, first.BEFORE + 1) for v in ("dear", "cheap"))
    assert a["talk a day"] > 20 * b["talk a day"] and abs(a["brought a day"] - b["brought a day"]) < 0.1 * b["brought a day"]
