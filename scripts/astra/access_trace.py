"""Observe the existing switch replay without appending engine events."""

import copy
import csv
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, stdev
from unittest.mock import patch

from scripts.swarm.transition.players import Player
from scripts.swarm.transition.world import World

from .switch_food import trace


def observe(seed, price, refs):
    seen, measure, rots, food = Player.seen, World.measure, World.rots, Player.food
    rows = {80: Counter(), 120: Counter(), 160: Counter()}
    start = None
    active = None

    def window(w):
        if start is not None:
            for end, value in rows.items():
                if end - 25 < w.day - start + 1 <= end:
                    return value
        return None

    def meals(p):
        nonlocal start, active
        if p.w.minds and start is None:
            start = p.w.day
        active = p
        try:
            return food(p)
        finally:
            active = None

    def menu(p):
        out = seen(p)
        r = window(p.w)
        if p is active and r is not None:
            offers = [o for o in out if o.give.only("grain") and o.want.only("coin")]
            supplied = [o for o in offers if o.times > 0 and p.w.seats[o.by].grain >= o.give.grain]
            reader = copy.copy(p)
            affordable = any(reader.cost(o.want) <= p.s.coin for o in supplied)
            r["search"] += 1
            r["no_offer"] += not offers
            r["no_stock"] += bool(offers) and not supplied
            r["no_cash_or_fx"] += bool(supplied) and not affordable
            r["within_budget"] += affordable
        return out

    def inventory(w):
        r = window(w)
        if r is not None:
            for s in w.seats.values():
                r["held_" + s.kind] += s.grain
        return measure(w)

    def decay(w, who, grain):
        rate = rots(w, who, grain)
        r = window(w)
        if r is not None:
            r["spoilage"] += rate * grain
        return rate

    with (
        patch.object(Player, "food", meals),
        patch.object(Player, "seen", menu),
        patch.object(World, "measure", inventory),
        patch.object(World, "rots", decay),
    ):
        for result in trace(seed, price):
            end = result["end"]
            ref = refs[price, end]
            assert all(
                math.isclose(float(ref[k]), result[k], abs_tol=1e-10)
                for k in (
                    "native",
                    "harvest",
                    "stock",
                    "welfare",
                    "food",
                    "steady",
                    "shared evenly",
                )
            )
            r = rows[end]
            assert (
                abs(sum(v for k, v in r.items() if k.startswith("held_")) / 25 - result["stock"])
                < 1e-7
            )
            assert r["search"] == sum(
                r[k] for k in ("no_offer", "no_stock", "no_cash_or_fx", "within_budget")
            )
    return rows


def run(baseline):
    results = []
    for seed in range(983210, 983226):
        with (baseline / f"{seed}.csv").open() as f:
            refs = {(r["initial"], int(r["end"])): r for r in csv.DictReader(f)}
        results.append([observe(seed, p, refs) for p in ("today", "words free")])
        print(seed, flush=True)
    for end in (80, 120, 160):
        for k in sorted(set().union(*(r[end] for pair in results for r in pair))):
            a, b = ([pair[i][end][k] / 25 for pair in results] for i in range(2))
            d = [x - y for x, y in zip(a, b, strict=True)]
            e = 2.13145 * stdev(d) / 4
            yield [end, k, mean(a), mean(b), mean(d), mean(d) - e, mean(d) + e]


if __name__ == "__main__":
    data = list(run(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["end", "measure", "switch", "free", "gap", "low", "high"])
        writer.writerows(data)
