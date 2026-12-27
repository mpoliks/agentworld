"""Aggregate complete paired histories. No game-level inference."""

import csv
import sys
from math import isclose, sqrt
from pathlib import Path
from statistics import mean, quantiles, stdev

from scripts.astra.adaptive_bids import ARMS, N, T, game, variants

BASE = [(a, m) for a in ARMS for m in variants(a)]
EXTRA = [(a, m) for a in ("main", "fixed") for m in ("frozen", "optimistic")]
PAIRS = (
    [(a, "learn", "always") for a in ARMS]
    + [
        (a, m, b)
        for a in ("main", "fixed")
        for m, b in (("learn", "frozen"), ("optimistic", "always"))
    ]
    + [("main", "silent", "always")]
)


def read(folder, i, cells):
    result = {key: [] for key in cells}
    with (folder / f"{i:02}.csv").open() as stream:
        for record in csv.DictReader(stream):
            rows = result[record.pop("arm"), record.pop("mode")]
            if int(record.pop("history")) != i or int(record.pop("t")) != len(rows) + 1:
                raise ValueError("history or game mismatch")
            r = {k: float(v) for k, v in record.items()}
            if not 0 <= r["accepted"] <= r["attempts"] <= r["eligible"] or not isclose(
                r["joint"], r["buyer"] + sum(r[h] for h in game.HELPERS), abs_tol=1e-8
            ):
                raise ValueError("inconsistent accounts")
            rows.append(r)
    if any(len(rows) != T for rows in result.values()):
        raise ValueError("incomplete")
    return result


def estimate(d):
    avg = mean(d)
    half = 1.98525 * stdev(d) / sqrt(len(d))
    q = quantiles(d, n=20, method="inclusive")
    return {
        "delta": avg,
        "low": avg - half,
        "high": avg + half,
        "p05": q[0],
        "median": q[9],
        "p95": q[18],
        "negative": sum(x < -1e-9 for x in d),
        "tied": sum(abs(x) <= 1e-9 for x in d),
        "positive": sum(x > 1e-9 for x in d),
    }


def write(dest, rows):
    with dest.open("x", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in row.items()})


def run(base, extra, out):
    summaries = []
    contrasts = []
    histories = [read(base, i, BASE) | read(extra, i, EXTRA) for i in range(N)]
    for start, end in ((1, 10), (11, 40), (41, 60), (1, 60)):
        estimates = {}
        window = f"{start}-{end}"
        for key in BASE + EXTRA:
            samples = [h[key][start - 1 : end] for h in histories]
            estimates[key] = data = {
                k: [mean(r[k] for r in rows) for rows in samples] for k in samples[0][0]
            }
            means = {k: mean(v) for k, v in data.items()}
            for name, num, den in (
                ("bid_rate", "attempts", "eligible"),
                ("win_rate", "accepted", "attempts"),
            ):
                means[name] = means[num] / means[den] if means[den] else ""
            summaries.append(dict(window=window, arm=key[0], mode=key[1], **means))
        for a, m, b in PAIRS:
            for k, v in estimates[a, m].items():
                d = [x - y for x, y in zip(v, estimates[a, b][k], strict=True)]
                contrasts.append(
                    dict(window=window, arm=a, mode=m, baseline=b, metric=k, **estimate(d))
                )
    out.mkdir()
    write(out / "windows.csv", summaries)
    write(out / "contrasts.csv", contrasts)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
