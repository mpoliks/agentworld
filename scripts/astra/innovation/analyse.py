"""Paired comparisons. One observation per seed, full costs during search."""

import csv
import sys
from pathlib import Path

import numpy as np

from .run import ARMS, FIELDS


def load(folder):
    values = []
    for seed in [928100, 928164]:
        with np.load(folder / f"{seed}.npz") as f:
            assert np.array_equal(f["seeds"], np.arange(seed, seed + 64))
            values.append(f["data"])
    return dict(zip(ARMS, np.concatenate(values, axis=1), strict=True))


def metrics(x, base):
    r = {}
    for phase, start, end in [
        ("all", 0, 192),
        ("early", 0, 32),
        ("late", 160, 192),
        ("fresh", 192, 193),
    ]:
        for i, k in enumerate(FIELDS):
            r[phase + "_" + k] = x[:, start:end, i].mean(axis=1)
    private = x[:, :192, 4]
    r["found64"] = (private[:, :64] > 0).any(axis=1).astype(float)
    r["found"] = (private > 0).any(axis=1).astype(float)
    r["majority"] = (private > 0.5).any(axis=1).astype(float)
    r["lost_majority"] = r["majority"] * (private[:, -1] <= 0.5)
    r["end_majority"] = (private[:, -1] > 0.5).astype(float)
    success = np.ones(len(x), bool)
    for t in (160, 176):
        success &= ((x[:, t : t + 16, 0] - base[:, t : t + 16, 0]).mean(axis=1) >= 0.25) & (
            x[:, t : t + 16, 1].mean(axis=1) >= 0.75
        )
    r["transition"] = success.astype(float)
    r["other_transition"] = r["transition"] * (1 - r["majority"])
    r["never_private_transition"] = r["transition"] * (1 - r["found"])
    r["fresh_pass"] = ((x[:, 192, 0] - base[:, 192, 0] >= 0.25) & (x[:, 192, 1] >= 0.75)).astype(
        float
    )
    r["repeat_pass"] = r["fresh_pass"] * success
    return r


def summary(x, primary=False):
    m = x.mean()
    se = x.std(ddof=1) / np.sqrt(128)
    half = se * (2.426104917 if primary else 1.97882)
    return [
        *np.round([m, se, m - half, m + half, np.median(x)], 9),
        int(sum(x > 1e-10)),
        int(sum(abs(x) <= 1e-10)),
        int(sum(x < -1e-10)),
    ]


def write(folder, out):
    d = load(folder)
    m = {a: metrics(x, d["always"]) for a, x in d.items()}
    keys = (
        ("diverse", "uniform", "found64"),
        ("prize", "risk", "all_net"),
        ("uniform", "drift", "late_net"),
    )
    prim = [m[a][k] - m[b][k] for a, b, k in keys]
    with (out / "effects.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["arm", "metric", "mean", "se", "low", "high", "median", "positive", "ties", "negative"]
        )
        for (a, b, k), v in zip(keys, prim, strict=True):
            w.writerow(["primary " + a + "-" + b, k, *summary(v, True)])
        for a in ARMS:
            for k, v in m[a].items():
                w.writerow([a, k, *summary(v)])
        for a, b in [
            ("central", "uniform"),
            ("central_diverse", "diverse"),
            ("diverse", "uniform"),
            ("fee", "free"),
            ("risk", "fee"),
            ("risk", "fixed_risk"),
            ("prize", "risk"),
            ("uniform", "individual"),
            ("uniform", "drift"),
        ]:
            for k, v in m[a].items():
                w.writerow([a + "-" + b, k, *summary(v - m[b][k])])
    with (out / "histories.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["seed", "arm", *m["uniform"]])
        for a in ARMS:
            w.writerows(zip(range(928100, 928228), [a] * 128, *m[a].values(), strict=True))
    with (out / "path.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["arm", "generation", *FIELDS])
        for a, v in d.items():
            for i, row in enumerate(v[0], 1):
                w.writerow([a, i if i <= 192 else "fresh", *np.round(row, 8)])


if __name__ == "__main__":
    write(*map(Path, sys.argv[1:]))
