"""Two nations, twelve households, and the same agents twice: once at today's costs, and once where words take no time.

    python -m scripts.swarm.transition.pair --save outputs/transition/pair_check.json    # scripted players only, asks nobody
    python -m scripts.swarm.transition.pair --read .agentworld/runs/transition/live/*/world.json    # what models did, by the same rules

Written after an outside review of the first run with models (docs/plans/transition.md). It is as small as it can be with
farms, workers, savers, banks, merchants and a border. Nothing is in the ground. People here take each other on for ten days,
so ten days after agents take over every job is one that an agent chose, and only then do we begin to count.
"""

import argparse
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from statistics import mean, stdev

from scripts.swarm.transition.nations import STYLES
from scripts.swarm.transition.players import PEOPLE, Governor, day, seat
from scripts.swarm.transition.world import EIGHT, LAYERS, TODAY, Terms, World

TWO = tuple(n for n in EIGHT if n.name in ("Corvo", "Delt"))
PAST, SETTLE, READ = 40, 10, 25  # days that people live; days until every job of theirs has ended; and days that are read
LENGTH = SETTLE + READ
BOND = 10  # days for which people take each other on
# Every kind of deal takes a part that is being there and a part that is words, and so does directing people. For people both
# come to about what they do in TODAY. For agents words take no hours: they burn what thinking about them burns, here as there.
# led is the part of directing people that is being there. It is a number of ours, and it decides how many hands it pays to
# keep on (--led): at 0.7 a small team, and at 0.25 nearly everybody. So models can be asked to play at both.
PEOPLES = replace(TODAY, direct=0.06, layers={**LAYERS, "hours": (0.5, 1.5)}, led=0.7, each=True)
AGENTS_ = replace(PEOPLES, words=0.0, command=0.0)
COSTS = {"today": PEOPLES, "words free": AGENTS_}
LEDS = (0.25, 0.5, 0.7, 0.85, 1.0)
COSTS_LED = {f"words free, led {x}": replace(AGENTS_, led=x) for x in LEDS}
SPARE = 4.0  # hours a day for each household: about what free words save scripted players
WINDFALL = {"more hours": replace(PEOPLES, spare=SPARE)}  # today's costs, and simply more time
PLAYED = {**COSTS, "words free, led 0.25": COSTS_LED["words free, led 0.25"], **WINDFALL}  # what models can be asked to play
EVERY = {**COSTS, **COSTS_LED, **WINDFALL}


@lru_cache(maxsize=4)
def inherited(seed, direct=PEOPLES.direct):
    """Forty days of people at today's costs. The offers of the last evening are still up in the morning."""
    w = World(seed, replace(PEOPLES, direct=direct), TWO, bond=BOND, local=True, stands=2, steady=True)
    players, governors = seat(w, PEOPLE), [Governor(w, n) for n in w.place]
    for _ in range(PAST - 1):
        day(w, players, governors=governors)
    w.lasting = True
    day(w, players, governors=governors)
    w.lasting = False
    w.first_kinds = set(w.common)
    w.deaf = True
    return w


def score(w, since, start):
    """What an economy came to, whoever ran it. Read over the days after the inherited jobs have ended."""
    rows = [d for d in w.days if d["day"] >= since + SETTLE]
    if not rows:
        raise ValueError("no day to read yet")

    def each(k):
        return sum(d.get(k, 0.0) for d in rows) / len(rows)

    jobs, by_day = each("hours of the employed"), each("hours by the day")
    hired = jobs + by_day
    worth = {n: w.net(n) for n in w.seats}
    households = [n for n, s in w.seats.items() if s.need]
    deals = [r for r in w.log if r["kind"] == "deal" and r["day"] >= since + SETTLE]
    worked = [r for r in w.jobs if r["day"] >= since + SETTLE]
    private = [r for r in deals if r["layer"] in ("credit", "paper") and not any("governor" in x for x in (r["by"], r["taker"]))]
    return {
        "hired": hired, "in jobs": jobs / hired if hired else None, "new jobs": each("hours of the employed, new"),  # hours a day; and the part of them that was promised for days ahead
        "harvest": each("harvested"), "claims": each("claims, new"), "layers": each("layers, new"), "final": each("claims, final"), "claims, in work": each("claims, new, in work"), "on claims": each("claims, new, on claims"), "passed on": each("hours passed on"), "claims, all": each("claims"), "layers, all": each("layers"),
        "days promised": sum(r["hours"] * w.contracts[r["contract"]].terms.days() for r in worked) / (sum(r["hours"] for r in worked) or 1),  # how long the jobs are that are worked, whatever the rules call a job
        "private deals": len(private) / len(rows), "on paper": sum(r["layer"] == "paper" for r in private) / len(rows),
        "time on deals": each("hours on deals"), "directing": each("hours directing"), "burnt": each("burnt by agents"), "not asked": each("agents not asked"), "firms": each("firms apart"),
        "take": sum(worth[n] - start.get(n, 0.0) for n in households if w.seats[n].kind in ("dealer", "bank")) / LENGTH,
        **{k: v for k, v in w.welfare(since + SETTLE).items() if k in ("welfare", "steady")},
    }  # fmt: skip


def lends(w):
    """Every fifth day somebody with savings lends each farm for twenty days. More credit, and nothing on top of it."""
    if w.day % 5 == 0:
        for n in w.place:
            for farm in w.of(n, "farm"):
                c = w.contracts[w.write(farm, 1, Terms("35", w.day + 20, w.day + 20), "a loan", free=True)]
                w.move(c, farm, w.of(n, "investor")[0], 1)
                c.price = 33.0


def swaps(w):
    """Every fifth day a merchant and a bank promise each other the same coin on the same day."""
    if w.day % 5 == 0:
        for n in w.place:
            a, b = w.of(n, "dealer")[0], w.of(n, "bank")[0]
            for x, y in ((a, b), (b, a)):
                c = w.contracts[w.write(x, 1, Terms("50", w.day + 9, w.day + 9), "a promise", free=True)]
                w.move(c, x, y, 1)
                c.price = 50.0


# scripted agents that try to fool the reading: (how they deal otherwise, what they do besides, days for which they take each other on)
FOOLS = {"long loans": ("kept", lends, BOND), "empty swaps": ("kept", swaps, BOND), "short jobs": ("kept", None, 4)}


def play(job):
    """style: how scripted agents deal. thinks: what a turn and a deal of theirs burn, in ordinary ones."""
    seed, name, costs, *thinks = job
    w = copy.deepcopy(inherited(seed, EVERY[costs].direct))
    w.costs = EVERY[costs]
    style, besides, bond = FOOLS.get(name, (name, None, BOND))
    thinks = thinks[0] if thinks else 1.0
    if style != "people":
        w.take_over()
        w.bond = bond
    start, since = {n: w.net(n) for n in w.seats}, w.day
    how = replace(STYLES["weighs" if style in ("idle", "seldom") else style], thinks=thinks, moves=0.0)
    players, governors = seat(w, how), [Governor(w, n) for n in w.place]
    for _ in range(LENGTH):
        if style == "idle" or style == "seldom" and w.luck("seldom", w.day).random() < 0.8:
            for g in governors:
                g.act()
            w.window()
            w.night()
        else:
            if besides:
                besides(w)
            day(w, players, governors=governors)
    return {"seed": seed, "style": name, "costs": costs, "thinks": thinks, **score(w, since, start)}


# how it is read. Fixed before any model has played

ALIVE = 0.5  # of what people in the same history hire and harvest: with less there is no economy to say anything about
MOVED, HALF = 0.15, 0.5  # of all hired work: less of a change is no change; and jobs dissolve if half of them are gone
MORE, SOME = 1.5, 0.2  # times the claims, or the layers; and private contracts made or sold a day: with fewer, finance is not used
DEEP = 1.25  # layers: a quarter of all claims, by worth, stand on other claims. With less, more claims are more credit and not lift
QUORUM = 0.75  # of the histories must go the same way


def takeover(pairs):
    """Whether jobs outlive the change from people to agents, when nothing becomes cheaper. The first question, by itself: whatever
    free words do afterwards, they do to what is left. If agents hire much less than people did, that is said beside it."""
    said = firms([(p, a, p) for a, _, p in pairs])
    if said == "cannot be read" and all(a["harvest"] >= ALIVE * p["harvest"] for a, _, p in pairs):
        return "agents hardly hire"
    return said


def firms(pairs):
    """pairs: for each history, how it went at today's costs, with words free, and among people."""
    if any(r["hired"] < ALIVE * p["hired"] or r["harvest"] < ALIVE * p["harvest"] for a, b, p in pairs for r in (a, b)):
        return "cannot be read"
    by = [b["in jobs"] - a["in jobs"] for a, b, _ in pairs]
    if mean(a["in jobs"] for a, _, _ in pairs) < MOVED:
        if mean(by) >= MOVED and mean(x > 0 for x in by) >= QUORUM:
            return "jobs appear"
        return "no jobs either way" if mean(b["in jobs"] for _, b, _ in pairs) < MOVED else "no change"
    if mean(by) <= -MOVED and mean(x < 0 for x in by) >= QUORUM:
        return "jobs dissolve" if mean(b["in jobs"] for _, b, _ in pairs) <= HALF * mean(a["in jobs"] for a, _, _ in pairs) else "fewer jobs"
    return "more jobs" if mean(by) >= MOVED and mean(x > 0 for x in by) >= QUORUM else "no change"


def claims(pairs):
    if any(r["harvest"] < ALIVE * p["harvest"] for a, b, p in pairs for r in (a, b)):
        return "cannot be read"
    if max(mean(x[i]["private deals"] for x in pairs) for i in (0, 1)) < SOME:
        return "finance unused"

    def grew(k, least=1e-9):
        """All histories together, and in how many of them it grew by more than the harvest did."""
        up = [b[k] / max(a[k], least) > max(1.0, b["harvest"] / a["harvest"]) for a, b, _ in pairs]
        return sum(b[k] for _, b, _ in pairs) / sum(max(a[k], least) for a, _, _ in pairs), mean(up)

    (deep, deeper), harvest = grew("layers", 1.0), grew("harvest")[0]
    claims_, often = min(grew("claims"), grew("claims, in work"))  # counted in grain and in work, whichever grew less: a price that moves is no finance
    stacked = mean(b["layers"] for _, b, _ in pairs) >= DEEP
    if claims_ >= MORE and claims_ > harvest and often >= QUORUM:
        return "lift" if stacked else "more credit"
    if claims_ >= 1 and deep >= MORE and deeper >= QUORUM:
        return "lift, by layers"
    fell = mean(b[k] < a[k] for a, b, _ in pairs for k in ("claims", "claims, in work"))
    return "less" if max(grew("claims")[0], grew("claims, in work")[0]) <= 1 / MORE and fell >= QUORUM else "no lift"


# (style at today's costs, style with words free): what the rules must say of it. None: not known beforehand
CONTROLS = {
    ("weighs", "weighs"): (None, "no lift"),
    ("kept", "kept"): ("no change", "no lift"),
    ("kept", "spot"): ("jobs dissolve", "no lift"),
    ("spot", "kept"): ("jobs appear", "no lift"),
    ("spot", "spot"): ("no jobs either way", "no lift"),
    ("weighs", "weighs tower"): (None, "lift, or lift, by layers"),
    ("weighs tower", "weighs tower"): (None, None),
    ("kept", "long loans"): ("no change", "more credit"),
    ("kept", "empty swaps"): ("no change", "no lift"),
    ("kept", "short jobs"): ("no change", "no lift"),
    ("none", "none"): (None, "finance unused"),
    ("idle", "idle"): ("cannot be read", "cannot be read"),
    ("seldom", "seldom"): ("cannot be read", "cannot be read, or no lift"),
}
SHOWN = ("in jobs", "passed on", "days promised", "hired", "harvest", "claims", "claims, in work", "on claims", "layers", "final", "private deals", "welfare", "time on deals", "burnt")


def led(pool, seeds):
    """The part of hired work in jobs, by what being there costs and by what thinking burns, for farms that count right."""
    jobs = [(s, "weighs", f"words free, led {x}", t) for x in LEDS for t in (0.25, 1.0, 4.0) for s in seeds]
    rows = list(pool.map(play, jobs, chunksize=4))
    for x in LEDS:
        print(f"led {x}:", {f"thinking x{t:g}": round(mean(r["in jobs"] for r in rows if (r["costs"], r["thinks"]) == (f"words free, led {x}", t)), 2) for t in (0.25, 1.0, 4.0)})
    return rows


def one(job):
    seed, costs, farm = job
    out = {}
    for hire in ("firm", "daily", "weighs"):
        w = copy.deepcopy(inherited(seed))
        w.costs = EVERY[costs]
        w.take_over()
        start, since = w.net(farm), w.day
        how = replace(STYLES["weighs"], moves=0.0)
        players, governors = seat(w, {n: replace(how, hire=hire) if n == farm else how for n in w.seats}), [Governor(w, n) for n in w.place]
        for _ in range(LENGTH):
            day(w, players, governors=governors)
        out[hire] = (sum(d["ate"][farm] for d in w.days if d["day"] >= since) + w.net(farm) - start) / LENGTH
    return {"seed": seed, "costs": costs, "farm": farm, "keeps people on": out["firm"], "hires by the day": out["daily"], "weighs it": out["weighs"]}


def alone(pool, seeds, costs):
    """In grain a day, eaten or put by: what one farm has from each way, while all others weigh it."""
    rows = list(pool.map(one, [(s, c, f) for s in seeds for c in costs for n in TWO for f in n.farms], chunksize=4))
    for c in costs:
        for way in ("keeps people on", "weighs it"):
            x = [r[way] - r["hires by the day"] for r in rows if r["costs"] == c]
            print(f"{c}: a farm that {way} has {mean(x):+.2f} grain a day more (error {stdev(x) / len(x) ** 0.5:.2f}) than one that hires by the day, which has {mean(r['hires by the day'] for r in rows if r['costs'] == c):.2f}; better in {sum(v > 0 for v in x)} of {len(x)}")
    return rows


def pairs_of(runs):
    """Runs of models (world.json), two by two: {(models, what thinking burns, other costs): {seed: (at today's costs, at the others)}}, and what was left out and why."""
    out, left = {}, []
    for r in runs:
        what = f"{'+'.join(r['models'])}, thinking x{r['dear']:g}, seed {r['seed']}, {r['costs']}"
        if r["world"] != "pair" or not r["complete"]:
            left.append(f"{what}: " + ("; ".join(r["trouble"]) or "it did not play to the end"))
            continue
        two = out.setdefault(("+".join(r["models"]), r["dear"]), {}).setdefault(r["seed"], {})
        if r["costs"] in two:
            raise ValueError(f"twice the same run: {what}")
        two[r["costs"]] = r["score"]
    pairs = {}
    for (models, dear), seeds in out.items():
        for seed, some in seeds.items():
            for costs in some:  # at today's costs led changes nothing, so one such run stands beside each of the others
                if "today" in some and costs != "today":
                    pairs.setdefault((models, dear, costs), {})[seed] = some["today"], some[costs]
            if len(some) < 2 or "today" not in some:
                left.append(f"{models}, thinking x{dear:g}, seed {seed}: {', '.join(some)} and nothing to hold it against")
    return pairs, left


FOUR = 4  # pairs: with fewer nothing is read, only shown


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--histories", type=int, default=16)
    parser.add_argument("--led", action="store_true", help="how much our own number for directing people decides; with --alone, for what pays")
    parser.add_argument("--alone", action="store_true", help="does one farm gain by keeping people on, or by hiring by the day?")
    parser.add_argument("--read", type=Path, nargs="+", help="what runs of models left behind")
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    if a.read:
        found, left = pairs_of([json.loads(p.read_text()) for p in a.read])
        for (models, dear, costs), two in found.items():
            three = [(x, y, play((seed, "people", "today"))) for seed, (x, y) in sorted(two.items())]
            print(f"{models}, thinking x{dear:g}, today against {costs}, seeds {sorted(two)}:", (takeover(three), firms(three), claims(three)) if len(three) >= FOUR else f"not read, {len(three)} of {FOUR} pairs")
            for (seed, _), (x, y, p) in zip(sorted(two.items()), three, strict=True):
                print(f"  seed {seed}, people, agents, agents with other costs:", {k: tuple(round(r[k] or 0, 2) for r in (p, x, y)) for k in SHOWN})
        print(*[f"left out: {x}" for x in left], sep="\n")
        return
    seeds = range(1, a.histories + 1)
    if a.led or a.alone:
        with ProcessPoolExecutor(4) as pool:
            rows = alone(pool, seeds, [*COSTS, *COSTS_LED] if a.led else COSTS) if a.alone else led(pool, seeds)
        if a.save:
            a.save.write_text(json.dumps(rows, indent=1))
        return
    arms = dict.fromkeys([("people", "today"), *((s, c) for pair in CONTROLS for s, c in zip(pair, COSTS, strict=True)), *((s, "more hours") for s in ("weighs", "kept", "weighs tower"))])
    jobs = [(seed, *arm) for seed in seeds for arm in arms]
    with ProcessPoolExecutor(4) as pool:
        rows = {j: r for j, r in zip(jobs, pool.map(play, jobs, chunksize=4), strict=True)}
    for arm in arms:
        x = [rows[(s, *arm)] for s in seeds]
        print(f"{arm[0]:14}{arm[1]:11}", {k: (round(mean(r[k] or 0 for r in x), 2), round(stdev(r[k] or 0 for r in x), 2)) for k in SHOWN})
    print()
    for (x, y), wanted in CONTROLS.items():
        pairs = [(rows[s, x, "today"], rows[s, y, "words free"], rows[s, "people", "today"]) for s in seeds]
        four = [pairs[i : i + 4] for i in range(0, len(pairs) - 3, 4)]
        print(f"{x} -> {y}: must be {wanted}; read over all: {firms(pairs), claims(pairs)}; by fours: {[(firms(p), claims(p)) for p in four]}")
    for x in ("weighs", "kept", "weighs tower"):
        pairs = [(rows[s, x, "today"], rows[s, x, "more hours"], rows[s, "people", "today"]) for s in seeds]
        print(f"{x}, today's costs and {SPARE:g} hours more: {firms(pairs), claims(pairs)}")
    if a.save:
        a.save.write_text(json.dumps(list(rows.values()), indent=1))


if __name__ == "__main__":
    main()
