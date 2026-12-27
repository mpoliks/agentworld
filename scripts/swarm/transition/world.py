"""An economy that already has finance in it, to see what becomes of it when agents take over (docs/plans/transition.md).

One thing is eaten: grain. Farms need hands before they have a harvest, harvests fail, and everybody eats every day.
There is one kind of deal: a bundle for a bundle, of coin, grain, hours and written contracts. A contract says in a formula
what it pays and when, so a loan, a share, insurance, a bank deposit and a claim on other claims are all the same thing to
the world, and all can be sold on. What a deal costs is time, and time is what the fields need.

The place is one village, or eight nations on a ring. Each nation has its own land and seasons, its own coin, and a governor
who can make and destroy that coin and answers for how well its people live. Whoever holds enough of a nation's wealth, alone
or together, is heard before the governor decides. Who runs no land at home can move to another nation, which takes papers and time.

Land can be sold, or let until a day, so one hand can run many farms. And a firm can be set up apart from any household and run by
an agent. It has no mouth and no hands: it burns a little, talks, and hires. Whoever set it up can stay its master, or let go of it.
"""

import ast
import math
import random
from collections import Counter, defaultdict
from dataclasses import dataclass, field, replace
from functools import cached_property

from scripts.swarm.transition.goods import Goods
from scripts.swarm.transition.minds import Minds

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
LOT, STAY = 4, 2  # hours a day that one pair of hands under somebody does; and days for which work must be promised to count as a job, and not as work by the day
ABROAD = 2  # times as long to look into somebody in another nation, and to collect from them
ROAD = 0.03  # of grain, and of a day's work, that is lost for each border on the way. Cheap deals do not make it less
PAPERS, WAIT = 1, 10  # hours a day that it takes to change nation, and days until it is so. Nor these
TERM = 10  # days from one decision of a governor to the next
HEARD = 0.25  # of a nation's wealth: whoever has as much, alone or together, is heard before the governor decides
LETTER = 1200  # characters
UPKEEP, VOICE = 0.5, 10  # grain a day that an agent burns to run a firm, and the hours that it has for words. Whatever is done with hands it must hire
NOTICE, QUIET = 600, 10  # characters of what is said, or written on a board; and days without a word until a board is gone
PAGE, OPENED = 1500, 4  # characters on a page of a notebook, and how many old pages somebody can have open
STILL = 10  # days without anything to burn until a firm is no more, and what it has goes to whoever it owes most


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
EVERYBODY = {p for n in (*VILLAGE, *EIGHT) for p, _ in n.people()}


# What each kind of deal takes, from the bottom of the stack to the top: a part in matter, which is going there, seeing it and
# moving it, and a part in words, which is finding, haggling, checking and writing. Agents make words cheap, not matter.
LAYERS = {"stuff": (1.0, 0.5), "things": (0.5, 0.5), "land": (1.0, 1.0), "hours": (1.0, 1.0), "grain": (0.5, 0.5), "credit": (0.0, 1.0), "paper": (0.0, 0.5), "coin": (0.0, 0.25), "words": (0.0, 0.25)}


@dataclass(frozen=True)
class Costs:
    """Hours, for each who takes part. This is what is made cheap."""

    post: float = 0.25  # putting an offer up
    sign: float = 0.5  # closing a deal
    meet: float = 5.0  # finding out about somebody that you pay and do not know; less when many others deal with them
    draft: float = 5.0  # writing a kind of contract that is not in common use
    collect: float = 0.5  # seeing to it that a contract pays, on each day that it does
    say: float = 0.25  # saying something, for each who hears it; or writing it up once for all who can read it. Only words
    look: float = 0.1  # finding an old page in one's own notebook. Only words too

    direct: float = 0.1  # a day, telling one pair of hands under you what to do, for each pair of hands under you: so it grows with the square
    layers: dict | None = None  # None: every kind of deal takes the same
    words: float = 1.0  # what is left of the part in words
    command: float = 1.0  # and of directing people
    led: float = 0.0  # but this part of directing people is being there, and stays
    each: bool = False  # work is agreed on with each pair of hands, as it is directed; or else once for a deal, however many come
    spare: float = 0.0  # hours that every household has more, each day: a windfall, to tell what comes of having time from what comes of cheap words
    stake: float = 0.0  # of the coin that is given for a promise: somebody has to stand for what could be lost, and that is worth more the more it is

    def times(self, x):
        return replace(self, **{k: getattr(self, k) * x for k in ("post", "sign", "meet", "draft", "collect", "say", "look", "direct")})

    def at(self, layer):
        if self.layers is None:
            return 1.0
        matter, words = self.layers[layer]
        return matter + words * self.words

    def lead(self):
        """What is left of directing people."""
        return self.led + (1 - self.led) * self.command

    def talk(self, layer):
        """The part of it that is only words."""
        return 1.0 if self.layers is None or layer is None else 1 - self.layers[layer][0] / (self.at(layer) or 1.0)


TODAY = Costs()
CHEAP = TODAY.times(0.01)  # every kind of deal, matter too
SLOPE = replace(TODAY, layers=LAYERS)  # today, dearer towards the bottom
AGENTS = replace(SLOPE, words=0.01, command=0.01)  # words cost almost nothing, whether they are said to a stranger or to one's own people
# No thumb on the scale: what an agent spends on words is not a number of ours but what its thinking burns, and in hours they take nothing. What stays is being there.
# For people both come to what they do in SLOPE. For agents it is about even whether a farm keeps five people on or finds them anew every day (control.py --even).
EVEN = replace(TODAY, layers={**LAYERS, "hours": (0.5, 1.5)}, led=0.4)
THOUGHT = replace(EVEN, words=0.0, command=0.0)
COVERED = replace(AGENTS, stake=0.02)  # and yet somebody must stand for the loss


class Refused(ValueError):
    pass


NAMES = {"day", "last", "price", "wage"}
CALLS = {"change": str, "harvest": str, "sales": str, "paid": int, "owed": int, "worth": int}
FREE = {"min": min, "max": max, "abs": abs}
OPS = (ast.Expression, ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.UnaryOp, ast.USub, ast.Compare, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq, ast.IfExp, ast.BoolOp, ast.And, ast.Or, ast.Constant, ast.Name, ast.Load, ast.Call)  # fmt: skip


def parse(text, known=()):
    """The formula, if it uses only what a contract can speak of; and the contracts that it speaks of. known: firms."""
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
                if CALLS[name] is str and n.args[0].value not in {"change": EVERY_NATION, "harvest": EVERY_FARM, "sales": EVERYBODY}[name] and not (name == "sales" and n.args[0].value in known):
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

    def days(self):
        return self.last - self.first + 1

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
    land: dict = field(default_factory=dict)  # whose farm it was on the first day: None for good, or the last day that it is let
    words: str = ""  # something that only whoever gets the bundle is told
    stuff: dict = field(default_factory=dict)  # name: units
    things: dict = field(default_factory=dict)  # number: None for good, or the last day that it is let
    pages: tuple = ()  # titles of pages in the notebook of whoever gives this: whoever gets it gets a copy
    reading: dict = field(default_factory=dict)  # a board of whoever gives this, to be read by whoever gets it: None for good, or the last day

    def only(self, what):
        return getattr(self, what) and not any(getattr(self, k) for k in ("coin", "grain", "hours", "contracts", "promise", "land", "words", "stuff", "things", "pages", "reading") if k != what)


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
        if any(b.land for b in sides):
            return "land"
        if any(b.promise and b.promise[1].what == "hours" for b in sides):
            return "hours"
        return "contracts" if any(b.contracts or b.promise for b in sides) else "things" if any(b.things for b in sides) else "stuff" if any(b.stuff for b in sides) else "grain" if any(b.grain for b in sides) else "hours" if any(b.hours for b in sides) else "words" if any(b.words or b.pages or b.reading for b in sides) else "coin"


@dataclass
class Field:
    """Land. It is called after the farm that it was on the first day, and what was promised out of it stays with it."""

    name: str
    nation: str
    offset: int  # where in its cycle it is on day 0
    owner: str
    run: str  # who sows it and has the harvest: its owner, or whoever it is let to
    until: int | None = None
    ground: float = 0.0  # hours sown
    last: float = 0.0  # harvest
    price: float = 0.0  # in grain, when it was last sold for coin


@dataclass
class Seat:
    name: str
    kind: str
    nation: str = "Here"
    purse: dict = field(default_factory=lambda: defaultdict(float))  # coin, by nation
    grain: float = 0.0
    hours: float = 0.0
    eat: float | None = None  # tonight; None is what it needs
    memo: dict = field(default_factory=dict)
    moving: tuple | None = None  # (nation, day)
    sow: dict = field(default_factory=dict)  # who runs several farms: how the hours are shared out among them; else by how good the land is
    grown: float = 0.0  # of the grain in store, what came from its own fields
    book: dict = field(default_factory=dict)  # a notebook: title: {"day", "text"}, the last that was written on at the end
    front: str = ""  # its front page
    open: tuple = ()  # (day, titles) of the old pages that lie open
    stock: dict = field(default_factory=lambda: defaultdict(float))  # stuffs
    # a firm apart from any household
    founder: str | None = None
    master: str | None = None  # who can give it orders and take it back; None is nobody
    charter: str = ""  # what it is for
    back: int | None = None  # until this day not even its master can
    voice: float = 0.0  # hours left for words
    still: int = 0  # days without anything to burn
    mind: object = None  # the agent that decides here, once agents have taken over

    @property
    def need(self):  # of the people behind it
        return 0.0 if self.kind == "firm" else NEED

    @property
    def burns(self):
        return UPKEEP if self.kind == "firm" else NEED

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


@dataclass
class Board:
    """A page that stays for as long as somebody writes on it."""

    name: str
    by: str
    top: str
    read: tuple | None  # names and nations; None: everybody. Whoever can write can read
    write: tuple | None
    last: int  # the day on which somebody last wrote on it
    notices: list = field(default_factory=list)
    paid: dict = field(default_factory=dict)  # who got to read it by a deal: until when, or None. That cannot be taken back


class World(Minds, Goods):
    def __init__(self, seed, costs=TODAY, place=VILLAGE, bond=40, local=False, stands=1, steady=False, dear=1.0):
        """bond: days for which people here take somebody on. local: offers are heard of at home, from people one deals with, and
        when they are meant for one, by scripts and models alike. stands: days that the offer of a model stays up. steady: there is work in a field on every day.
        dear: what thinking burns, in what it burns otherwise."""
        self.seed, self.costs, self.day = seed, costs, 1
        self.deaf = False  # its governors go by a rule, and nobody is offered to write to them
        self.bond, self.local, self.stands, self.dear, self.began = bond, local, stands, dear, None
        self.lasting = False  # does what is on offer tonight stay up for one more day?  # began: the day on which agents took over
        self.place = {n.name: n for n in place}
        self.many = len(place) > 1
        self.rent = 0.3 if self.many else RENT
        self.sowing = CYCLE if steady else CYCLE - 1 if self.many else WINDOW  # days of each cycle on which hands are needed: among nations on all but the last, so that work is steady
        self.seats = {n: Seat(n, k, nation.name) for nation in place for n, k in nation.people()}
        self.farms = [n for nation in place for n in nation.farms]
        self.fields = {n: Field(n, nation.name, (3 * i + 5 * j) % CYCLE if self.many else 2 * j, n, n) for i, nation in enumerate(place) for j, n in enumerate(nation.farms)}
        self.offices = {n: Office(Seat(f"the governor of {n}", "governor", n)) for n in self.place} if self.many else {}
        self.all = {**self.seats, **{o.seat.name: o.seat for o in self.offices.values()}}
        self.letters, self.staff = [], {}
        self.said, self.boards = [], {}
        self.wages = set()  # contracts that pay for work
        self.pays = {}  # a contract to work: the one that pays for it
        self.asked, self.away = Counter(), Counter()  # a contract that pays for work: hours that were due since it last paid, and those of them that nobody brought
        self.coins = []  # offers to change money
        self.offers, self.contracts, self.log, self.days = {}, {}, [], []
        self.jobs = []  # what each promise of work brought, day by day. Not in the log: scripted players draw their luck by its length
        self.open = {}  # contracts that can still pay
        self.next_offer = self.next_contract = 1
        self.met = {}  # a pair: the last day they closed a deal
        self.common = Counter()  # kinds of contract, and by how many hands they were written
        self.first_kinds = set()
        self.trades = defaultdict(list)  # ("grain" or "hours", whose coin): (day, coin, quantity)
        self.tries = Counter()  # deals tried and offers made, by whom
        self.today = defaultdict(float)
        self.harvests, self.sold, self.from_land = Counter(), Counter(), Counter()
        self.worths, self.rates = {}, {}
        self.start()

    # the bookkeeping

    def note(self, kind, **what):
        self.log.append({"day": self.day, "kind": kind, **what})

    def luck(self, *key):
        return random.Random(repr((self.seed, *key)))

    def hands(self, who, hours, layer=None):
        """Of what a deal takes, the part that needs somebody to be there. An agent that runs a firm can only talk."""
        s = self.all[who]
        return hours - min(s.voice, hours * self.costs.talk(layer)) if s.kind == "firm" else hours

    def spend(self, who, hours, on, layer=None, said=False):
        """said: all of it is words, so a firm without any hands can do it."""
        if self.all[who].kind == "governor":
            return
        if self.seats[who].kind == "firm":
            said = hours - self.hands(who, hours, None if said else layer)
            self.seats[who].voice -= said
            self.today["hours that agents talked"] += said
            if layer:
                self.today[f"hours, {layer}"] += said
            hours -= said
        if self.seats[who].hours < hours - 1e-9:
            raise Refused(f"{who} has {self.seats[who].hours:.2f} hours left, and this takes {hours:.2f}")
        self.seats[who].hours -= hours
        self.today["hours on deals"] += hours
        self.today[f"hours on deals, {self.seats[who].kind}"] += hours
        self.today[f"hours on {on}"] += hours
        if layer:
            self.today[f"hours, {layer}"] += hours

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
        return self.apart(self.all[a].nation, self.all[b].nation)

    def apart(self, a, b):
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
        return ((self.day if day is None else day) + (self.fields[farm].offset if farm in self.fields else 0)) % CYCLE

    def runs(self, who):
        return [f for f in self.fields.values() if f.run == who]

    def land(self, f):
        """How good it is."""
        return self.place[self.fields[f].nation].land

    def root(self, who):
        """The household that has the last word on a firm. One that nobody can give orders to has the last word itself."""
        while self.seats[who].master and not self.seats[who].back:
            who = self.seats[who].master
        return who

    def reach(self, who, to):
        """Borders between somebody and where they would work: at the place of who hires them, or on the nearest land it runs."""
        there = {self.all[to].nation, *(f.nation for f in self.runs(to))} if self.many else ()
        return min((self.apart(self.all[who].nation, n) for n in there), default=0)

    def closed(self, who):
        """A firm with nobody inside: today no household can give it orders, by whatever way."""
        return self.seats[self.root(who)].kind == "firm"

    def layer(self, o):
        """How far from matter a deal is."""
        what = o.kind
        if what != "contracts":
            return what
        refs = [self.contracts[n].level for b in (o.give, o.want) for n in b.contracts] + [1 + max((self.contracts[r].level for r in parse(b.promise[1].pays, self.seats)[1]), default=0) for b in (o.give, o.want) if b.promise]
        return "paper" if max(refs) > 1 else "credit"

    # contracts

    def check_terms(self, by, units, terms):
        _, refs = parse(terms.pays, self.seats)
        if any(r not in self.contracts for r in refs):
            raise Refused(f"the formula speaks of a contract that does not exist: {sorted(refs)}")
        if terms.what not in ("coin", "hours"):
            raise Refused("a contract pays coin or hours")
        if terms.coin and terms.coin not in self.place:
            raise Refused(f"there is no nation {terms.coin}")
        if not 0 < units <= 1e6 or terms.last < max(terms.first, self.day) or terms.last > self.day + 400 or terms.every < 1:
            raise Refused("units or days make no sense")
        if terms.first < self.day and not terms.on_demand:
            raise Refused(f"day {terms.first} is over, and today is day {self.day}")
        return refs

    def write(self, by, units, terms, note="", free=False):
        refs = self.check_terms(by, units, terms)
        kind = terms.kind()
        if not free:
            self.spend(by, *self.writing(terms, refs))
        n, self.next_contract = self.next_contract, self.next_contract + 1
        self.contracts[n] = Contract(n, by, replace(terms), units, self.day, tuple(sorted(refs)), kind, {by: units}, seen={r: self.contracts[r].paid for r in refs}, note=str(note)[:200], level=1 + max((self.contracts[r].level for r in refs), default=0), coin=terms.coin or self.all[by].nation)
        self.open[n] = self.contracts[n]
        self.common[kind] += 1
        self.note("written", by=by, contract=n, of=kind, pays=terms.pays, units=units, first=terms.first, last=terms.last, note=str(note)[:200])
        return n

    def writing(self, terms, refs=None):
        """What it takes to write a contract down: hours, on what, and at which level of the stack."""
        refs = parse(terms.pays, self.seats)[1] if refs is None else refs
        layer = "hours" if terms.what == "hours" else "paper" if any(self.contracts[r].level for r in refs) else "credit"
        return self.costs.at(layer) * (self.costs.sign if self.common[terms.kind()] >= 3 else self.costs.draft), "writing", layer

    def hiring(self, hands, deals, kept):
        """Hours a day that so many pairs of hands take whoever hires them, by people that they know: kept on for as long as
        people are here, or found anew every day. Scripted farms go by this, and a test holds it against what is charged."""
        c, at = self.costs, self.costs.at("hours")
        if not hands:
            return 0.0
        day = at * (c.post + c.sign * (hands if c.each else deals))
        if not kept:
            return day
        return (day + deals * c.at("credit") * c.sign) / self.bond + c.direct * c.lead() * hands**2  # they write down the work, and the farm the pay

    def usual(self, farm):
        return self.land(farm) * YIELD * FULL**BEND * (1 - BLIGHT[0] * (1 - BLIGHT[1]))

    def value(self, c, expected=0):
        """What a unit pays today by its formula. When expected, on each of that many days, by what its farms usually bring."""

        def look(name, x):
            if name == "change":
                return self.change(x, c.coin)
            if name == "harvest":
                return self.usual(x) if expected else self.harvests[x]
            if name == "sales":
                farms = [x] if x in self.fields else [f.name for f in self.runs(x)]
                return sum(self.usual(f) for f in farms) / CYCLE * self.rate("grain", c.coin) if expected else self.from_land[x] if x in self.fields else self.sold[x]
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
            pay = self.contracts.get(self.pays.get(c.n))
            if pay and a != c.by != b and pay.by == a:  # who takes over somebody's work takes over the wages
                self.stand_for(pay, b)

    def stand_for(self, c, who):
        """From now on who owes what a contract promises."""
        old, c.by = c.by, who
        if u := c.held.pop(old, 0.0):
            c.held[who] = c.held.get(who, 0.0) + u
        c.owed.pop(who, None)

    def hand_over(self, name, to, until=None):
        """Land, for good or until a day. What its owner promised out of its sales goes with it, so nobody can sell it from under them."""
        f = self.fields[name]
        if until is not None:
            f.run, f.until = to, until
            return
        for c in self.open.values():
            if c.by == f.owner and f'sales("{name}")' in c.terms.pays.replace("'", '"'):
                self.stand_for(c, to)
        if f.run == f.owner:
            f.run = to
        f.owner = to

    # deals

    def visible(self, who):
        return [o for o in self.offers.values() if o.by != who and self.open_to(who, o)]

    def open_to(self, who, o):
        return (o.to is None or who in o.to) and (not self.local or self.hears(who, o))

    def hears(self, who, o):
        """Would somebody hear of this offer who is not told of it?"""
        return bool(o.to) or self.all[o.by].nation == self.all[who].nation or any(self.knows(who, o.by, k) for k in LAYERS)

    def post(self, by, give, want, times=1, to=None, days=1, note=""):
        self.tries[by] += 1
        if times < 1 or not any((give.coin, give.grain, give.hours, give.contracts, give.promise, give.land, give.words, give.stuff, give.things, give.pages, give.reading)) and not note:
            raise Refused("an offer gives something")
        if replace(give, of=None) == Bundle() == replace(want, of=None):
            raise Refused("nothing for nothing is no offer")
        for b in (give, want):
            if min(b.coin, b.grain, b.hours, *b.contracts.values(), *b.stuff.values(), 0) < 0:
                raise Refused("less than nothing cannot be offered")
            if b.promise:
                self.check_terms(by, b.promise[0], b.promise[1])
            if b.of and b.of not in self.place:
                raise Refused(f"there is no nation {b.of}")
            for f, until in b.land.items():
                if f not in self.fields or times != 1 or until is not None and not self.day <= until <= self.day + 400:
                    raise Refused("land is handed over once, for good or until a day to come")
            for t in b.stuff:
                if not self.goods or t not in self.stuffs:
                    raise Refused(f"there is no {t}")
            for n, until in b.things.items():
                if not self.goods or n not in self.things or times != 1 or until is not None and not self.day <= until <= self.day + 400:
                    raise Refused("there is no such thing, or it was to be handed over more than once")
        if any(n not in self.contracts for b in (give, want) for n in b.contracts):
            raise Refused("there is no such contract")
        if want.words:
            raise Refused("only whoever gives words can write them")
        for t in give.pages:
            self.page(by, t)
        if len(give.words) > NOTICE:
            raise Refused(f"words for sale are at most {NOTICE} characters")
        if strange := [n for n in give.reading if not self.named(n)[0] or self.named(n)[0].by != by]:
            raise Refused(f"{strange[0]} is not a board of yours")
        give, want = (replace(b, of=b.of or self.all[by].nation) for b in (give, want))
        until = min([self.day + max(0, days - 1), *(b.promise[1].first for b in (give, want) if b.promise and not b.promise[1].on_demand)])  # a promise cannot be made any more once its first day is over
        o = Offer(self.next_offer, by, give, want, int(times), until, tuple(to) if to else None, str(note)[:200])
        self.spend(by, self.costs.post * self.costs.at(self.layer(o)), "offers", self.layer(o), said=True)  # else no firm could ever look for its first hands
        n, self.next_offer = self.next_offer, self.next_offer + 1
        self.offers[n] = o
        if o.kind == "coin":
            self.coins.append(o)
        return n

    def withdraw(self, by, n=None):
        for k in [k for k, o in self.offers.items() if o.by == by and (n is None or k == n)]:
            del self.offers[k]

    def price_of(self, who, o, times=1):
        """The hours that taking an offer takes, for the one who takes it and for the one who made it. Whoever hands over
        coin has to know whom they deal with. Somebody that many deal with is soon looked into, and so there are middlemen."""

        at = self.costs.at(self.layer(o))

        def check(payer, other, pays):
            if not pays.coin and (o.give.coin or o.want.coin) or self.knows(payer, other, o.kind):
                return 0.0
            return at * self.costs.meet * (ABROAD if self.far(payer, other) else 1) / (1 + self.partners(other, o.kind))

        def risk(other, gives, gets):
            """Coin for a promise can be lost, and the more it is, the more it is worth to make sure."""
            if not self.costs.stake or not (gets.contracts or gets.promise) or self.all[other].kind == "governor":
                return 0.0
            return self.costs.stake * times * (gives.coin + gives.grain * self.rate("grain", gives.of)) / self.rate("hours", gives.of)

        sign = at * self.costs.sign * self.lots(o, times)
        return sign + check(who, o.by, o.want) + risk(o.by, o.want, o.give), sign + check(o.by, who, o.give) + risk(who, o.give, o.want)

    def lots(self, o, times=1):
        """With how many pairs of hands there is something to agree on."""
        if not self.costs.each:
            return 1.0
        hours = o.give.hours + o.want.hours
        for b, who in ((o.give, o.by), (o.want, None)):
            if b.promise and b.promise[1].what == "hours":  # on an ordinary day
                terms = b.promise[1]
                days = max(1, len([d for d in range(terms.first, min(terms.last, terms.first + 60) + 1) if terms.due(d)]))
                hours += self.value_of(b.promise, who) / days
        return max(1.0, hours * times / LOT)

    def partners(self, who, business):
        return sum(1 for (pair, b), d in self.met.items() if b == business and who in pair and self.day - d <= KNOWN)

    def brings(self, who, o, times):
        """Of a deal: what is left of the hours on the way, what it takes, and with what hours a firm can show itself, which has no hands but these."""
        walk = {o.by: 1 - ROAD * self.reach(o.by, who), who: 1 - ROAD * self.reach(who, o.by)} if o.give.hours or o.want.hours else {o.by: 1.0, who: 1.0}
        mine, theirs = self.price_of(who, o, times)
        return walk, {who: mine, o.by: theirs}, {o.by: o.want.hours * times * walk[who], who: o.give.hours * times * walk[o.by]}, self.layer(o)

    def at_once(self, by, promise, times=1):
        """The hours of today in a promise of work that begins today."""
        units, terms, _ = promise
        return units * times * self.value(Contract(0, "", terms, units, self.day, (), "", coin=self.all[by].nation)) if terms.what == "hours" and terms.due(self.day) else 0.0

    def lacks(self, who, o, times, sides=None):
        """Why somebody could not keep their side of a deal this minute. Nothing, if both can. sides: only these are looked at."""
        a, b = self.all[o.by], self.all[who]
        _, fees, come, layer = self.brings(who, o, times)
        for x, gives in ((a, o.give), (b, o.want)):
            if sides and x.name not in sides:
                continue
            makes = x.kind == "governor"
            if not (makes and gives.of == x.nation) and x.purse[gives.of] < gives.coin * times - 1e-9 or x.grain < gives.grain * times - 1e-9:
                return f"{x.name} does not have what the deal needs"
            left = math.inf if makes else x.hours + (come[x.name] if x.kind == "firm" else 0.0) - gives.hours * times - self.hands(x.name, fees[x.name], layer)
            if left < -1e-9:
                return f"{x.name} does not have the time"
            for f, until in gives.land.items():
                if self.fields[f].owner != x.name or until is not None and self.fields[f].run != x.name:
                    return f"the land of {f} is not {x.name}'s to give"
            if any(x.stock.get(t, 0.0) < u * times - 1e-9 for t, u in gives.stuff.items()):
                return f"{x.name} does not have what the deal needs"
            for k in gives.things:
                if self.things[k].owner != x.name or self.things[k].run != x.name:
                    return f"thing {k} is not {x.name}'s to give"
            for t in gives.pages:
                try:
                    self.page(x.name, t)
                except Refused as e:
                    return str(e)
            for n in gives.reading:
                if not self.named(n)[0] or self.named(n)[0].by != x.name:
                    return f"{n} is not a board of {x.name}"
            for k, u in gives.contracts.items():
                if self.contracts[k].held.get(x.name, 0.0) < u * times - 1e-9:
                    return f"{x.name} does not hold enough of contract {k}"
            if gives.promise:
                try:
                    self.check_terms(x.name, *gives.promise[:2])
                except Refused as e:
                    return str(e)
                extra, _, level = self.writing(gives.promise[1])
                left -= self.hands(x.name, extra, level)
                if left < -1e-9:
                    return f"{x.name} does not have the time to write that"
                if (now := self.at_once(x.name, gives.promise, times)) and left - (0 if x.kind == "firm" else OWN) < now - 1e-9:
                    return f"this work begins today, with {now:g} hours, and {x.name} does not have them" + ("" if x.kind == "firm" else f" beside the {OWN} that everybody keeps")
        return None

    def can(self, who, o):
        """How many times whoever made an offer could keep it now, if somebody took it that often."""
        low, high = 0, o.times
        while low < high:
            half = (low + high + 1) // 2
            low, high = (low, half - 1) if self.lacks(who, o, half, (o.by,)) else (half, high)
        return low

    def take(self, who, n, times=1):
        self.tries[who] += 1
        o = self.offers.get(n)
        if not o or o.by == who or o.to and who not in o.to:
            raise Refused(f"offer {n} is not open to you")
        times = min(int(times), o.times)
        if times < 1:
            raise Refused("nothing taken")
        if why := self.lacks(who, o, times):
            raise Refused(why)
        a, b = self.all[o.by], self.all[who]
        kept = 1 - ROAD * self.far(o.by, who) if self.many else 1.0
        walk, fees, come, layer = self.brings(who, o, times)
        for gives, wants, buyer in ((o.give, o.want, b), (o.want, o.give, a)):
            if gives.only("land") and list(gives.land.values()) == [None]:
                paid = self.real(self.priced(wants, buyer.nation), buyer.nation)
                if wants.promise and wants.promise[1].what == "coin":
                    paid += self.real(self.value_of(wants.promise, buyer.name), wants.promise[1].coin or buyer.nation)
                self.fields[next(iter(gives.land))].price = paid
        made = [(x, y, gives.promise[0] * times, *gives.promise[1:]) for x, y, gives in ((a, b, o.give), (b, a, o.want)) if gives.promise]
        for x, fee in fees.items():
            if self.all[x].kind == "firm":
                self.seats[x].hours += come[x]
            self.spend(x, fee, "deals", layer)
        work, pay, new = None, None, []
        for x, y, units, terms, note in made:
            k = self.write(x.name, units, terms, note)
            new.append((k, units))
            self.move(self.contracts[k], x.name, y.name, units)
            other = o.want if x is a else o.give
            if terms.what == "coin" and other.promise and other.promise[1].what == "hours":
                self.wages.add(k)
                pay = k
            if terms.what == "hours" and other.promise and other.promise[1].what == "coin":
                work = k
            if not other.promise:
                self.contracts[k].price = self.priced(other, self.contracts[k].coin) * times / units
                if any(until is not None for until in other.land.values()):  # nobody knows what the use of land for a while is worth, but what is promised for it
                    self.contracts[k].price = max(self.contracts[k].price, self.worth(k))
        if len(made) == 2:  # a promise for a promise: neither is worth more than what was promised for it
            each = [u * self.worth(k) for k, u in new]
            coin = [self.contracts[k].coin for k, _ in new]
            for i, (k, u) in enumerate(new):
                self.contracts[k].price = min(each[i], each[1 - i] * self.change(coin[1 - i], coin[i])) / u
        if work and pay:
            self.pays[work] = pay
        for x in (a, b):
            if x.kind == "firm":
                x.hours -= come[x.name]
        for x, y, gives in ((a, b, o.give), (b, a, o.want)):
            x.purse[gives.of] -= gives.coin * times
            y.purse[gives.of] += gives.coin * times
            for k in ("grain", "hours"):
                q, left = getattr(gives, k) * times, walk[x.name] if k == "hours" else kept
                if self.goods and k == "grain" and q and left < 1:
                    left = 1 - (1 - left) * (1 - self.spared(x.name, "cart", q))
                setattr(x, k, getattr(x, k) - q)
                setattr(y, k, getattr(y, k) + q * left)
                if self.many and q and left < 1:
                    self.today[f"{k} across"] += q
                    self.today[f"{k} lost on the road"] += q * (1 - left)
            for k, u in gives.contracts.items():
                self.move(self.contracts[k], x.name, y.name, u * times)
            for t, u in gives.stuff.items():
                q = u * times
                x.stock[t] = max(0.0, x.stock[t] - q)
                y.stock[t] += q * (1 - (1 - kept) * (1 - self.spared(x.name, "cart", q)) if kept < 1 else 1.0)
            for k, until in gives.things.items():
                self.give_thing(k, y.name, until)
                self.today["things sold" if until is None else "things let"] += 1
            if gives.words:
                self.said.append({"day": self.day, "by": x.name, "to": [y.name], "text": gives.words})
                self.note("said", by=x.name, to=[y.name], text=gives.words, offer=n)
            for t in gives.pages:
                self.copy(x.name, y.name, t)
            for n_, until in gives.reading.items():
                self.named(n_)[0].paid[y.name] = until
            if gives.words or gives.pages or gives.reading:
                got = o.want if x is a else o.give
                self.today["knowledge sold"] += 1
                self.today["coin for knowledge"] += self.real(got.coin * times, got.of)
            for f, until in gives.land.items():
                self.hand_over(f, y.name, until)
                self.today["land sold" if until is None else "land let"] += 1
        for x, y, units, terms, _ in made:
            if now := self.at_once(x.name, (units, terms, "")):  # work that begins today is not left for a morning that is over
                k = next(k for k, _ in new if self.contracts[k].by == x.name and self.contracts[k].terms.what == "hours")
                self.work([(self.contracts[k], y.name, now, now, 1.0, False)])
        self.met[frozenset((o.by, who)), o.kind] = self.day
        o.times -= times
        if not o.times:
            del self.offers[n]
        self.count(o, who, times, layer)
        self.log[-1] |= {"took": {x: round(h, 4) for x, h in fees.items()}, "layer": layer, "offer": n, "made": [k for k, _ in new]}
        return times

    def priced(self, b, of):
        """What is in a bundle, but for promises, in coin of one nation, at what such things have gone for."""
        x = b.coin * self.change(b.of, of) if b.coin else 0.0
        x += b.grain * self.rate("grain", of) + b.hours * self.rate("hours", of)
        x += sum(u * (self.contracts[n].price or 0.0) * self.change(self.contracts[n].coin, of) for n, u in b.contracts.items())
        return x + sum(self.fields[f].price * self.rate("grain", of) for f, until in b.land.items() if until is None)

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
            if gives.hours and not wants.hours:  # whatever it is paid with
                self.today["hours by the day"] += gives.hours * times
            if wants.only("coin"):
                for what in ("grain", "hours"):
                    if gives.only(what):
                        q = getattr(gives, what) * times
                        self.trades[what, of].append((self.day, coin, q))
                        self.today[f"{what} sold"] += q
                        if what == "hours":
                            self.note("worked", by=seller, farm=buyer, hours=q, earned=worth)
                        if what == "grain":
                            self.sells(seller, q, coin * self.change(of, self.all[seller].nation))
                            self.today[f"coin for grain to {self.all[seller].kind}"] += worth
                            if self.all[buyer].kind != "dealer":
                                self.today["coin for grain from users"] += worth
                            else:
                                self.today["coin for grain from dealers"] += worth
                if gives.only("promise") and gives.promise[1].what == "hours" and (hours := self.value_of(gives.promise, seller)):  # paid for beforehand
                    days = gives.promise[1].days()
                    self.trades["hours", of].append((self.day, coin / days, hours / days * times))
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

    def sells(self, who, grain, coin):
        """What was paid for grain, and which land it came from."""
        self.sold[who] += coin
        s, mine = self.all[who], self.runs(who)
        own = 1.0 if s.kind in ("farm", "firm") else min(1.0, max(0.0, s.grown) / grain)
        s.grown -= own * grain
        whole = sum(f.last for f in mine)
        for f in mine:
            self.from_land[f.name] += coin * own * (f.last / whole if whole else 1 / len(mine))

    # firms apart from any household

    def found(self, by, stake, charter="", master=True, back=None, promises=()):
        """Sets up a firm that an agent runs, and hands it what it starts with. promises: what the firm owes its founder from
        then on, as (units, Terms, note). Without a master nobody can give it orders or take it back, for good; and until the
        day back, if there is one, not even its master can. It knows those whom its founder knows."""
        s = self.seats[by]
        of = stake.of or s.nation
        if stake.promise or stake.hours or s.purse[of] < stake.coin - 1e-9 or s.grain < stake.grain - 1e-9 or min(stake.coin, stake.grain) < 0:
            raise Refused(f"{by} does not have what the firm is to start with")
        if any(self.contracts[n].held.get(by, 0.0) < u - 1e-9 if n in self.contracts else True for n, u in stake.contracts.items()):
            raise Refused(f"{by} does not hold those contracts")
        if any(f not in self.fields or self.fields[f].owner != by or until is not None and self.fields[f].run != by for f, until in stake.land.items()):
            raise Refused(f"that land is not {by}'s to give")
        if any(s.stock.get(t, 0.0) < u - 1e-9 for t, u in stake.stuff.items()) or any(not self.goods or k not in self.things or self.things[k].owner != by or self.things[k].run != by for k in stake.things):
            raise Refused(f"{by} does not have what the firm is to start with")
        if stake.words or stake.reading:
            raise Refused("what a firm should know can be given to it as pages, or in what it is for")
        for t in stake.pages:
            self.page(by, t)
        if back is not None and (not master or back <= self.day):
            raise Refused("a firm can be left alone until a day to come, if it has a master")
        self.spend(by, self.costs.draft * self.costs.words, "papers of firms")
        k = 1 + sum(x.founder == by for x in self.all.values())
        name = f"{by} & Co" + (f" {k}" if k > 1 else "")
        firm = Seat(name, "firm", s.nation, founder=by, master=by if master else None, charter=str(charter)[:LETTER], back=back, voice=float(VOICE))
        self.seats[name] = self.all[name] = firm
        if self.minds:
            self.begin(name)
        try:
            for units, terms, _ in promises:
                self.check_terms(name, units, terms)
        except Refused:
            del self.seats[name], self.all[name]
            raise
        for (pair, business), d in list(self.met.items()):
            if by in pair:
                self.met[frozenset((pair - {by}) | {name}), business] = d
        for business in ("hours", "grain", "contracts", "coin", "land"):
            self.met[frozenset((by, name)), business] = self.day
        s.purse[of] -= stake.coin
        firm.purse[of] += stake.coin
        s.grain -= stake.grain
        firm.grain += stake.grain
        for n, u in stake.contracts.items():
            self.move(self.contracts[n], by, name, u)
        for f, until in stake.land.items():
            self.hand_over(f, name, until)
        for t in stake.pages:
            self.copy(by, name, t)
        for t, u in stake.stuff.items():
            s.stock[t], firm.stock[t] = max(0.0, s.stock[t] - u), u
        for k, until in stake.things.items():
            self.give_thing(k, name, until)
        for units, terms, note in promises:
            n = self.write(name, units, terms, note, free=True)
            self.move(self.contracts[n], name, by, units)
            self.contracts[n].price = self.worth(n)
        self.note("founded", by=by, firm=name, master=firm.master, back=back, charter=firm.charter, stake=plain(stake))
        return name

    def orders(self, who, firm, charter):
        """What a firm is for. Its master says so; one without a master says so itself."""
        x = self.seats.get(firm)
        if not x or x.kind != "firm" or who != (x.master if x.master and not x.back else firm):
            raise Refused(f"{who} cannot give orders to {firm}")
        self.spend(who, self.costs.sign * self.costs.words, "papers of firms")
        x.charter = str(charter)[:LETTER]
        self.note("orders", by=who, firm=firm, charter=x.charter)

    def let_go(self, who, firm):
        x = self.seats.get(firm)
        if not x or x.kind != "firm" or x.master != who:
            raise Refused(f"{who} is not the master of {firm}")
        x.master = x.back = None
        self.note("let go", by=who, firm=firm)

    def recall(self, who, firm):
        """Its master takes a firm back, with all that it has and all that it owes."""
        x = self.seats.get(firm)
        if not x or x.kind != "firm" or x.master != who or x.back:
            raise Refused(f"{who} cannot take back {firm}")
        self.end(firm, who, owes=True)

    def heir(self, firm):
        """Whoever a firm owes most; or who can give it orders; or the household that it came from."""
        owed = Counter()
        for c in self.open.values():
            if c.by == firm:
                for h in {*c.held, *c.owed} & set(self.seats) - {firm}:
                    owed[h] += self.real(c.held.get(h, 0.0) * (c.price or 0.0) + c.owed.get(h, 0.0), c.coin)
        if owed and max(owed.values()) > 0:
            return max(sorted(owed), key=owed.get)
        to = self.seats[firm].master or self.seats[firm].founder
        while to not in self.seats:
            to = self.all[to].founder
        return to

    def end(self, firm, to, owes):
        x, y = self.seats[firm], self.seats[to]
        for of, q in x.purse.items():
            y.purse[of] += q
        x.purse.clear()
        y.grain, x.grain = y.grain + x.grain, 0.0
        for c in list(self.open.values()):
            if c.by == firm:
                if owes:
                    self.stand_for(c, to)
                else:  # nobody stands for what it owes any more
                    c.terms, c.owed = replace(c.terms, last=self.day - 1), defaultdict(float)
        for c in list(self.contracts.values()):
            if not owes and c.terms.what == "hours" and firm in c.held and c.n in self.open:
                c.terms = replace(c.terms, last=self.day - 1)  # nobody pays them, so they go home
            if c.by != firm and (u := c.held.get(firm, 0.0)) > 1e-9:
                self.move(c, firm, to, u)
            if firm in c.owed:
                c.owed[to] += c.owed.pop(firm)
        for f in self.fields.values():
            if f.owner == firm:
                self.hand_over(f.name, to)
            if f.run == firm:
                f.run, f.until = f.owner, None
        for z in self.seats.values():
            if z.master == firm:
                z.master = to
        for t in list(x.book):
            self.copy(firm, to, t)
        for t, u in x.stock.items():
            y.stock[t] += u
        x.stock.clear()
        for t in list(self.things.values()) if self.goods else ():
            if t.owner == firm:
                t.owner, t.run = to, to if t.run == firm else t.run
            elif t.run == firm:
                t.run, t.until = t.owner, None
        if x.front:
            y.book[f"The front page of {firm}"] = {"day": self.day, "text": x.front}
        for b in self.boards.values():
            if b.by == firm:
                b.by = to
        self.withdraw(firm)
        self.worths.clear()
        x.voice, x.hours, x.kind = 0.0, 0.0, "gone"
        del self.seats[firm]
        self.note("ended", firm=firm, to=to, taken_back=owes)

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
        here = {n for n in self.of(nation) if self.seats[n].kind != "firm"}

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

    # notebooks: they last, and nobody else sees them

    def page(self, who, title):
        """The title of a page as it is written, or a refusal."""
        t = " ".join(str(title).split())[:80]
        found = next((x for x in self.seats[who].book if x.lower() == t.lower()), None)
        if found is None:
            raise Refused(f'{who} has no page "{t}"')
        return found

    def jot(self, who, title, text):
        """Adds to a page of one's notebook, or starts one."""
        book, title, text = self.seats[who].book, " ".join(str(title).split())[:80], str(text).strip()
        if not title or not text:
            raise Refused("a page has a title, and something on it")
        title = next((x for x in book if x.lower() == title.lower()), title)
        whole = "\n".join(filter(None, (book.get(title, {}).get("text", ""), text)))
        if len(whole) > PAGE:
            raise Refused(f"that does not fit: a page holds {PAGE} characters, and {len(whole)} would be on it")
        book.pop(title, None)
        book[title] = {"day": self.day, "text": whole}
        self.note("jotted", by=who, title=title, text=text)

    def look(self, who, titles):
        """Opens pages of one's notebook, in place of those that were open."""
        titles = [self.page(who, t) for t in titles]
        if not 0 < len(titles) <= OPENED:
            raise Refused(f"up to {OPENED} pages can lie open")
        self.spend(who, self.costs.look * self.costs.words * len(titles), "looking things up")
        self.seats[who].open = self.day, tuple(titles)

    def copy(self, who, to, title):
        title = self.page(who, title)
        name = title if title.endswith(")") and " (from " in title else f"{title} (from {who})"
        self.seats[to].book.pop(name, None)
        self.seats[to].book[name] = {"day": self.day, "text": self.seats[who].book[title]["text"]}
        self.note("copied", by=who, to=to, title=title)
        return name

    # talk: it moves nothing and binds nobody

    def say(self, by, to, text, page=None):
        """page: a page of one's notebook, of which they all get a copy."""
        page = page and self.page(by, page)
        to, text = [n for n in dict.fromkeys(to) if n != by], " ".join(str(text).split())[:NOTICE]
        if strange := [n for n in to if n not in self.seats]:
            raise Refused(f"{strange[0]} cannot be spoken to")
        if not to or not text and not page:
            raise Refused("somebody has to be told something")
        self.spend(by, self.costs.say * self.costs.words * len(to), "talk")
        self.said.append({"day": self.day, "by": by, "to": to, "text": text or f"here is a page of mine: {page}"})
        for n in to if page else ():
            self.copy(by, n, page)
        self.today["things said"] += 1
        self.note("said", by=by, to=to, text=text)

    def named(self, name):
        name = " ".join(str(name).split())[:60]
        return next((x for x in self.boards.values() if x.name.lower() == name.lower()), None), name

    def may(self, who, x, write=False):
        def among(some):
            return some is None or who in some or self.seats[who].nation in some

        return who == x.by or among(x.write) or not write and (among(x.read) or who in x.paid and (x.paid[who] is None or x.paid[who] >= self.day))

    def board(self, by, name, top, read=None, write=None):
        """Starts a board, or changes one of one's own. What others wrote on it stays."""
        x, name = self.named(name)
        if not name:
            raise Refused("a board has a name")
        if x and x.by != by:
            raise Refused(f"there is a board {x.name} already, and it is not yours")
        self.spend(by, self.costs.say * self.costs.words, "talk")
        if not x:
            x = self.boards[name] = Board(name, by, "", None, None, self.day)
        x.top, x.read, x.write, x.last = str(top).strip()[:LETTER], None if read is None else tuple(read), None if write is None else tuple(write), self.day
        self.note("board", by=by, name=x.name, top=x.top, read=x.read, write=x.write)
        return x

    def put_up(self, by, name, text):
        """A notice on a board."""
        x, name = self.named(name)
        text = " ".join(str(text).split())[:NOTICE]
        if not x or not self.may(by, x):
            raise Refused(f"you know of no board {name}")
        if not self.may(by, x, write=True):
            raise Refused(f"you can read {x.name} but not write on it")
        if not text:
            raise Refused("nothing was written")
        self.spend(by, self.costs.say * self.costs.words, "talk")
        x.notices.append({"day": self.day, "by": by, "text": text})
        x.last = self.day
        self.today["notices"] += 1
        self.note("notice", by=by, board=x.name, text=text)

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
        return sorted(((x, h) for x in mine if (h := sum(share.get(n, 0.0) for n in x["signed"])) >= HEARD), key=lambda t: -t[1])

    def leave(self, who, nation):
        s = self.seats[who]
        if any(f.nation == s.nation for f in self.runs(who)):
            raise Refused("land stays where it is")
        if nation not in self.place or nation == s.nation or s.moving:
            raise Refused(f"you cannot move to {nation} now")
        self.spend(who, PAPERS, "papers")
        s.moving = (nation, self.day + WAIT)
        self.note("leaves", by=who, of=s.nation, to=nation)

    # the night

    def night(self):
        self.harvests.clear()
        for who in dict.fromkeys(f.run for f in self.fields.values()):
            s, open_ = self.seats[who], [f for f in self.runs(who) if self.phase(f.name) < self.sowing]
            share = {f.name: max(0.0, s.sow.get(f.name, 0.0)) for f in open_}
            if not any(share.values()):  # nothing was said about these
                share = {f.name: self.land(f.name) ** (1 / (1 - BEND)) for f in open_}
            if sum(share.values()) > 0:
                done = self.with_edges(who, max(s.hours, 0.0))
                for f in open_:
                    f.ground += done * share[f.name] / sum(share.values())
                self.today["hours in the fields"] += max(s.hours, 0.0)
                s.hours = 0.0
        for name, f in self.fields.items():
            if self.phase(name) == CYCLE - 1:
                luck = self.luck("harvest", name, self.day)
                bad = (self.luck("blight", f.nation, self.day // CYCLE) if self.many else luck).random() < BLIGHT[0]  # a bad season is bad in all of a nation
                got = self.place[f.nation].land * YIELD * f.ground**BEND * math.exp(luck.gauss(0, 0.15)) * (BLIGHT[1] if bad else 1)
                went = f.ground
                who, f.ground, f.last, self.harvests[name] = self.seats[f.run], 0.0, got, got
                home = got * (1 - ROAD * self.apart(f.nation, who.nation)) if self.many else got
                who.grain += home
                who.grown += home
                self.today["harvested"] += got
                if self.closed(f.run):
                    self.today["harvested, closed"] += got
                self.note("harvest", by=name, grain=got, blight=bad, hours=round(went, 1), **({"to": f.run} if f.run != name else {}))
        hours = Counter()
        for c in list(self.open.values()):
            if c.terms.what == "coin" and c.terms.due(self.day) and c.out() > 0:
                asked, away = self.asked.pop(c.n, 0.0), self.away.pop(c.n, 0.0)
                each = self.value(c) * (1 - away / asked if asked else 1.0)  # no work, no pay
                for h, u in [(h, u) for h, u in c.held.items() if h != c.by]:
                    if each > 0:
                        self.paid_out(c, self.pay(c, h, each * u), h)
                        top = "paper" if c.level > 1 else "credit"
                        takes = self.costs.collect * self.costs.at(top) * (ABROAD if self.far(h, c.by) else 1)
                        hours[h] += takes
                        self.today[f"hours, {top}"] += takes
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
            if s.kind == "firm":
                burnt = min(s.grain, s.burns)
                s.grain, s.still = (s.grain - burnt) * (1 - self.rots(s.name, s.grain - burnt)), 0 if burnt >= s.burns - 1e-9 else s.still + 1
                self.today["burnt"] += burnt
                continue
            ate = min(s.grain, s.need if s.eat is None else max(0.0, min(s.eat, MOST * s.need)))
            s.grain, s.eat, s.memo["ate"] = (s.grain - ate) * (1 - self.rots(s.name, s.grain - ate)), None, ate
            s.grown = min(s.grown, s.grain)
            self.today["eaten"] += ate
            self.today["short"] += max(0.0, s.need - ate)
        if self.minds:
            self.forget()
        self.measure()
        self.sold.clear()
        self.from_land.clear()
        self.worths.clear()
        self.day += 1
        for o in self.offers.values():
            o.until += self.lasting
        self.offers = {n: o for n, o in self.offers.items() if o.until >= self.day}
        self.coins = [o for o in self.coins if o.n in self.offers]
        for x in [x for x in self.boards.values() if self.day - x.last > QUIET]:
            self.note("board gone", name=x.name, by=x.by)
            del self.boards[x.name]
        self.open = {n: c for n, c in self.open.items() if c.terms.last >= self.day or any(x > 1e-9 for x in c.owed.values())}
        self.rates.clear()
        self.trades = defaultdict(list, {k: v if len(v) < 40 else [x for x in v if x[0] > self.day - 6] or v[-5:] for k, v in self.trades.items()})
        for s in self.seats.values():
            if s.moving and s.moving[1] <= self.day:
                self.note("arrives", by=s.name, of=s.nation, to=s.moving[0])
                s.nation, s.moving = s.moving[0], None
            if s.back and s.back <= self.day:
                s.back = None
        for f in self.fields.values():
            if f.until is not None and f.until < self.day:
                f.run, f.until = f.owner, None
        for name in [n for n, s in self.seats.items() if s.still >= STILL]:
            self.end(name, self.heir(name), owes=False)
        self.today = defaultdict(float)
        for s in self.seats.values():
            if s.kind == "firm":
                s.hours, s.voice = 0.0, 0.0 if s.still else VOICE - min(VOICE, hours[s.name] + PAPERS * bool(s.moving))
                continue
            s.hours = HOURS.get(s.kind, 10) * (0.7 + 0.3 * min(1.0, s.memo["ate"] / s.need)) + self.costs.spare
            on = min(s.hours, hours[s.name])
            s.hours -= on
            self.today["hours on deals"] += on
            self.today[f"hours on deals, {s.kind}"] += on
            if s.moving:
                papers = min(PAPERS, s.hours)
                s.hours -= papers
                self.today["hours on papers"] += papers
        if self.minds:
            self.review()
        if self.goods:
            self.things_night()
            self.engines()
        self.dawn()

    def rots(self, who, grain):
        return ROT * (1 - self.spared(who, "vessel", grain)) if self.goods else ROT

    def dawn(self):
        """Who is employed goes to work, unless the wages for it are late. No deal is made and nobody is looked into. But each has to be told what
        to do, and the more there are, the more each one takes. Whoever has promised more hours than they have brings what they have,
        to each a part. What was not brought is not paid. Hours that come in can go on to whoever was promised hours in turn."""
        self.went = defaultdict(Counter)  # who worked for whom today, by what they had promised, and how long
        self.missed = defaultdict(dict)  # and what they had promised and did not bring: {who: {to whom: (hours, whether the pay was late)}}
        self.dawned, self.staff, self.hands_today = {}, {}, Counter()  # whoever had people at work today: (hours that came, hours that it took to tell them what to do)
        jobs = []
        for c in self.open.values():
            if c.terms.what == "hours" and c.terms.due(self.day):
                w, pay = self.seats[c.by], self.contracts.get(self.pays.get(c.n))
                fed = 0.7 + 0.3 * min(1.0, w.memo.get("ate", w.need) / w.need) if w.need else 1.0  # the hungry are not blamed
                for h, u in c.held.items():
                    if h != c.by and h in self.seats and (due := u * self.value(c) * fed) > 0:
                        jobs.append((c, h, due, bool(pay and pay.owed.get(c.by, 0.0) > 1)))
        whole, own, came = Counter(), {}, Counter()
        for c, _, due, late in jobs:
            whole[c.by] += 0.0 if late else due
        for n in whole:
            own[n] = max(0.0, self.seats[n].hours - OWN)
        for _ in range(100):  # what comes in goes on, until nothing changes: it does not matter who is asked first
            had, came = came, Counter()
            for c, h, due, late in jobs:
                if not late and whole[c.by]:
                    came[h] += due * min(1.0, (own[c.by] + had[c.by]) / whole[c.by]) * (1 - ROAD * self.reach(c.by, h))
            if all(abs(came[n] - had[n]) < 1e-9 for n in came):
                break
        brought = [(c, h, due, 0.0 if late else due * min(1.0, (own[c.by] + came[c.by]) / whole[c.by]), late) for c, h, due, late in jobs]
        out = Counter()
        for c, _, _, hours, _ in brought:
            out[c.by] += hours
        self.work([(c, h, due, hours, min(1.0, own[c.by] / out[c.by]) if out[c.by] else 0.0, late) for c, h, due, hours, late in brought])

    def work(self, brought):
        """What was promised for today is done. brought: (contract, for whom, hours due, hours that come, which part of them are the worker's own, whether the pay is late)."""
        for c, h, due, came, mine, late in brought:  # everybody is there before anybody is told what to do
            if c.n in self.pays:
                self.asked[self.pays[c.n]] += due
                self.away[self.pays[c.n]] += due - came
            if due - came > 0.05:
                self.missed[c.by][h] = (self.missed[c.by].get(h, (0.0, late))[0] + due - came, late)
            if came <= 0:
                continue
            got = came * (1 - ROAD * self.reach(c.by, h))
            self.seats[c.by].hours -= came
            self.seats[h].hours += got
            self.went[c.by][h] += came
            self.staff[h] = sorted({*self.staff.get(h, ()), c.by})
            self.jobs.append({"day": self.day, "by": c.by, "to": h, "contract": c.n, "hours": round(came, 4), "own": round(came * mine, 4)})
            hours, there = self.dawned.get(h, (0.0, 0.0))
            self.dawned[h] = hours + got, there
            self.today["hours passed on"] += came * (1 - mine)
            if c.terms.days() < STAY:  # work by the day, whatever it is written on
                self.today["hours by the day"] += came * mine
                continue
            self.today["hours of the employed"] += came * mine  # an hour is one hour, however many hands it went through
            if self.began is not None and c.born >= self.began:
                self.today["hours of the employed, new"] += came * mine
            if self.closed(h):
                self.today["hours of the employed, closed"] += came * mine
        for h in dict.fromkeys(h for _, h, _, came, _, _ in brought if came > 0):
            before = self.hands_today[h]
            now = self.hands_today[h] = before + sum(came for _, to, _, came, _, _ in brought if to == h) / LOT
            boss, takes = self.seats[h], self.costs.direct * self.costs.lead() * (now**2 - before**2)
            said = min(boss.voice, takes * (1 - self.costs.led / (self.costs.lead() or 1.0)))
            there = min(max(0.0, boss.hours), takes - said)  # being there cannot be talked away, and nobody has more hours than they have
            boss.voice -= said
            boss.hours -= there
            hours, took = self.dawned[h]
            self.dawned[h] = hours, took + said + there
            self.today["hours directing"] += said + there
        under = defaultdict(set)
        for h, team in self.staff.items():
            under[self.root(h)].update(team)
        self.today["people under others"] = float(sum(len(team) for team in self.staff.values()))
        self.today["employers"] = float(len(under))  # firms with the same master are one

    # what we look at

    def live(self):
        return [c for c in self.open.values() if (c.units - c.held.get(c.by, 0.0) > 1e-9 if self.many else c.out() > 1e-9) and (c.terms.last >= self.day or sum(c.owed.values()) > 1e-6)]

    def between(self, live):
        """What households and firms hold of each other's promises of coin, by contract and holder. What two of them owe each other
        is set off, or two could make claims without end by swapping the same words; and what is left is their oldest debts first."""
        held, both = {}, Counter()
        for c in live:
            if c.by in self.seats and c.terms.what == "coin" and c.n not in self.wages:
                for h, u in c.held.items():
                    if u and h != c.by and h != self.seats[c.by].founder:
                        held[c.n, h] = v = self.real(u * (c.price or 0.0), c.coin)
                        both[h, c.by] += v
        left, out = {(h, b): max(0.0, v - both[b, h]) for (h, b), v in both.items()}, {}
        for n, h in sorted(held):
            pair = h, self.contracts[n].by
            out[n, h] = min(held[n, h], left[pair])
            left[pair] -= out[n, h]
        return out

    def layers(self, live, net=None):
        """How many contracts lie between the holder of each contract and a real thing. A contract on somebody who owns only
        real things is one; on a bank that holds such contracts, two; and so on, by what share of the assets is what."""
        real = {}
        for s in self.all.values():
            price, wage = self.rate("grain", s.nation), self.rate("hours", s.nation)
            coin = s.coin
            if self.many:  # all in grain
                coin, price, wage = sum(max(0.0, self.real(q, of)) for of, q in s.purse.items()), 1.0, wage / price
            real[s.name] = coin + s.grain * price + ((0 if s.kind == "firm" else HOURS.get(s.kind, 10)) * wage * CYCLE) + (sum(f.ground for f in self.runs(s.name)) + 100 * sum(f.owner == s.name for f in self.fields.values())) * wage
        own = {s: [(c, self.real(u * (c.price or 0.0), c.coin) if net is None else net.get((c.n, s), 0.0)) for c in live if (u := c.held.get(s, 0.0)) and s != c.by and (net is None or (c.n, s) in net)] for s in self.all}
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
        # what a governor promises is coin by another name; what a founder has in its own firm is a firm, not a claim on somebody; and a job is a job
        size = {c.n: self.real((c.out() - c.held.get(self.seats[c.by].founder, 0.0)) * (c.price or 0.0), c.coin) for c in live if c.by in self.seats and c.terms.what == "coin" and c.n not in self.wages}
        new, deep, stands, in_work = Counter(), {}, Counter(), 0.0  # only what was written since agents took over, and set off
        if self.began is not None:
            net = self.between(live)
            deep = self.layers(live, net)
            for (n, h), v in net.items():
                if self.contracts[n].born >= self.began:
                    new[n] += v
                    in_work += v * self.rate("grain", self.contracts[n].coin) / self.rate("hours", self.contracts[n].coin)
                    stands[h] += v
                    stands[self.contracts[n].by] -= v
        wages = [self.rate("hours", n) / self.rate("grain", n) for n in self.place]
        total = sum(size.values())
        self.days.append({
            "day": self.day, **{k: round(v, 4) for k, v in t.items()},
            "price": 1.0 if self.many else self.rate("grain"), "wage": sum(wages) / len(wages) if self.many else self.rate("hours"),
            "claims": total, "layers": sum(v * depth[n] for n, v in size.items()) / total if total else 0.0, "deepest": max((depth[n] for n, v in size.items() if v > 1), default=0.0),
            "claims, new": sum(new.values()), "layers, new": sum(v * deep[n] for n, v in new.items()) / (sum(new.values()) or 1),
            "claims, new, in work": in_work,  # the same by what an hour goes for: grain can become dear or cheap by itself
            "claims, new, on claims": sum(v for n, v in new.items() if self.contracts[n].level > 1),  # whose very words speak of other contracts
            "claims, final": sum(max(0.0, v) for v in stands.values()),  # what is owed to somebody once whoever stands between is left out: a middleman adds to the claims, and not to this
            "new kinds out": sum(size[c.n] for c in live if c.n in size and self.first_kinds and c.kind not in self.first_kinds),
            "owed": sum(self.real(sum(c.owed.values()), c.coin) for c in live), "live contracts": len(live),
            "stock": sum(s.grain for s in self.seats.values()), "coin": {s.name: round(s.coin, 2) for s in self.seats.values()}, "ate": {s.name: round(s.memo["ate"], 3) for s in self.seats.values() if s.need},
        })  # fmt: skip
        whole, by = sum(self.land(f) for f in self.fields), Counter()
        for n, f in self.fields.items():
            by[self.root(f.run)] += self.land(n) / whole
        self.days[-1].update({"largest": round(max(by.values()), 4), "land closed": round(sum(v for k, v in by.items() if self.seats[k].kind == "firm"), 4), "firms apart": sum(s.kind == "firm" for s in self.seats.values()), "firms closed": sum(s.kind == "firm" and self.closed(n) for n, s in self.seats.items())})
        if self.minds:
            self.days[-1].update(self.lives())
        if self.goods:
            self.days[-1].update(self.made_of())
        if self.many:
            self.days[-1]["nations"] = {n: {
                "price": round(self.rate("grain", n), 4), "wage": round(self.rate("hours", n), 4), "rate": o.rate, "coin out": round(-o.seat.purse[n], 2),
                "claims": round(sum(v for k, v in size.items() if self.seats[self.contracts[k].by].nation == n), 2), "people": [x for x in self.of(n) if self.seats[x].need],
            } for n, o in self.offices.items()}  # fmt: skip

    def welfare(self, since=1, who=None):
        """What reached people, as the engines count it: only what is eaten, not what is traded (docs/concepts/demand_and_intermediation.md).
        A meal missed costs more than an extra one brings, so what evens out bad days is worth something by itself. The
        whole is a daily meal that, had by all alike every day, would be as good; and it is the product of three parts."""
        days = [d["ate"] for d in self.days if d["day"] >= since]
        size = {n: s.need for n, s in self.seats.items() if s.need and (who is None or n in who)}  # people behind a seat
        rows = {n: [max(LEAST, d[n] / size[n]) for d in days] for n in size}
        people = sum(size.values())
        mean = {n: sum(v) / len(v) for n, v in rows.items()}
        same = {n: math.exp(sum(map(math.log, v)) / len(v)) for n, v in rows.items()}
        food = sum(size[n] * mean[n] for n in size) / people
        between = math.exp(sum(size[n] * math.log(mean[n]) for n in size) / people)
        whole = math.exp(sum(size[n] * math.log(same[n]) for n in size) / people)
        return {"welfare": whole, "food": food, "shared evenly": between / food, "steady": whole / between}

    def audit(self):
        for f in self.fields.values():
            if f.owner not in self.seats or f.run not in self.seats or f.until is None and f.run != f.owner:
                raise RuntimeError(f"the land of {f.name} is nobody's")
        if short := [n for n, s in self.seats.items() if min(s.hours, s.voice) < -1e-6]:
            raise RuntimeError(f"{short[0]} has worked more hours than it has")
        for of in self.place:
            coin = sum(s.purse[of] for s in self.all.values())
            if abs(coin - self.issued[of]) > 1e-4:
                raise RuntimeError(f"the coin of {of} does not balance: {coin} for {self.issued[of]}")
        for s in self.all.values():
            if s.grain < -1e-6 or min(s.stock.values(), default=0) < -1e-6 or min((q for of, q in s.purse.items() if s.kind != "governor" or of != s.nation), default=0) < -1e-6:
                raise RuntimeError(f"{s.name} has less than nothing")
        for c in self.open.values():
            if abs(sum(c.held.values()) - c.units) > 1e-6 * max(1, c.units) or min(c.held.values(), default=0) < 0:
                raise RuntimeError(f"contract {c.n} does not balance")

    def net(self, who, of=None):
        """Coin, grain, and land and contracts at their last price, less what its own contracts are priced at. Among nations in
        grain, or in the coin of one."""
        s = self.all[who]
        live = self.live()
        held = sum(self.real(c.held.get(who, 0.0) * (c.price or 0.0) + c.owed.get(who, 0.0), c.coin) for c in live if c.by != who)
        owes = sum(self.real(c.out() * (c.price or 0.0) + sum(c.owed.values()), c.coin) for c in live if c.by == who)
        land = sum(f.price for f in self.fields.values() if f.owner == who)
        if self.many:
            return (sum(self.real(q, x) for x, q in s.purse.items()) + s.grain + land + held - owes) * (self.rate("grain", of) if of else 1.0)
        return s.coin + s.grain * self.rate("grain") + land + held - owes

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
        self.common["once, hours: n"] = 3  # so much work on one day is as plain a promise as so much coin on one day
        for k in list(self.common):
            self.common[k] = 3
        self.dawn()

    def settle(self, nation):
        """What is owed on the first day."""
        bank = nation.banks[0]
        for i, n in enumerate(nation.farms):
            p = self.phase(n)
            self.fields[n].ground = FULL / self.sowing * min(p, self.sowing)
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
                self.pays[k - 1] = k
        insurer = nation.investors[0]
        for name in nation.farms[:1] if self.many else ("Ash", "Dune"):
            day = next(d for d in range(1, 11) if self.phase(name, d) == CYCLE - 1)
            c = self.write(insurer, 1, Terms(f'max(0, {0.63 * self.usual(name):.0f} - harvest("{name}")) * price' if self.many else f'max(0, 60 - harvest("{name}")) * price', day, day), f"insurance of {name}'s harvest", free=True)
            self.move(self.contracts[c], insurer, name, 1)
            self.contracts[c].price = 5.0


def plain(b):
    return {k: v for k, v in (("coin", round(b.coin, 3)), ("of", b.of if b.coin and b.of != "Here" else None), ("grain", round(b.grain, 3)), ("hours", round(b.hours, 3)), ("land", dict(b.land)), ("contracts", dict(b.contracts)), ("promise", b.promise and (b.promise[0], b.promise[1].pays, b.promise[1].last, b.promise[1].what, b.promise[1].first, b.promise[1].every, b.promise[1].on_demand, b.promise[1].coin)), ("stuff", {k: round(v, 3) for k, v in b.stuff.items()}), ("things", dict(b.things)), ("words", b.words), ("pages", list(b.pages)), ("reading", dict(b.reading))) if v}
