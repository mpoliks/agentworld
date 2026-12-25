"""Paired effects and descriptive horizon checks."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, median, stdev

from .run import ARMS, H


def estimate(x, y):
    d = [b - a for a, b in zip(x, y, strict=True)]
    assert len(d) == 96
    m = mean(d)
    se = stdev(d) / len(d) ** 0.5
    h = 1.985251004 * se
    return {
        "open": mean(x),
        "blocked": mean(y),
        "delta": m,
        "se": se,
        "low": m - h,
        "high": m + h,
        "median": median(d),
        "wins": sum(t > 0 for t in d),
        "ties": d.count(0),
        "losses": sum(t < 0 for t in d),
        "minimum": min(d),
        "maximum": max(d),
    }


def rows(data):
    for arm in ARMS:
        last = None
        for h in H:
            row = data[arm][str(h)]
            assert 0 <= row["days"] <= h and (not row["alive"] or row["days"] == h)
            if last:
                assert last["living"] >= row["living"] and last["receipts"] <= row["receipts"]
                assert min(row["days"], h // 2) == last["days"]
                assert last["alive"] == int(row["days"] > h // 2)
            last = row
            yield dict(
                arm=arm,
                h=h,
                **row,
                extinct=int(row["living"] == 0),
                capped=int(row["days"] == h),
                late=max(0, row["days"] - 120),
            )


def analyse(folder, out):
    maps = []
    for seed in range(918100, 918196):
        data = json.loads((folder / f"{seed}.json").read_text())
        maps.extend(dict(seed=seed, **r) for r in rows(data))

    def write(name, items):
        with (out / name).open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(items[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(items)

    write("maps.csv", maps)
    effects = []
    early = []
    for h in H:
        x, y = [[r for r in maps if r["h"] == h and r["arm"] == a] for a in ARMS]
        pairs = list(zip(x, y, strict=True))
        assert all(a["seed"] == b["seed"] for a, b in pairs)
        print(h, "both capped", sum(a["capped"] * b["capped"] for a, b in pairs))
        if h == 120:
            early = [b["receipts"] > a["receipts"] for a, b in pairs]
        if h == 480:
            late = [
                b["late"] - a["late"] for gain, (a, b) in zip(early, pairs, strict=True) if gain
            ]
            print(
                "Early receipt gains, later wins/ties/losses",
                len(late),
                sum(d > 0 for d in late),
                late.count(0),
                sum(d < 0 for d in late),
            )
        for k in list(x[0])[3:]:
            r = estimate([a[k] for a in x], [b[k] for b in y])
            effects.append(dict(h=h, metric=k, **{key: round(v, 7) for key, v in r.items()}))
    write("effects.csv", effects)


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
