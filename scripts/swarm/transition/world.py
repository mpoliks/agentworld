"""An economy that already has finance in it, to see what becomes of it when agents take over (docs/plans/transition.md).

One thing is eaten: grain. Farms need hands before they have a harvest, harvests fail, and everybody eats every day.
There is one kind of deal: a bundle for a bundle, of coin, grain, hours and written contracts. A contract says in a formula
what it pays and when, so a loan, a share, insurance, a bank deposit and a claim on other claims are all the same thing to
the world, and all can be sold on. What a deal costs is time, and time is what the fields need.
"""

import ast
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace

FARMS = ("Ash", "Birch", "Cedar", "Dune", "Elm")
WORKERS = ("Hale", "Iris", "Jory", "Kell")
INVESTORS = ("Lark", "Moss")
BANK, DEALERS = "Nye", ("Oak", "Penn")
KIND = {**dict.fromkeys(FARMS, "farm"), **dict.fromkeys(WORKERS, "worker"), **dict.fromkeys(INVESTORS, "investor"), BANK: "bank", **dict.fromkeys(DEALERS, "dealer")}
HOURS = {"worker": 24, "dealer": 24, "bank": 24}  # everybody else has 10: these three have hands to help
NEED, MOST = 2.0, 4  # grain a day for the people behind each seat; and how many times that they can eat
CYCLE, WINDOW = 10, 5  # a farm sows on five days and harvests on the tenth
YIELD, BEND = 1.5, 0.7  # harvest = YIELD * hours ** BEND, times luck
FULL = 380  # hours that a farm gets in a cycle when everybody works
BLIGHT = (0.12, 0.3)  # how often, and what is left
ROT = 0.02  # of all grain, a night
KNOWN = 12  # days that somebody you dealt with stays somebody you know, for that kind of business: a good employer need not be good for a loan
LEAST = 0.05  # of what is needed: the least that a day of eating counts as, since a logarithm has no zero
RENT = 0.45  # of what a farm sells goes to those who own it and do not work it, so farms live on credit
PATIENCE = 20  # days until what is owed is struck off


@dataclass(frozen=True)
class Costs:
    """Hours, for each who takes part. This is what is made cheap."""

    post: float = 0.25  # putting an offer up
    sign: float = 0.5  # closing a deal
    meet: float = 5.0  # finding out about somebody that you pay and do not know; less when many others deal with them
    draft: float = 5.0  # writing a kind of contract that is not in common use
    collect: float = 0.5  # seeing to it that a contract pays, on each day that it does

    def times(self, x):
        return Costs(*(v * x for v in (self.post, self.sign, self.meet, self.draft, self.collect)))


TODAY = Costs()
CHEAP = TODAY.times(0.01)


class Refused(ValueError):
    pass


NAMES = {"day", "last", "price", "wage"}
CALLS = {"harvest": str, "sales": str, "paid": int, "owed": int, "worth": int}
FREE = {"min": min, "max": max, "abs": abs}
OPS = (ast.Expression, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.UnaryOp, ast.USub, ast.Compare, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.Constant, ast.Name, ast.Load, ast.Call)  # fmt: skip


def parse(text):
    """The formula, if it uses only what a contract can speak of; and the contracts that it speaks of."""
    try:
        tree = ast.parse(str(text), mode="eval")
    except (SyntaxError, ValueError) as e:
        raise Refused(f"the formula cannot be read: {text}") from e
    refs = set()
    if len(list(ast.walk(tree))) > 400:
        raise Refused("the formula is too long")
    inner = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)} | {id(a) for n in ast.walk(tree) if isinstance(n, ast.Call) for a in n.args}
    for n in ast.walk(tree):
        if not isinstance(n, OPS):
            raise Refused(f"a formula cannot contain {type(n).__name__}")
        if isinstance(n, ast.Call):
            name = getattr(n.func, "id", None)
            if n.keywords or name not in CALLS and name not in FREE:
                raise Refused(f"a formula cannot use {name}")
            if name in CALLS:
                if len(n.args) != 1 or not isinstance(n.args[0], ast.Constant) or type(n.args[0].value) is not CALLS[name]:
                    raise Refused(f"{name}() takes one {'name in quotes' if CALLS[name] is str else 'contract number'}")
                if CALLS[name] is str and n.args[0].value not in FARMS:
                    raise Refused(f"there is no farm {n.args[0].value}")
                if CALLS[name] is int:
                    refs.add(n.args[0].value)
            elif not n.args:
                raise Refused(f"{name}() needs something to work on")
        elif isinstance(n, ast.Name) and id(n) not in inner and n.id not in NAMES or isinstance(n, ast.Name) and n.id not in NAMES | set(CALLS) | set(FREE):
            raise Refused(f"a formula cannot use {n.id}")
        elif isinstance(n, ast.Constant) and id(n) not in inner and (type(n.value) not in (int, float) or abs(n.value) > 1e6):
            raise Refused(f"a formula cannot use {n.value!r}")
    return tree, refs


class Shape(ast.NodeTransformer):
    """What is left of a formula when names and numbers are taken out: its kind."""

    def visit_Constant(self, n):
        return ast.Name("name" if isinstance(n.value, str) else "n")

    def visit_BinOp(self, n):  # a long sum is the same kind as a short one, and n * n the same as n
        self.generic_visit(n)
        a, b = ast.unparse(n.left), ast.unparse(n.right)
        if a == b == "n" or isinstance(n.op, ast.Add) and (a == b or a.endswith(f"+ {b}")):
            return n.left
        return n


@dataclass
class Terms:
    pays: str  # coin for each unit, a formula
    first: int
    last: int
    every: int = 1
    on_demand: bool = False  # pays when the holder asks, until the last day

    def due(self, day):
        return not self.on_demand and self.first <= day <= self.last and (day - self.first) % max(1, self.every) == 0

    def kind(self):
        when = "on demand" if self.on_demand else "once" if self.last - self.first < max(1, self.every) else "repeatedly"
        return f"{when}: {ast.unparse(Shape().visit(ast.parse(self.pays, mode='eval')))}"


@dataclass
class Contract:
    n: int
    by: str
    terms: Terms
    units: float
    born: int
    refs: tuple
    kind: str
    held: dict = field(default_factory=dict)  # who: units; what its writer holds is not out
    price: float | None = None  # a unit, at the last sale
    paid: float = 0.0  # a unit, in all
    seen: dict = field(default_factory=dict)  # what the contracts it speaks of had paid when it last paid
    owed: dict = field(default_factory=lambda: defaultdict(float))
    late: int = 0
    note: str = ""
    level: int = 1  # one more than the highest of the contracts it speaks of

    def out(self):
        return sum(u for h, u in self.held.items() if h != self.by)


@dataclass
class Bundle:
    coin: float = 0.0
    grain: float = 0.0
    hours: float = 0.0
    contracts: dict = field(default_factory=dict)  # number: units
    promise: tuple | None = None  # (units, Terms, note): a new contract by whoever gives this

    def only(self, what):
        return getattr(self, what) and not any(getattr(self, k) for k in ("coin", "grain", "hours", "contracts", "promise") if k != what)


@dataclass
class Offer:
    n: int
    by: str
    give: Bundle
    want: Bundle
    times: int
    until: int
    to: tuple | None = None
    note: str = ""

    def business(self):
        sides = (self.give, self.want)
        return "contracts" if any(b.contracts or b.promise for b in sides) else "grain" if any(b.grain for b in sides) else "hours"


@dataclass
class Seat:
    name: str
    kind: str
    coin: float = 0.0
    grain: float = 0.0
    hours: float = 0.0
    eat: float | None = None  # tonight; None is what it needs
    offset: int = 0  # farms: where in its cycle it is on day 0
    ground: float = 0.0  # hours sown
    memo: dict = field(default_factory=dict)

    @property
    def need(self):
        return NEED


class World:
    def __init__(self, seed, costs=TODAY):
        self.seed, self.costs, self.day = seed, costs, 1
        self.seats = {n: Seat(n, k) for n, k in KIND.items()}
        for i, n in enumerate(FARMS):
            self.seats[n].offset = 2 * i
        self.offers, self.contracts, self.log, self.days = {}, {}, [], []
        self.next_offer = self.next_contract = 1
        self.met = {}  # a pair: the last day they closed a deal
        self.common = Counter()  # kinds of contract, and by how many hands they were written
        self.first_kinds = set()
        self.trades = defaultdict(list)  # "grain" and "hours": (day, coin, quantity)
        self.today = defaultdict(float)
        self.harvests, self.sold = Counter(), Counter()
        self.worths = {}
        self.start()

    # the bookkeeping

    def note(self, kind, **what):
        self.log.append({"day": self.day, "kind": kind, **what})

    def luck(self, *key):
        return random.Random(repr((self.seed, *key)))

    def spend(self, who, hours, on):
        if self.seats[who].hours < hours - 1e-9:
            raise Refused(f"{who} has {self.seats[who].hours:.2f} hours left, and this takes {hours:.2f}")
        self.seats[who].hours -= hours
        self.today["hours on deals"] += hours
        self.today[f"hours on deals, {self.seats[who].kind}"] += hours
        self.today[f"hours on {on}"] += hours

    def rate(self, what, days=3):
        """What a unit of grain, or an hour, has gone for lately."""
        rows = [(c, q) for d, c, q in self.trades[what] if d > self.day - days] or [(c, q) for _, c, q in self.trades[what][-5:]]
        return sum(c for c, _ in rows) / sum(q for _, q in rows) if rows else {"grain": 2.0, "hours": 0.3}[what]

    def knows(self, a, b, business):
        return self.day - self.met.get((frozenset((a, b)), business), -99) <= KNOWN

    def phase(self, farm, day=None):
        """0 to 4: sowing. The harvest comes in on the night of 9."""
        return ((self.day if day is None else day) + self.seats[farm].offset) % CYCLE

    # contracts

    def check_terms(self, by, units, terms):
        _, refs = parse(terms.pays)
        if any(r not in self.contracts for r in refs):
            raise Refused(f"the formula speaks of a contract that does not exist: {sorted(refs)}")
        if not 0 < units <= 1e6 or terms.last < max(terms.first, self.day) or terms.last > self.day + 400 or terms.every < 1:
            raise Refused("units or days make no sense")
        return refs

    def write(self, by, units, terms, note="", free=False):
        refs = self.check_terms(by, units, terms)
        kind = terms.kind()
        if not free:
            self.spend(by, self.costs.sign if self.common[kind] >= 3 else self.costs.draft, "writing")
        n, self.next_contract = self.next_contract, self.next_contract + 1
        self.contracts[n] = Contract(n, by, replace(terms), units, self.day, tuple(sorted(refs)), kind, {by: units}, seen={r: self.contracts[r].paid for r in refs}, note=str(note)[:200], level=1 + max((self.contracts[r].level for r in refs), default=0))
        self.common[kind] += 1
        self.note("written", by=by, contract=n, of=kind, pays=terms.pays, units=units, first=terms.first, last=terms.last, note=str(note)[:200])
        return n

    def value(self, c, expected=0):
        """What a unit pays today by its formula. When expected, on each of that many days, by what its farms usually bring."""

        def usual(farm):
            return YIELD * FULL**BEND * (1 - BLIGHT[0] * (1 - BLIGHT[1]))

        def look(name, x):
            if name == "harvest":
                return usual(x) if expected else self.harvests[x]
            if name == "sales":
                return usual(x) / CYCLE * self.rate("grain") if expected else self.sold[x]
            o = self.contracts[x]
            if name == "paid":
                since = o.paid - c.seen.get(x, 0.0)  # what has come in and was not passed on yet
                return (self.worth(x) + since) / expected if expected else since
            if name == "owed":
                return 0.0 if expected else sum(o.owed.values()) / max(o.out(), 1e-9) if o.owed else 0.0
            return o.price or 0.0

        env = {"day": c.terms.last if expected else self.day, "last": c.terms.last, "price": self.rate("grain"), "wage": self.rate("hours"), **FREE, **{k: (lambda x, k=k: look(k, x)) for k in CALLS}}
        try:
            v = float(eval(compile(ast.parse(c.terms.pays, mode="eval"), "terms", "eval"), {"__builtins__": {}}, env))  # parse() has checked it
        except (ZeroDivisionError, OverflowError, TypeError, ValueError):
            return 0.0
        return min(max(v, 0.0), 1e6) if math.isfinite(v) else 0.0

    def value_of(self, promise):
        """What is promised in all, by the formula, for a contract that is not written yet."""
        units, terms, _ = promise
        c = Contract(0, "", terms, units, self.day, (), "")
        times = sum(terms.due(d) for d in range(self.day, min(terms.last, self.day + 60) + 1))
        return units * times * self.value(c, times) if times else 0.0

    def worth(self, n):
        """What a unit can be expected to pay from tomorrow on, with nothing off for waiting or doubt."""
        if n not in self.worths:  # once a day: a contract on contracts on contracts asks for the same ones again and again
            c, t = self.contracts[n], self.contracts[n].terms
            times = 1 if t.on_demand else sum(t.due(d) for d in range(self.day, min(t.last, self.day + 60) + 1))
            late = sum(c.owed.values()) / c.out() if c.owed and c.out() > 1e-9 else 0.0
            self.worths[n] = late + (times and times * self.value(c, times))
        return self.worths[n]

    def pay(self, c, holder, amount):
        """Coin from the writer, as far as it reaches. The rest is owed."""
        w = self.seats[c.by]
        got = min(amount, max(w.coin, 0.0))
        w.coin -= got
        self.seats[holder].coin += got
        c.owed[holder] += amount - got
        if amount - got > 1e-9:
            c.late = c.late or self.day
        return got

    def paid_out(self, c, got, to):
        c.paid += got / max(c.out(), 1e-9)
        self.today["paid on contracts"] += got
        if got and c.terms.pays:
            self.today[f"to {self.seats[to].kind}"] += got
            self.today[f"from {self.seats[c.by].kind}"] += got

    def call(self, who, n, units):
        c = self.contracts.get(n)
        if not c or not c.terms.on_demand or c.terms.last < self.day or who == c.by:
            raise Refused(f"contract {n} does not pay on demand")
        units = min(units, c.held.get(who, 0.0))
        if units <= 0:
            raise Refused(f"you hold none of contract {n}")
        due = units * self.value(c)
        got = self.pay(c, who, due)
        self.paid_out(c, got, who)
        self.move(c, who, c.by, units)
        self.note("called", by=who, contract=n, units=units, due=due, got=got)

    def move(self, c, a, b, units):
        if c.held.get(a, 0.0) < units - 1e-9:
            raise Refused(f"{a} holds {c.held.get(a, 0.0):g} units of contract {c.n}, not {units:g}")
        c.held[a] -= units
        c.held[b] = c.held.get(b, 0.0) + units
        if c.held[a] <= 1e-9:
            del c.held[a]

    # deals

    def visible(self, who):
        return [o for o in self.offers.values() if o.by != who and (o.to is None or who in o.to)]

    def post(self, by, give, want, times=1, to=None, days=1, note=""):
        if times < 1 or not any((give.coin, give.grain, give.hours, give.contracts, give.promise)) and not note:
            raise Refused("an offer gives something")
        for b in (give, want):
            if min(b.coin, b.grain, b.hours, *b.contracts.values(), 0) < 0:
                raise Refused("less than nothing cannot be offered")
            if b.promise:
                self.check_terms(by, b.promise[0], b.promise[1])
        if any(n not in self.contracts for b in (give, want) for n in b.contracts):
            raise Refused("there is no such contract")
        self.spend(by, self.costs.post, "offers")
        n, self.next_offer = self.next_offer, self.next_offer + 1
        self.offers[n] = Offer(n, by, give, want, int(times), self.day + max(0, days - 1), tuple(to) if to else None, str(note)[:200])
        return n

    def withdraw(self, by, n=None):
        for k in [k for k, o in self.offers.items() if o.by == by and (n is None or k == n)]:
            del self.offers[k]

    def price_of(self, who, o):
        """The hours that taking an offer takes, for the one who takes it and for the one who made it. Whoever hands over
        coin has to know whom they deal with. Somebody that many deal with is soon looked into, and so there are middlemen."""

        def check(payer, other, pays):
            if not pays.coin and (o.give.coin or o.want.coin) or self.knows(payer, other, o.business()):
                return 0.0
            return self.costs.meet / (1 + self.partners(other, o.business()))

        return self.costs.sign + check(who, o.by, o.want), self.costs.sign + check(o.by, who, o.give)

    def partners(self, who, business):
        return sum(1 for (pair, b), d in self.met.items() if b == business and who in pair and self.day - d <= KNOWN)

    def take(self, who, n, times=1):
        o = self.offers.get(n)
        if not o or o.by == who or o.to and who not in o.to:
            raise Refused(f"offer {n} is not open to you")
        times = min(int(times), o.times)
        if times < 1:
            raise Refused("nothing taken")
        a, b = self.seats[o.by], self.seats[who]
        mine, theirs = self.price_of(who, o)
        fees = {who: mine, o.by: theirs}
        for x, gives in ((a, o.give), (b, o.want)):
            if x.coin < gives.coin * times - 1e-9 or x.grain < gives.grain * times - 1e-9:
                raise Refused(f"{x.name} does not have what the deal needs")
            if x.hours < gives.hours * times + fees[x.name] - 1e-9:
                raise Refused(f"{x.name} does not have the time")
            for k, u in gives.contracts.items():
                if self.contracts[k].held.get(x.name, 0.0) < u * times - 1e-9:
                    raise Refused(f"{x.name} does not hold enough of contract {k}")
        made = []
        for x, y, gives in ((a, b, o.give), (b, a, o.want)):  # promises first: writing them can still be refused for want of time
            if gives.promise:
                units, terms, note = gives.promise
                extra = self.costs.sign if self.common[terms.kind()] >= 3 else self.costs.draft
                if x.hours < gives.hours * times + fees[x.name] + extra - 1e-9:
                    raise Refused(f"{x.name} does not have the time to write that")
                made.append((x, y, units * times, terms, note))
        for x, fee in fees.items():
            self.spend(x, fee, "deals")
        for x, y, units, terms, note in made:
            k = self.write(x.name, units, terms, note)
            self.move(self.contracts[k], x.name, y.name, units)
            other = o.want if x is a else o.give
            if other.only("coin"):
                self.contracts[k].price = other.coin * times / units
        for x, y, gives in ((a, b, o.give), (b, a, o.want)):
            for k in ("coin", "grain", "hours"):
                q = getattr(gives, k) * times
                setattr(x, k, getattr(x, k) - q)
                setattr(y, k, getattr(y, k) + q)
            for k, u in gives.contracts.items():
                self.move(self.contracts[k], x.name, y.name, u * times)
        self.met[frozenset((o.by, who)), o.business()] = self.day
        o.times -= times
        if not o.times:
            del self.offers[n]
        self.count(o, who, times)
        return times

    def count(self, o, who, times):
        for seller, buyer, gives, wants in ((o.by, who, o.give, o.want), (who, o.by, o.want, o.give)):
            coin = wants.coin * times
            if wants.only("coin"):
                for what in ("grain", "hours"):
                    if gives.only(what):
                        q = getattr(gives, what) * times
                        self.trades[what].append((self.day, coin, q))
                        self.today[f"{what} sold"] += q
                        if what == "hours":
                            self.note("worked", by=seller, farm=buyer, hours=q, earned=coin)
                        if what == "grain":
                            self.sold[seller] += coin
                            self.today[f"coin for grain to {self.seats[seller].kind}"] += coin
                            if self.seats[buyer].kind != "dealer":
                                self.today["coin for grain from users"] += coin
                            else:
                                self.today["coin for grain from dealers"] += coin
                if gives.only("contracts") and len(gives.contracts) == 1:
                    ((k, u),) = gives.contracts.items()
                    self.contracts[k].price = wants.coin / u
                    if seller != self.contracts[k].by:
                        self.today["sold on"] += coin
        real = any(b.grain or b.hours for b in (o.give, o.want))
        self.today["coin moved in deals"] += (o.give.coin + o.want.coin) * times
        self.today["deals in things" if real else "deals in claims"] += 1
        self.note("deal", by=o.by, taker=who, times=times, give=plain(o.give), want=plain(o.want))

    # the night

    def night(self):
        self.harvests.clear()
        for name in FARMS:
            f, p = self.seats[name], self.phase(name)
            if p < WINDOW:
                f.ground += max(f.hours, 0.0)
                self.today["hours in the fields"] += max(f.hours, 0.0)
                f.hours = 0.0
            if p == CYCLE - 1:
                luck = self.luck("harvest", name, self.day)
                bad = luck.random() < BLIGHT[0]
                got = YIELD * f.ground**BEND * math.exp(luck.gauss(0, 0.15)) * (BLIGHT[1] if bad else 1)
                f.grain, f.ground, self.harvests[name] = f.grain + got, 0.0, got
                self.today["harvested"] += got
                self.note("harvest", by=name, grain=got, blight=bad)
        hours = Counter()
        for n in sorted(self.contracts):
            c = self.contracts[n]
            if c.terms.due(self.day) and c.out() > 0:
                each = self.value(c)
                for h, u in [(h, u) for h, u in c.held.items() if h != c.by]:
                    if each > 0:
                        self.paid_out(c, self.pay(c, h, each * u), h)
                        hours[h] += self.costs.collect
            if c.terms.due(self.day):
                c.seen = {r: self.contracts[r].paid for r in c.refs}
        for _ in range(20):  # coin that came in tonight goes on to those who are owed
            moved = 0.0
            for c in self.contracts.values():
                for h, x in [(h, x) for h, x in c.owed.items() if x > 1e-9]:
                    c.owed[h] = 0.0
                    got = self.pay(c, h, x)
                    self.paid_out(c, got, h)
                    moved += got
            if moved < 1e-6:
                break
        for c in list(self.contracts.values()):
            if c.late and sum(c.owed.values()) < 1e-6:
                c.late = 0
            if c.late and self.day - c.late >= PATIENCE:
                self.note("struck off", by=c.by, contract=c.n, owed=sum(c.owed.values()))
                c.owed.clear()
                c.late = 0
        for s in self.seats.values():
            ate = min(s.grain, s.need if s.eat is None else max(0.0, min(s.eat, MOST * s.need)))
            s.grain, s.eat, s.memo["ate"] = (s.grain - ate) * (1 - ROT), None, ate
            self.today["eaten"] += ate
            self.today["short"] += max(0.0, s.need - ate)
        self.measure()
        self.sold.clear()
        self.worths.clear()
        self.day += 1
        self.offers = {n: o for n, o in self.offers.items() if o.until >= self.day}
        self.today = defaultdict(float)
        for s in self.seats.values():
            s.hours = HOURS.get(s.kind, 10) * (0.7 + 0.3 * min(1.0, s.memo["ate"] / s.need))
            on = min(s.hours, hours[s.name])
            s.hours -= on
            self.today["hours on deals"] += on
            self.today[f"hours on deals, {s.kind}"] += on

    # what we look at

    def live(self):
        return [c for c in self.contracts.values() if c.out() > 1e-9 and (c.terms.last >= self.day or sum(c.owed.values()) > 1e-6)]

    def layers(self, live):
        """How many contracts lie between the holder of each contract and a real thing. A contract on somebody who owns only
        real things is one; on a bank that holds such contracts, two; and so on, by what share of the assets is what."""
        price, wage = self.rate("grain"), self.rate("hours")
        real = {}
        for s in self.seats.values():
            real[s.name] = s.coin + s.grain * price + (HOURS.get(s.kind, 10) * wage * CYCLE) + (s.ground + (100 if s.kind == "farm" else 0)) * wage
        own = {s: [(c, u * (c.price or 0.0)) for c in live if (u := c.held.get(s, 0.0)) and s != c.by] for s in self.seats}
        depth = {c.n: 1.0 for c in live}
        for _ in range(60):
            under = {s: sum(v * depth[c.n] for c, v in own[s]) / (real[s] + sum(v for _, v in own[s]) or 1) for s in self.seats}
            new = {c.n: 1 + max(under[c.by], sum(depth.get(r, 1.0) for r in c.refs) / len(c.refs) if c.refs else 0.0) for c in live}
            if max((abs(new[k] - depth[k]) for k in new), default=0) < 1e-6:
                break
            depth = {k: min(v, 100.0) for k, v in new.items()}
        return depth

    def measure(self):
        self.audit()
        t, live = self.today, self.live()
        depth = self.layers(live)
        size = {c.n: c.out() * (c.price or 0.0) for c in live}
        total = sum(size.values())
        self.days.append({
            "day": self.day, **{k: round(v, 4) for k, v in t.items()},
            "price": self.rate("grain"), "wage": self.rate("hours"),
            "claims": total, "layers": sum(size[c.n] * depth[c.n] for c in live) / total if total else 0.0, "deepest": max((depth[c.n] for c in live if size[c.n] > 1), default=0.0),
            "new kinds out": sum(size[c.n] for c in live if self.first_kinds and c.kind not in self.first_kinds),
            "owed": sum(sum(c.owed.values()) for c in live), "live contracts": len(live),
            "stock": sum(s.grain for s in self.seats.values()), "coin": {s.name: round(s.coin, 2) for s in self.seats.values()}, "ate": {s.name: round(s.memo["ate"], 3) for s in self.seats.values()},
        })  # fmt: skip

    def welfare(self, since=1):
        """What reached people, as the engines count it: only what is eaten, not what is traded (docs/concepts/demand_and_intermediation.md).
        A meal missed costs more than an extra one brings, so what evens out bad days is worth something by itself. The
        whole is a daily meal that, had by all alike every day, would be as good; and it is the product of three parts."""
        days = [d["ate"] for d in self.days if d["day"] >= since]
        size = {n: s.need for n, s in self.seats.items()}  # people behind a seat
        rows = {n: [max(LEAST, d[n] / size[n]) for d in days] for n in size}
        people = sum(size.values())
        mean = {n: sum(v) / len(v) for n, v in rows.items()}
        same = {n: math.exp(sum(map(math.log, v)) / len(v)) for n, v in rows.items()}
        food = sum(size[n] * mean[n] for n in size) / people
        between = math.exp(sum(size[n] * math.log(mean[n]) for n in size) / people)
        whole = math.exp(sum(size[n] * math.log(same[n]) for n in size) / people)
        return {"welfare": whole, "food": food, "shared evenly": between / food, "steady": whole / between}

    def audit(self):
        coin = sum(s.coin for s in self.seats.values())
        if abs(coin - self.coin) > 1e-4 or min(s.coin for s in self.seats.values()) < -1e-6 or min(s.grain for s in self.seats.values()) < -1e-6:
            raise RuntimeError(f"coin does not balance: {coin} for {self.coin}")
        for c in self.contracts.values():
            if abs(sum(c.held.values()) - c.units) > 1e-6 * max(1, c.units) or min(c.held.values(), default=0) < 0:
                raise RuntimeError(f"contract {c.n} does not balance")

    def net(self, who):
        """Coin, grain and contracts held at their last price, less what its own contracts are priced at."""
        s = self.seats[who]
        held = sum(c.held.get(who, 0.0) * (c.price or 0.0) + c.owed.get(who, 0.0) for c in self.live() if c.by != who)
        owes = sum(c.out() * (c.price or 0.0) + sum(c.owed.values()) for c in self.live() if c.by == who)
        return s.coin + s.grain * self.rate("grain") + held - owes

    # the first day

    def start(self):
        coin = {"farm": 30, "worker": 25, "investor": 110, "bank": 200, "dealer": 60}
        for s in self.seats.values():
            s.coin, s.hours = float(coin[s.kind]), HOURS.get(s.kind, 10)
            s.grain = {"dealer": 35.0, "worker": 6.0}.get(s.kind, 4.0)
        self.coin = sum(s.coin for s in self.seats.values())
        for i, n in enumerate(FARMS):
            p = self.phase(n)
            self.seats[n].ground = FULL / WINDOW * min(p, WINDOW)
            if p < 1:
                self.seats[n].grain += 30.0
            share = self.write(n, 100, Terms(f'{RENT / 100} * sales("{n}")', 1, 400), f"a share in {n}", free=True)
            self.move(self.contracts[share], n, INVESTORS[i % 2], 100)
            self.contracts[share].price = 0.8
            loan = self.write(n, 30, Terms("1.08", 11 - p if p else 1, 11 - p if p else 1), f"a loan to {n}", free=True)
            self.move(self.contracts[loan], n, BANK, 30)
            self.contracts[loan].price = 1.0
        notes = self.write(BANK, 400, Terms("1", 1, 400, on_demand=True), "a note of the bank: one coin, whenever you ask", free=True)
        self.contracts[notes].price = 1.0
        for n in (*WORKERS, *INVESTORS):
            self.move(self.contracts[notes], BANK, n, 25)
        for name in ("Ash", "Dune"):
            day = next(d for d in range(1, 11) if self.phase(name, d) == CYCLE - 1)
            c = self.write("Lark", 1, Terms(f'max(0, 60 - harvest("{name}")) * price', day, day), f"insurance of {name}'s harvest", free=True)
            self.move(self.contracts[c], "Lark", name, 1)
            self.contracts[c].price = 5.0
        for a in self.seats:  # everybody knows the bank for money, the dealers for grain, and workers know the farms for work
            for b, business in ((BANK, "contracts"), *((d, "grain") for d in DEALERS), *((f, "hours") for f in FARMS if a in WORKERS)):
                if a != b:
                    self.met[frozenset((a, b)), business] = 0
        for k in list(self.common):
            self.common[k] = 3


def plain(b):
    return {k: v for k, v in (("coin", round(b.coin, 3)), ("grain", round(b.grain, 3)), ("hours", round(b.hours, 3)), ("contracts", dict(b.contracts)), ("promise", b.promise and (b.promise[0], b.promise[1].pays, b.promise[1].last))) if v}
