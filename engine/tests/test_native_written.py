"""Marks can be put on anything solid, and stay; a small machine does a small part of the work; a word opens a lock however it is spaced."""

import json
import pickle

from engine.tests.test_native_anything import Builder, build
from scripts.swarm.native import anything_counts, handover, sandbox_run, whole_record
from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import written as W
from scripts.swarm.native.sandbox import BODY, E


def world(seed=3, people=20):
    w = W.Written(seed, people=people, first=False)
    a, b, c = w.awake()[:3]
    for t in (*w.matter, E):
        w.made[t] += 40000 - a.has[t]
        a.has[t] = 40000
    a.habit = W.Anything(1, people=5, first=False).awake()[0].has.__class__({"building": 25})
    b.at = a.at
    c.at = (a.at[0] + 9, a.at[1]) if a.at[0] + 9 < w.size else (a.at[0] - 9, a.at[1])
    w.programs.clear()
    return w, a, b, c


def do(w, p, act, **x):
    return w.act(p.name, {"do": act, "to": "", "what": "", "units": 0, "text": "", **x})


def test_what_is_written_stays_and_is_read_by_who_can_reach_it():
    w, a, b, c = world()
    assert "writing 1, of clay, which you hold" in do(w, a, "write", to="new", what="1 clay", text="Bo gave me 5 salt.")
    assert "it begins" in w.view(a.name) and "writing 1" not in w.view(b.name)
    assert f"{a.name} holds writing 1" in do(w, b, "read", to="writing 1")
    assert "holds writing 1 now" in do(w, a, "give", to=b.name, what="writing 1")
    assert "handed you writing 1" in w.view(b.name)
    do(w, b, "write", to="writing 1", text="Paid.")
    assert do(w, b, "read", to="writing 1").endswith(f"In {a.name}'s hand: Bo gave me 5 salt.\nIn {b.name}'s hand: Paid.")
    do(w, b, "give", to="ground", what="writing 1")
    assert "Writings: writing 1 at" in w.view(a.name) and "writing 1" not in w.view(c.name)
    assert "more than 2 tiles away" in do(w, c, "read", to="writing 1")
    assert "You hold" in do(w, a, "pick up", what="writing 1") and "no more" in do(w, a, "remove", to="writing 1")
    assert "there is no writing 1" in do(w, a, "read", to="writing 1")
    w.audit()


def test_writing_takes_matter_and_has_an_end():
    w, a, b, _ = world()
    b.has["clay"] = 0
    assert "takes 1.00 of some matter" in do(w, b, "write", to="new", what="clay", text="x")
    before = a.has["stone"]
    do(w, a, "write", to="new", what="3 stone", text="y" * 1200)
    assert before - a.has["stone"] == 100
    assert "room for only 800" in do(w, a, "write", to="writing 1", text="z" * 900)
    assert "Not done" in do(w, a, "write", to="new", what="energy", text="x") and "Not done" in do(w, a, "write", to="new", what="clay")
    w.audit()


def test_the_outside_of_a_locked_machine_can_be_read():
    w, a, b, _ = world()
    build(w, a, "wind sails", "24 stone")
    do(w, a, "lock", to="program 1", text="harbour 15")
    do(w, a, "write", to="program 1", text="Salt wanted, 2 energy each.")
    assert 'on its outside is written "Salt wanted' in w.view(b.name)
    said = do(w, b, "read", to="program 1")
    assert "is locked. On its outside" in said and "Salt wanted" in said
    assert "not the word" in do(w, b, "open", to="program 1", text="harbour 16")
    assert "open to you" in do(w, b, "open", to="program 1", text="Harbour15")
    w.audit()


def test_a_small_machine_does_a_small_part():
    got = {}
    for n in (6, 12, 24, 36):
        w, a, _, _ = world()
        build(w, a, "wind sails", f"{n} stone")
        z = w.programs[1]
        assert z.pieces() == f"{n / 24:.2f}" and f"{n / 24:.2f} pieces of work a night" in w.view(a.name)
        w.end_day()
        got[n] = sum(e["got"] for e in w.log if e["kind"] == "gather" and e.get("source"))
        w.audit()
    assert abs(got[6] * 2 - got[12]) <= 2 and abs(got[12] * 2 - got[24]) <= 2 and abs(got[12] * 3 - got[36]) <= 3
    w, a, _, _ = world()
    build(w, a, "fire in a furnace", "12 clay")
    for t, n in (("ore", 900), ("coal", 400)):
        w.pass_on(a, w.programs[1], t, n)
    w.end_day()
    assert w.programs[1].has["ore"] == 450 and w.programs[1].has["iron"] == round(450 * W.YIELD * 0.7) and sum(w.programs[1].body.values()) < BODY // 2
    w.audit()


def test_writings_lie_where_their_holder_died():
    w, a, _, _ = world()
    do(w, a, "write", to="new", what="clay", text="My own.")
    a.has[E], w.used[E], a.memory = 0, w.used[E] + a.has[E], ""
    for _ in range(6):
        w.end_day()
    assert a.gone == "died" and w.writings[1].at == tuple(a.at) and w.writings[1].holder is None


class Scribe(Builder):
    def __call__(self, payload):
        if payload["seed"].startswith("engineer"):
            return super().__call__(payload)
        act = lambda do, to="", what="", units=0, text="": {"do": do, "to": to, "what": what, "units": units, "text": text}
        acts = [act("gather", units=2), act("write", "new", "clay, stone, coal, ore, sand, copper, fibre", 0, "I owe Usk 3 clay."), act("read", "writing 1"), act("say", "all", text="You owe me 3 clay, Usk.")]
        return {"content": json.dumps({"think": "I write.", "acts": acts, "more": False}), "tokens": 200, "cost": 0}


def test_a_run_with_writing_can_stop_go_on_and_be_counted(tmp_path, monkeypatch):
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scribe)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(sandbox_run, "WAIT", 0)
    more = {"people": 50, "seed": 1401, "panel": handover.PANEL, "judge": handover.JUDGE, "cap": 1, "deal": handover.seats(1401, False), "whole": 1, "world": W.Written}
    ended = {}
    for way, stops in (("in one go", (3,)), ("in two", (1, 3))):
        monkeypatch.setattr(hr, "OUT", tmp_path / way)
        for days in stops:
            sandbox_run.play("written", days=days, **more)
        folder = tmp_path / way / "sandbox-written"
        w = pickle.loads((folder / "days" / "4.pkl").read_bytes())
        w.audit()
        ended[way] = [(r.n, r.stuff, r.lines, r.holder, r.at) for r in w.writings.values()]
    assert ended["in one go"] == ended["in two"] and len(w.writings) >= 14
    got = anything_counts.count(json.loads((folder / "game.json").read_text()), w)
    assert got["5 pieces of writing"] == len(w.writings) and got["5 read by another than who wrote"] >= 0
    assert any("Usk" in k and wrote for k, (_, _, wrote) in anything_counts.debts(w).items())
    assert whole_record


class Dreamer(Scribe):
    """One being's answers are cut off: on day 2 once, on day 3 every time."""

    asked = []  # noqa: RUF012

    def __call__(self, payload):
        day, who = payload["seed"].split(":")[1:4:2] if payload["seed"].count(":") >= 3 else ("", "")
        if who == "Nero" and day in ("2", "3"):
            Dreamer.asked.append((payload["seed"], payload["messages"][-1]["content"]))
            if day == "3" or payload["seed"].count(":") == 3:
                return {"content": "", "tokens": 8000, "cost": 0, "finish": "length"}
        if who == "Nero" and day == "4":
            Dreamer.asked.append((payload["seed"], payload["messages"][-1]["content"]))
        return super().__call__(payload)


def test_what_was_told_is_not_lost_when_an_answer_is_cut_off(tmp_path, monkeypatch):
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Dreamer)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(hr, "OUT", tmp_path)
    more = {"people": 50, "seed": 1401, "panel": handover.PANEL, "judge": handover.JUDGE, "cap": 1, "deal": handover.seats(1401, False), "whole": 1, "world": W.Written}
    folder = tmp_path / "sandbox-cut"
    sandbox_run.play("cut", days=2, **more)
    w = pickle.loads((folder / "days" / "3.pkl").read_bytes())
    w.tell(w.people["Nero"], "Usk gave you 9.00 clay. All is paid.")
    (folder / "days" / "3.pkl").write_bytes(pickle.dumps(w))
    sandbox_run.play("cut", days=4, **more)
    looks = [(e["day"], e["read"]) for e in json.loads((folder / "game.json").read_text())["log"] if e["kind"] == "look" and e["by"] == "Nero"]
    assert looks == [(1, True), (2, True), (3, False), (4, True)]
    seeds = [s for s, _ in Dreamer.asked]
    assert [s.split(":")[1] for s in seeds] == ["2", "2", "3", "3", "3", "4"] and len(set(seeds)) == 6
    assert "All is paid" in Dreamer.asked[2][1]
    last = Dreamer.asked[-1][1]
    assert "All is paid" in last and "You were lost in thought on day 3" in last
