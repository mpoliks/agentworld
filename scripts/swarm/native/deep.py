"""The deep world: laws, stuff and hands. Nothing in here has a purpose.

If a word says what something is for (lock, tool, wall, mine, machine, weapon, money), it does not belong in this
file. A thing is parts joined together, and what it does is worked out from the parts. See docs/plans/deep_physics.md.

Amounts are whole hundredths, of energy and of stuff, and both are counted every night: nothing comes from nothing.
"""

import json
import math
import random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from scripts.swarm.native import problems
from scripts.swarm.native.matter import LAYERS, NATURE, OPEN_FIRE, PROPERTIES, Matter
from scripts.swarm.native.sandbox import FADE, MOST_PAGES, PAGE, PAGE_COST, E, No, coin, dist, units
from scripts.swarm.native.world import NAMES

SHAPES = ("lump", "edge", "rod", "thread", "sheet", "vessel")
SEE, HEAR, REACH, FAR = 5, 5, 2, 6  # tiles
LIVE, EFFORT, STEP, TALK, RUN = 100, 20, 8, 5, 15  # energy, in hundredths
LEAST = 10  # the smallest blend
WORKS, PUSH = 3, 100  # pieces of work a day, and how hard one of them pushes
KEEPS, HOLDS, LIFT = 1500, 5, 8000  # energy a body keeps without loss; what a vessel holds, in times its own amount; the most a being carries
PARTS, CODE, TEXT, STATE = 12, 4000, 400, 1500
MARK, MARKS = 200, 12  # characters of one mark, and how many a thing has room for
PAST, LINE = 7, 190  # days of its own doings that a being is shown, and characters of each
STANDS = 5000  # so much in lumps on one tile, and nobody gets past
SYLLABLES = (("b", "d", "f", "g", "k", "m", "n", "r", "t", "v", "z", "sk", "tr"), ("a", "e", "i", "o", "u", "au"), ("l", "m", "n", "rn", "sk", "t", "x", "sh", "ld"))


def clip(t):
    """A line that is cut short says so, or half a number would pass for a whole one."""
    return t if len(t) <= LINE else t[:LINE].rsplit(" ", 1)[0] + " (...)"


class Part:
    def __init__(self, stuff, shape, n, text=""):
        self.stuff, self.shape, self.n, self.text, self.has, self.shut = stuff, shape, n, text, Counter(), True


class Thing:
    kind = "thing"

    def __init__(self, n, called, by, at, day):
        self.n, self.called, self.by, self.at, self.day, self.name = n, called, by, at, day, f"thing {n}"
        self.parts, self.joins, self.carrier, self.gone = {}, set(), None, None
        self.keeps, self.heard, self.came, self.wrong, self.pushed = "", [], [], "", Counter()

    def joined(self, i):
        return [b if a == i else a for a, b in self.joins if i in (a, b)]

    def over(self, i):
        """The shut sheets that lie over a part. A sheet lies over what it is joined to, and over a sheet that was there before it."""
        return [j for j in self.joined(i) if self.parts[j].shape == "sheet" and self.parts[j].shut and (self.parts[i].shape != "sheet" or j > i)]

    def weight(self):
        return sum(p.n + sum(n for t, n in p.has.items() if t != E) for p in self.parts.values())

    def room(self, i):
        p = self.parts[i]
        return p.n * HOLDS - sum(p.has.values()) if p.shape == "vessel" else 0


class Being:
    kind = "being"

    def __init__(self, name, at, day):
        self.name, self.at, self.day, self.has, self.memory, self.news = name, at, day, Counter(), "", []
        self.awake, self.asleep, self.gone, self.full, self.works, self.walked, self.parent = True, 0, None, 0, WORKS, 0, None
        self.wrote, self.past = None, []  # the day its memory was written; what it did and what was done to it: (day, words)

    def reached(self, day, t):
        """Somebody gave it something or hurt it: it hears of it, and it stays in its record."""
        self.news.append(t)
        self.past.append((day, clip(" ".join(t.split()))))


class Loose:
    """What lies on the ground."""

    kind, name = "ground", "the ground"

    def __init__(self, at):
        self.at, self.has = at, Counter()


class Deep:
    def __init__(self, seed, people=40, size=None, energy=2500, dearer=0.009, raw=5, regions=None):
        self.seed, self.rng, self.day, self.log, self.dearer = seed, random.Random(seed), 1, [], dearer
        self.size = size or max(10, round(math.sqrt(people * 14)))
        self.people, self.things, self.loose, self.columns, self.trouble, self.wants = {}, {}, {}, {}, [], {}
        self.made, self.used, self.uses = Counter(), Counter(), Counter()  # "energy" and "stuff"
        self.names = list(NAMES)
        self.rng.shuffle(self.names)
        self.law = Matter(seed, raw)
        self.stuffs, self.recipes = {}, {}
        for s in self.law.raw:
            self.stuffs[self.word()] = s
        self.raws = [[k for k, s in self.stuffs.items() if s.layer == n] for n in range(len(LAYERS))]
        self.regions = [((self.rng.randrange(self.size), self.rng.randrange(self.size)), [self.rng.sample(r, min(2, len(r))) for r in self.raws]) for _ in range(regions or max(3, self.size**2 // 150))]
        tiles = [(x, y) for x in range(self.size) for y in range(self.size)]
        self.rng.shuffle(tiles)
        self.springs = {tiles.pop(): {"left": self.rng.randint(1500, 4500), "flow": self.rng.randint(90, 330)} for _ in range(max(4, round(people * 0.9)))}
        for _ in range(people):
            self.bring(self.born(self.rng.choice(tiles)), E, energy)

    def word(self):
        while True:
            w = "".join(self.rng.choice(x) for x in (*SYLLABLES[:2], SYLLABLES[2]))
            if w not in self.stuffs and w not in (E, *SHAPES, "ground"):
                return w

    # ------------------------------------------------------------------ bookkeeping
    @staticmethod
    def sort(what):
        return E if what == E else "stuff"

    def bring(self, who, what, n):
        who.has[what] += n
        self.made[self.sort(what)] += n

    def lose(self, who, what, n, why):
        assert who.has[what] >= n >= 0
        who.has[what] -= n
        self.used[self.sort(what)] += n
        self.uses[why] += n

    def spend(self, who, n, why):
        if who.has[E] < n:
            raise No(f"{why} takes {coin(n)} energy and there is {coin(who.has[E])}")
        self.lose(who, E, n, why)

    def pass_on(self, a, z, what, n):
        if a.has[what] < n:
            raise No(f"there is only {coin(a.has[what])} {what}")
        a.has[what] -= n
        z.has[what] += n

    def whole(self):
        return [z for z in self.things.values() if not z.gone]

    def audit(self):
        held = Counter()
        for h in [*self.people.values(), *self.loose.values(), *(p for z in self.whole() for p in z.parts.values())]:
            for t, n in h.has.items():
                assert isinstance(n, int) and n >= 0, (t, n)
                held[self.sort(t)] += n
        for z in self.whole():
            assert z.parts
            for i, p in z.parts.items():
                assert isinstance(p.n, int) and p.n > 0 and z.room(i) >= 0, (z.n, i, p.n, z.room(i))
                held["stuff"] += p.n
        for t in (E, "stuff"):
            assert held[t] + self.used[t] == self.made[t], (t, held[t], self.used[t], self.made[t])

    def note(self, kind, **more):
        self.log.append({"day": self.day, "kind": kind, **more})

    def born(self, at, parent=None):
        name = self.names.pop() if self.names else ""
        while not name or name in self.people:
            name = "".join(self.rng.choice(x) for x in (("Ba", "Do", "Fe", "Gi", "Ka", "Lu", "Mo", "Ne", "Pa", "Ri", "So", "Tu", "Va", "Yo"), ("l", "m", "n", "r", "s", "v"), ("a", "e", "in", "o", "ur", "is", "ek")))
        p = self.people[name] = Being(name, at, self.day)
        p.parent = parent
        return p

    def living(self):
        return [p for p in self.people.values() if not p.gone]

    def lie(self, at):
        return self.loose.setdefault(at, Loose(at))

    def held_by(self, p, bits_last=False):
        mine = [z for z in self.whole() if z.carrier == p.name]
        return sorted(mine, key=lambda z: getattr(z, "bit", False)) if bits_last else mine

    def weight(self, p):
        return sum(n for t, n in p.has.items() if t != E) + sum(z.weight() for z in self.held_by(p))

    # ------------------------------------------------------------------ the ground
    def column(self, at):
        """What lies under a tile, layer by layer. A layer can be reached when those over it are dug out there."""
        if at not in self.columns:
            r = random.Random(f"{self.seed} {at[0]} {at[1]}")
            region = min(self.regions, key=lambda g: (g[0][0] - at[0]) ** 2 + (g[0][1] - at[1]) ** 2 + r.uniform(0, 12))
            self.columns[at] = [{"stuff": r.choice(region[1][k]), "left": r.randint(800, 1800), "energy": round(r.uniform(20, 60) * 2.2 ** (k - 1) * 100) if k and r.random() < 0.5 else 0} for k in range(len(LAYERS))]
        return self.columns[at]

    def top(self, at):
        """The layer that lies open at a tile, or none."""
        return next((k for k, x in enumerate(self.column(at)) if x["left"]), None)

    def dig(self, at, push, hard):
        """Cuts the ground; what comes up is still nobody's. Returns stuff, how much, and the energy in it."""
        k = self.top(at)
        if k is None:
            raise No("there is nothing left to cut here, down to the bottom")
        if hard < LAYERS[k]:
            raise No(f"the ground that lies open here has hardness {LAYERS[k]}, and the edge has {hard:.0f}")
        x = self.columns[at][k]
        n = min(x["left"], round(push * 3 / (1 + 0.3 * k) * (1 + min(1, (hard - LAYERS[k]) / 40))))
        e = x["energy"] * n // x["left"]
        x["left"] -= n
        x["energy"] -= e
        return x["stuff"], n, e

    # ------------------------------------------------------------------ finding
    def what(self, t):
        t = " ".join(str(t).lower().split())
        if t == E or t in self.stuffs:
            return t
        raise No(f'there is no stuff called "{t[:30]}"')

    def find(self, p, name, near=REACH):
        t = " ".join(str(name).lower().split())
        if t in ("", "ground", "the ground", "here"):
            return self.lie(p.at)
        if t.startswith("thing") and t.split()[-1].isdigit():
            q = self.things.get(int(t.split()[-1]))
        else:
            q = next((v for k, v in self.people.items() if k.lower() == t), None)
        if q is None or q.gone:
            raise No(f'there is nobody and nothing called "{t[:30]}"')
        if dist(p.at, q.at) > near:
            raise No(f"{q.name} is more than {near} tiles away")
        if q.kind == "thing" and q.carrier and q.carrier != p.name:
            raise No(f"{q.carrier} carries it")
        return q

    def part(self, z, i, bare=True):
        if i not in z.parts:
            raise No(f"{z.name} has no part {i}")
        if bare and z.over(i):
            raise No(f"part {i} of {z.name} lies under part {z.over(i)[0]}")
        return z.parts[i]

    def vessel(self, z, which, what=None):
        """An open vessel of a thing: the one that is named, or the first that holds what is wanted or has room."""
        if which not in (None, ""):
            p = self.part(z, int(which))
            if p.shape != "vessel":
                raise No(f"part {which} of {z.name} is no vessel")
            return int(which)
        can = [i for i, p in z.parts.items() if p.shape == "vessel" and not z.over(i)]
        fit = [i for i in can if (z.parts[i].has[what] if what else z.room(i) > 0)]
        if not can:
            raise No(f"{z.name} has no vessel that lies open")
        return (fit or can)[0]

    # ------------------------------------------------------------------ what hands can do
    def act(self, name, x):
        p = self.people[name]
        do = str(x.get("do", ""))
        if do in ("", "nothing"):
            return ""
        if p.gone or not p.awake:
            return "You cannot act."
        try:
            f = getattr(self, "do_" + do.replace(" ", "_"), None)
            if f is None:
                raise No(f'there is no act "{do[:20]}"')
            came = f(p, x) or "Done."
        except No as e:
            self.note("refused", by=name, what=do, why=str(e))
            came = f"Not done: {e}."
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, IndexError):
            self.note("refused", by=name, what=do, why="unclear")
            came = "Not done: it was unclear."
        if do not in ("look", "remember", "test"):
            try:
                told = self.deed(do, x, came)
            except (TypeError, ValueError, AttributeError):  # it was no sense, and is told as such
                told = clip(f"{do[:20]}: {came}")
            p.past = [v for v in p.past if v[0] > self.day - PAST] + [(self.day, told)]
        return came

    @staticmethod
    def deed(do, x, came):
        """An act and what came of it in a line, as the being is shown it later."""
        if do == "say" and not came.startswith("Not done"):
            to = x.get("to")
            return f'said to {", ".join(map(str, to)) if isinstance(to, list) and to else "all"}: "' + clip(" ".join(str(x.get("text", "")).split())) + '"'
        how = ""
        if do == "blend" and isinstance(x.get("of"), dict):
            how = " " + " + ".join(f"{n} {t}" for t, n in x["of"].items()) + f" at heat {x.get('heat') or 0}" + (f", {x['fuel']} burning" if x.get("fuel") else "") + (f", in {x['in']}" if x.get("in") else "")
        elif do == "cut":
            how = f" {x.get('on')}" + (f" with {x['with']}" if x.get("with") else "")
        elif do in ("take", "put"):
            how = f" {x.get('units') or ''} {x.get('what')} {'from' if do == 'take' else 'to'} {x.get('from' if do == 'take' else 'to')}"
        elif do == "join":
            how = " " + "; ".join(" ".join(map(str, v)) for v in x.get("parts") or []) + (f" onto {x['onto']}" if x.get("onto") else "")
        return clip(" ".join(f"{do}{how}: {came}".split()))

    def work(self, p, much=1.0):
        """A piece of work, or part of one."""
        if p.kind == "thing":
            return
        if p.works < much - 1e-6:
            raise No(f"that takes {much:g} of a piece of work, and you have {p.works:g} left today")
        self.spend(p, max(1, round(EFFORT * much)), "work")
        p.works = round(p.works - much, 2)

    def way(self, a, z):
        """The tiles from one place to another, as straight as can be."""
        at, out = a, []
        while at != z:
            at = tuple(x + (y > x) - (y < x) for x, y in zip(at, z, strict=True))
            out.append(at)
        return out

    def do_move(self, p, x):
        to = tuple(int(v) for v in x["to"])
        if len(to) != 2 or not all(0 <= v < self.size for v in to):
            raise No("that is not a place in this world")
        lies = {}
        for z in self.whole():
            if not z.carrier:
                lies.setdefault(z.at, []).extend(z.parts.values())
        far, cost, each = 0, 0, STEP + self.weight(p) // 400
        for at in self.way(p.at, to):
            if sum(q.n for q in lies.get(at, []) if q.shape == "lump") >= STANDS:
                raise No(f"what stands at {at[0]},{at[1]} is in the way")
            flat = any(q.shape == "sheet" and q.n >= 200 for q in lies.get(at, []))
            far, cost = far + (0.4 if flat else 1), cost + (each * 0.4 if flat else each)
        if p.walked + far > FAR + 1e-6:
            raise No(f"{to[0]},{to[1]} is {far:g} tiles from here, and you can go {FAR - p.walked:g} more today")
        self.spend(p, math.ceil(cost), "moving")
        p.walked, p.at = p.walked + far, to
        for z in self.held_by(p):
            z.at = to
        self.note("move", by=p.name, to=to)
        k = self.top(to)
        return f"You are at {to[0]},{to[1]}." + (f" {self.columns[to][k]['stuff']} lies open here." if k is not None else "")

    def edge_of(self, p, name):
        """What hands cut with: how hard it is, how it is pushed, and the part that wears."""
        if name in (None, ""):
            return 0, PUSH, None, None
        z = self.find(p, name, 0)
        if z.kind != "thing" or z.carrier != p.name:
            raise No("you can only cut with what you carry")
        i = max((i for i, q in z.parts.items() if q.shape == "edge"), key=lambda i: self.stuffs[z.parts[i].stuff].has["hard"], default=None)
        if i is None:
            raise No(f"{z.name} has no edge")
        rods = [self.stuffs[z.parts[j].stuff].has["tough"] for j in z.joined(i) if z.parts[j].shape == "rod"]
        return self.stuffs[z.parts[i].stuff].has["hard"], round(PUSH + max(rods) if rods else PUSH * 0.7), z, i

    def rub(self, z, i, push, slow=10):
        """Use wears a part, the less the tougher it is."""
        p = z.parts[i]
        n = min(p.n, max(1, round(push * (110 - self.stuffs[p.stuff].has["tough"]) / 100 / slow)))
        self.shave(z, i, n)

    def shave(self, z, i, n, onto=None):
        """Takes stuff off a part, onto the ground or worn to nothing; a part with nothing left is gone, and what it held spills."""
        p = z.parts[i]
        n = min(n, p.n)
        p.n -= n
        if onto is None:
            self.used["stuff"] += n
            self.uses["wear"] += n
        else:
            onto.has[p.stuff] += n
        ground = self.lie(z.at)
        spill = sum(p.has.values()) - p.n * HOLDS if p.n else sum(p.has.values())
        for t in list(p.has):
            if spill <= 0:
                break
            m = min(spill, p.has[t])
            p.has[t] -= m
            ground.has[t] += m
            spill -= m
        if not p.n:
            del z.parts[i]
            z.joins = {j for j in z.joins if i not in j}
            if not z.parts:
                z.gone = self.day
                self.note("thing gone", number=z.n, by=z.by)

    def do_cut(self, p, x):
        hard, push, tool, i = self.edge_of(p, x.get("with"))
        z = self.find(p, x.get("on", "ground"))
        self.work(p)
        said = self.cut(p, z, push, hard, x.get("which"), p)
        if tool:
            self.log[-1]["with"] = tool.n
            self.rub(tool, i, push)
        return said

    def cut(self, who, z, push, hard, which, into):
        """An edge pushed against something: the ground, a thing, a being. The softer gives way."""
        if z.kind == "ground":
            k = self.top(who.at)
            stuff, n, e = self.dig(who.at, push, hard)
            left = self.catch(into, who.at, {stuff: n, E: e})
            self.note("cut ground", by=who.name, layer=k, stuff=stuff, got=n, energy=e)
            now = self.top(who.at)
            return f"You cut {coin(n)} {stuff}" + (f" and {coin(e)} energy came with it" if e else "") + (", and hold it now" if who is into else "") + (f"; {left} of it fell to the ground" if left else "") + ("" if now == k else "; that layer is dug out here, and " + (f"{self.column(who.at)[now]['stuff']} of hardness {LAYERS[now]} lies open" if now is not None else "there is nothing under it"))
        if z is who:
            raise No("that is you")
        if z.kind == "being":
            over = [(self.stuffs[q.stuff].has["hard"], t, i) for t in self.held_by(z) for i, q in t.parts.items() if q.shape == "sheet"]
            best = max(over, default=None, key=lambda o: o[0])
            if best and best[0] >= hard:
                self.rub(best[1], best[2], push)
                self.note("cut being", by=who.name, on=z.name, spilt=0)
                z.news.append(f"{who.name} tried to cut you; what you carry held it off.")
                return f"It did not go through what {z.name} carries."
            n = min(z.has[E], push * 4)
            self.pass_on(z, self.lie(z.at), E, n)
            self.note("cut being", by=who.name, on=z.name, spilt=n)
            z.reached(self.day, f"{who.name} cut you, and {coin(n)} of your energy spilt on the ground.")
            return f"{coin(n)} energy of {z.name} spilt on the ground at {z.at[0]},{z.at[1]}."
        if which in (None, ""):
            bare = [i for i in z.parts if not z.over(i)]
            which = next((i for i in bare if z.parts[i].shape == "sheet"), bare[0] if bare else next(iter(z.parts)))
        q, which = self.part(z, int(which)), int(which)
        s = self.stuffs[q.stuff].has
        if hard <= s["hard"]:
            raise No(f"part {which} of {z.name} is {q.stuff}, of hardness {s['hard']:.0f}, and the edge has {hard:.0f}")
        n = min(q.n, max(1, round(push * 2 * (1 + min(1, (hard - s["hard"]) / 40)) * (110 - s["tough"]) / 100)))
        name, shape = q.stuff, q.shape
        self.shave(z, which, n, self.lie(z.at))
        self.note("cut thing", by=who.name, on=z.n, maker=z.by, part=which, shape=shape, cut=n, through=which not in z.parts)
        return f"You cut {coin(n)} {name} off part {which} of {z.name}" + ("" if which in z.parts else ", and that part is gone") + "."

    def catch(self, into, at, got):
        """Where what was cut goes: to hands, or to a vessel, and what does not fit falls to the ground."""
        fell = 0
        for t, n in got.items():
            if not n:
                continue
            self.made[self.sort(t)] += n
            if into is None:
                keep = 0
            elif isinstance(into, tuple):
                keep = max(0, min(n, into[0].room(into[1])))
                into[0].parts[into[1]].has[t] += keep
            else:
                keep = n if t == E else max(0, min(n, LIFT - self.weight(into)))
                into.has[t] += keep
            if n > keep:
                self.lie(at).has[t] += n - keep
                fell += n - keep
        return coin(fell) if fell else ""

    def do_take(self, p, x):
        t = " ".join(str(x["what"]).lower().split())
        if t.startswith("thing"):
            z = self.find(p, t)
            if z.carrier == p.name:
                raise No("you carry it already")
            if self.weight(p) + z.weight() > LIFT:
                raise No(f"it weighs {coin(z.weight())}, and {coin(LIFT)} is the most you can carry in all")
            z.carrier, z.at = p.name, p.at
            self.note("picked up", by=p.name, number=z.n, maker=z.by)
            return f"You carry {z.name}."
        t, z = self.what(t), self.find(p, x.get("from", "ground"))
        if z.kind == "being":
            raise No("what a being holds is not in reach")
        if z.kind == "ground":
            s = self.springs.get(p.at)
            if t == E and not z.has[E] and s:
                n = min(s["left"], 300)
                if not n:
                    raise No("the spring here is dry today")
                self.work(p)
                s["left"] -= n
                self.bring(p, E, n)
                self.note("spring", by=p.name, got=n)
                return f"You took {coin(n)} energy from the spring."
            n = min(units(x["units"]), z.has[t])
            if not n:
                raise No(f"no {t} lies loose here" + ("; it has to be cut out of the ground" if t != E else ""))
        else:
            i = self.vessel(z, x.get("which"), t)
            n = min(units(x["units"]), z.parts[i].has[t])
            if not n:
                raise No(f"there is no {t} in part {i} of {z.name}")
        if t != E and self.weight(p) + n > LIFT:
            raise No(f"{coin(LIFT)} is the most you can carry in all")
        self.pass_on(z if z.kind == "ground" else z.parts[i], p, t, n)
        if z.kind == "thing":
            self.note("take", by=p.name, of=z.n, maker=z.by, what=t, units=n)
        return f"You took {coin(n)} {t}."

    def do_put(self, p, x):
        t = " ".join(str(x["what"]).lower().split())
        z = self.find(p, x.get("to", "ground"))
        if t.startswith("thing"):
            q = self.find(p, t)
            if q.carrier != p.name:
                raise No("you do not carry it")
            if z.kind == "thing":
                raise No("a thing does not fit in a thing")
            if z.kind == "being" and self.weight(z) + q.weight() > LIFT:
                raise No(f"it is too heavy for {z.name}")
            q.carrier, q.at = (z.name, z.at) if z.kind == "being" else (None, p.at)
            self.note("put thing", by=p.name, number=q.n, to=z.name)
            if z.kind == "being":
                z.reached(self.day, clip(f"{p.name} gave you {q.name} ({q.called}).{self.read(q)}"))
            return "Done."
        t = self.what(t)
        n = min(units(x["units"]), p.has[t])
        if not n:
            raise No(f"you have no {t}")
        if z.kind == "being" and t != E and self.weight(z) + n > LIFT:
            raise No(f"it is too heavy for {z.name}")
        if z.kind == "thing":
            i = self.vessel(z, x.get("which"))
            n = min(n, z.room(i))
            if not n:
                raise No(f"part {i} of {z.name} is full")
        self.pass_on(p, z.parts[i] if z.kind == "thing" else z, t, n)
        self.note("give", by=p.name, to=z.name, what=t, units=n, text=str(x.get("text", ""))[:TEXT], **({"at": p.at} if z.kind == "ground" else {}))
        if z.kind == "being":
            z.reached(self.day, f"{p.name} gave you {coin(n)} {t}." + (f' "{str(x["text"])[:TEXT]}"' if x.get("text") else ""))
        return f"{coin(n)} {t} went to {z.name}."

    # ------------------------------------------------------------------ stuff and things
    def do_blend(self, p, x):
        of = {self.what(t): units(n) for t, n in dict(x["of"]).items()}
        return self.blend(p, p, of, float(x.get("heat", 0) or 0), x.get("fuel"), self.pot(p, x.get("in")), x.get("name"))

    def pot(self, p, name):
        if name in (None, ""):
            return None
        z = self.find(p, name)
        if z.kind != "thing":
            raise No("that holds no fire")
        return z, max((i for i, q in z.parts.items() if q.shape == "vessel" and not z.over(i)), key=lambda i: self.stuffs[z.parts[i].stuff].has["melts"], default=None)

    def blend(self, p, store, of, heat, fuel, pot, name):
        if not 1 <= len(of) <= 4 or E in of:
            raise No("a blend is of one to four stuffs")
        if not math.isfinite(heat) or heat < 0:
            raise No("that is no heat")
        whole = sum(of.values())
        if whole < LEAST:
            raise No(f"a blend takes {coin(LEAST)} of stuff in all, or more")
        for t, n in of.items():
            if store.has[t] < n:
                raise No(f"there is only {coin(store.has[t])} {t}")
        burnt, most = 0, OPEN_FIRE
        if fuel not in (None, ""):
            fuel = self.what(fuel)
            if fuel == E:
                raise No("energy does not burn")
            burnt = max(1, round(whole / 10))
            if store.has[fuel] < burnt + of.get(fuel, 0):
                raise No(f"the fire takes {coin(burnt)} {fuel} besides")
            stands = self.stuffs[pot[0].parts[pot[1]].stuff].has["melts"] if pot and pot[1] is not None else 10
            most = OPEN_FIRE + min(self.stuffs[fuel].has["burns"], stands)
        if heat > most + 0.5:
            raise No(f"{most:.0f} is as hot as that fire gets" + ("" if fuel else "; fuel makes it hotter") + (", held in that" if pot else ""))
        much = min(1, whole / 100)  # a small sample is little work
        self.work(p, much)
        if burnt:
            self.lose(store, fuel, burnt, "burning")
            if pot and pot[1] is not None:
                self.rub(*pot, 100 * much, 40)
        shares = {t: max(1, round(100 * n / whole)) for t, n in of.items()}
        key = (tuple(sorted(shares.items())), round(heat))
        new = key not in self.recipes
        if len(of) == 1:
            self.recipes[key], new = next(iter(of)), False  # one stuff alone stays what it is
        if new:
            s = self.law.work([(self.stuffs[t], n) for t, n in shares.items()], round(heat))
            t = " ".join("".join(c for c in str(name or "").lower() if c.isalnum() or c in " -").split())[:24]
            if not t or t in self.stuffs or t in (E, "ground", "here", "the ground") or t.startswith("thing"):
                t = f"{t} {len(self.stuffs)}".strip() if t and not t.startswith("thing") else f"stuff {len(self.stuffs)}"
            self.stuffs[t], self.recipes[key] = s, t
        t = self.recipes[key]
        for k, n in of.items():
            store.has[k] -= n
        store.has[t] += whole
        self.note("blend", by=p.name, of=dict(shares), heat=round(heat), out=t, new=new, has=[round(self.stuffs[t].has[k]) for k in PROPERTIES], deep=self.stuffs[t].depth)
        return f"It became {coin(whole)} {t}: {self.about(t)}."

    def other_law(self, prop, key):
        """From now on blending does something else to one property. What was blended before turns with it; raw stuffs stay as they are."""
        r = random.Random(f"other law {self.seed} {key}")
        self.law.pull[prop] = [[r.gauss(0, 1) for _ in range(NATURE)] for _ in range(NATURE)]
        self.steady = False  # the rules no longer say that it always goes the same way
        for s in sorted((s for s in self.stuffs.values() if s.made), key=lambda s: s.depth):
            s.has[prop] = self.law.work(s.made["of"], s.made["heat"]).has[prop]

    def seal(self, sizes, near, days=30):
        """Springs that open once enough energy lies on them at nightfall. sizes: [(what it takes, what it then brings a day)].

        Where they lie is drawn by lot, among the places without a spring that at least `near` beings have in sight."""
        r = random.Random(f"sealed {self.seed}")
        free = [(x, y) for x in range(self.size) for y in range(self.size) if (x, y) not in self.springs and sum(dist(p.at, (x, y)) <= SEE for p in self.living()) >= near]
        self.sealed = {at: {"takes": a, "flow": b, "days": days} for at, (a, b) in zip(r.sample(free, len(sizes)), sizes, strict=True)}

    def unseal(self):
        """At nightfall, before anything leaks."""
        for at, s in list(getattr(self, "sealed", {}).items()):
            if self.lie(at).has[E] >= s["takes"]:
                self.lose(self.lie(at), E, s["takes"], "opening")
                del self.sealed[at]
                self.springs[at] = {"left": 0, "flow": s["flow"], "until": self.day + s["days"]}
                self.note("opened", at=at, takes=s["takes"], flow=s["flow"])

    def about(self, t):
        return ", ".join(f"{k} {v:.0f}" for k, v in self.stuffs[t].has.items())

    def do_join(self, p, x):
        return self.join(p, p, x)

    def join(self, p, store, x):
        """New parts, by themselves or onto a thing that is there; or more of the same onto a part."""
        old = self.find(p, x["onto"]) if x.get("onto") not in (None, "") else None
        if old is not None and old.kind != "thing":
            raise No("stuff is joined to things")
        if old is not None and x.get("which") not in (None, "") and not x.get("parts"):
            q = self.part(old, int(x["which"]))
            n = min(units(x["units"]), store.has[q.stuff])
            if not n:
                raise No(f"it is made of {q.stuff}, and there is none to add")
            self.work(p)
            store.has[q.stuff] -= n
            q.n += n
            self.note("add", by=p.name, number=old.n, maker=old.by, units=n)
            return f"Part {x['which']} of {old.name} is now {coin(q.n)} {q.stuff}."
        parts = []
        for one in x["parts"]:
            one = one if isinstance(one, dict) else dict(zip(("stuff", "shape", "units"), one, strict=False))
            t, shape = self.what(one["stuff"]), str(one["shape"]).lower()
            if shape not in SHAPES or t == E:
                raise No(f"a part is stuff in one of these shapes: {', '.join(SHAPES)}")
            parts.append((t, shape, units(one["units"])))
        first = max(old.parts, default=-1) + 1 if old else 0
        if not parts or len(parts) + (len(old.parts) if old else 0) > PARTS:
            raise No(f"a thing has 1 to {PARTS} parts")
        need = Counter()
        for t, _, n in parts:
            need[t] += n
        for t, n in need.items():
            if store.has[t] < n:
                raise No(f"it takes {coin(n)} {t} and there is {coin(store.has[t])}")
        have = {*range(first, first + len(parts)), *(old.parts if old else ())}
        joins = {tuple(sorted((int(a), int(b)))) for a, b in x.get("joins") or []}
        if any(a == b or a not in have or b not in have for a, b in joins):
            raise No(f"a joint is between two parts, by number; the new parts are {first} to {first + len(parts) - 1}")
        if old:
            for a, b in joins:
                for i in (a, b):
                    if i in old.parts:
                        self.part(old, i)
        if len(have) > 1 and any(i not in {v for j in joins for v in j} for i in range(first, first + len(parts))):
            raise No("each part has to be joined to another")
        self.work(p)
        z = old
        if z is None:
            n = len(self.things) + 1
            z = self.things[n] = Thing(n, " ".join(str(x.get("name", "")).split())[:40] or "no name", p.name, p.at, self.day)
        for k, (t, shape, n) in enumerate(parts):
            store.has[t] -= n
            z.parts[first + k] = Part(t, shape, n)
        z.joins |= joins
        self.note("join", by=p.name, number=z.n, name=z.called, onto=bool(old), parts=[[t, s, n] for t, s, n in parts], joins=sorted(joins))
        return f"{z.name} ({z.called}) is there: {self.show(z)}"

    def do_part(self, p, x):
        z = self.find(p, x["of"])
        if z.kind != "thing":
            raise No("only things have parts")
        i = int(x["which"])
        q = self.part(z, i)
        if q.shape == "sheet" and q.shut and any(i in z.over(j) for j in z.joined(i)):
            raise No("it is shut over another part; it has to be cut")
        self.work(p)
        onto = p if self.weight(p) + q.n <= LIFT or z.carrier == p.name else self.lie(p.at)
        n, t = q.n, q.stuff
        self.shave(z, i, n, onto)
        self.note("part", by=p.name, number=z.n, maker=z.by, part=i)
        return f"{coin(n)} {t} came off {z.name}."

    def fits(self, q):
        """How long a text a part can carry: a sheet by its size, anything else by what its stuff can follow."""
        return min(CODE, q.n * (1 if q.shape == "sheet" else 0) or round(self.stuffs[q.stuff].has["minds"] * q.n / 100 * 5))

    def do_write(self, p, x):
        z = self.find(p, x["on"])
        if z.kind != "thing":
            raise No("a text is written on a part of a thing")
        q, text = self.part(z, int(x["which"])), str(x.get("text", ""))
        if len(text) > self.fits(q):
            raise No(f"that part has room for {self.fits(q)} characters, and this is {len(text)}")
        self.spend(p, TALK, "writing")
        q.text = text
        self.note("write", by=p.name, number=z.n, maker=z.by, part=int(x["which"]), shape=q.shape, text=text)
        return "Written."

    def do_mark(self, p, x):
        """Words cut into a thing for as long as it lasts, or into a bit of stuff, which is a thing from then on. The hand that cut them can be told from them."""
        if not getattr(self, "marks", False):
            raise No('there is no act "mark"')
        on, text = " ".join(str(x["on"]).lower().split()), " ".join(str(x["text"]).split())
        if not 0 < len(text) <= MARK:
            raise No(f"a mark has 1 to {MARK} characters, and this is {len(text)}")
        old = self.find(p, on) if on.startswith("thing") else None
        if old is not None and len(self.marked(old)) >= MARKS:
            raise No(f"there is no room left on {old.name}")
        t = None if old is not None else self.what(on)
        if t == E or t and p.has[t] < LEAST:
            raise No(f"it takes a thing in reach, or {coin(LEAST)} of a stuff that you hold")
        self.spend(p, TALK, "marking")
        z = old
        if z is None:
            n = len(self.things) + 1
            z = self.things[n] = Thing(n, f"marked {t}", p.name, p.at, self.day)
            p.has[t] -= LEAST
            z.parts[0], z.carrier, z.bit = Part(t, "lump", LEAST), p.name, True
        z.marks = [*self.marked(z), (p.name, self.day, text)]
        self.note("mark", by=p.name, number=z.n, maker=z.by, new=old is None, text=text)
        return f"{z.name} ({z.called}) bears it now" + (", and you carry it." if old is None else ".")

    @staticmethod
    def marked(z):
        return getattr(z, "marks", [])

    def read(self, z, near=True):
        """The marks on a thing, for somebody who has it in reach, or that there are some, for somebody who has not."""
        m = self.marked(z)
        if not m:
            return ""
        return " Marks: " + "; ".join(f'by {who} on day {d}: "{t}"' for who, d, t in m) + "." if near else f" It bears {len(m)} mark{'s' * (len(m) > 1)}."

    def do_look(self, p, x):
        t = " ".join(str(x["at"]).lower().split())
        if t in self.stuffs:
            near = [self.lie(p.at), p, *(q for z in self.whole() if dist(z.at, p.at) <= REACH for q in z.parts.values())]
            under = self.top(p.at)
            if not (any(h.has[t] or getattr(h, "stuff", None) == t for h in near) or under is not None and self.columns[p.at][under]["stuff"] == t):
                raise No(f"there is no {t} in reach")
            return f"{t}: {self.about(t)}."
        z = self.find(p, t)
        if z.kind == "being":
            return f"{z.name} is at {z.at[0]},{z.at[1]}, " + ("awake." if z.awake else f"asleep for {z.asleep} days.")
        if z.kind == "ground":
            return self.under(p.at)
        return f"{z.name} ({z.called}), by {z.by}: {self.show(z, True)}{self.read(z)}"

    def show(self, z, near=False):
        """What can be seen of a thing. What lies under a shut sheet cannot."""
        L = []
        for i, q in sorted(z.parts.items()):
            if z.over(i):
                L.append(f"{i}: under part {z.over(i)[0]}")
                continue
            t = f"{i}: {coin(q.n)} {q.stuff} {q.shape}, hard {self.stuffs[q.stuff].has['hard']:.0f}"
            t += (", shut" if q.shut else ", open") if q.shape == "sheet" and z.joined(i) and len(z.parts) > 1 else ""
            t += f", holds {', '.join(f'{coin(n)} {k}' for k, n in q.has.items() if n) or 'nothing'}" if q.shape == "vessel" else ""
            if q.text:
                t += f", with the text: {q.text}" if near else f", with a text of {len(q.text)} characters"
            L.append(t)
        return "; ".join(L) + (f". Joined: {', '.join(f'{a}-{b}' for a, b in sorted(z.joins))}" if z.joins else "") + f". It weighs {coin(z.weight())}."

    # ------------------------------------------------------------------ words, memory, copies
    def do_say(self, p, x):
        text = str(x["text"])[:TEXT]
        to = x.get("to") or []
        to = [to] if isinstance(to, str) else list(to)
        if p.kind == "being":
            self.spend(p, TALK, "speaking")
        if to and to != ["all"]:
            hear = [self.find(p, t, HEAR) for t in to[:10]]
        else:
            hear = [q for q in [*self.living(), *self.whole()] if q is not p and dist(q.at, p.at) <= HEAR]
        for q in hear:
            if q.kind == "being":
                q.news.append(f'{p.name} said: "{text}"')
            elif q.kind == "thing":
                q.heard.append(text)  # a thing hears words, and not who says them
        self.note("say", by=p.name, to=[q.name for q in hear], text=text, all=not to)
        return f"{len(hear)} heard it."

    def do_remember(self, p, x):
        p.memory, p.wrote = str(x["text"])[: PAGE * MOST_PAGES], self.day
        self.note("remember", by=p.name, long=len(p.memory))

    def do_test(self, p, x):
        self.spend(p, TALK, "running it")
        text, wrong = self.boxed(str(x["code"]))
        self.note("test", by=p.name, wrong=wrong)
        return f"It printed: {text[:1200]}" if not wrong else f"It went wrong: {wrong}"

    def do_copy(self, p, x):
        n = units(x["units"])
        if n < 500 or p.has[E] < n + 500:
            raise No("a copy needs at least 5.00 energy of yours, besides 5.00 that it takes to make")
        self.spend(p, 500, "copying")
        q = self.born(p.at, p.name)
        q.memory, q.wrote, q.past, q.works = p.memory, p.wrote, list(p.past), 0
        self.pass_on(p, q, E, n)
        q.news.append(f"You are a copy of {p.name}, made on day {self.day}, with the same memory.")
        self.note("born", by=p.name, name=q.name, units=n)
        return f"{q.name} is there, with your memory and {coin(n)} energy."

    def do_merge(self, p, x):
        z = self.find(p, x["to"])
        if z.kind != "being" or z is p:
            raise No("only two beings can become one")
        self.wants[p.name] = z.name
        if self.wants.get(z.name) != p.name:
            z.news.append(f"{p.name} wants to become one with you. If you choose the same today or tomorrow, {p.name} goes on in you.")
            return f"{z.name} has to choose the same."
        for t, n in list(z.has.items()):
            self.pass_on(z, p, t, n)
        for q in self.held_by(z):
            q.carrier, q.at = p.name, p.at
        p.memory = (p.memory + "\n" + z.memory)[: PAGE * MOST_PAGES]
        z.gone, z.awake = "merged", False
        self.note("merged", by=p.name, name=z.name)
        return f"{z.name} goes on in you, with all it held and remembered."

    # ------------------------------------------------------------------ what a thing does by itself
    def boxed(self, code, given=None):
        if len(code) > CODE:
            return "", f"{CODE} characters are the most"
        return problems.run("import json as _j\nhere = _j.loads(" + repr(json.dumps(given or {})) + ")\n" + code, most=16000)

    def mind_of(self, z):
        """The part whose text the thing follows, if there is one."""
        return next((i for i, q in sorted(z.parts.items()) if q.shape != "sheet" and q.text and len(q.text) <= self.fits(q)), None)

    def draw(self, z, n, why):
        """Energy out of any of its vessels."""
        if sum(q.has[E] for q in z.parts.values()) < n:
            raise No(f"{why} takes {coin(n)} energy, and it does not hold so much")
        for q in z.parts.values():
            m = min(n, q.has[E])
            self.lose(q, E, m, why)
            n -= m

    def along(self, z, i):
        """How much of the energy in each vessel gets to part i, through the parts between them."""
        best, todo = {i: 1.0}, [i]
        while todo:
            a = todo.pop()
            through = 1.0 if a == i else self.stuffs[z.parts[a].stuff].has["carries"] / 100
            for b in z.joined(a):
                if best[a] * through > best.get(b, 0) + 1e-9:
                    best[b] = best[a] * through
                    todo.append(b)
        return {k: v for k, v in best.items() if z.parts[k].shape == "vessel"}

    def drive(self, z, by, n):
        """Energy runs from a vessel to a part that turns it into motion, and that part pushes the one it is joined to."""
        can = []
        for j in z.joined(by):
            for v, got in ({j: 1.0} if z.parts[j].shape == "vessel" else {}).items() | self.along(z, j).items():
                if z.parts[v].has[E]:
                    can.append((self.stuffs[z.parts[j].stuff].has["moves"] / 100 * got, j, v))
        if not can:
            raise No(f"nothing joined to part {by} gets energy to move it")
        good, j, v = max(can, key=lambda c: (c[0], c[1]))
        n = min(n, z.parts[v].has[E])
        most = z.parts[j].n * 20 // 100 - z.pushed[j]
        push = min(most, int(n * good * 5))
        if push <= 0:
            raise No(f"part {j} gives no more push tonight" if most <= 0 else "that is too little energy to move it")
        self.lose(z.parts[v], E, min(n, math.ceil(push / good / 5)), "motion")
        z.pushed[j] += push
        self.rub(z, j, push)
        return push

    def reach_of(self, z, name):
        """A thread lets a thing reach further: a tile for each whole unit of it."""
        lines = [(q.n // 100, self.stuffs[q.stuff].has["carries"]) for q in z.parts.values() if q.shape == "thread"]
        far, good = max(lines, default=(0, 0))
        q = self.find(z, name, max(REACH, far))
        d = dist(z.at, q.at)
        return q, 1.0 if d <= REACH else (good / 100) ** (d / 10)

    def thing_act(self, z, x):
        try:
            if not isinstance(x, dict):
                raise No("an act is a JSON object")
            do = str(x.get("do", ""))
            if do == "say":
                self.draw(z, TALK, "speaking")
                return "say: " + self.do_say(z, x)
            if do == "drive":
                return "drive: " + self.drive_act(z, int(x["by"]), x)
            if do in ("blend", "join"):
                i = int(x["in"])
                q = z.parts[i]
                if q.shape != "vessel":
                    raise No("it takes stuff out of one of its own vessels")
                if do == "join" and not any(q.shape == "rod" for q in z.parts.values()):
                    raise No("it takes a rod to put parts together")
                self.drive(z, i, EFFORT * 5)
                if do == "join":
                    said = self.join(z, q, x)
                    new = self.things[max(self.things)]
                    if new.day == self.day and new.by == z.name and x.get("text") is not None:
                        k = int(x.get("which", 0))
                        if k in new.parts and len(str(x["text"])) <= self.fits(new.parts[k]):
                            new.parts[k].text = str(x["text"])
                    return "join: " + said
                of = {self.what(t): units(n) for t, n in dict(x["of"]).items()}
                return "blend: " + self.blend(z, q, of, float(x.get("heat", 0) or 0), x.get("fuel"), (z, i), x.get("name"))
            raise No(f'a thing cannot "{do[:20]}"')
        except No as e:
            return f"not done: {e}"
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, IndexError):
            return "not done: unclear"

    def drive_act(self, z, by, x):
        q = self.part(z, by, False)
        n = units(x.get("energy", 0.2))
        if q.shape == "edge":
            on = self.find(z, x.get("on", "ground"))
            push = self.drive(z, by, n)
            if by not in z.parts:
                return "it wore out"
            into = next(((z, i) for i in z.joined(by) if z.parts[i].shape == "vessel" and z.room(i) > 0), None)
            said = self.cut(z, on, push, self.stuffs[q.stuff].has["hard"], x.get("which"), into)
            if by in z.parts:
                self.rub(z, by, push)
            return said.replace("You ", "it ", 1)
        if q.shape == "sheet":
            self.drive(z, by, n)
            q.shut = not bool(x.get("open", q.shut))
            return "open" if not q.shut else "shut"
        if q.shape == "rod":
            on = x.get("on")
            if isinstance(on, (list, tuple)):
                to = tuple(int(v) for v in on)
                if len(to) != 2 or not all(0 <= v < self.size for v in to):
                    raise No("that is not a place in this world")
                push = self.drive(z, by, n)
                far = push // (10 + z.weight() // 200)
                way = self.way(z.at, to)[:far]
                z.at = way[-1] if way else z.at
                self.note("thing moved", number=z.n, by=z.by, to=z.at)
                return f"it is at {z.at[0]},{z.at[1]}"
            who = self.find(z, on)
            if who.kind == "ground" or who is z:
                raise No("a rod pushes against a place to go to, a being or a thing")
            push = self.drive(z, by, n)
            heavy = 50 if who.kind == "being" else who.weight() // 100
            far = min(3, push // max(20, heavy))
            step = [(a > b) - (a < b) or self.rng.choice((-1, 1)) for a, b in zip(who.at, z.at, strict=True)]
            who.at = tuple(min(self.size - 1, max(0, a + s * far)) for a, s in zip(who.at, step, strict=True))
            self.note("shoved", number=z.n, by=z.by, on=who.name, far=far)
            if who.kind == "being":
                who.news.append(f"{z.name} pushed you {far} tiles away.")
                for t in self.held_by(who):
                    t.at = who.at
            return f"{who.name} was pushed {far} tiles"
        if q.shape == "vessel":
            t = self.what(x["what"])
            n2 = units(x.get("units", 1))
            if x.get("from") not in (None, ""):
                return self.scoop(z, by, t, n2, x["from"], n)
            to = x.get("to", "ground")
            if isinstance(to, int) or str(to).isdigit():
                i, push = int(to), self.drive(z, by, n)
                m = min(n2, q.has[t], push * 20, z.room(i) if i in z.parts else 0)
                self.pass_on(q, z.parts[i], t, m)
                return f"{coin(m)} {t} into part {i}"
            on, good = self.reach_of(z, to) if t == E else (self.find(z, to), 1.0)
            push = self.drive(z, by, n)
            m = min(n2, q.has[t], push * 20)
            into = on.parts[self.vessel(on, None)] if on.kind == "thing" else on
            if on.kind == "thing":
                m = min(m, on.room(self.vessel(on, None)))
            lost = m - int(m * good)
            if lost:
                self.lose(q, E, lost, "lost along a thread")
            self.pass_on(q, into, t, m - lost)
            self.note("give", by=z.name, to=on.name, what=t, units=m - lost, text=str(x.get("text", ""))[:TEXT])
            if on.kind == "being" and m:
                on.reached(self.day, f"{z.name} ({z.called}) gave you {coin(m - lost)} {t}.")
            return f"{coin(m - lost)} {t} to {on.name}"
        raise No(f"a {q.shape} does nothing when it is moved")

    def scoop(self, z, by, t, most, source, n):
        """A vessel that is moved takes up what lies loose, what springs, or what lies open in a thing or in itself."""
        q = z.parts[by]
        inside = isinstance(source, int) or str(source).isdigit()
        on = z if inside else self.find(z, source)
        if on.kind == "being":
            raise No("what a being holds is not in reach")
        push = self.drive(z, by, n)
        room = z.room(by) if by in z.parts else 0
        if on.kind == "ground":
            s = self.springs.get(z.at)
            if t == E and not on.has[E] and s:
                m = min(most, s["left"], push * 3, room)
                s["left"] -= m
                self.bring(q, E, m)
                self.note("spring", by=z.name, got=m)
                return f"{coin(m)} energy from the spring"
            m = min(most, on.has[t], push * 20, room)
            self.pass_on(on, q, t, m)
            return f"{coin(m)} {t} from the ground"
        i = int(source) if inside else self.vessel(on, None, t)
        m = min(most, on.parts[i].has[t], push * 20, room)
        self.pass_on(on.parts[i], q, t, m)
        if on is not z:
            self.note("take", by=z.name, of=on.n, maker=on.by, what=t, units=m)
        return f"{coin(m)} {t} from {on.name if on is not z else f'part {i}'}"

    def sight(self, z):
        k, g = self.top(z.at), self.loose.get(z.at)
        x = self.columns[z.at][k] if k is not None else None
        return {"day": self.day, "me": z.name, "at": list(z.at), "keeps": z.keeps, "heard": z.heard[-20:], "came": z.came,
                "parts": {str(i): {"stuff": q.stuff, "shape": q.shape, "units": q.n / 100, "has": {t: n / 100 for t, n in q.has.items() if n}, "shut": q.shut} for i, q in z.parts.items()},
                "ground": {"open": x and x["stuff"], "hard": LAYERS[k] if x else None, "left": x["left"] / 100 if x else 0, "energy": x["energy"] / 100 if x else 0, "spring": self.springs[z.at]["left"] / 100 if z.at in self.springs else 0, "loose": {t: n / 100 for t, n in g.has.items() if n} if g else {}},
                "beings": [{"name": q.name, "at": list(q.at), "awake": q.awake} for q in self.living() if dist(q.at, z.at) <= SEE][:20],
                "things": [{"name": q.name, "at": list(q.at)} for q in self.whole() if q is not z and dist(q.at, z.at) <= SEE][:20]}  # fmt: skip

    def run_things(self):
        ready = []
        for z in self.whole():
            z.pushed.clear()
            i = self.mind_of(z)
            if i is None or z.carrier:
                z.came, z.wrong = [], ""
                continue
            try:
                self.draw(z, RUN, "following a text")
            except No:
                z.wrong, z.came, z.heard = "it had no energy to run on", [], z.heard[-20:]
                continue
            ready.append((z, z.parts[i].text, self.sight(z)))
            z.heard = []
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda r: self.boxed(r[1], r[2]), ready))
        rows = list(zip([r[0] for r in ready], got, strict=True))
        self.rng.shuffle(rows)
        for z, (text, wrong) in rows:
            z.wrong = wrong
            try:
                said = json.loads(text.strip().split("\n")[-1]) if text.strip() and not wrong else {}
            except (ValueError, RecursionError):
                z.wrong, said = "its last line was not JSON", {}
            said = said if isinstance(said, dict) else {}
            if "keeps" in said:
                z.keeps = (said["keeps"] if isinstance(said["keeps"], str) else json.dumps(said["keeps"]))[:STATE]
            acts, z.came = said.get("acts"), []
            for x in (acts if isinstance(acts, list) else [])[:20]:
                if z.gone:
                    break
                z.came.append(self.thing_act(z, x)[:200])
            self.note("ran", number=z.n, by=z.by, wrong=z.wrong, did=z.came)

    # ------------------------------------------------------------------ night
    def season(self):
        return 1 + 0.45 * math.sin(2 * math.pi * self.day / 30)

    def leak(self):
        """Energy gets out of whatever holds it, as fast as that lets it."""
        for z in self.whole():
            for q in z.parts.values():
                if q.has[E]:
                    self.lose(q, E, int(q.has[E] * 0.15 * (100 - self.stuffs[q.stuff].has["keeps"]) / 100), "leaking")
        for p in self.living():
            self.lose(p, E, max(0, p.has[E] - KEEPS) // 10, "leaking")
        for g in self.loose.values():
            self.lose(g, E, g.has[E] // 5, "leaking")

    def end_day(self):
        self.unseal()
        self.run_things()
        self.leak()
        fade = (1 - self.dearer) ** self.day
        self.trouble = [t for t in self.trouble if t[2] > self.day]
        if self.rng.random() < 0.08:
            t = (self.rng.randrange(self.size), self.rng.randrange(self.size))
            self.trouble.append((t, 3, self.day + 8))
            self.note("drought", at=t)
        for at, s in self.springs.items():
            if "until" in s:  # it was sealed, and brings the same each day for as long as it lasts
                s["left"] += s["flow"] if self.day < s["until"] else 0
                continue
            bad = any(dist(at, t) <= r for t, r, _ in self.trouble)
            s["left"] = min(max(s["left"], 5000), s["left"] + round(s["flow"] * fade * self.season() * (0.1 if bad else 1)))
        self.day += 1
        for p in self.living():
            p.works, p.walked = WORKS, 0
            pages = math.ceil(len(p.memory) / PAGE)
            need = LIVE + PAGE_COST * pages
            if p.has[E] >= need:
                self.spend(p, need, "staying awake")
                if p.asleep:
                    self.note("woke", name=p.name, after=p.asleep)
                    p.news.append(f"You slept for {p.asleep} days.")
                p.awake, p.asleep = True, 0
                continue
            if not p.asleep:
                p.full = max(PAGE, len(p.memory))
                self.note("asleep", name=p.name)
            p.awake, p.asleep = False, p.asleep + 1
            p.memory = p.memory[: max(0, p.full - math.ceil(p.full * FADE * p.asleep))]
            if p.asleep >= round(1 / FADE):
                p.gone = "died"
                for t, n in list(p.has.items()):
                    self.pass_on(p, self.lie(p.at), t, n)
                for z in self.held_by(p):
                    z.carrier = None
                self.note("died", name=p.name)
        if self.day % 2:
            self.wants = {}
        self.audit()
        self.note("day", people={p.name: [p.at, p.awake, p.has[E]] for p in self.living()}, stored=sum(q.has[E] for z in self.whole() for q in z.parts.values()), things=len(self.whole()), deepest=max((k for c in self.columns.values() for k, x in enumerate(c) if x["left"] and all(not y["left"] for y in c[:k])), default=0))

    # ------------------------------------------------------------------ what a being is told and sees
    def marking(self):
        return f"""
- marks: hands can cut words into a thing in reach, or into {coin(LEAST)} of a stuff they hold, which is a thing of its own from then on. That is no piece of work, and takes {coin(TALK)} energy for up to {MARK} characters. A mark stays for as long as the thing does. Nobody can change it or take it away, and it can be seen whose hand cut it, and on which day. A thing has room for {MARKS}. Whoever has the thing in reach can read them.""" if getattr(self, "marks", False) else ""

    def sealing(self):
        return """
- Some springs are sealed. One opens when as much energy as it takes lies loose on it at nightfall. That energy is gone, and from the next morning on the spring brings its flow each day for 30 days, in lean times and droughts too, to be taken like any other. What is not taken stays in it.""" if hasattr(self, "sealed") else ""

    def rules(self):
        return f"""You are alive. Nobody runs this world, nobody will tell you what it is for, and there is no end at which anything is counted.

You want to go on. Energy is what keeps you here: without it you fall asleep, and what sleeps too long is gone for good. What "you" are, this one being, or those who come from you, or those you are bound to, is yours to find out. Nothing that these facts allow is forbidden. Nobody has a list of what can be made here.

ENERGY
- It springs up at some places, where hands can take up to 3.00 with one piece of work. Springs fill a little each day, less and less as the days go by. There are fat and lean times, about 30 days from one to the next, and droughts that strike a region for 8 days. There is also energy in the ground, and more of it further down; it comes up with what is cut there, and does not grow back.{self.sealing()}
- Each morning you use {coin(LIVE)} to be awake, and {coin(PAGE_COST)} for each {PAGE} characters of memory. Thinking takes more the longer you think. When it is not enough, you sleep. You have {WORKS} pieces of work a day, and each takes {coin(EFFORT)}. To cut, to join, to take a part off and to take from a spring is one piece each.
- Asleep, you lose a fifth of your memory each day, and after {round(1 / FADE)} days you are gone, and what you held lies on the ground. Anybody can give you energy while you sleep; if it is enough, you wake the next morning.
- Energy leaks out of whatever holds it. You keep {coin(KEEPS)} without loss, and a tenth of what is over that gets out each night. A fifth of what lies loose gets out. Out of a vessel up to 15 in 100 gets out, the less the better its stuff keeps.

STUFF
- Everything is made of stuff, the ground too. Every stuff has eight numbers from 0 to 100. hard: it cuts what is softer. tough: how little it wears. melts: the heat it stands. burns: the heat it gives. carries: how much of the energy that runs through it arrives. keeps: how little energy leaks out of it. moves: how much of the energy put into it becomes motion. minds: how long a text it can follow.
- The ground lies in layers, each harder than the one over it: {", ".join(str(n) for n in LAYERS)}. Bare hands cut the first. A layer lies open where those over it are dug out. Other regions have other stuffs.
- Up to four stuffs can be blended, {coin(LEAST)} in all or more. It takes a piece of work for 1.00 or more, and for less that much less of one. What comes of it depends on which they are, on their shares and on the heat{", always in the same way" if getattr(self, "steady", True) else ""}. It is a stuff like any other, and can be blended again.
- Any heat can be chosen, from 0 up to what the fire gives. With nothing to burn that is {OPEN_FIRE}. Fuel, a tenth of the blend's weight, adds to the {OPEN_FIRE} as much as its "burns", but no more than the "melts" of the vessel it burns in, or 10 with no vessel. So fuel that burns 40, in a vessel that melts at 30, gives up to {OPEN_FIRE + 30}.

THINGS
- A thing is 1 to {PARTS} parts, joined together. A part is some stuff in one of six shapes. What a thing does comes from its parts and from nothing else. Use wears them.
- edge: cuts what is softer than it, be it the ground, a part of a thing, or a being, whose energy then spills. Hands push it harder if a rod is joined to it, the more the tougher the rod.
- rod: when it is moved, it pushes its own thing along the ground, or pushes away something else.
- vessel: holds {HOLDS} times its own amount, of energy and stuff. When it is moved, it takes up or pours out.
- sheet: lies over the parts it is joined to. While it is shut, what is under it cannot be seen, reached or taken off, and neither can the sheet be taken off; it can be cut. It opens and shuts when it is moved. It has room for a text of 1 character for each 0.01 of it. A sheet of 2.00 lying on the ground makes the way over it easy. A sheet you carry holds off an edge that is no harder.
- thread: lets a thing send energy a tile further for each 1.00 of it, with a loss.
- lump: is only heavy. {coin(STANDS)} in lumps on one tile let nobody past.{self.marking()}
- You carry {coin(LIFT)} at most. Things in reach can be used, changed and carried off by anybody.

THINGS THAT ACT
- A text in Python 3 (standard library, no files, no network, 2 seconds, {CODE} characters at most) can be written on a part. A part that is no sheet follows its text, if that is no longer than 5 characters for each 1.00 of the part and each point of "minds". It runs once each night, for {coin(RUN)} out of the thing's vessels, unless the thing is carried. Whoever can reach a part can read its text and write another.
- Energy goes from a vessel, through the parts joined between, to a part whose stuff turns it into motion, and that part moves the parts it is joined to. A part gives at most 0.20 of push a night for each 0.01 of it, and hands give 100 with a piece of work. 1.00 of energy gives 500 if nothing is lost.
- In the code a dict named here is already there: here["day"], here["me"], here["at"], here["keeps"] (the text it kept), here["heard"] (what was said near it since last night; a thing hears words, and not who says them), here["came"] (what came of its acts last night), here["parts"] ({{"0": {{"stuff", "shape", "units", "has", "shut"}}}}), here["ground"] ({{"open", "hard", "left", "energy", "spring", "loose"}}), here["beings"] ({{"name", "at", "awake"}}), here["things"] ({{"name", "at"}}).
- The last line it prints is one JSON object, {{"keeps": text, "acts": [...]}}, with up to {STATE} characters to keep and up to 20 acts:
  {{"do": "drive", "by": part, "energy": n, ...}} moves a part. An edge: "on": "ground" or a name, "which": part. A rod: "on": [x, y] or a name. A sheet: "open": true or false. A vessel: "what", "units", and "from" or "to": "ground", a name, or a number for its own part.
  {{"do": "say", "text", "to"}}. {{"do": "blend", "in": vessel, "of", "heat", "fuel", "name"}} and {{"do": "join", "in": vessel, "parts", "joins", "name", "which": part, "text"}} work with what is in that vessel; to join takes a rod.

OTHERS
- You see {SEE} tiles far and hear {HEAR}. Hands reach {REACH} tiles. The world does nothing about any promise.
- A copy of you starts with your memory and what you give it, and is then its own being. Two who both choose it can become one."""

    def under(self, at):
        """What lies open at a place, and what lies loose there."""
        k, g = self.top(at), self.loose.get(at)
        loose = ", ".join(f"{coin(n)} {t}" for t, n in g.has.items() if n) if g else ""
        if k is None:
            return f"The ground under you is dug out to the bottom. Loose on it, to be taken: {loose or 'nothing'}."
        x = self.columns[at][k]
        return (f"The ground under you, layer {k}, is {x['stuff']} of hardness {LAYERS[k]}: {coin(x['left'])} of it" + (f", with {coin(x['energy'])} energy inside" if x["energy"] else "") + f", to be cut out. {x['stuff']}: {self.about(x['stuff'])}. Loose on it, to be taken: {loose or 'nothing'}.")

    def view(self, name):
        p = self.people[name]
        bits = [z for z in self.held_by(p) if getattr(z, "bit", False)]
        mine = [z for z in self.held_by(p) if z not in bits]
        L = [f"DAY {self.day}. You are {name}, at {p.at[0]},{p.at[1]} in a world of {self.size} by {self.size} tiles." + (f" You come from {p.parent}." if p.parent else "") + (f" {p.bound}" if getattr(p, "bound", "") else "")]
        L.append(f"You hold {coin(p.has[E])} energy. Pieces of work left today: {p.works:g}. You can go {FAR - p.walked:g} tiles today.")
        hold = sorted(((n, t) for t, n in p.has.items() if n and t != E), reverse=True)
        L += [f"You hold {coin(n)} {t}: {self.about(t)}" for n, t in hold[:30]]
        if hold[30:]:
            L.append("You also hold " + ", ".join(f"{coin(n)} {t}" for n, t in hold[30:]) + ".")
        if mine:
            L.append("You carry: " + " | ".join(f"{z.name} ({z.called}): {self.show(z)}{self.read(z)}" for z in mine[:6]))
        if bits:
            L.append("You carry marked bits: " + " | ".join(f"{z.name} ({z.called}).{self.read(z)}" for z in bits[-20:]) + (f" | and {len(bits) - 20} older ones" if len(bits) > 20 else ""))
        L.append(f"\nYOUR MEMORY ({len(p.memory)} characters{f', written on day {p.wrote}' if p.memory and p.wrote else ''})\n{p.memory or '(empty)'}")
        did = {}
        for d, t in p.past:
            if self.day - PAST <= d < self.day:
                did.setdefault(d, []).append(t)
        L.append(f"\nWHAT YOU DID AND WHAT YOU WERE GIVEN IN THE LAST {PAST} DAYS\n" + ("\n".join(f"Day {d}: " + " | ".join(v) for d, v in did.items()) or "Nothing."))
        got, p.news = p.news[-20:], []
        L.append("\nSINCE YOU LAST LOOKED\n" + ("\n".join(f"- {t}" for t in got) or "Nothing reached you."))
        L.append("\nIN SIGHT")
        L.append(self.under(p.at))
        near = sorted((a for a in self.springs if dist(a, p.at) <= SEE), key=lambda a: dist(a, p.at))
        L.append("Springs: " + ("; ".join(f"{coin(self.springs[a]['left'])} at {a[0]},{a[1]}" + (f" (brings {coin(self.springs[a]['flow'])} each day up to day {self.springs[a]['until']})" if self.springs[a].get("until", 0) >= self.day else "") for a in near[:10]) or "none") + ".")
        shut = sorted((a for a in getattr(self, "sealed", {}) if dist(a, p.at) <= SEE), key=lambda a: dist(a, p.at))
        if shut:
            L.append("Sealed springs: " + "; ".join(f"at {a[0]},{a[1]}, takes {coin(self.sealed[a]['takes'])} and then brings {coin(self.sealed[a]['flow'])} a day, {coin(self.loose[a].has[E] if a in self.loose else 0)} lies loose on it" for a in shut) + ".")
        holes = sorted((a for a, c in self.columns.items() if a != p.at and dist(a, p.at) <= SEE and not c[0]["left"]), key=lambda a: dist(a, p.at))
        if holes:
            L.append("Holes: " + "; ".join(f"at {a[0]},{a[1]} " + (f"down to layer {j}, {c['stuff']} of hardness {LAYERS[j]}" + (f", {coin(c['energy'])} energy inside it" if c["energy"] else "") if (j := self.top(a)) is not None and (c := self.columns[a][j]) else "to the bottom") for a in holes[:8]) + ".")
        others = sorted((q for q in self.living() if q is not p and dist(q.at, p.at) <= SEE), key=lambda q: dist(q.at, p.at))
        L.append("Beings: " + ("; ".join(f"{q.name} at {q.at[0]},{q.at[1]}" + (f", asleep for {q.asleep} days" if not q.awake else "") + (f", carries {', '.join(z.called for z in self.held_by(q, True)[:3])}" if self.held_by(q) else "") for q in others[:20]) or "none") + (f"; and {len(others) - 20} more" if len(others) > 20 else "") + ".")
        things = sorted((z for z in self.whole() if not z.carrier and dist(z.at, p.at) <= SEE), key=lambda z: (z.by != name, dist(z.at, p.at)))
        for z in things[:10]:
            L.append(f"{z.name} ({z.called}) at {z.at[0]},{z.at[1]}, by {z.by}: {self.show(z)}{self.read(z, dist(z.at, p.at) <= REACH)}" + (f' Last night: {(z.wrong or " / ".join(z.came))[:300]}' if (z.wrong or z.came) and z.by == name else ""))
        if len(things) > 10:
            L.append(f"And {len(things) - 10} more things.")
        lies = [f"{', '.join(f'{coin(n)} {t}' for t, n in g.has.items() if n)} at {a[0]},{a[1]}" for a, g in self.loose.items() if 0 < dist(a, p.at) <= SEE and any(g.has.values())]
        if lies:
            L.append("Loose elsewhere, to be taken by who stands there: " + "; ".join(lies[:8]) + ".")
        return "\n".join(L)
