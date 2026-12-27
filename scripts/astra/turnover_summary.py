"""One paired observation per independent history."""

import csv
import sys
from collections import defaultdict
from math import isclose
from pathlib import Path
from statistics import mean

from scripts.astra import hiring_retry as retry
from scripts.astra import hiring_turnover as turnover
from scripts.astra.bid_summary import estimate, write

STUDIES = {
    "retry": (retry, [(101, 120)]),
    "turnover": (turnover, [(21, 60), (61, 100), (101, 140), (141, 160)]),
}


def read(folder, i, name):
    module, _ = STUDIES[name]
    data = {(h, r, a): [] for h in (10, 25) for r in module.RULES for a in ("free", "target")}
    dates = retry.schedule(i, name)
    with (folder / f"{i:02}.csv").open() as stream:
        for record in csv.DictReader(stream):
            arm = record.pop("arm")
            rows = data[int(record.pop("head")), record.pop("rule"), arm]
            t = int(record.pop("t"))
            if int(record.pop("history")) != i or t != len(rows) + 1:
                raise ValueError("history mismatch")
            r = {k: float(v) for k, v in record.items()}
            if r["forced"] != (t in dates and arm == "target") or (
                r["forced"] and not r["targeted"]
            ):
                raise ValueError("assignment mismatch")
            if (
                r["targeted"] + r["broadcast"] + r["orders"] != 1
                or not 0 <= r["accepted"] <= r["attempts"] <= r["eligible"]
            ):
                raise ValueError("action mismatch")
            r["helper_total"] = sum(r[h] for h in retry.game.HELPERS)
            if not isclose(r["joint"], r["buyer"] + r["helper_total"], abs_tol=1e-8):
                raise ValueError("balance mismatch")
            rows.append(r)
    for (head, rule, arm), rows in data.items():
        if len(rows) != module.T:
            raise ValueError("incomplete")
        common = 30 if name == "turnover" else 21
        if rows[:common] != data[head, module.RULES[0], arm][:common]:
            raise ValueError("early divergence")
        if rule == "synchronous" and rows[60:] != data[head, rule, "free"][60:]:
            raise ValueError("synchronous mismatch")
        if name == "turnover":
            for t, r in enumerate(rows, 1):
                expected = 0 if rule == "continuous" else max(0, (t - 21) // 40)
                if r["youngest_generation"] != expected:
                    raise ValueError("incomplete replacement")
    return data


def run(folder, out, name):
    module, windows = STUDIES[name]
    values = defaultdict(lambda: defaultdict(list))
    paths = defaultdict(list)
    for i in range(retry.N):
        data = read(folder, i, name)
        for h in (10, 25):
            for rule in module.RULES:
                for start, end in windows:
                    a, b = (data[h, rule, arm][start - 1 : end] for arm in ("target", "free"))
                    key = (h, rule, f"{start}-{end}")
                    for k in (
                        "targeted",
                        "formed",
                        "buyer",
                        "helper_total",
                        "joint",
                        "value",
                        "missing",
                    ):
                        if k in a[0]:
                            values[key][k].append((mean(r[k] for r in a), mean(r[k] for r in b)))
                    paths[key].append(
                        (
                            any(x["targeted"] != y["targeted"] for x, y in zip(a, b, strict=True)),
                            a[0].get("same_state"),
                            a[-1].get("same_state"),
                        )
                    )
    rows = []
    checks = []
    for (h, rule, w), metrics in values.items():
        meta = {"head": h, "rule": rule, "window": w}
        for k, v in metrics.items():
            rows.append(
                meta
                | {"metric": k, "exposed": mean(a for a, b in v), "free": mean(b for a, b in v)}
                | estimate([a - b for a, b in v])
            )
        if name == "turnover":
            different, first, last = zip(*paths[h, rule, w], strict=True)
            checks.append(
                meta
                | {
                    "different_sequences": sum(different),
                    "equal_before_first": sum(first),
                    "equal_before_last": sum(last),
                    "upper_if_zero": 1 - 0.05 ** (1 / retry.N) if not any(different) else "",
                }
            )
    out.mkdir()
    write(out / "contrasts.csv", rows)
    if name == "retry":
        for h in (10, 25):
            d = {r: [a - b for a, b in values[h, r, "101-120"]["targeted"]] for r in retry.RULES}
            interaction = [
                (b - a) - (y - x)
                for a, b, x, y in zip(
                    d["retry20"], d["retry40"], d["voluntary20"], d["voluntary40"], strict=True
                )
            ]
            checks.append({"head": h} | estimate(interaction))
    write(out / ("interaction.csv" if name == "retry" else "paths.csv"), checks)


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
