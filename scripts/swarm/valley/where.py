"""Where does what pay? (docs/plans/valley.md). Costs nothing.

Scripts live in worlds that differ in what words cost, in how much a household needs, and in whether an engine can start small. In each
world they live once without an institution and once with it, from the same first morning. So we know where it would pay to have one,
before any agent is asked whether it makes one.

    python -m scripts.swarm.valley.where [--seeds 12] [--days 100] [--publish]
"""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from statistics import mean

from scripts.swarm.valley import check, first, reading
from scripts.swarm.valley.check import OTHER, gap
from scripts.swarm.valley.first import BEFORE
from scripts.swarm.valley.players import FARMS, Style

WORLDS = [" ".join(x) for x in product(*(first.WAYS[k] for k in ("word", "need", "start")))]
HAVE = {"nothing": Style("keep", "none"), "day hiring": Style("job", "none"), "credit": Style("keep", "lend"), "a go-between": Style("keep", "pool"), "claims sold on": Style("keep", "sell"), "a common store": Style("keep", "none", cover=True)}
AGAINST = {"credit": "nothing", "a go-between": "credit", "claims sold on": "credit", "a common store": "nothing"}  # what each is held against
ODD = {f"{f} {h}": Style(h, "none", odd=(f, OTHER[h])) for h in OTHER for f in FARMS}
SPANS = (30, 100)


def farm(g, house, days):
    """What a farm makes a day, in grain."""
    return sum((q if what == "grain" else q / 3) * ((b == house) - (a == house)) for day, what, a, b, q, why, _ in g.books if BEFORE < day <= BEFORE + days and what in ("grain", "coin") and why not in ("eaten", "rot", "given back")) / days


def one(todo):
    seed, world, name, days = todo
    s = first.morning(seed, world)
    s.style = (HAVE | ODD)[name]
    for _ in range(days):
        s.day()
    g, out = s.g, {}
    g.audit()
    for n in [n for n in SPANS if n <= days]:
        a, b = BEFORE + 1, BEFORE + n
        lives = reading.life(g, a, b)
        out[n] = {"brought": reading.there(g, a, b)["brought"] / n, "life": reading.there(g, a, b)["life"], "worst": min(lives.values()), "made": reading.there(g, a, b)["made"] / n, **{f: farm(g, f, n) for f in FARMS}}
        out[n]["engines"] = sum(t.shape == "engine" and t.size > 20 for t in g.things.values())
        out[n]["lenders"] = mean(x) if (x := [len({g.deals[m].lines[0].who for m in s.loans if a <= g.deals[m].born <= b})]) else 0
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--seeds", type=int, default=12)
    a.add_argument("--days", type=int, default=max(SPANS))
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--publish", action="store_true")
    a = a.parse_args()
    todo = [(s, w, n, a.days) for w in WORLDS for n in (*HAVE, *ODD) for s in range(1, a.seeds + 1)]
    with ProcessPoolExecutor(a.jobs) as p:
        done = dict(zip([x[:3] for x in todo], p.map(one, todo, chunksize=2), strict=True))
    out = {}
    for w in WORLDS:
        for n in [n for n in SPANS if n <= a.days]:
            at = lambda name, k: [done[s, w, name][n][k] for s in range(1, a.seeds + 1)]  # noqa: B023
            row = {"alone": {k: round(mean(at("nothing", k)), 2) for k in ("brought", "life", "worst", "engines")}}
            row["a firm, to the farm"] = gap([mean((done[s, w, h][n][f] - done[s, w, f"{f} {h2}"][n][f]) * (1 if h2 == "keep" else -1) for h2, h in (("keep", "nothing"), ("job", "day hiring")) for f in FARMS) for s in range(1, a.seeds + 1)])
            for x, y in AGAINST.items():
                row[x] = {k: gap([i - j for i, j in zip(at(x, k), at(y, k), strict=True)]) for k in ("brought", "life", "worst")}
            row["lenders"] = round(mean(at("credit", "lenders")), 1)
            out[f"{w}, {n} days"] = row
            print(f"{w:20} {n:3} days", row["alone"], "| firm", row["a firm, to the farm"], *(f"| {x}: " + " ".join(f"{k} {v[0]:+.2f} ({v[1]:+.1f})" for k, v in row[x].items()) for x in AGAINST), "| lenders", row["lenders"], flush=True)
    if a.publish:
        check.OUT.mkdir(parents=True, exist_ok=True)
        (check.OUT / "where.json").write_text(json.dumps({"valleys": a.seeds, "worlds": out}, indent=1))


if __name__ == "__main__":
    main()
