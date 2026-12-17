"""Compact economic snapshots and matched pilot statistics, no raw trajectories."""

import csv
import hashlib
import json
import math
import statistics as st
import sys
from pathlib import Path

raw, dest = map(Path, sys.argv[1:])
dest.mkdir(exist_ok=True)
src = Path(__file__).parent


def table(name, rows):
    with (dest / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def jobs(panel):
    plan = json.loads((src / (panel + ".json")).read_text())
    folder = raw / ("pilot2" if panel == "pilot" else panel)
    for i, c in enumerate(plan):
        obj = json.loads((folder / f"{i:05}.json").read_text())
        assert obj["config"] == c
        assert [r["name"] for r in obj["rows"]] == c["arms"]
        yield c, obj


bench = []
for c, obj in jobs("bench"):
    r, b = obj["rows"]
    bench.append(
        {k: c[k] for k in ["seed", "n", "T"]}
        | {
            "seconds": obj["seconds"],
            "MiB": obj["MiB"],
            "lateD": r["windows"]["late"]["D"],
            "baseD": b["windows"]["late"]["D"],
            "lateSkill": r["windows"]["late"]["skill"],
            "baseSkill": b["windows"]["late"]["skill"],
        }
    )
table("bench.csv", bench)

timings = []
frames = []
snap = []
cases = {}
for cfg, obj in jobs("pilot"):
    name = cfg["mode"] + "".join(
        "-" + k for k in ["blind", "linear", "forget", "preserve"] if cfg.get(k)
    )
    key = {"case": name, "seed": cfg["seed"]}
    timings.append(key | {"seconds": obj["seconds"], "MiB": obj["MiB"]})
    arms = {r["name"]: r for r in obj["rows"]}
    assert arms["remove"]["snapshot"] == arms["rewire"]["snapshot"]
    assert arms["remove"]["snapshot"] == arms["rotate"]["snapshot"]
    assert arms["never"]["snapshot"] == arms["never"]["initial"]
    cases.setdefault(name, []).append(arms)
    for a, r in arms.items():
        for phase, v in r["windows"].items():
            frames.append(
                key
                | {
                    "arm": a,
                    "phase": phase,
                    **v,
                    "total": r["total"],
                    "totalCost": r["totalCost"],
                    "totalSetup": r["totalSetup"],
                }
            )
        for row in r["snapshots"]:
            snap.append(key | {"arm": a, **row, "K": row.get("K", [])})
table("windows.csv", frames)
table("snapshots.csv", snap)
table("timing.csv", timings)

# Pilot-only paired t intervals and normal-approximation planning.
stats = []
for case, groups in cases.items():
    assert len(groups) == 8
    for phase in ["early", "late"]:
        for metric, delta in [("D", 0.05), ("bestGap", 0.05), ("w", 0.4265)]:
            for a, b in [
                ("remove", "never"),
                ("remove", "random"),
                ("remove", "rewire"),
                ("remove", "retain"),
                ("rotate", "remove"),
            ]:

                def value(arm, metric=metric, phase=phase):
                    return arm["windows"][phase][metric]

                x = [value(g[a]) - value(g[b]) for g in groups]
                sd = st.stdev(x)
                h = 2.36462425 * sd / math.sqrt(8)
                n = math.ceil((2.801585 * sd / delta) ** 2) if sd > 1e-10 else ""
                stats.append(
                    {
                        "case": case,
                        "phase": phase,
                        "metric": metric,
                        "contrast": a + "-" + b,
                        "mean": st.mean(x),
                        "sd": sd,
                        "lo": st.mean(x) - h,
                        "hi": st.mean(x) + h,
                        "planning_n": max(2, n) if n else "",
                    }
                )
table("contrasts.csv", stats)

hashes = {}
for i in [1, 2, 3]:
    f = raw / "pilot2" / f"{i}.jsonl"
    digest = hashlib.sha256()
    with f.open("rb") as stream:
        for t, line in enumerate(stream, 1):
            digest.update(line)
            row = json.loads(line)
            assert len(row) == 6
            for v in row.values():
                frame = v["frame"]
                assert frame["t"] == t
                actual = (
                    sum(b["w"] for b in frame["rows"])
                    + v["savings"]
                    - sum(v["costs"])
                    - v["installation"]
                )
                assert abs(actual / 8 - v["w"]) < 1e-9
        assert t == 1000
    hashes[f.name] = digest.hexdigest()
(dest / "recordings.json").write_text(json.dumps(hashes, indent=2) + "\n")
