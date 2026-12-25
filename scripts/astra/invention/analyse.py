"""One statistical observation per history."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from .run import ARMS, CUTS, METRICS


def estimate(x):
    assert x.shape == (128,)
    m = x.mean()
    se = x.std(ddof=1) / np.sqrt(128)
    half = 1.97882 * se
    return [round(v, 8) for v in (m, se, m - half, m + half, np.median(x), x.min(), x.max())] + [
        int((x > 1e-10).sum()),
        int((np.abs(x) <= 1e-10).sum()),
        int((x < -1e-10).sum()),
    ]


def analyse(folder, out):
    saved = {}
    rules = {}
    with (
        (out / "effects.csv").open("x", newline="") as f,
        (out / "representative.csv").open("x", newline="") as rep,
    ):
        w = csv.writer(f, lineterminator="\n")
        r = csv.writer(rep, lineterminator="\n")
        w.writerow(
            [
                "generation",
                "arm",
                "comparison",
                "metric",
                "mean",
                "se",
                "low",
                "high",
                "median",
                "minimum",
                "maximum",
                "positive",
                "ties",
                "negative",
            ]
        )
        r.writerow(["generation", "arm", "cut", *METRICS])
        for g in (40, 80, 120, 160):
            rules[g] = json.loads((folder / f"rules-{g}.json").read_text())
            with np.load(folder / f"{g}.npz") as data:
                assert np.array_equal(data["seeds"], np.arange(923100, 923228))
                for arm in ARMS:
                    a = data[arm]
                    for i, c in enumerate(CUTS):
                        r.writerow([g, arm, c, *a[i, 0]])
                        for j, k in enumerate(METRICS):
                            x = a[0, :, j] - a[i, :, j] if i else a[0, :, j]
                            w.writerow([g, arm, "intact-" + c if i else c, k, *estimate(x)])
                    saved[g, arm] = a[0, :, 0] - a[-1, :, 0]
                    if arm in ("individual", "team"):
                        for control in (arm + "_local", "frozen", "drift"):
                            w.writerow(
                                [
                                    g,
                                    arm,
                                    "trained-" + control,
                                    "net",
                                    *estimate(a[0, :, 0] - data[control][0, :, 0]),
                                ]
                            )
    with (out / "rules.json").open("x") as f:
        json.dump(rules, f, sort_keys=True)
    for arm in ARMS:
        print(
            arm,
            "positive at 120 and 160",
            sum((saved[120, arm] > 1e-10) & (saved[160, arm] > 1e-10)),
        )


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
