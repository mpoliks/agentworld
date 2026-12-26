"""Exploratory scripted technology switch. Preserve complete state."""

import copy
import csv
import sys
from dataclasses import replace
from pathlib import Path
from statistics import mean

from scripts.swarm.transition import pair

from .job_continuity import continuity


def trajectory(seed, initial):
    w = copy.deepcopy(pair.inherited(seed))
    w.costs = pair.COSTS[initial]
    w.take_over()
    start = w.day
    players = pair.seat(w, replace(pair.STYLES["weighs"], moves=0.0))
    governors = [pair.Governor(w, n) for n in w.place]
    for i in range(80):
        if i == 35:
            w.costs = pair.COSTS["words free"]
        pair.day(w, players, governors=governors)
    data = {"since": start, "days": w.days, "log": w.log, "jobs": w.jobs}
    totals = continuity(data, 80)
    for lo, hi in [(11, 35), (46, 55), (56, 80)]:
        view = copy.copy(w)
        view.days = [r for r in w.days if lo <= r["day"] - start + 1 <= hi]
        assert len(view.days) == hi - lo + 1
        jobs = mean(x.get("hours of the employed", 0) for x in view.days)
        hired = jobs + mean(x.get("hours by the day", 0) for x in view.days)
        middle = sum(
            x["hours"]
            for x in w.jobs
            if lo <= x["day"] - start + 1 <= hi and 2 <= w.contracts[x["contract"]].terms.days() < 5
        )
        old = sum(
            x["hours"]
            for x in w.jobs
            if lo <= x["day"] - start + 1 <= hi and w.contracts[x["contract"]].born < start + 35
        )
        yield {
            "seed": seed,
            "initial": initial,
            "first": lo,
            "last": hi,
            "share": (jobs - middle / len(view.days)) / hired if hired else None,
            "native": jobs / hired if hired else None,
            "middle": middle,
            "hired": hired,
            "harvest": mean(x.get("harvested", 0) for x in view.days),
            "welfare": view.welfare(start + lo - 1)["welfare"],
            "old_hours": old,
            **{
                "all80_" + k: totals.get(k, 0)
                for k in (
                    "pairs",
                    "first",
                    "overlap",
                    "adjacent",
                    "return",
                    "adjacent_hours",
                    "other_hours",
                )
            },
        }


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=True)
    for seed in range(983210, 983226):
        dest = root / f"{seed}.csv"
        if dest.exists():
            continue
        rows = [r for price in pair.COSTS for r in trajectory(seed, price)]
        with dest.with_suffix(".tmp").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        dest.with_suffix(".tmp").rename(dest)
        print(seed, flush=True)
