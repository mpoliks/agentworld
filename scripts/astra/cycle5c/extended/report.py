"""Descriptive recovery, paired policy changes and within-history inequality."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

from scipy.stats import t

root, out = map(Path, sys.argv[1:])
panel = {}
for i in range(64):
    j = json.loads((root / f"{i:05}.json").read_text())
    assert j["seed"] == 101001 + i
    for arm, scenarios in j["result"].items():
        for name, r in scenarios.items():
            n = r.pop("n")
            hist = r.pop("recovery")
            loss = [v / n for v in r.pop("losses")]
            assert sum(hist) == 8 * n and abs(mean(loss) - r["loss"] / n) < 1e-6
            a = {k: v / n for k, v in r.items()}
            a.update({f"day{k}": v / (8 * n) for k, v in enumerate(hist)})
            a["worstPerson"] = max(loss)
            a["bestPerson"] = min(loss)
            panel.setdefault((arm, name), []).append((a, loss))
with (out / "recovery.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        ["arm", "scenario", *a, "benchmark", "deltaLoss", "low95", "high95", "hurt", "helped"]
    )
    for (arm, name), data in sorted(panel.items()):
        assert len(data) == 64
        base = (
            "repeat"
            if name.startswith(("private", "pool", "repeat"))
            else "flat"
            if name == "erosion"
            else "all"
            if name
            in ["outage", "sameCount", "supplier", "institution", "region", "iid", "cluster"]
            else "slots_optimal"
            if "_" in name
            else "links"
        )
        pairs = list(zip(data, panel[arm, base], strict=True))
        d = [x["loss"] - y["loss"] for (x, _), (y, _) in pairs]
        p = [u - v for (_, x), (_, y) in pairs for u, v in zip(x, y)]
        width = t.ppf(0.975, 63) * stdev(d) / 8
        w.writerow(
            [
                arm,
                name,
                *[round(mean(row[k] for row, _ in data), 6) for k in a],
                base,
                *[
                    round(z, 6)
                    for z in [
                        mean(d),
                        mean(d) - width,
                        mean(d) + width,
                        mean(x > 1e-8 for x in p),
                        mean(x < -1e-8 for x in p),
                    ]
                ],
            ]
        )
