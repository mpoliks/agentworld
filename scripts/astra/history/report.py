"""Fresh replication summary, two-sided paired 95% intervals."""

import csv
import sys
from pathlib import Path
from statistics import mean, median, stdev


def report(folder):
    with (folder / "repeat.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert [int(r["seed"]) for r in rows] == list(range(925100, 925228))
    with (folder / "repeat_summary.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "majority",
                "metric",
                "n",
                "mean",
                "low",
                "high",
                "median",
                "negative",
                "ties",
                "positive",
            ]
        )
        for group in ("all", "1", "0"):
            for k in list(rows[0])[2:]:
                v = [
                    float(r[k]) for r in rows if group == "all" or r["marker_majority_224"] == group
                ]
                n = len(v)
                # Critical values t(127), t(25), t(101) for the observed group sizes.
                half = {128: 1.97882, 26: 2.05954, 102: 1.98373}[n] * stdev(v) / n**0.5
                m = mean(v)
                w.writerow(
                    [
                        group,
                        k,
                        n,
                        m,
                        m - half,
                        m + half,
                        median(v),
                        sum(x < -1e-10 for x in v),
                        sum(abs(x) <= 1e-10 for x in v),
                        sum(x > 1e-10 for x in v),
                    ]
                )


if __name__ == "__main__":
    report(Path(sys.argv[1]))
