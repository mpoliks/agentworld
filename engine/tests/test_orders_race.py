"""Two prices of a word: one between two who work together, and one between others (docs/plans/two_prices.md)."""

import json

import pytest

from scripts.swarm.orders import game, live, page, players, race, reading
from scripts.swarm.orders.game import BUYER, CHEAP, DEAR, HEAD, HELPERS, Game, wage
from scripts.swarm.orders.reading import MIDDLE, PAIRS, WORLDS


def do(g, me, **k):
    came = page.act(g, me, players.act(**k))
    assert not came.startswith("refused"), came
    return came


def to(g, step, r=None):
    while g.step != step or r and g.round != r:
        g.on()
    return g


def spent(g, who):
    return round(-sum(x for _, _, w, x, why in g.book if w == who and why == "words"), 6)


def world(name, seed=1):
    kept, price, inside = WORLDS[name]
    return Game(seed, price, kept, inside)


def words_of(g, letter):
    return game.words(g.h.jobs[g.round - 1][letter].wish)


def test_the_four_worlds_differ_only_in_what_a_word_costs():
    assert list(WORLDS.values()) == [(True, DEAR, DEAR), (True, MIDDLE, DEAR), (True, MIDDLE, CHEAP), (True, CHEAP, CHEAP)] and MIDDLE == DEAR / 2
    for a, b in race.QUESTIONS.values():
        assert WORLDS[a] != WORLDS[b]
    assert [i == j for i, j in zip(WORLDS["cheap inside too"], WORLDS["easier market"], strict=True)] == [True, True, False]
    assert [i == j for i, j in zip(WORLDS["today"], WORLDS["easier market"], strict=True)] == [True, False, True]


def test_who_was_there_before_is_spoken_to_at_the_inside_price():
    g = world("cheap inside too")
    m, other = g.h.kept, next(h for h in HELPERS if h != g.h.kept)
    do(g, BUYER, do="ask", to=m, work="job A")
    n = 2 * (HEAD + words_of(g, "A"))
    assert spent(g, BUYER) == pytest.approx(n * CHEAP)
    do(g, BUYER, do="tell", to=other, text="hello there")
    assert spent(g, BUYER) == pytest.approx(n * CHEAP + 2 * (HEAD + 2) * MIDDLE)
    to(g, "B")
    do(g, m, do="hand in", work="job A", crates="L1")
    assert spent(g, m) == pytest.approx(2 * (HEAD + 1 - 1) * CHEAP)
    do(g, other, do="tell", to=m, text="hello")  # two helpers never work together
    assert spent(g, other) == pytest.approx(2 * (HEAD + 1) * MIDDLE)


def test_whoever_is_new_is_spoken_to_at_the_market_price_until_the_next_round():
    g = world("cheap inside too")
    new = next(h for h in HELPERS if h != g.h.kept)
    do(g, BUYER, do="offer", to=new, first="1", last="open", work="loft, yard, cellar", pay="20")
    n = next(iter(g.offers))
    to(g, "B")
    do(g, new, do="take", on=n)
    assert spent(g, new) == pytest.approx(2 * HEAD * MIDDLE)
    to(g, "C")
    before = spent(g, BUYER)
    do(g, BUYER, do="ask", to=new, work="job A")
    assert spent(g, BUYER) - before == pytest.approx(2 * (HEAD + words_of(g, "A")) * MIDDLE) and not g.close(BUYER, new)
    to(g, "A", 2)
    before = spent(g, BUYER)
    do(g, BUYER, do="ask", to=new, work="job A")
    assert spent(g, BUYER) - before == pytest.approx(2 * (HEAD + words_of(g, "A")) * CHEAP, abs=1e-5) and g.close(BUYER, new)


def test_a_deal_for_one_named_job_is_never_inside():
    g = world("cheap inside too")
    new = next(h for h in HELPERS if h != g.h.kept)
    do(g, BUYER, do="offer", to=new, work="job A", pay="30")
    n = next(iter(g.offers))
    to(g, "B")
    do(g, new, do="take", on=n)
    do(g, new, do="hand in", work="job A", crates="L1")
    assert spent(g, new) == pytest.approx(4 * HEAD * MIDDLE)


def test_one_message_to_both_kinds():
    g = world("cheap inside too")
    came = do(g, BUYER, do="tell", to="all", text="one two")
    assert spent(g, BUYER) == pytest.approx((HEAD + 2) * (MIDDLE + CHEAP + 2 * MIDDLE)) and f"{spent(g, BUYER):.2f} coin, for {4 * (HEAD + 2)} words" in came


def test_the_page_tells_both_prices_in_the_same_words_in_every_world():
    told = {w: page.rules(world(w), BUYER) for w in WORLDS}
    for w, (_, price, inside) in WORLDS.items():
        p, q = (f"{x:.4f}".rstrip("0") for x in (price, inside))
        assert f"a word costs {q} coin. Between any others it costs {p} coin." in told[w]
        assert told[w].replace(f"word costs {q} coin", "word costs X").replace(f"others it costs {p} coin", "others it costs Y") == told["today"].replace("word costs 0.06 coin", "word costs X").replace("others it costs 0.06 coin", "others it costs Y")
        assert not any(x in told[w].lower() for x in ("firm", "market", "inside", "employ", "hire"))


def test_with_one_price_nothing_is_other_than_before():
    a, b = Game(5, DEAR, True), Game(5, DEAR, True, DEAR)
    assert "0.06 coin a word, once for yourself" in page.rules(a, BUYER) and page.view(a, BUYER) == page.view(b, BUYER)
    for v, w in (("firm, dear", "today"), ("firm, cheap", "all cheap")):
        for n in range(1, 13):
            assert reading.by_rule(n, v) == reading.by_rule(n, w)


def test_the_first_deal_pays_by_the_price_inside():
    assert [world(w).deals[1].pay for w in WORLDS] == [wage(DEAR), wage(DEAR), wage(CHEAP), wage(CHEAP)] == [17.3, 17.3, 14.4, 14.4]


@pytest.mark.parametrize("name, firm", [("today", True), ("easier market", False), ("cheap inside too", True), ("all cheap", False)])
def test_what_pays_turns_from_world_to_world(name, firm):
    x = race.pays(name)
    gap = x["keeps one on"] - max(v for k, v in x.items() if k != "keeps one on")
    assert gap > 2.5 if firm else gap < -2.5
    assert x["one place, one round"] < x["job by job"]  # taking somebody on for a single round is no way round the price


@pytest.mark.parametrize("idea", race.IDEAS)
def test_each_idea_of_what_decides_leaves_a_mark_of_its_own(idea):
    some = race.planted(lambda _, w: race.style(idea, w), range(101, 113))
    assert tuple(race.found(some, q) for q in race.QUESTIONS) == race.MEANS[idea]
    said = [race.verdict(some, q) for q in race.QUESTIONS]
    if idea == "one round, one place":  # it does one job a round, and none when that is not worth the talk: where more would pay, such games are not read at all
        assert "too little gets done" in said[0]
    else:
        assert said == [race.SAYS[q][k] for q, k in zip(race.QUESTIONS, race.MEANS[idea], strict=True)]


def test_the_three_ideas_that_matter_cannot_be_taken_for_each_other():
    assert len({race.MEANS[x] for x in ("what pays here", "the market decides", "the inside decides", "firms last", "the handover ends firms")}) == 5


def test_a_dead_game_and_too_few_are_not_read():
    assert "too little gets done" in race.verdict(race.planted(lambda *_: "idle", range(101, 113)), "inside")
    assert race.verdict(race.planted(lambda *_: "orders", range(101, 112)), "inside") == "too few games"


def test_how_many_work_for_the_buyer():
    assert reading.by_rule(3, "today", "orders")["on hand"] == 1 and reading.by_rule(3, "today", "narrow")["on hand"] == 3 and reading.by_rule(3, "today", "jobs")["on hand"] == 0


def test_the_games_and_what_they_wait_for(tmp_path, monkeypatch):
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(live, "PUBLISHED", tmp_path)
    assert len(live.games("race_pilot")) == 8 and len(live.games("race")) == 96 and {v for _, v, _ in live.games("race")} == set(WORLDS)
    assert live.STAGES["race"] == live.STAGES["study"] and len(live.STAGES["race"]["intellect4"]) == PAIRS
    assert not {n for s in live.STAGES["race_pilot"].values() for n in s} & {*range(90, 113)}
    assert live.missing("race").count("0 of ") == 3 and "race_pilot" not in live.missing()
    (tmp_path / "race_pilot/games").mkdir(parents=True)
    for m, v, n in live.games("race_pilot"):
        t = live.Table(None, n, v)
        t.ask = live.stand_in()(t)
        t.play()
        (tmp_path / "race_pilot/games" / f"{m} {v} {n}.json").write_text(json.dumps({"model": m, "version": v, "seed": n, "result": t.result(), "turns": t.turns}))
    assert live.signed_off("race_pilot") == "" and "race_pilot" not in live.missing("race") and live.missing("race")
    live.publish("race_pilot")
    assert (tmp_path / "race_pilot/intellect4-cheap-inside-too-113.json").exists() and not (tmp_path / "race_pilot" / live.SEALED).exists()
    assert "paid work was done by" not in (tmp_path / "race_pilot/intellect4-cheap-inside-too-113.md").read_text()
