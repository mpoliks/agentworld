"""Does the longer way from the ground to energy reward working together? Scripted beings only, no models, no cost.

python -m scripts.swarm.native.industry_check    # writes outputs/native/industry_check.json

Fifty beings live alone or in crews of 10, 25 or 50. Who is alone digs salt, then gathers energy, and when it has plenty, fetches matter to its own yard. In a
crew some gather energy, some dig salt, some dig the matter that is lacking, and stay where they work; one in five carries, and one to three build at the yard. When
the matter for the next body is there, it is built: a fire, a mill, a machine that thinks, a sun catcher, and more of these. "hands" are the same without machines.
All know the whole map, and all in a team are honest. So this shows what can be done here, not what anybody will do. The plan: docs/plans/industry.md
"""

import json
import math
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.swarm.native import industry as I
from scripts.swarm.native.regions_check import ALONE, THINK, alone, dig, flip, go
from scripts.swarm.native.sandbox import FULL, E, dist

DAYS, PEOPLE = 60, 50
TEAMS, MAPS = (1, 10, 25, 50), range(201, 217)
BODIES = {  # shares of matter in each body, and how much of it
    "fire": ({"clay": 0.5, "stone": 0.5}, 2400),
    "wind": ({"fibre": 0.5, "stone": 0.3, "clay": 0.2}, 7300),
    "sun": ({"glass": 0.4, "copper": 0.3, "stone": 0.3}, 7300),
    "mind": ({"copper": 0.3, "glass": 0.4, "iron": 0.3}, 2500),
}
ORDER = ("wind", "wind", "fire", "wind", "mind", "wind", "sun", "wind", "mind", "sun", "wind", "sun", "mind", "sun", "sun", "sun")
RAW = {"iron": "ore", "glass": "sand"}
LATE = 15  # the last days, when what was built has had time to pay
LOAD, KEEP = 1500, 600  # matter for a trip; energy that a member likes to have in hand


class Team:
    def __init__(self, w, names, machines, goal):
        self.mode, self.fresh = "salt", False
        self.w, self.names, self.machines, self.goal, self.task, self.next, self.made = w, names, machines, goal, {}, 0, {}
        mid = [round(mean(w.people[n].at[i] for n in names)) for i in (0, 1)]
        tiles = [(x, y) for x in range(1, w.size - 1) for y in range(1, w.size - 1) if (x, y) not in w.sites and dist((x, y), mid) <= 9]
        near = lambda t, k: min((dist(t, a) for a, s in w.sites.items() if s["what"] == k), default=30)
        self.yard = max(tiles, key=lambda t: (12 * w.wind(t) - 0.3 * sum(near(t, k) for k in I.RAWS) - 0.6 * near(t, E) - 0.3 * dist(t, mid), t))
        self.store = None

    def act(self, p, do, **x):
        return self.w.act(p.name, {"do": do, **x})

    def has(self, what):
        return self.store.has[what] if self.store else 0

    def ails(self):
        """Is there a body to mend, and the matter for it?"""
        return any(z.body[t] < math.ceil(BODIES[ORDER[i]][1] * (s - 0.05)) and self.store.has[t] >= 400 for i, z in self.made.items() if i < self.next for t, s in BODIES[ORDER[i]][0].items())

    def mend(self, p):
        """Put back what has rusted and worn away."""
        for i, z in self.made.items():
            shares, size = BODIES[ORDER[i]]
            for t, s in shares.items() if i < self.next else ():
                n = min(math.ceil(size * s) - z.body[t], self.store.has[t])
                if n > max(60, 0.04 * size) and p.works > 0 and dist(p.at, z.at) <= 2:
                    self.act(p, "take", to=self.store.name, what=t, units=n / 100)
                    self.act(p, "build", to=z.name, what=t, units=n / 100)
                    if p.has[t]:
                        self.act(p, "give", to=self.store.name, what=t, units=p.has[t] / 100)

    def lacks(self):
        """What is missing for the next two bodies, as raw matter, less what is there and on its way; the nearer one counts double."""
        if not self.machines:
            return Counter()
        have = Counter({t: self.has(t) for t in self.w.matter})
        have.update({t: self.w.people[n].has[t] for n in self.names for t in self.w.matter if not self.w.people[n].gone})
        out = Counter()
        for i, kind in enumerate(ORDER[self.next : self.next + 2 + len(self.names) // 12]):
            shares, size = BODIES[kind]
            for t, s in shares.items():
                need = math.ceil(size * s) + 20
                there = min(need, have[t])
                have[t] -= there
                if need > there and t in RAW:
                    raw = math.ceil((need - there) / I.YIELD) + 30
                    out["coal"] += round(raw / 3 / (1 + i / 2))
                    there, need, t = min(raw, have[RAW[t]]), raw, RAW[t]
                    have[t] -= there
                out[t] += round((need - there) / (1 + i / 2))
        out["coal"] = max(0, out["coal"] - self.has("coal"))
        for i in range(self.next):  # for repairs
            for t, s in BODIES[ORDER[i]][0].items():
                if have[t] < 400:
                    out[RAW.get(t, t)] += round(400 * s)
        return +out

    def wanted(self, p, lacks):
        """What a unit of each thing is worth to the team now: first to live, then matter. Some dig salt and some gather energy from the first day."""
        w, mine = self.w, [self.w.people[n] for n in self.names if not self.w.people[n].gone]
        matter = {t: 1.0 for t, k in lacks.items() if k > 0}
        if len(self.names) == 1:  # the best way found for those who live alone: salt first, then energy; and matter when it has plenty
            mode = self.mode
            if p.has["salt"] < w.salt or mode == "salt" and p.has["salt"] < 1500:
                mode = "salt"
            elif matter and (p.has[E] > 2200 or mode == "matter" and p.has[E] > 900):
                mode = "matter"
            else:
                mode = E
            self.mode = E if p.has[E] < 300 else mode
            return matter if self.mode == "matter" else {self.mode: 1}
        n, others = len(mine), Counter(self.task[q.name] for q in mine if q is not p and q.name in self.task and q.awake)
        rich = (sum(q.has[E] for q in mine) + self.has(E)) / n / 100
        share = 0.8 if rich < 7 else 0.5 if rich < 30 else 0.3 if rich < 60 else 0.2
        if p.has[E] < 300 and self.has(E) < 300:
            return {E: 1}
        want = matter if rich > 7 else {}
        want[E] = 4 if others[E] < share * n else 0.3
        salt = sum(q.has["salt"] for q in mine) + self.has("salt")
        want["salt"] = 4 if salt < 900 * n and others["salt"] < max(1, round(0.15 * n)) else 0.01
        return want

    def choose(self, p, lacks):
        """The place with the most of what is wanted for a trip of about four days."""
        w, want = self.w, self.wanted(p, lacks)
        busy = Counter(at for n, at in self.goal.items() if n != p.name and w.people[n].awake)  # of all beings, not only of the team
        salted = p.has["salt"] >= 300 or self.has("salt") > 300

        def value(at):
            s = w.sites[at]
            if s["what"] not in want:
                return 0
            home = math.ceil(dist(at, self.yard) / w.stride)
            way = math.ceil(dist(p.at, at) / w.stride) + (home / 2 if len(self.names) > 1 else home if s["what"] not in (E, "salt") else 0)
            hands = min(1, w.hands(p, s["what"]) + 0.15)
            digs, flow = max(1, 24 - way), s["flow"] / 3 / (1 + busy[at])
            rate = min(s["left"] / (1 + busy[at]) / digs + flow, FULL * (0.25 + 0.75 * min(1, s["left"] / 3000)) * hands)
            n = rate * digs * (1 if s["what"] != E or salted else 1 / 3)
            if lacks[s["what"]]:
                n = min(n, lacks[s["what"]] * 1.5)
            return want[s["what"]] * n / (digs + way)

        at = max(w.sites, key=lambda a: (value(a), a))
        self.goal[p.name], self.task[p.name] = at, w.sites[at]["what"]
        if lacks[w.sites[at]["what"]]:
            lacks[w.sites[at]["what"]] = max(0, lacks[w.sites[at]["what"]] - LOAD)

    def visit(self, p):
        """At the yard: leave the load, take energy and salt."""
        if not self.store:
            if p.has[E] < 700 or not go(self.w, p, self.yard):
                return
            if not self.act(p, "place", what="store", text="store").startswith("Program"):
                return
            self.store = self.w.programs[len(self.w.programs)]
            self.act(p, "give", to=self.store.name, what=E, units=1)
        for t in list(p.has):
            n = p.has[t] - (0 if t == "salt" and self.task.get(p.name) != E else 1200 if t == "salt" else KEEP * 2 if t == E else 0)
            if n > 0 and (t in self.w.matter or t == E):
                self.act(p, "give", to=self.store.name, what=t, units=n / 100)
        for t, most in ((E, KEEP * 2), ("salt", 1200 if self.task.get(p.name) == E else 0)):
            n = min(most - p.has[t], self.store.has[t] - 100)
            if n > 20:
                self.act(p, "take", to=self.store.name, what=t, units=n / 100)
        self.feed(p)

    def feed(self, p):
        """A machine without energy does not run, and so cannot fetch any."""
        for z in self.made.values():
            if z.has[E] < 100 and self.store.has[E] > 200 and dist(p.at, z.at) <= 2:
                self.act(p, "take", to=self.store.name, what=E, units=2)
                self.act(p, "give", to=z.name, what=E, units=2)
        if self.store.has[E] < 100 and p.has[E] > 500 and dist(p.at, self.yard) <= 2:
            self.act(p, "give", to=self.store.name, what=E, units=2)

    def build(self, p):
        """Fit what is there into the next body, if all of it is there or it has been begun."""
        kind = ORDER[self.next]
        shares, size = BODIES[kind]
        z = self.made.get(self.next)
        rest = {t: math.ceil(size * s) - (z.body[t] if z else 0) for t, s in shares.items()}
        if any(self.store.has[t] < n for t, n in rest.items() if n > 0):
            return False
        if not z:
            far, near = ((0, 2, -2), 1) if kind == "wind" else ((0, 1, -1), 0)  # mills side by side take each other's wind
            spots = [t for t in ((self.yard[0] + x, self.yard[1] + y) for x in far for y in far) if min(t) >= 0 and max(t) < self.w.size]
            crowd = lambda t: sum(q.power(kind if kind in I.CATCH else "wire") for q in self.w.programs.values() if not q.gone and dist(q.at, t) <= near)
            at = max(spots, key=lambda t: ((self.w.wind(t) if kind == "wind" else 1) / (1 + crowd(t)), -dist(t, self.yard), t))
            if p.has[E] < 300 or not go(self.w, p, at):
                return True
            if not self.act(p, "place", what=kind, text=kind).startswith("Program"):
                return True
            z = self.made[self.next] = self.w.programs[len(self.w.programs)]
            self.act(p, "give", to=z.name, what=E, units=1)
        elif dist(p.at, z.at) > 2 and not go(self.w, p, self.yard):
            return True
        for t, n in rest.items():
            while n > 0 and p.works > 0:
                k = min(n, 1200)
                self.act(p, "take", to=self.store.name, what=t, units=k / 100)
                before = z.body[t]
                self.act(p, "build", to=z.name, what=t, units=k / 100)
                n -= z.body[t] - before
                if p.has[t]:
                    self.act(p, "give", to=self.store.name, what=t, units=p.has[t] / 100)
                if z.body[t] == before:
                    return True
        if all(z.body[t] >= math.ceil(size * s) for t, s in shares.items()):
            self.w.note("built", number=z.n, about=kind, team=len(self.names))
            self.next += 1
        return True

    def day(self):
        w, up = self.w, [self.w.people[n] for n in self.names if self.w.people[n].awake]
        lacks = self.lacks()
        for p in up:  # who goes on with a trip counts first
            if self.task.get(p.name) in lacks:
                lacks[self.task[p.name]] = max(0, lacks[self.task[p.name]] - LOAD)
        if self.machines and self.store and self.next < len(ORDER) and up:
            for p in sorted(up, key=lambda p: (-w.hands(p, "building"), dist(p.at, self.yard), p.name))[: 1 + len(up) // 10]:
                if self.next < len(ORDER) and dist(p.at, self.yard) <= 6 and self.build(p):
                    self.goal.pop(p.name, None)
        for p in up:
            if p.works <= 0:
                continue
            if len(self.names) == 1 and (want := self.wanted(p, lacks)).keys() <= {E, "salt"} and self.mode != "matter" and not sum(p.has[t] for t in w.matter if t != "salt") > LOAD:
                self.task.pop(p.name, None)
                dig(w, p, next(iter(want)), self.goal, 8)  # as in the check of uneven ground
                self.fresh = True
                continue
            if len(self.names) == 1 and self.fresh:
                self.goal.pop(p.name, None)
                self.fresh = False
            if p.name not in self.goal:
                if self.store and dist(p.at, self.yard) <= 2:
                    self.mend(p)
                    self.visit(p)
                self.choose(p, lacks)
            what, left = self.task[p.name], w.sites[self.goal[p.name]]["left"]
            if left < (700 if what == E else 60) and p.has[what] < LOAD / 2:  # little is left there: elsewhere, without going home first
                self.choose(p, lacks)
                what = self.task[p.name]
            goal, team = self.goal[p.name], len(self.names) > 1
            full = p.has[what] >= (LOAD if what != E else 3 * KEEP) or w.sites[goal]["left"] < 60
            if team and self.store and what == "salt" and self.has("salt") < 300 and p.has["salt"] >= 600:
                full = True  # the others wait for it
            if team and self.store and what == E and p.has["salt"] < w.salt and self.has("salt") >= 600:
                full = True  # without salt two thirds are lost: it goes and gets some
            if full and len(self.names) == 1 and what in (E, "salt") and w.sites[self.goal[p.name]]["left"] >= 60:
                old = what
                self.choose(p, lacks)
                full = self.task[p.name] not in (E, "salt", old) and dist(p.at, self.yard) <= 2
            if not full and go(w, p, self.goal[p.name]):
                while p.works > 0 and self.act(p, "gather").startswith("You gathered"):
                    pass
            elif full and go(w, p, self.yard):
                self.visit(p)
                if p.works <= 0 or what != E:
                    self.goal.pop(p.name)

    def night(self, z, here):
        """What the team's machines do."""
        kind, s, name = z.about, self.store, self.store.name
        rich = lambda t, n: s.has[t] >= n
        if kind in I.CATCH:
            return [{"do": "gather", "what": kind}] * z.strength() + [{"do": "give", "to": name, "what": E, "units": max(0, z.has[E] - 100) / 100}] * (z.has[E] > 200)
        if kind == "mind":
            return [{"do": "take", "to": name, "what": E, "units": 1.5}] * (z.has[E] < 200 and rich(E, 600))
        need = Counter()
        for i in range(self.next, min(len(ORDER), self.next + 2)):
            shares, size = BODIES[ORDER[i]]
            need.update({RAW[t]: size * v for t, v in shares.items() if t in RAW})
        for raw in RAW.values():
            made = I.FROM[raw]
            if s.has[made] < need[raw] and rich(raw, 90) and rich("coal", 40):
                n = min(I.FEED, s.has[raw])
                coal = math.ceil(min(n / 3, s.has["coal"]))
                return [
                    *([{"do": "take", "to": name, "what": E, "units": 1}] * (z.has[E] < 100 and rich(E, 200))),
                    {"do": "take", "to": name, "what": raw, "units": n / 100},
                    {"do": "take", "to": name, "what": "coal", "units": coal / 100},
                    {"do": "smelt", "what": raw},
                    *({"do": "give", "to": name, "what": t, "units": k / 100} for t, k in ((made, int(n * I.YIELD * z.power("fire"))),) if k),
                ]
        return []


class Crew(Team):
    """Everybody keeps to one kind of work; only the carriers walk."""

    def __init__(self, *a):
        super().__init__(*a)
        w, n = self.w, len(self.names)
        near = lambda kind: lambda m: min(dist(w.people[m].at, at) for at, s in w.sites.items() if s["what"] == kind)
        free, self.role = list(self.names), {}
        for role, many, key in (("build", 1 + n // 17, lambda m: dist(w.people[m].at, self.yard)), ("salt", max(1, round(0.16 * n)), near("salt")), ("carry", round(0.2 * n), lambda m: dist(w.people[m].at, self.yard)),
                                (E, round((0.34 if self.machines else 0.62) * n), near(E)), ("matter", n, lambda m: 0)):  # fmt: skip
            for m in sorted(free, key=key)[:many]:
                self.role[m] = role
                free.remove(m)

    def wanted(self, p, lacks):
        role = self.role[p.name]
        if p.has[E] < 250 or role == E or not self.machines and role in ("matter", "build"):
            return {E: 1}
        if role == "salt":
            return {"salt": 1}
        return {t: 1.0 for t, k in lacks.items() if k > 0} or {E: 1}

    def free(self, q):
        """What q can hand to a carrier."""
        role = self.role[q.name]
        out = {t: n for t, n in q.has.items() if n and t in self.w.matter and t != "salt"}
        out["salt"] = max(0, q.has["salt"] - (900 if self.task.get(q.name) == E else 0))
        out[E] = max(0, q.has[E] - (900 if role == E else 1500))
        return out

    def needs(self, q):
        return {"salt": max(0, 1200 - q.has["salt"]) if self.task.get(q.name) == E else 0, E: max(0, 900 - q.has[E]) if self.role[q.name] != E or q.has[E] < 300 else 0}

    def meet(self, p, q):
        """Whatever one has over and the other needs changes hands."""
        for t, n in self.free(q).items():
            if n > 10:
                self.act(q, "give", to=p.name, what=t, units=n / 100)
        for t, n in self.needs(q).items():
            n = min(n, p.has[t] - (500 if t == E else 0))
            if n > 10:
                self.act(p, "give", to=q.name, what=t, units=n / 100)

    def drop(self, p):
        for t, n in list(p.has.items()):
            n -= 2500 if t == E else 3000 if t == "salt" else 0
            if n > 0 and (t in self.w.matter or t == E):
                self.act(p, "give", to=self.store.name, what=t, units=n / 100)
        for t, most in ((E, 2500), ("salt", 3000)):
            n = min(most - p.has[t], self.store.has[t] - 300)
            if n > 100:
                self.act(p, "take", to=self.store.name, what=t, units=n / 100)
        self.feed(p)

    def carry(self, p, seen):
        w = self.w
        for _ in range(5):
            if p.works <= 0:
                return

            def value(q):
                got = sum(min(n, 2500) * (0.5 if t == E else 0.7) for t, n in self.free(q).items())
                need = self.needs(q)
                gives = min(need["salt"], p.has["salt"]) * 2 + min(need[E], max(0, p.has[E] - 500)) * (4 if q.has[E] < 400 else 1)
                return (got + gives) / (0.4 + math.ceil(max(0, dist(p.at, q.at) - 2) / w.stride) / 3)

            others = [w.people[n] for n in self.names if n not in seen and n != p.name and w.people[n].awake and self.role[n] != "carry"]
            q = max(others, key=lambda q: (value(q), q.name), default=None)
            best = value(q) if q else 0
            if self.store:
                load = sum(n for t, n in p.has.items() if t in w.matter and t != "salt") + max(0, p.has[E] - 2500) * 0.7 + (min(2000, self.has(E)) if p.has[E] < 800 else 0)
                home = load / (0.4 + math.ceil(max(0, dist(p.at, self.yard) - 2) / w.stride) / 3)
                if home > best and load > 200:
                    if dist(p.at, self.yard) > 2 and not go(w, p, self.yard) and dist(p.at, self.yard) > 2:
                        return
                    self.drop(p)
                    continue
            if best < 150:
                return
            seen.add(q.name)
            if dist(p.at, q.at) > 2 and not go(w, p, q.at) and dist(p.at, q.at) > 2:
                return
            self.meet(p, q)

    def day(self):
        w = self.w
        up = [w.people[n] for n in self.names if w.people[n].awake]
        lacks = self.lacks()
        for p in up:
            if self.task.get(p.name) in lacks and self.role[p.name] in ("matter", "build"):
                lacks[self.task[p.name]] = max(0, lacks[self.task[p.name]] - LOAD)
        smiths = sorted((p for p in up if self.role[p.name] in ("build", "matter")), key=lambda p: (self.role[p.name] != "build", -w.hands(p, "building"), dist(p.at, self.yard)))
        for smith in smiths[: 1 + len(self.names) // 17] if self.machines else ():
            if not self.store and go(w, smith, self.yard):
                self.visit(smith)
            if self.store and self.ails() and go(w, smith, self.yard):
                self.mend(smith)
            while self.store and self.next < len(ORDER) and smith.works > 0:
                before = self.next
                if not self.build(smith) or self.next == before:
                    break
            if self.store and dist(smith.at, self.yard) <= 2:
                self.mend(smith)
                self.drop(smith)
        for p in up:
            if self.role[p.name] == "carry" or p.works <= 0:
                continue
            at = self.goal.get(p.name)
            task, want = self.task.get(p.name), self.wanted(p, lacks)
            poor = at and w.sites[at]["left"] < (900 if task == E else 300)
            if not at or task not in want and (task not in lacks or p.has[E] < 250 or task == E) or poor and w.day % 2:
                self.choose(p, lacks)
            if go(w, p, self.goal[p.name]):
                while p.works > 0 and self.act(p, "gather").startswith("You gathered"):
                    pass
        seen = set()
        for p in up:
            if self.role[p.name] == "carry":
                self.carry(p, seen)


def one(job):
    size, machines, seed, more = job
    lone = more.pop("lone", None) if (more := dict(more)) else None  # one of the eight ways to live alone by hand
    m = {"mode": {}, "goal": {}}
    w = I.Industry(seed, people=PEOPLE, **more)
    left, teams = sorted(w.living(), key=lambda p: p.at), []
    goal = {}
    while left:  # each team is made of those who begin near each other
        near = sorted(left, key=lambda p: (dist(p.at, left[0].at), p.name))[:size]
        teams.append((Team if size == 1 else Crew)(w, [p.name for p in near], machines, goal))
        left = [p for p in left if p not in near]
    whose = {}

    def boxed(code, given=None):
        z = next(z for z in w.programs.values() if z.name == given["me"])
        t = whose.setdefault(z.n, next(t for t in teams if z.by in t.names))
        return json.dumps({"acts": [] if z.about == "store" else t.night(z, given)}), ""

    w.boxed = boxed
    awake, looks, wealth = [], [], []
    while w.day <= DAYS:
        for p in w.awake():
            if p.has[E] > THINK:
                w.spend(p, THINK, "thinking")
        if lone:
            alone(w, m, lone)
        for t in teams if not lone else ():
            t.day()
        looks.append(sum(int(min(z.works, z.has[E] // I.LOOK) * z.power("mind") + 1e-9) for z in w.programs.values() if not z.gone))
        w.end_day()
        awake.append(len(w.awake()))
        wealth.append((sum(p.has[E] for p in w.living()) + sum(z.has[E] for z in w.programs.values() if not z.gone)) / 100)
    built, got, late = defaultdict(list), Counter(), 0
    for e in w.log:
        if e["kind"] == "built":
            built[e["about"]].append(e["day"])
        if e["kind"] == "gather" and e["what"] == E:
            got[e.get("source") or "ground"] += e["got"] / 100
            late += e["got"] / 100 * (e["day"] > DAYS - LATE)
    n = len(w.people)
    return {
        "size": size, "machines": machines, "seed": seed, "awake": mean(awake) / n, "last": awake[-1] / n, "held": wealth[-1] / n, "gathered": sum(got.values()) / n / DAYS, "late": late / n / LATE,
        "from": {k: v / n / DAYS for k, v in got.items()}, "built": {k: len(built[k]) / len(teams) for k in BODIES}, "bodies": sum(len(v) for v in built.values()),
        "first": {k: min(v) for k, v in built.items() if v}, "looks": mean(looks[-20:]) / n, "wrong": sum(bool(e["wrong"]) for e in w.log if e["kind"] == "ran"),
        "refused": Counter(": ".join(d.split(": ")[1:])[:90] for e in w.log if e["kind"] == "ran" for d in e["did"] if d.startswith("not done")).most_common(4),
    }  # fmt: skip


def check(maps=MAPS):
    jobs = [(k, m, s, {}) for m in (True, False) for k in TEAMS for s in maps if m or k > 1] + [(1, False, s, {"lone": way}) for s in maps for way in ALONE]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(one, jobs))
    solo = [r for r in got if (r["size"], r["machines"]) == (1, False)]  # for every map the best of the eight, chosen in hindsight
    got = [r for r in got if r not in solo] + [max((r for r in solo if r["seed"] == s), key=lambda r: r["gathered"]) for s in maps]
    out = {}
    for m in (True, False):
        for k in TEAMS:
            v = [r for r in got if (r["size"], r["machines"]) == (k, m)]
            out[f"teams of {k}, {'machines' if m else 'hands'}"] = {
                **{x: round(mean(r[x] for r in v), 2) for x in ("gathered", "late", "awake", "last", "held", "bodies", "looks")},
                "from": {x: round(mean(r["from"].get(x, 0) for r in v), 2) for x in ("ground", "wind", "sun")},
                "maps with": {x: sum(x in r["first"] for r in v) for x in BODIES},
                "first day": {x: round(mean(r["first"][x] for r in v if x in r["first"]), 1) for x in BODIES if any(x in r["first"] for r in v)},
                "gathered on each map": [round(r["gathered"], 2) for r in v],
                "late on each map": [round(r["late"], 2) for r in v],
                "a thinking machine by day 40": sum(r["first"].get("mind", 99) <= 40 for r in v),
            }
    solo = out["teams of 1, hands"]["gathered on each map"], out["teams of 1, machines"]["gathered on each map"]
    best = [max(a, b) for a, b in zip(*solo, strict=True)]
    for k in TEAMS[1:]:
        gain = [a - b for a, b in zip(out[f"teams of {k}, machines"]["gathered on each map"], best, strict=True)]
        out[f"teams of {k} against the better of both lone ways"] = {"mean": round(mean(gain), 2), "larger on": sum(g > 0 for g in gain), "maps": len(gain), "p": flip(gain)}
    late = lambda how: out[f"teams of {k}, {how}"]["late on each map"]
    for k in TEAMS[1:]:
        gain = [a - b for a, b in zip(late("machines"), late("hands"), strict=True)]
        out[f"machines against hands in the last {LATE} days, teams of {k}"] = {"mean": round(mean(gain), 2), "larger on": sum(g > 0 for g in gain), "maps": len(gain), "p": flip(gain)}
    return out


if __name__ == "__main__":
    out = check()
    Path(__file__).resolve().parents[3].joinpath("outputs/native/industry_check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
