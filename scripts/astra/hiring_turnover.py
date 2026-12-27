"""Successors share roles and shocks with their controls, never private records."""

import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from scripts.astra.hiring_retry import base, game, order_for, run, schedule

START = 1060000
T = 160
RULES = ("continuous", "overlap", "synchronous")
ROLES = (game.BUYER, *game.HELPERS)


@dataclass
class Participant:
    role: str
    generation: int = 0
    entered: int = 1
    successes: Counter = field(default_factory=Counter)
    observations: Counter = field(default_factory=Counter)


def arrivals(i, rule):
    if rule == "continuous":
        return {}
    if rule == "synchronous":
        return {t: ROLES for t in (61, 101, 141)}
    if rule != "overlap":
        raise ValueError(rule)
    roles = list(ROLES)
    random.Random(f"h6:turnover:roles:{i}").shuffle(roles)
    return {t: (roles[j % 4],) for j, t in enumerate(range(31, T + 1, 10))}


def step(i, head, people, seed, forced, simulate):
    buyer = people[game.BUYER]
    order = order_for(i, "turnover", buyer.generation)
    style = "one" if forced else base.strategy(order, buyer.successes, buyer.observations, seed)
    helpers = [people[h] for h in game.HELPERS]
    prior = tuple(
        tuple(getattr(p, k)[style] for p in helpers) for k in ("successes", "observations")
    )
    row, (wins, bids) = simulate(head, seed, style, prior)
    buyer.successes[style] += row["buyer"]
    buyer.observations[style] += 1
    for p, w, n in zip(helpers, wins, bids, strict=True):
        if n:
            p.successes[style] += w
            p.observations[style] += n
    return {"forced": int(forced), "targeted": int(style == "one"), **row}


def pair(i, head, rule, simulate):
    changes = arrivals(i, rule)
    dates = schedule(i, "turnover")
    paths = {a: {r: Participant(r) for r in ROLES} for a in ("free", "target")}
    merged = False
    for t in range(1, T + 1):
        for people in paths.values():
            for r in changes.get(t, ()):
                people[r] = Participant(r, people[r].generation + 1, t)
        same = paths["free"] == paths["target"]
        if (merged or (rule == "synchronous" and t >= 61)) and not same:
            raise ValueError("state diverged after convergence")
        merged = t > 20 and same
        actions = {}
        for arm, people in paths.items():
            row = step(
                i, head, people, START + T * i + t - 1, arm == "target" and t in dates, simulate
            )
            actions[arm] = row
            yield {
                "history": i,
                "head": head,
                "rule": rule,
                "arm": arm,
                "t": t,
                "same_state": int(same),
                "youngest_generation": min(p.generation for p in people.values()),
                "buyer_generation": people[game.BUYER].generation,
                **row,
            }
        if merged and (actions["free"] != actions["target"] or paths["free"] != paths["target"]):
            raise ValueError("inconsistent paired transition")


if __name__ == "__main__":
    run(Path(sys.argv[1]), RULES, pair)
