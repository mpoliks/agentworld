"""One observation per exogenous history. Extensions share initial seeds."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

raw, out = map(Path, sys.argv[1:])


def write(name, rows):
    with (out / (name + ".csv")).open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def ci(x, k=1):
    a = mean(x)
    w = t.ppf(1 - 0.025 / k, len(x) - 1) * stdev(x) / len(x) ** 0.5
    return [round(float(y), 8) for y in (a, a - w, a + w)]


hyp = [
    ("bare", "isolate", "yes", 0.15),
    ("bare", "buffer", "active", 0.12),
    ("commonStock", "splitStock", "active", 0.02),
]
contrasts = [["panel", "arm", "minus", "measure", "estimate", "low95", "high95"]]
origins = []
for panel, n, T in [("held", 192, 1000), ("long", 32, 10000), ("extended", 8, 100000)]:
    data = []
    for i in range(n):
        job = json.loads((raw / panel / f"{i:05}.json").read_text())
        o = job["o"]
        assert o["seed"] == 121001 + i and job["config"]["T"] == T
        if panel == "held":
            origins.append(o)
        else:
            assert origins[i] == o
        r = job["result"]
        assert abs(r["bare"]["yes"] - (o["n"] / 8 if 0.94 * 5 * o["p"] >= 1 else 0)) < 1e-8
        data.append(r)
    keys = list(data[0]["bare"])
    rows = [
        ["arm", "n", *keys, "continuous", "lapse", "reconstruction", "meanSecureGainVsBareNone"]
    ]
    for arm in data[0]:
        rr = [r[arm] for r in data]
        rows.append(
            [
                arm,
                n,
                *[round(mean(row[k] for row in rr), 8) for k in keys],
                sum(x["active"] == 1 for x in rr),
                sum(x["stops"] > 0 for x in rr),
                sum(x["rebuilt"] > 0 for x in rr),
                round(
                    mean(x["secure"] - r["none"]["secure"] for x, r in zip(rr, data, strict=True))
                    / 8,
                    8,
                ),
            ]
        )
    write(panel, rows)
    if panel == "held":
        primary = [
            ["arm", "minus", "measure", "estimate", "lowerAdjusted", "upperAdjusted", "minimum"]
        ]
        paired = [["seed", "n", "hazard", "exposure", "buffer", "common"]]
        for a, b, k, h in hyp:
            primary.append([a, b, k, *ci([r[a][k] - r[b][k] for r in data], 3), h])
        for o, r in zip(origins, data, strict=True):
            paired.append([o["seed"], o["n"], o["p"], *[r[a][k] - r[b][k] for a, b, k, h in hyp]])
        write("primary", primary)
        write("paired", paired)
        print(primary)
    for a, b in [
        ("bare", "none"),
        ("bare", "always"),
        ("buffer", "bare"),
        ("buffer", "bufferNone"),
        ("splitStock", "splitNone"),
        ("commonStock", "splitStock"),
        ("split", "bare"),
        ("special", "bare"),
        ("deep", "bare"),
        ("deep", "deepFlat"),
        ("stock", "buffer"),
        ("private", "bare"),
        ("cheap", "bare"),
        ("combined", "combinedNone"),
    ]:
        if a not in data[0] or b not in data[0]:
            continue
        for k in [
            "yes",
            "active",
            "units",
            "welfare",
            "secure",
            "worst",
            "nominal",
            "power",
            "upstream",
            "idle",
            "stock",
        ]:
            contrasts.append([panel, a, b, k, *ci([r[a][k] - r[b][k] for r in data])])
write("contrasts", contrasts)
