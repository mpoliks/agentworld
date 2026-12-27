"""Summarize one history at a time. Keep zero-bid games in the denominator."""

import sys
from pathlib import Path
from statistics import mean

from scripts.astra.bid_summary import estimate, read, write
from scripts.astra.venue_learning import CELLS, N


def group(rows, arm, start, end):
    for r in rows:
        if r["targeted"] + r["broadcast"] + r["orders"] != 1:
            raise ValueError("invalid invitation type")
    subset = rows[start - 1 : end]
    if arm != "fixed":
        yield arm, subset
        return
    for label in ("targeted", "broadcast"):
        selected = [r for r in subset if r[label]]
        if len(selected) * 2 != len(subset):
            raise ValueError("unbalanced schedule")
        yield label, selected


def collect(folder):
    data = {}
    for i in range(N):
        history = read(folder, i, CELLS)
        for (arm, mode), rows in history.items():
            for start, end in ((1, 10), (41, 60)):
                for label, sample in group(rows, arm, start, end):
                    key = (f"{start}-{end}", label, mode)
                    values = data.setdefault(
                        key, {k: [] for k in (*sample[0], "helper_total", "disagreement")}
                    )
                    for k in sample[0]:
                        values[k].append(mean(r[k] for r in sample))
                    values["helper_total"].append(mean(r["joint"] - r["buyer"] for r in sample))
                    values["disagreement"].append(mean(r["orders"] != r["formed"] for r in sample))
    return data


def run(folder, dest):
    data = collect(folder)
    means = []
    pairs = []
    for (window, label, mode), values in data.items():
        avg = {k: mean(v) for k, v in values.items()}
        for name, num, den in (
            ("bid_rate", "attempts", "eligible"),
            ("win_rate", "accepted", "attempts"),
        ):
            avg[name] = avg[num] / avg[den] if avg[den] else ""
        meta = {"window": window, "condition": label, "mode": mode}
        means.append(meta | avg)
        if mode != "separate":
            continue
        for baseline in ("pooled", "random"):
            other = data.get((window, label, baseline))
            if other is None:
                continue
            for k, v in values.items():
                diffs = [x - y for x, y in zip(v, other[k], strict=True)]
                pairs.append(meta | {"baseline": baseline, "metric": k} | estimate(diffs))
    dest.mkdir()
    write(dest / "windows.csv", means)
    write(dest / "contrasts.csv", pairs)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
