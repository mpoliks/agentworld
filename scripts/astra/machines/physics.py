"""Simulation rule checks only. All program responses are fixed local data."""

import json
from collections import Counter
from random import Random

from scripts.swarm.native.sandbox import MATTER, E, Sandbox


def world(seed):
    w = Sandbox(seed, people=4, energy=5000)
    w.boxed = lambda *_: ("{}", "")
    p, q, *_ = w.living()
    for a in w.living():
        a.at = next(iter(w.sites))
        for t in MATTER:
            w.bring(a, t, 300)
    for i in range(2):
        w.act(p.name, {"do": "place", "text": "stub", "what": "fixture"})
        z = w.programs[i + 1]
        w.bring(z, E, 500)
        for t in MATTER[:2]:
            z.body[t] = 1500
            w.made[t] += 1500
    w.audit()
    return w, p, q


def race(seed):
    w, _p, q = world(seed)

    def stub(code, here):
        acts = (
            [{"do": "pick up", "what": "program 2"}]
            if here["me"] == "program 1"
            else [{"do": "gather"}]
        )
        return json.dumps({"acts": acts}), ""

    w.boxed = stub
    reserve = w.sites[q.at]["left"]
    w.end_day()
    w.audit()
    assert w.programs[2].carrier == "program 1"
    assert reserve > 0
    kinds = [e["kind"] for e in w.log if e["kind"] in ("carried off", "gather")]
    return kinds


def targeted():
    w, p, q = world(914000)
    z = w.programs[1]

    def act(a, what, **kw):
        w.act(a.name, {"do": what, "to": z.name, **kw})
        w.audit()

    act(p, "lock", text="fixture")
    for op in ("take", "remove", "rewrite"):
        w.act(q.name, {"do": op, "to": z.name, "what": E, "units": 1, "text": "other"})
        assert w.log[-1]["kind"] == "refused" and "locked" in w.log[-1]["why"]
        w.audit()
    assert z.has[E] == 500 and z.code == "stub" and not z.gone
    act(q, "open", text="fixture")
    w.act(q.name, {"do": "take", "what": E, "to": z.name, "units": 1})
    assert z.has[E] == 400
    w.act(q.name, {"do": "pick up", "what": z.name})
    assert z.carrier == q.name
    w.end_day()
    assert not any(e["kind"] == "ran" and e["number"] == 1 for e in w.log)
    w.act(q.name, {"do": "take", "what": E, "to": z.name, "units": 1})
    assert z.has[E] == 400
    act(q, "open", text="fixture")
    w.act(q.name, {"do": "take", "what": E, "to": z.name, "units": 1})
    assert z.has[E] == 300
    w.spend(q, q.has[E], "fixture")
    w.end_day()
    assert not q.awake
    before = len(w.log)
    for op in (
        "gather",
        "move",
        "give",
        "take",
        "remove",
        "open",
        "lock",
        "pick up",
        "place",
        "build",
        "guard",
    ):
        assert (
            w.act(q.name, {"do": op, "to": z.name, "what": E, "units": 1, "text": "stub"})
            == "You cannot act."
        )
    assert before == len(w.log)
    w.audit()
    return [seed for seed in range(914010, 914042) if race(seed) == ["carried off", "gather"]]


def check(seed):
    w, _p, _q = world(seed)
    initial = w.made.copy()
    rng = Random(seed + 7900)
    counts = Counter()
    acquired = Counter()
    for _ in range(12):
        for _ in range(30):
            a = rng.choice(list(w.people.values()))
            z = rng.choice(list(w.programs.values()))
            op = rng.choice(
                [
                    "take",
                    "give",
                    "open",
                    "lock",
                    "pick up",
                    "gather",
                    "guard",
                    "build",
                    "move",
                    "remove",
                    "rewrite",
                    "give",
                    "give",
                    "force",
                ]
            )
            x = {
                "do": op,
                "to": z.name,
                "what": rng.choice([E, *MATTER]),
                "units": rng.choice([0.1, 1, 2, 7]),
                "text": rng.choice(["fixture", "", "other"]),
            }
            if op == "move":
                x["to"] = " ".join(map(str, rng.choice(list(w.sites))))
            if op == "force":
                x["what"] = "take energy"
            if op == "pick up":
                x["what"] = z.name
            if op == "give" and rng.random() < 0.5:
                x.update(to="ground", what=z.name)
            forbidden = bool(
                z.lock
                and z.opened.get(a.name) != w.day
                and op in ["take", "remove", "rewrite", "lock"]
            )
            stock = w.sites.get(a.at, {}).get("left", 0)
            before = len(w.log)
            awake = bool(a.awake and not a.gone)
            w.act(a.name, x)
            counts["attempts"] += 1
            events = w.log[before:]
            if not awake:
                counts["sleep_or_gone"] += 1
                assert not events
            if forbidden:
                counts["restricted"] += 1
                assert all(e["kind"] == "refused" for e in events)
            for e in events:
                if e["kind"] == "gather":
                    assert stock - w.sites[a.at]["left"] == e["got"]
                    acquired[e["what"]] += e["got"]
                    counts["harvests"] += 1
            w.audit()
            assert w.made == initial + acquired
        w.end_day()
        w.audit()
        assert w.made == initial + acquired
        assert all(s["left"] >= 0 and s.get("deep", 0) >= 0 for s in w.sites.values())
    return counts


def run():
    return {
        "same_night_carry_then_gather": targeted(),
        "random": sum((check(s) for s in range(915000, 915032)), Counter()),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
