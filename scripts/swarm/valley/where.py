"""Where does what pay? (docs/plans/valley.md). Costs nothing.

Scripts live in worlds that differ in what words cost, in how much a household needs, and in whether an engine can start small. In each
world they live once without an institution and once with it, from the same first morning. So we know where it would pay to have one,
before any agent is asked whether it makes one.

    python -m scripts.swarm.valley.where --worlds clean [--seeds 12] [--publish]     # the ones that agents are to find
    python -m scripts.swarm.valley.where --worlds old, larger or turning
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

WORLDS = {
    "clean": [f"{w} {p} plenty bare waits x2" for p in ("plain", "vast") for w in ("dear", "cheap")],  # nothing has gone before
    "larger": [f"{w} {p} plenty bare waits x4" for p in ("plain", "vast") for w in ("dear", "cheap")],
    "turning": [f"{w} {p} plenty bare waits x2 turning" for p in ("plain", "vast") for w in ("dear", "cheap")],
    "old": [" ".join(x) for x in product(*(first.WAYS[k] for k in ("word", "need", "start")))],  # after twenty days of scripts, among twelve
}
KEEP = "nothing"  # people are kept on, and there is no paper
HAVE = {
    KEEP: Style("keep", "none"),
    "day hiring": Style("job", "none"),
    "credit": Style("keep", "lend"),
    "a go-between": Style("keep", "pool"),
    "a common store": Style("keep", "none", cover=True),
    "large, bit by bit": Style("keep", "none", grand="grow"),
    "large, from many": Style("keep", "lend", grand="raise"),
    "all is lent": Style("keep", "lend", grand="raise", spare=10),
    "all is lent, and claims sold on": Style("keep", "sell", grand="raise", spare=10),
}
AGAINST = {"credit": KEEP, "a go-between": "credit", "a common store": KEEP, "large, bit by bit": KEEP, "large, from many": "large, bit by bit", "all is lent": "large, from many", "all is lent, and claims sold on": "all is lent"}  # what each is held against
ODD = {f"{f} {h}": Style(h, "none", odd=(f, OTHER[h])) for h in OTHER for f in FARMS}
SPANS = (30, 60)


def farm(g, house, days):
    """What a farm makes a day, in grain."""
    return sum((q if what == "grain" else q / 3) * ((b == house) - (a == house)) for day, what, a, b, q, why, _ in g.books if BEFORE < day <= BEFORE + days and what in ("grain", "coin") and why not in ("eaten", "rot", "given back")) / days


def one(todo):
    seed, world, name, days = todo
    s = first.morning(seed, world)
    s.style = (HAVE | ODD)[name]
    g, out, size = s.g, {}, {}
    for d in range(1, days + 1):
        s.day()
        size[d] = max((t.size for t in g.things.values() if t.shape == "engine"), default=0)
    g.audit()
    for n in [n for n in SPANS if n <= days]:
        a, b = BEFORE + 1, BEFORE + n
        lives, all_ = reading.life(g, a, b), reading.there(g, a, b)
        out[n] = {"brought": all_["brought"] / n / len(g.seats), "life": all_["life"], "worst": min(lives.values()), **{f: farm(g, f, n) for f in FARMS}}
        out[n]["engine"] = size[n]
        out[n]["lenders"] = mean(x) if (x := [len({g.deals[m].lines[0].who for m in s.loans if a <= g.deals[m].born <= b})]) else 0
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--worlds", choices=list(WORLDS), default="clean")
    a.add_argument("--seeds", type=int, default=12)
    a.add_argument("--days", type=int, default=max(SPANS))
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--publish", action="store_true")
    a = a.parse_args()
    worlds = WORLDS[a.worlds]
    todo = [(s, w, n, a.days) for w in worlds for n in (*HAVE, *ODD) for s in range(1, a.seeds + 1)]
    with ProcessPoolExecutor(a.jobs) as p:
        done = dict(zip([x[:3] for x in todo], p.map(one, todo, chunksize=2), strict=True))
    out = {}
    for w in worlds:
        for n in [n for n in SPANS if n <= a.days]:
            at = lambda name, k: [done[s, w, name][n][k] for s in range(1, a.seeds + 1)]  # noqa: B023
            row = {"alone": {k: round(mean(at(KEEP, k)), 2) for k in ("brought", "life", "worst", "engine")}}
            row["people kept on, to the farm"] = gap([mean((done[s, w, h][n][f] - done[s, w, f"{f} {h2}"][n][f]) * (1 if h2 == "keep" else -1) for h2, h in (("keep", KEEP), ("job", "day hiring")) for f in FARMS) for s in range(1, a.seeds + 1)])
            for x, y in AGAINST.items():
                row[x] = {k: gap([i - j for i, j in zip(at(x, k), at(y, k), strict=True)]) for k in ("brought", "life", "worst")} | {"over": y, "engine": round(mean(at(x, "engine"))), "lenders": round(mean(at(x, "lenders")), 1)}
            out[f"{w}, {n} days"] = row
            print(f"{w}, {n} days: {row['alone']} | kept on, to the farm {row['people kept on, to the farm']}", *(f"\n    {x:32} " + "  ".join(f"{k} {v[0]:+.2f} ({v[1]:+.1f})" for k, v in row[x].items() if k in ("brought", "life", "worst")) + f"  engine {row[x]['engine']}, lenders {row[x]['lenders']}, over {y}" for x, y in AGAINST.items()), flush=True)
    if a.publish:
        check.OUT.mkdir(parents=True, exist_ok=True)
        (check.OUT / f"where_{a.worlds}.json").write_text(json.dumps({"valleys": a.seeds, "worlds": out}, indent=1))


if __name__ == "__main__":
    main()
