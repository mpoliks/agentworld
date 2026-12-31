"""Is it still a living to gather energy by hand, and no longer a fortune? Scripted beings, no models, no cost.

python -m scripts.swarm.native.bare_check            # the sixteen maps of the plan; writes outputs/native/bare_check.json
python -m scripts.swarm.native.bare_check --try 6    # maps for practice; writes nothing

Every being is on its own: it knows the ground within 8 tiles of where it began, tells nobody and shares nothing. Nothing here asks how many do something together.
  hand   gathers energy at the best spring it knows, every day, with all its work
  maker  the same being. When it has a few days' energy it digs matter instead, builds a machine that gathers at its spring, and lives from it and from its hands
The rules were fixed before this was run on its maps: docs/plans/bare_hands.md
"""

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

from scripts.swarm.native.bare_hands import BY_HAND, BareGround
from scripts.swarm.native.regions_check import go
from scripts.swarm.native.sandbox import BODY, FULL, E, dist

DAYS, MARK, MAPS = 100, 30, range(4001, 4017)
THINK, SAFE, KNOWS, GOOD, MAKERS = 75, 600, 8, 0.6, 6  # energy for a day's thinking, as the models used; energy to feel safe; tiles; how good a machine is, as the engineer judged them; makers on a map
MACHINE = ("dig", 1)  # what a maker builds: what it is for, and how many times 24 of matter it has


def worth(left):
    return min(left, FULL * (0.25 + 0.75 * min(1, left / 3000)))


def play(job):
    seed, by_hand, makers, *what = job
    kind, size = what or MACHINE
    w = BareGround(seed)
    w.by_hand = by_hand
    w.engineer = lambda text, shares: ({kind: GOOD}, "")
    solid = [m for m in w.matter if m != "salt"]
    start = {p.name: p.has[E] for p in w.living()}
    knows = {p.name: [a for a in w.sites if dist(a, p.at) <= KNOWS] for p in w.living()}
    may = sorted(n for n in start if any(w.sites[a].get("deep") for a in knows[n]) and any(w.sites[a]["what"] in solid for a in knows[n]))
    makes = {may[i * len(may) // MAKERS]: None for i in range(MAKERS)} if makers else {}  # spread over all, whatever their trade
    wealth, awake = {}, []

    def gather(p, *kinds):
        at = max((a for a in knows[p.name] if w.sites[a]["what"] in kinds and w.sites[a]["left"] > 60), key=lambda a: (worth(w.sites[a]["left"]) * w.reaches(p, w.sites[a])[1] - 25 * dist(a, p.at), a), default=None)
        if at and go(w, p, at):
            while p.works > 0 and w.act(p.name, {"do": "gather"}).startswith("You gathered"):
                pass

    def make(p, z):
        """One day of work on a machine of its own; False when it is as big as it should be."""
        whole, load = sum(z.body.values()) if z else 0, sum(p.has[t] for t in solid)
        if whole >= size * BODY:
            return False
        if load < min(1200, size * BODY - whole):
            gather(p, *solid)
            return True
        near = [a for a in knows[p.name] if w.sites[a]["what"] == E and (kind != "deep" or w.sites[a].get("deep"))]
        at = z.at if z else max(near, key=lambda a: (w.sites[a]["left"] - 200 * dist(a, p.at), a))
        if go(w, p, tuple(at)) and p.works > 0:
            w.act(p.name, {"do": "build", "to": z.name if z else "new", "what": ", ".join(f"{p.has[t] / 100} {t}" for t in solid if p.has[t]), "text": "" if z else kind})
            makes[p.name] = z or w.programs[len(w.programs)]
        return True

    while w.day <= DAYS:
        for p in w.awake():
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
            z = makes.get(p.name)
            if z and z.has[E] > 300 and (dist(p.at, z.at) <= 2 or p.has[E] < SAFE) and go(w, p, tuple(z.at)):
                w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": z.has[E] / 100})
            if z and kind == "deep" and sum(z.body.values()) >= size * BODY and z.has["salt"] < 90 * size and p.has[E] >= SAFE:  # salt for three nights at least
                if p.has["salt"] < 300:
                    gather(p, "salt")
                elif go(w, p, tuple(z.at)):
                    w.act(p.name, {"do": "give", "to": z.name, "what": "salt", "units": p.has["salt"] / 100, "text": ""})
            if p.name not in makes or p.has[E] < SAFE or not make(p, z):
                gather(p, E)
        w.end_day()
        awake.append(len(w.awake()) / len(start))
        if w.day - 1 in (MARK, DAYS):
            wealth[w.day - 1] = {n: (w.people[n].has[E] + (makes[n].has[E] if makes.get(n) else 0) - e) / 100 for n, e in start.items()}
    w.audit()
    return {"wealth": wealth, "awake": awake[-1], "makers": list(makes), "made": sum(z is not None for z in makes.values())}


def check(maps=MAPS):
    kinds = {"hand, as it was": (1, False), "hand": (BY_HAND, False), "makers, as it was": (1, True), "makers": (BY_HAND, True)}
    with ProcessPoolExecutor(4) as pool:
        flat = list(pool.map(play, [(s, *k) for k in kinds.values() for s in maps]))
    n = len(maps)
    r = {k: flat[i * n : (i + 1) * n] for i, k in enumerate(kinds)}
    best = lambda x, day: mean(sorted(x["wealth"][day].values())[-5:])
    out = {
        "laid by in 30 and in 100 days, the best tenth": {k: [round(mean(best(x, d) for x in v), 1) for d in (MARK, DAYS)] for k, v in r.items()},
        "the one in the middle": {k: [round(mean(median(x["wealth"][d].values()) for x in v), 1) for d in (MARK, DAYS)] for k, v in r.items()},
        "awake on day 100": {k: [round(mean(x["awake"] for x in v), 3), round(min(x["awake"] for x in v), 2)] for k, v in r.items()},
        "maps": n,
    }
    gains, lost = {}, []
    for a, b in (("hand, as it was", "makers, as it was"), ("hand", "makers")):
        each = [[y["wealth"][DAYS][q] - x["wealth"][DAYS][q] for q in y["makers"]] for x, y in zip(r[a], r[b], strict=True)]
        lost.append(each)
        gains[b] = {"more laid by in 100 days than the same being by hand": round(mean(map(mean, each)), 1), "maps on which it is more": sum(mean(e) > 0 for e in each), "beings": f"{sum(v > 0 for e in each for v in e)} of {sum(map(len, each))}"}
    out["one's own machine"] = gains
    was, now = r["hand, as it was"], r["hand"]
    need, gap = 0.75 * n, [mean(a) < mean(b) for a, b in zip(*lost, strict=True)]
    out["rules"] = {
        "1 by hand less is laid by": all(sum(best(y, d) < best(x, d) for x, y in zip(was, now, strict=True)) >= need for d in (MARK, DAYS)),
        "2 but it is still a living": mean(x["awake"] for x in now) >= mean(x["awake"] for x in was) - 0.03 and min(x["awake"] for x in now) >= 0.5,
        "3 a machine of one's own stands up better against hands": sum(gap) >= need,
    }
    return out


if __name__ == "__main__":
    t = time.time()
    if "--try" in sys.argv:
        print(json.dumps(check(range(801, 801 + int(sys.argv[sys.argv.index("--try") + 1]))), indent=1), round(time.time() - t), "s")
        raise SystemExit
    found = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/bare_check.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1), round(time.time() - t), "s")
