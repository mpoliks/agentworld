"""The daily runner, against a service that is not real."""

import json
import threading

import pytest

from engine.tests.test_firms_hosted import serving
from scripts.swarm.firms import hosted
from scripts.swarm.transition import live, noticing, wording

HOST = hosted.Host("some/model", "some/fp8", "Some", "fp8", 0.05, 0.2)


def answer(acts, wrote=900, think="so"):
    def respond(n, sent):
        user = sent["messages"][1]["content"]
        done = acts(user) if callable(acts) else acts
        content = done if isinstance(done, str) else json.dumps({"think": think, "acts": done})
        return 200, {"id": "x", "model": sent["model"], "provider": "Some", "choices": [{"finish_reason": "stop", "message": {"content": content}}], "usage": {"completion_tokens": min(wrote, sent["max_tokens"]), "prompt_tokens": 2600, "cost": 0.0001}}

    return respond


def act(do, **a):
    return {"do": do, "on": "", "give": "", "want": "", "units": 0, "to": "", "text": "", **a}


def play(tmp_path, url, days, cap=5.0, names=("a", "b")):
    ledger = hosted.Ledger(tmp_path / "ledger.jsonl", cap)
    x = live.Live({n: live.Voice(n, ledger, tmp_path / n, url, wait=0.001, host=HOST) for n in names}, keep=tmp_path / "turns.jsonl")
    (tmp_path / "turns.jsonl").write_text("")
    for _ in range(days):
        x.day()
    return x


def test_days_go_by_and_a_stopped_run_asks_nothing_twice(tmp_path):
    acts = [act("note", on="Days", text="another"), act("copies", on="yes", units=1), act("say", to="Ada", text="good day"), act("offer", give="1 grain", want="4 coin", units=1)]
    with serving(answer(acts)) as (url, seen):
        x = play(tmp_path, url, 2)
        asked, first = len(seen), x.report()
        again = play(tmp_path, url, 2)
        assert len(seen) == asked and again.report() == first  # word for word the same, out of what was kept
        assert play(tmp_path, url, 3).w.day == 44 and len(seen) > asked
    assert asked == 2 * 2 * 48 and first["turns"] == asked and first["unread"] == 0 and first["did"]["say"] == asked
    models = [s.mind.model for s in x.w.seats.values()]
    assert models.count("a") == models.count("b") == 24
    for kind in ("farm", "worker", "bank"):
        assert {"a", "b"} == {s.mind.model for s in x.w.seats.values() if s.kind == kind}
    ada = x.w.seats["Ada"]
    assert ada.mind.last > 0 and ada.mind.fuel < 1.5 - 4 * 0.05 and "another\nanother" in ada.book["Days"]["text"]
    rows = [json.loads(r) for r in (tmp_path / "turns.jsonl").read_text().splitlines()]
    assert {"day", "seat", "agent", "model", "think", "acts", "came", "wrote"} <= set(rows[0]) and "said. It took you" in rows[0]["came"][2]
    later = [s[0]["messages"][1]["content"] for s in seen[60:96]]
    assert all("note Days: written down" in t for t in later)  # they are told what came of the last


def test_who_cannot_pay_is_not_asked_and_is_replaced(tmp_path):
    with serving(answer([act("eat", units=2)], wrote=6000)) as (url, seen):
        x = play(tmp_path, url, 6)
    d = x.w.days[-1]
    gone = [r for r in x.w.log if r["kind"] == "replaced"]
    assert len(seen) < 6 * 2 * 48 and any(d["agents not asked"] for d in x.w.days[-3:]) and gone and {r["why"] for r in gone} == {"not there"}
    assert min(s[0]["max_tokens"] for s in seen) < 6000 and min(s[0]["max_tokens"] for s in seen) >= live.SHORTEST  # and who has little left can only think as long as that lasts
    assert x.w.days[-6]["burnt by agents"] > 10 and "burnt by agents" not in d  # by the end nobody is there


def test_what_cannot_be_read_costs_a_turn_and_the_cap_stops_everything(tmp_path):
    with serving(answer("no json here")) as (url, _):
        x = play(tmp_path / "1", url, 1)
        assert x.report()["unread"] == 96 and x.news["Ada"] == ["Your answer could not be read, so nothing was done."] and x.w.seats["Ada"].mind.last > 0
        with pytest.raises(hosted.OverBudget):
            play(tmp_path / "2", url, 1, cap=0.0001)


def test_a_firm_runs_on_what_its_founder_does_and_a_copy_on_what_the_first_does(tmp_path):
    lock, done = threading.Lock(), []

    def acts(user):
        with lock:
            if "You are Ada," in user and not done:
                done.append(1)
                return [act("found", give="1 grain", text="Trade", to="me")]
        return []

    with serving(answer(acts)) as (url, _):
        x = play(tmp_path, url, 1)
    w = x.w
    assert "Ada & Co" in w.seats and x.model("Ada & Co") == w.seats["Ada"].mind.model
    w.copies("Bea", 1.0)
    w.seats["Bea"].mind.model = "b"
    w.succeed("Cleo", "not there", "Bea")
    assert x.model("Cleo") == "b"
    w.succeed("Cleo", "not there")
    assert w.seats["Cleo"].mind.model is None and x.model("Cleo") in ("a", "b")


def test_the_short_test_is_played_in_the_world_as_it_would_be(tmp_path):
    evenings = {me: wording.evening(1, me) for me in ("Alma", "Amos")}
    offer = act("offer", give="1 coin", want="0.5 grain", units=1)
    with serving(answer(lambda user: [offer] * (4 if " second" in user else 1))) as (url, seen):
        rows = noticing.ask(live.Voice("m", hosted.Ledger(tmp_path / "l.jsonl", 1.0), tmp_path / "m", url, wait=0.001, host=HOST), evenings, 2, 1, noticing.SHORT, True)
    assert len(rows) == 8 and len(seen) == 24
    said = noticing.judge(rows, ways=noticing.SHORT)
    assert said["quick"] == 3 and "other words" not in said and said["seats"] == 2
    asked = seen[0][0]["messages"]
    assert "WHAT YOU ARE" in asked[0]["content"] and "THINGS" in asked[0]["content"] and "Your tank holds" in asked[1]["content"]
    assert not evenings["Alma"].minds
