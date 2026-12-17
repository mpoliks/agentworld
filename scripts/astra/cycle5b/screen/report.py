"""Summarize joint accessibility, keeping seed as the paired sampling unit."""

import csv
import hashlib
import json
import sys
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean, quantiles, stdev

src, dest = map(Path, sys.argv[1:])
plan = json.loads(Path(__file__).with_name("pilot.json").read_text())


def save(name, rows):
    with (dest / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


rows = []
timings = []
cases = defaultdict(list)
distribution = defaultdict(list)
for i, cfg in enumerate(plan):
    data = json.loads((src / f"{i:05}.json").read_text())
    assert data["config"] == cfg
    timings.append({"seed": cfg["seed"], "seconds": data["seconds"], "MiB": data["MiB"]})
    for run in data["result"]:
        name = run["c"]["name"]
        probes = run["probes"]
        options = [[v for v in x["choices"] if not v["principal"]] for x in probes]
        assert all(len(v) == 5 for v in options)
        counts = [sum(a["viable"] for a in v) for v in options]
        rec = {
            "seed": cfg["seed"],
            "case": name,
            **run["metrics"],
            "totalW": run["w"],
            "anyViable": mean(n > 0 for n in counts),
            "anyTimely": mean(any(a["timely"] for a in v) for v in options),
            "technicalN": mean(sum(a["tech"] for a in v) for v in options),
            "principalIsBest": mean(p["choices"][0]["principal"] for p in probes),
            **{f"N{k}": counts.count(k) / len(counts) for k in range(6)},
        }
        assert abs(rec["N"] - mean(counts)) < 1e-8
        cases[name].append(rec)
        rows.append(rec)
        for p, opts in zip(probes, options, strict=True):
            for l, choices in [("all", p["choices"]), ("remaining", opts)]:
                for j, a in enumerate(choices):
                    distribution[name, l, j + 1].append(a)
save("screen_seeds.csv", rows)
save("screen_timing.csv", timings)


def avg(values):
    return None if None in values else mean(values)


save(
    "screen.csv",
    [
        {
            "case": name,
            **{k: avg([x[k] for x in vals]) for k in vals[0] if k not in ("seed", "case")},
        }
        for name, vals in cases.items()
    ],
)
ranked = []
for (name, l, j), values in distribution.items():
    record = {"case": name, "set": l, "rank": j, "observations": len(values)}
    for k in ["gap", "K", "R", "T", "tech", "afford", "access", "timely", "viable", "principal"]:
        x = [v[k] for v in values if v[k] is not None]
        record[k] = mean(x) if x else None
        if k in ["R", "T", "gap", "K"]:
            for p in [10, 50, 90]:
                record[k + str(p)] = (
                    quantiles(x, n=10, method="inclusive")[p // 10 - 1] if len(x) > 1 else None
                )
    ranked.append(record)
save("ranks.csv", ranked)
contrasts = []
for a, b in [
    ("rotate", "fixed"),
    ("unlimited", "unlimitedFixed"),
    ("practice", "unlimitedFixed"),
    ("freezeRotateUnlimited", "freezeFixedUnlimited"),
    ("fixed", "never"),
    ("rotate", "neverRotate"),
    ("fixed", "rewire"),
    ("fixed", "random"),
    ("vol40", "vol0"),
    ("portable", "rotate"),
    ("freeCare", "rotate"),
    ("rotate", "unlimited"),
]:
    for k in [
        "G",
        "D",
        "K",
        "A",
        "N",
        "anyViable",
        "W",
        "out",
        "totalW",
        "concentration",
        "minR",
        "minT",
        "instant",
    ]:
        if any(v[k] is None for v in cases[a] + cases[b]):
            continue
        d = [x[k] - y[k] for x, y in zip(cases[a], cases[b], strict=True)]
        h = 2.20098516 * stdev(d) / sqrt(len(d))
        contrasts.append(
            {
                "contrast": a + "-" + b,
                "metric": k,
                "mean": mean(d),
                "lo": mean(d) - h,
                "hi": mean(d) + h,
            }
        )
save("screen_pairs.csv", contrasts)
(dest / "history.sha256").write_text(
    hashlib.sha256((src / "0.jsonl").read_bytes()).hexdigest() + "  0.jsonl\n"
)
