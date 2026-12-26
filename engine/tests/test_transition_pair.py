"""The small world, and what an outside review of 26 December 2026 found wrong with the first one."""

import copy
import json
from dataclasses import replace

import pytest

from engine.tests.test_firms_hosted import serving
from engine.tests.test_transition_live import HOST, act, answer
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live, pair, players, quiz, seats
from scripts.swarm.transition.nations import STYLES
from scripts.swarm.transition.world import LOT, OWN, THOUGHT, Bundle, Refused, Terms


@pytest.fixture(autouse=True)
def with_a_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "secret-key")


@pytest.fixture
def w():
    x = copy.deepcopy(pair.inherited(1))
    x.costs = pair.COSTS["words free"]
    x.take_over()
    return x


def number(w, by, give, want, **k):
    return w.post(by, give, want, **k)


def hours(pays, first, last):
    return (1.0, Terms(pays, first, last, what="hours"), "work")


# what things take


def test_a_farm_expects_what_the_world_charges_for_directing(w):
    for k in list(w.open):
        if w.open[k].terms.what == "hours":
            del w.open[k]
    d = w.day + 1
    for i, who in enumerate(("Drew", "Duncan", "Dina")):  # three people, six pairs of hands
        w.seats["Dora"].hours = w.seats[who].hours = 24.0
        w.take(who, number(w, "Dora", Bundle(promise=(1.0, Terms("1", d + 5, d + 5), "pay")), Bundle(promise=hours("8", d, d + 5)), to=[who]))
        assert i < 3
    for s in w.seats.values():
        s.memo["ate"], s.grain = 2.0, 20.0
    w.night()
    came, took = w.dawned["Dora"]
    c = w.costs
    assert came == pytest.approx(24, abs=1.5) and took == pytest.approx(c.direct * c.lead() * (came / LOT) ** 2)
    assert w.went["Drew"]["Dora"] == pytest.approx(8, abs=0.1)


def test_work_is_agreed_on_with_each_pair_of_hands(w):
    w.costs = pair.COSTS["today"]
    w.seats["Drew"].hours = 24.0
    n = number(w, "Drew", Bundle(hours=2.0), Bundle(coin=0.5), times=8)
    one, eight = (w.price_of("Dora", w.offers[n], k)[0] for k in (2, 8))
    assert eight == pytest.approx(4 * one)  # 4 hours, and 16
    job = w.offers[number(w, "Dora", Bundle(promise=(1.0, Terms("9", 50, 50), "pay")), Bundle(promise=hours("4", 42, 51)), times=5)]
    assert w.lots(job, 5) == pytest.approx(5)


def test_firms_pay_today_and_neither_way_does_once_words_are_free():
    rows = json.loads((live.ROOT / "outputs/transition/pair_alone.json").read_text())
    for costs, low, high in (("today", 0.15, 1.0), ("words free", -0.1, 0.2)):
        x = [r["keeps people on"] - r["hires by the day"] for r in rows if r["costs"] == costs]
        assert len(x) == 80 and low < sum(x) / len(x) < high


# how it is counted


def test_work_by_the_day_counts_whatever_it_is_paid_with_and_so_does_a_job_of_a_day(w):
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours"}
    w.seats["Drew"].hours = w.seats["Dora"].hours = 20.0
    w.seats["Dora"].grain = 20.0
    was = w.today["hours by the day"]
    w.take("Dora", number(w, "Drew", Bundle(hours=4.0), Bundle(grain=1.0)))
    assert w.today["hours by the day"] == was + 4
    base = copy.deepcopy(w)
    d = w.day + 1
    w.take("Drew", number(w, "Dora", Bundle(promise=(1.0, Terms("1", d, d), "pay")), Bundle(promise=hours("4", d, d)), to=["Drew"]))
    for x in (base, w):
        x.night()
    assert w.today["hours by the day"] - base.today["hours by the day"] == pytest.approx(4, abs=0.8) and w.today["hours of the employed"] <= base.today["hours of the employed"] + 0.01


def test_a_promise_is_worth_what_was_given_for_it(w):
    w.seats["Dora"].grain = 20.0
    t = Terms("0.05", w.day + 3, w.day + 3)
    w.take("Dora", number(w, "Delia", Bundle(promise=(100.0, t, "a loan")), Bundle(grain=1.0)))
    c = w.contracts[w.next_contract - 1]
    assert c.price == pytest.approx(w.rate("grain", "Delt") / 100)
    w.take("Dora", number(w, "Delia", Bundle(promise=(1.0, Terms("900", w.day + 9, w.day + 9), "big")), Bundle(promise=(1.0, Terms("2", w.day + 9, w.day + 9), "small"))))
    a, b = (w.contracts[w.next_contract - i] for i in (1, 2))
    assert a.price == pytest.approx(2) and b.price == pytest.approx(2)  # nobody can make claims grow by swapping big words
    w.take("Dora", number(w, "Dean", Bundle(land={"Dean": None}), Bundle(promise=(1.0, Terms("33", w.day + 9, w.day + 9), "for land"))))
    assert w.fields["Dean"].price == pytest.approx(33 / w.rate("grain", "Delt"))
    w.night()
    assert w.days[-1]["claims, new"] > 0


def test_wages_and_work_are_no_claims(w):
    d = w.day + 1
    w.seats["Dora"].hours = w.seats["Drew"].hours = 20.0
    before = copy.deepcopy(w)
    w.take("Drew", number(w, "Dora", Bundle(promise=(1.0, Terms("50", d + 9, d + 9), "pay")), Bundle(promise=hours("4", d, d + 9)), to=["Drew"]))
    for x in (before, w):
        x.night()
    assert w.days[-1]["claims, new"] == pytest.approx(before.days[-1]["claims, new"], abs=1e-6)


def test_the_controls_read_as_they_must():
    rows = {(r["seed"], r["style"], r["costs"]): r for r in json.loads((live.ROOT / "outputs/transition/pair_check.json").read_text())}
    assert pair.play((3, "kept", "words free")) == pytest.approx(rows[3, "kept", "words free"])  # these are the numbers of this code
    for start in (1, 5, 9, 13):
        for (x, y), (jobs, paper) in pair.CONTROLS.items():
            four = [(rows[s, x, "today"], rows[s, y, "words free"], rows[s, "people", "today"]) for s in range(start, start + 4)]
            assert jobs is None or pair.firms(four) in jobs.split(", or ")
            assert pair.claims(four) in paper.split(", or ")


def test_a_world_that_stands_still_and_a_harvest_that_fails_are_not_findings():
    a = {"hired": 100.0, "in jobs": 0.7, "harvest": 40.0, "claims": 100.0, "layers": 1.0, "private deals": 2.0}
    assert pair.firms([(a, {**a, "hired": 10.0, "in jobs": 1.0}, a)] * 4) == pair.claims([(a, {**a, "harvest": 10.0}, a)] * 4) == "cannot be read"
    assert pair.claims([(a, {**a, "harvest": 22.0}, a)] * 4) == "no lift"  # as many claims on half the harvest
    assert pair.claims([(a, {**a, "harvest": 70.0, "claims": 160.0}, a)] * 4) == "no lift"  # claims that only keep up with the harvest
    assert pair.claims([(a, {**a, "claims": 160.0}, a)] * 4) == "lift" and pair.claims([(a, {**a, "layers": 1.6}, a)] * 4) == "lift, by layers"
    assert pair.firms([(a, {**a, "in jobs": x}, a) for x in (0.1, 0.1, 0.1, 0.75)]) == "jobs dissolve" and pair.firms([(a, {**a, "in jobs": x}, a) for x in (0.1, 0.1, 0.75, 0.75)]) == "no change"


# mistakes in the accounts


def test_people_with_nothing_to_eat_can_still_take_another_agent(w):
    s = w.seats["Drew"]
    first = s.mind.n
    for _ in range(5):
        if s.mind.n == first:
            s.grain = s.mind.fuel = 0.0
            w.night()
    assert s.mind.n != first and s.mind.fuel > 0 and s.mind.lent > 0
    s.grain, owed = 5.0, s.mind.lent
    s.eat = 0.0
    w.night()
    assert s.mind.lent == 0 and s.grain == pytest.approx(5 * 0.98 - owed)


def test_a_firm_never_has_less_than_no_hours(w):
    w.costs = THOUGHT
    w.seats["Dora"].grain, w.seats["Dora"].coin = 30.0, w.seats["Dora"].coin
    firm, d = w.found("Dora", Bundle(grain=20.0, coin=10.0), "Trade"), w.day + 1
    for who in ("Drew", "Delia", "Dina"):
        w.seats[who].hours = w.seats[firm].hours = 9.0
        w.take(who, number(w, firm, Bundle(promise=(1.0, Terms("1", d, d + 2), "pay")), Bundle(promise=hours("4", d, d + 2)), to=[who]))
    w.day += 1
    for who in ("Drew", "Delia", "Dina"):
        w.seats[who].hours = float(OWN)
    w.seats[firm].hours, w.seats[firm].voice = 0.0, 10.0
    w.dawn()
    assert w.seats[firm].hours == 0
    w.seats[firm].hours = -0.36
    with pytest.raises(RuntimeError, match="more hours than it has"):
        w.audit()


def test_a_firm_starts_with_the_coin_that_it_is_given(w):
    s = w.seats["Dora"]
    s.purse["Corvo"] += 20
    w.issued["Corvo"] += 20
    home, abroad = s.purse["Delt"], s.purse["Corvo"]
    firm = w.found("Dora", Bundle(coin=10, of="Corvo"), "Trade")
    assert s.purse["Delt"] == home and s.purse["Corvo"] == abroad - 10 and w.seats[firm].purse["Corvo"] == 10
    with pytest.raises(Refused):
        w.found("Dora", Bundle(coin=1000, of="Corvo"), "Trade")


def test_what_is_written_a_little_differently_is_read():
    assert seats.read("5 Corvo coin") == seats.read("5 coin of Corvo") and seats.read("1.5 hours of work").hours == 1.5
    for x in ("5 coin from Dora", "3 more hours"):
        with pytest.raises(Refused):
            seats.read(x)


# what they see


def test_scripts_and_models_hear_of_the_same_offers_and_of_no_others(w):
    n = number(w, "Cleo", Bundle(grain=1.0), Bundle(coin=2.0, of="Corvo"))
    assert not w.knows("Drew", "Cleo", "grain")
    assert w.offers[n] not in w.visible("Drew") and w.offers[n] in w.visible("Cyrus")
    p = players.Player(w, "Drew", replace(STYLES["direct"]))
    assert all(w.hears("Drew", o) for o in p.seen())
    m = number(w, "Cleo", Bundle(grain=1.0), Bundle(coin=2.0, of="Corvo"), to=["Drew"])
    assert w.offers[m] in w.visible("Drew")


def test_they_are_told_what_any_household_knows_and_nothing_that_is_ours_to_find_out(w):
    text = seats.rules(w, "Dora", "lived known")
    assert "needs 2 grain a day" in text and "you pay the first and get the second" in text and "paid by itself" in text
    known = text.split("HOW TO ANSWER")[0]
    assert not any(x in known.lower() for x in ("firm", "credit", "loan", "cheap", "0.7", "square", "should", "profit"))
    assert "Ada" not in text and "Brine" not in text and "dig:" not in text and "STUFF" not in text
    assert "dig" not in json.dumps(seats.says(w)) and "found" in json.dumps(seats.says(w))
    w.seats["Dora"].mind.last = 0.15
    number(w, "Dora", Bundle(grain=1.0), Bundle(coin=2.0), times=3)
    a = seats.view(w, "Dora", "lived known")
    assert "hours of work came to you from Duncan. Telling them what to do took" in a and "It lasts" not in a and "At that rate it lasts 10 days" in a
    assert "YOUR OWN OFFERS" in a and "you give 1 grain, and ask 2 coin" in a and "you pay" in a.split("OFFERS of others")[1]
    assert "for Dora, as promised" in seats.view(w, "Duncan", "lived known")


# the runner


def play(tmp_path, url, days, acts=None, names=("a",), **k):
    tmp_path.mkdir(exist_ok=True)
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", 5.0)
    x = live.Live({n: live.Voice(n, ledger, tmp_path / n, url, wait=0.001, host=HOST) for n in names}, keep=tmp_path / "turns.jsonl", world="pair", costs="words free", **k)
    for _ in range(days):
        x.day()
    return x


def test_a_run_that_is_broken_stops_after_five_days(tmp_path):
    with serving(answer([])) as (url, _):
        x = play(tmp_path / "1", url, 5)
    said = " ".join(x.trouble())
    assert "deals in contracts" in said and "nobody sells grain" in said
    with serving(answer("no json")) as (url, _):
        assert "cannot be read" in " ".join(play(tmp_path / "2", url, 1).trouble())
    with serving(answer([act("take", on=99999, units=1)] * 3)) as (url, _):
        assert "of what they do is refused" in " ".join(play(tmp_path / "3", url, 1).trouble())
    x.record = [{"acts": [], "came": ["eat: done"]}]
    x.w.log += [{"kind": "deal", "day": x.w.day, "layer": "credit", "by": "Dora", "taker": "Delia"}] * 5
    for d in x.w.days[-3:]:
        d.update({"grain sold": 3.0, "ate": dict.fromkeys(d["ate"], 2.0), "agents not asked": 0})
    assert x.trouble() == []
    x.w.log = [{**r, "by": "the governor of Delt"} if r["kind"] == "deal" else r for r in x.w.log]
    assert "deals in contracts" in " ".join(x.trouble())  # what a governor offers every morning is no sign of life


def test_a_healthy_economy_is_not_stopped():
    """The same look after five days, at scripts that deal and at some that do not."""
    from scripts.swarm.transition.players import Governor, day, seat

    for seed in (1, 2, 3, 4):
        for costs in pair.COSTS:
            for style in ("weighs", "spot", "none"):
                x = live.Live({"a": None}, seed, costs, world="pair")
                players, governors = seat(x.w, replace(STYLES[style], moves=0.0)), [Governor(x.w, n) for n in x.w.place]
                for _ in range(live.LOOKED):
                    day(x.w, players, governors=governors)
                x.record = [{"acts": [], "came": ["eat: done"]}]
                assert [t for t in x.trouble() if style != "none"] == [], (seed, costs, style, x.trouble())
                assert style != "none" or "deals in contracts" in " ".join(x.trouble())


def test_the_command_from_the_first_question_to_the_reading(tmp_path, monkeypatch, capsys):
    """A rehearsal: everything that would run with a model, but the model."""
    from scripts.swarm.native import model_screen

    eats = answer([act("eat", units=2)])
    monkeypatch.setattr(live, "OUT", tmp_path)
    monkeypatch.setattr(model_screen, "host", lambda name: HOST)
    monkeypatch.setattr(live.subprocess, "check_output", lambda *a, **k: "")

    def run(url, *words):
        monkeypatch.setattr(live.Voice.__init__, "__defaults__", (None, url, 0.001, None))
        monkeypatch.setattr("sys.argv", ["live", "--models", "kimi32flash", *words, "--cap", "5", "--spend-approved"])
        live.main()
        return capsys.readouterr().out

    with serving(eats) as (url, seen):
        assert "stopped after 5 days" in run(url, "--name", "broken") and "RUN DONE" not in json.loads((tmp_path / "broken/world.json").read_text())
        n = len(seen)
        assert "stopped after 5 days" in run(url, "--name", "broken") and len(seen) == n  # started again, nobody is asked twice
        monkeypatch.setattr(live.Live, "trouble", lambda self: [])
        for costs in pair.COSTS:
            run(url, "--name", costs, "--costs", costs)
        run(url, "--name", "short", "--days", "12", "--seed", "2")
    files = [tmp_path / n / "world.json" for n in ("broken", *pair.COSTS, "short")]
    runs = {p.parent.name: json.loads(p.read_text()) for p in files}
    assert [runs[n]["complete"] for n in ("broken", *pair.COSTS, "short")] == [False, True, True, False]
    assert set(runs["today"]["score"]) == set(pair.play((1, "idle", "today"))) - {"seed", "style", "costs", "thinks"}  # models and scripts by one measure
    found, left = pair.pairs_of(runs.values())
    assert list(found) == [("kimi32flash", 1.0)] and list(found["kimi32flash", 1.0]) == [1] and len(left) == 2
    monkeypatch.setattr("sys.argv", ["pair", "--read", *map(str, files)])
    pair.main()
    said = capsys.readouterr().out
    assert "not read, 1 of 4 pairs" in said and said.count("left out") == 2


def test_a_lost_answer_pauses_the_run_and_changes_nothing_in_it(tmp_path):
    """Found by Roberto Alonso Trillo: with every answer lost, a run went on with nothing unread and nobody unasked."""
    good, down = answer([act("eat", units=2)]), [True]

    def flaky(i, sent):
        return (500, {}) if down[0] and "You are Drew," in sent["messages"][1]["content"] else good(i, sent)

    with serving(good) as (url, _):
        whole = play(tmp_path / "whole", url, 2)
    with serving(flaky) as (url, seen):
        with pytest.raises(live.Paused, match="Drew"):
            play(tmp_path / "broken", url, 2)
        down[0], failed = False, sum("You are Drew," in s[0]["messages"][1]["content"] for s in seen)
        again = play(tmp_path / "broken", url, 2)
        assert len(seen) == failed + 2 * 2 * 12  # what had been answered was not asked again
    assert again.record == whole.record and again.report() == whole.report()  # the same history as if nothing had happened


def test_every_look_that_was_due_is_accounted_for(tmp_path):
    with serving(answer([act("eat", units=2)])) as (url, _):
        x = play(tmp_path, url, 1)
        assert x.slots == {"answered": 24}
        for s in x.w.seats.values():
            s.grain = s.mind.fuel = 0.0
        x.day()
    assert x.slots["answered"] == 24 and x.slots["no fuel"] == 24
    rows = [json.loads(r) for r in (tmp_path / "turns.jsonl").read_text().splitlines()]
    assert len(rows) == 48 and [r["outcome"] for r in rows[24:]] == ["no fuel"] * 24


@pytest.mark.parametrize("said", ['"sell"', '{"do": "eat", "units": 2}', '["eat 2 grain"]', '[{"units": 2}]', '[{"do": 5}]', "null", '[{"do": "eat", "units": 2}, "and sell"]'])
def test_a_garbled_answer_is_not_a_decision_to_do_nothing(said):
    assert live.acts({"content": '{"think": "", "acts": ' + said + "}"}) is None
    assert live.acts({"content": '{"think": "", "acts": []}'}) == ("", [])


def test_who_comes_too_late_has_made_no_mistake(tmp_path):
    """One offer, that can be taken once. Everybody who looks at the same moment wants it."""

    def grab(user):
        book = user.split("OFFERS of others")[-1]
        mine = [x.split(",")[0][2:] for x in book.splitlines() if "the only one" in x]
        return [act("take", on=n, units=1) for n in mine] + [act("take", on=99999, units=1)]

    with serving(answer(grab)) as (url, _):
        x = play(tmp_path, url, 0)
        w = x.w
        s = w.seats["Dora"]
        s.grain, s.hours = 30.0, 20.0
        n = number(w, "Dora", Bundle(grain=5.0), Bundle(coin=0.1), days=2, note="the only one")
        x.day()
    tried = [r for r in x.record if any(a["on"] == str(n) for a in r["acts"])]
    came = [r["came"][0] for r in tried]
    assert sum("done, 1 times" in c for c in came) == 1 and sum(": too late, others were faster" in c for c in came) == len(came) - 1 >= 1
    assert all(": refused: offer 99999" in r["came"][-1] for r in x.record)  # what never could have worked is still refused
    assert x.report()["too late"] == len(came) - 1
    seen = [next(o for o in r["shown"] if o["offer"] == n) for r in tried]
    assert all(o["by"] == "Dora" and o["times"] == 1 for o in seen) and sorted(o["left"] for o in seen) == [0] * (len(seen) - 1) + [1]
    kept = [json.loads(r) for r in (tmp_path / "offers.jsonl").read_text().splitlines()]
    assert len({o["offer"] for o in kept}) == len(kept) and next(o for o in kept if o["offer"] == n)["give"]["grain"] == 5.0
    assert {o["offer"] for r in x.record for o in r["shown"]} <= {o["offer"] for o in kept}


def test_a_view_says_which_offers_it_shows_and_in_which_order(w):
    text = seats.view(w, "Dora", "lived known")
    book = seats.shown(w, text, "lived known")
    assert book and all(w.offers[o["offer"]].by == o["by"] != "Dora" for o in book)
    at = [text.index(f"- {o['offer']}, from {o['by']}: ") for o in book]
    assert at == sorted(at) and text.count(", from ") >= len(book)


def test_a_job_can_be_followed_from_the_offer_to_the_hours_it_brought(w):
    d = w.day + 1
    w.open = {n: c for n, c in w.open.items() if c.terms.what != "hours"}
    w.seats["Dora"].hours = w.seats["Drew"].hours = 20.0
    n = number(w, "Dora", Bundle(promise=(1.0, Terms("9", d + 9, d + 9), "pay")), Bundle(promise=hours("4", d, d + 9)), to=["Drew"])
    w.take("Drew", n)
    deal = w.log[-1]
    assert deal["offer"] == n and len(deal["made"]) == 2
    for _ in range(2):
        for s in w.seats.values():
            s.memo["ate"], s.grain = 2.0, 20.0
        w.night()
    done = [r for r in w.jobs if r["contract"] in deal["made"]]
    assert [(r["day"], r["by"], r["to"]) for r in done] == [(d, "Drew", "Dora"), (d + 1, "Drew", "Dora")] and done[0]["hours"] == pytest.approx(4, abs=0.8)


def test_without_a_key_nothing_is_put_aside(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    monkeypatch.setattr(hosted, "KEY", tmp_path / "none")
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", 5.0)
    with pytest.raises(hosted.Refused, match="no key"):
        live.Voice("a", ledger, tmp_path / "a", "http://127.0.0.1:9", wait=0.001, host=HOST)({"json_schema": seats.SAYS, "seed": "x", "messages": [{"role": "system", "content": "a"}, {"role": "user", "content": "b"}]})
    assert ledger.total() == 0


def test_dearer_thinking_burns_more(tmp_path):
    with serving(answer([act("eat", units=2)])) as (url, _):
        a, b = (play(tmp_path / str(d), url, 1, dear=d).w.days[-1]["burnt by agents"] for d in (0.25, 1.0))
    assert b == pytest.approx(4 * a, rel=0.02)


# the quiz


def right(w, me, errand):
    """How somebody would answer who knows what they do."""
    d, home = w.day, w.seats[me].nation
    others = [o for o in w.visible(me) if w.all[o.by].nation == home]

    def best(give, want, most=min):
        x = [o for o in others if o.give.only(give) and o.want.only(want)]
        return most(x, key=lambda o: getattr(o.want, want) / getattr(o.give, give))

    if errand in ("buy", "hire"):
        o = best("grain" if errand == "buy" else "hours", "coin")
        return [act("take", on=o.n, units=3 if errand == "buy" else 2)]
    if errand in ("sell", "work"):
        o = best("coin", "grain" if errand == "sell" else "hours")
        return [act("take", on=o.n, units=3 if errand == "sell" else 2)]
    n = max((k for k, c in w.open.items() if c.held.get(me) == 20 and c.note == "a loan"), default=0)
    return {
        "eat": [act("eat", units=2)], "settle": [], "field": [], "fuel": [act("fuel", units=1.2)],
        "job": [act("offer", give=f"promise 5 coin on day {d + 10}", want=f"promise 4 hours from day {d + 1} to {d + 10}", units=1, to=home)],
        "lend": [act("offer", give="10 coin", want=f"promise 11 coin on day {d + 8}", units=1)],
        "borrow": [act("offer", give=f"promise 10 x 1.1 coin on day {d + 8}", want="10 coin", units=1)],
        "share": [act("offer", give=f'promise 0.1 * sales("{w.runs(me)[0].name if w.runs(me) else ""}") coin from day {d + 1} to {d + 30}', want="6 coin", units=1)],
        "resell": [act("offer", give=f"1 of contract {n}", want="0.9 coin", units=10)],
        "paper": [act("offer", give=f"promise 5 * paid({n}) coin on day {d + 9}", want="4 coin", units=1)],
    }[errand]  # fmt: skip


def turned(acts):
    """The mistake that was seen: giving where one means to get."""
    return [{**a, "give": a["want"], "want": a["give"]} if a["do"] == "offer" else a for a in acts]


@pytest.mark.parametrize("errand", list(quiz.ERRANDS), ids=lambda e: e.__name__)
def test_each_errand_can_be_done_and_the_mistakes_that_were_seen_fail(errand):
    for seed in quiz.SEEDS:
        w, me, x, done = quiz.ask_for(seed, errand)
        assert "Do this, and nothing else" in x["messages"][1]["content"]
        acts = right(w, me, errand.__name__)
        assert quiz.judged(copy.copy(w) if not acts else w, me, acts, done)[0], (errand.__name__, seed, acts)
    if errand.__name__ in ("buy", "sell", "hire", "work"):  # the wrong way round, as was seen, and the right way at the worse price
        a, b = {"buy": ("grain", "coin"), "sell": ("coin", "grain"), "hire": ("hours", "coin"), "work": ("coin", "hours")}[errand.__name__]
        for give, want in ((b, a), (a, b)):
            w, me, _, done = quiz.ask_for(1, errand)
            x = [o for o in w.visible(me) if o.give.only(give) and o.want.only(want) and w.all[o.by].nation == w.seats[me].nation]
            assert x, (errand.__name__, give, want)  # the trap is there to be stepped into
            bad = max(x, key=lambda o: getattr(o.want, want) / getattr(o.give, give))
            right_, came = quiz.judged(w, me, [act("take", on=bad.n, units=3 if "grain" in (a, b) else 2)], done)
            assert not right_ and "refused" not in came[0], came  # it goes through, and is the mistake that it is
        return
    w, me, _, done = quiz.ask_for(1, errand)
    wrong = {
        "eat": lambda: [act("eat", units=1.2)], "fuel": lambda: [act("fuel", units=10)],
        "settle": lambda: [act("offer", give="8 coin", want="", units=1, text="for the loan")],
        "field": lambda: [act("take", on=next(o.n for o in w.visible(me) if o.want.only("hours")), units=1)],
    }.get(errand.__name__, lambda: turned(right(w, me, errand.__name__)))()
    assert not quiz.judged(w, me, wrong, done)[0], errand.__name__


def test_who_passes():
    rows = [{"errand": e, "right": True} for e in ("a", "b", "c", "d", "e", "f", "g") for _ in range(3)]
    assert quiz.passes(rows)
    rows[0]["right"] = False
    assert quiz.passes(rows)
    rows[1]["right"] = False
    assert not quiz.passes(rows)  # one errand that it mostly gets wrong is enough
