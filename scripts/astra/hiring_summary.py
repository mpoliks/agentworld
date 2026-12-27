"""Integrity checks and matched history summaries for hiring memory."""

import csv
import sys
from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import mean

from scripts.astra.bid_summary import estimate, write
from scripts.astra.hiring_memory import CELLS, N, T, dates, game

WINDOWS = ((21, 40), (41, 60), (61, 100), (101, 120), (21, 120))
GROUPS = [(h, r) for h, r, a in CELLS if a == "free"]


def read(folder, i):
    data = {key: [] for key in CELLS}
    scheduled = dates(i)
    with (folder / f"{i:02}.csv").open() as stream:
        for record in csv.DictReader(stream):
            arm = record.pop("arm")
            rows = data[int(record.pop("head")), record.pop("rule"), arm]
            t = int(record.pop("t"))
            if int(record.pop("history")) != i or t != len(rows) + 1:
                raise ValueError("history or time mismatch")
            r = {k: float(v) for k, v in record.items()}
            forced = t in scheduled and arm == "target"
            if r["forced"] != forced or (forced and not r["targeted"]):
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
    for (head, rule, arm), rows in data.items():
        if len(rows) != T:
            raise ValueError("incomplete")
        common = {"last20": 21, "last40": 41, "delete": 60, "reset": 60}.get(rule, 40)
        if (
            rows[:common] != data[head, "all", arm][:common]
            or rows[:3] != data[head, "all", "free"][:3]
        ):
            raise ValueError("premature difference")
    if data[10, "reset", "free"][60:] != data[10, "reset", "target"][60:]:
        raise ValueError("effect survived full reset")
    return data


def aggregate(folder):
    samples = defaultdict(lambda: defaultdict(list))
    for i in range(N):
        data = read(folder, i)
        for start, end in WINDOWS:
            for head, rule in GROUPS:
                cell = samples[f"{start}-{end}", head, rule]
                a, b = (data[head, rule, arm][start - 1 : end] for arm in ("target", "free"))
                for k in a[0]:
                    if k != "forced":
                        cell[k].append((mean(r[k] for r in a), mean(r[k] for r in b)))
                cell["any_target_difference"].append(
                    (int(any(x["targeted"] != y["targeted"] for x, y in zip(a, b, strict=True))), 0)
                )
    return samples


def run(folder, out):
    samples = aggregate(folder)
    contrasts = []
    attenuation = []
    paths = []
    for (window, head, rule), metrics in samples.items():
        meta = {"window": window, "head": head, "rule": rule}
        for k, values in metrics.items():
            if k == "any_target_difference":
                paths.append(
                    meta
                    | {
                        "different_sequences": sum(x for x, _ in values),
                        "different_shares": sum(x != y for x, y in metrics["targeted"]),
                    }
                )
                continue
            row = {
                "metric": k,
                "exposed": mean(a for a, b in values),
                "free": mean(b for a, b in values),
            }
            contrasts.append(meta | row | estimate([a - b for a, b in values]))
        if rule != "all":
            ref = samples[window, head, "all"]["targeted"]
            attenuation.append(
                meta
                | estimate(
                    [
                        (a - b) - (x - y)
                        for (a, b), (x, y) in zip(metrics["targeted"], ref, strict=True)
                    ]
                )
            )
    out.mkdir()
    write(out / "contrasts.csv", contrasts)
    write(out / "paths.csv", paths)
    write(out / "relative_to_cumulative.csv", attenuation)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
