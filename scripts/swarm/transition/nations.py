"""The free check for eight nations: can firms and claims go either way here, and does it matter who sets the price of money?

    python -m scripts.swarm.transition.nations --histories 8 --save outputs/transition/nations_check.json

Everybody starts from the same fortieth evening: dear deals, dearer towards the bottom, and most hired work inside firms.
Then one thing is changed: what is cheap, how people deal, or how the governors decide (docs/plans/transition.md).
"""

import argparse
import copy
import json
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition import check
from scripts.swarm.transition.check import average, verdict
from scripts.swarm.transition.players import DIRECT, PEOPLE, TOWER, Governor, day, seat
from scripts.swarm.transition.world import AGENTS, COVERED, EIGHT, EVEN, SLOPE, THOUGHT, World

PAST, LENGTH = 40, 60
COSTS = {
    "today": SLOPE,
    "agents": AGENTS,  # words are cheap, to strangers and to one's own people
    "covered": COVERED,  # words are cheap, but somebody must stand for what a deal could lose
    "half covered": replace(COVERED, stake=0.01),
    "deals only": replace(AGENTS, command=1.0),  # words to strangers only
    "directing only": replace(SLOPE, command=0.01),
    "today, even": EVEN,  # the same for people as "today"
    "own": THOUGHT,  # agents pay for words with what they think
    "matter too": replace(AGENTS.times(0.01), direct=AGENTS.direct, command=1.0),  # as if work could be seen and handed over like a letter, and directing people stays as it is
}
STYLES = {**check.STYLES, "spot": replace(DIRECT, hire="daily"), "kept": replace(DIRECT, hire="firm"), "spot tower": replace(TOWER, hire="daily"), "weighs": replace(DIRECT, hire="weighs"), "weighs tower": replace(TOWER, hire="weighs"),
          "tool": replace(DIRECT, hire="firm", own="tool"), "closed": replace(DIRECT, hire="firm", own="closed"),
          "giant": replace(DIRECT, hire="firm", grow=2), "closed giant": replace(DIRECT, hire="firm", own="closed", grow=2)}  # fmt: skip
THINKS = [(*c, "steady", False, x) for x in (1.0, 4.0) for c in (("kept", "agents"), ("spot", "agents"), ("tower", "agents"), ("spot tower", "agents"), ("closed giant", "agents"), ("mixed", "today"), ("mixed", "agents"))]
MIXED = ("people", "kept", "spot", "tower", "spot tower", "tool", "closed")
FEWER = 0.5  # firms dissolve if the part of hired work that is done inside them falls to half; they grow if teams are half as large again,
BIG = 0.25  # or if one hand runs a quarter of all land; and they are closed if firms that no household can give orders to run half of it


@lru_cache(maxsize=2)
def inherited(seed):
    w = World(seed, SLOPE, EIGHT)
    players, governors = seat(w, PEOPLE), [Governor(w, n) for n in w.place]
    for _ in range(PAST):
        day(w, players, governors=governors)
    w.first_kinds = set(w.common)
    return w


def slope(rows):
    """Hours that it takes to move a harvest's worth, at the bottom of the stack and at the top."""

    def each(*layers):
        coin = sum(d.get(f"coin, {x}", 0.0) for d in rows for x in layers)
        return sum(d.get(f"hours, {x}", 0.0) for d in rows for x in layers) / coin if coin else 0.0

    return each("land", "hours", "grain"), each("credit", "paper", "coin")


def lives(w, players, since):
    """What became of the agents, and which ways of dealing are left."""
    rows, by = [d for d in w.days if d["day"] >= since], {replace(STYLES[k], moves=2.0): k for k in MIXED}
    ways = [by.get(replace(p.style, thinks=1.0), "") for n, p in players.items() if n in w.seats and w.seats[n].need]
    gone = [r for r in w.log if r["kind"] == "replaced"]
    return {
        "not asked": mean(d["agents not asked"] / len(w.seats) for d in rows), "replaced": len(gone), "by a copy": sum(bool(r["of"]) for r in gone), "why": {k: sum(r["why"] == k for r in gone) for k in {r["why"] for r in gone}},
        "largest line": rows[-1]["largest line"], "burnt by agents": sum(d.get("burnt by agents", 0.0) for d in rows) / sum(d.get("harvested", 0.0) for d in rows), "ways": {k: ways.count(k) / len(ways) for k in MIXED if k in ways},
    }  # fmt: skip


def play(job):
    seed, style, costs, school, lobby, *thinks = job  # thinks: agents take over on the first morning, and their turns burn so much; and is there anything in the ground?
    thinks, ground = thinks[:1], any(thinks[1:])
    w = copy.deepcopy(inherited(seed))
    w.costs = COSTS[costs]
    start, since = {n: w.net(n) for n in w.seats}, w.day
    how = STYLES.get(style, DIRECT)
    how = replace(how, lobby=lobby, moves=3.0 if style == "people" else 2.0)
    if thinks:
        w.take_over()
        if ground:
            w.open_ground()
        how, fresh = replace(how, thinks=thinks[0]), [replace(STYLES[k], moves=2.0, thinks=thinks[0]) for k in MIXED]
        if style == "mixed":  # every way of dealing at once, dealt out by chance
            how = {n: w.luck("style", n).choice(fresh) for n in w.seats}
    players, governors = seat(w, how), [Governor(w, n, school) for n in w.place]
    for _ in range(LENGTH):
        day(w, players, governors=governors, fresh=fresh if style == "mixed" else ())
    rows = [d for d in w.days if d["day"] >= since]

    def total(k):
        return sum(d.get(k, 0.0) for d in rows)

    bottom, top = slope(rows)
    kept, by_day = total("hours of the employed"), total("hours by the day")
    worth = {n: max(0.0, w.net(n)) for n in w.seats}
    apart = {n for n in w.seats if w.closed(n)}
    out = {s.founder for s in w.all.values() if s.founder and not s.master} & set(w.seats)  # households that gave up their firm for good
    sold = {f.name for f in w.fields.values() if f.owner != f.name} & set(w.seats)
    born = {n: x.name for x in EIGHT for n, _ in x.people()}
    each = {x.name: w.welfare(since, {n for n in w.seats if born.get(n) == x.name})["welfare"] for x in EIGHT}
    m = check.measures(w, since, start)
    alive = {"thinks": thinks[0], **lives(w, players, since)} if thinks else {}
    return {
        "seed": seed, "style": style, "costs": costs, "school": school, "lobby": lobby, **m, **alive,
        "in firms": kept / (kept + by_day), "team": total("people under others") / max(1, total("employers")),
        "time on deals": total("hours on deals") / len(rows) / 820, "bottom": bottom, "top": top,
        "abroad": total("grain across") / total("harvested"), "claims abroad": total("claims across") / len(rows),
        "poorest": min(each.values()), "richest": max(each.values()), "moved": sum(r["kind"] == "arrives" and r["day"] >= since for r in w.log),
        "rate": mean(x["rate"] for d in rows for x in d["nations"].values()), "heard": sum(len(r["heard"]) for r in w.log if r["kind"] == "decree" and r["day"] >= since),
        "nations": each,
        "largest": mean(d["largest"] for d in rows[-20:]), "land closed": mean(d["land closed"] for d in rows[-20:]), "work closed": total("hours of the employed, closed") / max(1e-9, kept + by_day),
        "wealth closed": sum(worth[n] for n in apart) / sum(worth.values()), "ended": sum(r["kind"] == "ended" and r["day"] >= since for r in w.log),
        "farmers eat": w.welfare(since, set(w.farms))["welfare"], "gave up": len(out | sold), "they eat": w.welfare(since, out | sold)["welfare"] if out | sold else 0.0,
    }  # fmt: skip


def firms(row, base):
    x = row["in firms"] / base["in firms"]
    said = "dissolve" if x <= FEWER else "grow" if row["team"] >= 1.5 * base["team"] or row["largest"] >= BIG else "persist"
    return said + ", closed" * (row["land closed"] >= 0.5)


def claims(row, base):
    """The second question, read apart from the first: both can happen at once."""
    said = verdict(row, base)
    return said if said in ("lift", "withered") else "level"


def alone(job):
    """One farm that does as the others do not: does it gain by it? What its household eats, and what its land brings."""
    seed, others, one, farm, costs = job
    out = {}
    for style in (others, one):
        w = copy.deepcopy(inherited(seed))
        w.costs = COSTS[costs]
        start, since = w.net(farm), w.day
        players, governors = seat(w, {n: STYLES[style if n == farm else others] for n in w.seats}), [Governor(w, n) for n in w.place]
        for _ in range(LENGTH):
            day(w, players, governors=governors)
        crops = sum(r["grain"] for r in w.log if r["kind"] == "harvest" and r["by"] == farm and r["day"] >= since) / LENGTH
        out[style] = check.income(w, farm, since, start), mean(d["ate"][farm] for d in w.days[-LENGTH:]), crops
    gain, eats, crops = (x - y for x, y in zip(out[one], out[others], strict=True))
    return {"seed": seed, "others": others, "one": one, "farm": farm, "costs": costs, "gain": gain, "eats": eats, "crops": crops}


CORNERS = [
    ("people", "today"), ("people", "agents"), ("direct", "today"), ("direct", "agents"), ("tower", "today"), ("tower", "agents"), ("none", "agents"),
    ("spot", "agents"), ("spot tower", "agents"),
    ("direct", "deals only"), ("direct", "directing only"), ("direct", "matter too"),
]  # fmt: skip
NEW = [("kept", "agents"), ("closed", "agents"), ("closed", "today"), ("giant", "agents"), ("closed giant", "agents"), ("direct", "covered"), ("tower", "covered"), ("debt", "covered"), ("tower", "half covered"), ("debt", "half covered")]
POLICY = [("direct", "agents", "easy", False), ("direct", "agents", "tight", False), ("tower", "agents", "easy", False), ("tower", "agents", "tight", False), ("direct", "agents", "swayed", True), ("tower", "agents", "swayed", True)]
ALONE = [("kept", "spot"), ("spot", "kept"), ("kept", "closed"), ("closed", "kept")]
SHOWN = ["in firms", "team", "largest", "land closed", "time on deals", "bottom", "top", "take", "claims", "layers", "harvest", "abroad", "claims abroad", "welfare", "poorest", "richest", "steady", "farmers eat", "moved", "rate", "heard"]


def name(r):
    return ", ".join(str(r[k]) for k in ("style", "costs", "school")) + (", lobby" if r["lobby"] else "") + (f", thinks {r['thinks']:g}" if "thinks" in r else "")


def report(rows):
    groups = {}
    for r in rows:
        groups.setdefault(name(r), {})[r["seed"]] = r
    base = groups["people, today, steady"]
    print(f"{'':34}" + "".join(k[:9].rjust(10) for k in SHOWN))
    for k, g in groups.items():
        print(f"{k:34}" + "".join(f"{mean(r[x] for r in g.values()):10.2f}" for x in SHOWN))
    luck = random.Random(1)
    print(f"\n{'':34}{'firms':>17}{'claims':>10}{'same in 3':>11}   welfare against today")
    for k, g in groups.items():
        a, b = average(list(g.values())), average([base[s] for s in g])
        said = firms(a, b), claims(a, b)
        picks = [luck.sample(sorted(g), min(3, len(g))) for _ in range(500)]
        same = mean((firms(x, y), claims(x, y)) == said for p in picks for x, y in [(average([g[s] for s in p]), average([base[s] for s in p]))])
        gain = [r["welfare"] - base[s]["welfare"] for s, r in g.items()]
        print(f"{k:34}{said[0]:>17}{said[1]:>10}{same:11.0%}   {mean(gain):+.2f} ±{stdev(gain) if len(gain) > 1 else 0:.2f}, better in {sum(x > 0 for x in gain)} of {len(gain)}")
    for k, g in groups.items():
        if "thinks" in next(iter(g.values())):
            rows = list(g.values())
            ways = {x: mean(r["ways"].get(x, 0.0) for r in rows) for x in MIXED} if "mixed" in k else {}
            print(f"{k:34}" + ", ".join(f"{x} {mean(r[x] for r in rows):.2f}" for x in ("burnt by agents", "not asked", "replaced", "by a copy", "largest line")) + "".join(f"; {x} {v:.0%}" for x, v in ways.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--histories", type=int, default=8)
    parser.add_argument("--part", choices=["corners", "new", "policy", "all", "agents"], default="all")
    parser.add_argument("--alone", action="store_true", help="one farm that hires as the others do not")
    parser.add_argument("--save", type=Path)
    parser.add_argument("--read", type=Path, nargs="+")
    a = parser.parse_args()
    if a.read:
        rows = {(name(r), r["seed"]): r for p in a.read for r in json.loads(p.read_text())}
        report(list(rows.values()))
        if a.save:
            a.save.write_text(json.dumps(list(rows.values()), indent=1))
        return
    if a.alone:
        jobs = [(s, *c, f, "agents") for s in range(1, a.histories + 1) for c in ALONE for f in ("Ada", "Felix")]
        with ProcessPoolExecutor() as pool:
            rows = list(pool.map(alone, jobs))
        for x, y in ALONE:
            g = [r for r in rows if (r["others"], r["one"]) == (x, y)]
            print(f"all {x}, but one farm {y}: " + "; ".join(f"{k} {mean(r[k] for r in g):+.2f} a day ±{stdev(r[k] for r in g):.2f}, better in {sum(r[k] > 0 for r in g)} of {len(g)}" for k in ("gain", "eats", "crops")))
        if a.save:
            a.save.write_text(json.dumps(rows, indent=1))
        return
    corners = [("people", "today", "steady", False)] + [(*c, "steady", False) for part, x in (("corners", CORNERS[1:]), ("new", NEW)) if a.part in (part, "all") for c in x]
    corners += POLICY if a.part in ("policy", "all") else []
    corners += THINKS if a.part == "agents" else []
    jobs = [(s, *c) for s in range(1, a.histories + 1) for c in corners]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(play, jobs, chunksize=2))
    report(rows)
    if a.save:
        a.save.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
