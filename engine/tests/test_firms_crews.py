"""Four ways to run a firm in one market: same start, balanced seats, enforced differences, and honest scoring."""

import json
import random
from collections import Counter

import pytest

from scripts.swarm.firms import costly_run as cr
from scripts.swarm.firms import crews_run as run
from scripts.swarm.firms.crews import KINDS, SHORT


def by_kind(w, kind):
    return next(f for f in w.firms.values() if w.crew[f.name] == kind)


def test_each_firm_is_run_every_way_once_in_a_set():
    games = [run.setup(f"0-{t}")[0] for t in range(4)]
    assert len({w.seed for w in games}) == 1
    for f in games[0].firms:
        assert {w.crew[f] for w in games} == set(KINDS)
    for w in games:
        assert Counter((run.KIND[f], k) for f, k in w.crew.items()) == Counter((k, c) for k in run.BEGIN for c in KINDS)
    assert {run.setup(f"{i}-0")[1][p] for i in range(3) for p in ("Alder boss",)} == set(run.THREE)
    assert 301 + 98 not in {301 + i for i in run.SETS} and len(run.SETS) % 3 == 0


def test_all_start_equal():
    w, who = run.setup("1-2")
    for kind in run.BEGIN:
        same = [f for f in w.firms.values() if run.KIND[f.name] == kind]
        assert len({(f.cash, f.parts, f.goods, str(f.plan), f.plant, w.stock[f.name], sum(f.shares.values())) for f in same}) == 1
        assert {(f.cash + 250 * f.parts + 400 * f.goods) / 100 for f in same} == {run.BEGIN[kind]}
        assert len({sum(w.own[p] for p in f.people) for f in same}) == 1 and len({who[p] for f in same for p in f.people}) == 1
        assert {sum(w.left[p] for p in f.people) for f in same} == {w.stock[same[0].name]}


def test_what_agents_do_cannot_change_who_comes():
    def customers(skips):
        w, _ = run.setup("0-0")
        out = []
        for _ in range(8):
            for _ in range(skips):
                w.rng.random()
            before = w.rng.getstate()
            out.append(w.shared([f for f in w.firms.values() if f.kind == "shop"])[0])
            assert w.rng.getstate() == before
            w.day += 1
        return out

    assert customers(0) == customers(5) and customers(0)[0] != customers(0)[1]


def test_powers_differ_as_told():
    w, _ = run.setup("0-0")
    free, one, fixed, quiet = (by_kind(w, k) for k in ("free", "one", "fixed", "quiet"))
    alone = set(w.schema(one.people[0])["properties"])
    for p in free.people:
        assert set(w.schema(p)["properties"]) == alone | {"budget"}
        assert "Nobody has a fixed job" in w.view(p) and "Nobody at your firm has a fixed job" in w.rules(p) and "The boss decides" not in w.rules(p)
    assert set(w.schema(fixed.people[0])["properties"]) == set(w.schema(quiet.people[0])["properties"]) != alone
    third, jobs = free.people[2], dict(free.jobs)
    line = "goods" if "goods" not in free.lines else "parts"
    w.act(third, {"lines": [{"line": line, "do": "open"}], "settings": [{"dividend": 1, "dividend_firm": free.name}]})
    assert line in free.lines and free.jobs == jobs and any(r["kind"] == "dividend" for r in w.log)
    w.act(fixed.people[2], {"lines": [{"line": line, "do": "open"}]})
    assert w.log[-1]["kind"] == "refused"
    w.audit()
    for p in w.home:
        assert ("ONE message a day" in w.rules(p)) == (w.crew[w.home[p]] == "quiet")


def test_quiet_staff_send_one_short_message_a_day_inside():
    w, _ = run.setup("0-0")
    quiet, fixed = by_kind(w, "quiet"), by_kind(w, "fixed")
    say = lambda to: {"to": to, "text": "x" * 500}
    w.act(quiet.people[0], {"messages": [say("team"), say(quiet.people[1]), say("everyone"), say(fixed.name)]})
    sent = [m for m in w.messages if m["from"] == quiet.people[0]]
    assert [(m["to"], len(m["text"])) for m in sent] == [(quiet.name, SHORT), ("everyone", 500), (fixed.name, 500)]
    w.day += 1
    w.act(quiet.people[0], {"messages": [say(quiet.people[1])]})
    w.act(fixed.people[0], {"messages": [say("team"), say(fixed.people[1])]})
    assert len(w.messages) == 6


def scripted(seed):
    rng = random.Random(seed)

    def ask(payload):
        props = payload["json_schema"]["properties"]
        if "name" in props:
            return {"content": json.dumps({"name": "x", "identity": "y"}), "tokens": 5}
        said = {k: [] for k in props} | {"memory": "", "wait_turns": 0, "messages": [{"to": "team", "text": "hello"}, {"to": "everyone", "text": "hi"}]}
        if "offers" in props:
            side = {f"{a}_{k}": 0 for a in ("give", "get") for k in ("parts", "goods", "money")}
            said["offers"] = [{"to": rng.choice(["Elm", "Cobalt", "Garnet", "Kite"]), **side, "give_parts": 1, "get_money": 2, "days": 2, "note": ""}]
            said["answers"] = [{"offer": n, "accept": True} for n in range(1, 60)]
        if "lines" in props and rng.random() < 0.1:
            said["lines"] = [{"line": rng.choice(["parts", "goods", "shop"]), "do": "open"}]
        return {"content": json.dumps(said), "tokens": rng.randint(200, 1200), "cost": 0.0, "finish": "stop"}

    return ask


def test_a_whole_game_balances_and_is_scored(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "OUT", tmp_path)
    monkeypatch.setattr(run, "DAYS", 4)
    monkeypatch.setattr(run, "SETS", range(2))
    monkeypatch.setattr(cr, "Talker", lambda *a, **k: scripted(7))

    class Free:
        def total(self):
            return 0.0

    for i in range(2):
        for t in range(4):
            (tmp_path / f"{i}-{t}").mkdir()
            run.game(f"{i}-{t}", Free(), "x")
    s = run.score()
    assert s["missing"] == [] and len(s["firms"]) == 2 * 4 * 12 and set(s["main"]) == {"free - fixed", "quiet - fixed"}
    assert s["all"]["one"]["inside"] == 0 and s["all"]["fixed"]["inside"] > s["all"]["quiet"]["inside"] > 0
    assert all(0 <= x["unanswered"] <= x["asked"] for x in s["firms"]) and s["all"]["free"]["deals"] > 0


def test_a_planted_effect_is_found_and_adjusted(monkeypatch):
    rng = random.Random(2)
    sets = {i: {"one": 60 + rng.gauss(0, 40), "fixed": -20 + rng.gauss(0, 40), "free": 90 + rng.gauss(0, 40), "quiet": -20 + rng.gauss(0, 40)} for i in range(9)}
    got = run.compare(sets, "free", "fixed")
    assert got["mean"] > 60 and got["p"] == pytest.approx(2 / 512) and run.compare(sets, "quiet", "fixed")["p"] > 0.05
