"""One paired vector per independent map. t(31) intervals."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, median, stdev

from .run import SCHEDULES, base


def stats(x, y):
    d = [b - a for a, b in zip(x, y, strict=True)]
    assert len(d) == 32
    v = mean(d)
    se = stdev(d) / len(d) ** 0.5
    h = 2.039513446 * se
    return {
        "first": mean(x),
        "second": mean(y),
        "delta": v,
        "se": se,
        "low": v - h,
        "high": v + h,
        "median": median(d),
        "wins": sum(t > 0 for t in d),
        "ties": d.count(0),
        "losses": sum(t < 0 for t in d),
        "minimum": min(d),
        "maximum": max(d),
    }


def analyse(folder, out):
    maps = []
    for seed in range(920100, 920132):
        data = json.loads((folder / f"{seed}.json").read_text())
        assert set(data) == set(SCHEDULES)
        for key in SCHEDULES:
            assert len(data[key]) == 6
            for r in data[key]:
                assert (
                    abs(r["days"] + 11 * r["recipients"] + 12 * r["peers"] - 24 * r["all_days"])
                    < 1e-6
                )
                maps.append(dict(seed=seed, supply=key, **r))

    def write(name, items):
        with (out / name).open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(items)

    write("maps.csv", maps)
    rows = []
    for h in base.H:
        groups = {
            (s, a): [r for r in maps if (r["supply"], r["arm"], r["h"]) == (s, a, h)]
            for s in SCHEDULES
            for a in base.ARMS
        }
        assert all(
            [r["seed"] for r in group] == list(range(920100, 920132)) for group in groups.values()
        )
        for k in list(maps[0])[4:]:
            changes = {}

            def add(name, x, y, h=h, k=k):
                result = stats(x, y)
                rows.append(
                    dict(
                        h=h,
                        metric=k,
                        contrast=name,
                        **{key: round(v, 7) for key, v in result.items()},
                    )
                )

            for s in SCHEDULES:
                x, y = [[r[k] for r in groups[s, a]] for a in base.ARMS]
                add(s, x, y)
                changes[s] = [b - a for a, b in zip(x, y, strict=True)]
                if k == "capped":
                    print(h, s, "both capped", sum(a * b for a, b in zip(x, y, strict=True)))
            for first, second in [("D", "S"), ("D", "L"), ("S", "H")]:
                add(second + "-" + first, changes[first], changes[second])
    write("effects.csv", rows)


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
