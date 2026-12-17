"""Recompute paired effects directly from pilot seed rows, without using contrasts."""

import csv
import json
from math import sqrt
from statistics import mean, stdev

from scipy.stats import nct, t

with open("outputs/astra/cycle5/windows.csv") as f:
    rows = [r for r in csv.DictReader(f) if r["case"] == "pair-forget" and r["phase"] == "late"]
arms = {a: {int(r["seed"]): r for r in rows if r["arm"] == a} for a in ["remove", "rotate"]}
assert set(arms["remove"]) == set(arms["rotate"]) == set(range(98001, 98009))
results = {}
for key in ["D", "bestGap", "knowledge", "total"]:
    x, y = [[float(v[i][key]) for i in sorted(v)] for v in arms.values()]
    d = [b - a for a, b in zip(x, y, strict=True)]
    half = t.ppf(0.975, 7) * stdev(d) / sqrt(8)
    results[key] = {
        "remove": mean(x),
        "rotate": mean(y),
        "delta": mean(d),
        "sd": stdev(d),
        "lo": mean(d) - half,
        "hi": mean(d) + half,
    }


def power(n, effect, sd):
    q = t.ppf(0.975, n - 1)
    shift = sqrt(n) * effect / sd
    return nct.sf(q, n - 1, shift) + nct.cdf(-q, n - 1, shift)


for factor in [1, 2, 3]:
    spread = results["bestGap"]["sd"] * factor
    results[str(factor)] = {
        "power_at_02": power(96, 0.02, spread),
        "power_at_pilot": power(96, results["bestGap"]["delta"], spread),
        "n02": next(i for i in range(2, 1000) if power(i, 0.02, spread) >= 0.8),
    }
print(json.dumps(results, indent=2))
