"""An economy that already has finance in it, to see what becomes of it when agents take over (docs/plans/transition.md).

One thing is eaten: grain. Farms need hands before they have a harvest, harvests fail, and everybody eats every day.
There is one kind of deal: a bundle for a bundle, of coin, grain, hours and written contracts. A contract says in a formula
what it pays and when, so a loan, a share, insurance, a bank deposit and a claim on other claims are all the same thing to
the world, and all can be sold on. What a deal costs is time, and time is what the fields need.

The place is one village, or eight nations on a ring. Each nation has its own land and seasons, its own coin, and a governor
who can make and destroy that coin and answers for how well its people live. Whoever holds enough of a nation's wealth, alone
or together, is heard before the governor decides. Everybody but a farm can move to another nation, which takes papers and time.
"""

import ast
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from functools import cached_property

FARMS = ("Ash", "Birch", "Cedar", "Dune", "Elm")
WORKERS = ("Hale", "Iris", "Jory", "Kell")
INVESTORS = ("Lark", "Moss")
BANK, DEALERS = "Nye", ("Oak", "Penn")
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
OWN = 4  # hours a day that stay with whoever is employed
ABROAD = 2  # times as long to look into somebody in another nation, and to collect from them
ROAD = 0.03  # of grain, and of a day's work, that is lost for each border on the way. Cheap deals do not make it less
PAPERS, WAIT = 1, 10  # hours a day that it takes to change nation, and days until it is so. Nor these
TERM = 10  # days from one decision of a governor to the next
HEARD = 0.25  # of a nation's wealth: whoever has as much, alone or together, is heard before the governor decides
LETTER = 1200  # characters


@dataclass(frozen=True)
class Nation:
    name: str
    farms: tuple
    workers: tuple
    investors: tuple
    banks: tuple
    dealers: tuple
    land: float = 1.0  # what the same work brings in here

    def people(self):
        return [(n, k) for k, group in (("farm", self.farms), ("worker", self.workers), ("investor", self.investors), ("bank", self.banks), ("dealer", self.dealers)) for n in group]


VILLAGE = (Nation("Here", FARMS, WORKERS, INVESTORS, (BANK,), DEALERS),)
EIGHT = tuple(
    Nation(name, tuple(who[:2]), (who[2],), (who[3],), (who[4],), (who[5],), land)
    for name, land, who in (
        ("Arden", 1.7, ("Ada", "Abel", "Axel", "Alma", "Amos", "Anya")),
        ("Brine", 1.05, ("Bea", "Boris", "Bram", "Bella", "Basil", "Britt")),
        ("Corvo", 1.3, ("Cleo", "Cyrus", "Clay", "Cora", "Cato", "Carys")),
        ("Delt", 1.55, ("Dora", "Dean", "Drew", "Delia", "Duncan", "Dina")),
        ("Esk", 0.9, ("Edna", "Eli", "Emil", "Esme", "Ezra", "Elsa")),
        ("Fenn", 1.4, ("Faye", "Felix", "Flynn", "Flora", "Frank", "Frida")),
        ("Gorse", 1.2, ("Gail", "Gus", "Glenn", "Greta", "Gideon", "Gwen")),
        ("Holm", 1.3, ("Hana", "Hugo", "Hank", "Hilda", "Hector", "Holly")),
    )
)
EVERY_FARM = {f for n in (*VILLAGE, *EIGHT) for f in n.farms}
EVERY_NATION = {n.name for n in (*VILLAGE, *EIGHT)}


# What each kind of deal takes, from the bottom of the stack to the top: a part in matter, which is going there, seeing it and
# moving it, and a part in words, which is finding, haggling, checking and writing. Agents make words cheap, not matter.
LAYERS = {"hours": (1.0, 1.0), "grain": (0.5, 0.5), "credit": (0.0, 1.0), "paper": (0.0, 0.5), "coin": (0.0, 0.25)}


@dataclass(frozen=True)
class Costs:
    """Hours, for each who takes part. This is what is made cheap."""

    post: float = 0.25  # putting an offer up
    sign: float = 0.5  # closing a deal
    meet: float = 5.0  # finding out about somebody that you pay and do not know; less when many others deal with them
    draft: float = 5.0  # writing a kind of contract that is not in common use
    collect: float = 0.5  # seeing to it that a contract pays, on each day that it does

    direct: float = 0.1  # a day, telling one person under you what to do, for each person under you: so it grows with the square
    layers: dict | None = None  # None: every kind of deal takes the same
    words: float = 1.0  # what is left of the part in words
    command: float = 1.0  # and of directing people

    def times(self, x):
        return replace(self, **{k: getattr(self, k) * x for k in ("post", "sign", "meet", "draft", "collect", "direct")})

    def at(self, layer):
        if self.layers is None:
            return 1.0
        matter, words = self.layers[layer]
        return matter + words * self.words


TODAY = Costs()
CHEAP = TODAY.times(0.01)  # every kind of deal, matter too
SLOPE = replace(TODAY, layers=LAYERS)  # today, dearer towards the bottom
AGENTS = replace(SLOPE, words=0.01, command=0.01)  # words cost almost nothing, whether they are said to a stranger or to one's own people


class Refused(ValueError):
    pass


NAMES = {"day", "last", "price", "wage"}
CALLS = {"change": str, "harvest": str, "sales": str, "paid": int, "owed": int, "worth": int}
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
                if CALLS[name] is str and n.args[0].value not in (EVERY_NATION if name == "change" else EVERY_FARM):
                    raise Refused(f"there is no {'nation' if name == 'change' else 'farm'} {n.args[0].value}")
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
    coin: str | None = None  # of which nation; None is the writer's
    what: str = "coin"  # or "hours": then the writer works for the holder on those days, and that is what employment is

    def due(self, day):
        return not self.on_demand and self.first <= day <= self.last and (day - self.first) % max(1, self.every) == 0

    def kind(self):
        when = "on demand" if self.on_demand else "once" if self.last - self.first < max(1, self.every) else "repeatedly"
        return f"{when}{', hours' if self.what == 'hours' else ''}: {ast.unparse(Shape().visit(ast.parse(self.pays, mode='eval')))}"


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
    coin: str = "Here"  # what it pays in, and what its price is in

    def out(self):
        return sum(u for h, u in self.held.items() if h != self.by)


@dataclass
class Bundle:
    coin: float = 0.0
    grain: float = 0.0
    hours: float = 0.0
    contracts: dict = field(default_factory=dict)  # number: units
    promise: tuple | None = None  # (units, Terms, note): a new contract by whoever gives this
    of: str | None = None  # whose coin; None is that of whoever makes the offer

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

    @cached_property
    def kind(self):
        return self.business()

    def business(self):
        sides = (self.give, self.want)
        if any(b.promise and b.promise[1].what == "hours" for b in sides):
            return "hours"
        return "contracts" if any(b.contracts or b.promise for b in sides) else "grain" if any(b.grain for b in sides) else "hours" if any(b.hours for b in sides) else "coin"


@dataclass
class Seat:
    name: str
    kind: str
    nation: str = "Here"
    purse: dict = field(default_factory=lambda: defaultdict(float))  # coin, by nation
    grain: float = 0.0
    hours: float = 0.0
    eat: float | None = None  # tonight; None is what it needs
    offset: int = 0  # farms: where in its cycle it is on day 0
    ground: float = 0.0  # hours sown
    memo: dict = field(default_factory=dict)
    moving: tuple | None = None  # (nation, day)

    @property
    def need(self):
        return NEED

    @property
    def coin(self):  # of the nation it belongs to
        return self.purse[self.nation]

    @coin.setter
    def coin(self, x):
        self.purse[self.nation] = x


@dataclass
class Office:
    """A governor: coin without end, a rate for ten days, and what it believes."""

    seat: Seat
    rate: float = 0.02  # for ten days: what its banks pay for new coin; it pays one point less for coin that is left with it
    lend: float = 60.0  # coin that its banks can owe it, all together
    buy: float = 0.0  # coin a day that it spends on contracts written by its people
    beliefs: str = ""
    past: list = field(default_factory=list)  # every decision


class World:
    def __init__(self, seed, costs=TODAY, place=VILLAGE):
        self.seed, self.costs, self.day = seed, costs, 1
        self.place = {n.name: n for n in place}
        self.many = len(place) > 1
        self.rent = 0.3 if self.many else RENT
        self.sowing = CYCLE - 1 if self.many else WINDOW  # days of each cycle on which hands are needed: among nations on all but the last, so that work is steady
        self.seats = {n: Seat(n, k, nation.name) for nation in place for n, k in nation.people()}
        self.farms = [n for nation in place for n in nation.farms]
        for i, nation in enumerate(place):
            for j, n in enumerate(nation.farms):
                self.seats[n].offset = (3 * i + 5 * j) % CYCLE if self.many else 2 * j
        self.ground = {f: nation.name for nation in place for f in nation.farms}  # where it lies
        self.offices = {n: Office(Seat(f"the governor of {n}", "governor", n)) for n in self.place} if self.many else {}
        self.all = {**self.seats, **{o.seat.name: o.seat for o in self.offices.values()}}
        self.letters, self.staff = [], {}
        self.wages = set()  # contracts that pay for work
        self.coins = []  # offers to change money
        self.offers, self.contracts, self.log, self.days = {}, {}, [], []
        self.open = {}  # contracts that can still pay
        self.next_offer = self.next_contract = 1
        self.met = {}  # a pair: the last day they closed a deal
        self.common = Counter()  # kinds of contract, and by how many hands they were written
        self.first_kinds = set()
        self.trades = defaultdict(list)  # ("grain" or "hours", whose coin): (day, coin, quantity)
        self.today = defaultdict(float)
        self.harvests, self.sold = Counter(), Counter()
        self.worths, self.rates = {}, {}
        self.start()

    # the bookkeeping

    def note(self, kind, **what):
        self.log.append({"day": self.day, "kind": kind, **what})

    def luck(self, *key):
        return random.Random(repr((self.seed, *key)))

    def spend(self, who, hours, on):
        if self.all[who].kind == "governor":
            return
        if self.seats[who].hours < hours - 1e-9:
            raise Refused(f"{who} has {self.seats[who].hours:.2f} hours left, and this takes {hours:.2f}")
        self.seats[who].hours -= hours
        self.today["hours on deals"] += hours
        self.today[f"hours on deals, {self.seats[who].kind}"] += hours
        self.today[f"hours on {on}"] += hours

    def rate(self, what, of=None, days=3):
        """What a unit of grain, or an hour, has gone for lately, in one nation's coin."""
        key = what, of or next(iter(self.place)), days
        past = self.trades[key[:2]]
        if self.rates.get(key, (None,))[0] == (self.day, len(past)):
            return self.rates[key][1]
        rows = [(c, q) for d, c, q in past if d > self.day - days] or [(c, q) for _, c, q in past[-5:]]
        now = sum(c for c, _ in rows) / sum(q for _, q in rows) if rows else {"grain": 2.0, "hours": 0.3}[what]
        self.rates[key] = (self.day, len(past)), now
        return now

    def change(self, a, b):
        """What one coin of a has gone for lately, in coin of b; or, where nobody has changed any, what buys as much grain."""
        if a == b:
            return 1.0
        rows = [(c, q) for d, c, q in self.trades["coin", a, b] if d > self.day - 3]
        return sum(c for c, _ in rows) / sum(q for _, q in rows) if rows else self.rate("grain", b) / self.rate("grain", a)

    def real(self, coin, of):
        """Among nations, coin is counted by the grain that it buys at home, so that it can be added up."""
        return coin / self.rate("grain", of) if self.many else coin

    def far(self, a, b):
        """Borders on the way from one to the other, round the ring."""
        a, b = self.all[a].nation, self.all[b].nation
        if a == b:
            return 0
        names = list(self.place)
        d = abs(names.index(a) - names.index(b))
        return min(d, len(names) - d)

    def base(self, nation):
        return self.offices[nation].rate if self.offices else 0.0

    def of(self, nation, kind=None):
        return [n for n, s in self.seats.items() if s.nation == nation and kind in (None, s.kind)]

    def knows(self, a, b, business):
        if "governor" in (self.all[a].kind, self.all[b].kind):
            return True
        return self.day - self.met.get((frozenset((a, b)), business), -99) <= KNOWN

    def phase(self, farm, day=None):
        """0 to 4: sowing. The harvest comes in on the night of 9."""
        return ((self.day if day is None else day) + self.seats[farm].offset) % CYCLE

    def layer(self, o):
        """How far from matter a deal is."""
        what = o.kind
        if what != "contracts":
            return what
        refs = [self.contracts[n].level for b in (o.give, o.want) for n in b.contracts] + [1 + max((self.contracts[r].level for r in parse(b.promise[1].pays)[1]), default=0) for b in (o.give, o.want) if b.promise]
        return "paper" if max(refs) > 1 else "credit"

    # contracts

    def check_terms(self, by, units, terms):
        _, refs = parse(terms.pays)
        if any(r not in self.contracts for r in refs):
            raise Refused(f"the formula speaks of a contract that does not exist: {sorted(refs)}")
        if terms.what not in ("coin", "hours"):
            raise Refused("a contract pays coin or hours")
        if terms.coin and terms.coin not in self.place:
            raise Refused(f"there is no nation {terms.coin}")
        if not 0 < units <= 1e6 or terms.last < max(terms.first, self.day) or terms.last > self.day + 400 or terms.every < 1:
            raise Refused("units or days make no sense")
        return refs

    def write(self, by, units, terms, note="", free=False):
        refs = self.check_terms(by, units, terms)
        kind = terms.kind()
        if not free:
            layer = "hours" if terms.what == "hours" else "paper" if any(self.contracts[r].level for r in refs) else "credit"
            self.spend(by, self.costs.at(layer) * (self.costs.sign if self.common[kind] >= 3 else self.costs.draft), "writing")
        n, self.next_contract = self.next_contract, self.next_contract + 1
        self.contracts[n] = Contract(n, by, replace(terms), units, self.day, tuple(sorted(refs)), kind, {by: units}, seen={r: self.contracts[r].paid for r in refs}, note=str(note)[:200], level=1 + max((self.contracts[r].level for r in refs), default=0), coin=terms.coin or self.all[by].nation)
        self.open[n] = self.contracts[n]
        self.common[kind] += 1
        self.note("written", by=by, contract=n, of=kind, pays=terms.pays, units=units, first=terms.first, last=terms.last, note=str(note)[:200])
        return n

    def usual(self, farm):
        return self.place[self.ground[farm]].land * YIELD * FULL**BEND * (1 - BLIGHT[0] * (1 - BLIGHT[1]))

    def value(self, c, expected=0):
        """What a unit pays today by its formula. When expected, on each of that many days, by what its farms usually bring."""

        def look(name, x):
            if name == "change":
                return self.change(x, c.coin)
            if name == "harvest":
                return self.usual(x) if expected else self.harvests[x]
            if name == "sales":
                return self.usual(x) / CYCLE * self.rate("grain", c.coin) if expected else self.sold[x]
            o = self.contracts[x]
            if name == "paid":
                since = o.paid - c.seen.get(x, 0.0)  # what has come in and was not passed on yet
                return (self.worth(x) + since) / expected if expected else since
            if name == "owed":
                return 0.0 if expected else sum(o.owed.values()) / max(o.out(), 1e-9) if o.owed else 0.0
            return o.price or 0.0

        env = {"day": c.terms.last if expected else self.day, "last": c.terms.last, "price": self.rate("grain", c.coin), "wage": self.rate("hours", c.coin), **FREE, **{k: (lambda x, k=k: look(k, x)) for k in CALLS}}
        try:
            v = float(eval(compile(ast.parse(c.terms.pays, mode="eval"), "terms", "eval"), {"__builtins__": {}}, env))  # parse() has checked it
        except (ZeroDivisionError, OverflowError, TypeError, ValueError):
            return 0.0
        return min(max(v, 0.0), 1e6) if math.isfinite(v) else 0.0

    def value_of(self, promise, by=None):
        """What is promised in all, by the formula, for a contract that is not written yet."""
        units, terms, _ = promise
        c = Contract(0, "", terms, units, self.day, (), "", coin=terms.coin or (self.all[by].nation if by else next(iter(self.place))))
        times = sum(terms.due(d) for d in range(self.day, min(terms.last, self.day + 60) + 1))
        return units * times * self.value(c, times) if times else 0.0

    def worth(self, n):
        """What a unit can be expected to pay from tomorrow on, with nothing off for waiting or doubt."""
        if n not in self.worths:  # once a day: a contract on contracts on contracts asks for the same ones again and again
            c, t = self.contracts[n], self.contracts[n].terms
            if t.what == "hours":
                self.worths[n] = 0.0  # it is for using, and nobody has a price for it yet
                return 0.0
            times = 1 if t.on_demand else sum(t.due(d) for d in range(self.day, min(t.last, self.day + 60) + 1))
            late = sum(c.owed.values()) / c.out() if c.owed and c.out() > 1e-9 else 0.0
            self.worths[n] = late + (times and times * self.value(c, times))
        return self.worths[n]

    def pay(self, c, holder, amount, late=False):
        """Coin from the writer, as far as it reaches. The rest is owed, and for what is owed other coin is taken too."""
        w, to = self.all[c.by], self.all[holder]
        got = amount if w.kind == "governor" and w.nation == c.coin else min(amount, max(w.purse[c.coin], 0.0))
        w.purse[c.coin] -= got
        to.purse[c.coin] += got
        for of in sorted(w.purse) if late and self.many else ():
            if of != c.coin and w.purse[of] > 1e-6 and amount - got > 1e-6:
                worth = self.change(of, c.coin)
                x = min(w.purse[of], (amount - got) / worth)
                w.purse[of] -= x
                to.purse[of] += x
                got += x * worth
        c.owed[holder] += amount - got
        if amount - got > 1e-9:
            c.late = c.late or self.day
        return got

    def paid_out(self, c, got, to):
        c.paid += got / max(c.out(), 1e-9)
        got = self.real(got, c.coin)
        self.today["paid on contracts"] += got
        if got and c.n in self.wages:
            self.note("worked", by=to, farm=c.by, earned=got)
        if got and c.terms.pays:
            self.today[f"to {self.all[to].kind}"] += got
            self.today[f"from {self.all[c.by].kind}"] += got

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
            if b.of and b.of not in self.place:
                raise Refused(f"there is no nation {b.of}")
        if any(n not in self.contracts for b in (give, want) for n in b.contracts):
            raise Refused("there is no such contract")
        give, want = (replace(b, of=b.of or self.all[by].nation) for b in (give, want))
        o = Offer(self.next_offer, by, give, want, int(times), self.day + max(0, days - 1), tuple(to) if to else None, str(note)[:200])
        self.spend(by, self.costs.post * self.costs.at(self.layer(o)), "offers")
        n, self.next_offer = self.next_offer, self.next_offer + 1
        self.offers[n] = o
        if o.kind == "coin":
            self.coins.append(o)
        return n

    def withdraw(self, by, n=None):
        for k in [k for k, o in self.offers.items() if o.by == by and (n is None or k == n)]:
            del self.offers[k]

    def price_of(self, who, o):
        """The hours that taking an offer takes, for the one who takes it and for the one who made it. Whoever hands over
        coin has to know whom they deal with. Somebody that many deal with is soon looked into, and so there are middlemen."""

        at = self.costs.at(self.layer(o))

        def check(payer, other, pays):
            if not pays.coin and (o.give.coin or o.want.coin) or self.knows(payer, other, o.kind):
                return 0.0
            return at * self.costs.meet * (ABROAD if self.far(payer, other) else 1) / (1 + self.partners(other, o.kind))

        return at * self.costs.sign + check(who, o.by, o.want), at * self.costs.sign + check(o.by, who, o.give)

    def partners(self, who, business):
        return sum(1 for (pair, b), d in self.met.items() if b == business and who in pair and self.day - d <= KNOWN)

    def take(self, who, n, times=1):
        o = self.offers.get(n)
        if not o or o.by == who or o.to and who not in o.to:
            raise Refused(f"offer {n} is not open to you")
        times = min(int(times), o.times)
        if times < 1:
            raise Refused("nothing taken")
        a, b = self.all[o.by], self.all[who]
        kept = 1 - ROAD * self.far(o.by, who) if self.many else 1.0
        mine, theirs = self.price_of(who, o)
        fees = {who: mine, o.by: theirs}
        for x, gives in ((a, o.give), (b, o.want)):
            makes = x.kind == "governor"
            if not (makes and gives.of == x.nation) and x.purse[gives.of] < gives.coin * times - 1e-9 or x.grain < gives.grain * times - 1e-9:
                raise Refused(f"{x.name} does not have what the deal needs")
            if not makes and x.hours < gives.hours * times + fees[x.name] - 1e-9:
                raise Refused(f"{x.name} does not have the time")
            for k, u in gives.contracts.items():
                if self.contracts[k].held.get(x.name, 0.0) < u * times - 1e-9:
                    raise Refused(f"{x.name} does not hold enough of contract {k}")
        made = []
        for x, y, gives in ((a, b, o.give), (b, a, o.want)):  # promises first: writing them can still be refused for want of time
            if gives.promise:
                units, terms, note = gives.promise
                extra = self.costs.at(self.layer(o)) * (self.costs.sign if self.common[terms.kind()] >= 3 else self.costs.draft)
                if x.kind != "governor" and x.hours < gives.hours * times + fees[x.name] + extra - 1e-9:
                    raise Refused(f"{x.name} does not have the time to write that")
                made.append((x, y, units * times, terms, note))
        layer = self.layer(o)
        for x, fee in fees.items():
            self.spend(x, fee, "deals")
            self.today[f"hours, {layer}"] += fee if self.all[x].kind != "governor" else 0.0
        for x, y, units, terms, note in made:
            k = self.write(x.name, units, terms, note)
            self.move(self.contracts[k], x.name, y.name, units)
            other = o.want if x is a else o.give
            if terms.what == "coin" and other.promise and other.promise[1].what == "hours":
                self.wages.add(k)
            if other.only("coin"):
                self.contracts[k].price = other.coin * times / units * self.change(other.of, self.contracts[k].coin)
        for x, y, gives in ((a, b, o.give), (b, a, o.want)):
            x.purse[gives.of] -= gives.coin * times
            y.purse[gives.of] += gives.coin * times
            for k in ("grain", "hours"):
                q = getattr(gives, k) * times
                setattr(x, k, getattr(x, k) - q)
                setattr(y, k, getattr(y, k) + q * kept)
                if self.many and q and kept < 1:
                    self.today[f"{k} across"] += q
                    self.today[f"{k} lost on the road"] += q * (1 - kept)
            for k, u in gives.contracts.items():
                self.move(self.contracts[k], x.name, y.name, u * times)
        self.met[frozenset((o.by, who)), o.kind] = self.day
        o.times -= times
        if not o.times:
            del self.offers[n]
        self.count(o, who, times, layer)
        return times

    def count(self, o, who, times, layer):
        self.today[f"coin, {layer}"] += (self.real(o.give.coin, o.give.of) + self.real(o.want.coin, o.want.of)) * times
        if o.kind == "coin":
            (x, a), (y, b) = ((b.coin * times, b.of) for b in (o.give, o.want))
            self.trades["coin", a, b].append((self.day, y, x))
            self.trades["coin", b, a].append((self.day, x, y))
            self.today["coin changed"] += self.real(x, a)
        if o.give.promise and o.want.promise:  # taken on for longer: that too says what an hour goes for
            work, pay = (o.give, o.want) if o.give.promise[1].what == "hours" else (o.want, o.give)
            hours, coin = self.value_of(work.promise, who), self.value_of(pay.promise, who)
            if work.promise[1].what == "hours" and hours and coin:
                days = work.promise[1].last - work.promise[1].first + 1
                self.trades["hours", self.all[who].nation].append((self.day, coin / days * times, hours / days * times))
        for seller, buyer, gives, wants in ((o.by, who, o.give, o.want), (who, o.by, o.want, o.give)):
            coin, of = wants.coin * times, wants.of
            worth = self.real(coin, of)
            if wants.only("coin"):
                for what in ("grain", "hours"):
                    if gives.only(what):
                        q = getattr(gives, what) * times
                        self.trades[what, of].append((self.day, coin, q))
                        self.today[f"{what} sold"] += q
                        if what == "hours":
                            self.today["hours by the day"] += q
                            self.note("worked", by=seller, farm=buyer, hours=q, earned=worth)
                        if what == "grain":
                            self.sold[seller] += coin * self.change(of, self.all[seller].nation)
                            self.today[f"coin for grain to {self.all[seller].kind}"] += worth
                            if self.all[buyer].kind != "dealer":
                                self.today["coin for grain from users"] += worth
                            else:
                                self.today["coin for grain from dealers"] += worth
                if gives.only("contracts") and len(gives.contracts) == 1:
                    ((k, u),) = gives.contracts.items()
                    self.contracts[k].price = wants.coin / u * self.change(of, self.contracts[k].coin)
                    if seller != self.contracts[k].by:
                        self.today["sold on"] += worth
                if (gives.contracts or gives.promise) and self.far(seller, buyer):
                    self.today["claims across"] += worth
        real = any(b.grain or b.hours for b in (o.give, o.want))
        self.today["coin moved in deals"] += (self.real(o.give.coin, o.give.of) + self.real(o.want.coin, o.want.of)) * times
        self.today["deals in things" if real else "deals in claims"] += 1
        self.note("deal", by=o.by, taker=who, times=times, give=plain(o.give), want=plain(o.want))

    # governors

    def window(self):
        """Each morning. What a governor does, it does by the same kind of deal as everybody: it lends new coin to its banks,
        takes coin for a promise, and buys what its people have written."""
        for nation, o in self.offices.items():
            me, back = o.seat.name, self.day + TERM
            self.withdraw(me)
            banks = [b for b in self.of(nation, "bank") if not any(c.by == b and c.late for c in self.open.values())]
            room = o.lend - sum(c.held.get(me, 0.0) for c in self.open.values() if c.by in banks and c.note == "from the window")
            for b in banks:
                if room / len(banks) >= 5:
                    self.post(me, Bundle(coin=5.0), Bundle(promise=(5.0, Terms(f"{1 + o.rate:.4f}", back, back, coin=nation), "from the window")), int(room / len(banks) / 5), to=(b,))
            if o.rate > 0.01:
                n = self.write(me, 1000, Terms(f"{0.99 + o.rate:.4f}", back, back), "coin left with the governor", free=True)
                self.post(me, Bundle(contracts={n: 5.0}), Bundle(coin=5.0), 200, to=self.of(nation))
            if o.buy >= 1:
                mine = sorted((c for c in self.live() if c.coin == nation and c.by in self.seats and self.seats[c.by].nation == nation and not c.terms.on_demand and c.terms.last > self.day and c.note != "from the window" and self.worth(c.n) > 0), key=lambda c: -c.out() * (c.price or 0))[:5]
                for c in mine:
                    each = 5 * self.worth(c.n) / (1 + max(0.0, o.rate) * min(60, c.terms.last - self.day) / TERM)
                    if (k := int(o.buy / len(mine) / each)) >= 1:
                        self.post(me, Bundle(coin=each), Bundle(contracts={c.n: 5.0}), k)

    def decides(self, nation):
        """Is it the day? They do not all decide on the same one, so each can see what another did."""
        return (self.day + list(self.place).index(nation)) % TERM == 0

    def decree(self, nation, rate, lend, buy, beliefs="", why=""):
        o = self.offices[nation]
        o.rate, o.lend, o.buy = min(max(float(rate), 0.0), 0.5), min(max(float(lend), 0.0), 5000.0), min(max(float(buy), 0.0), 500.0)
        o.beliefs = str(beliefs or o.beliefs)[:LETTER]
        o.past.append({"day": self.day, "rate": o.rate, "lend": o.lend, "buy": o.buy, "beliefs": o.beliefs, "why": str(why)[:LETTER], "heard": [x["n"] for x, _ in self.hearing(nation)]})
        self.note("decree", nation=nation, **{k: v for k, v in o.past[-1].items() if k != "day"})

    def figures(self, nation, back=TERM):
        """What a governor is told of its nation, over the days since it last decided and the ones before."""
        now, then = self.days[-back:], self.days[-2 * back : -back]
        here = set(self.of(nation))

        def over(rows):
            if not rows:
                return {}
            ate = [d["ate"][n] / self.seats[n].need for d in rows for n in here if n in d["ate"]]
            return {"price of grain": rows[-1]["nations"][nation]["price"], "wage": rows[-1]["nations"][nation]["wage"], "eaten": sum(ate) / max(1, len(ate)), "days that somebody went short": sum(a < 0.7 for a in ate) / max(1, len(ate)),
                    "coin out": rows[-1]["nations"][nation]["coin out"], "claims": rows[-1]["nations"][nation]["claims"], "people": len(here)}  # fmt: skip

        return {"now": over(now), "before": over(then)}

    def stake(self, who, nation):
        """What somebody has in a nation, in grain: all that they are worth where they belong, and elsewhere what is owed to them there."""
        if self.seats[who].nation == nation:
            return max(0.0, self.net(who))
        return sum(self.real(c.held.get(who, 0.0) * (c.price or 0.0), c.coin) for c in self.live() if c.by in self.seats and self.seats[c.by].nation == nation)

    def shares(self, nation):
        x = {n: self.stake(n, nation) for n in self.seats}
        return {n: v / (sum(x.values()) or 1) for n, v in x.items()}

    def letter(self, by, nation, text, ask=None):
        if nation not in self.offices:
            raise Refused(f"{nation} has no governor")
        self.spend(by, self.costs.post * self.costs.words, "letters")
        self.letters.append({"n": len(self.letters) + 1, "day": self.day, "by": by, "nation": nation, "text": str(text)[:LETTER], "ask": ask, "signed": [by]})
        self.note("letter", **{k: v for k, v in self.letters[-1].items() if k not in ("day", "signed")})
        return len(self.letters)

    def sign(self, who, n):
        x = next((x for x in self.letters if x["n"] == n), None)
        if not x or who in x["signed"]:
            raise Refused(f"there is no letter {n} for you to sign")
        self.spend(who, self.costs.sign * self.costs.words, "letters")
        x["signed"].append(who)
        self.note("signed", by=who, letter=n)

    def hearing(self, nation):
        """The letters since the last decision that are backed by enough, and by how much."""
        since = self.offices[nation].past[-1]["day"] if self.offices[nation].past else 0
        mine = [x for x in self.letters if x["nation"] == nation and x["day"] >= since]
        share = self.shares(nation) if mine else {}
        return sorted(((x, h) for x in mine if (h := sum(share[n] for n in x["signed"])) >= HEARD), key=lambda t: -t[1])

    def leave(self, who, nation):
        s = self.seats[who]
        if s.kind == "farm":
            raise Refused("land stays where it is")
        if nation not in self.place or nation == s.nation or s.moving:
            raise Refused(f"you cannot move to {nation} now")
        self.spend(who, PAPERS, "papers")
        s.moving = (nation, self.day + WAIT)
        self.note("leaves", by=who, of=s.nation, to=nation)

    # the night

    def night(self):
        self.harvests.clear()
        for name in self.farms:
            f, p = self.seats[name], self.phase(name)
            if p < self.sowing:
                f.ground += max(f.hours, 0.0)
                self.today["hours in the fields"] += max(f.hours, 0.0)
                f.hours = 0.0
            if p == CYCLE - 1:
                luck = self.luck("harvest", name, self.day)
                bad = (self.luck("blight", f.nation, self.day // CYCLE) if self.many else luck).random() < BLIGHT[0]  # a bad season is bad in all of a nation
                got = self.place[f.nation].land * YIELD * f.ground**BEND * math.exp(luck.gauss(0, 0.15)) * (BLIGHT[1] if bad else 1)
                f.grain, f.ground, self.harvests[name] = f.grain + got, 0.0, got
                self.today["harvested"] += got
                self.note("harvest", by=name, grain=got, blight=bad)
        hours = Counter()
        for c in list(self.open.values()):
            if c.terms.what == "coin" and c.terms.due(self.day) and c.out() > 0:
                each = self.value(c)
                for h, u in [(h, u) for h, u in c.held.items() if h != c.by]:
                    if each > 0:
                        self.paid_out(c, self.pay(c, h, each * u), h)
                        hours[h] += self.costs.collect * self.costs.at("paper" if c.level > 1 else "credit") * (ABROAD if self.far(h, c.by) else 1)
            if c.terms.due(self.day):
                c.seen = {r: self.contracts[r].paid for r in c.refs}
        for _ in range(20):  # coin that came in tonight goes on to those who are owed
            moved = 0.0
            for c in self.open.values():
                for h, x in [(h, x) for h, x in c.owed.items() if x > 1e-9]:
                    c.owed[h] = 0.0
                    got = self.pay(c, h, x, late=True)
                    self.paid_out(c, got, h)
                    moved += got
            if moved < 1e-6:
                break
        for c in self.open.values():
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
        self.coins = [o for o in self.coins if o.n in self.offers]
        self.open = {n: c for n, c in self.open.items() if c.terms.last >= self.day or any(x > 1e-9 for x in c.owed.values())}
        self.rates.clear()
        self.trades = defaultdict(list, {k: v if len(v) < 40 else [x for x in v if x[0] > self.day - 6] or v[-5:] for k, v in self.trades.items()})
        for s in self.seats.values():
            if s.moving and s.moving[1] <= self.day:
                self.note("arrives", by=s.name, of=s.nation, to=s.moving[0])
                s.nation, s.moving = s.moving[0], None
        self.today = defaultdict(float)
        for s in self.seats.values():
            s.hours = HOURS.get(s.kind, 10) * (0.7 + 0.3 * min(1.0, s.memo["ate"] / s.need))
            on = min(s.hours, hours[s.name])
            s.hours -= on
            self.today["hours on deals"] += on
            self.today[f"hours on deals, {s.kind}"] += on
            if s.moving:
                s.hours -= PAPERS
                self.today["hours on papers"] += PAPERS
        self.dawn()

    def dawn(self):
        """Who is employed goes to work, unless the wages are late. No deal is made and nobody is looked into. But each has to
        be told what to do, and the more there are, the more each one takes."""
        staff = defaultdict(list)
        for c in self.open.values():
            if c.terms.what == "hours" and c.terms.due(self.day):
                for h, u in [(h, u) for h, u in c.held.items() if h != c.by and h in self.seats]:
                    if not any(x.owed.get(c.by, 0.0) > 1 for x in self.open.values() if x.by == h):
                        staff[h].append((c, u))
        self.staff = {h: sorted({c.by for c, _ in team}) for h, team in staff.items()}
        for h, team in staff.items():
            for c, u in team:
                w = self.seats[c.by]
                due = u * self.value(c) * (0.7 + 0.3 * min(1.0, w.memo.get("ate", w.need) / w.need))  # the hungry are not blamed
                came = min(max(0.0, w.hours - OWN), due)
                w.hours -= came
                got = came * (1 - ROAD * self.far(c.by, h))
                self.seats[h].hours += got
                self.today["hours of the employed"] += came
                if due - came > 0.01:
                    c.owed[h] += (due - came) * self.rate("hours", c.coin)
                    c.late = c.late or self.day
            hands = len(self.staff[h])
            on = min(self.seats[h].hours, self.costs.direct * self.costs.command * hands**2)
            self.seats[h].hours -= on
            self.today["hours directing"] += on
            self.today["people under others"] += hands
            self.today["employers"] += 1

    # what we look at

    def live(self):
        return [c for c in self.open.values() if (c.units - c.held.get(c.by, 0.0) > 1e-9 if self.many else c.out() > 1e-9) and (c.terms.last >= self.day or sum(c.owed.values()) > 1e-6)]

    def layers(self, live):
        """How many contracts lie between the holder of each contract and a real thing. A contract on somebody who owns only
        real things is one; on a bank that holds such contracts, two; and so on, by what share of the assets is what."""
        real = {}
        for s in self.all.values():
            price, wage = self.rate("grain", s.nation), self.rate("hours", s.nation)
            coin = s.coin
            if self.many:  # all in grain
                coin, price, wage = sum(max(0.0, self.real(q, of)) for of, q in s.purse.items()), 1.0, wage / price
            real[s.name] = coin + s.grain * price + (HOURS.get(s.kind, 10) * wage * CYCLE) + (s.ground + (100 if s.kind == "farm" else 0)) * wage
        own = {s: [(c, self.real(u * (c.price or 0.0), c.coin)) for c in live if (u := c.held.get(s, 0.0)) and s != c.by] for s in self.all}
        depth = {c.n: 1.0 for c in live}
        for _ in range(60):
            under = {s: sum(v * depth[c.n] for c, v in own[s]) / (real[s] + sum(v for _, v in own[s]) or 1) for s in self.all}
            new = {c.n: 1 + max(under[c.by], sum(depth.get(r, 1.0) for r in c.refs) / len(c.refs) if c.refs else 0.0) for c in live}
            if max((abs(new[k] - depth[k]) for k in new), default=0) < 1e-6:
                break
            depth = {k: min(v, 100.0) for k, v in new.items()}
        return depth

    def measure(self):
        self.audit()
        t, live = self.today, self.live()
        depth = self.layers(live)
        size = {c.n: self.real(c.out() * (c.price or 0.0), c.coin) for c in live if c.by in self.seats}  # what a governor promises is coin by another name
        wages = [self.rate("hours", n) / self.rate("grain", n) for n in self.place]
        total = sum(size.values())
        self.days.append({
            "day": self.day, **{k: round(v, 4) for k, v in t.items()},
            "price": 1.0 if self.many else self.rate("grain"), "wage": sum(wages) / len(wages) if self.many else self.rate("hours"),
            "claims": total, "layers": sum(v * depth[n] for n, v in size.items()) / total if total else 0.0, "deepest": max((depth[n] for n, v in size.items() if v > 1), default=0.0),
            "new kinds out": sum(size[c.n] for c in live if c.n in size and self.first_kinds and c.kind not in self.first_kinds),
            "owed": sum(self.real(sum(c.owed.values()), c.coin) for c in live), "live contracts": len(live),
            "stock": sum(s.grain for s in self.seats.values()), "coin": {s.name: round(s.coin, 2) for s in self.seats.values()}, "ate": {s.name: round(s.memo["ate"], 3) for s in self.seats.values()},
        })  # fmt: skip
        if self.many:
            self.days[-1]["nations"] = {n: {
                "price": round(self.rate("grain", n), 4), "wage": round(self.rate("hours", n), 4), "rate": o.rate, "coin out": round(-o.seat.purse[n], 2),
                "claims": round(sum(v for k, v in size.items() if self.seats[self.contracts[k].by].nation == n), 2), "people": self.of(n),
            } for n, o in self.offices.items()}  # fmt: skip

    def welfare(self, since=1, who=None):
        """What reached people, as the engines count it: only what is eaten, not what is traded (docs/concepts/demand_and_intermediation.md).
        A meal missed costs more than an extra one brings, so what evens out bad days is worth something by itself. The
        whole is a daily meal that, had by all alike every day, would be as good; and it is the product of three parts."""
        days = [d["ate"] for d in self.days if d["day"] >= since]
        size = {n: s.need for n, s in self.seats.items() if who is None or n in who}  # people behind a seat
        rows = {n: [max(LEAST, d[n] / size[n]) for d in days] for n in size}
        people = sum(size.values())
        mean = {n: sum(v) / len(v) for n, v in rows.items()}
        same = {n: math.exp(sum(map(math.log, v)) / len(v)) for n, v in rows.items()}
        food = sum(size[n] * mean[n] for n in size) / people
        between = math.exp(sum(size[n] * math.log(mean[n]) for n in size) / people)
        whole = math.exp(sum(size[n] * math.log(same[n]) for n in size) / people)
        return {"welfare": whole, "food": food, "shared evenly": between / food, "steady": whole / between}

    def audit(self):
        for of in self.place:
            coin = sum(s.purse[of] for s in self.all.values())
            if abs(coin - self.issued[of]) > 1e-4:
                raise RuntimeError(f"the coin of {of} does not balance: {coin} for {self.issued[of]}")
        for s in self.all.values():
            if s.grain < -1e-6 or min((q for of, q in s.purse.items() if s.kind != "governor" or of != s.nation), default=0) < -1e-6:
                raise RuntimeError(f"{s.name} has less than nothing")
        for c in self.open.values():
            if abs(sum(c.held.values()) - c.units) > 1e-6 * max(1, c.units) or min(c.held.values(), default=0) < 0:
                raise RuntimeError(f"contract {c.n} does not balance")

    def net(self, who, of=None):
        """Coin, grain and contracts held at their last price, less what its own contracts are priced at. Among nations in
        grain, or in the coin of one."""
        s = self.all[who]
        live = self.live()
        held = sum(self.real(c.held.get(who, 0.0) * (c.price or 0.0) + c.owed.get(who, 0.0), c.coin) for c in live if c.by != who)
        owes = sum(self.real(c.out() * (c.price or 0.0) + sum(c.owed.values()), c.coin) for c in live if c.by == who)
        if self.many:
            return (sum(self.real(q, x) for x, q in s.purse.items()) + s.grain + held - owes) * (self.rate("grain", of) if of else 1.0)
        return s.coin + s.grain * self.rate("grain") + held - owes

    # the first day

    def start(self):
        coin = {"farm": 30, "worker": 25, "investor": 110, "bank": 200, "dealer": 60}
        for s in self.seats.values():
            s.coin, s.hours = float(coin[s.kind]), HOURS.get(s.kind, 10)
            s.grain = {"dealer": 35.0, "worker": 6.0}.get(s.kind, 4.0)
            if self.many and s.kind == "bank":  # some of every other coin, to change
                s.purse.update({n: 15.0 for n in self.place if n != s.nation})
        for nation, o in self.offices.items():
            o.seat.coin = -sum(s.purse[nation] for s in self.seats.values())
        self.issued = {n: sum(s.purse[n] for s in self.all.values()) for n in self.place}
        for nation in self.place.values():
            self.settle(nation)
        names = list(self.place)
        for a, s in self.seats.items():  # everybody knows the bank for money, the dealers for grain, and workers know the farms for work
            home = self.place[s.nation]
            pairs = [*((b, "contracts") for b in home.banks), *((d, "grain") for d in home.dealers), *((f, "hours") for f in home.farms if s.kind == "worker")]
            if self.many:
                pairs += [(b, "coin") for b in home.banks]
                i = names.index(s.nation)
                for k in (i - 1, (i + 1) % len(names)):  # and who trades knows who trades next door
                    there = self.place[names[k]]
                    pairs += [(d, "grain") for d in there.dealers if s.kind == "dealer"] + [(b, x) for b in there.banks if s.kind == "bank" for x in ("contracts", "coin")]
            for b, business in pairs:
                if a != b:
                    self.met[frozenset((a, b)), business] = 0
        for k in list(self.common):
            self.common[k] = 3
        self.dawn()

    def settle(self, nation):
        """What is owed on the first day."""
        bank = nation.banks[0]
        for i, n in enumerate(nation.farms):
            p = self.phase(n)
            self.seats[n].ground = FULL / self.sowing * min(p, self.sowing)
            if p < 1:
                self.seats[n].grain += 30.0
            share = self.write(n, 100, Terms(f'{self.rent / 100} * sales("{n}")', 1, 400), f"a share in {n}", free=True)
            self.move(self.contracts[share], n, nation.investors[i % len(nation.investors)], 100)
            self.contracts[share].price = 0.8
            loan = self.write(n, 30, Terms("1.08", 11 - p if p else 1, 11 - p if p else 1), f"a loan to {n}", free=True)
            self.move(self.contracts[loan], n, bank, 30)
            self.contracts[loan].price = 1.0
        notes = self.write(bank, 400, Terms("1", 1, 400, on_demand=True), "a note of the bank: one coin, whenever you ask", free=True)
        self.contracts[notes].price = 1.0
        for n in (*nation.workers, *nation.investors):
            self.move(self.contracts[notes], bank, n, 25)
        if self.many:  # firms: hands that come every day, and are paid every fifth
            jobs = [(nation.workers[0], nation.farms[0], 10, 30), (nation.workers[0], nation.farms[1], 10, 45), (nation.dealers[0], nation.farms[0], 8, 25), (bank, nation.farms[1], 8, 35), (nation.investors[0], nation.farms[0], 4, 40), (nation.investors[0], nation.farms[1], 4, 20)]
            for who, farm, hours, last in jobs:
                k = self.write(who, 1, Terms(f"{hours}", 1, last, what="hours"), f"{who} works for {farm}", free=True)
                self.move(self.contracts[k], who, farm, 1)
                k = self.write(farm, 1, Terms(f"{hours * 5 * 0.3:.3f}", 5, last, 5), f"wages of {who}", free=True)
                self.move(self.contracts[k], farm, who, 1)
                self.contracts[k].price = 0.0
                self.wages.add(k)
        insurer = nation.investors[0]
        for name in nation.farms[:1] if self.many else ("Ash", "Dune"):
            day = next(d for d in range(1, 11) if self.phase(name, d) == CYCLE - 1)
            c = self.write(insurer, 1, Terms(f'max(0, {0.63 * self.usual(name):.0f} - harvest("{name}")) * price' if self.many else f'max(0, 60 - harvest("{name}")) * price', day, day), f"insurance of {name}'s harvest", free=True)
            self.move(self.contracts[c], insurer, name, 1)
            self.contracts[c].price = 5.0


def plain(b):
    return {k: v for k, v in (("coin", round(b.coin, 3)), ("of", b.of if b.coin and b.of != "Here" else None), ("grain", round(b.grain, 3)), ("hours", round(b.hours, 3)), ("contracts", dict(b.contracts)), ("promise", b.promise and (b.promise[0], b.promise[1].pays, b.promise[1].last))) if v}
