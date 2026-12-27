"""One observation per matched history. Checkpoint integrity before scoring."""

import csv
import sys
from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import mean

from scripts.astra.bid_summary import estimate, write
from scripts.astra.exposure import ARMS, CELLS, N, T, dates, game

WINDOWS = ((21, 40), (41, 100), (101, 120), (21, 120))


def read(folder, i):
    data = {key: [] for key in CELLS}
    scheduled = dates(i)
    with (folder / f"{i:02}.csv").open() as stream:
        for record in csv.DictReader(stream):
            arm = record.pop("arm")
            rows = data[int(record.pop("head")), arm]
            t = int(record.pop("t"))
            if int(record.pop("history")) != i or t != len(rows) + (1 if arm in ARMS else 21):
                raise ValueError("history or time mismatch")
            r = {k: float(v) for k, v in record.items()}
            forced = t in scheduled and arm in ("broadcast", "target")
            if r["forced"] != forced or (
                forced and r["targeted" if arm == "target" else "broadcast"] != 1
            ):
                raise ValueError("assignment mismatch")
            if (
                r["targeted"] + r["broadcast"] + r["orders"] != 1
                or not 0 <= r["accepted"] <= r["attempts"] <= r["eligible"]
            ):
                raise ValueError("invalid action counts")
            r["helper_total"] = sum(r[h] for h in game.HELPERS)
            if not isclose(r["joint"], r["buyer"] + r["helper_total"], abs_tol=1e-8):
                raise ValueError("balance mismatch")
            rows.append(r)
    for (head, arm), rows in data.items():
        if len(rows) != (T if arm in ARMS else T - 20):
            raise ValueError("incomplete")
        if arm in ARMS and rows[:3] != data[head, "free"][:3]:
            raise ValueError("warmup mismatch")
    return data


def aggregate(folder):
    samples = defaultdict(lambda: defaultdict(list))
    for i in range(N):
        for (head, arm), rows in read(folder, i).items():
            if arm in ARMS:
                for k in ("forced", "targeted", "broadcast", "orders"):
                    samples["1-20", head, arm][k].append(mean(r[k] for r in rows[:20]))
            for start, end in WINDOWS:
                window = rows[-100:][start - 21 : end - 20]
                cell = samples[f"{start}-{end}", head, arm]
                for k in window[0]:
                    if k != "forced":
                        cell[k].append(mean(r[k] for r in window))
                cell["majority"].append(int(cell["targeted"][-1] > 0.5))
    return samples


def run(folder, out):
    samples = aggregate(folder)
    early, means, pairs = [], [], []
    for (window, head, arm), cell in samples.items():
        meta = {"window": window, "head": head, "arm": arm}
        row = meta | {k: mean(v) for k, v in cell.items()}
        if window == "1-20":
            early.append(row)
            continue
        means.append(row)
        if arm == "free":
            continue
        for baseline in ("free", "broadcast") if arm == "target" else ("free",):
            reference = samples[window, head, baseline]
            for k, values in cell.items():
                diff = [x - y for x, y in zip(values, reference[k], strict=True)]
                pairs.append(meta | {"baseline": baseline, "metric": k} | estimate(diff))
    out.mkdir()
    for name, rows in (("exposure", early), ("windows", means), ("contrasts", pairs)):
        write(out / f"{name}.csv", rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
