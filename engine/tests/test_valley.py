"""The valley's engine (scripts/swarm/valley/): the books hold, and one grammar is enough for what we know and for what we do not."""

import random

import pytest

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.game import CHEAP, DEAR, FLOOR, SEATS, Valley
from scripts.swarm.valley.lines import Refused

HAVE = {"farm": 40, "pit": 30, "workshop": 20, "work": 20, "saver": 150, "bank": 120, "trader": 80}  # coin, whatever the valley gives them at first


def world(word=CHEAP, coin=500, grain=60, **how):
    g = Valley(1, word, **how)
    for n, kind in SEATS.items():
        g.move("coin", "*before", n, coin + HAVE[kind] - g.stock(n, "coin"), "test")
        g.move("grain", "*before", n, grain, "test")
    return g


def x(who, gives, to, when="now", if_="", asks=""):
    return {"who": who, "gives": gives, "to": to, "when": when, "if": if_, "asks": asks}


def deal(g, by, rows, *signers, **how):
    o = g.offer(by, rows, **how)
    for s in signers:
        o = g.sign(s, o.n if hasattr(o, "yes") and hasattr(o, "heard") else o.offer) or o
    assert o.__class__.__name__ == "Deal", "somebody has not signed"
    return o


def coin(g, who):
    return round(g.stock(who, "coin"), 6)


def nights(g, n=1):
    for _ in range(n):
        g.night()
        g.audit()


def good_job(g, ground, least=0):
    return max((j for j in g.jobs(ground) if not j.hard), key=lambda j: j.units).name


def test_what_the_valley_says_back_can_be_written_in_the_same_words():
    g = world()
    s, stuffs, grounds = g.raw[0], g.stuffs, g.grounds
    for gives in ("5 coin", "2*has('Fern', 'coin') coin", f"3 {s}", "a day's work", "a day's work on upper 3", "thing 4", "thing 4 until day 30", "the upper field", "the upper field until day 9", "what Fern gets from deal 5", "0.3 of what Fern gets from deal 5", "the say over Pot", "page old song"):
        for when in ("now", "day 5", "every day from 5 to 9", "every 3 days from 5 to 20", "every day from 5", "every 3 days from 5", "once from 5 to 9"):
            if when.startswith("every") and "coin" not in gives and s not in gives and "work" not in gives and not ("gets" in gives and when.startswith("every day")):
                with pytest.raises(Refused, match="only once"):
                    L.line(x("Cleo", gives, "Dean", when), 1, stuffs, grounds)
                continue
            a = L.line(x("Cleo", gives, "Dean", when), 1, stuffs, grounds)
            b = L.line(x("Cleo", L.what(a), "Dean", L.days(a)), 1, stuffs, grounds)
            assert a == b, (gives, when, L.says(a))
    assert L.gives("a day's work, and then whoever gets it says each day what it is", stuffs, grounds) == {"kind": "work", "job": ""}


def test_what_one_gets_can_be_written_as_each_day_to_the_end():
    g = world()
    d = deal(g, "Dean", [x("Dean", "3 coin", "Iris", "every day from 1 to 9")], "Iris")
    for when, first in (("every day from 1 to 9", 0), ("every day from 1 to 50", 0), ("every day from 1", 0), ("every day from 4 to 9", 4)):
        a = g.draft("Iris", [x("Iris", f"what Iris gets from deal {d.n}", "Hale", when)])[0]
        assert (a.first, a.last) == (first, first), when
    with pytest.raises(Refused, match="for good"):
        g.draft("Iris", [x("Iris", f"what Iris gets from deal {d.n}", "Hale", "every day from 1 to 5")])


# --- what we have names for


def test_a_job_is_paid_when_it_is_done_and_not_when_it_is_not():
    g = world()
    job = good_job(g, "upper field")
    before = g.stock("Cleo", "grain")
    deal(g, "Cleo", [x("Reed", f"a day's work on {job}", "Cleo", "today"), x("Cleo", "6 coin", "Reed", "today", "kept(1)")], "Reed")
    nights(g)
    assert (coin(g, "Reed"), coin(g, "Cleo")) == (526, 534) and g.stock("Cleo", "grain") > before
    deal(g, "Cleo", [x("Reed", "a day's work on upper 1", "Cleo", "today"), x("Cleo", "6 coin", "Reed", "today", "kept(1)")], "Reed")
    g.seats["Reed"].away = True
    nights(g)
    assert coin(g, "Reed") == 526


def test_somebody_kept_on_does_what_is_said_and_is_paid_when_nothing_is():
    g = world()
    d = deal(g, "Cleo", [x("Reed", "a day's work", "Cleo", "every day from 1"), x("Cleo", "4 coin", "Reed", "every day from 1", "kept(1)")], "Reed", ends=["Reed", "Cleo"])
    g.direct("Cleo", "Reed", good_job(g, "upper field"))
    nights(g, 2)
    assert coin(g, "Reed") == 528 and [e["who"] for e in g.log if e["kind"] == "work"] == ["Reed"]
    g.end("Reed", d.n)
    nights(g, 3)
    assert coin(g, "Reed") == 532, "the day on which it is ended still counts"
    with pytest.raises(Refused):
        g.direct("Cleo", "Reed", "upper 1")


def test_a_loan_that_cannot_be_paid_is_owed_and_paid_as_soon_as_it_can_be():
    g = world(coin=0)
    deal(g, "Cora", [x("Cora", "50 coin", "Wren"), x("Wren", "56 coin", "Cora", "day 3")], "Wren")
    deal(g, "Wren", [x("Wren", "60 coin", "Penn")], "Penn")
    nights(g, 3)
    assert coin(g, "Cora") == 110 and g.owed[0]["left"] == 46
    deal(g, "Lark", [x("Lark", "50 coin", "Wren")], "Wren")
    nights(g)
    assert coin(g, "Cora") == 156 and coin(g, "Wren") == 4 and not g.owed


def test_a_share_follows_what_is_sold_and_can_be_sold_on():
    g = world()
    d = deal(g, "Cora", [x("Cora", "40 coin", "Cleo"), x("Cleo", "0.1*sold('Cleo') coin", "Cora", "every 2 days from 2")], "Cleo", ends=[])
    deal(g, "Cleo", [x("Cleo", "10 grain", "Penn"), x("Penn", "50 coin", "Cleo")], "Penn")
    nights(g, 2)
    assert coin(g, "Cora") == 650 - 40 + 5 and g.last["grain"] == 5, "a loan or a stake is not a sale"
    deal(g, "Cora", [x("Cora", f"0.4 of what Cora gets from deal {d.n}", "Lark"), x("Lark", "20 coin", "Cora")], "Lark")
    deal(g, "Cleo", [x("Cleo", "10 grain", "Penn"), x("Penn", "100 coin", "Cleo")], "Penn")
    had = coin(g, "Lark"), coin(g, "Cora")
    nights(g, 2)
    assert (coin(g, "Lark") - had[0], coin(g, "Cora") - had[1]) == (4, 6) and g.last[f"deal {d.n}"] == 50


def test_insurance_an_option_and_a_pledge():
    g = world()
    bad = next(t for t in range(3, 60) if g.fails("upper field", t))
    deal(g, "Cleo", [x("Cleo", "1 coin", "Nye", f"every day from 1 to {bad}"), x("Nye", "30 coin", "Cleo", f"every day from 1 to {bad}", "brought('upper field') < 5")], "Nye")
    nights(g)
    assert coin(g, "Cleo") == 540 - 1 + 30, "nobody worked there, and that is what the line speaks of"
    t = g.raw[0]
    g.move(t, "*before", "Moss", 20, "test")
    deal(g, "Moss", [x("Cora", "3 coin", "Moss"), x("Moss", f"10 {t}", "Cora", "once from 2 to 9", asks="Cora"), x("Cora", "40 coin", "Moss", "every day from 2 to 9", "done(1) > 0 and done(3) < 1")], "Cora")
    nights(g, 2)
    assert g.stock("Cora", t) == 0
    g.ask("Cora", 2, 2)
    nights(g, 3)
    assert g.stock("Cora", t) == pytest.approx(9.8) and coin(g, "Moss") == 530 + 43, "asked for once, brought once, paid once"
    e = g.make("Wren", "edge", g.raw[1], 2) if g.move(g.raw[1], "*before", "Wren", 5, "test") is None else None
    deal(g, "Lark", [x("Lark", "600 coin", "Wren"), x("Wren", "700 coin", "Lark", f"day {g.day + 1}"), x("Wren", f"thing {e.n}", "Lark", f"day {g.day + 1}", "not kept(2)")], "Wren")
    deal(g, "Wren", [x("Wren", "900 coin", "Penn")], "Penn")
    nights(g, 2)
    assert g.things[e.n].owner == "Lark"


def test_eight_can_pay_into_a_purse_that_pays_for_a_try_and_shares_what_comes():
    g = world()
    g.open_purse("Cora", "the kiln", say=["Cora", "Lark", "Nye"], need=2)
    eight = list(SEATS)[4:]
    d = deal(g, "Cora", [*(x(n, "10 coin", "the kiln") for n in eight), *()], *(n for n in eight if n != "Cora"))
    assert coin(g, "the kiln") == 80
    s = deal(g, "Cora", [x("the kiln", "0.125*sold('the kiln') coin", n, "every 5 days from 5") for n in eight], *(n for n in eight if n != "Cora"), ends=[])
    assert d.n != s.n
    o = g.offer("Nye", [x("the kiln", "70 coin", "Wren"), x("Wren", "a day's work", "the kiln", "every day from 1 to 5")])
    g.sign("Wren", o.n)
    assert o.n in g.offers, "one of three does not speak for the purse"
    assert g.sign("Lark", o.n).parties == ("the kiln", "Wren") and coin(g, "the kiln") == 10


def test_somebody_named_can_be_the_judge_and_so_can_most_of_three():
    g = world()
    deal(g, "Penn", [x("Penn", "20 coin", "Wren", "day 2", "says('Fern')"), x("Penn", "9 coin", "Wren", "day 2", "most('Fern','Reed','Hale')")], "Wren")
    g.says_yes("Fern", 1, 1)
    g.says_yes("Reed", 1, 2)
    with pytest.raises(Refused):
        g.says_yes("Iris", 1, 1)
    nights(g, 2)
    assert coin(g, "Wren") == 540


def test_a_claim_on_a_claim_on_a_claim_pays_down_to_the_ground():
    g = world()
    a = deal(g, "Cora", [x("Cora", "40 coin", "Cleo"), x("Cleo", "0.5*sold('Cleo') coin", "Cora", "every day from 1")], "Cleo", ends=[])
    b = deal(g, "Lark", [x("Lark", "20 coin", "Cora"), x("Cora", f"0.5*got({a.n}) coin", "Lark", "every day from 1")], "Cora", ends=[])
    c = deal(g, "Nye", [x("Nye", "10 coin", "Lark"), x("Lark", f"0.5*got({b.n}) coin", "Nye", "every day from 1")], "Lark", ends=[])
    nights(g)
    g.move("grain", "*before", "Cleo", 100, "test")
    had = coin(g, "Nye")
    deal(g, "Cleo", [x("Cleo", "10 grain", "Penn"), x("Penn", "80 coin", "Cleo")], "Penn")
    nights(g, 3)
    assert coin(g, "Nye") - had == 10 and c.n == 3


def test_a_ground_can_be_let_and_a_firm_can_be_left_to_nobody():
    g = world()
    deal(g, "Cleo", [x("Cleo", "the upper field until day 2", "Dean"), x("Dean", "9 coin", "Cleo")], "Dean")
    g.plan("Dean", good_job(g, "upper field"))
    nights(g)
    assert [e["whose"] for e in g.log if e["kind"] == "work"] == ["Dean"]
    nights(g)
    assert g.grounds["upper field"].run == "Cleo"
    g.open_purse("Cleo", "Field and Sons")
    deal(g, "Cleo", [x("Cleo", "the upper field", "Field and Sons")])
    deal(g, "Reed", [x("Reed", "a day's work on upper 1", "Field and Sons", "every day from 3"), x("Field and Sons", "0.5*brought('upper field') grain", "Reed", "every day from 3")], "Cleo", ends=["Reed"])
    g.let_go("Cleo", "Field and Sons")
    had = g.stock("Field and Sons", "grain")
    nights(g, 4)
    assert g.stock("Field and Sons", "grain") > had and g.acts_for("Cleo") == ["Cleo"], "it has nobody inside, and goes on"


def test_a_purse_is_a_union_or_an_account_from_which_as_much_is_drawn_as_somebody_asks_for():
    g = world()
    d = deal(g, "Cora", [x("Cora", "60 coin", "Nye"), x("Nye", "min(asked(2), paid(1) - paid(2)) coin", "Cora", "every day from 1 to 90", asks="Cora"), x("Nye", "0.02*(paid(1) - paid(2)) coin", "Cora", "every 5 days from 5 to 90")], "Nye")
    g.ask("Cora", d.n, 2, 25)
    nights(g, 5)
    assert coin(g, "Cora") == 650 - 60 + 25 + 0.7
    g.ask("Cora", d.n, 2, 99)
    nights(g)
    assert coin(g, "Cora") == 650 + 0.7 and not g.owed
    a = deal(g, "Fern", [x("Fern", "a day's work", "Reed", "every day from 7 to 9"), x("Reed", "2 + 0.5*brought('Fern') coin", "Fern", "every day from 7 to 9")], "Reed")
    deal(g, "Reed", [x("Reed", f"what Reed gets from deal {a.n}", "Cleo"), x("Cleo", "9 coin", "Reed", "every day from 7 to 9")], "Cleo")
    g.direct("Cleo", "Fern", good_job(g, "upper field"))
    nights(g)
    (e,) = [e for e in g.log if e["kind"] == "work"]
    assert coin(g, "Fern") == pytest.approx(520 + 2 + 0.5 * e["units"], abs=0.03), "somebody can hire out whoever works for them, and pay by what they bring"


def test_what_somebody_makes_on_what_they_sell_and_whether_they_are_behind_can_be_spoken_of():
    g = world()
    deal(g, "Lark", [x("Cleo", "0.5*(sold('Cleo') - spent('Cleo')) coin", "Lark", "every 3 days from 3")], "Cleo", ends=["Lark"])
    deal(g, "Nye", [x("Lark", "1 coin", "Nye"), x("Nye", "40 coin", "Lark", "every day from 1 to 9", "behind('Wren', 'coin') > 0 and done(2) < 1")], "Lark")
    deal(g, "Cleo", [x("Cleo", "10 grain", "Penn"), x("Penn", "60 coin", "Cleo")], "Penn")
    deal(g, "Cleo", [x("Cleo", "20 coin", "Dean"), x("Dean", "5 grain", "Cleo")], "Dean")
    nights(g, 3)
    assert coin(g, "Lark") == 650 - 1 + 20
    deal(g, "Wren", [x("Wren", "900 coin", "Moss", "day 4"), x("Moss", "1 coin", "Wren")], "Moss")
    nights(g, 3)
    assert coin(g, "Lark") == 650 - 1 + 20 + 40


# --- what somebody could have been cheated with


def test_who_can_end_a_deal_is_said_and_nobody_else_can():
    g = world()
    rows = [x("Cora", "40 coin", "Wren"), x("Wren", "0.1*sold('Wren') coin", "Cora", "every 5 days from 5")]
    with pytest.raises(Refused, match="who can end it"):
        g.offer("Cora", rows)
    o = g.offer("Cora", rows, ends=["Cora"])
    assert g.said_back(o.lines, o.ends)[-1].startswith("Cora can end it") and g.said_back(o.lines)[-1] == "Nobody can end it."
    d = g.sign("Wren", o.n)
    with pytest.raises(Refused):
        g.end("Wren", d.n)


def test_what_is_given_at_signing_is_all_there_or_nothing_is_signed():
    g = world(coin=0)
    base = deal(g, "Cora", [x("Cora", "10 coin", "Dean"), x("Dean", "12 coin", "Cora", "day 5")], "Dean")
    for rows, other in (
        ([x("Fern", "9999 coin", "Cleo", "now", "1 == 1"), x("Cleo", "20 coin", "Fern")], ["Cleo"]),
        ([x("Fern", "100*has('Fern', 'coin') coin", "Cleo"), x("Cleo", "20 coin", "Fern")], ["Cleo"]),
        ([x("Cora", f"0.8 of what Cora gets from deal {base.n}", "Lark"), x("Cora", f"0.8 of what Cora gets from deal {base.n}", "Nye"), x("Lark", "5 coin", "Cora"), x("Nye", "5 coin", "Cora")], ["Lark", "Nye"]),
    ):
        o = g.offer(rows[0]["who"], rows)
        had = {w: dict(s) for w, s in g.stocks.items()}, len(g.books), g.next_deal
        for s in other[:-1]:
            g.sign(s, o.n)
        with pytest.raises(Refused, match="does not have"):
            g.sign(other[-1], o.n)
        if len(other) == 1:
            assert had == ({w: dict(s) for w, s in g.stocks.items()}, len(g.books), g.next_deal)
        assert len(g.deals) == 1 and base.gets["Cora"] == {"Cora": 1.0} and not g.owed
    deal(g, "Penn", [x("Penn", "30 coin", "Lark"), x("Lark", "2*has('Lark', 'grain') coin", "Penn", "now", "has('Lark', 'grain') < 1")], "Lark")


def test_a_pledge_is_no_sale_and_payments_wait_for_what_they_speak_of():
    g = world()
    g.move(g.raw[0], "*before", "Wren", 5, "test")
    e = g.make("Wren", "edge", g.raw[0], 2)
    deal(g, "Nye", [x("Nye", "100 coin", "Wren"), x("Wren", "110 coin", "Nye", "day 5"), x("Wren", f"thing {e.n}", "Nye", "day 5", "not kept(2)")], "Wren")
    assert not g.cum["sold", "Wren"]
    g = Valley(1, CHEAP)
    a = deal(g, "Cora", [x("Cora", "10 coin", "Cleo"), x("Cleo", "60 coin", "Cora", "day 2")], "Cleo")
    deal(g, "Cora", [x("Cora", f"0.5*got({a.n}) coin", "Lark", "day 2"), x("Lark", "1 coin", "Cora")], "Lark")
    deal(g, "Cora", [x("Cora", "0.1*has('Cora', 'coin') coin", "Hale", "day 2"), x("Hale", "1 coin", "Cora")], "Hale")
    deal(g, "Penn", [x("Penn", "50 coin", "Cleo", "day 2"), x("Cleo", "1 coin", "Penn")], "Cleo")
    nights(g)
    had, hale = coin(g, "Lark"), coin(g, "Hale")
    nights(g)
    assert coin(g, "Lark") - had == 30 and coin(g, "Hale") - hale == pytest.approx(coin(g, "Cora") / 9, abs=1e-5)


def test_a_purse_can_always_be_spoken_for_and_nothing_owed_is_never_broken():
    g = world()
    g.open_purse("Cora", "Fund", say=["Cora", "Lark"], need=2)
    deal(g, "Cora", [x("Cora", "say over Fund", "Lark"), x("Lark", "1 coin", "Cora")], "Lark")
    assert g.purses["Fund"].say == {"Lark"} and g.purses["Fund"].need == 1
    g.move("grain", "Fern", "*eaten", g.stock("Fern", "grain") + 1, "test")
    d = deal(g, "Fern", [x("Fern", "0*brought('upper field') grain", "Cleo", "day 1"), x("Cleo", "1 coin", "Fern")], "Cleo")
    nights(g)
    assert d.kept[1]


def test_work_that_comes_to_nothing_takes_nothing_and_is_not_paid():
    g = world()
    g.move(g.raw[0], "*before", "Wren", 5, "test")
    g.plan("Wren", f"make edge of 0.2 {g.raw[0]}")
    deal(g, "Cleo", [x("Fern", f"a day's work on blend 1 {g.raw[0]} 1 {g.raw[1]} at 99", "Cleo", "today"), x("Cleo", "10 coin", "Fern", "today", "kept(1)")], "Fern")
    nights(g)
    assert coin(g, "Fern") == 520 and not [b for b in g.books if b[5] == "effort"] and {"Wren", "Fern"} <= {b[3] for b in g.books if b[5] == "wild"}


def test_what_talk_takes_is_given_back_to_all_alike():
    g = world(DEAR)
    before = sum(g.stock(n, "grain") for n in g.seats)
    g.tell("Cleo", ["Dean", "Fern"], "good morning")
    g.offer("Cleo", [x("Cleo", "2 coin", "Dean", "day 9")])
    took = before - sum(g.stock(n, "grain") for n in g.seats)
    nights(g)
    back = [b for b in g.books if b[5] == "given back"]
    assert took > 1 and len(back) == 12 and all(b[4] == pytest.approx(took / 12) for b in back) and abs(g.stock("*talk", "grain")) < 1e-9


# --- the ground


def test_work_brings_the_same_in_every_version_and_an_edge_helps():
    a, b = Valley(3, DEAR), Valley(3, CHEAP)
    assert [a.jobs(n, 9) for n in a.grounds] == [b.jobs(n, 9) for n in b.grounds] and len(a.jobs("pit")) == 6 and len(a.jobs("upper field")) == 12 and not a.jobs("workshop")
    for g, edge in ((a, False), (b, True)):
        if edge:
            g.move(g.raw[0], "*before", "Cleo", 2, "test")
            g.make("Cleo", "edge", g.raw[0], 2)
        g.plan("Cleo", good_job(g, "upper field"))
        nights(g)
    (p,), (q,) = ([e["units"] for e in g.log if e["kind"] == "work"] for g in (a, b))
    assert q == pytest.approx(p * (1 + b.has(b.raw[0], "hard") / 100), abs=0.02)


def test_what_is_made_has_no_list():
    g = world()
    s, t = g.raw[:2]
    for w in (s, t):
        g.move(w, "*before", "Wren", 20, "test")
    g.plan("Wren", f"blend 2 {s} 1 {t} at 12 as moonclay; blend 1 {s} 1 {t} at 5; blend 1 {s} 1 {t} at 99")
    nights(g)
    assert g.stock("Wren", "moonclay") == 3 and len(g.stuffs) == len(g.raw) + 2 and next(e["why"] for e in g.log if e["kind"] == "could not").startswith("the hottest")
    g.plan("Wren", "make lantern of 2 moonclay")
    nights(g)
    (n,) = g.things
    had = g.comfort("Wren")
    g.live_with("Wren", n)
    assert g.things[n].shape == "lantern" and g.comfort("Wren") > had == 0
    g.plan("Wren", "blend 1 moonclay 1 " + s)
    nights(g)
    assert g.stuffs[list(g.stuffs)[-1]].depth == 2, "what is made can be blended again"


def test_an_engine_does_a_job_for_grain():
    g = world()
    g.move(g.raw[0], "*before", "Cleo", 20, "test")
    e = g.make("Cleo", "engine", g.raw[0], 4)
    g.plan("Cleo", f"add 5 {g.raw[0]} to engine {e.n}")
    nights(g)
    assert e.size == 9 and g.stock("Cleo", g.raw[0]) == 11
    g.plan("Cleo", good_job(g, "upper field"), engine=e.n)
    nights(g)
    assert [r["who"] for r in g.log if r["kind"] == "work"][-1:] == ["engine 1"] and g.things[1].size < 9


# --- talk


def test_only_the_price_of_a_word_differs_and_whoever_speaks_pays_for_all_who_listen():
    for word in (DEAR, CHEAP):
        g = world(word)
        had = g.stock("Cleo", "grain")
        g.tell("Cleo", ["Dean", "Fern"], "ten words are enough to ask who wants work today")
        assert had - g.stock("Cleo", "grain") == pytest.approx(word * 35 * 3) and g.seats["Fern"].mail[0][1] == "Cleo"
    g.board("Penn", "square")
    g.offer("Penn", [x("Penn", "2 grain", "you"), x("you", "9 coin", "Penn")], board="square", times=2)
    assert len(g.read("Fern", "square")) == 1 and g.read("Fern", "square") == []
    with pytest.raises(Refused):
        g.sign("Reed", 1)
    g.read("Reed", "square")
    assert g.sign("Fern", 1).parties == ("Penn", "Fern") and g.sign("Reed", 1).parties == ("Penn", "Reed") and not g.offers
    assert g.last["grain"] == 4.5


def test_in_the_flat_version_nothing_stands_on_a_promise():
    g = world(flat=True)
    d = deal(g, "Cora", [x("Cora", "40 coin", "Cleo"), x("Cleo", "44 coin", "Cora", "day 5")], "Cleo")
    for row in (x("Cora", f"what Cora gets from deal {d.n}", "Lark"), x("Cora", f"0.5*got({d.n}) coin", "Lark", "day 5"), x("Cora", f"1*price('deal {d.n}') coin", "Lark", "day 5")):
        with pytest.raises(Refused):
            g.offer("Cora", [row])


def test_no_refused_act_changes_anything_and_nothing_can_be_given_that_is_not_there():
    g = world()
    before = {w: dict(s) for w, s in g.stocks.items()}, len(g.books), len(g.log)
    for bad in (
        lambda: g.offer("Cleo", [x("Reed", "5 coin", "Dean")]),
        lambda: g.offer("Cleo", [x("Cleo", "5 moonlight", "Dean")]),
        lambda: g.offer("Cleo", [x("Cleo", "5 coin", "Nobody")]),
        lambda: g.offer("Cleo", [x("Cleo", "5 coin", "Dean", "day 0")]),
        lambda: g.offer("Cleo", [x("Cleo", "5 coin", "Dean", "day 5", "kept(4)")]),
        lambda: g.offer("Cleo", [x("Cleo", "what Cleo gets from deal 9", "Dean")]),
        lambda: g.sign("Cleo", 7),
        lambda: g.end("Cleo", 7),
        lambda: g.ask("Cleo", 7, 1),
        lambda: g.direct("Cleo", "Reed", "upper 1"),
        lambda: g.plan("Cleo", "upper 19"),
        lambda: g.plan("Cleo", "fly to the moon"),
        lambda: g.live_with("Cleo", 3),
        lambda: g.open_purse("Cleo", "Dean"),
        lambda: g.read("Cleo", "square"),
    ):
        with pytest.raises(Refused):
            bad()
    assert before == ({w: dict(s) for w, s in g.stocks.items()}, len(g.books), len(g.log))
    o = g.offer("Cleo", [x("Cleo", "5 coin", "Dean"), x("Dean", "5000 coin", "Cleo")])
    had = coin(g, "Dean")
    with pytest.raises(Refused):
        g.sign("Dean", o.n)
    assert coin(g, "Dean") == had and not g.deals


# --- anything at all


def has(g):
    return {(w, k): v for w, s in g.stocks.items() for k, v in s.items() if v}, len(g.books), len(g.deals), len(g.log), {n: (t.run, t.owner) for n, t in g.things.items()}, {n: (x.run, x.owner) for n, x in g.grounds.items()}


def anything(g, r):
    """One act at random, as wild as the grammar allows."""
    who, names = r.choice(list(g.seats)), [*g.seats, *g.purses]

    def pick(some, other="1"):
        return r.choice(some) if some else other

    stuffs = ["coin", "coin", "grain", "grain", *g.stuffs]
    deals = list(g.deals)

    def much():
        n = f"{r.uniform(0.1, 30):.1f}"
        return r.choice([n, n, n, f"0.2*sold('{pick(names)}')", f"0.3*brought('{pick(list(g.grounds))}')", f"0.4*got({pick(deals)})", f"max(0, price('grain')-3)*{n}", f"0.1*has('{pick(names)}', 'coin')", f"0.2*brought('{pick(list(g.seats))}')", f"min({n}, 0.5*(sold('{pick(names)}')-spent('{pick(names)}')))", f"paid(1)-asked(2)+behind('{pick(names)}', 'coin')"])

    def line(a, b):
        kind = r.random()
        got = [(n, p) for n, d in g.deals.items() for p, h in d.gets.items() if a in h]
        gives = (
            f"{much()} {pick(stuffs)}" if kind < 0.55 else r.choice(["a day's work", f"a day's work on {pick(['upper', 'lower', 'pit'])} {r.randint(1, 6)}"]) if kind < 0.75
            else f"{r.choice(['', '0.5 of ', '0.25 of '])}what {pick(got, (0, 'Cleo'))[1]} gets from deal {pick(got, (0, 'Cleo'))[0]}" if kind < 0.85
            else f"thing {pick(list(g.things))}{r.choice(['', f' until day {g.day + 2}'])}" if kind < 0.9 else f"{pick(list(g.grounds))}{r.choice(['', f' until day {g.day + 3}'])}" if kind < 0.95 else f"say over {pick(list(g.purses), 'x')}"
        )
        t = g.day + r.randint(0, 4)
        return x(a, gives, b, r.choice(["now", "now", f"day {t}", f"every day from {t} to {t + 5}", f"every 2 days from {t}", f"once from {t} to {t + 6}"]),
                 r.choice(["", "", "", "kept(1)", "not kept(1)", f"says('{pick(names)}')", "day > 9", f"has('{pick(names)}','grain') < 5", "done(1) < 2"]), r.choice(["", "", "", a, b]))

    k = r.random()
    if k < 0.45:
        us = r.sample([n for n in names if n not in (who,)], r.randint(1, 3))
        mine = pick(g.acts_for(who))
        rows = [line(*(p if r.random() < 0.5 else p[::-1])) for p in [(mine, o) for o in us for _ in range(r.randint(1, 2))] if p[0] != p[1]]
        g.offer(who, rows, times=r.randint(1, 2), days=r.randint(1, 3), text="as agreed", ends=r.sample(us, r.randint(0, 1)) if any(a["when"].startswith("every 2") for a in rows) else None)
    elif k < 0.72 and g.offers:
        n = pick(list(g.offers))
        g.sign(pick([s for s in g.offers[n].heard if not any(s in y for y in g.offers[n].yes.values())], who), n)
    elif k < 0.76 and deals:
        g.end(who, pick(deals))
    elif k < 0.8 and deals:
        (g.ask if r.random() < 0.5 else g.says_yes)(who, pick(deals), r.randint(1, 3))
    elif k < 0.83:
        g.open_purse(who, f"purse {r.choice('abcdefgh')}{r.choice('abcdefgh')}", say=r.sample(list(g.seats), r.randint(1, 3)), need=r.randint(1, 2))
    elif k < 0.85 and g.purses:
        g.let_go(who, pick(list(g.purses)))
    elif k < 0.9:
        have = [s for s in g.stuffs if g.stock(who, s) > 1]
        g.plan(who, r.choice([f"{pick(['upper', 'lower', 'pit'])} {r.randint(1, 6)}", f"add 1 {pick(have, chr(120))} to thing {pick(list(g.things))}", f"make {pick(['edge', 'engine', 'cart', 'core', 'vessel', 'bowl'])} of 1 {pick(have, 'x')}", f"blend 0.5 {pick(have, 'x')} 0.4 {pick(have, 'y')} at {r.randint(0, 25)}"]))
    elif k < 0.93:
        g.direct(who, pick(list(g.seats)), f"{pick(['upper', 'lower', 'pit'])} {r.randint(1, 6)}")
    elif k < 0.96 and g.things:
        n = pick(list(g.things))
        g.live_with(g.things[n].owner, n) if r.random() < 0.5 else g.plan(g.things[n].run, f"upper {r.randint(1, 6)}", engine=n)
    else:
        g.tell(who, [pick(list(g.seats))], "good morning")


@pytest.mark.parametrize("seed", range(8))
def test_whatever_anybody_does_nothing_comes_from_nowhere(seed):
    g, r, did, no = Valley(seed, (DEAR, CHEAP)[seed % 2]), random.Random(seed), 0, 0
    for n in g.seats:
        for s in g.raw[:6]:
            g.move(s, "*before", n, 5, "test")
    for _ in range(25):
        for _ in range(60):
            before = has(g)
            try:
                anything(g, r)
                did += 1
            except Refused:
                no += 1
                assert before == has(g), "a refused act changed something"
            g.audit()
        nights(g)
    real = [d for d in g.deals.values()]
    assert did > 250 and len(real) > 40, (did, no, len(real))
    assert all(v >= FLOOR - 1e-6 for n in g.seats for w, v in g.stocks[n].items())
    kinds = {L.shape(d.lines) for d in real}
    assert len(kinds) > 25


def test_the_same_history_twice_is_the_same():
    def play():
        g, r = Valley(5, CHEAP), random.Random(5)
        for _ in range(8):
            for _ in range(40):
                try:
                    anything(g, r)
                except Refused:
                    pass
            g.night()
        return g.books

    assert play() == play()


def test_whoever_is_hungry_can_still_work():
    g = world(grain=0)
    day = next(d for d in range(1, 40) if g.effort("Cleo", "upper field", d) == 3.0)
    while g.day < day:
        nights(g)
    g.move("grain", "Cleo", "*eaten", g.stock("Cleo", "grain") - FLOOR - 1, "test")  # a third of what the work takes is left
    j = g.job(good_job(g, "upper field"))
    g.plan("Cleo", j.name)
    nights(g)
    took = [b[4] for b in g.books if b[0] == day and b[5] == "effort"]
    assert took == [pytest.approx(1.0)] and any(e["kind"] == "work" and e["day"] == day and e["who"] == "Cleo" for e in g.log)


def test_what_somebody_says_last_about_the_day_holds():
    def day(*says):
        g = world()
        d = deal(g, "Cleo", [x("Fern", "a day's work", "Cleo", "today")], "Fern")
        g.direct("Cleo", "Fern", good_job(g, "upper field"))
        for s in says:
            g.set("Fern", away=True) if s == "home" else g.plan("Fern", s)
        nights(g)
        return g, d.kept[1], {e["kind"] for e in g.log if e.get("who") == "Fern"}

    assert day("home", "upper 2")[1] and day("home", "upper 2")[2] >= {"work"}
    for says in (("home",), ("upper 2", "home"), ("home", "nothing")):
        g, kept, seen = day(*says)
        assert not kept and "home" in seen and not seen & {"work", "could not"} and not [b for b in g.books if b[5] == "effort"]
