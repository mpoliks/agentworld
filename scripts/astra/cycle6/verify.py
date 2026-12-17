"""Audit per-person incidence and compare a clean replay with archived results."""

import csv
import json
import sys
from pathlib import Path

old, replay, dest = map(Path, sys.argv[1:])
rows = []
for i in range(64):
    file = f"{i:05}.json"
    job = json.loads((old / file).read_text())
    assert job["seed"] == 101001 + i
    if str(replay) != ".":
        assert json.loads((replay / file).read_text())["result"] == job["result"]
    a = job["result"]["fixed"]
    pool, base = a["pool180"], a["repeat"]
    delta = [p - b for p, b in zip(pool["losses"], base["losses"], strict=True)]
    assert pool["n"] == base["n"] == 100
    monitoring = 20 * 40 * 0.02 / 8
    assert abs(sum(delta) / 8 - pool["loss"] + base["loss"]) < 1e-7
    rows.append(
        [
            job["seed"],
            pool["bought"],
            -sum(delta) / 800,
            sum(x > 1e-8 for x in delta),
            sum(x > monitoring + 1e-8 for x in delta),
            sum(x < -1e-8 for x in delta),
        ]
    )
good = [r for r in rows if r[2] > 1e-8]
idle = [r for r in rows if not r[1]]
print(
    len(good),
    len(idle),
    sum(r[3] > 4 for r in good),
    sum(r[3] == 4 for r in good),
    sum(r[5] == 8 for r in good),
    sum(r[3] for r in idle),
    sum(r[3] for r in rows),
    sum(r[4] for r in rows),
)
with dest.open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["seed", "slots", "gainPerPersonDrill", "hurt", "hurtNetMonitoring", "helped"])
    w.writerows(rows)
