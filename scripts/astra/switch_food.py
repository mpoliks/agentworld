"""Descriptive decomposition on the same histories. No extra independent seeds."""

import copy
import csv
import math
import sys
from dataclasses import replace
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition import pair


def trace(seed, initial):
    w = copy.deepcopy(pair.inherited(seed))
    w.costs = pair.COSTS[initial]
    w.take_over()
    start = w.day
    players = pair.seat(w, replace(pair.STYLES["weighs"], moves=0.0))
    governors = [pair.Governor(w, n) for n in w.place]
    for i in range(160):
        if i == 35:
            w.costs = pair.COSTS["words free"]
        pair.day(w, players, governors=governors)
        if i + 1 in (80, 120, 160):
            days = w.days[-25:]
            jobs = sum(d.get("hours of the employed", 0) for d in days)
            hired = jobs + sum(d.get("hours by the day", 0) for d in days)
            f = w.welfare(start + i - 24)
            assert math.isclose(f["food"] * f["shared evenly"] * f["steady"], f["welfare"])
            yield {
                "end": i + 1,
                "seed": seed,
                "initial": initial,
                "native": jobs / hired if hired else None,
                "harvest": mean(d.get("harvested", 0) for d in days),
                "stock": mean(d["stock"] for d in days),
                **f,
            }


def run(root, baseline):
    root.mkdir(exist_ok=True)
    by = {}
    for s in range(983210, 983226):
        path = root / f"{s}.csv"
        if not path.exists():
            rows = [r for p in pair.COSTS for r in trace(s, p)]
            with path.with_suffix(".tmp").open("w") as file:
                writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            path.with_suffix(".tmp").rename(path)
        with path.open() as file:
            for r in csv.DictReader(file):
                by[s, r["initial"], int(r["end"])] = r
        with (baseline / path.name).open() as file:
            for x in csv.DictReader(file):
                if x["last"] == "80":
                    for k in ("native", "harvest", "welfare"):
                        assert math.isclose(
                            float(x[k]), float(by[s, x["initial"], 80][k]), abs_tol=1e-10
                        )
    for end in (80, 120, 160):
        joint = 0
        for s in range(983210, 983226):
            left = by[s, "today", end]
            right = by[s, "words free", end]
            joint += float(left["stock"]) > float(right["stock"]) and float(left["food"]) < float(
                right["food"]
            )
        print(end, "more stock and less food", joint)
        for k in ("native", "harvest", "stock", "welfare", "food", "shared evenly", "steady"):
            a, b = ([float(by[s, p, end][k]) for s in range(983210, 983226)] for p in pair.COSTS)
            d = [x - y for x, y in zip(a, b, strict=True)]
            e = 2.13145 * stdev(d) / 4
            logratio = (
                mean(math.log(x / y) for x, y in zip(a, b, strict=True)) if min(a + b) > 0 else None
            )
            yield [
                end,
                k,
                mean(a),
                mean(b),
                mean(d),
                mean(d) - e,
                mean(d) + e,
                sum(x < 0 for x in d),
                logratio,
            ]


if __name__ == "__main__":
    data = list(run(Path(sys.argv[1]), Path(sys.argv[2])))
    with Path(sys.argv[3]).open("x", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(
            [
                "end",
                "metric",
                "switch",
                "always_free",
                "gap",
                "low",
                "high",
                "negative",
                "mean_log_ratio",
            ]
        )
        out.writerows(data)
