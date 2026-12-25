"""Free checks of the deep world, with scripted peoples and no models.

    python -m scripts.swarm.native.deep_check

Can beings live on this map? Does learning to work stuff make them live longer? Does it help to share what is learned?
The scripts know the acts and nothing about the hidden law. They are not clever.
"""

import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from scripts.swarm.native.deep import LAYERS, REACH, SEE, WORKS, Deep, E, dist

OUT = Path("outputs/native/deep_check.json")
WAYS = ("live from springs", "tinker alone", "tinker and share")


class Know:
    """What somebody has learned: recipes that gave something, and places where digging paid."""

    def __init__(self):
        self.recipes, self.tried, self.sites = {}, 0, {}


def ok(said):
    return not said.startswith(("Not done", "You cannot"))


def eat(w, p, most=WORKS):
    near = [a for a in w.springs if dist(a, p.at) <= SEE and w.springs[a]["left"] >= 60]
    if not near:
        a = min(w.springs, key=lambda a: dist(a, p.at) - w.springs[a]["left"] / 2000)
        w.act(p.name, {"do": "move", "to": [x + max(-5, min(5, y - x)) for x, y in zip(p.at, a, strict=True)]})
        near = [a for a in w.springs if a == p.at]
    if near:
        best = max(near, key=lambda a: min(900, w.springs[a]["left"]) - 60 * dist(a, p.at))
        if best != p.at:
            w.act(p.name, {"do": "move", "to": list(best)})
        for _ in range(most):
            if p.at not in w.springs or w.springs[p.at]["left"] < 60 or not ok(w.act(p.name, {"do": "take", "what": E, "units": 3})):
                break


def help_others(w, p):
    for q in w.living():
        if not q.awake and dist(p.at, q.at) <= REACH and p.has[E] > 1200:
            w.act(p.name, {"do": "put", "what": E, "units": 3, "to": q.name})


WANT = {"hard": "edge", "melts": "vessel", "burns": ""}  # what the script looks for, and the shape it puts it in


def best_of(w, p, k):
    """The best of a property that p carries, in the shape that uses it, and which thing it is."""
    if not WANT[k]:
        return max((w.stuffs[t].has[k] for t, n in p.has.items() if t != E and n >= 100), default=0), None
    return max(((w.stuffs[q.stuff].has[k], z.name) for z in w.held_by(p) for q in z.parts.values() if q.shape == WANT[k] and q.n > 10), default=(0, None))


def tinker(w, p, know, r):
    if p.has[E] < 700:
        eat(w, p)
    hard, tool = best_of(w, p, "hard")
    for _ in range(int(p.works)):
        mine = {t: n for t, n in p.has.items() if t != E and n >= 60}
        now = {k: best_of(w, p, k) for k in WANT}
        hard, tool = now["hard"]
        made = False
        for k, shape in WANT.items():
            good = max((t for t in mine if mine[t] >= 140), key=lambda t: w.stuffs[t].has[k], default=None)
            if shape and good and w.stuffs[good].has[k] > now[k][0] + 3:
                parts = [[good, shape, 0.9]] + ([[good, "rod", 0.4]] if shape == "edge" else [])
                if ok(w.act(p.name, {"do": "join", "name": shape, "parts": parts, "joins": [[0, 1]] if len(parts) > 1 else []})):
                    if now[k][1]:
                        w.act(p.name, {"do": "put", "what": now[k][1]})
                    w.act(p.name, {"do": "take", "what": f"thing {max(w.things)}"})
                    made = True
                    break
        if made:
            continue
        pot = now["melts"][1] or ""
        fuel = max(mine, key=lambda t: w.stuffs[t].has["burns"], default="")
        most = 18 + (min(w.stuffs[fuel].has["burns"], max(10, now["melts"][0]) if pot else 10) if fuel else 0)

        def blend(of, heat, fuel=fuel, mine=mine, pot=pot):
            use = fuel if heat > 18 and mine[fuel] >= dict(of).get(fuel, 0) + 60 else ""
            return ok(w.act(p.name, {"do": "blend", "of": {t: n / 100 for t, n in of}, "heat": heat, "fuel": use, "in": pot if use else ""}))

        known = [(max(v[k] - now[k][0] for k in WANT), x) for x, v in know.recipes.items() if x[1] <= most and all(mine.get(t, 0) >= n for t, n in x[0])]
        gain, x = max(known, default=(0, None), key=lambda g: g[0])
        if gain > 4 and blend(*x):
            continue
        if len(mine) >= 2 and r.random() < 0.4:
            of = tuple(sorted((t, min(mine[t], r.choice((60, 60, 120, 180)))) for t in r.sample(sorted(mine), min(len(mine), r.choice((2, 2, 3))))))
            heat = r.randint(3, max(4, int(most)))
            if blend(of, heat):
                know.tried += 1
                has = w.stuffs[w.log[-1]["out"]].has
                know.recipes[(of, heat)] = {k: has[k] for k in WANT}
            continue
        # dig: in the hole that promises most of those they remember, or a new one here
        def promise(a):
            k, left, energy = know.sites[a]
            return (energy / max(left, 1) if energy else 0.4 * k) - 0.25 * dist(a, p.at)

        can = [a for a, (k, left, _) in know.sites.items() if dist(a, p.at) <= 6 - p.walked and LAYERS[k] <= hard and left]
        site = max(can, key=promise, default=None)
        if site and promise(site) > 0 and site != p.at:
            w.act(p.name, {"do": "move", "to": list(site)})
        said = w.act(p.name, {"do": "cut", "on": "ground", "with": tool} if tool else {"do": "cut", "on": "ground"})
        k = w.top(p.at)
        if k is None:
            know.sites.pop(p.at, None)
        else:  # what lies open now can be seen by whoever stands there
            know.sites[p.at] = (k, w.columns[p.at][k]["left"], w.columns[p.at][k]["energy"])
        if not ok(said):
            w.act(p.name, {"do": "move", "to": [max(0, min(w.size - 1, v + r.randint(-2, 2))) for v in p.at]})
        keep = sorted((t for t in p.has if t != E and p.has[t]), key=lambda t: -max(w.stuffs[t].has[k] for k in WANT))
        for t in keep[9:]:
            w.act(p.name, {"do": "put", "what": t, "units": 99})
        for t, n in list(p.has.items()):
            if t != E and n > 600:
                w.act(p.name, {"do": "put", "what": t, "units": (n - 600) / 100})


def life(a):
    seed, way, days, people = a
    w, r = Deep(seed, people=people), random.Random(f"{seed} {way}")
    shared, own, opened, alive = Know(), {}, {}, []
    for _ in range(days):
        order = [p for p in w.living() if p.awake]
        r.shuffle(order)
        for p in order:
            know = shared if way == WAYS[2] else own.setdefault(p.name, Know())
            help_others(w, p)
            if way == WAYS[0]:
                eat(w, p)
            else:
                tinker(w, p, know, r)
        w.end_day()
        alive.append(len(w.living()))
        deep = max((x["layer"] for x in w.log if x["kind"] == "cut ground" and x["day"] == w.day - 1), default=0)
        for k in range(1, deep + 1):
            opened.setdefault(k, w.day - 1)
    end = {p.name: next((x["day"] for x in w.log if x["kind"] == "died" and x["name"] == p.name), days) for p in w.people.values()}
    return {"seed": seed, "way": way, "alive": alive[9::10], "median_days": median(end.values()), "opened": opened, "stuffs": len(w.stuffs), "best_hard": round(max(s.has["hard"] for s in w.stuffs.values() if s.made or s.layer == 0)),
            "energy_from": {"springs": round(sum(x["got"] for x in w.log if x["kind"] == "spring") / 100), "under the ground": round(sum(x["energy"] for x in w.log if x["kind"] == "cut ground") / 100)}}  # fmt: skip


def anyhow(seed, tries=1500):
    """Things put together without a thought, out of stuffs a people might know. What can each of them do by itself?"""
    from collections import Counter

    from scripts.swarm.native.deep import SHAPES

    w, r, seen = Deep(seed, people=2, size=12), random.Random(seed), Counter()
    for _ in range(60):  # some stuffs beyond the raw ones
        a, b = r.sample(list(w.stuffs), 2)
        w.stuffs[f"m{len(w.stuffs)}"] = w.law.work([(w.stuffs[a], r.randint(1, 9)), (w.stuffs[b], r.randint(1, 9))], r.randint(5, 50))
    a, b = w.people.values()
    for _ in range(tries):
        a.at = b.at = (6, 6)
        a.works, a.awake = 3, True
        w.bring(a, E, 6000)
        w.bring(b, E, 500)
        n = r.randint(2, 6)
        parts = [[r.choice(list(w.stuffs)), r.choice(SHAPES), r.randint(1, 20)] for _ in range(n)]
        for t, _, k in parts:
            w.bring(a, t, k * 100)
        w.act(a.name, {"do": "join", "name": "x", "parts": parts, "joins": [[i, r.randrange(i)] for i in range(1, n)]})
        z, can = w.things[max(w.things)], set()
        for i, q in z.parts.items():
            if q.shape == "vessel":
                w.bring(q, E, z.room(i) // 2)
        for i, q in list(z.parts.items()):
            for what, x in {"cuts the ground": {"on": "ground"}, "cuts a being": {"on": b.name}, "walks": {"on": [6, 9]}, "pushes a being": {"on": b.name}, "opens and shuts": {"open": True}, "gives": {"what": E, "units": 1, "to": b.name}, "takes from a spring": {"what": E, "units": 1, "from": "ground"}}.items():
                fits = {"edge": ("cuts the ground", "cuts a being"), "rod": ("walks", "pushes a being"), "sheet": ("opens and shuts",), "vessel": ("gives", "takes from a spring")}.get(q.shape, ())
                if what in fits and i in z.parts:
                    z.pushed.clear()
                    z.at = b.at = (6, 6)
                    w.springs[(6, 6)] = {"left": 900, "flow": 0}
                    said = w.thing_act(z, {"do": "drive", "by": i, "energy": 2} | x)
                    if not said.startswith("not done") and not said.endswith((" 6,6", " 0 tiles")) and "0.00" not in said:
                        can.add(what)
        w.audit()
        z.at = (0, 0)
        seen[" + ".join(sorted(can)) or "nothing by itself"] += 1
    return {"tries": tries, "kinds": seen.most_common()}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--worlds", type=int, default=8)
    a.add_argument("--days", type=int, default=100)
    a.add_argument("--people", type=int, default=40)
    a = a.parse_args()
    jobs = [(s, way, a.days, a.people) for way in WAYS for s in range(1, a.worlds + 1)]
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(life, jobs))
    for way in WAYS:
        x = [q for q in rows if q["way"] == way]
        print(f"\n{way}: alive of {a.people} after 10, 20... days (median world) {[round(median(v)) for v in zip(*(q['alive'] for q in x), strict=True)]}")
        print(f"  at the end, world by world {[q['alive'][-1] for q in x]}; median days lived {[round(q['median_days']) for q in x]}")
        print(f"  worlds that dug into layer 1, 2...: {[sum(k in q['opened'] for q in x) for k in range(1, 6)]}, first day {[round(median(d)) if (d := [q['opened'][k] for q in x if k in q['opened']]) else None for k in range(1, 6)]}")
        print(f"  stuffs known {median(q['stuffs'] for q in x)}, hardest {[q['best_hard'] for q in x]}, energy in the first world {x[0]['energy_from']}")
    x = anyhow(1)
    print(f"\n{x['tries']} things put together anyhow: {len(x['kinds'])} different sets of what they can do by themselves; the most common {x['kinds'][:9]}")
    OUT.write_text(json.dumps({"days": a.days, "people": a.people, "rows": rows, "anyhow": x}, indent=1) + "\n")


if __name__ == "__main__":
    main()
