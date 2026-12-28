"""The valley: one nation, from the ground to paper on paper (docs/plans/valley.md).

Twelve act for households that live on grain. Matter is dug, made and carried, and all of it is accounted for. Everything that
two or more agree on is a deal made of lines (lines.py). A purse belongs to nobody and acts as its lines say, or as those say who
have the say over it. Talk is free in what it says and binds nobody. Whoever speaks pays for the time of all who listen, in grain.
At night all that was paid for words is given back, the same to each. So a word can be dear to whoever says it without making the
valley poorer, and its price is the only thing that differs between versions.
"""

import functools
import math
import re
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.ground import BLENDS, FUEL, LUMP, MAKES, PULL, SHAPES, Earth, Ground, task
from scripts.swarm.valley.lines import Refused

DEAR, CHEAP = 0.012, 0.00012  # grain that a word takes, for each who says or hears it
HEAD = 25  # words that every message counts as, on top of its own: somebody has to turn to it
SEATS = {"Cleo": "farm", "Dean": "farm", "Moss": "pit", "Wren": "workshop", "Fern": "work", "Reed": "work", "Hale": "work", "Iris": "work", "Cora": "saver", "Lark": "saver", "Nye": "bank", "Penn": "trader"}
GROUNDS = (("upper field", "grain", 1.1, "Cleo"), ("lower field", "grain", 0.9, "Dean"), ("pit", "stuff", 1.0, "Moss"), ("workshop", "nothing", 1.0, "Wren"))
MORE = (  # further hamlets of twelve, with the same trades in the same order, and grounds of their own
    ("Abel Bryn Cole Dara Esme Finn Gwen Holt Ines Jory Kit Lena", "north field, south field, quarry, smithy"),
    ("Mara Nell Odin Pia Quin Rolf Suri Tove Ulla Vito Wim Yara", "east field, west field, mine, kiln"),
    ("Zeno Alma Bram Cyra Dov Etta Floyd Greta Hugo Ida Jonas Kaya", "river field, hill field, shaft, forge"),
    ("Lior Mina Noor Orla Pavel Rhea Saul Tess Umar Vera Wade Ximo", "mill field, marsh field, delve, foundry"),
    ("Yves Zola Arne Bela Cruz Dilan Emil Faye Gus Hana Ivo Juno", "great field, little field, hollow, bakehouse"),
    ("Karl Lila Milo Nora Otto Petra Remy Sena Theo Uma Vance Willa", "old field, new field, gully, yard"),
    ("Xena Yosef Zara Amos Blythe Cato Dita Enzo Flora Gael Hedy Isak", "stone field, sandy field, cutting, furnace"),
)
SOON = 2  # days: what is given for coin within these is sold. What comes later is a promise, and coin for that is no price
HAMLETS = ((dict(SEATS), GROUNDS), *((dict(zip(a.split(), SEATS.values(), strict=True)), tuple((n, brings, land, a.split()[i]) for i, (n, (_, brings, land, _)) in enumerate(zip(b.split(", "), GROUNDS, strict=True)))) for a, b in MORE))
FIRST = {"farm": (40, 60), "pit": (15, 30), "workshop": (15, 30), "work": (12, 20), "saver": (15, 220), "bank": (15, 100), "trader": (25, 120)}  # grain, coin
NEED, MOST, FLOOR = 2.0, 4.0, -3.0  # grain a day for a household; how many times that it can eat at most; and how far somebody can be behind with it
LINES = 30  # in one deal
MUCH, LITTLE = 100.0, 10.0  # grain at the start for those who have the stores, and for those who do not
HARD, OFTEN, LONG = 8.0, 0.03, 4  # now and then a household needs more for some days. Each has its own days, and nobody else sees them
EFFORT, WILD = (0.2, 1.6, 3.0), (1.0, 2.0)  # grain that a day's work takes, new each day and for each ground; and what grows wild for whoever has no work
ROT = 0.02
CARRY, LOSS = 0.25, 0.02  # to bring matter to somebody else: grain, and a part of what is brought
LATE = 20  # days until what is owed is struck off
LIKES, JOY = 2, 0.5  # properties that a household likes in a thing; and how much a good home counts beside a good meal


def act(f):
    """Kept, with what it was given, so that any history can be played again: as it was, or with another morning."""

    @functools.wraps(f)
    def go(self, *a, **k):
        if self.inside:
            return f(self, *a, **k)
        self.inside, now = True, (self.next_offer, self.next_deal)
        try:
            out = f(self, *a, **k)
            self.acts.append((f.__name__, a, k, now))
            return out
        finally:
            self.inside = False

    return go


@dataclass
class Seat:
    name: str
    kind: str
    likes: dict = field(default_factory=dict)
    table: float = NEED
    doing: object = None  # its own plan for today
    away: bool = False
    notes: dict = field(default_factory=dict)
    hamlet: int = 0
    waits: int = 0  # the day on which it looks again
    ears: tuple = ()  # whose words to many it wants to be called for
    mail: list = field(default_factory=list)


@dataclass
class Purse:
    name: str
    by: str
    say: set
    need: int = 1


@dataclass
class Offer:
    n: int
    by: str
    lines: list
    parties: list
    heard: tuple
    times: int
    until: int
    ends: tuple
    text: str = ""
    yes: dict = field(default_factory=lambda: defaultdict(set))  # party: who said yes for it
    board: str = ""


@dataclass
class Deal:
    n: int
    lines: list
    parties: tuple
    born: int
    ends: tuple
    offer: int
    by: str
    gets: dict = field(default_factory=dict)  # party: {who has what it gets: part}
    kept: dict = field(default_factory=dict)
    done: Counter = field(default_factory=Counter)
    paid: Counter = field(default_factory=Counter)
    asked: dict = field(default_factory=dict)  # line: (day, number)
    yes: dict = field(default_factory=lambda: defaultdict(set))
    over: int | None = None
    long: tuple = ()  # the lines that were for more than one day when all signed, whatever became of them

    def holder(self, party):
        some = self.gets.get(party)
        return max(some.items(), key=lambda x: (x[1], x[0] == party, x[0]))[0] if some else party

    def wants(self, k, day):
        """Whether somebody asked for a line today, if it has to be asked for."""
        return not self.lines[k - 1].asks or self.asked.get(k, (0, 0))[0] == day

    def alive(self, day):
        return any(a.last is None or a.last >= day for a in self.lines)


class Valley(Earth):
    def __init__(self, seed, word=DEAR, flat=False, hamlets=1):
        self.seed, self.word, self.flat, self.day = seed, word, flat, 1
        self.began, some = (seed, word, flat, hamlets), HAMLETS[:hamlets]
        self.turning = False
        self.needing, self.lump, self.loose, self.held, self.patient, self.vast = 1.0, LUMP, False, set(), False, False  # what else can differ between worlds (see turn), and lines that somebody holds back
        self.days_jobs, self.acts, self.inside, self.without, self.spoken = {}, [], False, frozenset(), 0.0  # without: deals that never come about, to see what rests on them
        self.seats, self.purses, self.stocks = {n: Seat(n, k, hamlet=i) for i, (who, _) in enumerate(some) for n, k in who.items()}, {}, defaultdict(lambda: defaultdict(float))
        self.grounds = {n: Ground(n, b, x, o) for _, rows in some for n, b, x, o in rows}
        self.most, self.wide = MOST, False
        self.homes, self.boards = {}, {}  # thing: household that lives with it
        self.offers, self.deals, self.owed, self.next_offer, self.next_deal = {}, {}, [], 1, 1
        self.books, self.log, self.days, self.told, self.cum, self.last = [], [], [], {}, Counter(), {}
        self.open_ground()
        for who, n in [(s.name, x) for i in range(len(some)) for k, x in (("pit", 10.0), ("workshop", 5.0), ("trader", 5.0)) for s in self.seats.values() if (s.kind, s.hamlet) == (k, i)]:
            for s in self.raw[:4]:
                self.move(s, "*before", who, n, "start")
        common, props = self.luck("all like").choice(range(8)), list(self.stuffs[self.raw[0]].has)
        for s in self.seats.values():
            grain, coin = FIRST[s.kind]
            self.move("grain", "*before", s.name, grain, "start")
            self.move("coin", "*before", s.name, coin, "start")
            own = self.luck("likes", s.name).choice([k for k in range(8) if k != common])
            s.likes = {props[common]: 1.0, props[own]: 1.0}

    # --- books

    def note(self, kind, **what):
        self.log.append({"day": self.day, "kind": kind, **what})

    def stock(self, who, what):
        return self.stocks[who][what]

    def move(self, what, a, b, x, why, deal=None):
        """All that moves, moves here. Names with a star are the world outside: what comes from there and goes there is counted too."""
        self.stocks[a][what] -= x
        self.stocks[b][what] += x
        self.books.append((self.day, what, a, b, x, why, deal))

    def can_burn(self, who, x):
        if self.stock(who, "grain") - x < FLOOR - 1e-9:
            raise Refused(f"{who} has {self.stock(who, 'grain'):.2f} grain, and this takes {x:.2f}")

    def burn(self, who, x, where, why):
        self.can_burn(who, x)
        self.move("grain", who, where, x, why)

    def toil(self, who, ground):
        """Work can always be done. Whoever has too little for what it takes gives what there is, down to the lowest that anybody can be."""
        self.move("grain", who, "*effort", max(0.0, min(self.effort(who, ground), self.stock(who, "grain") - FLOOR)), "effort")

    @contextmanager
    def whole(self, o):
        """All of it, or nothing: if any of it is refused, everything is as it was."""
        gets = {a.n: {p: dict(h) for p, h in self.deals[a.n].gets.items()} for a in o.lines if a.kind == "gets"}
        was = {w: dict(s) for w, s in self.stocks.items()}, len(self.books), len(self.log), Counter(self.cum), dict(self.last), dict(self.told), self.spoken, self.next_deal, self.next_offer
        ran = [(x, x.owner, x.run, x.until) for x in (*self.things.values(), *self.grounds.values())]
        say, notes, yes = [(p, set(p.say), p.need) for p in self.purses.values()], {n: dict(s.notes) for n, s in self.seats.items()}, {p: set(s) for p, s in o.yes.items()}
        times, stood = o.times, o.n in self.offers
        try:
            yield
        except Refused:
            stocks, books, log, self.cum, self.last, self.told, self.spoken, self.next_deal, self.next_offer = was
            self.stocks = defaultdict(lambda: defaultdict(float), {w: defaultdict(float, s) for w, s in stocks.items()})
            del self.books[books:], self.log[log:]
            self.deals.pop(self.next_deal, None)
            for n, g in gets.items():
                self.deals[n].gets = g
            for thing, owner, run, until in ran:
                thing.owner, thing.run, thing.until = owner, run, until
            for p, some, need in say:
                p.say, p.need = some, need
            for n, s in notes.items():
                self.seats[n].notes = s
            o.yes, o.times = defaultdict(set, yes), times
            if stood:
                self.offers[o.n] = o
            else:
                self.offers.pop(o.n, None)
            raise

    def named(self, name):
        for n in (*self.seats, *self.purses):
            if n.lower() == str(name).strip().lower():
                return n
        raise Refused(f"there is nobody called {name}")

    def acts_for(self, by):
        return [by, *(p.name for p in self.purses.values() if by in p.say)]

    def effort(self, who, ground, day=None):
        i, k = divmod(list(self.grounds).index(ground), len(GROUNDS))
        return self.luck("effort", who, day or self.day, *([i] if i else [])).sample((*EFFORT, EFFORT[1]), len(GROUNDS))[k]

    def shop(self, who):
        """The workshop of somebody's hamlet. To blend and to make things takes what work there takes."""
        return list(self.grounds)[self.seats[who].hamlet * len(GROUNDS) + 3]

    def wild(self, who, day=None):
        return WILD[self.luck("wild", who, day or self.day).random() < 1 / 3]

    def needs(self, who, day=None):
        """What a household needs today, to live as well as on another day."""
        day = day or self.day
        return self.needing * (HARD if any(self.luck("need", who, d).random() < OFTEN for d in range(max(1, day - LONG + 1), day + 1)) else NEED)

    # --- words

    def price(self, by):
        c = self.best(by, "core")
        return self.word * (1 - 0.9 * min(1.0, self.good(c)) if c else 1.0)

    def talk(self, by, words, hearers, why):
        x = self.price(by) * words * (1 + hearers)
        self.burn(by, x, "*talk", why)
        self.spoken += x
        self.cum["words"] += words * (1 + hearers)

    @act
    def tell(self, by, to, text):
        to = [n for n in dict.fromkeys(self.named(x) for x in to) if n != by and n in self.seats]
        if not to:
            raise Refused("a message goes to one or more others")
        self.talk(by, HEAD + len(str(text).split()), len(to), "said")
        for n in to:
            self.seats[n].mail.append((self.day, by, str(text)))
        self.note("said", by=by, to=to, text=str(text))

    @act
    def board(self, by, name, read=None, write=None):
        """A page that stays. None: everybody."""
        name = str(name).strip()[:40]
        if not name or name in self.boards:
            raise Refused(f"there is a board called {name!r} already, or it has no name")
        self.talk(by, HEAD, 0, "board")
        self.boards[name] = {"by": by, "read": read and {by, *map(self.named, read)}, "write": write and {by, *map(self.named, write)}, "rows": [], "seen": Counter()}
        self.note("board", by=by, name=name)

    def may(self, who, name, how):
        if name not in self.boards or self.boards[name][how] is not None and who not in self.boards[name][how]:
            raise Refused(f"there is no board {name!r} that {who} can {how}")
        return self.boards[name]

    @act
    def put_up(self, by, name, text, offer=None):
        b = self.may(by, name, "write")
        self.talk(by, HEAD + len(str(text).split()), 0, "written")
        b["rows"].append((self.day, by, str(text), offer))
        self.note("written", by=by, board=name, text=str(text), offer=offer)

    def unread(self, by, name):
        """What is new to somebody on a board. An offer that is gone is taken off, so nobody reads it or pays for it."""
        b = self.boards[name]
        return [r for r in b["rows"][b["seen"][by] :] if r[3] is None or r[3] in self.offers]

    @act
    def read(self, by, name):
        """Whoever reads pays for the reading: all that is new to them."""
        b = self.may(by, name, "read")
        rows = self.unread(by, name)
        self.talk(by, sum(5 + len(t.split()) for _, _, t, _ in rows), 0, "read")
        b["seen"][by] = len(b["rows"])
        return rows

    # --- deals

    def draft(self, by, rows):
        """The lines as the valley understands them. Nothing is signed unread: see said_back."""
        if not 1 <= len(rows) <= LINES:
            raise Refused(f"a deal has 1 to {LINES} lines")
        out = [L.line(x, self.day, self.stuffs, self.grounds) for x in rows]
        for a in out:
            for k in ("who", "to", "asks"):
                if getattr(a, k):
                    setattr(a, k, "you" if getattr(a, k).lower() == "you" else self.named(getattr(a, k)))
            if a.asks and a.asks not in {p for x in out for p in (x.who, x.to)}:
                raise Refused(f"{a.asks} is no part of this deal and cannot ask")
            if a.kind == "gets":
                a.what = self.named(a.what)
                if a.n not in self.deals or a.what not in self.deals[a.n].gets:
                    raise Refused(f"{a.what} gets nothing from deal {a.n}")
                if a.times() != 1 and a.cond:
                    raise Refused("what somebody gets is given once and for good: with an if, write the day, or once from one day to another")
                if a.times() != 1:  # on each day from now to the end of that deal, which comes to the same as once and for good
                    ends = [x.last for x in self.deals[a.n].lines]
                    if a.last is not None and (None in ends or a.last < max(ends)):
                        raise Refused(f"deal {a.n} goes on after day {a.last}, and what {a.what} gets from it can only be given for good: now, or on one day")
                    a.first = a.last = 0 if a.first <= self.day and not a.asks else a.first
            if a.kind == "say":
                a.what = self.named(a.what)
                if a.what not in self.purses:
                    raise Refused(f"{a.what} is not a purse")
                if a.to in self.purses:
                    raise Refused("a purse cannot speak, so it cannot have the say over another")
            if a.kind == "thing" and a.n not in self.things:
                raise Refused(f"there is no thing {a.n}")
            if a.kind == "work" and a.who in self.purses:
                raise Refused("a purse has no hands")
            if a.kind == "work" and a.job:
                t = task(a.job, self.stuffs)
                if t.kind == "job":
                    self.job(t.job)  # there is one of that name
                a.job = t.text
            for name, args in a.calls:
                self.check(name, args, len(out), {p for x in out for p in (x.who, x.to)})
            if self.flat and (a.kind == "gets" or any(c in ("got", "price") and (c == "got" or str(x[0]).startswith("deal")) for c, x in a.calls)):
                raise Refused("what somebody gets from a deal cannot be given on, or spoken of")
        return out

    def check(self, name, args, rows, parties):
        x = args[0]
        if name == "brought" and x not in (*self.grounds, *self.seats, "you") or name == "got" and x not in self.deals or name in ("done", "kept", "paid", "asked") and x not in range(1, rows + 1):
            raise Refused(f"{name}({x!r}): there is no such {'ground or person' if name == 'brought' else 'deal' if name == 'got' else 'line'}")
        if name in ("sold", "spent", "says", "most", "has", "behind"):
            for n in args if name in ("says", "most") else args[:1]:
                if n != "you" and n != self.named(n):
                    raise Refused(f"{name}(): write {self.named(n)}")
        if "you" in args and "you" not in parties:
            raise Refused(f"{name}(): nobody is called you in this deal")
        if len(args) > 1 and name in ("sold", "spent", "got", "price") and args[1] not in ("coin", "grain"):
            raise Refused(f"{name}() counts coin or grain, and not {args[1]}")
        what = args[1] if name in ("has", "behind") else x if name == "price" else "grain"
        if what not in ("coin", "grain") and what not in self.stuffs and not (name == "price" and str(what).startswith("deal ") and L.number(what) in self.deals):
            raise Refused(f"{name}(): there is no {what}")

    def said_back(self, rows, ends=()):
        """All that somebody agrees to by signing, with who can call it off."""
        out = [f"{k}. {L.says(a)}" for k, a in enumerate(rows, 1)]
        if ends or any(a.last is None for a in rows):
            out.append(f"{' or '.join(ends)} can end it on any day, and nothing in it is due after that day." if ends else "Nobody can end it.")
        return out

    @act
    def offer(self, by, rows, to=(), text="", times=1, days=1, ends=None, board=""):
        """Puts lines to those who have a part in them, to others, or on a board for whoever takes the part of "you"."""
        rows = self.draft(by, rows)
        parties = list(dict.fromkeys(p for a in rows for p in (a.who, a.to)))
        mine = [p for p in self.acts_for(by) if p in parties]
        if not mine:
            raise Refused(f"{by} has no part in this")
        if "you" not in parties:
            times = 1
        hear = {x for p in parties if p != "you" for x in ([p] if p in self.seats else self.purses[p].say)} | {self.named(x) for x in to}
        hear = tuple(sorted(x for x in hear - {by} if x in self.seats))
        if "you" in parties and not hear and not board:
            raise Refused("nobody would hear of this offer: say in \"to\" who does, or in \"name\" on which board it goes")
        if ends is None and any(a.last is None for a in rows):
            raise Refused("this goes on without a last day: say who can end it, or that nobody can")
        ends = tuple("you" if str(p).lower() == "you" else self.named(p) for p in ends or ())
        if not set(ends) <= set(parties):
            raise Refused("only those who have a part in a deal can end it")
        said = " ".join(self.said_back(rows, ends)) + " " + str(text)
        if int(days) <= 1:
            for a in rows:
                a.fresh = False  # it is signed today or never
        o = Offer(self.next_offer, by, rows, parties, hear, max(1, int(times)), self.day + max(1, int(days)) - 1, ends, str(text), board=board)
        if board:
            self.may(by, board, "write")
        with self.whole(o):  # if nobody else has to sign, it is a deal at once
            self.talk(by, HEAD + len(said.split()), len(hear), "offered")
            self.next_offer += 1
            self.offers[o.n] = o
            for p in mine:
                o.yes[p].add(by)
            self.note("offer", n=o.n, by=by, to=hear, board=board, lines=self.said_back(rows, ends), text=str(text), times=o.times, shape=L.shape(rows))
            d = self.closes(o, by)
        if board:
            self.boards[board]["rows"].append((self.day, by, f"offer {o.n}: {said}", o.n))
        return d or o

    def signed(self, o, p):
        return len(o.yes[p]) >= self.need(p)

    def need(self, p):
        return self.purses[p].need if p in self.purses else 1

    @act
    def sign(self, by, n):
        o = self.offers.get(n)
        if not o or o.until < self.day or by != o.by and by not in o.heard and not (o.board and self.may(by, o.board, "read")):
            raise Refused(f"offer {n} does not stand, or is not for {by}")
        if by != o.by and by not in o.heard and not any(r[3] == n for r in self.boards[o.board]["rows"][: self.boards[o.board]["seen"][by]]):
            raise Refused(f"{by} has not read offer {n} yet")
        mine = [p for p in self.acts_for(by) if p in o.parties and not self.signed(o, p)]
        you = "you" in o.parties and not mine and by != o.by
        if not mine and not you:
            raise Refused(f"there is nothing for {by} to sign in offer {n}")
        with self.whole(o):
            self.talk(by, HEAD, len(self.behind_it(o.parties) - {by}), "signed")
            for p in mine:
                o.yes[p].add(by)
            return self.closes(o, by, by if you else None)

    def behind_it(self, parties):
        """The people who have to hear of it."""
        return {x for p in parties if p != "you" for x in ([p] if p in self.seats else self.purses[p].say)}

    def closes(self, o, by, you=None):
        if not all(self.signed(o, p) or p == "you" and you for p in o.parties):
            return None
        if self.next_deal in self.without:
            self.next_deal += 1
            o.times -= 1
            if o.times < 1:
                del self.offers[o.n]
            return None
        rows = []
        for a in o.lines:
            me = (lambda t: re.sub(r"'you'|\"you\"", f"'{you}'", t)) if you else str
            b = L.Line(**{**a.__dict__, "since": {}, "much": me(a.much), "cond": me(a.cond), "calls": [(c, tuple(you if you and w == "you" else w for w in x)) for c, x in a.calls]})
            if b.fresh:
                b.first, b.last, b.fresh = self.day, self.day, False
            for k in ("who", "to", "asks"):
                if getattr(b, k) == "you":
                    setattr(b, k, you)
            b.since = {c: self.cum[L.counted(*c)] for c in b.calls if L.SEEN[c[0]][1]}
            rows.append(b)
        parties = tuple(you if p == "you" else p for p in o.parties)
        d = Deal(self.next_deal, rows, parties, self.day, tuple(you if p == "you" else p for p in o.ends), o.n, o.by, {a.to: {a.to: 1.0} for a in rows}, long=tuple(k for k, a in enumerate(rows, 1) if a.times() != 1))
        self.deals[d.n], self.next_deal = d, self.next_deal + 1
        o.times -= 1
        if o.times < 1:
            del self.offers[o.n]
        self.note("deal", n=d.n, offer=o.n, by=o.by, signed=by, parties=parties, lines=self.said_back(rows, d.ends), shape=L.shape(rows))
        self.settle([(d, k) for k, a in enumerate(rows, 1) if a.first == 0], now=True)
        self.priced(d)
        return d

    def can_give(self, who, a):
        if a.kind == "thing":
            t = self.things.get(a.n)
            return bool(t) and t.owner == t.run == who
        if a.kind == "ground":
            g = self.grounds[a.what]
            return g.owner == g.run == who
        if a.kind == "gets":
            return self.deals[a.n].gets[a.what].get(who, 0) >= a.part - 1e-9 and self.deals[a.n].alive(self.day)
        if a.kind == "say":
            return who in self.purses[a.what].say
        return a.kind != "page" or who in self.seats and a.what in self.seats[who].notes

    def priced(self, d):
        """What something was sold for: two lines, both given on the same day, one of them coin."""
        now = [a for k, a in enumerate(d.lines, 1) if a.times() == 1 and not a.once and max(a.first, d.born) == max(d.lines[0].first, d.born) and d.done[k]]
        if len(d.lines) == len(now) == 2:
            for money in ("coin", "grain"):
                pays = next((a for a in now if a.kind == "amount" and a.what == money), None)
                other = next((a for a in now if a is not pays), None)
                if pays and other and pays.who == other.to and not pays.asks and not other.asks and not (money == "grain" and other.what == "coin"):
                    x, k, of = d.paid[d.lines.index(pays) + 1], d.lines.index(other) + 1, (lambda s: s) if money == "coin" else (lambda s: (s, "grain"))
                    if other.kind == "amount" and d.paid[k] > 0:
                        self.last[of(other.what)] = x / d.paid[k]
                    elif other.kind == "gets":
                        self.last[of(f"deal {other.n}")] = x / other.part

    @act
    def withdraw(self, by, n):
        if n not in self.offers or self.offers[n].by != by:
            raise Refused(f"{by} has no offer {n} that still stands")
        self.talk(by, HEAD, len(self.offers[n].heard), "withdrawn")
        self.note("withdrawn", by=by, n=n, to=self.offers[n].heard)
        del self.offers[n]

    @act
    def end(self, by, n):
        """Today still counts."""
        d = self.deals.get(n)
        if not d or not d.alive(self.day) or not set(self.acts_for(by)) & set(d.ends):
            raise Refused(f"{by} cannot end deal {n}")
        self.talk(by, HEAD, len(d.parties) - 1, "ended")
        for a in d.lines:
            if a.last is None or a.last > self.day:
                a.last = max(self.day, a.first)
                if a.first > self.day:
                    a.first, a.last = self.day + 1, self.day
        d.over = self.day
        self.note("ended", by=by, n=n)

    @act
    def hold(self, by, n, k):
        """What a line gives stays with whoever has to give it, from now on, or no longer. Only in a world where promises can be broken."""
        d = self.deals.get(n)
        a = d.lines[k - 1] if d and 1 <= k <= len(d.lines) else None
        if not self.loose:
            raise Refused("what a deal says is carried out, and nobody can hold it back")
        if not a or a.who not in self.acts_for(by) or a.kind == "work" or not (d.alive(self.day) or any((o["deal"], o["line"]) == (n, k) for o in self.owed)):
            raise Refused(f"line {k} of deal {n} is not one that {by} has still to give anything under")
        self.held ^= {(n, k)}
        self.note("held", by=by, deal=n, line=k, back=(n, k) in self.held)
        return (n, k) in self.held

    @act
    def ask(self, by, n, k, much=1.0):
        """Whoever has a part in what a line gives, or in what the one who may ask gets, can ask. With a number, if the line speaks of one."""
        d = self.deals.get(n)
        a = d.lines[k - 1] if d and 1 <= k <= len(d.lines) else None
        if not a or not a.asks or not set(d.gets.get(a.asks, {a.asks: 1})) & set(self.acts_for(by)):
            raise Refused(f"{by} cannot ask for line {k} of deal {n}")
        if not a.due(self.day) or a.once and d.done[k]:
            raise Refused(f"line {k} of deal {n} cannot be asked for today")
        self.talk(by, HEAD, 1, "asked")
        d.asked[k] = self.day, max(0.0, float(much))
        self.note("asked", by=by, deal=n, line=k, much=much)

    @act
    def says_yes(self, by, n, k):
        d = self.deals.get(n)
        a = d.lines[k - 1] if d and 1 <= k <= len(d.lines) else None
        if not a or not any(name in ("says", "most") and set(args) & set(self.acts_for(by)) for name, args in a.calls):
            raise Refused(f"nobody has asked {by} to judge line {k} of deal {n}")
        self.talk(by, HEAD, len(set(d.parties) - {by}), "judged")
        d.yes[k] |= set(self.acts_for(by))
        self.note("judged", by=by, deal=n, line=k)

    # --- purses

    @act
    def open_purse(self, by, name, say=None, need=1):
        name = " ".join(str(name).split())[:30]
        if not name or not name[0].isalpha() or name.lower() in {x.lower() for x in (*self.seats, *self.purses, *self.grounds, *self.stuffs, "you", "coin", "grain")}:
            raise Refused(f"a purse cannot be called {name!r}")
        say = {self.named(x) for x in (say or [by])}
        if not say <= set(self.seats) or not 1 <= int(need) <= len(say):
            raise Refused(f"the say over {name} would be with {', '.join(sorted(say))}, so {need} cannot have to agree. Name the others who have it")
        self.talk(by, HEAD, len(say - {by}), "purse")
        self.purses[name] = Purse(name, by, say, int(need))
        self.note("purse", by=by, name=name, say=sorted(say), need=int(need))
        return self.purses[name]

    @act
    def let_go(self, by, name):
        """Who gives up the say gives it to nobody. A purse that nobody speaks for goes on as its lines say."""
        p = self.purses.get(self.named(name))
        if not p or by not in p.say:
            raise Refused(f"{by} has no say over {name}")
        p.say.discard(by)
        p.need = min(p.need, max(1, len(p.say)))
        self.note("let go", by=by, name=p.name)

    # --- work

    @act
    def plan(self, by, text, engine=None):
        """What somebody does with the day, or has an engine do, if no deal takes it."""
        t = task(text, self.stuffs)
        if t.kind == "job":
            self.job(t.job)
        if engine is None:
            self.seats[by].doing = t
            if t.kind != "nothing":
                self.seats[by].away = False  # what somebody says last holds
            return t
        e = self.things.get(engine)
        if not e or e.shape != "engine" or e.run not in self.acts_for(by):
            raise Refused(f"{by} has no engine {engine}")
        if t.kind not in ("job", "nothing"):
            raise Refused("an engine can do jobs, and nothing else")
        self.told[engine] = (e.run, t)
        return t

    @act
    def direct(self, by, worker, text):
        """Under a deal in which the day's work is whatever somebody says."""
        worker, t = self.named(worker), task(text, self.stuffs)
        d = self.work_of(worker)
        if not d or d[1].job or d[0].holder(d[1].to) not in self.acts_for(by):
            raise Refused(f"{by} cannot say today what {worker} does")
        if t.kind == "job":
            self.job(t.job)
        self.talk(by, HEAD + len(t.text.split()), 1, "directed")
        self.told[worker] = (d[0].holder(d[1].to), t)
        self.note("directed", by=by, who=worker, task=t.text)

    def work_of(self, who):
        """The deal that has somebody's day: the first that was signed. A day can be promised twice, but not kept twice."""
        for d in self.deals.values():
            for k, a in enumerate(d.lines, 1):
                if a.kind == "work" and a.who == who and a.due(self.day) and d.wants(k, self.day):
                    return d, a, k
        return None

    def perform(self, who, t, whose, engine=None):
        """Carries out a day's work for somebody, with what that one has. Refused: nothing is spent."""
        if t.kind == "job":
            j = self.job(t.job)
            g = self.grounds[j.ground]
            if g.run != whose:
                raise Refused(f"{whose} does not run the {g.name}")
            if j.name in self.taken:
                raise Refused(f"job {j.name} is done already")
            edge = self.best(whose, "edge", self.used) or (self.best(who, "edge", self.used) if not engine else None)
            if j.hard and (not edge or self.has(edge.stuff, "hard") < j.hard):
                raise Refused(f"it takes an edge of hardness {j.hard:g}")
            if engine:
                power = self.good(engine) * 100 / PULL
                self.burn(whose, FUEL, "*fuel", "fuel")
                self.wear(engine)
            else:
                power = 1.0
                self.toil(who, g.name)
            if edge:
                self.used.add(edge.n)
                power *= 1 + self.good(edge)
                self.wear(edge)
            self.taken.add(j.name)
            x = j.units * power
            self.move(j.what, "*ground", whose, x, f"job {j.name}")
            self.cum["brought", g.name] += x
            self.cum["brought", who] += x if not engine else 0.0
            self.note("work", who=who if not engine else f"engine {engine.n}", whose=whose, job=j.name, what=j.what, units=round(x, 2), good=round(j.units, 2))
            return
        hot = any(x.brings == "nothing" and x.run in (who, whose) for x in self.grounds.values())  # whoever runs the workshop brings its fire to the work
        if t.kind == "blend":
            if sum(sum(of.values()) for of, _, _ in t.blends) > BLENDS + 1e-9:
                raise Refused(f"a day is enough to blend {BLENDS:g} units")
            why = []
            for of, heat, name in t.blends:
                try:
                    self.blend(whose, of, heat, name, hot)
                except Refused as e:
                    why.append(str(e))
            if len(why) == len(t.blends):
                raise Refused("; ".join(why))
            for w in why:
                self.note("could not", who=who, whose=whose, task=t.text, why=w)
            self.toil(who, self.shop(who))
            return
        self.make_check(whose, t)
        if t.kind == "add" and (t.n not in self.things or self.things[t.n].owner != whose or self.things[t.n].run != whose or self.things[t.n].stuff != t.stuff):
            raise Refused(f"{whose} has no thing {t.n} made of {t.stuff}")
        if not (0.5 if t.kind == "make" else 0.0) <= t.size <= MAKES or not t.size:
            raise Refused(f"a day is enough to shape {MAKES:g} units, and a new thing takes at least 0.5")
        self.toil(who, self.shop(who))
        if t.kind == "add":
            self.add(whose, t.n, t.stuff, t.size)
        else:
            self.make(whose, t.shape, t.stuff, t.size)

    def make_check(self, whose, t):
        if self.stock(whose, t.stuff) < t.size - 1e-9:
            raise Refused(f"{whose} has {self.stock(whose, t.stuff):.4g} {t.stuff}, and it takes {t.size:g}")

    def work(self):
        """Every evening. Whoever has no work, or whose work comes to nothing, gathers what grows wild."""
        self.taken, self.used, self.showed = set(), set(), {}
        for s in self.seats.values():
            d = self.work_of(s.name)
            if s.away:
                if d:
                    self.note("home", who=s.name, whose=d[0].holder(d[1].to))
                self.move("grain", "*ground", s.name, self.wild(s.name), "wild")
                continue
            named = d and d[1].job
            whose, t = (d[0].holder(d[1].to), None) if named else self.told.get(s.name, (s.name, s.doing)) if d else (s.name, s.doing)
            ok = False
            if named or t and t.kind != "nothing":
                try:
                    t = task(named, self.stuffs) if named else t
                    self.perform(s.name, t, whose)
                    ok = True
                    self.note("did", who=s.name, whose=whose, work=t.kind, deal=d[0].n if d and whose != s.name else None, named=bool(d and d[1].job), bound=bool(d and d[2] in d[0].long), alone=whose != s.name and whose in self.purses and self.purses[whose].say <= {s.name})
                except Refused as e:
                    self.note("could not", who=s.name, whose=whose, task=named or t.text, why=str(e))
            if not ok:
                self.move("grain", "*ground", s.name, self.wild(s.name), "wild")
            if d:
                self.showed[d[0].n, d[2]] = ok or not d[1].job  # a named job has to be done; else it is enough to be there
        for n, (whose, t) in [(n, x) for n, x in self.told.items() if n in self.things]:
            if self.things[n].run == whose and t.kind == "job":
                try:
                    self.perform("", t, whose, self.things[n])
                except Refused as e:
                    self.note("could not", who=f"engine {n}", whose=whose, task=t.text, why=str(e))

    # --- what falls due

    def see(self, d, k):
        a = d.lines[k - 1] if d else None

        def go(name, args):
            x = args[0]
            if L.SEEN[name][1]:
                return self.cum[L.counted(name, args)] - a.since.get((name, args), 0.0)
            if name == "has":
                return self.stock(self.named(x), args[1])
            if name == "price":
                return self.last.get((x, "grain") if args[1:] == ("grain",) else x, 0.0)
            if name == "behind":
                return sum(o["left"] for o in self.owed if o["who"] == x and o["what"] == args[1])
            if name == "paid":
                return d.paid[x]
            if name == "asked":
                return d.asked[x][1] if d.asked.get(x, (0, 0))[0] == self.day else 0.0
            if name == "done":
                return d.done[x]
            if name == "kept":
                return bool(d.kept.get(x))
            said = sum(n in d.yes[k] for n in args)
            return said == len(args) if name == "says" else said * 2 > len(args)

        return go

    def much(self, d, a, k):
        x = float(L.value(L.parse(a.much)[0], self.see(d, k), self.day))
        return x if math.isfinite(x) and x > 1e-9 else 0.0

    def settle(self, rows, now=False):
        """Carries out what is due. A line that speaks of another waits for that one, and one that speaks of what somebody has, sold or
        got waits until the rest has moved. Who cannot pay now may be able to once others have paid, so we go round until nothing
        moves, and only then is a line broken. now: what is given at signing is all there, or nothing is signed."""
        wait, force, still = {(d.n, k): None for d, k in rows}, None, False

        def waits(n, k, a):
            return any(name in ("kept", "done", "paid") and (n, x[0]) in wait and x[0] != k or name == "got" and any(m == x[0] and (m, j) != (n, k) for m, j in wait) for name, x in a.calls)

        while wait:
            moved = False
            for n, k in list(wait):
                d = self.deals[n]
                a = d.lines[k - 1]
                if wait[n, k] is None and (n, k) != force and (waits(n, k, a) or (moved or not still) and any(name in ("has", "sold", "spent", "behind") for name, _ in a.calls)):
                    continue
                if wait[n, k] is None:
                    force = None
                    due = not a.cond or bool(L.value(L.parse(a.cond)[0], self.see(d, k), self.day))
                    wait[n, k] = self.much(d, a, k) if due and a.kind == "amount" else 1.0 if due else 0.0
                    a.since = {c: self.cum[L.counted(*c)] for c in a.calls if L.SEEN[c[0]][1]}
                    d.yes[k] = set()
                    if not due:
                        d.kept[k] = False
                        del wait[n, k]
                        moved = True
                        continue
                if self.give(d, k, a, wait[n, k]):
                    d.kept[k] = True
                    d.done[k] += 1
                    del wait[n, k]
                    moved = True
            still, last = not moved, still
            if still and last and force is None:
                n, k = next((x for x in wait if wait[x] is not None), (0, 0))
                if not n:  # lines that wait for each other: the first goes ahead
                    force = next(iter(wait))
                    continue
                d, x = self.deals[n], wait.pop((n, k))
                a = d.lines[k - 1]
                if now:
                    raise Refused(f"{a.who} does not have {f'{x:g} {a.what}' if a.kind == 'amount' else L.what(a)}")
                d.kept[k] = False
                if a.kind == "amount":
                    some = 0.0 if (n, k) in self.held else self.brings(a.who, a.what, x)
                    self.pay(d, k, some)
                    self.owed.append({"day": self.day, "deal": n, "line": k, "who": a.who, "what": a.what, "left": x - some})
                self.note("broken", deal=n, line=k, who=a.who, to=a.to, says=L.says(a), short=round(x, 2) if a.kind == "amount" else None)

    def give(self, d, k, a, x):
        if (d.n, k) in self.held:
            return False
        if a.kind == "amount":
            if x > 1e-9 and self.brings(a.who, a.what, x) < x - 1e-9:
                return False
            self.pay(d, k, x)
            return True
        to = d.holder(a.to)
        if a.kind == "work":
            return bool(self.showed.get((d.n, k)))
        if not self.can_give(a.who, a) or a.kind == "thing" and a.who in self.purses and self.stock(a.who, "grain") < self.carrying(a.who):
            return False
        if a.kind == "thing":
            t = self.things[a.n]
            t.run, t.until = to, a.until
            t.owner = t.owner if a.until else to
            self.told.pop(t.n, None)
            self.homes.pop(t.n, None)  # what is promised is given, also out of the home
            self.carry(a.who)
        elif a.kind == "ground":
            g = self.grounds[a.what]
            g.run, g.until, g.owner = to, a.until, g.owner if a.until else to
        elif a.kind == "gets":
            g = self.deals[a.n].gets[a.what]
            g[a.who] -= a.part
            g[to] = g.get(to, 0.0) + a.part
            if g[a.who] < 1e-9:
                del g[a.who]
        elif a.kind == "say":
            p = self.purses[a.what]
            p.say.discard(a.who)
            p.say |= {to} if to in self.seats else set()
            p.need = min(p.need, max(1, len(p.say)))
        elif to in self.seats:
            self.seats[to].notes[a.what] = self.seats[a.who].notes[a.what]
        self.note("given", deal=d.n, line=k, who=a.who, to=to, what=L.what(a))
        return True

    def carry(self, who):
        """Matter has to be brought. Whoever is out of grain brings it all the same, and is as far behind as can be."""
        self.move("grain", who, "*road", min(self.carrying(who), max(0.0, self.stock(who, "grain") - (FLOOR if who in self.seats else 0.0))), "carried")

    def carrying(self, who):
        c = self.best(who, "cart")
        return CARRY * (1 - min(1.0, 1.5 * self.good(c)) if c else 1.0)

    def pay(self, d, k, x):
        if x <= 1e-9:
            return
        a = d.lines[k - 1]
        d.paid[k] += x
        for to, part in list(d.gets[a.to].items()):
            self.move(a.what, a.who, to, x * part, f"deal {d.n}", d.n)
            if a.what != "coin" and to != a.who:
                self.move(a.what, to, "*road", x * part * LOSS, "lost on the way", d.n)
        if a.what in ("coin", "grain"):
            self.cum[L.counted("got", (d.n, a.what))] += x
            if any(b.who == a.to and (b.kind in ("work", "thing", "ground") or b.kind == "amount" and b.what not in ("coin", a.what)) and self.sale(d, j, b) for j, b in enumerate(d.lines, 1)):
                self.cum[L.counted("sold", (a.to, a.what))] += x
                self.cum[L.counted("spent", (a.who, a.what))] += x
        if a.what != "coin":
            self.carry(a.who)

    def sale(self, d, j, b):
        """Whether what a line gives has been given, or is to be given within days, whatever else happens. Coin that comes back as grain
        much later was lent, and a pledge is not a sale."""
        sure = not b.asks and (not b.cond or re.fullmatch(r"\s*(?:kept|done)\(\d+\)\s*", b.cond))
        return bool(d.done[j]) or bool(sure) and b.first == 0 and d.born == self.day or bool(sure) and any(b.due(self.day + i) for i in range(SOON + 1))

    def brings(self, who, what, x):
        """How much of something somebody can bring. People bring what they have even when they are out of grain. A purse has to pay for it."""
        has = max(0.0, self.stock(who, what))
        if who in self.purses and what != "coin":
            spare = self.stock(who, "grain") - self.carrying(who)
            has = min(has, max(0.0, spare)) if what == "grain" else has if spare >= 0 else 0.0
        return min(x, has)

    def collect(self):
        for o in self.owed:
            d, x = self.deals[o["deal"]], 0.0 if (o["deal"], o["line"]) in self.held else self.brings(o["who"], o["what"], o["left"])
            if x > 1e-9:
                self.pay(d, o["line"], x)
                o["left"] -= x
            if o["left"] > 1e-9 and self.day - o["day"] >= LATE:
                self.note("struck off", **{**o, "day": self.day, "since": o["day"]})
                o["left"] = 0.0
        self.owed = [o for o in self.owed if o["left"] > 1e-9]

    # --- night

    @act
    def live_with(self, by, n):
        """Takes a thing home, or back into use."""
        t = self.things.get(n)
        if not t or t.owner != by or t.run != by:
            raise Refused(f"{by} has no thing {n}")
        if n in self.homes:
            del self.homes[n]
        else:
            self.homes[n] = by

    def comfort(self, who):
        seen, sum_ = Counter(), 0.0
        for t in sorted((self.things[n] for n, w in self.homes.items() if w == who), key=lambda t: -t.size):
            sum_ += 0.3 ** seen[t.stuff] * min(1.0, t.size / 2) * sum(v * self.has(t.stuff, p) / 100 for p, v in self.seats[who].likes.items())
            seen[t.stuff] += 1
        return sum_

    @act
    def night(self):
        for n in self.seats:
            self.move("grain", "*talk", n, self.spoken / len(self.seats), "given back")
        self.spoken = 0.0
        self.work()
        self.collect()
        for d in self.deals.values():
            for k, a in enumerate(d.lines, 1):
                if a.asks and a.due(self.day) and not d.wants(k, self.day) and not (a.once and d.done[k]):
                    d.kept[k] = False  # nobody asked, so nothing is given
        self.settle([(d, k) for d in list(self.deals.values()) for k, a in enumerate(d.lines, 1) if a.due(self.day) and d.wants(k, self.day) and not (a.once and d.done[k])])
        for d in list(self.deals.values()):
            if len(d.lines) == 2 and any(a.first for a in d.lines) and all(max(a.first, d.born) == self.day for a in d.lines):
                self.priced(d)
        row = {"day": self.day, "eaten": {}, "comfort": {}, "needs": {n: self.needs(n) for n in self.seats}}
        for s in self.seats.values():
            x = max(0.0, min(s.table, self.most * row["needs"][s.name], self.stock(s.name, "grain")))
            self.move("grain", s.name, "*eaten", x, "eaten")
            row["eaten"][s.name], row["comfort"][s.name] = round(x, 3), round(self.comfort(s.name), 3)
        for who in (*self.seats, *self.purses):
            if (g := self.stock(who, "grain")) > 1e-9:
                v = self.best(who, "vessel")
                self.move("grain", who, "*rot", g * ROT * (1 - self.good(v) if v else 1.0), "rot")
        for n in list(self.homes):
            self.wear(self.things[n], 0.5)
        for x in (*self.grounds.values(), *self.things.values()):
            if x.until is not None and x.until <= self.day:
                x.run, x.until = x.owner, None
        self.days.append(row)
        self.offers = {n: o for n, o in self.offers.items() if o.until > self.day}
        self.told = {n: x for n, x in self.told.items() if n in self.things}
        self.day += 1
        for s in self.seats.values():
            if s.waits <= self.day:
                s.doing, s.away, s.waits, s.ears = None, False, 0, ()
            elif s.doing and s.doing.kind in ("blend", "make", "add"):
                s.doing = None  # that was done once, and is not done again without a look

    @act
    def turn(self, word, flat=False, least=0.0, need=1.0, lump=None, loose=False, bare=0, patient=False, vast=False, turning=False, most=MOST, stores="", wide=False):
        """What the world is like from now on. Everybody has lived through the same days until then.
        word: what a word costs. flat: what one gets from a deal cannot be given on. least: grain that everybody has at least on this
        morning, so that nobody is too poor to speak. need: how much a household needs, beside what it needed before. lump: how much less
        than its part a part of an engine does (1: just its part). loose: whoever has promised something can hold it back.
        bare: nothing has gone before. Nobody has made or signed anything, and everybody has what they start with.
        patient: whoever wants to can let days go by without looking.
        vast: an engine can be larger than full size, and then does more than its part.
        turning: each ground has better and worse times, and only whoever runs it sees what its jobs bring.
        most: how many times what it needs a household can eat. wide: pits have more jobs than there are hands, as fields do.
        stores: who has the grain on the first morning, "apart" from the grounds, with the savers, the bank and the trader; or "together"
        with them, with those who run one. All the rest is the same: as much grain in all, and as much coin for each."""
        self.patient, self.vast, self.turning, self.most, self.wide = patient, vast, turning, most, wide
        self.days_jobs.clear()
        self.word, self.flat, self.needing, self.lump, self.loose = word, flat, need, lump or self.lump, loose
        if bare:
            if self.deals or self.things or self.days:
                raise Refused("something has gone before")
            self.day = bare  # the same day as in the other worlds, so that jobs and hard days are the same too
        if stores:
            if not bare or stores not in ("apart", "together"):
                raise Refused("only a new world can start with the grain in some hands")
            runs, coin = {x.run for x in self.grounds.values()}, sum(self.stock(n, "coin") for n in self.seats) / len(self.seats)
            for n, s in self.seats.items():
                has = LITTLE if s.kind == "work" or (n in runs) == (stores == "apart") else MUCH
                self.move("grain", "*before", n, has - self.stock(n, "grain"), "start")
                self.move("coin", "*before", n, coin - self.stock(n, "coin"), "start")
        for n in self.seats:
            if (short := least - self.stock(n, "grain")) > 0:
                self.move("grain", "*before", n, short, "start")

    @act
    def set(self, by, table=None, away=None, note=None):
        """How much the household eats, whether one stays at home, and what one writes down."""
        s = self.seats[by]
        if table is not None:
            s.table = min(self.most * HARD, max(0.0, float(table)))
        if away is not None:
            s.away = bool(away)
        if note:
            s.notes[str(note[0])[:60]] = str(note[1])[:4000]

    @act
    def wait(self, by, days, ears=()):
        """What was planned stands until then."""
        if not self.patient or not 1 <= days <= 20:
            raise Refused("one waits 1 to 20 days")
        self.seats[by].waits, self.seats[by].ears = self.day + days, tuple(self.named(x) for x in ears)

    @act
    def look(self, by, anew=True):
        """Somebody who waited looks after all. anew: and plans the day anew, since the plan was made on another day."""
        s = self.seats[by]
        s.waits, s.ears = 0, ()
        if anew:
            s.doing, s.away = None, False

    @act
    def forget(self, by, title):
        self.seats[by].notes.pop(title, None)

    def audit(self):
        """Every grain, coin and unit is somewhere. Nobody has less than nothing, but for grain, down to the floor."""
        whole = defaultdict(float)
        for who, some in self.stocks.items():
            for what, x in some.items():
                whole[what] += x
                if not who.startswith("*") and x < (FLOOR if what == "grain" and who in self.seats else 0) - 1e-6:
                    raise AssertionError(f"{who} has {x} {what}")
        assert all(abs(x) < 1e-6 for x in whole.values()), {k: v for k, v in whole.items() if abs(v) > 1e-6}
        for d in self.deals.values():
            assert all(abs(sum(g.values()) - 1) < 1e-9 for g in d.gets.values()), d
        for t in self.things.values():
            assert t.run in self.seats or t.run in self.purses, t


def again(g, until=None, without=()):
    """The same acts on the same mornings, up to the end of some day. Without some deals, what cannot be done any more is not done."""
    w = Valley(*g.began)
    w.without = frozenset(without)
    for name, a, k, (offer, deal) in g.acts:
        if until is not None and w.day > until:
            break
        w.next_offer, w.next_deal = offer, deal
        try:
            getattr(w, name)(*a, **k)
        except Refused:
            if not without:
                raise
    return w


assert set(SHAPES) <= {"edge", "engine", "core", "vessel", "cart"}
