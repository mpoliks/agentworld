"""Paired schedule differences, one observation per history."""

import csv
import sys
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition.pair import play


def summarize(root):
    by = {}
    seeds = range(983210, 983226)
    arms = ("today", "words free")
    for s in seeds:
        with (root / f"{s}.csv").open() as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 6
        for r in rows:
            assert int(r["seed"]) == s
            by[s, r["initial"], int(r["first"])] = r
        for a in arms:
            control = play((s, "weighs", a))
            for key, other in [
                ("native", "in jobs"),
                ("hired", "hired"),
                ("harvest", "harvest"),
                ("welfare", "welfare"),
            ]:
                if abs(float(by[s, a, 11][key]) - control[other]) > 1e-8:
                    raise ValueError((s, a, key))
    for t in (11, 46, 56):
        keys = ["share", "native", "middle", "hired", "harvest", "welfare"]
        if t != 11:
            keys.append("old_hours")
        if t == 56:
            keys.extend(k for k in by[983210, arms[0], t] if k.startswith("all80_"))
        for k in keys:
            x, y = ([float(by[s, a, t][k]) for s in seeds] for a in arms)
            d = [i - j for i, j in zip(x, y, strict=True)]
            e = 2.13145 * stdev(d) / 4
            yield [
                80 if k.startswith("all80_") else t,
                k,
                mean(x),
                mean(y),
                mean(d),
                mean(d) - e,
                mean(d) + e,
                min(d),
                max(d),
                sum(v > 0 for v in d),
                sum(v < 0 for v in d),
            ]


if __name__ == "__main__":
    data = list(summarize(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "window_start_or_all80",
                "metric",
                "switch",
                "always_free",
                "difference",
                "lower",
                "upper",
                "min",
                "max",
                "positive",
                "negative",
            ]
        )
        for row in data:
            writer.writerow([round(x, 9) if isinstance(x, float) else x for x in row])
