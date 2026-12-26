"""One row per matched history and window with all eight cells required."""

import csv
import sys
from itertools import product
from pathlib import Path
from statistics import mean, stdev

from scripts.astra.hiring_history import COSTS, POLICIES


def report(folder):
    rows = {}
    windows = [(11, 35), (136, 160), (11, 160)]
    seeds = range(983210, 983226)
    for s in seeds:
        with (folder / f"{s}.csv").open() as stream:
            for r in csv.DictReader(stream):
                key = (s, r["price"], r["arm"], int(r["first"]), int(r["last"]))
                if int(r["seed"]) != s or key in rows or not r["share"]:
                    raise ValueError(key)
                rows[key] = r
    assert set(rows) == {(s, p, a, *w) for s, p, a, w in product(seeds, COSTS, POLICIES, windows)}
    for w in windows:
        for price in (*COSTS, "free minus today"):
            for arm in POLICIES:
                for measure in ("share", "hired", "harvest", "welfare", "firms"):

                    def values(a, price=price, w=w, measure=measure):
                        def read(s, p):
                            return float(rows[(s, p, a, *w)][measure])

                        return [
                            read(s, price)
                            if price in COSTS
                            else read(s, "words free") - read(s, "today")
                            for s in seeds
                        ]

                    obs = values(arm)
                    dif = [v - b for v, b in zip(obs, values("original"), strict=True)]
                    e = 2.13145 * stdev(dif) / len(dif) ** 0.5
                    yield [
                        *w,
                        price,
                        arm,
                        measure,
                        mean(obs),
                        mean(dif),
                        mean(dif) - e,
                        mean(dif) + e,
                        min(dif),
                        max(dif),
                        sum(x > 0 for x in dif),
                        sum(x < 0 for x in dif),
                    ]
    for p, a in product(COSTS, POLICIES[1:]):
        base = [rows[s, p, "original", 11, 160] for s in seeds]
        print(p, a, sum(int(x["diff_" + a]) for x in base), sum(int(x["looks"]) for x in base))


if __name__ == "__main__":
    result = list(report(Path(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "first",
                "last",
                "price",
                "arm",
                "measure",
                "mean",
                "delta",
                "lower",
                "upper",
                "min_delta",
                "max_delta",
                "positive",
                "negative",
            ]
        )
        for row in result:
            writer.writerow([round(x, 9) if isinstance(x, float) else x for x in row])
