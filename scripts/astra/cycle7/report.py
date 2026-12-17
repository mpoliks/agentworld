"""One row per seed before inference. Survival conditioned on active at t=0."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

raw, out = map(Path, sys.argv[1:])


def save(name, rows):
    with (out / (name + ".csv")).open("w") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


def ci(x, k=1):
    a = mean(x)
    d = t.ppf(1 - 0.025 / k, len(x) - 1) * stdev(x) / len(x) ** 0.5
    return [round(float(v), 8) for v in (a, a - d, a + d)]


surv = [["panel", "arm", "epochs", "founders", "unbroken", "conditional"]]
effects = [["seed", "excess", "funding", "continuity", "residual"]]
bases = []
for panel, n, duration in [("held", 192, 100), ("long", 32, 1000), ("million", 16, 10000)]:
    data = []
    for i in range(n):
        job = json.loads((raw / panel / f"{i:05}.json").read_text())
        e, r = job["e"], job["result"]
        assert e["seed"] == 112001 + i and job["config"]["days"] == 100 * duration
        if panel == "held":
            bases.append(e)
            effects.append(
                [
                    e["seed"],
                    e["D"],
                    r["quarter"]["active"] - r["fixed"]["active"],
                    r["quarter"]["continuous"] - r["mixed"]["continuous"],
                    r["stopLearn"]["post"] - r["stopCorrect"]["post"],
                ]
            )
            assert r["unaware"]["active"] == r["fixed"]["active"]
            assert r["imagined"]["active"] == r["quarter"]["active"]
            assert r["quarter"]["active"] == float(e["D"] > 0)
            assert r["short"]["active"] == r["fixed"]["active"] == r["current"]["active"]
            assert r["stopCorrect"]["post"] == r["fixed"]["active"]
        else:
            assert bases[i] == e
        data.append(r)
    keys = list(data[0]["fixed"])
    table = [
        [
            "arm",
            "n",
            *keys,
            "sdActive",
            "neverFunded",
            "sometimes",
            "always",
            "upWithdrawal",
            "downEntry",
            "pairedLateEarly",
            "lo95",
            "hi95",
        ]
    ]
    for arm in data[0]:
        rows = [r[arm] for r in data]

        def vals(k,rows=rows):
            return [r[k] for r in rows]

        founders = [r for r in rows if r["initial"]]
        for epoch in sorted(
            set(
                [1, 5, 10, 20, 50, 100, duration]
                + [x for x in (200, 500, 1000, 2000, 5000) if x <= duration]
            )
        ):
            left = sum(x["firstFail"] >= epoch for x in founders)
            surv.append(
                [panel, arm, epoch, len(founders), left, left / len(founders) if founders else ""]
            )
        table.append(
            [
                arm,
                n,
                *[round(mean(vals(k)), 8) for k in keys],
                round(stdev(vals("active")), 7),
                sum(x == 0 for x in vals("active")),
                sum(0 < x < 1 for x in vals("active")),
                sum(vals("continuous")),
                *[
                    sum(vals(a)) / sum(vals(b)) if sum(vals(b)) else ""
                    for a, b in [("leave", "up"), ("join", "down")]
                ],
                *ci([x["late"] - x["early"] for x in rows]),
            ]
        )
    save(panel, table)
save("paired", effects)
save("survival", surv)
primary = [["endpoint", "estimate", "lowerAdjusted", "upperAdjusted", "threshold"]]
for i, h in enumerate([0.125, 0.125, 0.075], 2):
    primary.append([effects[0][i], *ci([row[i] for row in effects[1:]], 3), h])
save("primary", primary)
print(primary)
