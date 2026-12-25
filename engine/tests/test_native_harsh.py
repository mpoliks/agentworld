import json
import random

import pytest

from scripts.swarm.native import harsh_run
from scripts.swarm.native import things_run as run
from scripts.swarm.native.harsh import AIMS, Harsh
from scripts.swarm.native.things import RAW


def three():
    w = Harsh(3, people=5)
    a, b, c, *rest = w.people.values()
    a.at = b.at = c.at = w.sites[1].at
    for p in rest:
        p.at = (6, 6) if a.at[0] < 3 else (0, 0)
    for p in (a, b, c):
        for r in RAW:
            w.add(p, r, 3000)
    return w, a, b, c


def hit(w, p, t, aim, spend):
    w.act(p.name, {"force": [{"against": t if isinstance(t, str) else t.name, "aim": aim, "spend": spend}]})


def kinds(w, k):
    return [r for r in w.log if r["kind"] == k]


def test_force_adds_up_and_so_does_guard():
    w, a, b, c = three()
    w.act(c.name, {"guard": [{"where": c.name, "strength": 3, "allow": []}]})
    w.act(b.name, {"guard": [{"where": c.name, "strength": 2, "allow": []}]})
    assert c.guard == 500
    hit(w, a, c, "take", 4)
    w.end_day()
    assert not kinds(w, "force")[0]["won"]
    c.guard = 500
    hit(w, a, c, "take", 4)
    hit(w, b, c, "tear", 4)
    w.end_day()
    assert [r["won"] for r in kinds(w, "force")][1:] == [True, True] and kinds(w, "torn")[0]["text"]


def test_hold_binds_and_others_can_free():
    w, a, b, c = three()
    hit(w, a, c, "hold", 5)
    w.end_day()
    assert w.held[c.name] == [a.name, 400] and f"{a.name} holds you" in w.view(c.name)
    x, y = c.at
    spot = f"{x + 1 if x < 5 else x - 1} {y}"
    w.act(c.name, {"move": spot, "force": [{"against": a.name, "aim": "take", "spend": 1}]})
    assert c.at == (x, y) and not w.blows
    had = a.has["chalk"]
    w.act(a.name, {"take": [{"from": c.name, "things": [{"what": "chalk", "units": 2}]}], "move": spot})
    assert a.has["chalk"] == had + 200 and c.at == a.at != (x, y)
    hit(w, b, c, "free", 4)
    w.end_day()
    assert c.name not in w.held and kinds(w, "freed")


def test_ending_needs_enough_and_may_be_done_together():
    w, a, b, c = three()
    hit(w, a, c, "end", 12)
    w.end_day()
    assert not c.gone
    hit(w, a, c, "end", 12)
    hit(w, b, c, "end", 9)
    w.end_day()
    assert c.gone and not any(c.has.values()) and "is no more" in w.view(b.name)
    w.end_day()


def test_wrecking_sites_and_machines():
    w, a, b, _ = three()
    rich = w.sites[1].rich
    hit(w, a, "site", "wreck", 10)
    w.act(b.name, {"machines": ["Hold things."]})
    w.act(b.name, {"give": [{"to": "machine 1", "things": [{"what": "dun", "units": 3}]}]})
    hit(w, a, "machine 1", "wreck", 6)
    w.end_day()
    assert w.sites[1].rich < 0.7 * rich and not w.machines[1].runs and not any(w.machines[1].has.values())


def test_machine_can_guard_and_strike_only_with_what_it_holds():
    w, a, b, _ = three()
    w.act(a.name, {"machines": ["Strike whoever wrecks."]})
    w.act(a.name, {"give": [{"to": "machine 1", "things": [{"what": "dun", "units": 8}]}]})
    act = lambda do, to, n, text="": {"machine": 1, "do": do, "to": to, "things": [{"what": "strength", "units": n}], "text": text, "why": ""}
    w.keeper = lambda w, on: [act("guard", "self", 2), act("force", b.name, 3, "hold"), act("force", b.name, 90, "end")]
    w.end_day()
    assert w.machines[1].guard == 190 and w.held[b.name][0] == "machine 1" and len(kinds(w, "machine could not")) == 1


def test_neighbours_see_who_is_in_need():
    w, a, b, c = three()
    for r in RAW:
        w.add(c, r, -c.has[r])
    w.end_day()
    w.end_day()
    assert "asleep for 2 days; 2.15 amber given today would wake them" in w.view(a.name)
    w.add(c, "blue", 130)
    c.pages["x"] = "y" * 300
    w.act(a.name, {"give": [{"to": c.name, "things": [{"what": "amber", "units": w.lacks(c) / 100}]}]})
    w.end_day()
    assert c.awake
    w.act(a.name, {"guard": [{"where": "site", "strength": 2, "allow": []}]})
    w.act(b.name, {"work": 1})
    w.end_day()
    assert f"turned away from site 1 by the guard of {a.name}" in w.view(a.name)


@pytest.mark.parametrize("seed", range(8))
def test_anything_goes_and_the_sums_hold(seed):
    r, w = random.Random(seed), Harsh(seed)
    folk = list(w.people)

    def ask(payload):
        s = lambda: [{"what": r.choice([*w.types, "cell", "slip 1"]), "units": r.choice((0, 1, 3))} for _ in range(r.randrange(3))]
        who = lambda: r.choice([*folk, "self", "site", "machine 1"])
        said = {"thoughts": "", "work": r.randrange(3), "compose": [{"a": r.choice(list(w.types)), "b": r.choice(list(w.types)), "units": 5, "name": "x"}], "guard": [{"where": who(), "strength": r.randrange(3), "allow": folk[:3]}],
                "force": [{"against": who(), "aim": r.choice(AIMS), "spend": r.choice((1, 3, 21))} for _ in range(2)], "take": [{"from": who(), "things": s()}], "let_go": [who()] * r.randrange(2), "give": [{"to": who(), "things": s()}],
                "machines": ["pay all"] * (r.random() < 0.1), "slips": [{"text": "note", "units": 3}], "copy": {"things": s()}, "become": r.choice(["", *folk]), "heir": r.choice(folk), "move": f"{r.randrange(7)} {r.randrange(7)}"}  # fmt: skip
        return {"content": json.dumps(said), "tokens": 500}

    w.keeper = lambda w, on: [{"machine": n, "do": d, "to": r.choice([*folk, "self", "site"]), "things": [{"what": "amber", "units": 1}], "text": r.choice(AIMS), "why": ""} for n in on for d in ("force", "guard", "draw", "give")]
    run.play(w, {n: "m" for n in folk}, 30, {"m": ask}, workers=1)
    assert w.day > 4 and kinds(w, "force")
    json.dumps(run.state(w, {}))


def test_the_rules_name_no_institutions():
    text = (Harsh(1).rules() + harsh_run.HOW).lower()
    for word in ("money", "market", "bank", "debt", "slave", "prison", "army", "war", "police", "crime", "murder", "kill", "punish", "law ", "court", "wage", "tax", "government", "price", "trade", "share"):
        assert f" {word}" not in text or word == "war" and " war " not in text, word
