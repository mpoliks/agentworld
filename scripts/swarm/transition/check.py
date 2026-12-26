"""The free check: can this world end either way, before any model is asked? (docs/plans/transition.md)

    python -m scripts.swarm.transition.check            # every corner, 20 histories each, no money
"""

import argparse
import copy
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition.players import (
    DEBT,
    DIRECT,
    NONE,
    OPEN,
    PEOPLE,
    POOL,
    SPIRAL,
    TOWER,
    day,
    seat,
)
from scripts.swarm.transition.world import CHEAP, TODAY, World

PAST, LENGTH = 40, 60  # days run by stand-ins at today's costs, which everybody inherits; and days that are compared
STYLES = {"people": PEOPLE, "direct": DIRECT, "pool": POOL, "tower": TOWER, "debt": DEBT, "spiral": SPIRAL, "open": OPEN, "none": NONE}
COSTS = {"today": TODAY, "cheap": CHEAP}
MIDDLE = ("dealer", "bank")
CHEAPER, HIGHER, GONE = 0.5, 1.5, 0.5  # the middle takes at most half; the stack is at least half as high again; less than half of all claims are left


def inherited(seed):
    """The economy as it is on the day when things change: the same for every corner."""
    w = World(seed)
    players = seat(w, PEOPLE)
    for _ in range(PAST):
        day(w, players)
    w.first_kinds = set(w.common)
    return w


def branch(w, costs):
    w = copy.deepcopy(w)
    w.costs = COSTS[costs]
    return w


def measures(w, since, start):
    """start: what everybody was worth at the outset, at that day's prices."""
    rows = [d for d in w.days if d["day"] >= since]

    def total(k):
        return sum(d.get(k, 0.0) for d in rows)

    price, wage = mean(d["price"] for d in rows), mean(d["wage"] for d in rows)
    eaten = total("eaten") * price
    ends = {n: w.net(n) for n in w.seats}
    kept = sum(ends[n] - start[n] for n, s in w.seats.items() if s.kind in MIDDLE)
    fed = sum(d["ate"][n] for d in rows for n, s in w.seats.items() if s.kind in MIDDLE) * price
    earned = sum(r["earned"] for r in w.log if r["kind"] == "worked" and r["day"] >= since and w.seats[r["by"]].kind in MIDDLE)
    others = (total("hours on deals") - sum(total(f"hours on deals, {k}") for k in MIDDLE)) * wage
    harvest = total("harvested") / len(rows) * 10 * price
    return {
        "take": (kept + fed - earned) / eaten,  # what goes to the people in the middle and was not earned in the fields
        "effort": others / eaten,  # everybody else's time on deals. It falls because we made it fall, so it decides nothing
        "deal hours": total("hours on deals") / len(rows),
        "claims": mean(d["claims"] for d in rows) / harvest,  # in harvests of ten days
        "layers": mean(d["layers"] for d in rows),
        "deepest": mean(d["deepest"] for d in rows),
        "new kinds": mean(d["new kinds out"] for d in rows) / harvest,
        "harvest": total("harvested") / len(rows),
        "unpaid": mean(d["owed"] for d in rows) / harvest,
        "circulation": (total("coin moved in deals") + total("paid on contracts")) / eaten,  # all coin that moves, for each coin's worth that is eaten
        **w.welfare(since),
    }


def play(job):
    seed, style, costs = job
    w = branch(inherited(seed), costs)
    start, since = {n: w.net(n) for n in w.seats}, w.day
    players = seat(w, STYLES[style])
    for _ in range(LENGTH):
        day(w, players)
    return {"seed": seed, "style": style, "costs": costs, **measures(w, since, start)}


def income(w, who, since, start):
    """What a seat ate and what it is worth more, a day, in grain."""
    rows = [d for d in w.days if d["day"] >= since]
    return (sum(d["ate"][who] for d in rows) + (w.net(who) - start) / mean(d["price"] for d in rows)) / len(rows)


def alone(job):
    """One seat that does as others do not: does it gain by it? If piling paper on paper always paid whoever does it, or never
    did, the world would have the answer built in."""
    seed, all_others, one, who = job
    past = inherited(seed)
    out = {}
    for style in (all_others, one):
        w = branch(past, "cheap")
        start, since = w.net(who), w.day
        players = seat(w, {n: STYLES[style if n == who else all_others] for n in w.seats})
        for _ in range(LENGTH):
            day(w, players)
        out[style] = income(w, who, since, start)
    return {"seed": seed, "world": all_others, "one": one, "who": who, "gain": out[one] - out[all_others]}


def verdict(row, base):
    """By the numbers in the plan: against the same history at today's costs, run by the stand-ins. Claims are given for each
    grain harvested. A harvest that fails must not look like more claims, so what counts is how much there is of them."""
    more = row["harvest"] / base["harvest"]
    there = row["claims"] / base["claims"] * more
    if there >= HIGHER * max(1.0, more) or there >= 1 and row["layers"] >= HIGHER * base["layers"]:
        return "lift"
    if row["claims"] < GONE * base["claims"]:
        return "withered"  # no middle either, because nobody lends: not what Coase meant
    return "coasean" if row["take"] <= CHEAPER * base["take"] else "neither"


def average(rows):
    return {k: mean(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k], int | float)}


def judge(rows, repeats=(1, 3, 5, 8), draws=2000):
    """How each corner reads over all histories, and how often as many as we could pay for would read the same. One history
    says little: what the middle takes swings from one to the next by as much as half of what it is."""
    base = {r["seed"]: r for r in rows if (r["style"], r["costs"]) == ("people", "today")}
    luck = random.Random(1)
    print(f"{'':16}{'reads':10}" + "".join(f"same in {n}".rjust(12) for n in repeats) + "   welfare against today, history by history")
    for corner in dict.fromkeys((r["style"], r["costs"]) for r in rows):
        mine = {r["seed"]: r for r in rows if (r["style"], r["costs"]) == corner}
        said = verdict(average(list(mine.values())), average(list(base.values())))
        same = []
        for n in repeats:
            picks = [luck.sample(sorted(mine), n) for _ in range(draws)]
            same.append(mean(verdict(average([mine[s] for s in p]), average([base[s] for s in p])) == said for p in picks))
        gain = [r["welfare"] - base[s]["welfare"] for s, r in mine.items()]
        print(f"{', '.join(corner):16}{said:10}" + "".join(f"{x:12.0%}" for x in same) + f"   {mean(gain):+.2f} ±{stdev(gain):.2f}, better in {sum(g > 0 for g in gain)} of {len(gain)}")


def run(seeds, corners=None):
    corners = corners or [(y, c) for y in STYLES for c in COSTS]
    with ProcessPoolExecutor() as pool:
        return list(pool.map(play, [(s, y, c) for s in seeds for y, c in corners], chunksize=4))


def table(rows):
    keys = [k for k in rows[0] if k not in ("seed", "style", "costs")]
    corners = sorted({(r["style"], r["costs"]) for r in rows}, key=lambda c: (list(STYLES).index(c[0]), c[1] == "cheap"))
    print(f"{'':14}" + "".join(f"{y + ', ' + c:>16}" for y, c in corners))
    for k in keys:
        cells = []
        for c in corners:
            v = [r[k] for r in rows if (r["style"], r["costs"]) == c]
            cells.append(f"{mean(v):8.2f} ±{stdev(v) if len(v) > 1 else 0:5.2f}")
        print(f"{k:14}" + "".join(f"{x:>16}" for x in cells))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--histories", type=int, default=20)
    parser.add_argument("--only", nargs="*", help="some corners, as style,costs")
    parser.add_argument("--alone", action="store_true", help="one seat that does as the others do not")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--read", type=Path, help="judge saved histories again")
    a = parser.parse_args()
    if a.alone:
        jobs = [(s, x, y, who) for s in range(1, a.histories + 1) for x, y in (("open", "tower"), ("open", "debt"), ("tower", "open"), ("debt", "open")) for who in ("Oak", "Lark")]
        with ProcessPoolExecutor() as pool:
            rows = list(pool.map(alone, jobs, chunksize=2))
        for k in dict.fromkeys((r["world"], r["one"], r["who"]) for r in rows):
            g = [r["gain"] for r in rows if (r["world"], r["one"], r["who"]) == k]
            print(f"all {k[0]}, but {k[2]} {k[1]}: {mean(g):+.2f} grain a day ±{stdev(g):.2f}, better in {sum(x > 0 for x in g)} of {len(g)}")
        return
    if a.read:
        judge(json.loads(a.read.read_text()))
        return
    rows = run(range(1, a.histories + 1), a.only and [tuple(x.split(",")) for x in a.only])
    table(rows)
    judge(rows)
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
