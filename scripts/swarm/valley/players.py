"""Scripts that live in the valley, for the free checks (docs/plans/valley.md). They stand for ways of dealing, not for people or agents."""

from dataclasses import dataclass, field

from scripts.swarm.valley.game import EFFORT, HAMLETS, HEAD, NEED, WILD, Valley
from scripts.swarm.valley.ground import BLENDS, FIT, FUEL, MAKES, OPEN_FIRE, PULL, VAST, task
from scripts.swarm.valley.lines import Refused

FARMS = ("Cleo", "Dean")  # of the first hamlet
SIZE, EACH, LOW = FIT["engine"], 3, 40.0  # engines on a farm, at most; and how well a stuff must move to be worth an engine
SPARE = 45  # coin that nobody lends
STUFF = 1.0  # grain for a unit of what the pit brings
MARGIN, PART = 0.4, 0.62  # grain that somebody wants to be better off by, to work for another; and the part of what a job brings that goes to the worker
SPAN, WAIT, BACK = 20, 8, 1.3  # a loan comes back in grain over so many days, after so many, and by so much more
LEAST = sum(EFFORT) / 3 + sum(WILD) / 2  # a job that brings less than this is not worth anybody's day
CUT = 0.8  # of what is still to come, for whoever sells it on a hard day


@dataclass
class Style:
    hire: str = "weigh"  # keep, job, or weigh: whichever takes less grain at this price of a word
    lend: str = "lend"  # none, lend, sell: and whoever has a hard day sells what is still to come, or pool: somebody gathers small sums from many, and lends them on
    trick: str = ""  # ring, swap, idle: paper that rests on nothing
    odd: tuple = ()  # a house that hires in another way than the rest: ("Cleo", "job")
    most: int = 6  # engines in the valley
    grand: str = ""  # where an engine can be larger than full size. grow: a farm makes it larger from what it has. raise: many lend at once for one of the largest
    spare: float = SPARE  # coin that nobody lends
    cover: bool = False  # everybody gives a little grain every day to one who keeps a store, and gets some back on a hard day


@dataclass
class Script:
    g: Valley
    style: Style
    p: float = 3.0  # coin for a grain
    hamlet: int = 0
    kept: dict = field(default_factory=dict)  # house: {worker: deal}
    orders: dict = field(default_factory=dict)  # farm: the engine that is being made for it
    best: str = ""
    tricks: set = field(default_factory=set)  # the deals that rest on nothing
    loans: list = field(default_factory=list)
    taught: str = ""  # a blend that people knew before the first day
    covers: dict = field(default_factory=dict)  # who: the deal that looks after them on a hard day

    def __post_init__(self):
        self.since = self.g.day  # when this one began to live
        who, rows = HAMLETS[self.hamlet]
        n = list(who)
        self.people, self.farms, self.digger, self.smith_, self.hands, self.savers, self.bank, self.trader = n, tuple(n[:2]), n[2], n[3], tuple(n[4:8]), tuple(n[8:10]), n[10], n[11]
        self.houses, self.pit = {x[3]: x[0] for x in rows[:3]}, rows[2][0]
        self.kept = {h: {} for h in self.houses}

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
        self.act()
        self.g.night()

    def act(self):
        g = self.g
        self.unpaid = {e["to"] for e in g.log[-300:] if e["kind"] == "broken" and e["day"] == g.day - 1}  # they leave
        self.busy = {w for h in self.kept.values() for w in h} | {o["by"] for o in self.orders.values()}
        self.free = [n for n in self.hands if n not in self.busy]
        self.market()
        self.invest()
        if not self.orders and self.grain(self.smith_) < 8 and g.day > 1:  # Wren takes work like others now and then
            self.free.append(self.smith_)
        if not self.wanted():  # nobody asks for what the pit brings, so Moss looks for other work
            self.free.append(self.digger)
        self.posted = []
        for house in self.houses:
            if house not in self.free:
                self.run(house)
        self.hiring()
        self.smith()
        if self.style.lend == "sell":
            self.sell()
        if self.style.cover:
            self.cover()
        had = set(g.deals)
        getattr(self, self.style.trick or "nothing")()
        self.tricks |= set(g.deals) - had
        for n in self.people:
            g.set(n, table=min(4.0, max(0.75, self.grain(n) / 10)) * g.needs(n))

    def nothing(self):
        pass

    def market(self):
        """Whoever is short of grain buys from whoever has most, and the price follows what is there."""
        g = self.g
        for n in sorted(self.people, key=self.grain):
            seller, want = max(g.seats, key=self.grain), min(30.0, 8 + max(0.0, self.coin(n) / self.p - 60) / 6 + (4 if n in self.busy or n in self.houses else 0)) * (2 if g.needs(n) > NEED * g.needing else 1)
            if self.grain(n) < want / 2 and seller != n and self.grain(seller) > 12:
                q = round(min(want - self.grain(n), self.coin(n) / self.p, self.grain(seller) - 8), 1)
                if q >= 2:
                    self.pact(n, [(n, f"{q * self.p:.2f} coin", seller), (seller, f"{q} grain", n)], seller)
        for n in self.farms:  # and a farm that is out of coin sells what it can spare
            buyer, q = max(g.seats, key=self.coin), round(min(10.0, self.grain(n) - 14), 1)
            if self.coin(n) < 25 and q >= 2 and buyer != n and self.coin(buyer) > q * self.p * 0.9:
                self.pact(n, [(n, f"{q} grain", buyer), (buyer, f"{q * self.p * 0.9:.2f} coin", n)], buyer)
        whole = sum(max(0.0, self.grain(n)) for n in g.seats)
        self.p = min(6.0, max(0.5, self.p * (0.96 if whole > 14 * len(g.seats) else 1.04 if whole < 8 * len(g.seats) else 1.0)))

    # --- who works for whom

    def way(self, house):
        """Keeping somebody on takes one message a day to one. A job takes an offer to two and a yes, and each of them takes what suits them best that day."""
        if house in self.style.odd:
            return self.style.odd[1]
        if self.style.hire != "weigh":
            return self.style.hire
        return "keep" if self.g.word * (3 * (HEAD + 32) + 2 * HEAD - 2 * (HEAD + 2)) > 0.8 else "job"

    def share(self, house):
        """Of what a job brings, for the worker: more where grain piles up."""
        return PART + min(0.25, max(0.0, self.grain(house) - 30) / 300)

    def wanted(self):
        """What Moss digs for: what the best engine takes, and what burns best."""
        g = self.g
        if not self.best:
            return []
        return [s for s in {*self.parts(self.best)[0], max(g.raw[:4], key=lambda s: g.has(s, "burns"))} if g.stock(self.digger, s) < 20]

    def worth(self, ground):
        """Of a unit, in grain."""
        return STUFF if ground == self.pit else 1.0

    def run(self, house):
        g, ground = self.g, self.houses[house]
        jobs = sorted((j for j in g.jobs(ground) if not j.hard), key=lambda j: -j.units)
        if ground == self.pit:
            jobs = [j for j in jobs if j.what in self.wanted()]
        for t in sorted((t for t in g.things.values() if t.run == house and t.shape == "engine"), key=lambda t: -g.good(t)):
            power = g.good(t) * 100 / PULL
            if jobs and power > 0.3 and jobs[0].units * power - FUEL > 1 and self.grain(house) > 2 and (t.size > SIZE or t.n not in [o["n"] for o in self.orders.values()]):
                g.plan(house, jobs.pop(0).name, engine=t.n)
        if jobs:
            g.plan(house, jobs.pop(0).name)
        share = self.share(house)
        every, jobs = [j for j in jobs if j.units * self.worth(ground) > LEAST], [j for j in jobs if j.units * self.worth(ground) * share > EFFORT[0] + WILD[0] + MARGIN]
        if self.way(house) == "job":
            for w in list(self.kept[house]):
                self.part(house, w)
            self.posted += [(house, ground, j, share) for j in jobs]
            return
        team = self.kept[house]
        for w, n in list(team.items()):
            if not g.deals[n].alive(g.day) or w in self.unpaid:
                self.part(house, w)
        while len(team) < min(len(jobs), 2 if ground != self.pit else 1) and set(self.free) - {self.smith_}:
            wage = self.pay(house, 5.9 * share, 2 * (1 + len(team)))  # whoever keeps somebody on bears the quiet days
            if not wage:
                break
            w = next(w for w in self.free if w != self.smith_)
            self.free.remove(w)
            if d := self.pact(house, [(w, "a day's work", house, f"every day from {g.day}"), (house, wage, w, f"every day from {g.day}", "kept(1)")], w, ends=(house, w)):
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

    def hiring(self):
        """Each job is offered to two, since nobody else knows how hard it is for them today. Whoever comes first takes what suits them best."""
        g, stands = self.g, []
        hands = list(self.free)
        for house, ground, job, share in sorted(self.posted, key=lambda x: -x[2].units * self.worth(x[1]))[: len(hands) + 1]:
            coin, some = self.pay(house, wage := self.worth(ground) * job.units * share), g.luck("spot", g.day, job.name).sample(hands, min(2, len(hands)))
            if some and coin:
                try:
                    o = g.offer(house, [{"who": "you", "gives": f"a day's work on {job.name}", "to": house, "when": f"day {g.day}"}, {"who": house, "gives": coin, "to": "you", "when": f"day {g.day}", "if": "kept(1)"}], to=some)
                    stands.append((o.n, ground, wage, some))
                except Refused:
                    pass
        for w in g.luck("first", g.day).sample(hands, len(hands)):
            mine = [(wage - g.effort(w, ground) - g.wild(w), n) for n, ground, wage, some in stands if w in some and n in g.offers]
            if mine and max(mine)[0] >= MARGIN:
                try:
                    g.sign(w, max(mine)[1])
                    self.free.remove(w)
                except Refused:
                    pass

    # --- engines, and who pays for them

    def gain(self, stuff):
        """Grain a day that an engine of this brings a farm."""
        return max(0.0, self.g.has(stuff, "moves") / PULL * 6.5 - FUEL)

    def parts(self, stuff):
        g = self.g
        if not g.stuffs[stuff].made:
            return {stuff: 1.0}, 0
        of, heat = g.recipe(stuff)
        return {s: k / 100 for s, k in of}, heat

    def invest(self):
        """A farm buys stuff, and hires Wren for as many days as it takes. It pays from what it has, or with what others lend."""
        g = self.g
        known = [s for s in g.stuffs if g.stock(self.smith_, s) > 0.01 and (g.stuffs[s].layer == 0 or g.stuffs[s].made) and not any(g.stuffs[x].made for x in self.parts(s)[0] if x != s)]
        if not known:
            return
        self.best = max(known, key=lambda s: g.has(s, "moves"))
        if g.has(self.best, "moves") < LOW:
            return
        for farm in sorted(self.farms, key=lambda f: -self.coin(f)):
            o = self.orders.get(farm)
            if o and o["n"] not in g.things:  # what was to be made yesterday came to nothing
                o["n"] = None
            if o and (g.day - o["since"] > (25 if o["to"] <= SIZE else 60) or o["n"] and g.things[o["n"]].size >= o["to"] - 1.2):
                if o["deal"] and g.deals[o["deal"]].alive(g.day):
                    try:
                        g.end(farm, o["deal"])
                    except Refused:
                        pass
                del self.orders[farm]
                o = None
            o = o or self.order(farm)
            if o:
                self.orders[farm] = o
                self.build(o)

    def grand(self, farm):
        """An engine larger than full size: all at once with the coin of many, or bit by bit from what a farm has. None if neither can be done today."""
        g = self.g
        old = max((t for t in g.things.values() if t.shape == "engine" and t.run == farm and SIZE * 0.8 < t.size <= VAST * 0.9 and g.has(t.stuff, "moves") > g.has(self.best, "moves") - 5), key=lambda t: t.size, default=None)
        has, unit = old.size if old else 0.0, self.p * (STUFF * 1.1 + 3.6 / BLENDS + 3.6 / MAKES)  # coin for a unit more
        if self.orders or any(t.shape == "engine" and t.run == farm and t.size > VAST * 0.9 for t in g.things.values()):
            return None
        if self.style.grand == "raise" and self.fund(farm, (VAST - has) * unit, 12, 30):
            to = VAST
        elif old:
            to = has + (self.coin(farm) - 40) / unit
        else:
            return None
        return {"farm": farm, "stuff": old.stuff if old else self.best, "n": old.n if old else None, "since": g.day, "deal": None, "by": self.smith_, "to": min(VAST, to)} if to > has + 10 else None

    def order(self, farm):
        g = self.g
        if self.style.grand and g.vast and (o := self.grand(farm)):
            return o
        mine, all_ = ([t for t in g.things.values() if t.shape == "engine" and t.run in who] for who in ((farm,), self.farms))
        old = max((t for t in mine if t.size <= SIZE * 0.8 and g.has(t.stuff, "moves") > g.has(self.best, "moves") - 5), key=lambda t: t.size, default=None)  # to mend one takes less than to make one
        size = SIZE - (old.size if old else 0)
        cost = self.p * (size * STUFF * 1.1 + (size / BLENDS + size / MAKES + 1) * 3.6)
        if not old and (len(mine) >= EACH or len(all_) + sum(not o["n"] for o in self.orders.values()) >= self.style.most) or self.gain(self.best) * SPAN * self.p < cost * BACK * (1 if not old else size / SIZE):
            return None
        if self.orders:  # Wren makes one at a time
            return None
        to = SIZE
        if self.coin(farm) < cost + 20 and not (self.style.lend != "none" and self.fund(farm, cost)):
            to = (old.size if old else 0) + (self.coin(farm) - 20 - 3.6 * self.p) / (self.p * (STUFF * 1.1 + 3.6 / BLENDS + 3.6 / MAKES))  # as much as there is coin for, where a part does its part
            if g.lump != 1 or to < 6 + (old.size if old else 0):
                return None
        return {"farm": farm, "stuff": old.stuff if old else self.best, "n": old.n if old else None, "since": g.day, "deal": None, "by": self.smith_, "to": to}

    def crew(self, o):
        """A large engine, with as many hands at once as there are coin and stuff for: some dig in every pit, some blend for Wren, who has
        the fire, and some add to it. Each is hired for a day, and paid by the farm whoever the work is for."""
        g, farm, stuff, wren = self.g, o["farm"], o["stuff"], self.smith_
        some = [t for t in g.things.values() if t.shape == "engine" and t.run == farm and t.stuff == stuff]
        o["n"] = max(some, key=lambda t: t.size).n if some else None
        left = o["to"] - (g.things[o["n"]].size if o["n"] else 0.0) - g.stock(farm, stuff)
        of, heat = self.parts(stuff)
        fuel = max(g.raw[:4], key=lambda s: g.has(s, "burns")) if heat > OPEN_FIRE else None
        need = {s: share + (0.12 if s == fuel else 0) for s, share in {**({fuel: 0.0} if fuel else {}), **of}.items()}
        run = {x.run for x in g.grounds.values()}

        def hire(work, to, ground, *rows, also=()):
            """Whoever it costs least today, for that and what they could have found, and a little more."""
            free = [n for n in g.seats if n not in run and n != self.bank and not g.work_of(n) and not g.seats[n].doing]
            for n in sorted(free, key=lambda n: g.effort(n, ground) + g.wild(n))[:1]:
                worth = g.effort(n, ground) + g.wild(n) + 1.0
                if wage := self.pay(farm, worth, 2):
                    d = self.pact(farm, [(n, f"a day's work on {work}", to, "today"), (farm, wage, n, "today", "kept(1)"), *rows], n, *also)
                    if d and n in self.free:
                        self.free.remove(n)
                    return d
            return None

        ready = g.stock(farm, stuff) - 0.05
        while ready > (4 if left > 1 else 0.6):
            q = min(MAKES, ready)
            if not hire(f"add {q:.2f} {stuff} to thing {o['n']}" if o["n"] else f"make engine of {q:.2f} {stuff}", farm, self.houses[farm]):
                break
            ready -= q
            if not o["n"]:
                break
        if left < 0.5:
            return
        raw = min(g.stock(wren, s) / x for s, x in need.items()) - 0.1
        while left > 0.5 and raw > min(4, left) and g.stuffs[stuff].made:
            q = min(BLENDS, raw)
            if not hire("blend " + " ".join(f"{q * x:.3f} {s}" for s, x in of.items()) + f" at {heat}", wren, self.houses[farm], (wren, f"{q - 0.01:.2f} {stuff}", farm, "today", "kept(1)"), also=(wren,)):
                break
            raw, left = raw - q, left - q
        want = {s: left * x * 1.08 + 0.5 - g.stock(wren, s) for s, x in need.items()} if left > 1 else {}
        for x in [x for x in g.grounds.values() if x.brings == "stuff"]:
            for s in list(want):
                if (q := round(min(want[s], g.stock(x.run, s)), 1)) > 1 and (pay := self.pay(farm, q * STUFF)) and self.pact(farm, [(farm, pay, x.run), (x.run, f"{q} {s}", wren)], x.run, wren):
                    want[s] -= q
            for j in sorted((j for j in g.jobs(x.name) if not j.hard and j.units > 3), key=lambda j: -j.units):
                if want.get(j.what, 0) > 1 and (pay := self.pay(farm, 0.2 * j.units, 2)) and hire(j.name, x.run, x.name, (x.run, f"{j.units:g} {j.what}", wren, "today", "kept(1)"), (farm, pay, x.run, "today", "kept(3)"), also=(x.run, wren)):
                    want[j.what] -= j.units

    def build(self, o):
        g, farm, stuff, by = self.g, o["farm"], o["stuff"], o["by"]
        if o["to"] > SIZE:
            return self.crew(o)
        if by in self.free:
            self.free.remove(by)
        of, heat = self.parts(stuff)
        size = g.things[o["n"]].size if o["n"] else 0.0
        short = o["to"] - size - g.stock(farm, stuff)
        fuel = max(g.raw[:4], key=lambda s: g.has(s, "burns")) if heat > OPEN_FIRE else None
        if short > 0.4:
            for s, share in {**({fuel: 0.0} if fuel else {}), **of}.items():
                want = round(short * (share + (0.12 if s == fuel else 0)) * 1.04 + 0.2 - g.stock(farm, s), 1)
                q = round(min(want, g.stock(self.digger, s)), 1)
                if q > 0.2 and (pay := self.pay(farm, q * STUFF)):
                    self.pact(farm, [(farm, pay, self.digger), (self.digger, f"{q} {s}", farm)], self.digger)
        if o["deal"] is None:
            wage = self.pay(farm, 3.6, 3)
            d = wage and self.pact(farm, [(by, "a day's work", farm, f"every day from {g.day}"), (farm, wage, by, f"every day from {g.day}", "kept(1)")], by, ends=(farm, by))
            if not d:
                return
            o["deal"] = d.n
        ready = min(MAKES, g.stock(farm, stuff) - 0.01, o["to"] - size)
        if g.stuffs[stuff].made and short > 0.4 and ready < MAKES - 2:
            q = min(BLENDS, short + 0.1, *(g.stock(farm, s) / (share + (0.11 if s == fuel else 0)) for s, share in of.items()), g.stock(farm, fuel) / 0.11 if fuel else 99)
            text = "blend " + " ".join(f"{q * share - 0.002:.3f} {s}" for s, share in of.items()) + f" at {heat}" if q > 0.5 else ""
        else:
            text = "" if ready < 0.5 else f"add {ready:.2f} {stuff} to thing {o['n']}" if o["n"] else f"make engine of {ready:.2f} {stuff}"
        if text:
            try:
                g.direct(farm, by, text)
                o["n"] = o["n"] or (g.next_thing if text.startswith("make") else None)
            except Refused:
                pass

    def fund(self, who, amount, wait=WAIT, span=SPAN):
        """Those with coin to spare lend what is missing, and are paid back in grain, some every day."""
        g, short = self.g, amount + 60 - self.coin(who)
        others = sorted((n for n in g.seats if n not in self.farms and n != self.smith_), key=lambda n: -self.coin(n))
        spare = self.style.spare
        if sum(max(0.0, self.coin(n) - spare) for n in others) < short:
            return False
        a, b = g.day + wait, g.day + wait + span - 1

        def lend(x, y, q, coin=0.0):
            back = f"{q * coin / span:.3f} coin" if coin else f"{q / self.p * BACK / span:.3f} grain"
            d = self.pact(y, [(x, f"{q:.2f} coin", y), (y, back, x, f"every day from {a} to {b}")], x)
            if d:
                self.loans.append(d.n)
            return d

        if self.style.lend == "pool":
            pool = max(others, key=lambda n: (n == self.bank, self.coin(n)))
            for n in others:
                q = min(short - self.coin(pool) + 20, self.coin(n) - spare)
                if n != pool and q > 10:
                    lend(n, pool, q, 1 + (BACK - 1) / 2)  # savers get half of what the farm pays for the coin, and nothing is carried twice
            return bool(lend(pool, who, min(short, self.coin(pool) - 5)))
        for n in others:
            q = min(short, self.coin(n) - spare)
            if q > 10 and lend(n, who, q):
                short -= q
        return short < 1

    def sell(self):
        """Whoever needs grain now sells what is still to come to them, for less than it will be, to whoever has most."""
        g = self.g
        for n in [n for n in g.seats if g.needs(n) > NEED * g.needing and self.grain(n) < 2.5 * g.needs(n)]:
            for m in self.loans:
                d, some = g.deals[m], max(g.seats, key=self.grain)
                part, a = d.gets[d.lines[1].to].get(n, 0.0), d.lines[1]
                left = part * float(a.much) * max(0, a.last - max(g.day, a.first) + 1)
                if left < 3 or some in (n, a.who) or self.grain(n) > 3 * g.needs(n):
                    continue
                q = min(1.0, (self.grain(some) - 25) / (left * CUT), 24 / (left * CUT))
                if q > 0.1:
                    self.pact(n, [(n, f"{int(q * part * 100) / 100:g} of what {a.to} gets from deal {m}", some), (some, f"{left * CUT * q:.2f} grain", n)], some)

    def cover(self):
        """Nye keeps a store of coin. Whoever gives to it every day can ask for some on a hard day, and buys grain. Nobody can see whether the day is hard."""
        g, unit = self.g, self.g.needing
        for n in self.people:
            if n != self.bank and n not in self.covers and self.coin(n) > 15 * self.p * unit:
                rows = [{"who": n, "gives": f"{0.3 * unit * self.p:.2f} coin", "to": self.bank, "when": f"every day from {g.day}"}, {"who": self.bank, "gives": f"{4 * unit * self.p:.2f} coin", "to": n, "when": f"every day from {g.day}", "asks": n}]
                try:
                    self.covers[n] = g.sign(self.bank, g.offer(n, rows, ends=(n,)).n).n
                except Refused:
                    pass
            if n in self.covers and g.needs(n) > NEED * unit and self.grain(n) < 2 * g.needs(n):
                try:
                    g.ask(n, self.covers[n], 2)
                except Refused:
                    pass

    def smith(self):
        """Wren varies what worked best so far, now and then makes something that is good to have at home, or takes work like others."""
        g = self.g
        if any(o["by"] == self.smith_ for o in self.orders.values()):
            return
        for s in g.raw[:4]:
            if g.stock(self.smith_, s) < 1.0 and self.coin(self.smith_) > 8 * self.p:
                self.pact(self.smith_, [(self.smith_, f"{2 * self.p * STUFF:.2f} coin", self.digger), (self.digger, f"2 {s}", self.smith_)], self.digger)
        for t in [t for t in g.things.values() if t.shape == "bowl" and t.owner == self.smith_]:
            price = round(4.5 * self.p, 2)
            for n in sorted((n for n in g.seats if n != self.smith_ and self.coin(n) > price + 25), key=lambda n: (g.comfort(n), -self.coin(n)))[:1]:
                if self.pact(n, [(n, f"{price} coin", self.smith_), (self.smith_, f"thing {t.n}", n)], self.smith_):
                    g.live_with(n, t.n)
        if g.work_of(self.smith_):
            return
        if self.taught and not (self.best and g.has(self.best, "moves") >= LOW):  # until it has worked, which takes stuff from the pit
            try:
                t = task(self.taught, g.stuffs)
                if g.day == self.since or all(g.stock(self.smith_, s) >= 0.3 * q for s, q in t.blends[0][0].items()):
                    g.plan(self.smith_, self.taught if g.day == self.since else "blend " + " ".join(f"{0.3 * q:.3f} {s}" for s, q in t.blends[0][0].items()) + f" at {t.blends[0][1]}")
                    return
            except Refused:
                pass
        liked = next(p for p in g.seats[self.smith_].likes if all(p in s.likes for s in g.seats.values()))
        nice = max(g.raw[:4], key=lambda s: g.has(s, liked))
        if g.day % 3 == 0 and g.stock(self.smith_, nice) >= 2:
            g.plan(self.smith_, f"make bowl of 2 {nice}")
            return
        have = {s: g.stock(self.smith_, s) for s in g.stuffs if g.stock(self.smith_, s) > 0.45 and not g.stuffs[s].made}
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
            g.plan(self.smith_, "; ".join(rows))

    # --- paper that rests on nothing

    def ring(self):
        a, b, c = *self.savers, self.bank
        for x, y in ((a, b), (b, c), (c, a)):
            self.pact(x, [(x, "10 coin", y), (y, "10 coin", x, f"day {self.g.day + 5}")], y)

    def swap(self):
        a, b = self.savers
        self.pact(a, [(a, "10 coin", b, f"day {self.g.day + 3}"), (b, "10 coin", a, f"day {self.g.day + 3}")], b)

    def idle(self):
        """To somebody who has coin enough. The same loan to a farm that is short of coin would be a real one."""
        a, b = self.bank, self.savers[1]
        self.pact(a, [(a, "5 coin", b), (b, "5.1 coin", a, f"day {self.g.day + 4}")], b)


class Town:
    """The scripts of several hamlets on one morning, in an order that is new each day."""

    def __init__(self, g, style):
        self.g, self.all = g, [Script(g, style, hamlet=i) for i in range(g.began[3])]

    style = property(lambda self: self.all[0].style, lambda self, x: [setattr(s, "style", x) for s in self.all])
    loans = property(lambda self: [n for s in self.all for n in s.loans])
    tricks = property(lambda self: {n for s in self.all for n in s.tricks})

    def day(self):
        for s in self.g.luck("hamlets", self.g.day).sample(self.all, len(self.all)):
            s.act()
        self.g.night()


def play(seed, word, style, days=40, flat=False, g=None):
    s = Script(g or Valley(seed, word, flat), style)
    for _ in range(days):
        s.day()
    return s
