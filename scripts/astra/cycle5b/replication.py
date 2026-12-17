"""Read only complete panels. Preserve seed pairings across horizons."""

import csv
import json
import sys
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

raw, dest = map(Path, sys.argv[1:])
src = Path(__file__).parent
records = []
pairs = {}
stats = []


def save(name, rows):
    with (dest / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summarize(name, key, x, y):
    d = [b - a for a, b in zip(x, y, strict=True)]
    h = t.ppf(0.975, len(d) - 1) * stdev(d) / sqrt(len(d))
    stats.append(
        {
            "panel": name,
            "metric": key,
            "n": len(d),
            "reference": mean(x),
            "comparison": mean(y),
            "delta": mean(d),
            "lo": mean(d) - h,
            "hi": mean(d) + h,
            "positive": sum(v > 0 for v in d),
        }
    )


for name in ["bench", "primary", "long"]:
    plan = json.loads((src / (name + ".json")).read_text())
    panel = {}
    for i, c in enumerate(plan):
        obj = json.loads((raw / name / f"{i:05}.json").read_text())
        assert obj["config"] == c
        a, b = obj["rows"]
        assert [a["name"], b["name"]] == ["remove", "rotate"]
        for arm in [a, b]:
            v = arm["windows"]["late"]
            records.append(
                {
                    "panel": name,
                    "seed": c["seed"],
                    "arm": arm["name"],
                    "T": c["T"],
                    "D": v["D"],
                    "G": v["bestGap"],
                    "K": v["knowledge"],
                    "W": arm["total"] / c["T"],
                    "total": arm["total"],
                    "setup": arm["totalSetup"],
                    "training": arm["totalCost"],
                    "seconds": obj["seconds"],
                    "MiB": obj["MiB"],
                }
            )
        panel[c["seed"]] = records[-2:]
    if name == "bench":
        continue
    for key in ["G", "D", "K", "W", "total", "setup", "training"]:
        x, y = [[r[j][key] for r in panel.values()] for j in [0, 1]]
        summarize(name, key, x, y)
        pairs[name, key] = [b - a for a, b in zip(x, y, strict=True)]
for key in ["G", "D", "K", "W"]:
    a, b = pairs["primary", key][:8], pairs["long", key]
    summarize("extension", key, a, b)
save("paired.csv", records)
save("replication.csv", stats)
