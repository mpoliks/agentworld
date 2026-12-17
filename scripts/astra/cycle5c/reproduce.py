"""Exact buyer-subset packing and independent Hall certificate, old panel only."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev


def pack(edges, cap):
    possible = {0}
    for j in range(6):
        for _ in range(cap):
            possible |= {m | 1 << i for m in possible for i, e in enumerate(edges) if j in e}
    return max(m.bit_count() for m in possible)


def hall(edges, cap):
    return 8 - max(
        m.bit_count() - cap * len(set().union(*(e for i, e in enumerate(edges) if m >> i & 1)))
        for m in range(256)
    )


raw, dst = map(Path, sys.argv[1:])
rows = []
for idx in range(12):
    path = f"{idx:05}.json"
    rerun = json.loads((raw / "replay" / path).read_text())
    old = (
        json.loads((raw.parent / "cycle5b/grid" / path).read_text())
        if (raw.parent / "cycle5b/grid" / path).exists()
        else None
    )
    for case in rerun["result"]:
        name = case["c"]["name"]
        if old:
            assert case == next(r for r in old["result"] if r["c"]["name"] == name)
        for t in range(0, 40, 8):
            group = case["probes"][t : t + 8]
            edges = [
                {
                    p["j"]
                    for p in r["choices"]
                    if not p["principal"] and p["afford"] and p["T"] <= 12
                }
                for r in group
            ]
            values = [pack(edges, c) for c in [2, 3, 4, 8]]
            assert values == [hall(edges, c) for c in [2, 3, 4, 8]]
            assert values[-1] == sum(map(bool, edges))
            rows.append([99201 + idx, name, group[0]["age"], *values])
with dst.open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["seed", "case", "age", "cap2", "cap3", "cap4", "cap8"])
    w.writerows(rows)
for k in range(3, 7):
    paired = []
    for a in ("fixed", "rotate"):
        x = [r[k] for r in rows if r[1] == a]
        print(k, sum(x), mean(x) / 8, sum(y < 8 for y in x))
        paired.append([mean(x[i : i + 5]) / 8 for i in range(0, 60, 5)])
    d = [b - a for a, b in zip(*paired, strict=True)]
    print("delta SD", mean(d), stdev(d), "n for 3pp", (2.802 * stdev(d) / 0.03) ** 2)
