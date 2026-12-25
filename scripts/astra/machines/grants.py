"""Fixed scripts only, see docs/plans/h6_machines.md."""

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from math import sqrt
from pathlib import Path
from statistics import mean, median, stdev
from types import SimpleNamespace
from unittest.mock import patch

from scripts.swarm.native.sandbox import E, Program, Sandbox
from scripts.swarm.native.sandbox_check import day, digger, fits


def game(seed, arm, side=0):
    w = Sandbox(seed, people=24, judge=fits)
    people = list(w.people)
    random.Random(f"grants/{seed}").shuffle(people)
    owners = people[12 * side : 12 * side + 12]
    sites = []
    for deep in [True, False]:
        group = [at for at, s in w.sites.items() if s["what"] == E and bool(s["deep"]) == deep]
        random.Random(f"sites/{seed}/{deep}").shuffle(group)
        sites += group
    assert sum(bool(w.sites[at]["deep"]) for at in sites[:12]) == 11
    rights = {}
    if arm == "marker":
        for j, at in enumerate(sites[:12], 1):
            w.programs[j] = Program(j, at, "inert", "stub", "marker", 1)
    elif arm != "none":
        for j, name in enumerate(owners):
            if arm == "shared" and j % 4:
                continue
            n = len(w.programs) + 1
            z = w.programs[n] = Program(n, sites[j], name, "stub", "digger", 1)
            w.bring(z, E, 100)
            for t in ("stone", "fibre"):
                z.body[t] = 1500
                w.made[t] += 1500
            assert z.strength() == 1
            rights[z.name] = [name] if arm == "solo" else owners[j // 4 * 4 : j // 4 * 4 + 4]

    def routine(code, here):
        team = rights.get(here["me"], [])
        if len(team) < 2:
            return digger(code, here)
        acts = [{"do": "gather"}] * here["works"]
        energy = round(here["holds"].get(E, 0) * 100)
        if energy > 200:
            acts.extend(
                {"do": "give", "to": p, "what": E, "units": ((energy - 100) // 4) / 100}
                for p in team
            )
        return json.dumps({"keeps": "", "acts": acts}), ""

    w.boxed = routine
    w.audit()
    minds = {}
    while w.day <= 120 and w.living():
        day(w, "builder", minds)
        w.end_day()
    w.audit()
    ends = {e["name"]: e["day"] - 1 for e in w.log if e["kind"] == "died"}
    receipts = dict.fromkeys(people, 0)
    for e in w.log:
        if e["kind"] == "give" and e["by"] in rights:
            assert e["to"] in rights[e["by"]] and e["what"] == E
            receipts[e["to"]] += e["units"]
    return [[ends.get(i, 120), int(i not in ends), receipts[i] / 100] for i in people]


def serial(*args):
    return nullcontext(SimpleNamespace(map=map))


@patch("scripts.swarm.native.sandbox.ThreadPoolExecutor", serial)
def one(seed):
    base = game(seed, "none")
    out = {"none": base}
    for arm in ("solo", "shared", "pooled"):
        a, b = (game(seed, arm, j) for j in (0, 1))
        out[arm] = a[:12] + b[12:]
        out[arm + "_peer"] = b[:12] + a[12:]
    return out


def estimate(xs):
    m, se = mean(xs), stdev(xs) / sqrt(len(xs))
    return [round(x, 4) for x in [m, se, m - 1.96 * se, m + 1.96 * se]]


def summarize(rows):
    report = {}
    for arm in rows[0]:
        lives = [x[0] for r in rows for x in r[arm]]
        report[arm] = {
            "mean": mean(lives),
            "median": median(lives),
            "survival": mean(x[1] for r in rows for x in r[arm]),
            "energy": mean(x[2] for r in rows for x in r[arm]),
            "reached": mean(x[2] > 0 for r in rows for x in r[arm]),
        }
    for a, b in [
        ("solo", "solo_peer"),
        ("shared", "solo"),
        ("pooled", "solo"),
        ("shared", "pooled"),
    ] + [(a, "none") for a in rows[0] if a != "none"]:
        d = [mean(x[0] - y[0] for x, y in zip(r[a], r[b], strict=True)) for r in rows]
        report[a + " minus " + b] = {
            "days": estimate(d),
            "positive": sum(v > 0 for v in d),
            "zero": d.count(0),
            "maps": d,
        }
    return report


def checkpoint(job):
    folder, seed = job
    path = folder / f"{seed}.json"
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(one(seed)))
        tmp.replace(path)
    return json.loads(path.read_text())


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    seeds = {"dev": range(911900, 911902), "held": range(912000, 912024)}[sys.argv[1]]
    rows = []
    with ProcessPoolExecutor(2) as pool:
        for row in pool.map(checkpoint, [(folder, s) for s in seeds]):
            rows.append(row)
            print(len(rows), flush=True)
    (folder / "summary.json").write_text(json.dumps(summarize(rows), indent=2) + "\n")
