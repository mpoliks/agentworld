"""Prespecified paired comparisons. Only the insurance primary is in cumulative units."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t

from .run import ARMS, FIELDS, label

SAVE = 16 * 0.02
HOLD = 16 * 32 * 0.02
RESTORE = 16 * 0.02


def read(folder):
    parts = []
    groups = []
    for s in (926100, 926164):
        with np.load(folder / f"{s}.npz") as f:
            assert np.array_equal(f["seeds"], np.arange(s, s + 64))
            groups.append(f["prior"])
            parts.append(f["result"])
    return dict(zip(map(label, ARMS), np.concatenate(parts, axis=1), strict=True)), np.concatenate(
        groups
    )


def primary(x):
    def gain(n, last):
        return (x[f"{n}-down-reload"][:, :last, 0] - x[f"{n}-down"][:, :last, 0])[:, 32:]

    return {
        "paid": gain(1, 96).sum(axis=1) * 48 - SAVE - HOLD - RESTORE,
        "obsolescence": (gain(2, 64) - gain(1, 64)).mean(axis=1),
        "replacement": (x["2-up-6"][:, :32, 0] - x["2-up-1"][:, :32, 0]).mean(axis=1),
    }


def analyse(folder, out):
    d, prior = read(folder)
    main = primary(d)
    with (out / "primary.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["seed", "prior", *main])
        w.writerows(zip(range(926100, 926228), prior.astype(int), *main.values(), strict=True))
    with (out / "path.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["arm", "generation", *FIELDS])
        for a, v in d.items():
            for i, row in enumerate(v[0], 225):
                w.writerow([a, i, *np.round(row, 8)])
    with (out / "effects.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "comparison",
                "first",
                "last",
                "metric",
                "group",
                "n",
                "mean",
                "low",
                "high",
                "median",
                "positive",
                "ties",
                "negative",
            ]
        )
        critical = {}

        def add(a, start, end, k, x, is_primary=False):
            for group, mask in [
                ("all", np.ones(len(prior), bool)),
                ("prior", prior),
                ("other", ~prior),
            ]:
                y = x[mask]
                n = len(y)
                if n < 2:
                    continue
                alpha = 0.05 / 3 if is_primary and group == "all" else 0.05
                if (n, alpha) not in critical:
                    critical[n, alpha] = t.ppf(1 - alpha / 2, n - 1)
                m = y.mean()
                h = critical[n, alpha] * y.std(ddof=1) / np.sqrt(n)
                w.writerow(
                    [
                        a,
                        start,
                        end,
                        k,
                        group,
                        n,
                        *np.round([m, m - h, m + h, np.median(y)], 8),
                        sum(y > 1e-10),
                        sum(abs(y) <= 1e-10),
                        sum(y < -1e-10),
                    ]
                )

        for k, v in main.items():
            add(
                k,
                225 if k == "replacement" else 257,
                {"paid": 320, "replacement": 256, "obsolescence": 288}[k],
                "primary",
                v,
                True,
            )
        for start, end in [(225, 225), (225, 256), (257, 288), (257, 320), (353, 416)]:
            m = {a: v[:, start - 225 : end - 224] for a, v in d.items()}
            for a, x in m.items():
                for j, k in enumerate(FIELDS):
                    add(a, start, end, k, x[:, :, j].mean(axis=1))
                add(a, start, end, "ever_majority", (x[:, :, 4] > 0.5).any(axis=1).astype(float))
            for n in ("1", "2"):
                for left, right in [
                    ("down-reload", "down"),
                    ("up-reload", "up"),
                    ("down", "up"),
                    ("up-6", "up-1"),
                    ("up-1", "up"),
                    ("up-6", "up"),
                    ("up-24", "up"),
                ]:
                    a, b = n + "-" + left, n + "-" + right
                    add(
                        a + " vs " + b,
                        start,
                        end,
                        "net",
                        (m[a][:, :, 0] - m[b][:, :, 0]).mean(axis=1),
                    )


if __name__ == "__main__":
    analyse(*map(Path, sys.argv[1:]))
