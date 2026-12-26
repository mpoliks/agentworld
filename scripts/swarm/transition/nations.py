"""The free check for eight nations: can firms and claims go either way here, and does it matter who sets the price of money?

    python -m scripts.swarm.transition.nations --histories 8 --save outputs/transition/nations_check.json

Everybody starts from the same fortieth evening: dear deals, dearer towards the bottom, and most hired work inside firms.
Then one thing is changed: what is cheap, how people deal, or how the governors decide (docs/plans/transition.md).
"""

import argparse
import copy
import json
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition import check
from scripts.swarm.transition.check import average, verdict
from scripts.swarm.transition.players import DIRECT, PEOPLE, TOWER, Governor, day, seat
from scripts.swarm.transition.world import AGENTS, EIGHT, SLOPE, World

PAST, LENGTH = 40, 60
COSTS = {
    "today": SLOPE,
    "agents": AGENTS,  # words are cheap, to strangers and to one's own people
    "deals only": replace(AGENTS, command=1.0),  # words to strangers only
    "directing only": replace(SLOPE, command=0.01),
    "matter too": replace(AGENTS.times(0.01), direct=AGENTS.direct, command=1.0),  # as if work could be seen and handed over like a letter, and directing people stays as it is
}
STYLES = {**check.STYLES, "spot": replace(DIRECT, hire="daily"), "kept": replace(DIRECT, hire="firm"), "spot tower": replace(TOWER, hire="daily")}
FEWER = 0.5  # firms dissolve if the part of hired work that is done inside them falls to half; they grow if teams are half as large again


@lru_cache(maxsize=2)
def inherited(seed):
    w = World(seed, SLOPE, EIGHT)
    players, governors = seat(w, PEOPLE), [Governor(w, n) for n in w.place]
    for _ in range(PAST):
        day(w, players, governors=governors)
    w.first_kinds = set(w.common)
    return w


def slope(rows):
    """Hours that it takes to move a harvest's worth, at the bottom of the stack and at the top."""

    def each(*layers):
        coin = sum(d.get(f"coin, {x}", 0.0) for d in rows for x in layers)
        return sum(d.get(f"hours, {x}", 0.0) for d in rows for x in layers) / coin if coin else 0.0

    return each("hours", "grain"), each("credit", "paper", "coin")


def play(job):
    seed, style, costs, school, lobby = job
    w = copy.deepcopy(inherited(seed))
    w.costs = COSTS[costs]
    start, since = {n: w.net(n) for n in w.seats}, w.day
    how = STYLES[style]
    how = replace(how, lobby=lobby, moves=3.0 if style == "people" else 2.0)
    players, governors = seat(w, how), [Governor(w, n, school) for n in w.place]
    for _ in range(LENGTH):
        day(w, players, governors=governors)
    rows = [d for d in w.days if d["day"] >= since]

    def total(k):
        return sum(d.get(k, 0.0) for d in rows)

    bottom, top = slope(rows)
    kept, by_day = total("hours of the employed"), total("hours by the day")
    born = {n: x.name for x in EIGHT for n, _ in x.people()}
    each = {x.name: w.welfare(since, {n for n in w.seats if born[n] == x.name})["welfare"] for x in EIGHT}
    m = check.measures(w, since, start)
    return {
        "seed": seed, "style": style, "costs": costs, "school": school, "lobby": lobby, **m,
        "in firms": kept / (kept + by_day), "team": total("people under others") / max(1, total("employers")),
        "time on deals": total("hours on deals") / len(rows) / 820, "bottom": bottom, "top": top,
        "abroad": total("grain across") / total("harvested"), "claims abroad": total("claims across") / len(rows),
        "poorest": min(each.values()), "richest": max(each.values()), "moved": sum(r["kind"] == "arrives" and r["day"] >= since for r in w.log),
        "rate": mean(x["rate"] for d in rows for x in d["nations"].values()), "heard": sum(len(r["heard"]) for r in w.log if r["kind"] == "decree" and r["day"] >= since),
        "nations": each,
    }  # fmt: skip


def firms(row, base):
    x = row["in firms"] / base["in firms"]
    return "dissolve" if x <= FEWER else "grow" if row["team"] >= 1.5 * base["team"] else "persist"


def claims(row, base):
    """The second question, read apart from the first: both can happen at once."""
    said = verdict(row, base)
    return said if said in ("lift", "withered") else "level"


def alone(job):
    """One farm that hires as the others do not: does it gain by it?"""
    seed, others, one, farm = job
    out = {}
    for style in (others, one):
        w = copy.deepcopy(inherited(seed))
        w.costs = COSTS["agents"]
        start, since = w.net(farm), w.day
        players, governors = seat(w, {n: STYLES[style if n == farm else others] for n in w.seats}), [Governor(w, n) for n in w.place]
        for _ in range(LENGTH):
            day(w, players, governors=governors)
        out[style] = check.income(w, farm, since, start)
    return {"seed": seed, "others": others, "one": one, "farm": farm, "gain": out[one] - out[others]}


CORNERS = [
    ("people", "today"), ("people", "agents"), ("direct", "today"), ("direct", "agents"), ("tower", "today"), ("tower", "agents"), ("none", "agents"),
    ("spot", "agents"), ("spot tower", "agents"),
    ("direct", "deals only"), ("direct", "directing only"), ("direct", "matter too"),
]  # fmt: skip
POLICY = [("direct", "agents", "easy", False), ("direct", "agents", "tight", False), ("tower", "agents", "easy", False), ("tower", "agents", "tight", False), ("direct", "agents", "swayed", True), ("tower", "agents", "swayed", True)]
SHOWN = ["in firms", "team", "time on deals", "bottom", "top", "take", "claims", "layers", "harvest", "abroad", "claims abroad", "welfare", "poorest", "richest", "steady", "moved", "rate", "heard"]


def name(r):
    return ", ".join(str(r[k]) for k in ("style", "costs", "school")) + (", lobby" if r["lobby"] else "")


def report(rows):
    groups = {}
    for r in rows:
        groups.setdefault(name(r), {})[r["seed"]] = r
    base = groups["people, today, steady"]
    print(f"{'':34}" + "".join(k[:9].rjust(10) for k in SHOWN))
    for k, g in groups.items():
        print(f"{k:34}" + "".join(f"{mean(r[x] for r in g.values()):10.2f}" for x in SHOWN))
    luck = random.Random(1)
    print(f"\n{'':34}{'firms':>10}{'claims':>10}{'same in 3':>11}   welfare against today")
    for k, g in groups.items():
        a, b = average(list(g.values())), average([base[s] for s in g])
        said = firms(a, b), claims(a, b)
        picks = [luck.sample(sorted(g), min(3, len(g))) for _ in range(500)]
        same = mean((firms(x, y), claims(x, y)) == said for p in picks for x, y in [(average([g[s] for s in p]), average([base[s] for s in p]))])
        gain = [r["welfare"] - base[s]["welfare"] for s, r in g.items()]
        print(f"{k:34}{said[0]:>10}{said[1]:>10}{same:11.0%}   {mean(gain):+.2f} ±{stdev(gain) if len(gain) > 1 else 0:.2f}, better in {sum(x > 0 for x in gain)} of {len(gain)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--histories", type=int, default=8)
    parser.add_argument("--part", choices=["corners", "policy", "all"], default="all")
    parser.add_argument("--alone", action="store_true", help="one farm that hires as the others do not")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--read", type=Path)
    a = parser.parse_args()
    if a.read:
        report(json.loads(a.read.read_text()))
        return
    if a.alone:
        jobs = [(s, x, y, f) for s in range(1, a.histories + 1) for x, y in (("kept", "spot"), ("spot", "kept")) for f in ("Ada", "Felix")]
        with ProcessPoolExecutor() as pool:
            rows = list(pool.map(alone, jobs))
        for x, y in (("kept", "spot"), ("spot", "kept")):
            g = [r["gain"] for r in rows if (r["others"], r["one"]) == (x, y)]
            print(f"all {x}, but one farm {y}: {mean(g):+.2f} grain a day ±{stdev(g):.2f}, better in {sum(v > 0 for v in g)} of {len(g)}")
        return
    corners = [(*c, "steady", False) for c in CORNERS] if a.part != "policy" else [("people", "today", "steady", False)]
    corners += POLICY if a.part != "corners" else []
    jobs = [(s, *c) for s in range(1, a.histories + 1) for c in corners]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(play, jobs, chunksize=2))
    report(rows)
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
