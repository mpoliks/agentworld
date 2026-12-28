"""Would a loan pay, for both sides, if everybody knows only what stands on their own page? Costs nothing (docs/plans/valley.md).

Our first check of this let the scripts look at everybody's jobs and strength, so it proved little. Here a farm sees its own jobs and
stores, Moss sees the pit, and whoever is offered a day's work knows only what it would take from them. Wages and prices are posted,
and whoever likes them takes them. All of it is paid in grain. Both farms want an engine, and make it larger as long as they can.

Three worlds: the savers have the grain, and nobody lends; the same, and each farm borrows from two of them on the first morning;
and the farms have the grain themselves, so that nobody needs to lend.

    python -m scripts.swarm.valley.gap --seeds 8 --pits narrow      # as it was: a pit has so few jobs that grain cannot buy speed
    python -m scripts.swarm.valley.gap --seeds 8      # writes outputs/valley/gap_wide.json
"""

import argparse
import json
import math
import random
import re
from concurrent.futures import ProcessPoolExecutor
from statistics import mean, stdev

from scripts.swarm.valley import first, live, reading
from scripts.swarm.valley.game import Refused
from scripts.swarm.valley.ground import BLENDS, MAKES

WAGE, PRICE, KEEP = 3.2, 0.9, 4.0  # grain for a day's work, grain for a unit of stuff, and what a farm keeps for its own table
LOAN, BACK, FROM, TIMES = 40, 5.0, 10, 12  # grain from each of two; what each gets a day, from how many days later, and how often: 60 for 40
WORLDS = {"apart, nobody lends": ("apart", False), "apart, with loans": ("apart", True), "together": ("together", False)}
SIZES = (40, 80)


class Folk:
    """Everybody goes by a rule of thumb. What each may look at stands beside it."""

    def __init__(self, seed, stores, lend, pits="wide"):
        self.g = g = first.morning(seed, f"cheap plenty vast bare waits hungry {stores} {pits}").g
        self.farms = [x.run for x in g.grounds.values() if x.brings == "grain"]
        self.pit, self.dug = next((x.run, x.name) for x in g.grounds.values() if x.brings == "stuff")
        self.shop, self.rich = g.shop(self.pit), [n for n, s in g.seats.items() if s.kind in ("saver", "bank", "trader")]
        said = re.search(r"blend ([\d.]+) (\w+) ([\d.]+) (\w+) at (\d+)", g.known()["engine"])  # what everybody has read
        self.parts, self.heat = {said[2]: float(said[1]), said[4]: float(said[3])}, said[5]
        self.name, self.r, self.when = "enginestuff", random.Random(seed), {f: {} for f in self.farms}
        if lend:
            a = g.day + FROM
            for f, two in zip(self.farms, (self.rich[:2], self.rich[2:]), strict=True):
                for n in two:
                    self.pact(f, [(n, f"{LOAN} grain", f), (f, f"{BACK} grain", n, f"every day from {a} to {a + TIMES - 1}")], n)

    def pact(self, by, rows, with_):
        o = self.g.offer(by, [dict(zip(("who", "gives", "to", "when", "if"), r, strict=False)) for r in rows], to=[with_])
        try:
            return self.g.sign(with_, o.n)
        except Refused:
            self.g.withdraw(by, o.n)
            return None

    def hire(self, whose, work, ground):
        """The first who finds that the wage is worth it, by what the day takes from them and what grows wild on most days."""
        g = self.g
        for n in self.free:
            if g.effort(n, ground) + 1.5 <= WAGE:
                self.free.remove(n)
                return self.pact(whose, [(n, f"a day's work on {work}", whose, "today"), (whose, f"{WAGE} grain", n, "today", "kept(1)")], n)
        return None

    def engine(self, f):
        return max((t for t in self.g.things.values() if t.shape == "engine" and t.run == f), key=lambda t: t.size, default=None)

    def farm(self, f):
        """Sees: its field, its stores, its strength."""
        g, field = self.g, next(x.name for x in self.g.grounds.values() if x.run == f)
        jobs, e = sorted(g.jobs(field), key=lambda j: -j.units), self.engine(f)
        if e and jobs and g.good(e) * 5 * jobs[0].units > 0.6:
            g.plan(f, jobs.pop(0).name, engine=e.n)
        spare = g.stock(f, "grain") - KEEP
        size, has = e.size if e else 0.0, g.stock(f, self.name)
        todo, ready, raw = [], min(has, 160 - size), min(g.stock(f, s) / x for s, x in self.parts.items())
        while ready >= 6 and (e or not todo):  # as many hands at once as there is stuff for
            q = min(MAKES, ready) - 0.02
            todo.append(f"add {q:.2f} {self.name} to thing {e.n}" if e else f"make engine of {q:.2f} {self.name}")
            ready -= MAKES
        while raw >= 6:
            q = min(BLENDS, raw) - 0.02
            todo.append("blend " + " ".join(f"{q * x - 0.002:.3f} {s}" for s, x in self.parts.items()) + f" at {self.heat} as {self.name}")
            raw -= BLENDS
        for work in todo:
            if spare >= WAGE and self.hire(f, work, self.shop):
                spare -= WAGE
        if size + has < 160:  # what it still wants of each stuff, and has the grain for
            for s, x in self.parts.items():
                want = min((160 - size - has) * x * 1.03 - g.stock(f, s), max(0.0, spare) / PRICE * x)
                if want > 0.5:
                    self.wants.append((f, s, want))
        mine = g.effort(f, field)
        if jobs and jobs[0].units - mine > 1.5:
            g.plan(f, jobs.pop(0).name)
        self.rest[f] = field, jobs

    def reap(self, f):
        """Whoever is still free after those who dig and build were found is hired for the field."""
        field, jobs = self.rest[f]
        for j in jobs:
            if j.units < WAGE + 0.5 or not self.hire(f, j.name, field):
                break

    def digger(self):
        """Sees: the pit, its stores, its strength, and who wants how much at the posted price."""
        g, p = self.g, self.pit
        jobs, sold = sorted((j for j in g.jobs(self.dug) if not j.hard), key=lambda j: -j.units), {}
        self.r.shuffle(self.wants)
        ask = {s: sum(q for _, t, q in self.wants if t == s) for s in self.parts}
        left = {s: ask[s] - g.stock(p, s) for s in ask}
        for k, j in enumerate([j for j in jobs if j.what in left]):
            if left[j.what] > 1:
                if k == 0 and j.units * PRICE - g.effort(p, self.dug) > 1.5:
                    g.plan(p, j.name)
                elif j.units * PRICE < WAGE + 0.3 or not self.hire(p, j.name, self.dug):
                    continue
                left[j.what] -= j.units
                sold[j.what] = sold.get(j.what, 0) + j.units
        for f, s, q in self.wants:
            q = min(q, g.stock(p, s) + sold.get(s, 0)) - 0.05
            if q > 0.4:
                sold[s] = sold.get(s, 0) - q
                self.pact(f, [(p, f"{q:.2f} {s}", f, "today"), (f, f"{q * PRICE:.2f} grain", p, "today", "kept(1)")], p)

    def day(self):
        g = self.g
        self.wants, self.rest, self.free = [], {}, [n for n in g.seats if n not in (*self.farms, self.pit)]
        self.r.shuffle(self.free)
        for f in (order := self.r.sample(self.farms, len(self.farms))):
            self.farm(f)
        self.digger()
        for f in order:
            self.reap(f)
        for n in g.seats:  # a twelfth of the store a day, and at least what is needed. Whoever builds eats little
            building = n in self.farms and (not self.engine(n) or self.engine(n).size < SIZES[-1])
            g.set(n, table=max(g.needs(n), 0 if building else g.stock(n, "grain") / 12))
        g.night()
        for f in self.farms:
            for size in SIZES:
                if (e := self.engine(f)) and e.size >= size:
                    self.when[f].setdefault(size, g.day - first.BEFORE - 1)


def one(todo):
    seed, name, days, pits = todo
    w = Folk(seed, *WORLDS[name], pits)
    for _ in range(days):
        w.day()
    g = w.g
    g.audit()
    a, b = first.BEFORE + 1, first.BEFORE + days

    def some(who):
        return math.exp(mean(map(math.log, reading.life(g, a, b, who).values())))

    work = [n for n, s in g.seats.items() if s.kind == "work"]
    return {
        **{f"days to {size} units": mean(w.when[f].get(size, days + 1) for f in w.farms) for size in SIZES},
        "grain a day": reading.there(g, a, b)["grain"] / days, "farms live": some(w.farms), "savers live": some(w.rich), "workers live": some(work), "all live": some(list(g.seats)),
        "not paid back": sum(e["kind"] == "broken" for e in g.log),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seeds", type=int, default=8)
    p.add_argument("--days", type=int, default=40)
    p.add_argument("--pits", choices=first.WAYS["pits"], default="wide")
    a = p.parse_args()
    seeds = range(1, a.seeds + 1)
    todo = [(s, w, a.days, a.pits) for w in WORLDS for s in seeds]
    with ProcessPoolExecutor(4) as pool:
        rows = dict(zip(((w, s) for s, w, *_ in todo), pool.map(one, todo), strict=True))
    out = {w: {k: round(mean(rows[w, s][k] for s in seeds), 3) for k in rows[w, 1]} for w in WORLDS}
    base = "apart, nobody lends"
    gain = {}
    for k in rows[base, 1]:
        d = [rows["apart, with loans", s][k] - rows[base, s][k] for s in seeds]
        gain[k] = [round(mean(d), 3), round(stdev(d) / len(d) ** 0.5, 3)]
    print(f"{'':22}", *(w.rjust(22) for w in WORLDS), "what loans add (and its error)".rjust(32))
    for k in gain:
        print(f"{k:22}", *(f"{out[w][k]:22.2f}" for w in WORLDS), f"{gain[k][0]:+22.2f} ({gain[k][1]:.2f})")
    (live.PUBLISHED / f"gap_{a.pits}.json").write_text(json.dumps({"days": a.days, "valleys": len(seeds), "worlds": out, "what loans add, and its error": gain}, indent=1) + "\n")


if __name__ == "__main__":
    main()
