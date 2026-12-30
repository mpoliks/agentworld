"""Does the shared ground give anybody a reason to need others? Scripted beings, no models, no cost.

python -m scripts.swarm.native.shared_check            # the sixteen maps of the plan; writes outputs/native/shared_check.json
python -m scripts.swarm.native.shared_check --try 4    # other maps, for setting the amounts; writes nothing

Everybody uses 2 of 3 pieces of work a day and thinks as much as the models did. Whoever has less than four days' energy goes for energy first. Then each does its part:
  surface  gathers energy at the springs, and nothing else
  one      eight who begin near each other build one well, supply it with salt and share what it brings
  own      the same eight, who tell each other as much, each with a well of its own
  sun      the same, each with a machine for the sun of its own
  lender   has some matter saved and gives it to a well of eight, which pays for it in energy with a fifth on top; or puts it into a well or a machine for the sun of its own. Else it gathers energy
The rules were fixed before this was run on its maps: docs/plans/shared_ground.md
"""

import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.swarm.native.regions_check import flip, go
from scripts.swarm.native.sandbox import BODY, FULL, REACH, E, dist
from scripts.swarm.native.shared import Shared

DAYS, LATE, MAPS, CREW = 100, 60, range(949, 965), 8
THINK, WORK, SAFE, KNOWS = 60, 2, 900, 8  # energy for a day's thinking; pieces of work used in a day; four days' energy; how far from its first place one knows the ground
GOOD, LOAN, BACK, DEAR = 0.7, 6000, 1.2 / 0.6, 4  # how good every machine is; matter that is lent; energy paid back for one of it: unused hands dig 0.6 of matter in the time in which they gather 1 of energy, and a fifth on top; and a dearer price, at which on the practice maps both gain


def worth(left):
    return min(left, FULL * (0.25 + 0.75 * min(1, left / 3000)))


def play(job):
    """job: (map, what each crew of eight does, what a being with savings does with them: "lend" them, or put them into its "own" well or a machine for the "sun"; which crews have such a being beside them)"""
    seed, parts, lend, *beside = job
    w = Shared(seed)
    w.engineer = lambda text, shares: ({text: GOOD}, "")
    solid = [m for m in w.matter if m != "salt"]
    left, groups, does = sorted(w.living(), key=lambda p: p.at), [], {}
    for part in parts:
        near = sorted(left, key=lambda p: (dist(p.at, left[0].at), p.name))[:CREW]
        groups.append({"part": part, "who": [p.name for p in near], "wells": {}, "owes": 0, "lent": 0})
        left = [p for p in left if p not in near]
    for g in groups:
        for n in g["who"]:
            does[n] = (g["part"], g)
    for p, g in zip(left, [groups[i] for i in beside], strict=False):
        for t in solid[:2]:  # its savings; without credit they go into a well of its own
            w.bring(p, t, LOAN // 2)
        does[p.name] = ("lender", {"part": "lend" if lend == "dear" else lend, "price": DEAR if lend == "dear" else BACK, "who": [p.name], "wells": {}, "owes": 0, "lent": 0, "to": g})
    for p in left:
        does.setdefault(p.name, ("surface", None))
    knows = {p.name: {a for a in w.sites if dist(a, p.at) <= KNOWS} | {w.lives_on.get(p.name, p.at)} for p in w.living()}
    knows = {n: {a for a in v if a in w.sites} for n, v in knows.items()}
    for _, g in does.values():
        if g:
            every = set().union(*(knows[n] for n in g["who"]), *([knows[n] for n in g["to"]["who"]] if "to" in g else []))
            for n in g["who"]:
                knows[n] = every
    got, awake, days = {n: [0, 0] for n in does}, [], Counter()

    def spots(p, *kinds):
        return [a for a in knows[p.name] if w.sites[a]["what"] in kinds and w.sites[a]["left"] > 60]

    def dig(p, *kinds):
        at = max(spots(p, *kinds), key=lambda a: (worth(w.sites[a]["left"]) * w.hands(p, w.sites[a]["what"]) - 25 * dist(a, p.at), a), default=None)
        if at is None:
            known = knows[p.name]
            go(w, p, tuple(min(w.size - 1, max(0, c + random.Random(f"{seed}:{w.day}:{p.name}:{i}").randint(-4, 4))) for i, c in enumerate(p.at)))
            known |= {a for a in w.sites if dist(a, p.at) <= 4}
            return
        go(w, p, at)
        while p.at == at and p.works > 0 and w.act(p.name, {"do": "gather"}).startswith("You gathered"):
            pass

    def where(p, g, part):
        """Where a machine stands best: near matter, salt and those who live from it."""
        k = knows[p.name]
        near = lambda t, *kinds: min((dist(t, a) for a in k if w.sites[a]["what"] in kinds), default=12)
        may = [a for a in k if w.sites[a].get("deep")] if part != "sun" else [a for a in k if w.sites[a]["what"] not in (E, "salt")]
        return min(may, key=lambda t: (near(t, *solid) + (near(t, "salt") if part != "sun" else 0) + mean(dist(t, w.people[n].at) for n in g["who"]), t), default=None)

    def work(p, part, g):
        """Bring what the machine lacks most."""
        placing = part == "lender" and g["lent"] < LOAN  # it goes on until all it has saved is in place, whatever it does with it
        lends = placing and g["part"] == "lend"
        if part == "lender" and not placing and g["part"] != "own":
            return dig(p, E)
        h = g["to"] if lends else g
        key, kind = p.name if h["part"] != "one" else "", "sun" if h["part"] == "sun" else "deep"
        if key not in h["wells"]:
            h["wells"][key] = [where(p, h, h["part"]), None]
        at, z = h["wells"][key]
        if at is None:
            return dig(p, E)
        whole = sum(z.body.values()) if z else 0
        load, salt = sum(p.has[t] for t in solid), p.has["salt"]
        wants = z and kind == "deep" and not placing and z.has["salt"] < 500 * z.strength() and spots(p, "salt")
        far = min((dist(at, a) for a in spots(p, *(["salt"] if wants else solid))), default=0)
        if wants and salt < 250 * max(2, far):
            return dig(p, "salt")
        if not wants and (whole >= 10 * BODY or part == "lender" and not placing):
            return dig(p, E)
        if not wants and load < min(250 * max(2, far), LOAN - g["lent"] if placing else 10**9) and spots(p, *solid):
            return dig(p, *solid)
        if go(w, p, at):
            if wants:
                w.act(p.name, {"do": "give", "to": z.name, "what": "salt", "units": salt / 100, "text": ""})
            if load and p.works > 0:
                part_of = min(1, (LOAN - g["lent"]) / load) if placing else 1
                give = {t: round(p.has[t] * part_of) for t in solid if round(p.has[t] * part_of)}
                w.act(p.name, {"do": "build", "to": z.name if z else "new", "what": ", ".join(f"{n / 100} {t}" for t, n in give.items()), "text": "" if z else kind})
                h["wells"][key][1] = z or w.programs[len(w.programs)]
                put = load - sum(p.has[t] for t in solid)
                if placing:
                    g["lent"] += put if put >= 5 or not give else LOAN  # crumbs are not worth another way
                if lends:
                    h["owes"] += round(put * g["price"])

    while w.day <= DAYS:
        for p in w.awake():
            part, g = does[p.name]
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
            p.works = WORK
            if g and "to" in g and g["to"]["owes"]:  # what is owed is paid out of the well, at most half of what is in it at a time
                h = g["to"]
                z = h["wells"].get("", [None, None])[1]
                n = min(h["owes"], z.has[E] // 2) if z else 0
                if n and (n > 500 or n == h["owes"]) and (dist(p.at, z.at) <= 4 or n >= min(2000, h["owes"]) and g["lent"]) and go(w, p, z.at):  # it comes for it when it is worth the way
                    before = p.has[E]
                    w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": n / 100})
                    n = p.has[E] - before  # what really came
                    h["owes"] -= n
                    got[p.name][w.day > LATE] += n
                    for q in h["who"]:
                        got[q][w.day > LATE] -= n / CREW
            z = (g["wells"].get("" if g["part"] == "one" else p.name) or [None, None])[1] if g else None
            if z and p.has[E] < 2 * SAFE and z.has[E] - min(g["owes"], z.has[E] // 2) > 300 and (dist(p.at, z.at) <= 4 or p.has[E] < SAFE):
                if go(w, p, z.at):
                    w.act(p.name, {"do": "take", "to": z.name, "what": E, "units": min(3000, z.has[E] - min(g["owes"], z.has[E] // 2)) / 100})
                    for q in (w.people[n] for n in g["who"]):
                        if not q.awake and not q.gone and dist(p.at, q.at) <= REACH and p.has[E] > 1000:
                            w.act(p.name, {"do": "give", "to": q.name, "what": E, "units": 4, "text": ""})
                if p.works <= 0:
                    continue
            if part == "surface" or g["part"] == "surface" or p.has[E] < SAFE:
                dig(p, E)
            else:
                work(p, part, g)
        for p in w.awake():
            days[p.name] += 1
        w.end_day()
        awake.append(len(w.awake()))
    owner = {z.name: g["who"] if k == "" else [k] for _, g in does.values() if g for k, (_, z) in g["wells"].items() if z}
    for e in w.log:
        if e["kind"] == "gather" and e["what"] == E:
            for n in owner.get(e["by"], [e["by"]] if e["by"] in got else []):
                got[n][e["day"] > LATE] += e["got"] / len(owner.get(e["by"], [1]))
    w.audit()
    by = Counter(), Counter(), Counter()
    for n, (part, _) in does.items():
        by[0][part] += got[n][1] / 100 / (DAYS - LATE)
        by[1][part] += (got[n][0] + got[n][1]) / 100 / DAYS
        by[2][part] += 1
    crews = [sum(sum(got[n]) for n in g["who"]) / 100 / DAYS / CREW for g in groups]
    return {"crews": crews, "late of each": {n: v[1] / 100 / (DAYS - LATE) for n, v in got.items()}, "who": [g["who"] for g in groups], "crews late": [mean(got[n][1] for n in g["who"]) / 100 / (DAYS - LATE) for g in groups],
            "awake days": mean(days[n] for n in does), "crews awake": [mean(days[n] for n in g["who"]) for g in groups], "owed": [round(g["to"]["owes"] / 100, 2) for _, g in does.values() if g and "to" in g], "awake": awake[-1] / len(does), "late": {k: v / by[2][k] for k, v in by[0].items()}, "whole": {k: v / by[2][k] for k, v in by[1].items()}, "deep": round(mean(w.depth(a) for a in w.of), 1),
            "lent": [(round(g["lent"] / 100), round(g["to"]["owes"] / 100)) for _, g in does.values() if g and "to" in g],
            "wells": Counter(z.strength() for z in w.programs.values() if z.by not in ("",) and z.about in ("deep", "sun") and not z.gone)}  # fmt: skip


SCENES = {
    "nobody digs": ([], None),
    "half dig": (["one"] * 3, None),
    "one or own": (["one", "own"] * 3, None),
    "own or one": (["own", "one"] * 3, None),
    "one or sun": (["one", "sun"] * 3, None),
    "sun or one": (["sun", "one"] * 3, None),
    **{f"{use} {i}": (["one"] * 5, use, i) for use in ("own", "sun", "lend", "dear") for i in range(5)},  # one crew alone gets an advance
    "all lend": (["one"] * 5, "lend", *range(5)),  # and all five at once
    "none lends": (["one"] * 5, "own", *range(5)),
    "all dig": (["one"] * 6, None),
    "six at the surface": (["surface"] * 6, None),
    **{f"first to dig {i}": ([*["surface"] * i, "one", *["surface"] * (5 - i)], None) for i in range(6)},  # one crew digs and nobody else
    **{f"last to dig {i}": ([*["one"] * i, "surface", *["one"] * (5 - i)], None) for i in range(6)},  # all others dig and one crew does not
    "all for themselves": (["own"] * 6, None),
}


def check(maps=MAPS):
    jobs = [(s, *v) for v in SCENES.values() for s in maps]
    with ProcessPoolExecutor(4) as pool:
        flat = list(pool.map(play, jobs))
    n = len(maps)
    r = {k: flat[i * n : (i + 1) * n] for i, k in enumerate(SCENES)}
    m = lambda rows, *keys: round(mean(x[keys[0]][keys[1]] if len(keys) > 1 else x[keys[0]] for x in rows), 2)
    both = lambda a, b, part: [(x["late"][part] + y["late"][part]) / 2 for x, y in zip(r[a], r[b], strict=True)]
    one, own = both("one or own", "own or one", "one"), both("one or own", "own or one", "own")
    one_, sun = both("one or sun", "sun or one", "one"), both("one or sun", "sun or one", "sun")
    def credit(kind):
        gains, same = [], []
        for k in range(n):
            pairs = [(r[f"own {i}"][k], r[f"sun {i}"][k], r[f"{kind} {i}"][k], i) for i in range(5)]
            each = [(z["crews"][i] - (x["crews"][i] + y["crews"][i]) / 2, z["whole"]["lender"] - max(x["whole"]["lender"], y["whole"]["lender"])) for x, y, z, i in pairs]  # the lender against what would have been best for it instead
            gains.append([mean(v) for v in zip(*each, strict=True)])
            same += [(c > 0, d > 0, sum(z["owed"]) == 0) for (c, d), (_, _, z, _) in zip(each, pairs, strict=True)]
        crew, lender = zip(*gains, strict=True)
        return {"crew": round(mean(crew), 2), "lender": round(mean(lender), 2), "both better off on": sum(a > 0 and b > 0 for a, b in gains),
                "the same crew and its lender": {"crew gains": sum(a for a, _, _ in same), "lender gains": sum(b for _, b, _ in same), "both": sum(a and b for a, b, _ in same), "all paid": sum(c for _, _, c in same), "pairs": len(same)}}  # fmt: skip

    first = [mean(r[f"first to dig {i}"][k]["crews late"][i] - r["six at the surface"][k]["crews late"][i] for i in range(6)) for k in range(n)]
    last = [mean(r["all dig"][k]["crews late"][i] - r[f"last to dig {i}"][k]["crews late"][i] for i in range(6)) for k in range(n)]
    stay = [0, 0]  # the same beings in both worlds: those who do not dig when others do
    for a, b in zip(r["nobody digs"], r["half dig"], strict=True):
        who = set(b["late of each"]) - {q for c in b["who"] for q in c}
        stay = [t + mean(x["late of each"][q] for q in who) / n for t, x in zip(stay, (a, b), strict=True)]
    race = [mean(y["crews"]) - mean(x["crews"]) for x, y in zip(r["none lends"], r["all lend"], strict=True)]
    out = {
        "surface, energy a day, days 61 to 100": {"nobody digs": round(stay[0], 3), "half dig": round(stay[1], 3)},
        "does it pay to dig, energy a day, days 61 to 100": {"for the first, when nobody else does": [round(mean(first), 2), sum(x > 0 for x in first)], "for the last, when all others do": [round(mean(last), 2), sum(x > 0 for x in last)]},
        "awake days of 100": {k: round(mean(x["awake days"] for x in r[k]), 1) for k in ("nobody digs", "half dig", "all dig", "all for themselves")},
        "those who dig, the same": {k: m(r[k], "late", "one") for k in ("half dig", "all dig")},
        "one well for eight against eight wells": [round(mean(one), 2), round(mean(own), 2), sum(a > b for a, b in zip(one, own, strict=True)), flip([a - b for a, b in zip(one, own, strict=True)])],
        "one well for eight against the sun for each": [round(mean(one_), 2), round(mean(sun), 2), sum(a > b for a, b in zip(one_, sun, strict=True))],
        "credit, gain a day over 100 days": {"a fifth on top": credit("lend"), f"{DEAR} energy for one of matter": credit("dear"), "a crew, when all five borrow": round(mean(race), 2)},
        "awake on day 100": {k: [m(v, "awake"), round(min(x["awake"] for x in v), 2)] for k, v in r.items() if not k[-1].isdigit()},
        "how deep on day 100": {k: m(v, "deep") for k, v in r.items() if not k[-1].isdigit()},
        "wells on the first map": {k: dict(sorted(v[0]["wells"].items())) for k, v in r.items() if not k[-1].isdigit()},
        "maps": n,
    }
    need, alive = 0.75 * n, [x["awake"] for x in r["all dig"]]
    out["rules"] = {
        "1 standing still costs": stay[1] <= 0.75 * stay[0],
        "2 together beats alone": out["one well for eight against eight wells"][2] >= need,
        "3 an advance pays for both, with a fifth on top": out["credit, gain a day over 100 days"]["a fifth on top"]["both better off on"] >= need,
        "3b there is a price at which it does": out["credit, gain a day over 100 days"][f"{DEAR} energy for one of matter"]["both better off on"] >= need,
        "4 not the end of everybody": mean(alive) >= 0.5 and min(alive) >= 0.25,
        "5 the sun is no way round it": out["one well for eight against the sun for each"][2] >= need,
        "6 they would dig of their own accord": sum(v > 0 for v in first) >= need and sum(v > 0 for v in last) >= need,
    }
    return out


if __name__ == "__main__":
    t = time.time()
    if "--try" in sys.argv:
        print(json.dumps(check(range(801, 801 + int(sys.argv[sys.argv.index("--try") + 1]))), indent=1), round(time.time() - t), "s")
        raise SystemExit
    out = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/shared_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1), round(time.time() - t), "s")
