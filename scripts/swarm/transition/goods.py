"""What lies in the ground, what can be made of it, and what that does (docs/plans/transition.md).

The law of stuffs is the deep world's (scripts/swarm/native/matter.py): eight numbers for each, and one hidden rule for what
comes of putting them together. Nobody has a list of what can be made. Each nation has other stuffs than the next, and
the deeper ones lie under ground that only something harder can cut.

A thing is some stuff in one of five shapes, and what it is good for is worked out from what it is made of:
edge (hard) makes hands get more done, in fields and pits; engine (moves) does hours of work by itself, and burns grain;
core (minds) makes the thinking of whoever has it burn less; vessel (keeps) holds grain that rots less; cart (carries) loses
less on the road. How tough it is says how long it lasts.
"""

import random
from collections import Counter
from dataclasses import dataclass

from scripts.swarm.native.matter import LAYERS as HARD
from scripts.swarm.native.matter import OPEN_FIRE, PROPERTIES, Matter

SHAPES = {"edge": "hard", "engine": "moves", "core": "minds", "vessel": "keeps", "cart": "carries"}
RAW = 8  # stuffs in each layer of the whole ground: two of them under each nation, each of them under two
UNDER = 60.0  # of each stuff, in each layer under a field. It does not grow back
DIG, DEEPER = 1.0, 0.5  # units that an hour brings up from the top layer; and how much longer each layer further down takes
WORKS = 5.0  # hours a day that each unit of an edge is good for
PULL = 0.5  # hours a day that each unit of an engine can do
FUEL = 0.02  # grain for an hour of an engine whose stuff moves 100; twice that if it moves 50. What lies on top moves about 20, and so costs what a hired hour does
SERVES = 5.0  # units of a core that do all that its stuff can do
SAVES = 0.9  # and the most that it can save
ROOM = 10.0  # grain, or stuff, for each unit of a vessel or a cart
WEAR = 0.02  # of a thing whose stuff is of toughness 10, that a full day of use takes away
MAKING, BLENDING, LEAST = 1.0, 0.2, 0.2  # hours for a unit of a thing, for a unit of a blend, and for any blend at all
BURNS = 0.1  # of the weight of a blend: fuel, for any heat above an open fire
SMALL = 0.1  # a thing that has worn down to this is gone
SOUNDS = (("b", "d", "f", "g", "k", "m", "n", "r", "t", "v", "z", "sk", "tr"), ("a", "e", "i", "o", "u", "au"), ("l", "m", "n", "rn", "sk", "t", "x", "sh", "ld"))


@dataclass
class Thing:
    n: int
    shape: str
    stuff: str
    size: float
    owner: str
    run: str  # who has it: its owner, or whoever it is let to
    until: int | None = None
    on: float = 0.0  # an engine: hours a day that it is to work
    used: float = 0.0  # an edge: hours today


class Goods:
    """The part of the world that is made of stuff. Until the ground is opened there is nothing of it."""

    goods = False

    def open_ground(self):
        """What people had all along and this world left out. Each farm has an edge, and each dealer some of what lies on top."""
        self.goods, self.law, self.things, self.recipes, self.next_thing = True, Matter(self.seed, raw=RAW), {}, {}, 1
        luck, self.stuffs = random.Random(f"names {self.seed}"), {}
        for s in self.law.raw:
            while (name := "".join(luck.choice(x) for x in SOUNDS)) in self.stuffs or name in ("run", "let"):
                pass
            self.stuffs[name] = s
        names = list(self.stuffs)
        self.lies = {n: [[names[k * RAW + i % RAW], names[k * RAW + (i + 3) % RAW]] for k in range(len(HARD))] for i, n in enumerate(self.place)}
        self.under = {f.name: [{t: UNDER for t in layer} for layer in self.lies[f.nation]] for f in self.fields.values()}
        for s in self.seats.values():
            top = self.lies[s.nation][0]
            if s.kind == "farm":
                self.form(s.name, "edge", max(top, key=lambda t: self.stuffs[t].has["hard"]), 4.0)
            elif s.kind == "dealer":
                for t in top:
                    s.stock[t] += 10.0

    def form(self, who, shape, stuff, size):
        t = Thing(self.next_thing, shape, stuff, size, who, who)
        self.things[t.n], self.next_thing = t, self.next_thing + 1
        return t.n

    def has(self, t, what):
        return self.stuffs[t.stuff].has[what]

    def mine(self, who, shape=None):
        """The things that somebody has in hand, the best first."""
        return sorted((t for t in self.things.values() if t.run == who and shape in (None, t.shape)), key=lambda t: (-self.has(t, SHAPES[t.shape]), t.n)) if self.goods else []

    def wear(self, t, days):
        """days: of full use, for the whole of it."""
        t.size -= t.size * days * WEAR * (110 - self.has(t, "tough")) / 100
        if t.size < SMALL:
            del self.things[t.n]
            self.note("worn out", by=t.run, thing=t.n, shape=t.shape, stuff=t.stuff)

    def with_edges(self, who, hours):
        """What so many hours of hands come to, with what they hold."""
        left, done = hours, hours
        for t in self.mine(who, "edge"):
            h = min(left, t.size * WORKS - t.used)
            if h > 1e-9:
                done += h * self.has(t, "hard") / 100
                t.used, left = t.used + h, left - h
                self.wear(t, h / (t.size * WORKS))
        if self.goods:
            self.today["hours with an edge"] += hours - left
        return done

    def labour(self, who, hours, on):
        from scripts.swarm.transition.world import Refused

        s = self.seats[who]
        if not 0 < hours <= s.hours + 1e-9:
            raise Refused(f"{who} has {s.hours:.2f} hours of work left, and this takes {hours:.2f}")
        s.hours = max(0.0, s.hours - hours)
        self.today[f"hours {on}"] += hours

    def dig(self, who, stuff, hours):
        from scripts.swarm.transition.world import Refused

        where = [(f, k) for f in self.runs(who) for k, layer in enumerate(self.under[f.name]) if layer.get(stuff, 0) > 1e-9] if self.goods else []
        if not where:
            raise Refused(f"there is no {stuff} under any field that {who} runs")
        f, k = min(where, key=lambda x: x[1])
        edge = max((self.has(t, "hard") for t in self.mine(who, "edge")), default=0.0)
        if edge < HARD[k]:
            raise Refused(f"it lies under ground of hardness {HARD[k]}, and the hardest edge in hand is {edge:.0f}")
        self.labour(who, hours, "digging")
        got = min(self.under[f.name][k][stuff], self.with_edges(who, hours) * DIG / (1 + DEEPER * k))
        self.under[f.name][k][stuff] -= got
        self.seats[who].stock[stuff] += got
        self.today["dug"] += got
        self.note("dug", by=who, field=f.name, layer=k, stuff=stuff, units=round(got, 2), hours=round(hours, 2))
        return got

    def fire(self, who):
        """The hottest that somebody can make, and with what: no hotter than what burns best, or than what it is held in can stand."""
        had = [t for t, n in self.seats[who].stock.items() if n > 1e-9]
        if not had:
            return OPEN_FIRE, None
        fuel = max(had, key=lambda t: self.stuffs[t].has["burns"])
        return OPEN_FIRE + min(self.stuffs[fuel].has["burns"], max(self.stuffs[t].has["melts"] for t in had)), fuel

    def blend(self, who, of, heat, name=""):
        from scripts.swarm.transition.world import Refused

        s, whole = self.seats[who], sum(of.values())
        if not self.goods or not 2 <= len(of) <= 4 or min(of.values()) <= 0:
            raise Refused("a blend is of two to four stuffs")
        if any(s.stock.get(t, 0) < n - 1e-9 for t, n in of.items()):
            raise Refused(f"{who} does not have that much of each")
        most, fuel = self.fire(who)
        if not 0 <= heat <= most + 0.5:
            raise Refused(f"the hottest that {who} can make is {most:.0f}")
        burnt = whole * BURNS if heat > OPEN_FIRE + 0.5 else 0.0
        if burnt and s.stock[fuel] < of.get(fuel, 0.0) + burnt - 1e-9:
            raise Refused(f"the fire takes {burnt:.2f} {fuel} besides")
        self.labour(who, max(LEAST, BLENDING * whole), "blending")
        if burnt:
            s.stock[fuel] -= burnt
        key = tuple(sorted((t, max(1, round(100 * n / whole))) for t, n in of.items())), round(heat)
        if new := key not in self.recipes:
            t = " ".join("".join(c for c in str(name).lower() if c.isalnum() or c in " -").split())[:24]
            if not t or t in self.stuffs or t[0].isdigit() or t.split()[0] in ("coin", "grain", "hours", "hour", "land", "thing", "promise", "words", "of", "units", "unit"):
                t = f"stuff {len(self.stuffs)}"
            self.stuffs[t] = self.law.work([(self.stuffs[x], n) for x, n in key[0]], round(heat))
            self.recipes[key] = t
        out = self.recipes[key]
        for t, n in of.items():
            s.stock[t] = max(0.0, s.stock[t] - n)
        s.stock[out] += whole
        self.today["blended"] += whole
        self.today["new stuffs"] += new
        self.note("blend", by=who, of={t: n for t, n in key[0]}, heat=round(heat), out=out, new=new, units=round(whole, 2), has={p: round(v) for p, v in self.stuffs[out].has.items()}, depth=self.stuffs[out].depth)
        return out, whole

    def make(self, who, shape, stuff, size):
        from scripts.swarm.transition.world import Refused

        s = self.seats[who]
        if not self.goods or shape not in SHAPES:
            raise Refused(f"a thing is one of {', '.join(SHAPES)}")
        if not 0.5 <= size <= s.stock.get(stuff, 0.0) + 1e-9:
            raise Refused(f"it takes half a unit or more, and {who} has {s.stock.get(stuff, 0.0):.2f} {stuff}")
        self.labour(who, MAKING * size, "making")
        s.stock[stuff] = max(0.0, s.stock[stuff] - size)
        n = self.form(who, shape, stuff, size)
        self.today["things made"] += 1
        self.note("made", by=who, thing=n, shape=shape, stuff=stuff, size=round(size, 2))
        return n

    def run(self, who, n, hours):
        from scripts.swarm.transition.world import Refused

        t = self.things.get(n) if self.goods else None
        if not t or t.run != who or t.shape != "engine":
            raise Refused(f"{who} has no engine {n}")
        t.on = max(0.0, float(hours))

    def engines(self):
        """Each morning, before anybody is asked."""
        for t in [t for t in self.things.values() if t.shape == "engine" and t.on > 0]:
            s, each = self.seats[t.run], FUEL / max(0.01, self.has(t, "moves") / 100)
            h = min(t.on, t.size * PULL, s.grain / each)
            if h > 1e-9:
                s.grain -= h * each
                s.hours += h
                self.today["engine hours"] += h
                self.today["burnt by engines"] += h * each
                self.wear(t, h / (t.size * PULL))

    def thinks_at(self, who):
        """What is left of what thinking burns."""
        c = next(iter(self.mine(who, "core")), None)
        return self.dear * (1 - SAVES * self.has(c, "minds") / 100 * min(1.0, c.size / SERVES) if c else 1.0)

    def spared(self, who, shape, amount):
        """The part of a loss that vessels or carts spare."""
        left, spared = amount, 0.0
        for t in self.mine(who, shape):
            q = min(left, t.size * ROOM)
            if q > 1e-9:
                spared += q * self.has(t, SHAPES[shape]) / 100
                left -= q
                self.wear(t, q / (t.size * ROOM))
        return spared / amount if amount > 1e-9 else 0.0

    def give_thing(self, n, to, until=None):
        t = self.things[n]
        t.run, t.until, t.on = to, until, 0.0
        if until is None:
            t.owner = to

    def things_night(self):
        for t in list(self.things.values()):
            t.used = 0.0
            if t.until is not None and t.until < self.day:
                t.run, t.until, t.on = t.owner, None, 0.0
            if t.shape == "core" and t.n in self.things:
                self.wear(t, 1)

    def about(self, stuff):
        return ", ".join(f"{p} {self.stuffs[stuff].has[p]:.0f}" for p in PROPERTIES)

    def made_of(self):
        """What there is of things, for the record of a day."""
        shapes = Counter()
        for t in self.things.values():
            shapes[t.shape] += t.size
        return {"things": {k: round(v, 2) for k, v in sorted(shapes.items())}, "stuffs known": len(self.stuffs), "best": {k: round(max((self.has(t, p) for t in self.things.values() if t.shape == k), default=0)) for k, p in SHAPES.items()}}
