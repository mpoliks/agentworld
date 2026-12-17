"""Paired history contrasts. Run only on the complete panel."""

import csv
import sys
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

root, out = map(Path, sys.argv[1:])
rules = ["optimal", "independent", "arrival", "auction", "cooperative", "minimum", "invest"]


@lru_cache(None)
def critical(n, k):
    return t.ppf(1 - 0.025 / k, n - 1)


def interval(x, k=1):
    a = mean(x)
    d = critical(len(x), k) * stdev(x) / len(x) ** 0.5
    return [round(y, 7) for y in (a, a - d, a + d)]


def records(name):
    for start in range(0, 320, 16):
        with (root / f"fresh-{start}" / (name + ".csv")).open() as f:
            yield from csv.DictReader(f)


def save(name, rows):
    with (out / (name + ".csv")).open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def analyze(name, keys, idkey, fields):
    data = {}
    for r in records(name):
        key = tuple(int(r[x]) for x in keys) + (
            r["case"].replace("rotate", "").replace("fixed", "") or "base",
        )
        group = data.setdefault(key, {})
        ix = int(r[idkey])
        arm = r["case"][:3]
        assert (ix, arm) not in group
        group[ix, arm] = [float(r[x]) for x in fields]
    summary = [
        keys + ["history", "n", "metric", "fixed", "rotate", "difference", "lower95", "upper95"]
    ]
    primary = [["endpoint", "estimate", "lowerAdjusted", "upperAdjusted"]]
    seeds = [["seed", "capacity", "fixedI", "fixedM", "rotateI", "rotateM"]]
    for key, g in sorted(data.items()):
        n = 320 if name == "blocks" else 2560 // key[0]
        start = 101001 if name == "blocks" else 0
        idx = range(start, start + n)
        assert len(g) == 2 * n
        pairs = [(g[i, "fix"], g[i, "rot"]) for i in idx]
        base = name == "blocks" and key[0] == 12 and key[-1] == "base"
        if base:
            seeds.extend(
                [
                    [i, key[1], *[round(v, 5) for v in a[:2] + b[:2]]]
                    for i, (a, b) in zip(idx, pairs)
                ]
            )
            if key[1] == 2:
                primary.append(["fixedI-M2", *interval([x[0] - x[1] for x, y in pairs], 3)])
            if key[1] in (2, 3):
                primary.append(
                    ["rotate-fixedM" + str(key[1]), *interval([y[1] - x[1] for x, y in pairs], 3)]
                )
        for j, m in enumerate(fields):
            a, b = zip(*[(x[j], y[j]) for x, y in pairs])
            summary.append(
                [
                    *key,
                    n,
                    m,
                    round(mean(a), 7),
                    round(mean(b), 7),
                    *interval([y - x for x, y in zip(a, b)]),
                ]
            )
    if name == "blocks":
        assert len(data) == 80 and len(primary) == 4
        save("primary", primary)
        save("paired", seeds)
        print(primary)
    else:
        assert len(data) == 10
    save(name, summary)


analyze(
    "blocks",
    ["deadline", "capacity"],
    "seed",
    ["individual", "maximum", "full", "exactGap"]
    + [r + k for r in rules for k in ("", "Bill", "Fees", "T", "R")],
)
analyze("pool", ["size", "capacity"], "block", ["isolated", "pooled"])
