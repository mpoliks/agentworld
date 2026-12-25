"""Fixed-action grant controls on d1455f6. No program evaluation."""

import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from scripts.astra.machines.grants import serial
from scripts.astra.unilateral import run as old
from scripts.astra.unilateral.analyse import metrics
from scripts.astra.unilateral.run import E, Program, Sandbox, colocate, sc

ARMS = ("OO", "BO")
H = (120, 240, 480)


def simulate(seed, arm):
    assert arm in ARMS
    w = Sandbox(seed, people=24, judge=sc.fits)
    people = list(w.people)
    random.Random(f"grants/{seed}").shuffle(people)
    owners = people[:12]
    sites = []
    for deep in [True, False]:
        group = [at for at, s in w.sites.items() if s["what"] == E and bool(s["deep"]) == deep]
        random.Random(f"sites/{seed}/{deep}").shuffle(group)
        sites += group
    initial = sum(s.get("deep", 0) for s in w.sites.values())
    grants = set()
    for n, name in enumerate(owners, 1):
        z = w.programs[n] = Program(n, sites[n - 1], name, "stub", "digger", 1)
        w.bring(z, E, 100)
        for t in ("stone", "fibre"):
            z.body[t] = 1500
            w.made[t] += 1500
        grants.add(z.name)
    assert len(grants) == 12 and sum(bool(w.sites[at]["deep"]) for at in sites[:12]) == 11

    w.open_grants = {n for n in range(1, 12) if arm[int(n != 1)] == "O"}
    w.boxed = sc.digger
    w.audit()
    minds = {}
    snapshots = {}
    with patch.object(sc, "build", colocate):
        for h in H:
            while w.day <= h and w.living():
                sc.day(w, "builder", minds)
                w.end_day()
            snapshots[h] = snapshot(w, h, people, grants, owners, sites, initial, arm)
    return snapshots


def snapshot(w, h, people, grants, owners, sites, initial, arm):
    entry = 0
    w.audit()
    ends = {e["name"]: e["day"] - 1 for e in w.log if e["kind"] == "died"}
    receipts = Counter()
    placed = Counter()
    energy = Counter()
    deep = [0, 0]
    for e in w.log:
        if e["kind"] == "give" and e["by"] in grants:
            assert e["to"] in owners and e["what"] == E
            receipts[e["to"]] += e["units"]
        if e["kind"] == "program":
            placed[e["by"]] += 1
            entry += int(e["at"] == sites[0])
        if e["kind"] == "gather" and e["what"] == E:
            energy[e["by"]] += e["got"]
            if e["deep"]:
                deep[int(e["by"] not in grants)] += e["got"]
    assert sum(deep) == initial - sum(s.get("deep", 0) for s in w.sites.values())
    assert sum(energy.values()) + 24 * 2500 + len(grants) * 100 == w.made[E]
    assert entry <= int(arm[0] == "O")
    rows = [[ends.get(i, h), int(i not in ends), receipts[i] / 100, placed[i]] for i in people]
    return {
        "people": rows,
        "entry": entry,
        "energy": [deep[0] / 100, deep[1] / 100, sum(energy.values()) / 100, w.used[E] / 100],
    }


@patch("scripts.swarm.native.sandbox.ThreadPoolExecutor", serial)
def checkpoint(job):
    folder, seed, dev = job
    path = folder / f"{seed}.json"
    if path.exists():
        return seed
    r = {a: simulate(seed, a) for a in ARMS}
    if dev:
        for a in ARMS:
            assert r[a][120] == old.simulate(seed, a)
    r = {
        a: {
            h: metrics(row) | {"living": sum(p[1] for p in row["people"])}
            for h, row in snaps.items()
        }
        for a, snaps in r.items()
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(r))
    tmp.replace(path)
    return seed


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    seeds = {"dev": range(918000, 918002), "held": range(918100, 918196)}[sys.argv[1]]
    with ProcessPoolExecutor(2) as pool:
        for seed in pool.map(checkpoint, [(folder, s, sys.argv[1] == "dev") for s in seeds]):
            print(seed, flush=True)
