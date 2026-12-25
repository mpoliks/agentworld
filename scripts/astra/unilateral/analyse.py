"""One independent four-arm vector per map."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from .run import ARMS


def metrics(row):
    p = row["people"]
    assert len(p) == 24
    return {
        "days": p[0][0],
        "alive": p[0][1],
        "receipts": p[0][2],
        "entry": row["entry"],
        "recipients": mean(x[0] for x in p[1:12]),
        "peers": mean(x[0] for x in p[12:]),
        "all_days": mean(x[0] for x in p),
        "gathered": row["energy"][2],
        "used": row["energy"][3],
    }


def summary(v):
    assert len(v) == 48
    m = mean(v)
    se = stdev(v) / len(v) ** 0.5
    h = 2.011740514 * se
    return {
        "mean": m,
        "se": se,
        "low": m - h,
        "high": m + h,
        "gains": sum(x > 0 for x in v),
        "ties": v.count(0),
        "losses": sum(x < 0 for x in v),
        "minimum": min(v),
        "maximum": max(v),
    }


def contrasts(r):
    a = r["BO"] - r["OO"]
    b = r["BB"] - r["OB"]
    return {"open": a, "blocked": b, "interaction": b - a}


def analyse(folder, out):
    maps = []
    for seed in range(917100, 917148):
        data = json.loads((folder / f"{seed}.json").read_text())
        assert set(data) == set(ARMS)
        maps.extend(dict(seed=seed, arm=a, **metrics(data[a])) for a in ARMS)

    def write(name, rows):
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)

    write("maps.csv", maps)
    rows = []
    for k in list(maps[0])[2:]:
        vectors = [{r["arm"]: r[k] for r in maps[i : i + 4]} for i in range(0, len(maps), 4)]
        diffs = [contrasts(v) for v in vectors]
        for c in diffs[0]:
            stats = summary([d[c] for d in diffs])
            rows.append(
                dict(
                    metric=k, background=c, **{key: round(value, 7) for key, value in stats.items()}
                )
            )
        print(k, *[round(mean(v[a] for v in vectors), 4) for a in ARMS])
    write("effects.csv", rows)


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
