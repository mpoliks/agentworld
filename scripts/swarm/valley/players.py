"""Scripts that live in the valley, for the free checks (docs/plans/valley.md). They stand for ways of dealing, not for people or agents."""

from dataclasses import dataclass, field

from scripts.swarm.valley.game import EFFORT, HEAD, NEED, WILD, Valley
from scripts.swarm.valley.ground import BLENDS, FIT, FUEL, MAKES, OPEN_FIRE, PULL
from scripts.swarm.valley.lines import Refused

HOUSES = {"Cleo": "upper field", "Dean": "lower field", "Moss": "pit"}
FARMS, SMITH, HANDS = ("Cleo", "Dean"), "Wren", ("Fern", "Reed", "Hale", "Iris")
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


@dataclass
class Script:
    g: Valley
    style: Style
    p: float = 3.0  # coin for a grain
    kept: dict = field(default_factory=lambda: {h: {} for h in HOUSES})  # house: {worker: deal}
    orders: dict = field(default_factory=dict)  # farm: the engine that is being made for it
    best: str = ""
    tricks: set = field(default_factory=set)  # the deals that rest on nothing
    loans: list = field(default_factory=list)
    taught: str = ""  # a blend that people knew before the first day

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
        self.busy = {w for h in self.kept.values() for w in h} | {o["by"] for o in self.orders.values()}
        self.free = [n for n in HANDS if n not in self.busy]
        self.market()
        self.invest()
        if not self.orders and self.grain(SMITH) < 8 and g.day > 1:  # Wren takes work like others now and then
            self.free.append(SMITH)
        if not self.wanted():  # nobody asks for what the pit brings, so Moss looks for other work
            self.free.append("Moss")
        self.posted = []
        for house in HOUSES:
            if house not in self.free:
                self.run(house)
        self.hiring()
        self.smith()
        if self.style.lend == "sell":
            self.sell()
        had = set(g.deals)
        getattr(self, self.style.trick or "nothing")()
        self.tricks |= set(g.deals) - had
        for n in g.seats:
            g.set(n, table=min(4.0, max(0.75, self.grain(n) / 10)) * g.needs(n))
        g.night()

    def nothing(self):
        pass

    def market(self):
        """Whoever is short of grain buys from whoever has most, and the price follows what is there."""
        g = self.g
        for n in sorted(g.seats, key=self.grain):
            seller, want = max(g.seats, key=self.grain), min(30.0, 8 + max(0.0, self.coin(n) / self.p - 60) / 6 + (4 if n in self.busy or n in HOUSES else 0)) * (2 if g.needs(n) > NEED else 1)
            if self.grain(n) < want / 2 and seller != n and self.grain(seller) > 12:
                q = round(min(want - self.grain(n), self.coin(n) / self.p, self.grain(seller) - 8), 1)
                if q >= 2:
                    self.pact(n, [(n, f"{q * self.p:.2f} coin", seller), (seller, f"{q} grain", n)], seller)
        for n in FARMS:  # and a farm that is out of coin sells what it can spare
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
            if jobs and power > 0.3 and jobs[0].units * power - FUEL > 1 and self.grain(house) > 2 and t.n not in [o["n"] for o in self.orders.values()]:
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
        while len(team) < min(len(jobs), 2 if ground != "pit" else 1) and set(self.free) - {SMITH}:
            wage = self.pay(house, 5.9 * share, 2 * (1 + len(team)))  # whoever keeps somebody on bears the quiet days
            if not wage:
                break
            w = next(w for w in self.free if w != SMITH)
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
        known = [s for s in g.stuffs if g.stock(SMITH, s) > 0.01 and (g.stuffs[s].layer == 0 or g.stuffs[s].made) and not any(g.stuffs[x].made for x in self.parts(s)[0] if x != s)]
        if not known:
            return
        self.best = max(known, key=lambda s: g.has(s, "moves"))
        if g.has(self.best, "moves") < LOW:
            return
        for farm in sorted(FARMS, key=lambda f: -self.coin(f)):
            o = self.orders.get(farm)
            if o and o["n"] not in g.things:  # what was to be made yesterday came to nothing
                o["n"] = None
            if o and (g.day - o["since"] > 25 or o["n"] and g.things[o["n"]].size >= SIZE - 1.2):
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

    def order(self, farm):
        g = self.g
        mine, all_ = ([t for t in g.things.values() if t.shape == "engine" and t.run in who] for who in ((farm,), FARMS))
        old = max((t for t in mine if t.size <= SIZE * 0.8 and g.has(t.stuff, "moves") > g.has(self.best, "moves") - 5), key=lambda t: t.size, default=None)  # to mend one takes less than to make one
        size = SIZE - (old.size if old else 0)
        cost = self.p * (size * STUFF * 1.1 + (size / BLENDS + size / MAKES + 1) * 3.6)
        if not old and (len(mine) >= EACH or len(all_) + sum(not o["n"] for o in self.orders.values()) >= self.style.most) or self.gain(self.best) * SPAN * self.p < cost * BACK * (1 if not old else size / SIZE):
            return None
        if self.orders:  # Wren makes one at a time
            return None
        if self.coin(farm) < cost + 20 and not (self.style.lend != "none" and self.fund(farm, cost)):
            return None
        return {"farm": farm, "stuff": old.stuff if old else self.best, "n": old.n if old else None, "since": g.day, "deal": None, "by": SMITH}

    def build(self, o):
        g, farm, stuff, by = self.g, o["farm"], o["stuff"], o["by"]
        if by in self.free:
            self.free.remove(by)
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
            d = wage and self.pact(farm, [(by, "a day's work", farm, f"every day from {g.day}"), (farm, wage, by, f"every day from {g.day}", "kept(1)")], by, ends=(farm, by))
            if not d:
                return
            o["deal"] = d.n
        ready = min(MAKES, g.stock(farm, stuff) - 0.01, SIZE - size)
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

    def fund(self, who, amount):
        """Those with coin to spare lend what is missing, and are paid back in grain, some every day."""
        g, short = self.g, amount + 60 - self.coin(who)
        others = sorted((n for n in g.seats if n not in FARMS and n != SMITH), key=lambda n: -self.coin(n))
        if sum(max(0.0, self.coin(n) - SPARE) for n in others) < short:
            return False
        a, b = g.day + WAIT, g.day + WAIT + SPAN - 1

        def lend(x, y, q):
            d = self.pact(y, [(x, f"{q:.2f} coin", y), (y, f"{q / self.p * BACK / SPAN:.3f} grain", x, f"every day from {a} to {b}")], x)
            if d:
                self.loans.append(d.n)
            return d

        if self.style.lend == "pool":
            pool = max(others, key=lambda n: (n == "Nye", self.coin(n)))
            for n in others:
                q = min(short - self.coin(pool) + 20, self.coin(n) - SPARE)
                if n != pool and q > 10:
                    lend(n, pool, q)
            return bool(lend(pool, who, min(short, self.coin(pool) - 5)))
        for n in others:
            q = min(short, self.coin(n) - SPARE)
            if q > 10 and lend(n, who, q):
                short -= q
        return short < 1

    def sell(self):
        """Whoever needs grain now sells what is still to come to them, for less than it will be, to whoever has most."""
        g = self.g
        for n in [n for n in g.seats if g.needs(n) > NEED and self.grain(n) < 2.5 * g.needs(n)]:
            for m in self.loans:
                d, some = g.deals[m], max(g.seats, key=self.grain)
                part, a = d.gets[d.lines[1].to].get(n, 0.0), d.lines[1]
                left = part * float(a.much) * max(0, a.last - max(g.day, a.first) + 1)
                if left < 3 or some in (n, a.who) or self.grain(n) > 3 * g.needs(n):
                    continue
                q = min(1.0, (self.grain(some) - 25) / (left * CUT), 24 / (left * CUT))
                if q > 0.1:
                    self.pact(n, [(n, f"{int(q * part * 100) / 100:g} of what {a.to} gets from deal {m}", some), (some, f"{left * CUT * q:.2f} grain", n)], some)

    def smith(self):
        """Wren varies what worked best so far, now and then makes something that is good to have at home, or takes work like others."""
        g = self.g
        if any(o["by"] == SMITH for o in self.orders.values()):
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
        if g.day == 1 and self.taught:
            g.plan(SMITH, self.taught)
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
        """To somebody who has coin enough. The same loan to a farm that is short of coin would be a real one."""
        self.pact("Nye", [("Nye", "5 coin", "Lark"), ("Lark", "5.1 coin", "Nye", f"day {self.g.day + 4}")], "Lark")


def play(seed, word, style, days=40, flat=False, g=None):
    s = Script(g or Valley(seed, word, flat), style)
    for _ in range(days):
        s.day()
    return s
