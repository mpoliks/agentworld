"""The sandbox on uneven ground: two kinds of matter that nothing else can stand in for, and that lie more thickly in some regions.

What differs from sandbox.py, and nothing else does:
- Salt keeps energy from leaking away as it is gathered. Without it two thirds are lost.
- Metal has to be a third of any body that works.
- Ways take time: every two tiles take a piece of the day's work.
- Hands get better at what they do often, and forget it again.
- Every site lies at a random place. Salt, metal and the energy that goes deep have a region each, far from one another: such a site lies there with
  the chance `pull`, and anywhere else otherwise. At 0 all is scattered evenly.
"""

import math
import random
from collections import Counter

from scripts.swarm.native import sandbox as base
from scripts.swarm.native.sandbox import (
    FAR,
    FULL,
    GATHER,
    MATTER,
    WORKS,
    E,
    No,
    Program,
    Sandbox,
    coin,
    dist,
)

KEEPS, FRAME = "salt", "metal"  # what keeps energy, and what every body needs
SALT, LEAK = 100, 3  # salt that a piece of gathering energy uses up; without it one part in LEAK is kept
METAL = base.BODY // 3  # for each piece of work a night
STRIDE = 2  # tiles for a piece of work
RAW, USED_TO, FORGET = 0.2, 25, 0.1  # what unused hands get; pieces of work until they get all; the share forgotten each day


class Machine(Program):
    def strength(self):
        return min(super().strength(), self.body[FRAME] // METAL)


class Regions(Sandbox):
    raws, critical, works, plain = MATTER, (KEEPS, FRAME), Machine, 1

    def __init__(self, seed, people=50, size=None, pull=0.7, flow=3, matter=0.5, vein=8, salt=SALT, raw=RAW, stride=STRIDE, **more):
        super().__init__(seed, people=people, size=size or max(12, round(math.sqrt(people * 16))), **more)
        self.vein = vein
        self.pull, self.flow, self.salt, self.raw, self.stride = pull, flow, salt, raw, stride
        self.sites, self.centres = self.lay(people, matter)

    def lay(self, people, matter):
        """What lies at a site and where it lies are drawn apart, so that worlds with and without regions hold the same."""
        rng, where = random.Random(f"{self.seed}:ground"), random.Random(f"{self.seed}:where")
        what = []
        for i in range(max(4, round(people * 0.9))):  # energy lies everywhere; that which goes deep has its region
            what.append({"what": E, "left": rng.randint(1500, 4500), "flow": round(rng.randint(90, 330) * self.flow), "most": 5000, "deep": rng.randint(8000, 30000) if i % 2 else 0})
        for i in range(max(5, round(people * matter))):
            kind = self.raws[i % len(self.raws)]
            v = self.vein if kind in self.critical else self.plain
            what.append({"what": kind, "left": round(rng.randint(2000, 5000) * v), "flow": round(150 * v), "most": round(6000 * v)})
        tiles = [(x, y) for x in range(self.size) for y in range(self.size)]
        inside, kinds = [t for t in tiles if all(2 <= v < self.size - 2 for v in t)], (E, *self.critical)
        sets = [where.sample(inside, len(kinds)) for _ in range(300)]  # the regions lie as far apart as chance allows
        centres = dict(zip(kinds, max(sets, key=lambda c: min(dist(a, z) for i, a in enumerate(c) for z in c[:i])), strict=True))
        where.shuffle(tiles)
        sites = {}
        for s in what:
            at, luck = tiles.pop(), where.random()
            if luck < self.pull and s["what"] in centres and s.get("deep", 1):
                near = min(tiles, key=lambda t: (dist(t, centres[s["what"]]) + where.random() * self.size / 6, t))
                tiles.remove(near)
                tiles.insert(where.randrange(len(tiles)), at)
                at = near
            sites[at] = s
        return sites, centres

    # ------------------------------------------------------------------ hands
    def hands(self, p, what):
        """What part of the most these hands get. A machine has no habits."""
        if p.kind != "being":
            return 1
        return self.raw + (1 - self.raw) * min(1, getattr(p, "habit", {}).get(what, 0) / USED_TO)

    def reaches(self, p, s):
        """From which store these hands take, and what part of the most they get."""
        return ("deep" if p.kind == "program" and s.get("deep") else "left"), self.hands(p, s["what"])

    def do_gather(self, p, x):
        s = self.sites.get(p.at)
        if not s:
            raise No("there is nothing to gather where you stand")
        if p.works <= 0 or p.has[E] < GATHER:
            raise No(f"it takes one of your {WORKS} pieces of work a day and {coin(GATHER)} energy")
        self.work(p)
        self.spend(p, GATHER, "gathering")
        what = s["what"]
        amount, d = self.help(p, "gather energy" if what == E else "gather matter")
        store, part = self.reaches(p, s)
        n = min(s[store], round(FULL * (0.25 + 0.75 * min(1, s[store] / 3000)) * (100 + amount) / 100 * part))
        self.wear(p, d)
        s[store] -= n
        got, lost = n, ""
        if what == E:
            if p.has[KEEPS] >= self.salt:
                p.has[KEEPS] -= self.salt
                self.used[KEEPS] += self.salt
            else:
                got = n // LEAK
                lost = f" {coin(n - got)} leaked away for want of {KEEPS}."
        if p.kind == "being":
            p.habit = getattr(p, "habit", None) or Counter()
            p.habit[what] += 1
        self.bring(p, what, got)
        self.note("gather", by=p.name, what=what, got=got, lost=n - got, at=p.at, deep=store == "deep")
        return f"You gathered {coin(got)} {what};{lost} {coin(s[store])} is left there."

    def do_move(self, p, x):
        to = tuple(int(v) for v in str(x["to"]).replace(",", " ").split()[:2])
        far = dist(p.at, to) if len(to) == 2 else 0
        takes = math.ceil((p.gone_today + far) / self.stride) - math.ceil(p.gone_today / self.stride)
        if far + p.gone_today <= FAR and takes > p.works:
            raise No(f"{far} tiles take {takes} pieces of work and you have {p.works} left today")
        said = super().do_move(p, x)
        p.works -= takes
        return said

    def do_place(self, p, x):
        said = super().do_place(p, x)
        self.programs[len(self.programs)].__class__ = self.works
        return said

    def do_copy(self, p, x):
        said = super().do_copy(p, x)
        list(self.people.values())[-1].habit = Counter(getattr(p, "habit", None) or {})
        return said

    def end_day(self):
        super().end_day()
        for p in self.living():
            for what, n in list(getattr(p, "habit", {}).items()):
                p.habit[what] = n * (1 - FORGET)

    # ------------------------------------------------------------------ what a being is told: the facts, and nothing of where things lie
    def facts(self):
        """What is said otherwise than in the sandbox: (its words, ours)."""
        salt = f"- Energy leaks away as it is gathered: only one part in {LEAK} stays with you. With {KEEPS} at hand all of it stays; each piece of gathering then uses up {coin(self.salt)} {KEEPS}."
        day = f"- You have {WORKS} pieces of work a day. Gathering and making take one each, and so does every {self.stride} tiles of way; {FAR} tiles a day are the most."
        skill = f"Whoever gathers one kind of thing often gets better at it, up to {round(1 / self.raw)} times what unused hands get, and forgets it bit by bit."
        return [
            ("- Each morning you use", f"{salt}\n- Each morning you use"),
            ("and are never used up but by wear.", f"and are used up only by wear, and {KEEPS} by keeping energy.\n{day} {skill}"),
            ("no more than half of it of one kind,", f"no more than half of it of one kind and at least {coin(METAL)} of it {FRAME},"),
        ]

    def rules(self):
        text = super().rules()
        for old, new in self.facts():
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def view(self, name):
        p = self.people[name]
        used = {t: round(100 * self.hands(p, t)) for t, n in sorted((getattr(p, "habit", None) or {}).items()) if n >= 0.5}
        hands = "Of what can be gathered in one piece of work, your hands get " + "".join(f"{n}% of {t}, " for t, n in used.items()) + f"{round(100 * self.raw)}% of anything {'else' if used else 'at all'}."
        first, _, rest = super().view(name).partition("\n\nYOUR MEMORY")
        return f"{first}\n{hands}\n\nYOUR MEMORY{rest}"
