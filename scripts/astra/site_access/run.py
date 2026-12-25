"""Fixed-action grant controls on d1455f6. No program evaluation."""

import json
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from scripts.astra.machines.grants import game, serial
from scripts.swarm.native import sandbox_check as sc
from scripts.swarm.native.sandbox import E, Program, Sandbox, dist
from scripts.swarm.native.sandbox_check import go

ARMS = ("IO", "IB", "PO", "PB")


# Local copy of d1455f6 sandbox_check.build with just the vacancy predicate changed.
def colocate(w, p, m):
    """Saves for a machine over a place with energy deep down, keeps it whole, then builds the next. True if the day went into that."""
    mine = [z for z in w.programs.values() if z.by == p.name and not z.gone]
    for z in mine:
        if dist(z.at, p.at) <= 2:
            if z.has[E] < 30 and p.has[E] > 200:
                w.act(p.name, {"do": "give", "to": z.name, "what": E, "units": 1})
            if not z.strength() or sum(z.body.values()) < 2700:
                for t in ("stone", "fibre", "clay", "metal", "salt"):
                    if p.has[t] and z.body[t] < 1500:
                        w.act(
                            p.name,
                            {
                                "do": "build",
                                "to": z.name,
                                "what": t,
                                "units": min(p.has[t], 1500 - z.body[t]) / 100,
                            },
                        )
    if len(mine) >= 3 or p.has[E] < 1300:
        return False
    have = sorted((p.has[t] for t in ("stone", "fibre", "clay", "metal", "salt")), reverse=True)[:2]
    if sum(min(n, 1500) for n in have) >= 2700:
        deep = [
            (dist(at, p.at), at)
            for at in m["places"]
            if w.sites[at].get("deep", 0) > 6000
            and not any(z.n > 12 and z.at == at for z in w.programs.values())
        ]
        if not deep:
            return False
        at = min(deep)[1]
        go(w, p, at)
        if p.at == at:
            w.act(p.name, {"do": "place", "text": "x", "what": "digger"})
        return True
    t = next((t for t in ("stone", "fibre", "clay", "metal", "salt") if 0 < p.has[t] < 1400), None)
    ends = [
        (dist(at, p.at), at)
        for at in m["places"]
        if w.sites[at]["what"] != E
        and w.sites[at]["left"] > 600
        and (w.sites[at]["what"] == t if t else p.has[w.sites[at]["what"]] < 100)
    ]
    if not ends:
        return False
    go(w, p, min(ends)[1])
    for _ in range(3):
        if p.at == min(ends)[1]:
            w.act(p.name, {"do": "gather"})
    return True


def simulate(seed, arm, side=0):
    assert arm in (*ARMS, "base")
    w = Sandbox(seed, people=24, judge=sc.fits)
    people = list(w.people)
    random.Random(f"grants/{seed}").shuffle(people)
    owners = people[12 * side : 12 * side + 12]
    sites = []
    for deep in [True, False]:
        group = [at for at, s in w.sites.items() if s["what"] == E and bool(s["deep"]) == deep]
        random.Random(f"sites/{seed}/{deep}").shuffle(group)
        sites += group
    initial = sum(s.get("deep", 0) for s in w.sites.values())
    grants = set()
    if arm != "base":
        for n, name in enumerate(owners, 1):
            z = w.programs[n] = Program(n, sites[n - 1], name, "stub", "digger", 1)
            w.bring(z, E, 100)
            for t in ("stone", "fibre"):
                z.body[t] = 1500
                w.made[t] += 1500
            grants.add(z.name)
        assert len(grants) == 12 and sum(bool(w.sites[at]["deep"]) for at in sites[:12]) == 11

    def routine(code, here):
        text, error = sc.digger(code, here)
        if arm.startswith("I") and here["me"] in grants:
            payload = json.loads(text)
            payload["acts"] = [a for a in payload["acts"] if a["do"] != "gather"]
            text = json.dumps(payload)
        return text, error

    w.boxed = routine
    w.audit()
    minds = {}
    with patch.object(sc, "build", colocate if arm.endswith("O") else sc.build):
        while w.day <= 120 and w.living():
            sc.day(w, "builder", minds)
            w.end_day()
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
        if e["kind"] == "gather" and e["what"] == E:
            energy[e["by"]] += e["got"]
            if e["deep"]:
                deep[int(e["by"] not in grants)] += e["got"]
    assert sum(deep) == initial - sum(s.get("deep", 0) for s in w.sites.values())
    assert sum(energy.values()) + 24 * 2500 + len(grants) * 100 == w.made[E]
    if arm.startswith("I"):
        assert not any(energy[n] for n in grants)
    if arm.endswith("B"):
        assert not placed
    rows = [[ends.get(i, 120), int(i not in ends), receipts[i] / 100, placed[i]] for i in people]
    return {
        "people": rows,
        "energy": [deep[0] / 100, deep[1] / 100, sum(energy.values()) / 100, w.used[E] / 100],
    }


@patch("scripts.swarm.native.sandbox.ThreadPoolExecutor", serial)
def checkpoint(job):
    folder, seed, dev = job
    path = folder / f"{seed}.json"
    if path.exists():
        return seed
    r = {"base": [simulate(seed, "base")]}
    for arm in ARMS:
        r[arm] = [simulate(seed, arm, j) for j in (0, 1)]
    if dev:
        assert [x[:3] for x in r["base"][0]["people"]] == game(seed, "none")
        for j in (0, 1):
            assert [x[:3] for x in r["PB"][j]["people"]] == game(seed, "solo", j)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(r))
    tmp.replace(path)
    return seed


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True)
    seeds = {"dev": range(916000, 916002), "held": range(916100, 916124)}[sys.argv[1]]
    with ProcessPoolExecutor(2) as pool:
        for seed in pool.map(checkpoint, [(folder, s, sys.argv[1] == "dev") for s in seeds]):
            print(seed, flush=True)
