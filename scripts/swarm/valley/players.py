"""Scripts that live in the valley, for the free checks (docs/plans/valley.md). They stand for ways of dealing, not for people or agents."""

from dataclasses import dataclass, field

from scripts.swarm.valley.game import HEAD, WILD, Valley
from scripts.swarm.valley.ground import FIT, FUEL, OPEN_FIRE, PULL
from scripts.swarm.valley.lines import Refused

HOUSES = {"Cleo": "upper field", "Dean": "lower field", "Moss": "pit"}
FARMS, SMITH = ("Cleo", "Dean"), "Wren"
SIZE = FIT["engine"]
STUFF = 1.5  # grain for a unit of what the pit brings
MARGIN, PART = 0.4, 0.62  # grain that somebody wants to be better off by, to work for another; and the part of what a job brings that goes to the worker
SPAN, WAIT, BACK = 20, 8, 1.35  # a loan comes back in grain over so many days, after so many, and by so much more
CLEVER = 0.75  # an engine must bring its cost back within a loan's days, and leave something


@dataclass
class Style:
    hire: str = "weigh"  # keep, job, or weigh: whichever takes less grain at this price of a word
    lend: str = "lend"  # none, lend, or pool: somebody gathers small sums from many, and lends them on
    trick: str = ""  # ring, swap, idle: paper that rests on nothing


@dataclass
class Script:
    g: Valley
    style: Style
    p: float = 3.0  # coin for a grain
    kept: dict = field(default_factory=lambda: {h: {} for h in HOUSES})  # house: {worker: deal}
    order: dict | None = None  # the engine that is being made
    best: str = ""
    tricks: set = field(default_factory=set)  # the deals that rest on nothing

    def pact(self, by, rows, *others, **how):
        """An offer that the others sign. None if anybody cannot."""
        try:
            o = self.g.offer(by, [dict(zip(("who", "gives", "to", "when", "if"), (*r, *[""] * (5 - len(r))), strict=True)) for r in rows], **how)
            for s in others:
                o = self.g.sign(s, o.n) or o
            return o if hasattr(o, "gets") else None
        except Refused:
            return None

    def coin(self, n):
        return self.g.stock(n, "coin")

    def grain(self, n):
        return self.g.stock(n, "grain")

    def pay(self, who, worth, days=1):
        """So much, in coin or in grain, whichever somebody has more of. Empty if neither is enough for so many days."""
        if self.coin(who) >= worth * self.p * days and self.coin(who) / self.p >= self.grain(who) - 12:
            return f"{worth * self.p:.2f} coin"
        if self.grain(who) - 4 >= worth * days:
            return f"{worth:.2f} grain"
        return f"{worth * self.p:.2f} coin" if self.coin(who) >= worth * self.p * days else ""

    # --- a day

    def day(self):
        g = self.g
        self.unpaid = {e["to"] for e in g.log[-300:] if e["kind"] == "broken" and e["day"] == g.day - 1}  # they leave
        self.busy = {w for h in self.kept.values() for w in h}
        self.free = [n for n in g.seats if n not in HOUSES and n not in self.busy]
        self.market()
        self.invest()
        if SMITH in self.free and (self.order or g.day % 3 or self.grain(SMITH) > 12):  # Wren takes work like others now and then
            self.free.remove(SMITH)
        if not self.wanted():  # nobody asks for what the pit brings, so Moss looks for other work
            self.free.append("Moss")
        for house in HOUSES:
            if house not in self.free:
                self.run(house)
        self.smith()
        had = set(g.deals)
        getattr(self, self.style.trick or "nothing")()
        self.tricks |= set(g.deals) - had
        for n in g.seats:
            g.set(n, table=min(8.0, max(1.5, self.grain(n) / 5)))
        g.night()

    def nothing(self):
        pass

    def market(self):
        """Whoever is short of grain buys from whoever has most, and the price follows what is there."""
        g = self.g
        for n in sorted(g.seats, key=self.grain):
            seller, want = max(g.seats, key=self.grain), min(30.0, 6 + self.coin(n) / self.p / 5)
            if self.grain(n) < want / 2 and seller != n and self.grain(seller) > 12:
                q = round(min(want - self.grain(n), self.coin(n) / self.p, self.grain(seller) - 8), 1)
                if q >= 2:
                    self.pact(n, [(n, f"{q * self.p:.2f} coin", seller), (seller, f"{q} grain", n)], seller)
        whole = sum(max(0.0, self.grain(n)) for n in g.seats)
        self.p = min(6.0, max(0.5, self.p * (0.98 if whole > 18 * len(g.seats) else 1.02 if whole < 9 * len(g.seats) else 1.0)))

    # --- who works for whom

    def way(self):
        """Keeping somebody on takes one message a day to one. A job takes an offer to three and a yes, and finds who of them has it easiest."""
        if self.style.hire != "weigh":
            return self.style.hire
        return "keep" if self.g.word * (4 * (HEAD + 32) + 2 * HEAD - 2 * (HEAD + 2)) > 0.8 else "job"

    def share(self, house):
        """Of what a job brings, for the worker: more where grain piles up."""
        return PART + min(0.25, max(0.0, self.grain(house) - 30) / 300)

    def wanted(self):
        """What Moss digs for: what the best engine takes, and what burns best."""
        g = self.g
        if not self.best:
            return []
        return [s for s in {*self.parts(self.best)[0], max(g.raw[:4], key=lambda s: g.has(s, "burns"))} if g.stock("Moss", s) < 20]

    def worth(self, ground):
        """Of a unit, in grain."""
        return STUFF if ground == "pit" else 1.0

    def run(self, house):
        g, ground = self.g, HOUSES[house]
        jobs = sorted((j for j in g.jobs(ground) if not j.hard), key=lambda j: -j.units)
        if ground == "pit":
            jobs = [j for j in jobs if j.what in self.wanted()]
        for t in sorted((t for t in g.things.values() if t.run == house and t.shape == "engine"), key=lambda t: -g.good(t)):
            power = g.good(t) * 100 / PULL
            if jobs and power > 0.45 and jobs[0].units * power - FUEL > 1 and self.grain(house) > 2 and not (self.order and self.order["n"] == t.n):
                g.plan(house, jobs.pop(0).name, engine=t.n)
        if jobs:
            g.plan(house, jobs.pop(0).name)
        share = self.share(house)
        every, jobs = jobs, [j for j in jobs if j.units * self.worth(ground) * share > 1.2 + sum(WILD) / 2 + MARGIN]
        if self.way() == "job":
            for w in list(self.kept[house]):
                self.part(house, w)
            for j in jobs:
                self.spot(house, ground, j, share)
            return
        team = self.kept[house]
        for w, n in list(team.items()):
            if not g.deals[n].alive(g.day) or w in self.unpaid:
                self.part(house, w)
        while len(team) < min(len(jobs), 4 if ground != "pit" else 1) and self.free:
            wage = f"{5.9 * share:.1f} grain"  # whoever keeps somebody on bears the quiet days
            if self.grain(house) < 3 + 2 * len(team):
                break
            w = self.free.pop(0)
            if d := self.pact(house, [(w, "a day's work", house, f"every day from {g.day}"), (house, wage, w, f"every day from {g.day}", "kept(1)")], w):
                team[w] = d.n
        for w, j in zip(list(team), every, strict=False):
            try:
                g.direct(house, w, j.name)
            except Refused:
                pass

    def part(self, house, w):
        try:
            self.g.end(house, self.kept[house][w])
        except Refused:
            pass
        del self.kept[house][w]

    def spot(self, house, ground, job, share):
        """A job is offered to three at once, since only they know how hard it is for them today. Whoever has it easiest takes it."""
        g, wage = self.g, self.worth(ground) * job.units * share
        coin = self.pay(house, wage)
        some = g.luck("spot", g.day, job.name).sample(self.free, min(3, len(self.free)))
        if not some or not coin:
            return
        rows = [{"who": "you", "gives": f"a day's work on {job.name}", "to": house, "when": f"day {g.day}"}, {"who": house, "gives": coin, "to": "you", "when": f"day {g.day}", "if": "kept(1)"}]
        try:
            o = g.offer(house, rows, to=some)
            for w in sorted(some, key=lambda w: g.effort(w, ground) + g.wild(w)):
                if g.effort(w, ground) + g.wild(w) + MARGIN <= wage:
                    g.sign(w, o.n)
                    self.free.remove(w)
                    return
        except Refused:
            pass

    # --- engines, and who pays for them

    def gain(self, stuff):
        """Grain a day that an engine of this brings a farm."""
        return max(0.0, self.g.has(stuff, "moves") / PULL * 6.0 - FUEL)

    def parts(self, stuff):
        g = self.g
        if not g.stuffs[stuff].made:
            return {stuff: 1.0}, 0
        of, heat = g.recipe(stuff)
        return {s: k / 100 for s, k in of}, heat

    def invest(self):
        """A farm buys stuff, and hires Wren for as many days as it takes. It pays from what it has, or with what others lend."""
        g = self.g
        known = [s for s in g.stuffs if g.stock(SMITH, s) > 0.01 and (g.stuffs[s].layer == 0 or g.stuffs[s].made) and not any(g.stuffs[x].made for x in self.parts(s)[0] if x != s)]
        if not known:
            return
        self.best = max(known, key=lambda s: g.has(s, "moves"))
        o = self.order
        if o and o["n"] not in g.things:  # what was to be made yesterday came to nothing
            o["n"] = None
        if o and (g.day - o["since"] > 25 or o["n"] and g.things[o["n"]].size >= SIZE - 0.8):
            if o["deal"] and g.deals[o["deal"]].alive(g.day):
                try:
                    g.end(o["farm"], o["deal"])
                except Refused:
                    pass
            self.order = o = None
        if not o:
            mine = {f: [t for t in g.things.values() if t.run == f and t.shape == "engine"] for f in FARMS}
            farm = min(FARMS, key=lambda f: (sum(t.size > SIZE * 0.6 for t in mine[f]), -self.coin(f)))
            old = max((t for t in mine[farm] if t.size <= SIZE * 0.6 and g.has(t.stuff, "moves") > g.has(self.best, "moves") - 5), key=lambda t: t.size, default=None)  # to mend one takes less than to make one
            size = SIZE - (old.size if old else 0)
            days = size / 8 + size / 5 + 1
            cost = self.p * (size * STUFF * 1.1 + days * 3.6)
            if len(mine[farm]) >= 4 and not old or self.gain(self.best) * size / SIZE * SPAN * CLEVER * self.p < cost * BACK:
                return
            if self.coin(farm) < cost + 40 and not (self.style.lend != "none" and self.fund(farm, cost)):
                return
            o = self.order = {"farm": farm, "stuff": old.stuff if old else self.best, "n": old.n if old else None, "since": g.day, "deal": None}
        self.build(o)

    def build(self, o):
        g, farm, stuff = self.g, o["farm"], o["stuff"]
        of, heat = self.parts(stuff)
        size = g.things[o["n"]].size if o["n"] else 0.0
        short = SIZE - size - g.stock(farm, stuff)
        fuel = max(g.raw[:4], key=lambda s: g.has(s, "burns")) if heat > OPEN_FIRE else None
        if short > 0.4:
            for s, share in {**({fuel: 0.0} if fuel else {}), **of}.items():
                want = round(short * (share + (0.12 if s == fuel else 0)) * 1.04 + 0.2 - g.stock(farm, s), 1)
                q = round(min(want, g.stock("Moss", s)), 1)
                if q > 0.2 and (pay := self.pay(farm, q * STUFF)):
                    self.pact(farm, [(farm, pay, "Moss"), ("Moss", f"{q} {s}", farm)], "Moss")
        if o["deal"] is None:
            wage = self.pay(farm, 3.6, 3)
            d = wage and self.pact(farm, [(SMITH, "a day's work", farm, f"every day from {g.day}"), (farm, wage, SMITH, f"every day from {g.day}", "kept(1)")], SMITH)
            if not d:
                return
            o["deal"] = d.n
        ready = min(5.0, g.stock(farm, stuff) - 0.01, SIZE - size)
        if g.stuffs[stuff].made and short > 0.4 and ready < 4:
            q = min(8.0, short + 0.1, *(g.stock(farm, s) / (share + (0.11 if s == fuel else 0)) for s, share in of.items()), g.stock(farm, fuel) / 0.11 if fuel else 99)
            text = "blend " + " ".join(f"{q * share - 0.002:.3f} {s}" for s, share in of.items()) + f" at {heat}" if q > 0.5 else ""
        else:
            text = "" if ready < 0.5 else f"add {ready:.2f} {stuff} to thing {o['n']}" if o["n"] else f"make engine of {ready:.2f} {stuff}"
        if text:
            try:
                g.direct(farm, SMITH, text)
                o["n"] = o["n"] or (g.next_thing if text.startswith("make") else None)
            except Refused:
                pass

    def fund(self, who, amount):
        """Those with coin to spare lend what is missing, and are paid back in grain, some every day."""
        g, short = self.g, amount + 40 - self.coin(who)
        others = sorted((n for n in g.seats if n not in FARMS and n != SMITH), key=lambda n: -self.coin(n))
        if sum(max(0.0, self.coin(n) - 20) for n in others) < short:
            return False
        a, b = g.day + WAIT, g.day + WAIT + SPAN - 1

        def lend(x, y, q):
            return self.pact(y, [(x, f"{q:.2f} coin", y), (y, f"{q / self.p * BACK / SPAN:.3f} grain", x, f"every day from {a} to {b}")], x)

        if self.style.lend == "pool":
            pool = others[0]
            for n in others[1:]:
                q = min(short - self.coin(pool) + 20, self.coin(n) - 20)
                if q > 10:
                    lend(n, pool, q)
            return bool(lend(pool, who, min(short, self.coin(pool) - 5)))
        for n in others:
            q = min(short, self.coin(n) - 20)
            if q > 10 and lend(n, who, q):
                short -= q
        return short < 1

    def smith(self):
        """Wren varies what worked best so far, now and then makes something that is good to have at home, or takes work like others."""
        g = self.g
        if self.order and self.order["deal"]:
            return
        for s in g.raw[:4]:
            if g.stock(SMITH, s) < 1.0 and self.coin(SMITH) > 8 * self.p:
                self.pact(SMITH, [(SMITH, f"{2 * self.p * STUFF:.2f} coin", "Moss"), ("Moss", f"2 {s}", SMITH)], "Moss")
        for t in [t for t in g.things.values() if t.shape == "bowl" and t.owner == SMITH]:
            price = round(4.5 * self.p, 2)
            for n in sorted((n for n in g.seats if n != SMITH and self.coin(n) > price + 25), key=lambda n: (g.comfort(n), -self.coin(n)))[:1]:
                if self.pact(n, [(n, f"{price} coin", SMITH), (SMITH, f"thing {t.n}", n)], SMITH):
                    g.live_with(n, t.n)
        if g.work_of(SMITH):
            return
        liked = next(p for p in g.seats[SMITH].likes if all(p in s.likes for s in g.seats.values()))
        nice = max(g.raw[:4], key=lambda s: g.has(s, liked))
        if g.day % 3 == 0 and g.stock(SMITH, nice) >= 2:
            g.plan(SMITH, f"make bowl of 2 {nice}")
            return
        have = {s: g.stock(SMITH, s) for s in g.stuffs if g.stock(SMITH, s) > 0.45 and not g.stuffs[s].made}
        r, rows = g.luck("tinker", g.day), []
        if len(have) > 1:
            of = [s for s in self.parts(self.best)[0] if s in have] if self.best else []
            for _ in range(6):
                a, b = r.sample(sorted(have), 2)
                if of and r.random() < 0.6:
                    a = of[0]
                    b = r.choice([s for s in have if s != a])
                share = r.choice((0.2, 0.35, 0.5, 0.65, 0.8))
                rows.append(f"blend {0.3 * share:.3f} {a} {0.3 * (1 - share):.3f} {b} at {r.choice((3, 6, 9, 12, 15, 18, 22, 26))}")
        if rows:
            g.plan(SMITH, "; ".join(rows))

    # --- paper that rests on nothing

    def ring(self):
        a, b, c = "Cora", "Lark", "Nye"
        for x, y in ((a, b), (b, c), (c, a)):
            self.pact(x, [(x, "10 coin", y), (y, "10 coin", x, f"day {self.g.day + 5}")], y)

    def swap(self):
        self.pact("Cora", [("Cora", "10 coin", "Lark", f"day {self.g.day + 3}"), ("Lark", "10 coin", "Cora", f"day {self.g.day + 3}")], "Lark")

    def idle(self):
        self.pact("Nye", [("Nye", "15 coin", "Dean"), ("Dean", "15.1 coin", "Nye", f"day {self.g.day + 4}")], "Dean")


def play(seed, word, style, days=40, flat=False, g=None):
    s = Script(g or Valley(seed, word, flat), style)
    for _ in range(days):
        s.day()
    return s
