"""Exploratory recursive production control at 140cd66. Scripted, no inference."""

import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

from scripts.swarm.native import homes as h


def orders(w, s, tau, depth, oracle, cache):
    out = h.lead(w, s, tau, join=False)
    if depth == 0:
        out = h.lead(w, s, tau)
        for name, x in out.items():
            if "work" in x:
                x.pop("move", None)
        return out
    left = Counter(s.has)
    for name in out:
        out[name].pop("work", None)
    pairs = []
    for a, b in combinations(
        sorted(
            t for t, x in left.items() if x >= 100 and t in w.types and w.types[t]["level"] < depth
        ),
        2,
    ):
        A, B = w.types[a], w.types[b]
        u, v = A["nature"], B["nature"]
        if u == v:
            continue
        if oracle:
            if (a, b) not in cache:
                cache[a, b] = w.outcome(a, b)
            _r, g, _ = cache[a, b]
        else:
            _r, f = w.law[tuple(sorted((u, v)))]
            g = (A["strength"] + B["strength"]) * f
        # Strength in excess of inputs. Award the best batch to an idle member first.
        net = g - A["strength"] - B["strength"]
        if net > 0:
            pairs.append((net, a, b))
    slots = {i: x.slots for i, x in w.sites.items()}
    ranked = []
    for name in out:
        x = w.site_at(w.people[name].at)
        dig = 0
        if x and slots[x.n]:
            dig = w.gives(x)
            slots[x.n] -= 1
        ranked.append((dig, name))
    for dig, name in sorted(ranked):
        score, a, b, n = max(
            (
                (net * min(1000, left[a], left[b]), a, b, min(1000, left[a], left[b]))
                for net, a, b in pairs
                if min(left[a], left[b]) >= 100
            ),
            default=(0, "", "", 0),
        )
        if score > dig:
            out[name]["compose"] = [{"a": a, "b": b, "units": n / 100, "name": ""}]
            left[a] -= n
            left[b] -= n
        elif dig:
            out[name]["work"] = 1
    return out


def play(job):
    seed, tau, depth, oracle = job
    w = h.Homes(seed, reach=3)
    cache = {}
    days = Counter()
    while w.day <= 30 and w.awake():
        said = {}
        for s in w.alive():
            said.update(orders(w, s, tau, depth, oracle, cache))
        ns = list(said)
        w.rng.shuffle(ns)
        for n in ns:
            w.act(n, said[n], 1.0)
        w.end_day()
        days.update(p.swarm.name for p in w.awake())
    assert not any(e["kind"] in ("offer", "trade", "gift", "left") for e in w.log)
    return [days[s] for s in w.swarms]


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as pool:
        for depth, oracle in [(0, False)]:
            for t in (2.0, 8.0, 15.0):
                rows = list(pool.map(play, [(s, t, depth, oracle) for s in range(1, 11)]))
                print(depth, oracle, t, sum(map(sum, rows)) / 26400, flush=True)


def registered(seed):
    jobs = [h.one(("8 sites", seed, t))[1] for t in h.SETTINGS]
    return [[max(col) for col in zip(*jobs, strict=True)], h.one(("8 sites", seed, "trade"))[1]]


def compare():
    with ProcessPoolExecutor(3) as pool:
        maps = list(h.FRESH)
        original = list(pool.map(registered, maps))
        rows = {s: {"best": x[0], "trade": x[1]} for s, x in zip(maps, original, strict=True)}
        for label, t, d in [("stay", 8.0, 0), ("raw", 15.0, 1), ("recursive", 15.0, 5)]:
            for s, r in zip(maps, pool.map(play, [(s, t, d, False) for s in maps]), strict=True):
                rows[s][label] = r
    for v in rows.values():
        v["envelope"] = [
            max(c) for c in zip(*(v[k] for k in ("best", "stay", "raw", "recursive")), strict=True)
        ]
    print(json.dumps(rows, indent=1))
