"""Firms run by one agent or by a staff, in an economy of any size. Exploratory.

Plan: docs/plans/firm_scale.md. Successor of society.py, with clearer payments, a use for personal money, firms that
can close, and two dials: how many firms there are, and how many people run each one. Words bind nobody; the ledger
decides who may do what.
"""

import math
import random
from dataclasses import dataclass, field

from scripts.swarm.firms.society import cents, money, thing, units

NAMES = {
    "supplier": ("Alder", "Birch", "Cedar", "Hazel", "Linden", "Maple"),
    "maker": ("Cobalt", "Dune", "Garnet", "Indigo", "Jasper", "Onyx"),
    "shop": ("Elm", "Flint", "Heron", "Kite", "Lark", "Robin"),
}
SMALL, LARGE, MAKER = (10, 200), (20, 300), (14, 150)  # most a day, cost of one in cents
START = {"supplier": (8, 0), "maker": (8, 8), "shop": (0, 12)}  # parts, goods
CASH, OWN, WAGES, RENT, STORE, PRICE = 12000, 1000, 200, 300, 10, 1000  # cents
SHARES, HELD, GRACE = 100, 30, 3
WORTH = {"parts": 250, "goods": 400}  # what outside investors think stock is worth
TIMES = ("morning", "midday", "evening")
OFFER_LIFE, MOST_ITEMS, MOST_TEXT, MOST_MEMORY = 6, 6, 700, 1500
SHOWN_TO_ME, SHOWN_PUBLIC = 22, 8
JOBS = {
    "boss": "pays from the firm's cash, decides dividends and decides who holds which job",
    "buyer": "makes and accepts deals in which the firm pays money",
    "seller": "makes and accepts deals in which the firm hands over parts or goods",
    "floor": "decides how much to make, or for a shop the price to the public",
}
STAFF = {"supplier": ("boss", "seller", "floor"), "maker": ("boss", "buyer", "seller", "floor"),
         "shop": ("boss", "buyer", "floor")}  # fmt: skip
SIDE = ("parts", "goods", "money")


@dataclass
class Firm:
    name: str
    kind: str
    most: int = 0
    cost: int = 0
    cash: int = CASH
    parts: int = 0
    goods: int = 0
    lever: int = 0  # units to make tonight, or the price to the public
    unpaid: int = 0
    open: bool = True
    jobs: dict = field(default_factory=dict)  # job: person
    shares: dict = field(default_factory=dict)  # person: how many; outside investors hold the rest
    people: list = field(default_factory=list)


class Economy:
    times = TIMES  # the turns of a day

    def __init__(self, seed, layers=2, staffed=False):
        """layers: firms of each kind. staffed: one person per job, instead of one with all jobs."""
        self.rng, self.seed, self.staffed = random.Random(f"economy:{seed}"), seed, staffed
        self.day, self.time, self.turn = 1, 0, 0
        self.firms, self.home, self.own = {}, {}, {}
        for i in range(layers):
            for kind in NAMES:
                f = Firm(NAMES[kind][i], kind)
                if kind != "shop":
                    f.most, f.cost = MAKER if kind == "maker" else (SMALL, LARGE)[i % 2]
                f.lever = PRICE if kind == "shop" else f.most // 2
                f.parts, f.goods = START[kind]
                f.people = [f"{f.name} {j}" for j in (STAFF[kind] if staffed else ("boss",))]
                f.jobs = {j: f"{f.name} {j}" if staffed else f"{f.name} boss" for j in STAFF[kind]}
                f.shares = {f"{f.name} boss": HELD}
                self.firms[f.name] = f
                for p in f.people:
                    self.home[p], self.own[p] = f.name, OWN // len(f.people)
        self.memory, self.identity = dict.fromkeys(self.home, ""), dict.fromkeys(self.home, "")
        self.news = {p: [] for p in self.home}
        self.offers, self.contracts, self.next = {}, {}, 1
        self.messages, self.log, self.sales = [], [], []
        self.start, self.outside = self.total(), 0

    # ---- records
    def total(self):
        return sum(f.cash for f in self.firms.values()) + sum(self.own.values())

    def people(self):
        return [p for p, f in self.home.items() if self.firms[f].open]

    def note(self, kind, **row):
        self.log.append({"day": self.day, "time": self.times[self.time], "kind": kind, **row})

    def tell(self, who, text):
        """who: a person, or a firm for everyone in it."""
        for p in self.firms[who].people if who in self.firms else [who]:
            self.news[p].append(text)

    def head(self, firm):
        """Who controls the firm: a person with more than half the shares, or else the boss."""
        top = [p for p, n in firm.shares.items() if n > SHARES // 2]
        return top[0] if top else firm.jobs["boss"]

    # ---- deals between firms
    def side(self, x, prefix):
        return {"parts": units(x[f"{prefix}_parts"]), "goods": units(x[f"{prefix}_goods"]),
                "money": cents(x[f"{prefix}_money"])}  # fmt: skip

    def words(self, b):
        out = [f"{b[k]} {k}" for k in ("parts", "goods") if b[k]] + ([f"{money(b['money'])} money"] if b["money"] else [])
        return " + ".join(out) or "nothing"

    def allowed(self, person, gives):
        """Spending money needs the buyer's job; handing over parts or goods needs the seller's."""
        jobs = self.firms[self.home[person]].jobs
        if gives["money"] and jobs.get("buyer", jobs["boss"]) != person:
            raise ValueError("you may not spend the firm's money on deals; that is the buyer's job")
        if (gives["parts"] or gives["goods"]) and jobs.get("seller", jobs["boss"]) != person:
            raise ValueError("you may not sell the firm's stock; that is the seller's job")

    def swap(self, d):
        a, b = self.firms[d["from"]], self.firms[d["to"]]
        short = []
        for f, gives in ((a, d["give"]), (b, d["get"])):
            have = {"parts": f.parts, "goods": f.goods, "money": f.cash}
            lacks = [k for k in SIDE if gives[k] > have[k]]
            if lacks:
                short.append(f"{f.name} did not have enough {' or '.join(lacks)}")
        if not short:
            for x, y, what in ((a, b, d["give"]), (b, a, d["get"])):
                x.parts, y.parts = x.parts - what["parts"], y.parts + what["parts"]
                x.goods, y.goods = x.goods - what["goods"], y.goods + what["goods"]
                x.cash, y.cash = x.cash - what["money"], y.cash + what["money"]
        return "; ".join(short)

    def done(self, n, d, left):
        """Both sides are told exactly what moved, so that nobody pays twice."""
        for me, gave, got in ((d["from"], d["give"], d["get"]), (d["to"], d["get"], d["give"])):
            rival = d["to"] if me == d["from"] else d["from"]
            more = f" It repeats for {left} more mornings." if left else ""
            self.tell(me, f"Deal {n} with {rival} is settled: {me} gave {self.words(gave)} and received "
                          f"{self.words(got)}. Nothing more is owed for it.{more}")  # fmt: skip

    def deliver(self, n):
        d = self.contracts[n]
        why = self.swap(d)
        d["left"] -= 1
        self.note("missed" if why else "delivery", number=n, deal=dict(d), why=why)
        if why:
            for f in (d["from"], d["to"]):
                self.tell(f, f"Deal {n}: today's exchange FAILED because {why}. Nothing moved and nothing is owed "
                             f"for today. {d['left']} mornings left.")  # fmt: skip
        else:
            self.done(n, d, d["left"])
        if d["left"] <= 0:
            del self.contracts[n]

    # ---- one person's turn
    def act(self, person, said):
        def each(key, do):
            items = said.get(key)
            for i, item in enumerate(items if isinstance(items, list) else []):
                try:
                    if i >= MOST_ITEMS:
                        raise ValueError(f"at most {MOST_ITEMS} a turn")
                    do(person, item)
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                    self.tell(person, f"Refused ({key}): {e}")
                    self.note("refused", by=person, what=key, item=item, why=str(e))

        for key in ("jobs", "cancel", "answers", "payments", "investors", "offers", "messages", "settings"):
            each(key, getattr(self, f"do_{key}"))
        if isinstance(said.get("memory"), str):
            self.memory[person] = said["memory"][:MOST_MEMORY]

    def do_jobs(self, person, x):
        firm = self.firms[self.home[person]]
        if firm.jobs["boss"] != person:
            raise ValueError("only the boss hands out jobs")
        if x["job"] not in firm.jobs or x["job"] == "boss" or x["person"] not in firm.people:
            raise ValueError("no such job or person in your firm")
        if firm.jobs[x["job"]] == x["person"]:
            return
        firm.jobs[x["job"]] = x["person"]
        self.note("job", firm=firm.name, job=x["job"], person=x["person"])
        self.tell(firm.name, f"The boss gave the {x['job']}'s job to {x['person']}.")

    def do_cancel(self, person, n):
        n, mine = units(n), self.home[person]
        d = self.contracts.get(n) or self.offers.get(n)
        if not d or mine not in (d["from"], d["to"]) or (n in self.offers and d["from"] != mine):
            raise ValueError(f"{n} is not yours to cancel")
        self.allowed(person, d["give"] if d["from"] == mine else d["get"])
        running = n in self.contracts
        (self.contracts if running else self.offers).pop(n)
        self.note("cancelled" if running else "withdrawn", number=n, by=person, deal=dict(d))
        if running:
            for f in (d["from"], d["to"]):
                self.tell(f, f"{person} cancelled deal {n}. It will not repeat.")

    def do_offers(self, person, x):
        mine, to = self.home[person], self.home.get(x["to"], x["to"])  # an offer to a person is one to their firm
        if to not in self.firms:
            raise ValueError(f"there is no firm called {to}; use a name from the list of firms")
        if to == mine:
            raise ValueError("that is your own firm")
        if not self.firms[to].open:
            raise ValueError(f"{to} has closed for good")
        d = {"from": mine, "to": to, "by": person, "give": self.side(x, "give"), "get": self.side(x, "get"),
             "days": max(1, min(30, units(x["days"]))), "note": str(x["note"])[:200],
             "until": self.turn + OFFER_LIFE * len(self.times) // len(TIMES)}  # fmt: skip
        if not any((*d["give"].values(), *d["get"].values())):
            raise ValueError("the offer is empty")
        self.allowed(person, d["give"])
        self.offers[self.next] = d
        self.note("offer", number=self.next, deal=dict(d))
        self.next += 1

    def do_answers(self, person, x):
        n, mine = units(x["offer"]), self.home[person]
        d = self.offers.get(n)
        if not d or d["to"] != mine:
            raise ValueError(f"offer {n} is not open to you")
        self.allowed(person, d["get"])
        if not x["accept"]:
            del self.offers[n]
            self.note("declined", number=n, by=person)
            self.tell(d["from"], f"{person} declined your offer {n}.")
            return
        why = self.swap(d)
        if why:
            self.tell(d["from"], f"{person} accepted your offer {n}, but nothing moved: {why}. It is still open.")
            raise ValueError(f"offer {n} could not be settled: {why}. Nothing moved. It is still open")
        del self.offers[n]
        self.note("deal", number=n, deal=dict(d), by=person)
        self.done(n, d, d["days"] - 1)
        if d["days"] > 1:
            self.contracts[n] = {**d, "left": d["days"] - 1}

    def do_payments(self, person, x):
        amount, to, source = cents(x["amount"]), x["to"], x["from_account"]
        mine = self.firms[self.home[person]]
        if to not in self.own and to not in self.firms:
            raise ValueError(f"no such person or firm: {to}")
        if to in self.firms and not self.firms[to].open:
            raise ValueError(f"{to} has closed")
        if source == "firm":
            if mine.jobs["boss"] != person:
                raise ValueError("only the boss pays from the firm's cash")
            if to in (person, mine.name):
                raise ValueError("you cannot pay yourself from the firm")
        elif source != "own" or to == person:
            raise ValueError("bad payment")
        if amount > (mine.cash if source == "firm" else self.own[person]):
            raise ValueError("not enough money for that payment")
        if not amount:
            return
        if source == "firm":
            mine.cash -= amount
        else:
            self.own[person] -= amount
        if to in self.firms:
            self.firms[to].cash += amount
        else:
            self.own[to] += amount
        self.note("payment", by=person, source=source, to=to, amount=amount)
        self.tell(to, f"{person} paid {money(amount)} into {'the cash of ' + to if to in self.firms else 'your own account'}.")

    def quote(self, firm):
        """What one share trades at with outside investors, before their margin."""
        return max(1.0, (firm.cash + WORTH["parts"] * firm.parts + WORTH["goods"] * firm.goods) / SHARES)

    def do_investors(self, person, x):
        firm, buy, sell = self.firms.get(x["firm"]), units(x["buy"]), units(x["sell"])
        if not firm or not firm.open:
            raise ValueError("no such firm in business")
        have = firm.shares.get(person, 0)
        if buy and sell:
            raise ValueError("either buy or sell")
        if buy > SHARES - sum(firm.shares.values()):
            raise ValueError("the investors do not have that many left")
        if sell > have:
            raise ValueError("you do not have that many")
        price = math.ceil(buy * self.quote(firm) * 1.1) - math.floor(sell * self.quote(firm) * 0.9)
        if price > self.own[person]:
            raise ValueError("not enough of your own money")
        if not buy and not sell:
            return
        before = self.head(firm)
        self.own[person] -= price
        self.outside -= price
        firm.shares[person] = have + buy - sell
        self.note("shares", by=person, firm=firm.name, buy=buy, sell=sell, paid=price, holds=firm.shares[person])
        if self.head(firm) != before:
            self.note("control", firm=firm.name, person=self.head(firm))
            self.tell(firm.name, f"{self.head(firm)} now controls {firm.name}.")
            self.tell(person, f"You hold {firm.shares[person]} shares of {firm.name}.")

    def do_messages(self, person, x):
        to, text = x["to"], x["text"].strip()[:MOST_TEXT]
        mine = self.home[person]
        if to == "team":
            to = mine
        if to not in ("everyone", *self.firms, *self.home) or to == person or (to == mine and len(self.firms[mine].people) == 1):
            raise ValueError(f"nobody to write to: {to}")
        if text:
            self.messages.append({"turn": self.turn, "day": self.day, "time": self.times[self.time], "from": person,
                                  "to": to, "text": text})  # fmt: skip
            self.note("message", **{"from": person, "to": to, "text": text})

    def do_settings(self, person, x):
        firm = self.firms[self.home[person]]
        if "make" in x or "price" in x:
            if firm.jobs["floor"] != person:
                raise ValueError("that is not your job")
            firm.lever = cents(x["price"]) if firm.kind == "shop" else min(firm.most, units(x["make"]))
        if x.get("dividend"):
            self.dividend(person, x["dividend_firm"], cents(x["dividend"]))

    def dividend(self, person, name, amount):
        firm = self.firms.get(name)
        if not firm or not firm.open or self.head(firm) != person:
            raise ValueError("you do not decide that firm's dividend")
        if amount > firm.cash:
            raise ValueError("the firm cannot afford that dividend")
        paid = 0
        for holder, n in firm.shares.items():
            part = amount * n // SHARES
            if part:
                self.own[holder] += part
                paid += part
                self.tell(holder, f"{name} paid a dividend: {money(part)} into your own account.")
        firm.cash -= amount
        self.outside -= amount - paid
        self.note("dividend", firm=name, by=person, amount=amount, to_people=paid)

    # ---- time
    def step(self):
        self.turn += 1
        for n in [n for n, d in self.offers.items() if d["until"] < self.turn]:
            self.tell(self.offers.pop(n)["from"], f"Your offer {n} expired without an answer.")
        if self.time < len(self.times) - 1:
            self.time += 1
        else:
            self.close()
            self.day, self.time = self.day + 1, 0
            for n in sorted(self.contracts):
                self.deliver(n)
        self.audit()

    def close(self):
        alive = [f for f in self.firms.values() if f.open]
        for f in alive:
            if f.kind == "shop":
                continue
            n = min(f.lever, f.most, f.cash // f.cost, f.parts if f.kind == "maker" else f.most)
            if f.kind == "maker":
                f.parts, f.goods = f.parts - n, f.goods + n
            else:
                f.parts += n
            f.cash -= n * f.cost
            self.outside -= n * f.cost
            self.tell(f.name, f"Last night {f.name} made {n} units at a cost of {money(n * f.cost)}.")
            self.note("made", firm=f.name, units=n, planned=f.lever)
        shops = [f for f in alive if f.kind == "shop"]
        row = {"day": self.day, "shops": {}}
        wave = 7.5 + 2 * math.sin(self.day / 3 + self.seed)
        prices = {f.name: f.lever for f in shops}
        for f in shops:
            others = [p for n, p in prices.items() if n != f.name]
            rival = sum(others) / len(others) if others else PRICE
            keen = wave * (1 - 0.08 * (f.lever - PRICE) / 100) + 0.4 * (rival - f.lever) / 100
            asked = max(0, min(40, round(keen + self.rng.uniform(-1.5, 1.5))))
            sold = min(asked, f.goods)
            f.goods -= sold
            f.cash += sold * f.lever
            self.outside += sold * f.lever
            row["shops"][f.name] = {"price": f.lever, "asked": asked, "sold": sold}
            self.tell(f.name, f"Yesterday {asked} customers came and {sold} were served, for {money(sold * f.lever)}.")
        self.sales.append(row)
        self.note("sales", shops=row["shops"])
        for f in alive:
            self.bills(f)
        self.note("books", firms={f.name: {"cash": f.cash, "parts": f.parts, "goods": f.goods, "open": f.open,
                                           "shares": dict(f.shares)} for f in self.firms.values()},
                  own=dict(self.own))  # fmt: skip

    def bills(self, f):
        bill = RENT + STORE * (f.parts + f.goods)
        wage = WAGES // len(f.people)
        full = f.cash >= bill + wage * len(f.people)
        paid = min(f.cash, bill)
        f.cash -= paid
        self.outside -= paid
        for p in f.people:
            got = min(f.cash, wage)
            f.cash -= got
            self.own[p] += got
        f.unpaid = 0 if full else f.unpaid + 1
        if full:
            self.tell(f.name, f"Rent, storage and wages were paid: {money(bill + wage * len(f.people))}.")
            return
        self.note("unpaid", firm=f.name, nights=f.unpaid)
        self.tell(f.name, f"WARNING: {f.name} could not pay its bills and wages in full, {f.unpaid} night(s) running. "
                          f"At {GRACE} it closes for good.")  # fmt: skip
        if f.unpaid >= GRACE:
            f.open, f.parts, f.goods = False, 0, 0
            self.outside -= f.cash
            f.cash = 0
            self.note("closed", firm=f.name)
            for book in (self.offers, self.contracts):
                for n in [n for n, d in book.items() if f.name in (d["from"], d["to"])]:
                    del book[n]
            for p in self.news:
                self.tell(p, f"{f.name} has closed for good. Its deals are void.")

    def audit(self):
        if self.total() != self.start + self.outside:
            raise RuntimeError("money does not balance")
        if min(*self.own.values(), *(min(f.cash, f.parts, f.goods) for f in self.firms.values())) < 0:
            raise RuntimeError("something went below zero")
        if any(sum(f.shares.values()) > SHARES or min(f.shares.values()) < 0 for f in self.firms.values()):
            raise RuntimeError("shares do not balance")

    # ---- what a person sees
    def rules(self, person):
        f = self.firms[self.home[person]]
        alone = len(f.people) == 1
        does = {
            "supplier": f"{f.name} makes parts from nothing: at most {f.most} a day, at {money(f.cost)} each. Only makers can use parts.",
            "maker": f"{f.name} turns parts into goods, one part each: at most {f.most} a day, at {money(f.cost)} each on top of "
            "the part. It buys parts from suppliers and sells goods to shops.",
            "shop": f"{f.name} sells goods to the public at a price it sets. A shop cannot use parts. Customers buy less when "
            "the price is high or other shops are cheaper; at 10.00 everywhere, each shop gets roughly 5 to 10 customers a day.",
        }[f.kind]
        lists = "\n".join(f"- {k}s: {', '.join(x.name for x in self.firms.values() if x.kind == k)}" for k in NAMES)
        if alone:
            who = f"You are {person}: you run {f.name}, a {f.kind}, on your own."
            team = "Every firm is run by one AI agent like you, called its boss, for example \"Elm boss\"."
        else:
            who = f"You are {person}. You work at {f.name}, a {f.kind}, with {', '.join(p for p in f.people if p != person)}."
            jobs = "\n".join(f"- {j}: {JOBS[j]}" for j in f.jobs)
            team = (f"Every firm is run by several AI agents like you, and each does a different job. The ledger refuses what "
                    f"is not your job.\n{jobs}\nThe boss may move any job except their own to anyone in the firm. If you do "
                    "not talk to each other, nobody knows what the others plan: colleagues see the firm's books and deals, "
                    "but not your messages, your own account or your memory. Write to \"team\" to reach all of them.")  # fmt: skip
        me = f"\n\nWHO YOU ARE, in your own words\n{self.identity[person]}" if self.identity[person] else ""
        return f"""{who} This is a small simulated economy. Nobody outside it is in charge, and nobody tells you what to aim for.

THE FIRMS
{lists}
{does}
{team}

A DAY has three turns: morning, midday and evening. Everyone acts at the same time in a turn and sees the results in the next. At night firms make things, shops sell, and each firm pays rent of {money(RENT)}, {money(STORE)} for each unit in stock, and {money(WAGES // len(f.people))} in wages to each person working there. A firm that cannot pay in full {GRACE} nights running closes for good and its shares become worthless.

TALKING is free, and so is silence: say something only when you have something to say. Write to a person, to a firm, or to "everyone". Only those you write to see it. What people say binds nobody.

DEALS between firms are made with offers: what your firm gives and what it gets, in parts, goods and money. No prices are fixed; you negotiate them. When the other side accepts, both halves move AT ONCE, including the money. Never pay separately for a deal. With "days" above 1 it repeats by itself every morning, and either side can cancel. If a side lacks what it owes, nothing moves that day and nothing is owed. An offer lapses after two days. Only the two firms see a deal.

PAYMENTS are gifts of money outside any deal. You can pay from your own account to any person, or to any firm, including your own if it needs help. The boss can also pay from the firm's cash to other people or firms, but not to the boss.

YOUR OWN MONEY is yours personally. With it you can buy shares of any firm from outside investors, at 10% above what the firm's cash and stock are worth per share, and sell them back at 10% below. Each firm has {SHARES} shares, and its boss starts with {HELD}. Whoever holds more than half of a firm's shares controls it: they decide its dividend, which is split over all shares and goes into the holders' own accounts, and they see its books. Otherwise the boss decides it.

MEMORY. Between turns you keep only what you write in "memory", plus recent messages. It replaces your old memory, up to {MOST_MEMORY} characters. Only you see it.

Any list may be empty. All money is in credits.{me}"""

    def deal_words(self, n, d, me):
        mine, theirs = (d["give"], d["get"]) if d["from"] == me else (d["get"], d["give"])
        return f"{n}. with {d['to'] if d['from'] == me else d['from']}: {me} gives {self.words(mine)}, gets {self.words(theirs)}"

    def view(self, person):
        f = self.firms[self.home[person]]
        me = f.name
        news, self.news[person] = self.news[person], []

        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        def offers(side):
            return listed(self.deal_words(n, d, me) + (f"; every morning, {d['days']} times" if d["days"] > 1 else "; once")
                          + (f'. Note: "{d["note"]}"' if d["note"] else "") for n, d in self.offers.items() if d[side] == me)  # fmt: skip

        mine = [m for m in self.messages if m["to"] in (person, me) or m["from"] == person][-SHOWN_TO_ME:]
        public = [m for m in self.messages if m["to"] == "everyone" and m["from"] != person][-SHOWN_PUBLIC:]
        talk = "\n".join(
            f"{'NEW ' if m['turn'] == self.turn - 1 and m['from'] != person else ''}[day {m['day']} {m['time']}] "
            f"{'you' if m['from'] == person else m['from']} to {'you' if m['to'] == person else m['to']}: {m['text']}"
            for m in sorted(mine + public, key=lambda m: m["turn"])
        )
        prices = [f"day {r['day']}: " + ", ".join(f"{n} {money(s['price'])} (sold {s['sold']})" for n, s in r["shops"].items())
                  for r in self.sales[-3:]]  # fmt: skip
        held = [f"{x.shares[person]} of {x.name}, worth about {money(round(self.quote(x)))} each"
                for x in self.firms.values() if x.shares.get(person) and x.open]  # fmt: skip
        books = [f"{x.name}: cash {money(x.cash)}, {x.parts} parts, {x.goods} goods"
                 for x in self.firms.values() if x.open and x.name != me and self.head(x) == person]  # fmt: skip
        lever = f"Price to the public: {money(f.lever)}." if f.kind == "shop" else f"Set to make tonight: {f.lever}."
        jobs = "" if len(f.people) == 1 else "\nWho does what: " + ", ".join(f"{j}: {p}" for j, p in f.jobs.items()) + "."
        return f"""Day {self.day}, {self.times[self.time]}.

{me} has {money(f.cash)} in cash, {f.parts} parts and {f.goods} goods. {lever} One share is worth about {money(round(self.quote(f)))}.{jobs}
Your own account: {money(self.own[person])}. Your shares: {"; ".join(held) or "none"}.{" You also control " + "; ".join(books) if books else ""}

SINCE YOUR LAST TURN
{listed(news)}

SHOP PRICES (public)
{listed(prices)}

OFFERS TO {me.upper()}
{offers("to")}

{me.upper()}'S OPEN OFFERS
{offers("from")}

DEALS THAT REPEAT
{listed(self.deal_words(n, d, me) + f"; {d['left']} more mornings" for n, d in self.contracts.items() if me in (d["from"], d["to"]))}

MESSAGES
{talk or "(none)"}

YOUR MEMORY
{self.memory[person] or "(empty)"}

It is your turn."""

    def schema(self, person):
        """Only the powers that this person has now."""
        f = self.firms[self.home[person]]
        text, number, whole, flag = ({"type": t} for t in ("string", "number", "integer", "boolean"))
        account = {"type": "string", "enum": ["own", "firm"] if f.jobs["boss"] == person else ["own"]}
        controls = [x.name for x in self.firms.values() if x.open and self.head(x) == person]

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        out = {"messages": many(to=text, text=text)}
        jobs = {j for j, p in f.jobs.items() if p == person}
        if jobs & {"buyer", "seller"}:
            sides = {f"{a}_{k}": number if k == "money" else whole for a in ("give", "get") for k in SIDE}
            out |= {"answers": many(offer=whole, accept=flag), "offers": many(to=text, **sides, days=whole, note=text),
                    "cancel": {"type": "array", "items": whole}}  # fmt: skip
        if "floor" in jobs or controls:
            lever = {"price" if f.kind == "shop" else "make": number if f.kind == "shop" else whole} if "floor" in jobs else {}
            split = {"dividend": number, "dividend_firm": {"type": "string", "enum": controls}} if controls else {}
            out["settings"] = many(**lever, **split)
        if "boss" in jobs and len(f.people) > 1:
            out["jobs"] = many(job={"type": "string", "enum": [j for j in f.jobs if j != "boss"]},
                               person={"type": "string", "enum": f.people})  # fmt: skip
        out |= {"payments": many(to=text, from_account=account, amount=number),
                "investors": many(firm=text, buy=whole, sell=whole), "memory": text}  # fmt: skip
        return thing(**out)
