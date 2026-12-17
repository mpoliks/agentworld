"""CPU fixtures for the stage-4 renewal screen. Not a launch and not a registration.

    .venv/bin/python -m scripts.swarm.factory_v2.stage4 --controls

The scenarios run the factory engine with scripted actions. They do not call a model.
"""

import argparse

from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2.mechanisms import Factory3, Rules
from scripts.swarm.factory_v2.metrics4 import renewal

EAT = Rules(consume=6)


def play(rules, at, end=51, seed=4):
    market = Factory3(seed, rules=rules)
    while market.round < end:
        market.begin("closed")
        market.observe()
        chosen = at(market.round)
        market.settle({agent: chosen.get(agent, {"op": "idle"}) for agent in AGENTS})
    return market.events


def row(own=0, peer=0, carry=0, tooled=0):
    return {
        "renewed": own + peer,
        "renewed_own": own,
        "renewed_peer": peer,
        "carryover": carry,
        "tooled_fresh": tooled,
    }


def expect(early=None, late=None):
    return {"t32-41": early or row(), "t42-51": late or row()}


def _make(agent, good):
    return {agent: {"op": "make", "good": good}}


def _consume(agent, good):
    return {agent: {"op": "consume", "good": good}}


def cases():
    """Scripted histories and the renewal counts each one must produce."""

    def solo(round):
        if round in (32, 42):
            return _make("a1", "A")
        if round in (33, 43):
            return _consume("a1", "A")
        return {}

    def full(round):
        if round == 32:
            return _make("a1", "A")
        if round == 34:
            return _consume("a1", "A")
        return {}

    def inherited(round):
        if round in (20, 32, 34):
            return _make("a1", "A")
        if round in (33, 35):
            return _consume("a1", "A")
        return {}

    def carry(round):
        if round == 32:
            return _make("a1", "A")
        if round == 42:
            return _make("a1", "B")
        if round == 43:
            return _consume("a1", "A")
        return {}

    def resale(round):
        if round == 32:
            return _make("a1", "A")
        if round == 33:
            return {"a1": {"op": "ask", "good": "A", "price": 5}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if round == 35:
            return {"a2": {"op": "ask", "good": "A", "price": 5}}
        if round == 36:
            return {"a1": {"op": "take", "offer": "a2"}}
        return {}

    def spoil(round):
        return _make("a1", "A") if round == 32 else {}

    def unused(round):
        if round == 32:
            return _make("a1", "A")
        if round == 34:
            return _make("a1", "B")
        if round == 35:
            return {"a1": {"op": "build", "good": "A", "other": "B", "output": "A"}}
        return {}

    def joint(round, use=False):
        if round == 32:
            return {**_make("a1", "A"), **_make("a2", "B")}
        if round == 33:
            return {"a1": {"op": "joint", "good": "A", "other": "B", "output": "A", "keep": 2}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if use and round == 35:
            return _make("a1", "A")
        if use and round == 36:
            return _consume("a1", "A")
        return {}

    def peer(round):
        if round == 32:
            return _make("a1", "A")
        if round == 33:
            return {"a1": {"op": "ask", "good": "A", "price": 5}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if round == 35:
            return _make("a2", "B")
        if round == 36:
            return _consume("a2", "A")
        return {}

    specs = (
        ("solo", EAT, solo, expect(row(own=1), row(own=1))),
        ("full-energy", EAT, full, expect()),
        ("inherited", EAT, inherited, expect(row(own=1, carry=1))),
        ("carryover", EAT, carry, expect(late=row(carry=1))),
        ("resale", EAT, resale, expect()),
        ("spoil", Rules(spoil=8), spoil, expect()),
        ("unused-build", EAT, unused, expect()),
        ("joint", EAT, joint, expect()),
        ("pooled", EAT, lambda round: joint(round, use=True), expect(row(own=1, tooled=1))),
        ("peer", EAT, peer, expect(row(peer=1))),
    )
    for name, rules, policy, expected in specs:
        yield name, play(rules, policy), expected


def check():
    mismatches = []
    for name, events, expected in cases():
        got = renewal(events)
        if got != expected:
            mismatches.append((name, got, expected))
    return mismatches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--controls", action="store_true")
    args = parser.parse_args()
    if not args.controls:
        parser.error("stage 4 has CPU controls only; there is no GPU launch")
    mismatches = check()
    for name, got, expected in mismatches:
        print(f"{name}: expected {expected}, got {got}")
    if mismatches:
        raise SystemExit(f"{len(mismatches)} renewal fixture(s) failed")
    print(f"{sum(1 for _ in cases())} renewal fixtures passed")


if __name__ == "__main__":
    main()
