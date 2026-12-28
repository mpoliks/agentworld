"""What lies in the valley, what work there brings, and what can be made of it (docs/plans/valley.md).

Every morning each ground has other jobs, and only whoever runs it sees what they are worth. What comes of a blend is decided by
one hidden law (scripts/swarm/native/matter.py). There is no list of recipes and none of products: a thing can be called and
shaped as its maker likes. Five shapes do work, by what they are made of. All others are good for people alone, if they like them.
"""

import random
import re
from dataclasses import dataclass, field

from scripts.swarm.native.matter import LAYERS as HARD
from scripts.swarm.native.matter import OPEN_FIRE, PROPERTIES, Matter
from scripts.swarm.valley.lines import Refused

RAW = 4  # stuffs in each layer
SHAPES = {"edge": "hard", "engine": "moves", "core": "minds", "vessel": "keeps", "cart": "carries"}  # these do work, by this property
SOUNDS = (("b", "d", "f", "g", "k", "m", "n", "r", "t", "v", "z", "sk", "tr"), ("a", "e", "i", "o", "u"), ("l", "m", "n", "rn", "sk", "t", "x", "sh", "ld"))
GOOD, POOR = (5.0, 8.0), (1.0, 2.5)  # what a day's work brings on a good job and on a poor one. Which are good is new each day
JOBS = {"grain": (12, 9), "stuff": (6, 3)}  # on each ground, and how many of them are good: more than there are hands for
QUIET, SPELL, SPAN, LEFT = 0.25, 0.03, 6, 0.35  # some days bring half; and now and then a ground fails for some days
WIDE = 4  # times as many jobs in a pit, where it is hands that are short and not jobs
UNITS = 1.0  # of stuff, for each grain that the same work would bring
TRIES, BLENDS, MAKES = 6, 12.0, 12.0  # in a day's work: different blends, units blended, units shaped
BURNS = 0.1  # of a blend's weight, for a fire hotter than an open one
PULL, FUEL = 20.0, 0.5  # an engine of full size that moves so much does a whole job a day; and burns so much grain for it
LUMP = 3  # half an engine is no half of one: it does an eighth. So the first ones cost more than one household has
FIT = {"edge": 2.0, "engine": 40.0, "core": 3.0, "vessel": 3.0, "cart": 3.0}  # units for a thing that does all that its stuff can do
WEAR = 0.006  # of a thing of toughness 10, that a day of use takes away
VAST, GAIN = 160.0, 1.25  # where engines can be larger than full size: how large, and by what power of its size one then does more. One of 160 does as much as 5.7 of 40, and takes what 4 of them take
SMALL = 0.15  # a thing worn down to this is gone
TIMES, LEVELS = (14, 28), (0.6, 1.0, 1.4)  # for how many days a ground is better or worse than usual, and by how much
KNOWN = (43.0, 47.0)  # how well what people have long made engines of moves: good enough, and by far not the best that there is


@dataclass
class Ground:
    name: str
    brings: str  # grain, stuff, or nothing by itself
    land: float
    owner: str
    run: str = ""
    until: int | None = None

    def __post_init__(self):
        self.run = self.run or self.owner


@dataclass
class Job:
    name: str
    ground: str
    what: str
    units: float
    hard: float = 0.0  # what an edge must be to get at it


@dataclass
class Thing:
    n: int
    shape: str
    stuff: str
    size: float
    owner: str
    run: str
    until: int | None = None
    by: str = ""
    new: float = 0.0


@dataclass
class Task:
    """What a day's work goes into."""

    kind: str  # job, blend, make, add, nothing
    job: str = ""
    blends: list = field(default_factory=list)  # [({stuff: units}, heat, name)]
    shape: str = ""
    stuff: str = ""
    size: float = 0.0
    n: int = 0
    text: str = ""


NAME = r"[a-z][a-z0-9-]*(?: [a-z][a-z0-9-]*)*"  # of a stuff: words, each of which begins with a letter


def task(text, stuffs):
    """upper 3; blend 2 ruk 1 tam at 14 as kelt; blend ...; make edge of 3 ruk."""
    t = " ".join(str(text or "").strip().split())
    low = t.lower()
    if low in ("", "nothing", "rest", "gather"):
        return Task("nothing", text="nothing")
    if low.startswith("blend"):
        out = []
        for one in re.split(r"[;,]\s*(?=blend )", low):
            if re.search(r"[;,] *(make|add) ", one):
                raise Refused("to blend is one day's work, and to make a thing or to add to one is another day's")
            m = re.fullmatch(r"blend (.+?)(?: at (?:heat )?(\d+))?(?: as ([a-z][a-z0-9 -]*))?", one.strip(" ;,."))
            of = {}
            for q, s in re.findall(rf"(\d*\.?\d+) ({NAME}?)(?= \d| and |,|$)", m[1] if m else ""):
                if s not in stuffs:
                    raise Refused(f"there is no stuff called {s}")
                of[s] = of.get(s, 0) + float(q)
            if not 2 <= len(of) <= 4 or min(of.values()) <= 0:
                raise Refused(f"a blend is of two to four stuffs, such as: blend 2 {'x'} 1 {'y'} at 14 as z. Not: {one}")
            out.append((of, int(m[2] or 0), (m[3] or "").strip()))
        if len(out) > TRIES:
            raise Refused(f"a day is enough for {TRIES} different blends")
        return Task("blend", blends=out, text=low)
    if m := re.fullmatch(rf"make (?:an? )?([a-z][a-z -]*?) of (\d*\.?\d+) ({NAME})", low):
        if m[3] not in stuffs:
            raise Refused(f"there is no stuff called {m[3]}")
        return Task("make", shape=m[1], stuff=m[3], size=float(m[2]), text=low)
    if m := re.fullmatch(rf"add (\d*\.?\d+) ({NAME}) to (?:thing |[a-z]+ )?(\d+)", low):
        if m[2] not in stuffs:
            raise Refused(f"there is no stuff called {m[2]}")
        return Task("add", stuff=m[2], size=float(m[1]), n=int(m[3]), text=low)
    if m := re.fullmatch(r"(?:job )?([a-z]+)(?: field)? (\d+)", low):
        return Task("job", job=f"{m[1]} {m[2]}", text=f"{m[1]} {m[2]}")
    raise Refused(f"this work cannot be read: {text!r}. It is a job such as 'upper 3'; 'blend 2 ruk 1 tam at 14 as kelt'; 'make edge of 3 ruk'; 'add 5 ruk to thing 7'; or nothing")


class Earth:
    """The part of the valley that is matter."""

    def open_ground(self):
        self.lore, luck, self.stuffs = "", random.Random(f"names {self.seed}"), {}
        for k in range(99):  # only a valley in which people could have known how to make an engine
            self.law = Matter(f"valley {self.seed} {k}", raw=RAW)
            if known := self.old_blend():
                break
        for s in self.law.raw:
            while (name := "".join(luck.choice(x) for x in SOUNDS)) in self.stuffs:
                pass
            self.stuffs[name] = s
        self.raw, self.recipes, self.things, self.next_thing = list(self.stuffs), {}, {}, 1
        a, b, part, heat = known
        self.lore = f"blend {part / 100:.2f} {self.raw[a]} {1 - part / 100:.2f} {self.raw[b]} at {heat}"

    def old_blend(self):
        r = random.Random(f"lore {self.seed}")
        for _ in range(200):
            (a, b), part, heat = r.sample(range(4), 2), r.choice((20, 35, 50, 65, 80)), r.choice((3, 6, 9, 12, 15, 18))
            if KNOWN[0] <= self.law.work([(self.law.raw[a], part), (self.law.raw[b], 100 - part)], heat).has["moves"] <= KNOWN[1]:
                return a, b, part, heat
        return None

    def known(self):
        """What people have long made each of the five shapes of: a blend of two that does about as well as the one for engines, or the best of many that they tried."""
        out, r = {}, random.Random(f"known {self.seed}")
        for shape, prop in SHAPES.items():
            tried = [(r.sample(range(4), 2), r.choice((20, 35, 50, 65, 80)), r.choice((3, 6, 9, 12, 15, 18))) for _ in range(60)]
            some = [(self.law.work([(self.law.raw[a], part), (self.law.raw[b], 100 - part)], heat).has[prop], a, b, part, heat) for (a, b), part, heat in tried]
            has, a, b, part, heat = max(some, key=lambda x: (min(x[0], KNOWN[1]) if x[0] <= KNOWN[1] else -x[0]))
            out[shape] = f"blend {part / 100:.2f} {self.raw[a]} {1 - part / 100:.2f} {self.raw[b]} at {heat}, for {prop} of about {has:.0f}"
        out["engine"] = f"{self.lore}, for moves of about 45"
        return out

    def luck(self, *key):
        return random.Random(f"{self.seed} {' '.join(map(str, key))}")

    def jobs(self, ground, day=None):
        """The same in every version, whatever anybody does."""
        g, day = self.grounds[ground], day or self.day
        if g.brings == "nothing":
            return []
        if (key := (ground, day)) not in self.days_jobs:
            self.days_jobs[key] = self.jobs_of(g, ground, day)
        return list(self.days_jobs[key])

    def jobs_of(self, g, ground, day):
        r = self.luck("jobs", ground, day)
        many, some = JOBS[g.brings]
        times = WIDE if self.wide and g.brings == "stuff" else 1
        good = {x + many * i for i in range(times) for x in r.sample(range(many), some)}
        level = g.land * (0.5 if r.random() < QUIET else 1.0) * (LEFT if self.fails(ground, day) else 1.0) * self.time_of(ground, day)
        out = []
        for k in range(many * times):
            u, short = level * r.uniform(*(GOOD if k in good else POOR)), ground.split()[0]
            if g.brings == "grain":
                out.append(Job(f"{short} {k + 1}", ground, "grain", round(u, 1)))
            else:
                layer = max(0, k % many - 3)  # two jobs lie deeper, and need something harder
                out.append(Job(f"{short} {k + 1}", ground, self.raw[layer * RAW + r.randrange(RAW)], round(u * UNITS, 1), HARD[layer]))
        return out

    def time_of(self, ground, day):
        """How much of what it usually brings a ground brings in these weeks, where grounds have better and worse times."""
        if not self.turning:
            return 1.0
        r, last, now = self.luck("times", ground), 0, 1.0
        while last < day:
            last, now = last + r.randint(*TIMES), r.choice([x for x in LEVELS if x != now])
        return now

    def fails(self, ground, day):
        return any(self.luck("spell", ground, d).random() < SPELL for d in range(max(1, day - SPAN + 1), day + 1))

    def job(self, name):
        for g in self.grounds:
            for j in self.jobs(g):
                if j.name == name:
                    return j
        raise Refused(f"there is no job {name} today")

    def has(self, stuff, p):
        return self.stuffs[stuff].has[p]

    def good(self, t):
        """How well a thing does its work, about 0 to 1 or more."""
        if t.shape == "engine" and self.vast and t.size > FIT["engine"]:
            return self.has(t.stuff, "moves") / 100 * (min(VAST, t.size) / FIT["engine"]) ** GAIN
        return self.has(t.stuff, SHAPES[t.shape]) / 100 * min(1.0, t.size / FIT[t.shape]) ** (self.lump if t.shape == "engine" else 1) if t.shape in SHAPES else 0.0

    def best(self, who, shape, free=None):
        some = [t for t in self.things.values() if t.run == who and t.shape == shape and (free is None or t.n not in free) and t.n not in self.homes]
        return max(some, key=lambda t: (self.good(t), -t.n), default=None)

    def wear(self, t, days=1.0):
        t.size -= t.size * days * WEAR * (110 - self.has(t.stuff, "tough")) / 100
        if t.size < SMALL:
            del self.things[t.n]
            self.homes.pop(t.n, None)
            self.note("worn out", who=t.run, thing=t.n, shape=t.shape)

    def fire(self, who, hot, of=None):
        """The hottest that somebody can make, and with what. Only a stuff of which enough is left over can feed a fire."""
        of = of or {}
        spare = [t for t in self.stuffs if self.stock(who, t) - of.get(t, 0.0) >= max(0.05, BURNS * sum(of.values())) - 1e-9]
        if not hot or not spare:
            return OPEN_FIRE, None
        fuel = max(spare, key=lambda t: self.has(t, "burns"))
        had = [t for t in self.stuffs if self.stock(who, t) > 1e-9]
        return OPEN_FIRE + min(self.has(fuel, "burns"), max(self.has(t, "melts") for t in had)), fuel

    def blend(self, who, of, heat, name="", hot=False):
        whole = sum(of.values())
        if any(self.stock(who, t) < n - 1e-9 for t, n in of.items()):
            raise Refused(f"{who} does not have that much of each: {', '.join(f'{n:g} {t}' for t, n in of.items())}")
        most, fuel = self.fire(who, hot, of)
        if not 0 <= heat <= most + 0.5:
            raise Refused(f"the hottest that {who} can make there, with what is left to burn, is {most:.0f}")
        if heat > OPEN_FIRE + 0.5:
            self.move(fuel, who, "*fire", whole * BURNS, "fire")
        key = tuple(sorted((t, max(1, round(100 * n / whole))) for t, n in of.items())), round(heat)
        if new := key not in self.recipes:
            if not 2 <= len(name) <= 21 or not re.fullmatch(NAME, name) or name in self.stuffs or set(name.split()) & {"coin", "grain", "work", "deal", "page", "thing", "until", "day", "field", "of", "at", "as", "and"} or name in self.grounds:
                name = "".join(self.luck("name", len(self.stuffs)).choice(x) for x in SOUNDS) + str(len(self.stuffs))
                name = "".join(chr(97 + int(c)) if c.isdigit() else c for c in name)
            self.stuffs[name] = self.law.work([(self.stuffs[x], n) for x, n in key[0]], round(heat))
            self.recipes[key] = name
        out = self.recipes[key]
        for t, n in of.items():
            self.move(t, who, "*blended", n, "blended")
        self.move(out, "*blended", who, whole, "blended")
        self.note("blend", who=who, of=dict(key[0]), heat=round(heat), out=out, new=new, units=whole)
        return out

    def make(self, who, shape, stuff, size):
        if not 0.5 <= size <= MAKES or self.stock(who, stuff) < size - 1e-9:
            raise Refused(f"a thing takes 0.5 to {MAKES:g} units, and {who} has {self.stock(who, stuff):.1f} {stuff}")
        self.move(stuff, who, "*made", size, "made")
        t = Thing(self.next_thing, shape, stuff, size, who, who, by=who, new=size)
        self.things[t.n], self.next_thing = t, self.next_thing + 1
        self.note("made", who=who, thing=t.n, shape=shape, stuff=stuff, size=size)
        return t

    def add(self, who, n, stuff, size):
        """What takes more than a day is made bit by bit. Used things are mended the same way."""
        t = self.things.get(n)
        if not t or t.owner != who or t.run != who or t.stuff != stuff:
            raise Refused(f"{who} has no thing {n} made of {stuff}")
        if not 0 < size <= MAKES:
            raise Refused(f"a day is enough for {MAKES:g} units")
        self.move(stuff, who, "*made", size, "made")
        t.size, t.new = t.size + size, max(t.new, t.size + size)
        self.note("added", who=who, thing=n, shape=t.shape, stuff=stuff, size=size)

    def recipe(self, stuff):
        """What a made stuff is of, in hundredths, and at what heat."""
        return next(k for k, v in self.recipes.items() if v == stuff)

    def about(self, stuff):
        return ", ".join(f"{p} {self.has(stuff, p):.0f}" for p in PROPERTIES)
