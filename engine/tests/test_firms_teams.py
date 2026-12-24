"""One agent against a staff of four: same start, same thinking, mirrored games, and an exact test."""

import json
import random

import pytest

from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import teams_run as tr
from scripts.swarm.firms.economy import Economy


def test_mirror_games_differ_only_in_who_has_the_staff():
    for i in range(3):
        (a, wa), (b, wb) = tr.setup(f"{i}a"), tr.setup(f"{i}b")
        assert a.seed == b.seed and a.daily == b.daily and a.teams | b.teams == set(a.firms) and not a.teams & b.teams
        assert all(wa[f"{f} boss"] == wb[f"{f} boss"] for f in a.firms)
        for x, y in (("Alder", "Birch"), ("Cobalt", "Dune"), ("Elm", "Flint")):
            assert wa[f"{x} boss"] == wa[f"{y} boss"] and (x in a.teams) != (y in a.teams)
            f, g = a.firms[x], a.firms[y]
            assert (f.cash, f.parts, f.goods, f.plan, f.plant) == (g.cash, g.parts, g.goods, g.plan, g.plant)
            assert sum(a.own[p] for p in f.everyone) == sum(a.own[p] for p in g.everyone)
    assert {tr.setup(f"{i}a")[1]["Elm boss"] for i in range(3)} == set(tr.THREE)


def test_both_get_the_same_supply_and_it_keeps():
    w, _ = tr.setup("0a")
    assert w.stock["Elm"] == w.stock["Flint"] == w.daily["Elm"]
    assert sum(w.left[p] for p in w.firms["Elm"].people) == w.left["Flint boss"] == w.daily["Elm"]
    w.used("Flint boss", 500)
    for _ in range(4):
        w.step()
    assert w.day == 2 and w.stock["Flint"] == w.left["Flint boss"] == 2 * w.daily["Flint"] - 500 and w.stock["Elm"] == 2 * w.daily["Elm"]


def test_everyone_on_a_staff_gets_turns_even_when_a_day_is_too_short_for_all():
    w, _ = tr.setup("0a")
    seen = {p: 0 for p in w.firms["Elm"].people}
    for _ in range(4 * 12):
        for p in [p for p in w.ready() if p in seen]:
            seen[p] += 1
            w.used(p, int(w.daily["Elm"] * 0.4))  # one turn takes more than a day's share
        assert w.stock["Elm"] == sum(w.left[p] for p in seen)
        w.step()
    assert max(seen.values()) - min(seen.values()) <= 1 and min(seen.values()) >= 6



def test_words_and_powers_fit_the_firm():
    w, _ = tr.setup("0a")
    for p in w.home:
        rules, props = w.rules(p), w.schema(p)["properties"]
        assert "four turns: morning, noon, afternoon and evening" in rules and "auction" not in rules and "auction" not in w.view(p)
        assert "send people home" not in rules and "Alder, Dune, Elm are each run by four" in rules.replace("Alder, Elm, Dune", "Alder, Dune, Elm")
        assert not {"bid", "sell", "staff"} & set(props) and ("budget" in props) == (w.home[p] in w.teams)
    assert "offers" in w.schema("Flint boss")["properties"] and "offers" not in w.schema("Elm boss")["properties"]
    assert len(Economy.times) == 3


def reply(rng, w_schema, tokens, offers=()):
    props = w_schema["properties"]
    if "name" in props:
        return {"content": json.dumps({"name": "x", "identity": "y"}), "tokens": 5}
    said = {k: [] for k in props} | {"memory": "", "wait_turns": 0}
    if "offers" in props and rng.random() < 0.4:
        side = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}
        said["offers"] = [{"to": rng.choice(["Elm", "Cobalt", "Alder", "Dune"]), **side, "give_parts": 1, "get_money": 2, "days": 2, "note": ""}]
    if "answers" in props:
        said["answers"] = [{"offer": n, "accept": True} for n in offers]
    if "settings" in props and "dividend" in props["settings"]["items"]["properties"] and rng.random() < 0.1:
        said["settings"] = [{"dividend": 1, "dividend_firm": props["settings"]["items"]["properties"]["dividend_firm"]["enum"][0]}]
    return {"content": json.dumps(said), "tokens": tokens, "cost": 0.0, "finish": "stop"}


def test_worth_at_the_start_is_right():
    w, _ = tr.setup("0a")
    for f in w.firms.values():
        assert (f.cash + 250 * f.parts + 400 * f.goods) / 100 == tr.BEGIN[f.kind]


def test_whole_study_by_random_players(tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "OUT", tmp_path)
    monkeypatch.setattr(tr, "BLOCKS", {"first": (range(3), 1.0)})
    for i in range(3):
        for s in "ab":
            w, who = tr.setup(f"{i}{s}")

            def ask(p, who=who, w=w):
                rng = random.Random(f"{w.seed}{p}")
                return lambda pay: reply(rng, pay["json_schema"], int(tr.DAILY[who[p]] / 4 * rng.uniform(0.6, 1.4)),
                                         [n for n, d in list(w.offers.items()) if d["to"] == w.home[p]])

            state = {}
            cr.play(w, 15, {p: ask(p) for p in w.home}, state.update)
            (tmp_path / f"{i}{s}").mkdir()
            (tmp_path / f"{i}{s}/game.json").write_text(json.dumps({"teams": sorted(w.teams), "home": w.home, "seats": who, "finished": True, **state}))
            kinds = {r["kind"] for r in w.log}
            assert {"deal", "dividend", "given"} <= kinds
    got = tr.score()
    assert len(got["pairs"]) == 3 and not got["missing"] and got["p"] >= 0.25
    assert 0.85 < got["thinking_ratio"] < 1.15, got["thinking_ratio"]
    g = tr.firms(tr.load("0a"))
    assert sum(x["team"] for x in g.values()) == 3


def test_the_pair_measure_is_staff_minus_one(tmp_path, monkeypatch):
    monkeypatch.setattr(tr, "load", lambda n, out=None: {"finished": True, "n": n})
    monkeypatch.setattr(tr, "OUT", tmp_path)
    monkeypatch.setattr(tr, "BLOCKS", {"first": (range(2), 1.0)})
    row = dict.fromkeys(("tokens", "turns", "deals", "messages", "refused", "unreadable", "opened", "closed", "dividends"), 1)
    for n in ("0a", "0b", "1a", "1b"):
        (tmp_path / n).mkdir()
        (tmp_path / n / "game.json").write_text("{}")
    monkeypatch.setattr(tr, "firms", lambda g: {f: {**row, "team": i % 2 == 0, "kind": "shop", "model": "m", "gain": 30.0 if i % 2 == 0 else 10.0}
                                                for i, f in enumerate("abcdef")})  # fmt: skip
    got = tr.score()
    assert list(got["pairs"].values()) == [20.0, 20.0] and got["mean"] == 20


def test_blocks_share_no_history_and_balance_the_models():
    seeds = {}
    for name, (pairs, _) in tr.BLOCKS.items():
        seeds[name] = {101 + i for i in pairs}
        assert len(pairs) % 3 == 0 and [n for w in tr.waves(pairs) for n in w] == [f"{i}{s}" for i in pairs for s in "ab"]
    assert not seeds["first"] & seeds["repeat"] and 101 + 98 not in seeds["first"] | seeds["repeat"]
    assert tr.home("first") != tr.home("repeat")


def test_the_large_test_agrees_with_the_exact_one():
    rng = random.Random(4)
    d = [rng.gauss(15, 40) for _ in range(20)]
    exact = tr.flips(d)
    more = tr.flips(d + [0.0])  # a zero changes nothing, but takes the sampled path
    assert abs(exact - more) < 0.005 and tr.flips([30.0] * 42) < 0.001


def test_a_block_keeps_one_gptoss_host(tmp_path, monkeypatch):
    cheap = tr.cr.er.CHEAP
    monkeypatch.setitem(cheap, "gptoss120b", cheap["gptoss120b"])
    first = cheap["gptoss120b"]
    a, b, c = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    for x in (a, b, c):
        x.mkdir()
    tr.route(a, "deepinfra")
    assert cheap["gptoss120b"] == first
    with pytest.raises(SystemExit):
        tr.route(a, "crusoe")
    (c / "102a/gptoss120b").mkdir(parents=True)
    (c / "102a/gptoss120b/replies.jsonl").write_text("{}")
    with pytest.raises(SystemExit):
        tr.route(c, "crusoe")
    tr.route(b, "crusoe")
    tr.route(b, "crusoe")
    assert cheap["gptoss120b"].provider == "Crusoe" and cheap["gptoss120b"].precision == first.precision
    with pytest.raises(SystemExit):
        tr.route(b, "deepinfra")
