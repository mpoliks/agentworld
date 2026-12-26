"""One vector per independent history. No inference across repeated projects."""

import csv
import sys
from pathlib import Path

import numpy as np

from scripts.astra.invention.analyse import estimate

from .run import ARMS, FIELDS, WINDOWS


def load(folder):
    parts = []
    for seed in (924100, 924164):
        with np.load(folder / f"{seed}.npz") as f:
            assert np.array_equal(f["seeds"], np.arange(seed, seed + 64))
            parts.append(f["values"])
    data = np.concatenate(parts, axis=1)
    assert data.shape == (10, 128, 160, len(FIELDS))
    return dict(zip(ARMS, data, strict=True))


def analyse(folder, out):
    d = load(folder)
    with (out / "path.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["arm", "generation", *FIELDS])
        for a, v in d.items():
            for g, row in enumerate(v[0], 161):
                w.writerow([a, g, *np.round(row, 8)])
    with (out / "effects.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "first",
                "last",
                "arm",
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
        for start, end in WINDOWS:
            m = {a: v[:, start - 161 : end - 160].mean(axis=1) for a, v in d.items()}
            for a in ("stable", "tutor", "local", "blank", "random", "individual"):
                m["archive-" + a] = m["archive"] - m[a]
            for a in ("one_down", "both_down", "board_down"):
                m[a + "-archive"] = m[a] - m["archive"]
            for a, v in m.items():
                for j, k in enumerate(FIELDS):
                    w.writerow([start, end, a, k, *estimate(v[:, j])])
    with (out / "primary.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["history", "archive", "tutor", "net_difference"])
        for seed, (a, b) in enumerate(
            zip(
                d["archive"][:, :64, 0].mean(axis=1),
                d["tutor"][:, :64, 0].mean(axis=1),
                strict=True,
            ),
            924100,
        ):
            w.writerow([seed, a, b, a - b])


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
