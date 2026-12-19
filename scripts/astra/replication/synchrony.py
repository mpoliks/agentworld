"""Collapse paired C5C switch contrasts within each history before uncertainty."""

import csv
import json
import sys
from collections import defaultdict
from itertools import product
from statistics import mean, stdev

from scipy.stats import t


def summarize(rows):
    groups = defaultdict(list)
    for line in rows:
        row = json.loads(line)
        groups[row["mode"], row["c"], row["q"], row["p"]].append(row)
    keys = list(product(("fixed", "rotate"), (2, 3), (0.65, 0.1), (0.25, 0.5, 0.75)))
    assert set(keys) == set(groups)
    for key in keys:
        block = groups[key]
        assert [x["seed"] for x in block] == list(range(101001, 101321))
        record = dict(zip(("menu", "slots", "service", "switch"), key, strict=True))
        record["multi_probe_count"] = sum(x["multi"] for x in block)
        for arm in ("shared", "independent", "never", "always", "board", "delta"):
            for name in ("R", "D", "cost", "full"):
                col = arm + name
                values = [x[col] for x in block]
                avg = mean(values)
                record[col] = round(avg, 9)
                if arm == "delta":
                    half = t.ppf(0.975, 319) * stdev(values) / 320**0.5
                    record[col + "_low"] = round(avg - half, 9)
                    record[col + "_high"] = round(avg + half, 9)
        for scope in ("seed", "buyer"):
            cols = ["deltaD"] if scope == "seed" else [f"deltad{i}" for i in range(8)]
            values = [x[col] for x in block for col in cols]
            record[scope + "_loss"] = sum(v < 0 for v in values)
            record[scope + "_tie"] = values.count(0)
            record[scope + "_gain"] = sum(v > 0 for v in values)
            record[scope + "_min"] = min(values)
            record[scope + "_max"] = max(values)
        yield record


if __name__ == "__main__":
    results = list(summarize(sys.stdin))
    writer = csv.DictWriter(sys.stdout, fieldnames=results[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(results)
