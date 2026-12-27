"""The valley: one nation, from the ground to paper on paper (docs/plans/valley.md).

Twelve act for households that live on grain. Matter is dug, made and carried, and all of it is accounted for. Everything that
two or more agree on is a deal made of lines (lines.py). A purse belongs to nobody and acts as its lines say, or as those say who
have the say over it. Talk is free in what it says and binds nobody. Whoever speaks pays for the time of all who listen, in grain,
and what a word takes is the only thing that differs between versions.
"""

import functools
import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from scripts.swarm.valley import lines as L
from scripts.swarm.valley.ground import FUEL, PULL, SHAPES, Earth, Ground, task
from scripts.swarm.valley.lines import Refused

DEAR, CHEAP = 0.012, 0.00012  # grain that a word takes, for each who says or hears it
HEAD = 25  # words that every message counts as, on top of its own: somebody has to turn to it
SEATS = {"Cleo": "farm", "Dean": "farm", "Moss": "pit", "Wren": "workshop", "Fern": "work", "Reed": "work", "Hale": "work", "Iris": "work", "Cora": "saver", "Lark": "saver", "Nye": "bank", "Penn": "trader"}
GROUNDS = (("upper field", "grain", 1.1, "Cleo"), ("lower field", "grain", 0.9, "Dean"), ("pit", "stuff", 1.0, "Moss"), ("workshop", "nothing", 1.0, "Wren"))
FIRST = {"farm": (20, 40), "pit": (12, 30), "workshop": (12, 20), "work": (12, 20), "saver": (15, 150), "bank": (15, 120), "trader": (25, 80)}  # grain, coin
NEED, MOST, FLOOR = 2.0, 8.0, -3.0  # grain a day for a household; the most it can eat; and how far somebody can be behind with it
EFFORT, WILD = (0.6, 1.2, 1.8), (1.0, 2.0)  # grain that a day's work takes, new each day and for each ground; and what grows wild for whoever has no work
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
    asked: dict = field(default_factory=dict)
    yes: dict = field(default_factory=lambda: defaultdict(set))
    over: int | None = None

    def holder(self, party):
        some = self.gets.get(party)
        return max(some.items(), key=lambda x: (x[1], x[0] == party, x[0]))[0] if some else party

    def alive(self, day):
        return any(a.last is None or a.last >= day for a in self.lines)


class Valley(Earth):
    def __init__(self, seed, word=DEAR, flat=False):
        self.seed, self.word, self.flat, self.day = seed, word, flat, 1
        self.began = seed, word, flat
        self.days_jobs, self.acts, self.inside, self.ruined = {}, [], False, {}  # ruined: ground: the day from which it brings nothing, to see what feels it
        self.seats, self.purses, self.stocks = {n: Seat(n, k) for n, k in SEATS.items()}, {}, defaultdict(lambda: defaultdict(float))
        self.grounds = {n: Ground(n, b, x, o) for n, b, x, o in GROUNDS}
        self.homes, self.boards = {}, {}  # thing: household that lives with it
        self.offers, self.deals, self.owed, self.next_offer, self.next_deal = {}, {}, [], 1, 1
        self.books, self.log, self.days, self.told, self.cum, self.last = [], [], [], {}, Counter(), {}
        self.open_ground()
        for who, n in (("Moss", 10.0), ("Wren", 5.0), ("Penn", 5.0)):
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

    def burn(self, who, x, where, why):
        if self.stock(who, "grain") - x < FLOOR - 1e-9:
            raise Refused(f"{who} has {self.stock(who, 'grain'):.2f} grain, and this takes {x:.2f}")
        self.move("grain", who, where, x, why)

    def named(self, name):
        for n in (*self.seats, *self.purses):
            if n.lower() == str(name).strip().lower():
                return n
        raise Refused(f"there is nobody called {name}")

    def acts_for(self, by):
        return [by, *(p.name for p in self.purses.values() if by in p.say)]

    def effort(self, who, ground, day=None):
        r = self.luck("effort", who, day or self.day)
        return dict(zip(self.grounds, r.sample((*EFFORT, EFFORT[1]), 4), strict=True))[ground]

    def wild(self, who, day=None):
        return WILD[self.luck("wild", who, day or self.day).random() < 1 / 3]

    # --- words

    def price(self, by):
        c = self.best(by, "core")
        return self.word * (1 - 0.9 * min(1.0, self.good(c)) if c else 1.0)

    def talk(self, by, words, hearers, why):
        self.burn(by, self.price(by) * words * (1 + hearers), "*talk", why)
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

    @act
    def read(self, by, name):
        """Whoever reads pays for the reading: all that is new to them."""
        b = self.may(by, name, "read")
        rows = b["rows"][b["seen"][by] :]
        self.talk(by, sum(5 + len(t.split()) for _, _, t, _ in rows), 0, "read")
        b["seen"][by] = len(b["rows"])
        return rows

    # --- deals

    def draft(self, by, rows):
        """The lines as the valley understands them. Nothing is signed unread: see said_back."""
        if not 1 <= len(rows) <= 12:
            raise Refused("a deal has one to twelve lines")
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
            if a.kind == "say":
                a.what = self.named(a.what)
                if a.what not in self.purses:
                    raise Refused(f"{a.what} is not a purse")
            if a.kind == "thing" and a.n not in self.things:
                raise Refused(f"there is no thing {a.n}")
            if a.kind == "work" and a.who in self.purses:
                raise Refused("a purse has no hands")
            for name, args in a.calls:
                self.check(name, args, len(out))
            if self.flat and (a.kind == "gets" or any(c in ("got", "price") and (c == "got" or str(x[0]).startswith("deal")) for c, x in a.calls)):
                raise Refused("what somebody gets from a deal cannot be given on, or spoken of")
        return out

    def check(self, name, args, rows):
        x = args[0]
        if name == "brought" and x not in self.grounds or name == "got" and x not in self.deals or name in ("done", "kept") and x not in range(1, rows + 1):
            raise Refused(f"{name}({x!r}): there is no such {'ground' if name == 'brought' else 'deal' if name == 'got' else 'line'}")
        if name in ("sold", "says", "most", "has"):
            for n in args[:1] if name == "has" else args:
                if n != self.named(n):
                    raise Refused(f"{name}(): write {self.named(n)}")
        what = args[1] if name == "has" else x if name == "price" else "grain"
        if what not in ("coin", "grain") and what not in self.stuffs and not (name == "price" and str(what).startswith("deal ") and L.number(what) in self.deals):
            raise Refused(f"{name}(): there is no {what}")

    def said_back(self, rows):
        return [f"{k}. {L.says(a)}" for k, a in enumerate(rows, 1)]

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
        said = " ".join(self.said_back(rows)) + " " + str(text)
        if ends is None:
            ends = [p for p in parties] if any(a.last is None for a in rows) else []
        ends = tuple("you" if str(p).lower() == "you" else self.named(p) for p in ends)
        o = Offer(self.next_offer, by, rows, parties, hear, max(1, int(times)), self.day + max(1, int(days)) - 1, ends, str(text), board=board)
        if board:
            self.may(by, board, "write")
        if all(p in mine and self.need(p) == 1 for p in parties):  # nobody else has to sign, so it is a deal at once
            self.lacks(o, None, by, HEAD + len(said.split()))
        self.talk(by, HEAD + len(said.split()), len(hear), "offered")
        if board:
            self.boards[board]["rows"].append((self.day, by, f"offer {o.n}: {said}", o.n))
        self.next_offer += 1
        self.offers[o.n] = o
        for p in mine:
            o.yes[p].add(by)
        self.note("offer", n=o.n, by=by, to=hear, board=board, lines=self.said_back(rows), text=str(text), times=o.times, shape=L.shape(rows))
        return self.closes(o, by) or o

    def signed(self, o, p):
        return len(o.yes[p]) >= self.need(p)

    def need(self, p):
        return self.purses[p].need if p in self.purses else 1

    @act
    def sign(self, by, n):
        o = self.offers.get(n)
        if not o or o.until < self.day or by != o.by and by not in o.heard and not (o.board and self.may(by, o.board, "read")):
            raise Refused(f"offer {n} does not stand, or is not for {by}")
        mine = [p for p in self.acts_for(by) if p in o.parties and not self.signed(o, p)]
        you = "you" in o.parties and not mine and by != o.by
        if not mine and not you:
            raise Refused(f"there is nothing for {by} to sign in offer {n}")
        self.lacks(o, by if you else None, by, HEAD * 2)
        self.talk(by, HEAD, 1, "signed")
        for p in mine:
            o.yes[p].add(by)
        return self.closes(o, by, by if you else None)

    def closes(self, o, by, you=None):
        if not all(self.signed(o, p) or p == "you" and you for p in o.parties):
            return None
        self.lacks(o, you)
        rows = []
        for a in o.lines:
            b = L.Line(**{**a.__dict__, "since": {}, "calls": list(a.calls)})
            for k in ("who", "to", "asks"):
                if getattr(b, k) == "you":
                    setattr(b, k, you)
            b.since = {c: self.cum[c[0], c[1][0]] for c in b.calls if L.SEEN[c[0]][1]}
            rows.append(b)
        parties = tuple(you if p == "you" else p for p in o.parties)
        d = Deal(self.next_deal, rows, parties, self.day, tuple(you if p == "you" else p for p in o.ends), o.n, o.by, {a.to: {a.to: 1.0} for a in rows})
        self.deals[d.n], self.next_deal = d, self.next_deal + 1
        o.times -= 1
        if o.times < 1:
            del self.offers[o.n]
        self.note("deal", n=d.n, offer=o.n, by=o.by, signed=by, parties=parties, lines=self.said_back(rows), shape=L.shape(rows))
        self.settle([(d, k) for k, a in enumerate(rows, 1) if a.first == 0])
        self.priced(d)
        return d

    def lacks(self, o, you, by=None, words=0):
        """What is given at once has to be there, on every side, or nothing is signed. That goes for the grain that signing takes, too."""
        out = Counter()
        for a in o.lines:
            who = you if a.who == "you" else a.who
            if a.first == 0 and not a.cond:
                if a.kind == "amount":
                    out[who, a.what] += self.much(None, a)
                elif not self.can_give(who, a):
                    raise Refused(f"{who} does not have {L.what(a)}")
        for (who, w), x in out.items():
            if self.stock(who, w) - (self.price(by) * words if who == by and w == "grain" else 0.0) < x - 1e-9:
                raise Refused(f"{who} does not have {x:g} {w}")

    def can_give(self, who, a):
        if a.kind == "thing":
            t = self.things.get(a.n)
            return bool(t) and t.owner == t.run == who and t.n not in self.homes
        if a.kind == "ground":
            g = self.grounds[a.what]
            return g.owner == g.run == who
        if a.kind == "gets":
            return self.deals[a.n].gets[a.what].get(who, 0) >= a.part - 1e-9 and self.deals[a.n].alive(self.day)
        if a.kind == "say":
            return who in self.purses[a.what].say
        return a.kind != "page" or who in self.seats and a.what in self.seats[who].notes

    def priced(self, d):
        now = [a for a in d.lines if a.first == 0]
        if len(d.lines) == len(now) == 2:
            coin = next((a for a in now if a.kind == "amount" and a.what == "coin"), None)
            other = next((a for a in now if a is not coin), None)
            if coin and other and coin.who == other.to and not coin.cond and not other.cond:
                x = self.much(None, coin)
                if other.kind == "amount" and self.much(None, other) > 0:
                    self.last[other.what] = x / self.much(None, other)
                elif other.kind == "gets":
                    self.last[f"deal {other.n}"] = x / other.part

    @act
    def withdraw(self, by, n):
        if n not in self.offers or self.offers[n].by != by:
            raise Refused(f"{by} has no offer {n} that still stands")
        self.talk(by, HEAD, len(self.offers[n].heard), "withdrawn")
        del self.offers[n]
        self.note("withdrawn", by=by, n=n)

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
    def ask(self, by, n, k):
        d = self.deals.get(n)
        a = d.lines[k - 1] if d and 1 <= k <= len(d.lines) else None
        if not a or not a.asks or d.holder(a.asks) not in self.acts_for(by):
            raise Refused(f"{by} cannot ask for line {k} of deal {n}")
        if not a.due(self.day) or a.once and d.done[k]:
            raise Refused(f"line {k} of deal {n} cannot be asked for today")
        self.talk(by, HEAD, 1, "asked")
        d.asked[k] = self.day
        self.note("asked", by=by, deal=n, line=k)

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
            raise Refused("the say over a purse is with people, and not more of them have to agree than there are")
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
                if a.kind == "work" and a.who == who and a.due(self.day) and not (a.asks and d.asked.get(k) != self.day):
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
                self.burn(who, self.effort(who, g.name), "*effort", "effort")
            if edge:
                self.used.add(edge.n)
                power *= 1 + self.good(edge)
                self.wear(edge)
            self.taken.add(j.name)
            x = j.units * power
            self.move(j.what, "*ground", whose, x, f"job {j.name}")
            self.cum["brought", g.name] += x
            self.note("work", who=who if not engine else f"engine {engine.n}", whose=whose, job=j.name, what=j.what, units=round(x, 2), good=round(j.units, 2))
            return
        hot = self.grounds["workshop"].run in (who, whose)  # whoever runs the workshop brings its fire to the work
        if t.kind == "blend":
            if sum(sum(of.values()) for of, _, _ in t.blends) > 8.0 + 1e-9:
                raise Refused("a day is enough to blend 8 units")
            self.burn(who, self.effort(who, "workshop"), "*effort", "effort")
            some = 0
            for of, heat, name in t.blends:
                try:
                    self.blend(whose, of, heat, name, hot)
                    some += 1
                except Refused as e:
                    self.note("could not", who=who, whose=whose, why=str(e))
            return
        self.make_check(whose, t)
        if t.kind == "add" and (t.n not in self.things or self.things[t.n].owner != whose or self.things[t.n].stuff != t.stuff):
            raise Refused(f"{whose} has no thing {t.n} made of {t.stuff}")
        if not 0 < t.size <= 5:
            raise Refused("a day is enough to shape 5 units")
        self.burn(who, self.effort(who, "workshop"), "*effort", "effort")
        if t.kind == "add":
            self.add(whose, t.n, t.stuff, t.size)
        else:
            self.make(whose, t.shape, t.stuff, t.size)

    def make_check(self, whose, t):
        if self.stock(whose, t.stuff) < t.size - 1e-9:
            raise Refused(f"{whose} has {self.stock(whose, t.stuff):.1f} {t.stuff}, and it takes {t.size:g}")

    def work(self):
        """Every evening. Whoever has no work, or whose work comes to nothing, gathers what grows wild."""
        self.taken, self.used, self.showed = set(), set(), {}
        for s in self.seats.values():
            d = None if s.away else self.work_of(s.name)
            whose, t = (d[0].holder(d[1].to), task(d[1].job, self.stuffs)) if d and d[1].job else self.told.get(s.name, (s.name, s.doing)) if d else (s.name, s.doing)
            ok = False
            if t and t.kind != "nothing":
                try:
                    self.perform(s.name, t, whose)
                    ok = True
                    self.note("did", who=s.name, whose=whose, work=t.kind, deal=d[0].n if d and whose != s.name else None, named=bool(d and d[1].job), old=bool(d and d[0].born < self.day))
                except Refused as e:
                    self.note("could not", who=s.name, whose=whose, task=t.text, why=str(e))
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
                return self.cum[name, x] - a.since.get((name, args), 0.0)
            if name == "has":
                return self.stock(self.named(x), args[1])
            if name == "price":
                return self.last.get(x, 0.0)
            if name == "done":
                return d.done[x]
            if name == "kept":
                return bool(d.kept.get(x))
            said = sum(n in d.yes[k] for n in args)
            return said == len(args) if name == "says" else said * 2 > len(args)

        return go

    def much(self, d, a, k=1):
        x = float(L.value(L.parse(a.much)[0], self.see(d, k), self.day)) if d or not a.calls else 0.0
        return x if math.isfinite(x) and x > 1e-9 else 0.0

    def settle(self, rows):
        """Carries out what is due. A line that asks whether another was kept waits for that one. Who cannot pay now may be able
        to once others have paid, so we go round until nothing moves, and only then is a line broken."""
        wait = {(d.n, k): None for d, k in rows}
        while wait:
            moved = False
            for n, k in list(wait):
                d = self.deals[n]
                a = d.lines[k - 1]
                if any(name in ("kept", "done") and (n, x[0]) in wait and x[0] != k for name, x in a.calls):
                    continue
                if wait[n, k] is None:
                    due = not a.cond or bool(L.value(L.parse(a.cond)[0], self.see(d, k), self.day))
                    wait[n, k] = self.much(d, a, k) if due and a.kind == "amount" else 1.0 if due else 0.0
                    a.since = {c: self.cum[c[0], c[1][0]] for c in a.calls if L.SEEN[c[0]][1]}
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
            if not moved:
                n, k = next((x for x in wait if wait[x] is not None), next(iter(wait)))
                d, x = self.deals[n], wait.pop((n, k)) or 0.0
                a = d.lines[k - 1]
                d.kept[k] = False
                if a.kind == "amount":
                    some = max(0.0, min(x, self.stock(a.who, a.what)))
                    self.pay(d, a, some)
                    self.owed.append({"day": self.day, "deal": n, "line": k, "who": a.who, "what": a.what, "left": x - some})
                self.note("broken", deal=n, line=k, who=a.who, to=a.to, says=L.says(a), short=round(x, 2) if a.kind == "amount" else None)

    def give(self, d, k, a, x):
        if a.kind == "amount":
            if self.stock(a.who, a.what) < x - 1e-9:
                return False
            self.pay(d, a, x)
            return True
        to = d.holder(a.to)
        if a.kind == "work":
            return bool(self.showed.get((d.n, k)))
        if not self.can_give(a.who, a):
            return False
        if a.kind == "thing":
            t = self.things[a.n]
            t.run, t.until = to, a.until
            t.owner = t.owner if a.until else to
            self.told.pop(t.n, None)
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
            self.purses[a.what].say.discard(a.who)
            self.purses[a.what].say |= {to} if to in self.seats else set()
        elif to in self.seats:
            self.seats[to].notes[a.what] = self.seats[a.who].notes[a.what]
        self.note("given", deal=d.n, line=k, who=a.who, to=to, what=L.what(a))
        return True

    def carry(self, who):
        """Matter has to be brought. Whoever is out of grain brings it all the same, and is as far behind as can be."""
        c = self.best(who, "cart")
        x = CARRY * (1 - min(1.0, 1.5 * self.good(c)) if c else 1.0)
        self.move("grain", who, "*road", min(x, max(0.0, self.stock(who, "grain") - FLOOR)), "carried")

    def pay(self, d, a, x):
        if x <= 1e-9:
            return
        for to, part in list(d.gets[a.to].items()):
            self.move(a.what, a.who, to, x * part, f"deal {d.n}", d.n)
            if a.what != "coin" and to != a.who:
                self.move(a.what, to, "*road", x * part * LOSS, "lost on the way", d.n)
        if a.what == "coin":
            self.cum["got", d.n] += x
            if any(b.who == a.to and (b.kind in ("work", "thing", "ground") or b.kind == "amount" and b.what != "coin") for b in d.lines):
                self.cum["sold", a.to] += x
        else:
            self.carry(a.who)

    def collect(self):
        for o in self.owed:
            d, x = self.deals[o["deal"]], min(o["left"], max(0.0, self.stock(o["who"], o["what"])))
            if x > 1e-9:
                self.pay(d, d.lines[o["line"] - 1], x)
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
        self.work()
        self.collect()
        self.settle([(d, k) for d in list(self.deals.values()) for k, a in enumerate(d.lines, 1) if a.due(self.day) and not (a.asks and d.asked.get(k) != self.day) and not (a.once and d.done[k])])
        row = {"day": self.day, "eaten": {}, "comfort": {}}
        for s in self.seats.values():
            x = max(0.0, min(s.table, MOST, self.stock(s.name, "grain")))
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
        for s in self.seats.values():
            s.doing, s.away = None, False
        self.day += 1

    @act
    def turn(self, word, flat=False):
        """What a word costs from now on, and whether what one gets from a deal can be given on. Nothing else differs between the versions."""
        self.word, self.flat = word, flat

    @act
    def set(self, by, table=None, away=None, note=None):
        """How much the household eats, whether one stays at home, and what one writes down."""
        s = self.seats[by]
        if table is not None:
            s.table = min(MOST, max(0.0, float(table)))
        if away is not None:
            s.away = bool(away)
        if note:
            s.notes[str(note[0])[:60]] = str(note[1])[:4000]

    def audit(self):
        """Every grain, coin and unit is somewhere. Nobody has less than nothing, but for grain, down to the floor."""
        whole = defaultdict(float)
        for who, some in self.stocks.items():
            for what, x in some.items():
                whole[what] += x
                if not who.startswith("*") and x < (FLOOR if what == "grain" else 0) - 1e-6:
                    raise AssertionError(f"{who} has {x} {what}")
        assert all(abs(x) < 1e-6 for x in whole.values()), {k: v for k, v in whole.items() if abs(v) > 1e-6}
        for d in self.deals.values():
            assert all(abs(sum(g.values()) - 1) < 1e-9 for g in d.gets.values()), d
        for t in self.things.values():
            assert t.run in self.seats or t.run in self.purses, t


def carry_on(w, acts, i=0, until=None, ruined=False):
    """Plays acts again, from the i-th, up to the end of some day. In a ruined valley, what cannot be done is not done."""
    while i < len(acts) and not (until is not None and w.day > until):
        name, a, k, (offer, deal) = acts[i]
        w.next_offer, w.next_deal = offer, deal
        try:
            getattr(w, name)(*a, **k)
        except Refused:
            if not ruined:
                raise
        i += 1
    return i


def again(g, until=None):
    """The same acts on the same mornings."""
    w = Valley(*g.began)
    carry_on(w, g.acts, 0, until)
    return w


assert set(SHAPES) <= {"edge", "engine", "core", "vessel", "cart"}
