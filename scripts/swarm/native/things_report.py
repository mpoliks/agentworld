"""Measures a finished game of the world of composed things, as docs/plans/native_things.md asks.

python -m scripts.swarm.native.things_report things2
"""

import json
import sys
from collections import Counter, defaultdict

from scripts.swarm.native.run import OUT


def report(g):
    log, types = g["log"], g["types"]
    by = defaultdict(list)
    for r in log:
        by[r["kind"]].append(r)
    days = {r["day"]: r for r in by["day"]}
    out = ["day awake strength slip_units offered_strength"]
    left = {}
    for d, r in days.items():
        power = {n: v[1] for n, v in r["people"].items()}
        for o in by["offer"]:
            if o["day"] == d:
                left[o["number"]] = o
        slips = sum(v for p in r["people"].values() for k, v in p[5].items() if k.startswith("slip "))
        out.append(f"{d} {sum(v[4] for v in r['people'].values())} {sum(power.values()) / 100:.0f} {slips / 100:.0f} {sum(o['day'] > d - 4 for o in left.values())} open offers; top holder {max(power, key=power.get)} {100 * max(power.values()) / max(1, sum(power.values())):.0f}%")
    out.append("counts " + str({k: len(v) for k, v in by.items()}))
    made = Counter()
    for r in by["composed"]:
        made[r["thing"]] += r["units"] / 100
    out.append("things " + "; ".join(f"{t} = {'+'.join(k['parts'])} ({k['nature']} {k['strength']}, {k['level']} deep, by {k['by']} day {k['day']}, {made[t]:.0f} made)" for t, k in types.items() if k["parts"]))
    work = defaultdict(Counter)
    for r in by["shift"]:
        work[r["by"]]["gather " + r["what"]] += 1
    for r in by["composed"]:
        work[r["by"]]["join"] += 1
    out += [f"work {n} ({g['model'].get(n)}): {dict(c.most_common())}" for n, c in work.items()]
    rates = defaultdict(list)
    for r in by["trade"]:
        if len(r["give"]) == len(r["want"]) == 1:
            (a, n), (b, m) = *r["give"].items(), *r["want"].items()
            rates[tuple(sorted((a, b)))].append((r["day"], r["from"], r["to"], f"{n / 100:g} {a} for {m / 100:g} {b}"))
    out += [f"swaps {k}: {v}" for k, v in rates.items()]
    pairs = Counter(tuple(sorted((r["from"], r["to"]))) for r in by["trade"] + by["gift"])
    out.append(f"dealing pairs {pairs.most_common(12)}")
    medium = Counter(t for r in by["trade"] for t in {*r["give"], *r["want"]})
    out.append(f"what was swapped {medium.most_common(12)}")
    held, resold = defaultdict(Counter), Counter()  # things got by dealing and passed on again
    for r in sorted(by["trade"] + by["gift"], key=lambda r: r["day"]):
        for a, z, b in ((r["from"], r["to"], r.get("give") or r.get("things", {})), (r["to"], r["from"], r.get("want", {}))):
            for t, n in b.items():
                again = min(n, held[a][t])
                held[a][t] -= again
                resold[t] += again / 100
                held[z][t] += n
    out.append(f"passed on after being got from someone (upper bound) { {k: round(v, 1) for k, v in resold.items() if v} }")
    return "\n".join(out)


if __name__ == "__main__":
    print(report(json.loads((OUT / sys.argv[1] / "game.json").read_text())))
