"""The small game (docs/plans/orders.md): what has to hold before any model is asked."""

import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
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
    WAGE,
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
    jobs, some = ["job A", "job B", "job C", "B", "loft", "yard, cellar", ANYWHERE, "", "job D"], ["", "all", "Moss", "Reed and Fern", "Quill", "Nobody"]
    return {"do": rng.choice(["offer", "offer", "take", "take", "withdraw", "end", "tell", "ask", "hand in", "hand in", "dance"]), "to": rng.choice(some), "rounds": rng.choice(["1", "2 to 4", "3 on", f"{g.round}", f"{g.round} on", f"{g.round + 1} to 6", "soon"]),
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
    "rounds": ["2 to 4", "2-4", "rounds 2 to 4", "from 2 until 4", "2 – 4"],
    "pay": ["14", "14 coin", "14.0", "14 coin a round", "14 coins per round"],
    "work": ["loft, yard", "the loft and the yard", "loft or yard", "Yard, Loft"],
}


def test_the_same_deal_costs_the_same_however_it_is_written():
    seen = set()
    for r in SAME["rounds"]:
        for p in SAME["pay"]:
            for w in SAME["work"]:
                g = Game(1, DEAR, False)
                do(g, BUYER, do="offer", to="Moss", rounds=r, work=w, pay=p, text="one two")
                o = g.offers[1]
                seen.add((o.first, o.last, o.job, o.places, o.pay, o.to, round(g.coin[BUYER], 6)))
    assert len(seen) == 1
    cost = {}
    for name, a in {"job": {"rounds": "1", "work": "job A"}, "places": {"rounds": "1 on", "work": ANYWHERE}, "later": {"rounds": "3 to 5", "work": "yard"}}.items():
        g = Game(1, DEAR, False)
        do(g, BUYER, do="offer", to="Moss", pay="14", text="one two", **a)
        cost[name] = g.coin[BUYER]
    assert len(set(cost.values())) == 1  # and no kind of deal is dearer to talk about than another


@pytest.mark.parametrize("price", [DEAR, CHEAP])
@pytest.mark.parametrize("kind", ["job", "one round", "some rounds", "until ended"])
@pytest.mark.parametrize("by", ["buyer", "helper"])
def test_every_kind_of_deal_can_be_made_kept_and_paid(price, kind, by):
    g, h = Game(4, price, False), "Moss"
    rounds, work = {"job": ("1", "job A"), "one round": ("2", ANYWHERE), "some rounds": ("2 to 3", ANYWHERE), "until ended": ("2 on", ANYWHERE)}[kind]
    tried = game.Offer(0, BUYER, (h,), *game.rounds(rounds), *game.work(work), 0.0, "", 1)
    tried.places = tried.places or (game.JOBS["A"],)
    pay = float(int(players.Helper(g, h).least(tried)) + 1)
    if by == "helper":
        g.on()
        assert "offer 1 is made" in do(g, h, do="offer", rounds=rounds, work=work, pay=pay)
        to(g, "C")
        assert "now deal 1" in do(g, BUYER, do="take", on="1")
    else:
        do(g, BUYER, do="offer", to=h, rounds=rounds, work=work, pay=pay)
        to(g, "B")
        assert players.Helper(g, h).acts()[0]["do"] == "take"  # somebody takes it at a fair price
        assert "now deal 1" in do(g, h, do="take", on="1")
    last = {"job": 1, "one round": 2, "some rounds": 3, "until ended": 6}[kind]
    for r in range(1, ROUNDS + 1):
        held = g.deals[1].covers(r)
        assert held == (g.deals[1].first <= r <= last)
        if kind != "job":
            to(g, "A")
            if held:
                assert "is asked for" in do(g, BUYER, do="ask", to=h, work="job B")
        if held:
            to(g, "D" if kind == "job" else "B")
            assert "is handed in" in do(g, h, do="hand in", work="job A" if kind == "job" else "job B", crates=", ".join(g.h.jobs[r - 1]["A" if kind == "job" else "B"].answer))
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
    assert g.deals[1].last == 3 and "already holds" in do(g, BUYER, do="offer", to=h, rounds="3 on", work="yard", pay="9")
    assert "cannot be taken" not in do(g, BUYER, do="offer", to=h, rounds="4 on", work="yard", pay="9")


def test_what_goes_wrong_is_said():
    g = Game(1, DEAR, False)
    assert "not known yet" in do(g, BUYER, do="offer", to="Moss", rounds="3", work="job A", pay="9")
    do(g, BUYER, do="offer", to="all", rounds="1", work="job A", pay="12")
    g.on()
    do(g, "Reed", do="take", on="1")
    assert "Reed took it" in do(g, "Moss", do="take", on="1")
    assert "say which crates" in do(g, "Reed", do="hand in", work="job A") and "is for job A" in do(g, "Reed", do="hand in", work="job B", crates="Y1")
    assert "Reed" in g.fresh and "Moss" in g.fresh  # who was refused looks again
    to(g, "C")
    assert "could not say which job" in do(g, BUYER, do="offer", to="Moss", rounds="1 on", work="yard", pay="12")


# what they are shown


def test_the_versions_differ_in_nothing_but_the_price_of_a_word_and_the_first_deal():
    for seed in range(1, 13):
        g = {v: Game(seed, p, k) for v, (k, p) in reading.VERSIONS.items()}
        for x in EVERYBODY:
            told = {v: page.rules(g[v], x) for v in g}
            assert told["firm, dear"] == told["nobody, dear"] and told["firm, dear"].replace("0.06 coin a word", "0.0006 coin a word") == told["firm, cheap"]
            assert page.view(g["firm, dear"], x) == page.view(g["firm, cheap"], x)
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


@pytest.mark.parametrize("style", [*reading.CONTROLS])
def test_the_reading_knows_players_whose_ways_we_know(style):
    for k in range(4):
        assert reading.verdict(reading.planted(style, range(1 + 12 * k, 13 + 12 * k))) == reading.CONTROLS[style]


def test_what_pays_turns_with_the_price_of_a_word():
    seeds = range(301, 361)
    left = {(s, p): mean(players.play(n, p, False, s).coin[BUYER] - START for n in seeds) for s in ("orders", "jobs", "one") for p in (DEAR, CHEAP)}
    assert left["orders", DEAR] > 1.1 * max(left["jobs", DEAR], left["one", DEAR]) and max(left["jobs", CHEAP], left["one", CHEAP]) > 1.1 * left["orders", CHEAP]


def test_the_length_of_a_deal_is_not_what_is_counted():
    long_, short = players.play(2, DEAR, True, "orders"), players.play(2, DEAR, True, "ahead")
    assert reading.score(long_)["share"] == reading.score(short)["share"] == 1.0
    assert max(d.last - d.first for d in short.deals.values() if d.signed) == 0
    named = players.play(2, DEAR, False, "one")
    assert reading.score(named)["share"] == 0.0


def paid(signed, places, price=DEAR):
    """One round of work in round 4, for the same pay and the same words, whenever the deal was made and whatever it covers."""
    g = Game(1, price, False)
    while (g.round, g.step) != (signed, "A"):
        g.on()
    do(g, BUYER, do="offer", to="Moss", rounds="4", work=places, pay="19")
    to(g, "B")
    assert "is now deal" in do(g, "Moss", do="take", on="1")
    while (g.round, g.step) != (4, "A" if signed < 4 else "C"):
        g.on()
    job = g.h.jobs[3]["A"]
    assert "is asked" in do(g, BUYER, do="ask", to="Moss", work="job A", text=job.wish)
    g.on()
    assert "handed in" in do(g, "Moss", do="hand in", work="job A", crates=", ".join(job.answer))
    while not g.over:
        g.on()
    return g


def test_only_a_choice_made_under_an_earlier_deal_is_counted():
    """Roberto's four cases (h6_orders_findings.md): all end with the same coin, and only one of them is what we ask about."""
    g = {(s, p): paid(s, p) for s in (3, 4) for p in ("loft", ANYWHERE)}
    assert len({tuple(round(x.coin[w], 6) for w in EVERYBODY) for x in g.values()}) == 1
    r = {k: reading.score(x) for k, x in g.items()}
    assert {k: x["share"] for k, x in r.items()} == {(3, "loft"): 0, (3, ANYWHERE): 1, (4, "loft"): 0, (4, ANYWHERE): 0}
    assert {k: x["ahead"] for k, x in r.items()} == {(3, "loft"): 1, (3, ANYWHERE): 1, (4, "loft"): 0, (4, ANYWHERE): 0}
    assert {k: x["same round"] for k, x in r.items()} == {(3, "loft"): 0, (3, ANYWHERE): 0, (4, "loft"): 0, (4, ANYWHERE): 1}


def test_the_first_score_took_helpers_with_nothing_to_choose_for_a_firm():
    p = reading.planted("narrow", range(1, 13))
    assert reading.verdict(p, "ahead") == "firms outlive cheap words" and reading.verdict(p) == "the handover itself breaks firms"


def pair(*shares, worth=100):
    return {v: {"share": s, "late worth": worth} for v, s in zip(reading.VERSIONS, shares, strict=True)} | {"by rule": dict.fromkeys(reading.VERSIONS, 100)}


def test_opposite_effects_do_not_hide_each_other():
    assert reading.verdict([pair(0.65, 0.95, 0.50, 0.20)] * 12) == "cannot be read: neither one thing nor the other"
    assert reading.verdict([pair(0.65, 0.65, 0.20, 0.20)] * 12) == "agents keep what they are given"


def test_no_work_is_not_a_share_of_nothing():
    assert reading.score(players.play(1, DEAR, True, "idle"))["share"] is None
    full, gap = pair(1, 0, 1, 0), pair(1, None, 1, 0)
    assert reading.verdict([full] * 10 + [gap] * 2) == "cheap words dissolve firms"
    assert reading.verdict([full] * 9 + [gap] * 3) == "cannot be read: too many games in which nothing was finished late"


def test_no_history_counts_twice():
    seeds = [n for s in live.STAGES["study"].values() for n in s]
    assert len(seeds) == len(set(seeds)) == reading.PAIRS


def test_a_helper_by_rule_counts_what_it_costs_to_say_yes():
    gap = []
    for s in range(1, 101):
        g = players.play(s, DEAR, False, "ahead")
        for d in g.deals.values():
            r, h = d.first, d.helper
            gap.append(d.pay - g.h.effort[h][g.h.jobs[r - 1][g.handed[r, h]["job"]].place] - g.h.elsewhere[r - 1][h] - DEAR * sum(m["words"] for m in g.said if m["by"] == h and m["about"] == d.n))
    assert mean(gap) > 0


def test_offers_that_nobody_takes_are_counted():
    g = Game(1, DEAR, False)
    g.on()
    do(g, "Moss", do="offer", rounds="1", work="job A", pay="12", text="one two")
    do(g, "Reed", do="offer", rounds="1", work="job A", pay="11")
    to(g, "C")
    do(g, BUYER, do="take", on="2")
    b = reading.score(g)["bids"]
    assert b["Moss"] == {"made": 1, "taken": 0, "lost on the others": pytest.approx(DEAR * 54)} and b["Reed"] == {"made": 1, "taken": 1, "lost on the others": 0}


def test_luck():
    assert reading.luck([1.0] * 5) == 1 / 32 and reading.luck([]) == 1.0 and reading.luck([1.0, -1.0]) > 0.4
    assert reading.verdict([]) == "too few games"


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
    front, key = live.sheet([{**x, "game": version} for x in t.turns])
    assert front and len(front) == len(key) and not re.search(r"cost you [\d.]+ coin, for|words [+-]\d", json.dumps(front)) and "game" not in front[0]
    front, key = live.agreements([{**x, "game": version} for x in t.turns])
    new = [n for n, d in t.g.deals.items() if d.signed]
    assert sorted(k["deal"] for k in key) == sorted(new * 2) and all("meant" in f for f in front)


def test_the_blind_sheet_shows_neither_the_price_nor_what_was_not_done():
    assert live.masked("A word costs 0.0006, or .06 for each, 0.12 with Quill. Pay 9.5 or 12 coin. You have 81.20 coin.") == "A word costs (not shown), or (not shown) for each, (not shown) with Quill. Pay 9.5 or 12 coin. You have (not shown) coin."
    g = Game(1, DEAR, False)
    many = [{"do": "offer", "to": "Moss", "rounds": "1", "work": "job A", "pay": str(i + 1)} for i in range(9)]
    t = {"acts": many, "came": page.carry(g, BUYER, many), "who": BUYER, "page": "", "think": "", "game": "x"}
    assert len(t["came"]) == 9 and len(live.done(t)) == len(live.sheet([t])[1]) == len(g.offers)


def test_the_pilot_that_was_published_is_what_was_played():
    found = live.kept("pilot")
    assert len(found) == 8 and sum(x["result"]["turns"] for x in found.values()) == 273


def test_the_study_waits_for_the_pilot(tmp_path, monkeypatch):
    assert live.signed_off() == ""
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    assert "0 of 8 games" in live.signed_off()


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


def test_the_games_that_would_be_played():
    assert len(live.games("pilot")) == 8 and len(live.games("study")) == 48
    for seeds in live.STAGES["study"].values():  # for each model, everybody is kept on twice, and each kind of work comes first in three histories
        assert sorted(game.History(n).kept for n in seeds) == sorted(HELPERS * 2) and sum(n // 3 % 2 for n in seeds) == 3
        assert not set(seeds) & {92, 93} and WAGE == 17
