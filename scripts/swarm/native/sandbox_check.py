"""Free checks of the sandbox with scripted beings. Design: docs/plans/sandbox.md

python -m scripts.swarm.native.sandbox_check    # under a minute; writes outputs/native/sandbox_check.json
"""

import json
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, median

from scripts.open_models import ROOT
from scripts.paired_pilot import write_json
from scripts.swarm.native.sandbox import FAR, E, Sandbox, dist

WAYS = ("still", "loner", "maker", "sharer", "grower", "group", "builder")
THINK = 60  # energy for a usual day's thinking, in hundredths


def fits(name, text, parts):  # a judge that finds what is asked for half fitting
    return {"helps": text, "good": 5, "why": ""}


def seek(w, p, what, known):
    """The best place it knows of: what one day of gathering there gives, less the way."""
    known.update({at: w.sites[at]["left"] for at in w.sites if dist(at, p.at) <= 4})
    good = [(min(900, left) - 40 * dist(at, p.at), at) for at, left in known.items() if w.sites[at]["what"] == what and left > 150]
    return max(good, default=(0, None))[1]


def go(w, p, at):
    if at and at != p.at:
        d = dist(at, p.at)
        f = min(1, FAR / d)
        w.act(p.name, {"do": "move", "to": f"{round(p.at[0] + (at[0] - p.at[0]) * f)} {round(p.at[1] + (at[1] - p.at[1]) * f)}"})


def digger(code, here):
    """What a plain gathering program would print, without the box, for speed."""
    acts = [{"do": "gather"}] * here["works"]
    if here["holds"].get("energy", 0) > 2:
        acts.append({"do": "give", "to": here["by"], "what": E, "units": here["holds"]["energy"] - 1})
    return json.dumps({"keeps": "", "acts": acts}), ""


def build(w, p, m):
    """Saves for a machine over a place with energy deep down, keeps it whole, then builds the next. True if the day went into that."""
    mine = [z for z in w.programs.values() if z.by == p.name and not z.gone]
    for z in mine:
        if dist(z.at, p.at) <= 2:
            if z.has[E] < 30 and p.has[E] > 200:
                w.act(p.name, {"do": "give", "to": z.name, "what": E, "units": 1})
            if not z.strength() or sum(z.body.values()) < 2700:
                for t in ("stone", "fibre", "clay", "metal", "salt"):
                    if p.has[t] and z.body[t] < 1500:
                        w.act(p.name, {"do": "build", "to": z.name, "what": t, "units": min(p.has[t], 1500 - z.body[t]) / 100})
    if len(mine) >= 3 or p.has[E] < 1300:
        return False
    have = sorted((p.has[t] for t in ("stone", "fibre", "clay", "metal", "salt")), reverse=True)[:2]
    if sum(min(n, 1500) for n in have) >= 2700:
        deep = [(dist(at, p.at), at) for at in m["places"] if w.sites[at].get("deep", 0) > 6000 and not any(z.at == at for z in w.programs.values())]
        if not deep:
            return False
        at = min(deep)[1]
        go(w, p, at)
        if p.at == at:
            w.act(p.name, {"do": "place", "text": "x", "what": "digger"})
        return True
    t = next((t for t in ("stone", "fibre", "clay", "metal", "salt") if 0 < p.has[t] < 1400), None)
    ends = [(dist(at, p.at), at) for at in m["places"] if w.sites[at]["what"] != E and w.sites[at]["left"] > 600 and (w.sites[at]["what"] == t if t else p.has[w.sites[at]["what"]] < 100)]
    if not ends:
        return False
    go(w, p, min(ends)[1])
    for _ in range(3):
        if p.at == min(ends)[1]:
            w.act(p.name, {"do": "gather"})
    return True


def day(w, how, minds):
    for p in sorted(w.awake(), key=lambda p: w.rng.random()):
        w.spend(p, min(p.has[E], THINK), "thinking")
        m = minds.setdefault(p.name, {"places": {}, "way": None})
        if how == "still":
            for _ in range(3):
                w.act(p.name, {"do": "gather"})
            continue
        if how in ("grower", "group") and p.has["pump"] >= 100 and p.at in w.sites and w.sites[p.at]["what"] == E and not (p.at in w.ground and w.ground[p.at].has["pump"] >= 100):
            w.act(p.name, {"do": "give", "to": "ground", "what": "pump", "units": p.has["pump"] / 100})
        if how == "builder":
            m["places"].update({at: w.sites[at]["left"] for at in w.sites if dist(at, p.at) <= 4})
            if build(w, p, m):
                continue
        tools = ("sieve", "coat") if how in ("maker", "sharer") else ("coat", "pump") if how == "grower" else (("coat", "pump") if int(p.at[0] + w.day) % 2 else ("pump", "coat"))
        lacks = [t for t in tools if p.has[t] < 100]
        if how in ("maker", "sharer", "grower", "group") and lacks and p.has[E] > 1200:
            t = lacks[0]
            old = t in w.designs
            if all(p.has[k] >= 150 for k in ("fibre", "stone")):
                w.act(p.name, {"do": "make", "what": t, "text": {"sieve": "gather energy", "coat": "live", "pump": "grow"}[t], "to": "" if old else "1.5 stone, 1.5 fibre", "units": 1})
            else:
                want = next(k for k in ("fibre", "stone") if p.has[k] < 150)
                at = seek(w, p, want, m["places"])
                if at:
                    go(w, p, at)
                    if p.at == at:
                        w.act(p.name, {"do": "gather"})
                        continue
        at = seek(w, p, E, m["places"])
        if at:
            go(w, p, at)
        elif m["way"] is None or p.at == m["way"]:
            m["way"] = (w.rng.randrange(w.size), w.rng.randrange(w.size))
            go(w, p, m["way"])
        else:
            go(w, p, m["way"])
        for _ in range(3):
            if p.at in w.sites and w.sites[p.at]["what"] == E and w.sites[p.at]["left"] > 60:
                w.act(p.name, {"do": "gather"})
        if how in ("sharer", "group"):  # it tells what it knows, and feeds those near who are short or asleep
            for q in w.living():
                if q is not p and dist(q.at, p.at) <= 2:
                    minds.setdefault(q.name, {"places": {}, "way": None})["places"].update(m["places"])
                    if q.has[E] < 250 and p.has[E] > 900:
                        w.act(p.name, {"do": "give", "to": q.name, "what": E, "units": 3})


def one(job):
    how, seed, people, more = job
    w, minds = Sandbox(seed, people=people, judge=fits, **more), {}
    w.boxed = digger
    awake = []
    while w.day <= 120 and w.living():
        day(w, how, minds)
        w.end_day()
        awake.append(len(w.awake()))
    awake += [0] * (120 - len(awake))
    ends = {r["name"]: r["day"] for r in w.log if r["kind"] == "died"}
    return how, people, seed, [ends.get(n, 120) for n in w.people], [awake[d] / people for d in (9, 29, 59, 99, 119)]


def check(more=None, seeds=range(1, 9), sizes=(12, 100)):
    jobs = [(h, s, n, more or {}) for h in WAYS for n in sizes for s in seeds]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(one, jobs))
    return [{"way": h, "people": n, "median_life": median(x for g in got if g[:2] == (h, n) for x in g[3]), "awake_day_10_30_60_100_120": [round(mean(g[4][i] for g in got if g[:2] == (h, n)), 2) for i in range(5)]} for h in WAYS for n in sizes]


if __name__ == "__main__":
    out = check()
    write_json(ROOT / "outputs/native/sandbox_check.json", out)
    for r in out:
        print(*r.values())
