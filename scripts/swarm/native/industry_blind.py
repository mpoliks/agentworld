"""Can a being live here that knows only what it has seen? Scripted beings, no models, no cost.

python -m scripts.swarm.native.industry_blind    # writes outputs/native/industry_blind.json

In the other checks the scripts know the whole map, and so where salt lies. Agents see 4 tiles. Here everybody lives alone and by hand and knows only the places it has
seen; or it also tells everybody within hearing, each morning and truly, all the places it knows. Who knows no salt gives some of its three pieces of work a day to
looking for it, walking to where it has not been, and gathers energy with the rest. "free" is another way to live: whatever it knows, half of its work goes to other
things, for good, and the other half to energy. It asks whether the world leaves anybody the time to try something. The plan: docs/plans/industry.md
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.swarm.native.industry import Industry
from scripts.swarm.native.regions_check import THINK, go, worth
from scripts.swarm.native.sandbox import HEAR, SEE, E, dist

DAYS, MAPS, STOCK, AHEAD = 40, (1301, *range(301, 317)), 15, 8
SEARCH = (0, 1, 2, 3, "free")  # pieces of work a day for looking, while it knows of no salt
KNOWS = ("the map", "what it saw", "what it saw or was told")
WORLDS = {  # the world as it was played, and what might be changed in it
    "as played, 1.00 to be awake": {"live": 100},
    "0.50 to be awake": {"live": 50},
}


def one(job):
    seed, knows, search, more = job
    more = dict(more)
    live = more.pop("live", Industry.live)
    w = Industry(seed, **more)
    w.live = live
    known, mode, goal, seen = {}, {}, {}, {p.name: set() for p in w.living()}
    tiles = [(x, y) for x in range(w.size) for y in range(w.size)]

    def look(p):
        near = [t for t in tiles if dist(t, p.at) <= SEE]
        seen[p.name].update(near)
        known[p.name].update(t for t in near if t in w.sites)

    for p in w.living():
        known[p.name] = set(w.sites) if knows == KNOWS[0] else set()
        look(p)
    awake, salted, all_, first = [], 0, 0, {}
    while w.day <= DAYS:
        if "told" in knows:
            up = w.awake()
            told = {p.name: set().union(*(known[q.name] for q in up if dist(p.at, q.at) <= HEAR)) for p in up}
            known.update(told)
        for p in w.awake():
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
            salt = [a for a in known[p.name] if w.sites[a]["what"] == "salt"]
            if search == "free":
                p.works -= 1 + w.day % 2  # one piece and two by turns
                salt = []
            elif salt:
                first.setdefault(p.name, w.day)
            elif search and p.has[E] > 300:  # looks
                left = max(0, p.works - search)
                new = [t for t in tiles if t not in seen[p.name]]
                if new:
                    to = min(new, key=lambda t: (dist(t, p.at), abs(t[0] - w.size / 2) + abs(t[1] - w.size / 2), t))
                    while p.works > left:
                        works, at = p.works, p.at
                        step = min(dist(p.at, to), w.stride)
                        by = [round(a + (z - a) * step / max(1, dist(p.at, to))) for a, z in zip(p.at, to, strict=True)]
                        w.act(p.name, {"do": "move", "to": f"{by[0]} {by[1]}"})
                        look(p)
                        if p.at == at or p.works == works:
                            break
            now = mode.get(p.name, "salt")
            if now == "salt" and p.has["salt"] >= STOCK * 100:
                now = E
            elif now == E and p.has["salt"] < w.salt:
                now = "salt"
            mode[p.name] = now = E if not salt or p.has[E] < 300 else now
            spots = [a for a in known[p.name] if w.sites[a]["what"] == now]
            if not spots:
                continue
            busy = [g for n, g in goal.items() if n != p.name and w.people[n].awake]
            goal[p.name] = at = max(spots, key=lambda a: (worth(w, p, a, now, busy.count(a), AHEAD), a))
            while p.works > 0 and p.at != at:
                was = p.at
                go(w, p, at)
                look(p)
                if p.at == was or p.at != at:
                    break
            while p.at == at and p.works > 0 and w.act(p.name, {"do": "gather"}).startswith("You gathered"):
                pass
        w.end_day()
        awake.append(len(w.awake()))
    G = [e for e in w.log if e["kind"] == "gather" and e["what"] == E]
    salted, all_ = sum(e["lost"] == 0 for e in G), len(G)
    n = len(w.people)
    return {"seed": seed, "knows": knows, "search": search, "awake on day 25": awake[24] / n, "awake": awake[-1] / n, "living": len(w.living()) / n, "gathered": sum(e["got"] for e in G) / 100 / n / DAYS,
            "found salt": len(first) / n, "with salt": salted / max(1, all_)}  # fmt: skip


def check(maps=MAPS, worlds=WORLDS):
    jobs = [(s, k, d, more) for more in worlds.values() for k in KNOWS for d in (SEARCH if k != KNOWS[0] else (0,)) for s in maps]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(one, jobs, chunksize=2))
    out = {}
    for name, more in worlds.items():
        for k in KNOWS:
            for d in SEARCH if k != KNOWS[0] else (0,):
                v = [r for j, r in zip(jobs, got, strict=True) if j[1:] == (k, d, more)]
                keep = ("awake on day 25", "awake", "living", "gathered", "found salt", "with salt")
                out[f"{name} | knows {k}" + (f" | looks with {d}" if k != KNOWS[0] else "")] = {**{x: round(mean(r[x] for r in v), 2) for x in keep}, "worst map": round(min(r["awake"] for r in v), 2)}
    return out


if __name__ == "__main__":
    out = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/industry_blind.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items():
        print(k, v)
