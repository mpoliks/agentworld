"""Can beings live, and get somewhere, that work as little and know as little as the models did? Scripted beings, no models, no cost.

python -m scripts.swarm.native.anything_check              # writes outputs/native/anything_check.json
python -m scripts.swarm.native.anything_check --written    # the world with writing, on other maps; writes outputs/native/written_check.json
python -m scripts.swarm.native.anything_check --long       # the same world for 200 days, on eight more maps; writes outputs/native/written_long.json

In the last run a model used 2 of its 3 pieces of work a day, the way included, and went for energy on 6 days of 10 and for other things on 4. These scripts do the same, by
lot and whether they need it or not, and see 4 tiles. "alone": nobody helps anybody, and nobody but its owner has anything from a machine. "crews": eight who begin near each other
tell each other what they see, and bring what they dig on the other days to one new machine for wind, or for sun where there is little wind, of whatever matter it is; it is a poor one, good for half. What it
brings has to be fetched on foot. The rules were fixed before this was run: docs/plans/anything.md
"""

import json
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from statistics import mean

from scripts.swarm.native.anything import CATCH, Anything
from scripts.swarm.native.regions_check import flip, go
from scripts.swarm.native.sandbox import FULL, REACH, SEE, E, dist
from scripts.swarm.native.written import Written

DAYS, MAPS, CREW = 40, range(501, 517), 8
THINK, WORK, FOR_ENERGY = 60, 2, 0.6  # energy for a day's thinking; pieces of work used in a day; the share of days on which it goes for energy
LOAD = 500  # matter that is worth carrying to the mill


def worth(left):
    """What a piece of work brings there in practised hands, as the page says."""
    return min(left, FULL * (0.25 + 0.75 * min(1, left / 3000)))


def one(job, days=None):
    seed, crews, World = job
    days = days or DAYS
    w, rng = World(seed), random.Random(f"{seed}:lots")
    w.engineer = lambda text, shares: ({text: 0.5}, "")
    known, crew, mill = {n: {a} for n, a in w.lives_on.items()}, {}, {}
    if crews:
        left = sorted(w.living(), key=lambda p: p.at)
        while left:
            near = sorted(left, key=lambda p: (dist(p.at, left[0].at), p.name))[:CREW]
            for p in near:
                crew[p.name] = [q.name for q in near]
            left = [p for p in left if p not in near]
    owns = {e["name"]: w.programs[e["owns"]] for e in w.log if e["kind"] == "began" and e["trade"] == "owner"}
    awake, first, energy = [], {}, Counter()

    def look(p):
        known[p.name].update(a for a in w.sites if dist(a, p.at) <= SEE)

    def dig(p, energy_day, idle):
        spots = [a for a in known[p.name] if (w.sites[a]["what"] == E) == energy_day and w.sites[a]["what"] != "salt" and w.sites[a]["left"] > 60]
        if not spots:
            to = (min(w.size - 1, max(0, p.at[0] + rng.randint(-4, 4))), min(w.size - 1, max(0, p.at[1] + rng.randint(-4, 4))))
            go(w, p, to)
            return look(p)
        at = max(spots, key=lambda a: (worth(w.sites[a]["left"]) * w.hands(p, w.sites[a]["what"]) - 25 * dist(a, p.at), a))
        go(w, p, at)
        look(p)
        while p.at == at and p.works > idle and w.act(p.name, {"do": "gather"}).startswith("You gathered"):
            pass

    while w.day <= days:
        for p in w.awake():
            look(p)
        for p in w.awake():
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
            p.works = WORK
            mates = [w.people[n] for n in crew.get(p.name, ())]
            for q in mates:
                if q.awake and dist(p.at, q.at) <= SEE:
                    known[p.name] |= known[q.name]
            z = owns.get(p.name)
            if z and not z.gone and dist(p.at, z.at) <= REACH and z.has[E] > 200:
                w.act(p.name, {"do": "open", "to": z.name, "text": z.lock})
                w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": (z.has[E] - 100) / 100})
            if rng.random() < FOR_ENERGY:
                z = mill[mates[0].name][1] if mates and mates[0].name in mill else None
                if z and not z.gone and z.has[E] > 400:  # it has to be fetched, on foot; a third for whoever comes, and a little for sleepers there
                    if go(w, p, z.at):
                        w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": z.has[E] / 300})
                        for q in mates:
                            if not q.awake and not q.gone and dist(p.at, q.at) <= REACH and p.has[E] > 500:
                                w.act(p.name, {"do": "give", "to": q.name, "what": E, "units": 2, "text": ""})
                    look(p)
                    if dist(p.at, z.at) > REACH:
                        continue
                dig(p, True, 0)
                continue
            who = mates[0].name if mates else None
            load = sum(p.has[t] for t in w.matter if t != "salt")
            if not mates or load < LOAD:
                dig(p, False, 0)
                continue
            if who not in mill:
                here = [q.at for q in mates if q.awake]
                mid = [round(mean(a[i] for a in here)) for i in (0, 1)]
                mill[who] = [max(((x, y) for x in range(w.size) for y in range(w.size) if dist((x, y), mid) <= SEE), key=lambda t: (w.wind(t), t)), None]
            at, z = mill[who]
            if dist(p.at, at) > 0 and not go(w, p, at):
                continue
            look(p)
            if p.works > 0:
                w.act(p.name, {"do": "build", "to": z.name if z else "new", "what": ", ".join(f"{p.has[t] / 100} {t}" for t in w.matter if t != "salt" and p.has[t]), "text": "" if z else "wind" if w.wind(at) * CATCH["wind"] > CATCH["sun"] else "sun"})
                mill[who][1] = z or w.programs[len(w.programs)]
                if mill[who][1].strength() and who not in first:
                    first[who] = w.day
        w.end_day()
        awake.append(len(w.awake()))
    for e in w.log:
        if e["kind"] == "gather" and e["what"] == E and e["day"] > days - 10:
            energy["wind" if e.get("source") else "ground"] += e["got"] / 100
    w.audit()
    n = len(w.people)
    if days > DAYS:
        return by_twenty(w, days)
    return {"seed": seed, "awake on day 25": awake[24] / n, "awake": awake[-1] / n, "living": len(w.living()) / n, "energy, last 10 days": sum(energy.values()) / n / 10, "new machines at work": len(first), "first on day": min(first.values(), default=None),
            "held": sum(p.has[E] for p in w.living()) / 100 / n}  # fmt: skip


def by_twenty(w, days):
    """Every 20 days: how many are awake, and how much of the energy machines brought in."""
    awake = {e["day"]: sum(v[1] for v in e["people"].values()) for e in w.log if e["kind"] == "day"}
    got = defaultdict(Counter)
    for e in w.log:
        if e["kind"] == "gather" and e["what"] == E:
            got[(e["day"] - 1) // 20 * 20 + 20]["machine" if str(e["by"]).startswith("program") else "hand"] += e["got"]
    return {d: (awake.get(d, awake[max(awake)]), got[d]["machine"] / max(1, sum(got[d].values()))) for d in range(20, days + 1, 20)}


def long(maps=range(701, 709), days=200):
    jobs = [(s, c, Written) for c in (False, True) for s in maps]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(partial(one, days=days), jobs))
    half = len(got) // 2
    return {name: {d: {"awake": round(mean(r[d][0] for r in rows), 1), "fewest": min(r[d][0] for r in rows), "energy from machines": round(mean(r[d][1] for r in rows), 2)} for d in rows[0]} for name, rows in (("alone", got[:half]), ("crews", got[half:]))}


def check(maps=MAPS, World=Anything):
    jobs = [(s, c, World) for c in (False, True) for s in maps]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(one, jobs))
    alone, crews = got[: len(got) // 2], got[len(got) // 2 :]
    gain = [b["energy, last 10 days"] - a["energy, last 10 days"] for a, b in zip(alone, crews, strict=True)]
    keep = ("awake on day 25", "awake", "living", "energy, last 10 days", "new machines at work", "held")
    out = {n: {k: round(mean(r[k] for r in v), 2) for k in keep} | {"worst map": round(min(r["awake"] for r in v), 2)} for n, v in (("alone", alone), ("crews", crews))}
    out["maps with a new machine at work by day 20"] = sum((r["first on day"] or 99) <= 20 for r in crews)
    out["crews get more energy on"] = sum(g > 0 for g in gain)
    out["maps"], out["mean gain"], out["p"] = len(gain), round(mean(gain), 2), flip(gain)
    out["rules"] = {"1 living alone": out["alone"]["awake"] >= 0.9 and out["alone"]["worst map"] >= 0.8, "2 machines": out["maps with a new machine at work by day 20"] >= 0.875 * len(gain), "3 worth it": out["crews get more energy on"] >= 0.75 * len(gain)}
    return out


if __name__ == "__main__":
    if "--long" in sys.argv:
        out = long()
        Path(__file__).resolve().parents[3].joinpath("outputs/native/written_long.json").write_text(json.dumps(out, indent=1) + "\n")
        print(json.dumps(out))
        raise SystemExit
    written = "--written" in sys.argv
    out = check(range(601, 617), Written) if written else check()
    Path(__file__).resolve().parents[3].joinpath(f"outputs/native/{'written' if written else 'anything'}_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
