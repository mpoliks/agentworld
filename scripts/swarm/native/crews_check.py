"""Does a world move, hold and pay when bodies work by the hour and machines can walk? Scripted beings, no models, no cost.

python -m scripts.swarm.native.crews_check            # the sixteen maps of the plan; writes outputs/native/crews_check.json
python -m scripts.swarm.native.crews_check --try 4    # maps for practice; writes nothing

Every being is on its own: it knows the ground within 8 tiles of where it began, tells nobody and shares nothing. Nothing here asks how many do something together.
  hand   gathers energy at the best spring it knows, every day, all day
  still  the same being. When it has a few days' energy it digs matter, and builds machines that dig where they stand; it goes round and collects
  crew   the same being, but its machines can also walk, and bring what they dig
The rules were fixed before this was run on its maps: docs/plans/crews.md
"""

import itertools
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median

from scripts.swarm.native.crews import CrewsGround
from scripts.swarm.native.sandbox import BODY, FULL, E, dist

DAYS, MARK, MAPS = 100, 30, range(5101, 5117)
THINK, SAFE, KNOWS, GOOD, SOME = 75, 600, 8, 0.6, 6  # energy for a day's thinking, as the models used; energy to feel safe; tiles; how good a machine is; owners on a map where not all are
MASS, MOST, WELL, ENOUGH = 800, 8, 9600, 3000  # matter of each machine; how many of them one being looks after; matter of a machine for a well; matter in hand that is enough


def worth(left):
    return min(left, FULL * (0.25 + 0.75 * min(1, left / 3000)))


class Player:
    """One scripted being, asked every morning."""

    def __init__(self, w, name, way):
        self.w, self.p, self.way = w, w.people[name], way
        self.knows = sorted(a for a in w.sites if dist(a, self.p.at) <= KNOWS)
        self.solid = [m for m in w.raws if m != "salt"]
        self.home, self.goes, self.pump, self.porters = None, {}, None, []

    # ------------------------------------------------------------------ small things
    def do(self, **x):
        return self.w.act(self.p.name, {"to": "", "what": "", "units": 0, "text": "", **x})

    def best(self, *kinds):
        """The place it knows that gives most, less the way there; one where its own machines dig already counts for less."""
        w, taken = self.w, list(self.goes.values())
        return max((a for a in self.knows if w.sites[a]["what"] in kinds and w.sites[a]["left"] > 100), key=lambda a: (worth(w.sites[a]["left"]) / (1 + taken.count(a)) - 25 * dist(a, self.home or self.p.at), a), default=None)

    def deep(self):
        """The nearest place it knows from which the store below can be reached, if there is salt as well."""
        w = self.w
        if not any(w.sites[a]["what"] == "salt" for a in self.knows):
            return None
        return min((a for a in self.knows if w.sites[a].get("deep") and w.depth(a) < WELL / BODY), key=lambda a: (dist(a, self.home), a), default=None)

    def stock(self):
        return {t: self.p.has[t] for t in self.solid if self.p.has[t]}

    def go(self, at):
        while dist(self.p.at, at) and self.do(do="move", to=f"{at[0]} {at[1]}").startswith("You are at"):
            pass
        return tuple(self.p.at) == tuple(at)

    def work(self, *kinds):
        """Its own body, from now until the next morning."""
        at = self.best(*kinds)
        if at:
            self.do(do="orders", to="self", text=f"go to {at[0]} {at[1]}; work")
        return at

    def parts(self, most):
        bits, left = [], most
        for t, k in sorted(self.stock().items(), key=lambda r: -r[1]):
            n = min(k, left)
            left -= n
            if n:
                bits.append(f"{n / 100} {t}")
        return ", ".join(bits)

    # ------------------------------------------------------------------ its day
    def day(self):
        w, p = self.w, self.p
        if p.has[E] > THINK:
            w.spend(p, THINK, "thinking")
        self.home = self.home or self.best(E) or tuple(p.at)
        if self.way == "hand":
            self.work(E)
            return
        mine = [z for z in w.mine(p) if z.n in self.goes]
        if self.way == "still":
            self.round(mine)
        else:
            self.direct(mine)
            self.well()
        if p.has[E] >= 300 and sum(self.stock().values()) >= MASS:
            worn = next((z for z in mine if z.mass() < 0.75 * MASS and dist(z.at, p.at) <= 2), None)
            if worn:
                self.do(do="build", to=worn.name, what=self.parts(MASS - worn.mass()))
            elif len(mine) < MOST:
                self.another(mine)
        digs = sum(w.sites[a]["what"] != E for a in self.goes.values())
        if not (p.has[E] >= SAFE and digs < 2 and self.work(*self.solid)):  # its own hands dig matter until two machines do
            self.work(E)

    def another(self, mine):
        """One more machine: the first two dig matter, the next dig energy."""
        w = self.w
        digs = sum(w.sites[a]["what"] != E for a in self.goes.values())
        at = self.best(*(self.solid if digs < 2 else [E]))
        if not at or self.way == "still" and not self.go(at):
            return
        if self.do(do="build", to="new", what=self.parts(MASS), text="dig go" if self.way == "crew" else "dig").startswith("You put in"):
            z = w.programs[len(w.programs)]
            self.goes[z.n] = at
            self.do(do="give", to=z.name, what=E, units=1)
            if self.way == "crew":
                self.send(z, at)

    # ------------------------------------------------------------------ machines that walk
    def send(self, z, at):
        what, me = self.w.sites[at]["what"], self.p.name
        self.do(do="orders", to=z.name, text=f"go to {at[0]} {at[1]}; work until {3 if what == E else 4} {what}; go to {me}; give all {what} to {me}; if energy < 1: take 1 energy from {me}")

    def direct(self, mine):
        """A machine whose place is empty goes to another; those that dig matter rest while there is enough."""
        w, enough = self.w, sum(self.stock().values()) > ENOUGH
        for z in mine:
            at = self.goes[z.n]
            what = w.sites[at]["what"]
            if what != E and enough != (z.orders == [("stop",)]):
                self.do(do="orders", to=z.name, text="stop") if enough else self.send(z, at)
            if w.sites[at]["left"] < 100:
                to = self.best(*([E] if what == E else self.solid))
                if to and to != at:
                    self.goes[z.n] = to
                    self.send(z, to)

    def well(self):
        """When four machines run, it builds one over the deep, lets it grow, and sends two that walk to bring it salt and fetch what it lifts."""
        w, p, z = self.w, self.p, self.pump
        if z is None:
            ready = len(self.goes) >= 4 and sum(self.stock().values()) >= MASS and p.has[E] >= 300 and self.deep()
            if ready and self.go(ready) and self.do(do="build", to="new", what=self.parts(WELL), text="deep").startswith("You put in"):
                self.pump = w.programs[len(w.programs)]
            return
        if z.gone:
            return
        if p.has[E] < 300 and z.has[E] > 200 and self.go(tuple(z.at)):
            self.do(do="take", to=z.name, what=E, units=(z.has[E] - 50) / 100)
        if z.mass() < WELL and sum(self.stock().values()) >= MASS and p.has[E] >= 300 and self.go(tuple(z.at)):
            self.do(do="build", to=z.name, what=self.parts(WELL - z.mass()))
        if len(self.porters) < 2 and z.mass() > BODY:
            one = next((m for m in w.mine(p) if m.n in self.goes and w.sites[self.goes[m.n]]["what"] == E), None)
            if one:
                salt = min((a for a in self.knows if w.sites[a]["what"] == "salt"), key=lambda a: (dist(a, z.at), a))
                self.porters.append(one)
                del self.goes[one.n]
                self.do(do="orders", to=one.name, text=f"go to {salt[0]} {salt[1]}; work until 2 salt; go to {z.name}; give all salt to {z.name}; take all energy from {z.name}; go to {p.name}; give all energy to {p.name}; if energy < 1: take 1 energy from {p.name}")

    # ------------------------------------------------------------------ machines that stay where they are
    def round(self, mine):
        """Once a day to those machines that have something, as far as half the day allows it."""
        p = self.p
        for z in sorted(mine, key=lambda z: dist(z.at, p.at)):
            full = [t for t, k in z.has.items() if k > (300 if t == E else 200)]
            if p.until < 12 and (full or z.has[E] < 20 and p.has[E] > 300) and self.go(tuple(z.at)):
                for t in full:
                    self.do(do="take", to=z.name, what=t, units=(z.has[t] - (100 if t == E else 0)) / 100)
                if z.has[E] < 50:
                    self.do(do="give", to=z.name, what=E, units=0.5)


def play(job):
    seed, way, everybody, *days = job
    w = CrewsGround(seed)
    w.engineer = lambda text, shares: ({k: GOOD for k in w.jobs if k in text.split()}, "")
    start = {p.name: p.has[E] for p in w.living()}
    may = sorted(n for n in start if any(w.sites[a]["what"] not in (E, "salt") for a in Player(w, n, way).knows) and Player(w, n, way).best(E))
    some = may if everybody else [may[i * len(may) // SOME] for i in range(SOME)]
    all_of = {n: Player(w, n, way if n in some else "hand") for n in start}
    wealth, awake, machines, steps, slowest, left = {}, [], [], [], 0, []
    while w.day <= (days[0] if days else DAYS):
        t = time.time()
        for p in w.awake():
            all_of[p.name].day()
        n = len(w.log)
        w.end_day()
        slowest = max(slowest, time.time() - t)
        steps.append(sum(e.get("times", 1) for e in w.log[n:] if e.get("by_orders")) + sum(sum(b[1:] != a[1:] for a, b in itertools.pairwise(v)) for e in w.log[n:] if e["kind"] == "ways" for v in e["ways"].values()))
        awake.append(len(w.awake()) / len(start))
        machines.append(sum(not z.gone for z in w.programs.values()))
        left.append(sum(s["left"] for s in w.stores) / sum(s["most"] for s in w.stores))
        if w.day - 1 in (MARK, DAYS):
            wealth[w.day - 1] = {n: (w.people[n].has[E] + sum(z.has[E] for z in w.programs.values() if z.by == n and z.n > 6 and not z.gone) - e) / 100 for n, e in start.items()}
    w.audit()
    return {"wealth": wealth, "awake": awake, "some": some, "machines": machines, "steps": steps, "slowest": round(slowest, 2), "left": left}


WAYS = {"hand": ("hand", True), "still": ("still", False), "crew": ("crew", False), "crews everywhere": ("crew", True)}  # the same owners in "still" and "crew"; all others live by hand
BEFORE = 267  # acts of all beings together in a day on map 1600


def check(maps=MAPS):
    n = len(maps)
    jobs = [(s, *k) for k in reversed(WAYS.values()) for s in maps]  # the longest first
    with ProcessPoolExecutor(4) as pool:
        flat = dict(zip(jobs, pool.map(play, jobs), strict=True))
    r = {k: [flat[s, way, everybody] for s in maps] for k, (way, everybody) in WAYS.items()}
    own = lambda k, d: [mean(x["wealth"][d][q] for q in o["some"]) for x, o in zip(r[k], r["crew"], strict=True)]
    middle = lambda k, d: [median(x["wealth"][d].values()) for x in r[k]]
    better = lambda a, b: sum(x > y for x, y in zip(a, b, strict=True))
    steps = [mean(x["steps"][20:]) for x in r["crews everywhere"]]
    awake = {k: [x["awake"][-1] for x in v] for k, v in r.items()}
    need = round(0.75 * n)
    return {
        "maps": n,
        "laid by in 30 and in 100 days by the same six owners": {k: [round(mean(own(k, d)), 1) for d in (MARK, DAYS)] for k in ("hand", "still", "crew")},
        "maps on which the crew is ahead of hands, on day 30 and 100": [better(own("crew", d), own("hand", d)) for d in (MARK, DAYS)],
        "maps on which the crew is ahead of machines that stay, on day 30 and 100": [better(own("crew", d), own("still", d)) for d in (MARK, DAYS)],
        "laid by in the middle of all, by hand and with crews everywhere": {d: [round(mean(middle(k, d)), 1) for k in ("hand", "crews everywhere")] for d in (MARK, DAYS)},
        "awake on day 100, mean and least": {k: [round(mean(v), 3), round(min(v), 2)] for k, v in awake.items()},
        "machines with crews everywhere, on day 10, 30, 60, 100": [round(mean(x["machines"][d - 1] for x in r["crews everywhere"])) for d in (10, 30, 60, 100)],
        "things that bodies did in a day with crews everywhere, from day 21 on, mean and least": [round(mean(steps)), round(min(steps))],
        "how full the stores are on day 100 with crews everywhere, mean and least": [round(f(x["left"][-1] for x in r["crews everywhere"]), 2) for f in (mean, min)],
        "the slowest day, in seconds": max(x["slowest"] for v in r.values() for x in v),
        "rules": {
            "1 by hand it is still a living": mean(awake["hand"]) >= 0.9 and min(awake["hand"]) >= 0.75,
            "2 machines with orders pay": all(better(own("crew", d), own("hand", d)) >= need for d in (MARK, DAYS)),
            "3 walking pays": better(own("crew", DAYS), own("still", DAYS)) >= need,
            "4 it moves": min(steps) >= 20 * BEFORE,
            "5 it holds": mean(awake["crews everywhere"]) >= 0.8 and min(x["left"][-1] for x in r["crews everywhere"]) >= 0.3 and mean(middle("crews everywhere", DAYS)) >= 0.8 * mean(middle("hand", DAYS)),
            "6 it can be played": max(x["slowest"] for v in r.values() for x in v) <= 3,
        },
    }


if __name__ == "__main__":
    t = time.time()
    if "--try" in sys.argv:
        print(json.dumps(check(range(801, 801 + int(sys.argv[sys.argv.index("--try") + 1]))), indent=1), round(time.time() - t), "s")
        raise SystemExit
    found = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/crews_check.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1), round(time.time() - t), "s")
