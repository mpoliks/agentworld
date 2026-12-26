"""Price sensitivity and paired effects. Each row uses independent histories."""

import csv
import sys
from pathlib import Path

import numpy as np
from scipy.stats import t

from .analyse import HOLD, RESTORE, SAVE


def report(folder):
    with (folder / "checks.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            ["sample", "measure", "n", "mean", "low", "high", "median", "positive", "negative"]
        )
        for src in ("primary", "repeat"):
            d = np.genfromtxt(folder / (src + ".csv"), delimiter=",", names=True)
            assert len(d) == 128

            def emit(k, x, alpha=0.05, src=src):
                m = x.mean()
                h = x.std(ddof=1) * t.ppf(1 - alpha / 2, len(x) - 1) / np.sqrt(len(x))
                w.writerow(
                    [
                        src,
                        k,
                        len(x),
                        m,
                        m - h,
                        m + h,
                        np.median(x),
                        (x > 1e-10).sum(),
                        (x < -1e-10).sum(),
                    ]
                )

            for key in ("paid", "obsolescence", "replacement"):
                emit(key, d[key], 0.05 / 3)
            gross = d["paid"] + SAVE + HOLD + RESTORE
            emit("storage_price", (gross - SAVE - RESTORE) / 512)
            for k, sub in [
                ("all", gross),
                ("prior", gross[d["prior"] == 1]),
                ("other", gross[d["prior"] == 0]),
            ]:
                benefit = sub.mean() - RESTORE
                print(
                    src,
                    k,
                    len(sub),
                    "gross",
                    sub.mean(),
                    "outage probability",
                    (SAVE + HOLD) / benefit if benefit > 0 else "no break-even",
                )
            if src == "repeat":
                for k in ("reload_1", "reload_2"):
                    emit(k, d[k])
                for phase in ("early", "late"):
                    for measure in ("majority", "net", "share"):

                        def pick(n, k, d=d, phase=phase, measure=measure):
                            return d[f"{phase}_{n}_{k}_{measure}"]

                        for n in (0, 12, 24):
                            for k in (0, 1, 6):
                                emit(f"{phase}_{n}_{k}_{measure}", pick(n, k))
                        delta = pick(24, 1) - pick(0, 1)
                        emit(f"{phase}_{measure}_contrast", delta)
                        emit(f"{phase}_{measure}_interaction", delta - (pick(24, 0) - pick(0, 0)))


if __name__ == "__main__":
    report(Path(sys.argv[1]))
