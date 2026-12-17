"""Deadline sensitivity and joint empirical cost/time frequencies by rank."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

src, dest = map(Path, sys.argv[1:])
freq = Counter()
curves = []
for i in range(12):
    job = json.loads((src / f"{i:05}.json").read_text())
    for arm in job["result"]:
        name = arm["c"]["name"]
        probes = arm["probes"]
        options = [[v for v in x["choices"] if not v["principal"]] for x in probes]
        for opts in options:
            for rank, x in enumerate(opts, 1):
                freq[
                    name,
                    rank,
                    round(x["R"], 2) if x["tech"] else "NA",
                    x["T"] if x["tech"] else "NA",
                ] += 1
        for limit in [0, 3, 6, 12, 24, 48, 100]:
            n = [sum(a["afford"] and a["T"] <= limit for a in v) for v in options]
            curves.append([job["config"]["seed"], name, limit, mean(n), mean(y > 0 for y in n)])
with (dest / "deadlines.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["seed", "case", "deadline", "N", "any"])
    w.writerows(curves)
with (dest / "joint.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["case", "rankAfterExit", "effortRounded", "turns", "frequency"])
    w.writerows([*k, v] for k, v in freq.items())
assert sum(freq.values()) == 12 * 43 * 40 * 5
for name in ["rotate", "fixed", "unlimited", "rapidLoss", "three"]:
    print(
        name,
        [
            (d, round(mean(x[-1] for x in curves if x[1] == name and x[2] == d), 4))
            for d in [0, 3, 6, 12, 24, 48, 100]
        ],
    )
