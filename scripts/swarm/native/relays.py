"""The world of crews in which energy does not keep, and relays ask for matter from far apart.

On maps 1650 and 1751 building stopped after ten days while energy lay idle: what lay in a store was lost to nobody, and nothing was wanted that
could not be dug on the spot. Two things differ here, and both are facts of the ground:

  energy leaks   each night a part of what is held above a small amount is gone, wherever it lies. Matter keeps.
  relays         a few fixed places take in a mix of matter that is not found near them, once a day, and give energy to whoever completes it. What they take changes.

Besides, a machine that stands still says since when. That springs run dry sooner was tried and dropped: next to nothing came of it.
`dries` and `inflow` are still there for trials. Older worlds are as they were. The plan: docs/plans/agentic_economy_v2.md; the numbers and the free check: docs/plans/relays.md
"""

import math
import random
import re
from collections import Counter

from scripts.swarm.native.anything import BY_ITSELF
from scripts.swarm.native.crews import FILLS, SHIFT, SPRINGS, Crews, CrewsGround, Mover
from scripts.swarm.native.industry import FROM
from scripts.swarm.native.live import DAY
from scripts.swarm.native.sandbox import BODY, REACH, E, Ground, No, coin, dist, units

LEAK, KEPT, KEPT_BY = 0.03, 1000, 500  # the part that leaks in a night; what a being keeps without loss, and a machine for each 24.00 of its matter
DRIES, INFLOW = SPRINGS, FILLS  # as in the world of crews: how deep a store lies when its springs are dry; what would flow into all stores in a day if they were empty, for 50 beings
RELAYS, A_DAY, LASTS, FAR = 4, 1, (10, 10), 6  # relays for 50 beings; mixes that one uses up in a day; fewest and most days until it takes something else; what it takes raw lies further away than this many tiles
GIVES = (1600, 2400, 4800)  # energy for a mix with nothing in it that was made in fire, with one such thing, with two
MIXES = (("raw", "raw"), ("fired", "raw"), ("raw", "raw"), ("fired", "fired", "raw"))  # each relay goes through these, and no two begin with the same
AMOUNTS = (400, 400), (400, 300, 400)
WAITS = ("wait", "given", "stop")


class Relay:
    """Fixed to its place. It has no owner, no lock and no guard, and nothing that lies in it comes out again."""

    kind, guard, mail, gone, lock = "relay", 0, (), None, ""

    def __init__(self, n, at):
        self.n, self.name, self.at, self.has = n, f"relay {n}", at, Counter()
        self.need, self.reward, self.turn, self.until, self.done = {}, 0, -1, 0, 0
        self.brought = {}  # name -> Counter: who put in what of the mix that is not complete yet

    def lacks(self):
        return {t: k - self.has[t] for t, k in self.need.items() if self.has[t] < k}

    def plain(self):
        return {"id": self.n, "x": self.at[0], "y": self.at[1], "need": dict(self.need), "store": {t: k for t, k in self.has.items() if k}, "reward": self.reward, "rotates_day": self.until}


class Still(Mover):
    still, busy, leaked = None, False, 0  # (day, hour) since which it has done nothing; whether it did something in this hour; what leaked out of it last night


def mix(what):
    return " and ".join(f"{coin(k)} {t}" for t, k in what.items())


class Relayed:
    """To be put before a world of crews."""

    works, dries, inflow = Still, DRIES, INFLOW
    leaks, kept, kept_by = LEAK, KEPT, KEPT_BY
    a_day, many, gives, lasts = A_DAY, RELAYS, GIVES, LASTS

    def __init__(self, *a, **k):
        self.relays = {}
        super().__init__(*a, **({"fills": self.inflow} | k))
        self.found()

    # ------------------------------------------------------------------ the relays
    def found(self):
        """They stand as far apart as chance allows, on ground where there is nothing else. The ground itself is that of the older world of the same seed."""
        n, rng = round(self.many * len(self.people) / 50) or min(1, self.many), random.Random(f"{self.seed}:relays")
        taken = {*self.sites, *(tuple(z.at) for z in self.programs.values())}
        free = [(x, y) for x in range(1, self.size - 1) for y in range(1, self.size - 1) if (x, y) not in taken]
        sets = [rng.sample(free, n) for _ in range(300)]
        for i, at in enumerate(max(sets, key=lambda c: min((dist(a, b) for j, a in enumerate(c) for b in c[:j]), default=0)), 1):
            self.relays[i] = Relay(i, at)
            self.turn(self.relays[i], self.day)

    def turn(self, r, day):
        """From this day on it takes another mix. What it has no use for any more, it lays on the ground."""
        r.turn += 1
        rng = random.Random(f"{self.seed}:relay {r.n}:{r.turn}")
        way = {m: min((dist(a, r.at) for a, s in self.sites.items() if s["what"] == m), default=self.size) for m in self.raws}
        far = [m for m in self.raws if way[m] > FAR]
        if len(far) < 2:
            far = sorted(self.raws, key=lambda m: -way[m])[:2]
        kinds = MIXES[(r.n + r.turn - 1) % len(MIXES)]
        raw, fired = rng.sample(far, 2), rng.sample(list(FROM.values()), 2)
        r.need = dict(zip([(raw if k == "raw" else fired).pop() for k in kinds], AMOUNTS[len(kinds) - 2], strict=True))
        r.reward = self.gives[kinds.count("fired")]
        r.until = day + rng.randint(*self.lasts)
        for t, k in list(r.has.items()):
            over = k - r.need.get(t, 0)
            if over > 0:
                self.pass_on(r, self.ground.setdefault(r.at, Ground(r.at)), t, over)
                for got in reversed(r.brought.values()):  # what came last goes first
                    out = min(over, got[t])
                    got[t] -= out
                    over -= out
        r.brought = {who: +got for who, got in r.brought.items() if +got}

    def relay(self, name):
        """The relay that is meant, or None."""
        m = re.fullmatch(r"(?:the\s+)?relay\s*#?\s*(\d+)", " ".join(str(name or "").lower().split()))
        return self.relays.get(int(m[1])) if m else None

    def put_into(self, p, r, what, n):
        """As much of n as the mix still lacks."""
        if dist(p.at, r.at) > REACH:
            raise No(f"{r.name} is {dist(p.at, r.at)} tiles away")
        if r.done >= self.a_day:
            raise No(f"{r.name} has used up {'its mix' if self.a_day == 1 else 'all its mixes'} for today and takes nothing before tomorrow")
        lacks = r.lacks()
        if what not in lacks:
            raise No(f"{r.name} takes {mix(r.need)}" + (f", and of that it has all the {what}; it lacks {mix(lacks)}" if what in r.need else f", and no {what}"))
        n = min(n, lacks[what])
        self.pass_on(p, r, what, n)
        r.brought.setdefault(p.name, Counter())[what] += n
        return n

    def completed(self, p, r):
        """When nothing is lacking any more, the mix is gone and the energy is with p, who put in the last of it."""
        if r.lacks():
            return 0
        for t, k in r.need.items():
            r.has[t] -= k
            self.used[t] += k
        self.bring(p, E, r.reward)
        r.done += 1
        self.note("relay", id=r.n, at=list(r.at), by=p.name, need=dict(r.need), reward=r.reward, brought={who: dict(got) for who, got in r.brought.items()})
        r.brought = {}
        return r.reward

    # ------------------------------------------------------------------ giving something to one
    def do_give(self, p, x):
        r = self.relay(x.get("to"))
        if r is None:
            return super().do_give(p, x)
        what, n = self.key(x["what"]), units(x["units"])
        if p.has[what] < n:
            raise No(f"there is only {coin(p.has[what])} {what} to give")
        k = self.put_into(p, r, what, n)
        self.note("give", by=p.name, to=r.name, what=what, units=k, text="")
        said = f"{r.name.capitalize()} took {coin(k)} {what}" + (f", and no more; {coin(n - k)} stays with you" if k < n else "") + "."
        got, reward = self.completed(p, r), r.reward
        return said + (f" That completed the mix, and you got {coin(got)} energy." if got else f" It still lacks {mix(r.lacks())} for {coin(reward)} energy.")

    def hand(self, p, n, what, whose):
        r = self.relay(whose)
        if r is None:
            return super().hand(p, n, what, whose)
        put, why = False, No("it holds nothing that the relay takes")
        for t in [what] if what else [t for t in r.need if p.has[t]]:
            try:
                if not p.has[t]:
                    raise No(f"there is no {t}")
                k = self.put_into(p, r, t, p.has[t] if n is None else min(n, p.has[t]))
            except No as e:
                why = e
                continue
            put = True
            self.count_up("give", p, (r.name, t), units=k)
            got = self.completed(p, r)
            if got:
                p.did = getattr(p, "did", None) or Counter()
                p.did["relay", "units", r.name, E] += got
                break
        if not put:
            raise why

    # ------------------------------------------------------------------ nothing else can be done with one
    def named(self, p, name):
        return self.relay(name) or super().named(p, name)

    def find(self, p, name, near=REACH):
        r = self.relay(name)
        if r:
            raise No(f"{r.name} is neither a being nor a machine: what it takes can be given to it, and nothing else")
        return super().find(p, name, near)

    def fetch(self, p, n, what, whose):
        if self.relay(whose):
            raise No("what lies in a relay does not come out again")
        return super().fetch(p, n, what, whose)

    def do_take(self, p, x):
        if self.relay(x.get("to")):
            raise No("what lies in a relay does not come out again")
        return super().do_take(p, x)

    def do_move(self, p, x):
        r = self.relay(x.get("to"))
        return super().do_move(p, {**x, "to": f"{r.at[0]} {r.at[1]}"} if r else x)

    def holders(self):
        return [*super().holders(), *self.relays.values()]

    # ------------------------------------------------------------------ the night
    def run_programs(self):
        super().run_programs()
        self.leak()
        for r in self.relays.values():
            r.done = 0
            if self.day + 1 >= r.until:
                self.turn(r, self.day + 1)

    def leak(self):
        """A part of all energy above what keeps is gone. What lies on the ground has nothing that keeps it."""
        lost = {"beings": 0, "machines": 0, "ground": 0}
        for kind, some, keeps in (
            ("beings", self.living(), lambda p: self.kept),
            ("machines", [z for z in self.programs.values() if not z.gone], lambda z: round(self.kept_by * z.mass() / BODY)),
            ("ground", self.ground.values(), lambda g: 0),
        ):
            for h in some:
                n = math.floor(max(0, h.has[E] - keeps(h)) * self.leaks + 1e-9)
                h.leaked = n
                h.has[E] -= n
                lost[kind] += n
                if n and kind == "beings":
                    self.tell(h, f"In the night {coin(n)} of your energy leaked away: you held more than {coin(self.kept)}.")
        self.used[E] += sum(lost.values())
        self.uses["leaking"] += sum(lost.values())
        self.note("leak", **lost)

    def note(self, kind, **more):
        if kind == "day":  # how the relays stand on the morning
            more["relays"] = [r.plain() for r in self.relays.values()]
        super().note(kind, **more)

    # ------------------------------------------------------------------ machines that stand still
    def count_up(self, kind, p, key, **more):
        p.busy = True
        super().count_up(kind, p, key, **more)

    def an_hour(self, p):
        if p.kind == "being":
            return super().an_hour(p)
        p.busy, before = False, (p.at, p.pace)
        super().an_hour(p)
        if p.busy or (p.at, p.pace) != before:
            p.still = None
        elif p.still is None:
            p.still = (self.day, self.clock)

    def stood(self, z):
        """Since when it has done nothing, if that is a while and it is a machine that could do something by itself or has orders."""
        if not z.still or not (z.orders or any(z.does.get(k) for k in BY_ITSELF)):
            return ""
        day, hour = z.still
        if (self.day - day) * DAY + self.hour - hour < SHIFT:
            return ""
        s = z.orders[z.step] if z.orders else ("work",)
        return f"; it has stood still since hour {hour} of day {day}" + (", and does no work while it waits" if (s[2] if s[0] == "if" else s)[0] in WAITS else "")

    def report(self, p, z):
        return super().report(p, z) + self.stood(z) + (f"; {coin(z.leaked)} of its energy leaked away last night" if z.leaked else "")

    # ------------------------------------------------------------------ what is seen
    def about_relay(self, p, r):
        text = f"{r.name} at {r.at[0]},{r.at[1]}, {dist(p.at, r.at)} tiles from you, takes {mix(r.need)} and gives {coin(r.reward)} energy"
        text += f", until day {r.until}, when it begins to take something else; "
        if r.done >= self.a_day:
            return text + "it has done so today and takes nothing before tomorrow"
        return text + f"in it now: {mix({t: k for t, k in r.has.items() if k}) or 'nothing'}"

    def view(self, name):
        p, text = self.people[name], super().view(name)
        i = text.index("\n\nSINCE YOU LAST LOOKED\n")
        return text[:i] + "\n\nRELAYS\n" + "\n".join(f"- {self.about_relay(p, r)}" for r in self.relays.values()) + text[i:] if self.relays else text

    def glance(self, name):
        now = lambda r: f"{r.name} " + ("takes nothing before tomorrow" if r.done >= self.a_day else f"lacks {mix(r.lacks())}")
        return super().glance(name) + ("\nRelays: " + "; ".join(now(r) for r in self.relays.values()) + "." if self.relays else "")

    # ------------------------------------------------------------------ what is told
    def rules(self):
        """Facts only, as before."""
        text = super().rules()
        part = {0.03: "three parts in a hundred", 0.05: "a twentieth", 0.08: "eight parts in a hundred"}.get(self.leaks, f"{100 * self.leaks:g} parts in a hundred")
        n = {1: "one place", 2: "two places", 3: "three places", 4: "four places"}.get(len(self.relays), f"{len(self.relays)} places")
        often = "once a day" if self.a_day == 1 else f"up to {self.a_day} times a day"
        relays = f"""RELAYS
- At {n} on the map stand{"s" * (len(self.relays) == 1)} {"an old relay" if len(self.relays) == 1 else "old relays"}. Each names the mix of matter it takes in and the energy it gives back, and that can be read from anywhere. Whenever a delivery completes that mix in a relay's store, it uses the mix up and gives the energy straight to whoever completed it, a being or a machine. It does so {often}, and after that takes nothing until the next morning.
- A relay takes no more of anything than its mix still lacks, and what lies in it does not come out again. From time to time, what it takes changes; what it has no use for then, it lays on the ground. Nobody can move, lock or break one.

"""
        for old, new in (
            ("What is used is gone.\n", f"What is used is gone.\n- Energy does not keep: each night {part} of what you hold above {coin(self.kept)} leaks away into the air, of what a machine holds above {coin(self.kept_by)} for each {coin(BODY)} of matter in it, and of all that lies on the ground. Matter does not leak.\n"),
            ("or to a being or a program by name;", "or to a being, a program or a relay by name;"),
            ('to a program, to "ground", or to "giver"', 'to a program, to a relay, to "ground", or to "giver"'),
            ("An hour of way, work, building or waiting takes an hour;", "An hour of way, work, building or waiting takes an hour, and a body that waits does no work;"),
            ("and what goes wrong. So does your own body.", "since when it has stood still, and what goes wrong. So does your own body, but for the standing still."),
            ("ORDERS\n", relays + "ORDERS\n"),
        ):
            if old == "ORDERS\n" and not self.relays:
                continue
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def how(self, text):
        text = super().how(text)
        for old, new in (('- give: "to" a being, a program or "ground";', '- give: "to" a being, a program, a relay like "relay 2", or "ground";'), ('"to" is like "3 5", up to', '"to" is like "3 5", or "relay 2", up to')):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text


class RelaysGround(Relayed, CrewsGround):
    """For the free check: the same ground, machines and relays, without what is said and written."""


class Relays(Relayed, Crews):
    """For models."""
