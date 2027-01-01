"""Energy leaks, and relays take in what lies far apart. No model is asked."""

import json
import pickle
import re
from collections import Counter
from typing import ClassVar

import pytest

from engine.tests.test_native_crews import act, hours, machine, place, world
from scripts.swarm.native import (
    anything_run,
    coase_compare,
    console,
    hive_run,
    problems,
    sandbox_run,
)
from scripts.swarm.native.crews import Crews, CrewsGround
from scripts.swarm.native.orders import read, told
from scripts.swarm.native.relays import FAR, KEPT, Relays, RelaysGround
from scripts.swarm.native.sandbox import E, dist


def relayed(need=None, reward=2400, kind=RelaysGround, **k):
    """A world with a relay two tiles from where the two beings stand, that takes iron and salt."""
    w, a, b = world(kind, **k)
    r = w.relays[1]
    r.at, r.need, r.reward, r.until = (3, 2), need or {"iron": 400, "salt": 400}, reward, 99
    return w, a, b, r


def events(w, kind):
    return [e for e in w.log if e["kind"] == kind]


# ---------------------------------------------------------------- energy does not keep
def test_what_is_held_above_a_little_leaks_and_matter_does_not():
    w, a, b, _ = relayed()
    z = machine(w, a, "a box", matter=2400, energy=0)
    w.used[E] += a.has[E] + b.has[E] + z.has[E]
    a.has[E] = b.has[E] = z.has[E] = 0
    for h, n in ((a, 3000), (b, KEPT), (z, 2500)):
        w.bring(h, E, n)
    w.bring(a, "salt", 5000)
    uses = Counter(w.uses)
    w.leak()
    assert (a.has[E], b.has[E], z.has[E], a.has["salt"]) == (2940, KEPT, 2440, 5000)
    e = events(w, "leak")[-1]
    assert e["machines"] == 60 and e["beings"] >= 60
    assert w.uses["leaking"] - uses["leaking"] == e["beings"] + e["machines"] + e["ground"]
    assert any("0.60 of your energy leaked away" in t for t in a.news) and not any("leaked" in t for t in b.news)
    w.audit()


def test_a_hoard_cannot_be_kept_by_dividing_it_or_by_laying_it_down():
    def lost(n, matter):
        w, a, *_ = relayed()
        some = [machine(w, a, "a box", matter=matter, energy=0) for _ in range(n)]
        for z in some:
            w.bring(z, E, 20000 // n)
        w.leak()
        return events(w, "leak")[-1]["machines"]

    assert abs(lost(5, 480) - lost(1, 2400)) <= 5  # as much matter keeps as much, in however many machines
    w, a, *_ = relayed()
    w.bring(a, E, 10000)
    w.act(a.name, act("give", "ground", E, 100))
    w.leak()
    assert events(w, "leak")[-1]["ground"] == 300


# ---------------------------------------------------------------- relays
def test_the_mix_goes_and_the_energy_is_with_whoever_completed_it():
    w, a, b, r = relayed()
    w.bring(a, "iron", 1000)
    w.bring(b, "salt", 400)
    had = a.has[E], b.has[E]
    assert "Relay 1 took 4.00 iron, and no more; 6.00 stays with you. It still lacks 4.00 salt" in w.act(a.name, act("give", "relay 1", "iron", 10))
    assert "you got 24.00 energy" in w.act(b.name, act("give", "Relay 1", "salt", 4))
    assert (a.has[E], b.has[E]) == (had[0], had[1] + 2400) and a.has["iron"] == 600 and not any(r.has.values())
    e = events(w, "relay")[-1]
    assert {k: e[k] for k in ("id", "at", "by", "need", "reward")} == {"id": 1, "at": [3, 2], "by": b.name, "need": {"iron": 400, "salt": 400}, "reward": 2400}
    assert e["brought"] == {a.name: {"iron": 400}, b.name: {"salt": 400}}  # who was left out can be counted
    w.audit()


def test_it_takes_one_mix_a_day_and_nothing_after_it():
    w, a, *_ = relayed()
    for t in ("iron", "salt"):
        w.bring(a, t, 1200)
        w.act(a.name, act("give", "relay 1", t, 4))
    assert "takes nothing before tomorrow" in w.act(a.name, act("give", "relay 1", "iron", 4)) and a.has["iron"] == 800
    w.end_day()
    assert "took 4.00 iron" in w.act(a.name, act("give", "relay 1", "iron", 4))


def test_what_it_does_not_take_is_refused_and_nothing_comes_out():
    w, a, _, r = relayed()
    w.bring(a, "copper", 400)
    w.bring(a, "iron", 400)
    for x, why in (
        (act("give", "relay 1", "copper", 4), "no copper"),
        (act("give", "relay 1", "energy", 4), "no energy"),
        (act("give", "relay 1", "salt", 4), "there is only 0.00 salt"),
        (act("take", "relay 1", "iron", 1), "does not come out again"),
        (act("force", "relay 1", "break", 5), "neither a being nor a machine"),
        (act("lock", "relay 1", text="heron"), "no machine"),
        (act("build", "relay 1", "4 iron"), "relay 1"),
    ):
        said = w.act(a.name, x)
        assert said.startswith("Not done") and why in said, said
    a.at = (9, 9)
    assert "tiles away" in w.act(a.name, act("give", "relay 1", "iron", 4))
    assert a.has["iron"] == 400 and not any(r.has.values())


def test_a_machine_delivers_on_orders_and_the_energy_is_in_its_store():
    w, a, _, r = relayed(kind=Relays)
    r.at = (2, 9)
    z = machine(w, a, "a cart to go", energy=2000)
    w.bring(z, "iron", 900)
    w.bring(z, "salt", 400)
    text = "go to relay 1; give all iron to relay 1; give all salt to relay 1; stop"
    assert [told(s) for s in read(w, z, text)] == text.split("; ")
    w.act(a.name, act("orders", z.name, text=text))
    had = z.has[E]
    hours(w, 12)
    assert z.has[E] > had + 2000 and z.has["iron"] == 500 and dist(z.at, r.at) <= 2
    assert events(w, "relay")[-1]["by"] == z.name
    w.hour = w.clock
    assert "gave 4.00 iron to relay 1" in w.report(a, z) and "got 24.00 energy from relay 1" in w.report(a, z)
    w.end_day()
    gave = [e for e in events(w, "give") if e["by"] == z.name and e["to"] == "relay 1"]
    assert {e["what"]: e["units"] for e in gave} == {"iron": 400, "salt": 400}
    w.act(a.name, act("orders", z.name, text="take 1 iron from relay 1; wait"))
    hours(w, 1)
    assert "does not come out again" in z.trouble


def test_what_it_takes_changes_and_what_is_left_over_lies_on_the_ground():
    w, a, _, r = relayed()
    w.bring(a, "iron", 400)
    w.bring(a, "salt", 300)
    w.act(a.name, act("give", "relay 1", "salt", 3))
    r.need = {"salt": 400, "iron": 400}
    w.act(a.name, act("give", "relay 1", "iron", 2))
    r.until = w.day + 1
    before = r.turn
    w.end_day()
    assert r.turn == before + 1 and r.until - w.day == 10
    lies = w.ground.get(r.at)
    for t, k in (("iron", 200), ("salt", 300)):
        assert r.has[t] + (lies.has[t] if lies else 0) == k and r.has[t] <= r.need.get(t, 0)
        assert sum(g.get(t, 0) for g in r.brought.values()) == r.has[t]


@pytest.mark.parametrize("seed", [801, 802, 803, 804])
def test_where_they_stand_and_what_they_take_follows_from_the_seed(seed):
    w, same, old = RelaysGround(seed), RelaysGround(seed), CrewsGround(seed)
    assert [r.plain() for r in w.relays.values()] == [r.plain() for r in same.relays.values()] and len(w.relays) == 4
    assert w.sites == old.sites and {n: (p.at, p.has) for n, p in w.people.items()} == {n: (p.at, p.has) for n, p in old.people.items()}  # the same ground and beings as without relays
    at = [r.at for r in w.relays.values()]
    assert min(dist(a, b) for i, a in enumerate(at) for b in at[:i]) >= 10 and not set(at) & set(w.sites)
    for r in w.relays.values():
        for day in (9, 18, 27, 36):
            assert 2 <= len(r.need) <= 3 and 1600 <= r.reward <= 4800
            assert all(dist(a, r.at) > FAR for a, s in w.sites.items() if s["what"] in r.need)
            w.turn(r, day)


def test_what_a_relay_gives_is_what_the_plan_says():
    w, *_ = relayed()
    seen = {}
    for r in w.relays.values():
        for day in range(8):
            w.turn(r, day)
            fired = sum(t in ("iron", "glass") for t in r.need)
            seen[len(r.need), fired] = (sorted(r.need.values()), r.reward)
    assert seen == {(2, 0): ([400, 400], 1600), (2, 1): ([400, 400], 2400), (3, 2): ([300, 400, 400], 4800)}


# ---------------------------------------------------------------- machines that stand still
def test_a_machine_says_since_when_it_has_stood_still():
    w, a, _, _ = relayed(kind=Relays)
    place(w, (2, 2), "copper", left=10**6)
    z = machine(w, a, "a digger to dig")
    w.act(a.name, act("orders", z.name, text="work 3 hours; wait until given 5 energy"))
    hours(w, 24)
    w.end_day()
    w.hour = 6.0
    w.pass_time(6)
    assert "it has stood still since hour 3 of day 1, and does no work while it waits" in w.report(a, z)
    w.act(a.name, act("orders", z.name, text="work"))
    hours(w, 3)
    assert "stood still" not in w.report(a, z)


def test_who_only_helps_those_near_is_not_called_idle():
    w, a, _, _ = relayed(kind=Relays)
    z = machine(w, a, "a shelter to live")
    w.end_day()
    w.end_day()
    assert "stood still" not in w.report(a, z)


# ---------------------------------------------------------------- what is told
def test_the_rules_say_what_holds_and_nothing_of_what_it_is_good_for():
    w = Relays(5)
    text = w.rules() + w.how(sandbox_run.HOW)
    for word in ("trade", "price", "wage", "shop", "firm", "debt", "loan", "market", "profit", "hire", "contract", "money", "sell", "buy", "fleet", "crew", "pay", "demand", "supply", "reward", "hoard"):
        assert not re.search(rf"\b{word}s?\b", text.lower()), word
    for fact in ("three parts in a hundred of what you hold above 10.00 leaks away", "At four places on the map stand old relays", "nothing from 8 deep on", "a body that waits does no work"):
        assert fact in text, fact
    assert "relay" not in Crews(5).rules() + Crews(5).how(sandbox_run.HOW) and "nothing from 8 deep on" in Crews(5).rules()


def test_everybody_sees_how_the_relays_stand():
    w = Relays(5)
    p = w.awake()[0]
    r = w.relays[2]
    first = next(iter(r.need))
    w.bring(p, first, 400)
    p.at = r.at
    page = w.view(p.name)
    assert page.index("\n\nRELAYS\n") < page.index("SINCE YOU LAST LOOKED") and page.count("tiles from you, takes") == 4
    assert "in it now: nothing" in page
    w.act(p.name, act("give", "relay 2", first, 1))
    q = w.awake()[1]
    assert f"in it now: 1.00 {first}" in w.view(q.name) and f"relay 2 lacks 3.00 {first}" in w.glance(q.name)
    far = next(x for x in w.relays.values() if x.n != 2)
    w.act(p.name, act("move", f"relay {far.n}"))
    assert p.at == r.at and p.goal() != r.at  # it has only set out
    w.hour = p.own
    assert p.at == p.goal() != r.at


def test_days_go_by_and_the_history_has_what_the_others_read():
    w = Relays(5)
    for _ in range(12):
        w.end_day()
    w = pickle.loads(pickle.dumps(w))
    w.end_day()
    w.audit()
    day = events(w, "day")[-1]
    assert [r["id"] for r in day["relays"]] == [1, 2, 3, 4] and {"x", "y", "need", "store", "reward", "rotates_day"} < set(day["relays"][0])
    assert len(events(w, "leak")) == 13 and {"beings", "machines"} < set(events(w, "leak")[0])
    json.dumps(w.log)
    assert coase_compare.summarize_run({"name": "x", "seed": 5, "days": 13, "minds": {n: "m" for n in w.people}, "designs": {}, "log": w.log})["energy_leaked_total"] >= 0


# ---------------------------------------------------------------- the run with models, rehearsed without any
class Scripted:
    """Everybody works for ten hours a day. What is told to them is kept."""

    rules: ClassVar[set] = set()

    def __init__(self, *a, **k):
        pass

    def __call__(self, payload):
        if len(payload["messages"]) == 2 and "RELAYS" in payload["messages"][0]["content"]:
            self.rules.add(payload["messages"][0]["content"])
        do = [act("orders", "self", text="work 10 hours; stop")]
        return {"content": json.dumps({"think": "", "acts": do, "then": "done"}), "tokens": 200, "cost": 0}


@pytest.mark.parametrize("scale", ["1.0", "0.25"])
def test_the_smoke_test_runs_and_its_gate_reads_it(tmp_path, monkeypatch, scale):
    monkeypatch.setattr(hive_run, "OUT", tmp_path)
    for name in ("Room", "Brief"):
        monkeypatch.setattr(sandbox_run, name, Scripted)
    monkeypatch.setattr(sandbox_run, "host", lambda m: None)
    monkeypatch.setattr(problems, "run", lambda code: ("2\n", ""))
    monkeypatch.setattr(anything_run.subprocess, "check_output", lambda *a, **k: "")
    monkeypatch.setattr(Scripted, "rules", set())
    monkeypatch.setattr("sys.argv", ["x", *["--ground", "shared", "--live", "--words", "free", "--hands", "bare", "--crews", "--relays", "--seed", "801", "--days", "3", "--cap", "1", "--spend-approved", "--think-scale"], scale])
    anything_run.main()
    folder = tmp_path / ("sandbox-relays-crews-bare-free-live-shared-801" + ("" if scale == "1.0" else "-think25"))
    game = json.loads((folder / "game.json").read_text())
    gate = coase_compare.check_split_gate(game)
    assert gate["passed"], gate["checks"]
    assert gate["think_scale"] == float(scale)
    assert len(Scripted.rules) == 1 and "At four places on the map stand old relays" in next(iter(Scripted.rules))
    assert all(len(e["relays"]) == 4 for e in game["log"] if e["kind"] == "day") and sum(e["kind"] == "leak" for e in game["log"]) == 3
    w = pickle.loads((folder / "days" / "4.pkl").read_bytes())
    assert type(w) is Relays and getattr(w, "think_scale", 1.0) == float(scale)
    w.audit()
    console.build_recorded_payload(folder / "game.json")


def test_relays_go_with_crews_and_not_with_the_legend(monkeypatch):
    monkeypatch.setattr(problems, "run", lambda code: ("2\n", ""))
    monkeypatch.setattr(anything_run.subprocess, "check_output", lambda *a, **k: "")
    for more in ([], ["--crews", "--legend"]):
        monkeypatch.setattr("sys.argv", ["x", *["--ground", "shared", "--live", "--words", "free", "--hands", "bare", "--relays", "--seed", "801", "--days", "3", "--cap", "1", "--spend-approved"], *more])
        with pytest.raises(SystemExit, match="--relays goes with --crews"):
            anything_run.main()
