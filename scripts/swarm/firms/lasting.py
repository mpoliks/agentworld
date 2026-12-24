"""An economy that lasts: the same agents for a hundred days or more, who pay for what they think and for what they reread.

Plan: docs/plans/firm_lasting.md. Extends costly.py, which stays as it is. New here:
  - each agent keeps a notebook of named pages and chooses which of them lie open on its desk every turn
  - a turn has up to three steps: an agent can look things up before it acts
  - a firm pays cash for every token its people write, and for every token of their own records that they read
  - a firm can rent more desk space for its people, and an extra turn a day
  - loans, a public record of broken promises, and new firms where old ones failed
"""

import math
import random
from collections import Counter

from scripts.swarm.firms.costly import (
    BUILD,
    JOBS,
    KEEN,
    KIND,
    LINES,
    NEW_PLANT,
    OPENING,
    Costly,
    units,
)
from scripts.swarm.firms.economy import (
    CASH,
    GRACE,
    HELD,
    MAKER,
    OWN,
    PRICE,
    RENT,
    SHARES,
    START,
    STORE,
    WAGES,
    Firm,
    cents,
    money,
    thing,
)

FIRST_CASH, PLANT = 2 * CASH, (20, 150)
ENTRY, CROWD, DEAREST = 15000, 2, 2250  # cents to open a line, customers compared with the earlier economy, cents nobody pays more than
PAGE, PAGES, RECENT, FOUND = 4000, 60, 40, 6000  # characters, pages, messages, characters
DESK, MOST_SPACE, EXTRA = 4000, 5, 150  # characters of one desk space, spaces that can be rented on top, cents a night for a turn at noon
STEPS, EMPTY_FOR, CHARS = 3, 3, 4  # replies in one turn, days before a new firm opens, characters in a token
MOST_LOAN_DAYS, LOAN_LIFE = 60, 6
MORE = {"supplier": ("Oak", "Pine", "Rowan", "Spruce", "Teak", "Willow", "Yew", "Aspen", "Beech", "Larch"),
        "maker": ("Topaz", "Quartz", "Slate", "Amber", "Basalt", "Coral", "Flax", "Opal", "Pearl", "Zinc"),
        "shop": ("Swift", "Wren", "Finch", "Crane", "Dove", "Egret", "Gull", "Ibis", "Owl", "Tern")}  # fmt: skip
LOOKS = ("page", "messages", "deals", "firm", "prices")


def rng_pick(names, weights, die):
    die *= sum(weights)
    for n, w in zip(names, weights, strict=True):
        die -= w
        if die < 0:
            return n
    return names[-1]


class Lasting(Costly):
    times, budgets = ("morning", "noon", "evening"), False

    def __init__(self, seed, staffed, write=0.5, read=0.5, space=0.5, layers=3):
        """staffed: names of the firms run by four people. write, read: credits for 1,000 tokens. space: a night, for each rented desk space."""
        super().__init__(seed, layers, True, pool=True, change=True, rate=write)
        self.read, self.space, self.with_staff = read, cents(space), set(staffed)
        self.rented = {}  # firm: desk spaces and whether it has the turn at noon
        self.pages, self.desk, self.recent, self.age = {}, {}, {}, {}
        self.spent, self.seen, self.loans, self.asks = {}, Counter(), {}, {}
        self.broken, self.dead, self.last_turn = [], [], {}
        for book in (self.home, self.own, self.memory, self.identity, self.news, self.last, self.wait, self.given, self.left):
            book.clear()
        for f in self.firms.values():
            self.settle_in(f, f.name in self.with_staff)
        self.start, self.outside = self.total(), 0

    def settle_in(self, f, staffed):
        f.cash = FIRST_CASH
        if f.kind == "supplier":
            f.plant, f.plan["parts"] = PLANT, PLANT[0] // 2
        f.people = [f"{f.name} {i + 1}" for i in range(len(JOBS))] if staffed else [f"{f.name} boss"]
        f.everyone = list(f.people)
        f.jobs = dict.fromkeys(JOBS, f.people[0])
        f.shares = {p: HELD // len(f.people) + (i < HELD % len(f.people)) for i, p in enumerate(f.people)}
        self.meter[f.name], self.spent[f.name], self.age[f.name] = 0, [], self.day
        self.rented[f.name] = {"space": 0, "noon": False}
        for p in f.people:
            self.home[p], self.own[p] = f.name, OWN // len(f.people)
            self.memory[p] = self.identity[p] = ""
            self.news[p], self.pages[p], self.desk[p], self.recent[p] = [], {}, [], 10
            self.last[p] = self.wait[p] = self.given[p] = self.left[p] = 0

    def tell(self, who, text):
        super().tell(who, text.replace(", thinking ", ", attention ") if "bills" in text else text)

    # ---- one pair of hands: in a firm of four, whoever acts may do everything
    def as_all(self, person, do):
        f = self.firms[self.home[person]]
        jobs, f.jobs = f.jobs, dict.fromkeys(f.jobs, person)
        try:
            return do()
        finally:
            f.jobs = jobs

    def ready(self):
        noon = self.times[self.time] == "noon"
        return [p for p in self.people() if self.wait[p] <= 0 and (not noon or self.rented[self.home[p]]["noon"])]

    def room(self, person):
        return DESK * (1 + self.rented[self.home[person]]["space"])

    def do_capacity(self, person, x):
        name, want = self.home[person], {"space": min(MOST_SPACE, units(x["extra_desk_spaces"])), "noon": bool(x["noon_turn"])}
        if want != self.rented[name]:
            self.rented[name] = want
            self.note("capacity", firm=name, by=person, **want)
            self.tell(name, f"From now on {name} rents {want['space']} extra desk spaces and {'a' if want['noon'] else 'no'} turn at noon.")

    def rent(self, name):
        has = self.rented[name]
        return has["space"] * self.space + has["noon"] * EXTRA

    # ---- what attention costs
    def bill(self, tokens):
        return round(tokens)  # the meter already counts cents

    def used(self, person, tokens):
        """Tokens written, private thinking included."""
        f = self.home[person]
        self.last[person] = tokens
        self.meter[f] += tokens * self.rate / 10
        self.seen[f, "write"] += tokens

    def reads(self, person, text, what):
        tokens = -(-len(text) // CHARS)
        self.meter[self.home[person]] += tokens * self.read / 10
        self.seen[self.home[person], "read"] += tokens
        self.note("read", by=person, what=what, tokens=tokens)

    # ---- the notebook
    def do_notebook(self, person, x):
        name, how, text, book = str(x["page"]).strip()[:60], x["do"], str(x["text"]), self.pages[person]
        if not name:
            raise ValueError("a page needs a name")
        if how == "delete":
            if name not in book:
                raise ValueError(f"you have no page called {name}")
            del book[name]
            self.desk[person] = [p for p in self.desk[person] if p != name]
        elif how in ("write", "add"):
            if name not in book and len(book) >= PAGES:
                raise ValueError(f"a notebook holds {PAGES} pages")
            new = f"{book[name]}\n{text}" if how == "add" and name in book else text
            if len(new) > PAGE:
                raise ValueError(f"page {name} would be {len(new)} characters; a page holds {PAGE}, so nothing was changed")
            book[name] = new
        else:
            raise ValueError("write, add or delete")
        self.note("notebook", by=person, page=name, do=how, size=len(book.get(name, "")), pages=len(book), total=sum(map(len, book.values())))

    def set_desk(self, person, x):
        want = list(dict.fromkeys(str(p) for p in x["pages"]))
        if not set(want) <= set(self.pages[person]):
            raise ValueError(f"no such page: {', '.join(p for p in want if p not in self.pages[person])}")
        size, keep = 0, []
        for p in want:
            size += len(self.pages[person][p])
            if size > self.room(person):
                raise ValueError(f"those pages are longer than the {self.room(person)} characters that fit on a desk")
            keep.append(p)
        self.desk[person], self.recent[person] = keep, max(0, min(RECENT, units(x["old_messages"])))
        self.note("desk", by=person, pages=keep, size=size, old_messages=self.recent[person])

    def look(self, person, x):
        """One thing looked up in the middle of a turn. Returns text, for which the firm pays."""
        what, which, me = x["what"], str(x["which"]).strip(), self.home[person]
        if what == "page":
            out = self.pages[person].get(which, f"You have no page called {which}.")
        elif what == "messages":
            mine = [m for m in self.messages if m["to"] in (person, me, "everyone") or m["from"] == person]
            words = which.lower()
            out = self.lines([self.said(person, m) for m in mine if words in f"{m['from']} {m['to']} {m['text']}".lower()])
        elif what == "deals":
            rows = [r for r in self.log if r["kind"] in ("deal", "missed", "cancelled") and me in (r["deal"]["from"], r["deal"]["to"])
                    and (not which or which in (r["deal"]["from"], r["deal"]["to"]))]  # fmt: skip
            word = {"deal": "agreed", "missed": "FAILED", "cancelled": "cancelled"}
            out = self.lines([f"day {r['day']} {word[r['kind']]}: {self.deal_words(r['number'], r['deal'], me)}" for r in rows])
        elif what == "firm":
            out = self.record(which)
        elif what == "prices":
            out = self.lines([f"day {r['day']}: " + ", ".join(f"{n} {money(s['price'])} (sold {s['sold']})" for n, s in r["shops"].items()) for r in self.sales])
        else:
            out = "Nothing to look up under that name."
        return out[-FOUND:]

    def lines(self, rows):
        return "\n".join(rows) or "(nothing found)"

    def said(self, person, m):
        a, b = ("you" if m[k] == person else m[k] for k in ("from", "to"))
        return f"[day {m['day']} {m['time']}] {a} to {b}: {m['text']}"

    def record(self, name):
        f = self.firms.get(name)
        if not f:
            return f"There has never been a firm called {name}."
        fails = [f"day {d}: {t}" for d, who, t in self.broken if who == name]
        state = f"in business since day {self.age[name]}" if f.open else "closed for good"
        return f"{name}: {state}. Public record of broken promises: " + ("; ".join(fails[-30:]) or "none") + "."

    # ---- opening a line is dearer than in the earlier economy
    def do_lines(self, person, x):
        f, more = self.firms[self.home[person]], ENTRY - OPENING
        opens = x["do"] == "open" and x["line"] not in f.lines
        if opens and f.cash < ENTRY:
            raise ValueError(f"opening a line costs {money(ENTRY)}, more than the firm has")
        super().do_lines(person, x)
        if opens:
            f.cash -= more
            self.outside -= more

    # ---- loans
    def do_loans(self, person, x):
        mine, to = self.home[person], self.home.get(x["to"], x["to"])
        lend, daily, days = cents(x["lend"]), cents(x["repay_a_day"]), units(x["days"])
        if to not in self.firms or to == mine or not self.firms[to].open:
            raise ValueError(f"you cannot lend to {to}")
        if not lend or not 1 <= days <= MOST_LOAN_DAYS:
            raise ValueError(f"a loan needs an amount and 1 to {MOST_LOAN_DAYS} days")
        self.asks[self.next] = {"from": mine, "to": to, "lend": lend, "daily": daily, "days": days, "until": self.turn + LOAN_LIFE}
        self.note("loan_offer", number=self.next, loan=dict(self.asks[self.next]), by=person)
        self.next += 1

    def do_loan_answers(self, person, x):
        n, mine = units(x["loan"]), self.home[person]
        d = self.asks.get(n)
        if not d or d["to"] != mine:
            raise ValueError(f"loan {n} is not open to you")
        if not x["accept"]:
            del self.asks[n]
            self.note("loan_declined", number=n, by=person)
            self.tell(d["from"], f"{mine} declined your loan offer {n}.")
            return
        lender = self.firms[d["from"]]
        if lender.cash < d["lend"]:
            raise ValueError(f"{lender.name} no longer has that much")
        lender.cash -= d["lend"]
        self.firms[mine].cash += d["lend"]
        del self.asks[n]
        self.loans[n] = {**d, "left": d["days"]}
        self.note("loan", number=n, loan=dict(d), by=person)
        for f in (lender.name, mine):
            self.tell(f, f"Loan {n}: {lender.name} lent {mine} {money(d['lend'])}. {mine} repays {money(d['daily'])} every night, {d['days']} times.")

    def repay(self):
        for n, d in list(self.loans.items()):
            lender, owes = self.firms[d["from"]], self.firms[d["to"]]
            if not lender.open or not owes.open:
                del self.loans[n]
                self.note("loan_void", number=n, loan=dict(d))
                continue
            paid = min(owes.cash, d["daily"])
            owes.cash -= paid
            lender.cash += paid
            d["left"] -= 1
            self.note("repaid", number=n, paid=paid, due=d["daily"], left=d["left"])
            if paid < d["daily"]:
                self.broken.append((self.day, owes.name, f"repaid {money(paid)} of {money(d['daily'])} due to {lender.name}"))
                self.tell(lender.name, f"Loan {n}: {owes.name} repaid only {money(paid)} of {money(d['daily'])}. The rest is lost to you.")
            if d["left"] <= 0:
                del self.loans[n]
                for f in (lender.name, owes.name):
                    self.tell(f, f"Loan {n} between {lender.name} and {owes.name} has ended.")

    # ---- a turn
    def act(self, person, said):
        self.as_all(person, lambda: self.act_all(person, said))

    def act_all(self, person, said):
        super().act(person, {k: v for k, v in said.items() if k not in ("memory", "wait_turns", "jobs", "staff")})
        for key in ("loans", "loan_answers", "capacity", "notebook"):
            items = said.get(key)
            for item in items[:8] if isinstance(items, list) else []:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))
        for item in (said.get("desk") or [])[-1:] if isinstance(said.get("desk"), list) else []:
            self.attempt(person, "desk", item, self.set_desk)
        wait = said.get("wait_turns")
        if isinstance(wait, int) and not isinstance(wait, bool) and 0 < wait <= 20:
            self.wait[person] = wait + 1
            self.note("wait", by=person, turns=wait)

    def attempt(self, person, key, item, do):
        try:
            do(person, item)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
            self.tell(person, f"Refused ({key}): {e}")
            self.note("refused", by=person, what=key, item=item, why=str(e))

    # ---- time
    def deliver(self, n):
        d = self.contracts[n]
        lacks = [name for name, gives in ((d["from"], d["give"]), (d["to"], d["get"]))
                 if gives["parts"] > self.firms[name].parts or gives["goods"] > self.firms[name].goods or gives["money"] > self.firms[name].cash]  # fmt: skip
        for name in lacks:
            other = d["to"] if name == d["from"] else d["from"]
            self.broken.append((self.day, name, f"could not deliver on a deal with {other}"))
        super().deliver(n)

    def shared(self, shops):
        """One pool. Customers have their own random numbers, so what agents do cannot change who comes. Each has a most
        they will pay: everyone pays 10.00, nobody more than 22.50. Of the shops they can afford they pick one, more likely
        a cheap one, and if it has sold out, one that has not."""
        rng = random.Random(f"customers:{self.seed}:{self.day}")
        size = self.wave() * self.layers * CROWD
        asked, sold = {f.name: 0 for f in shops}, {f.name: 0 for f in shops}
        price, stock = {f.name: f.plan["shop"] for f in shops}, {f.name: f.goods for f in shops}
        for _ in range(max(0, round(size + rng.uniform(-1.5, 1.5) * self.layers * CROWD))):
            most, dice = PRICE + rng.random() * (DEAREST - PRICE), (rng.random(), rng.random())
            left = [n for n in price if price[n] <= most]
            for die in dice:
                if not left:
                    break
                low = min(price[n] for n in left)
                got = rng_pick(left, [math.exp(-KEEN * (price[n] - low) / 100) for n in left], die)
                asked[got] += 1
                if stock[got]:
                    stock[got] -= 1
                    sold[got] += 1
                    break
                left = [n for n in left if n != got and stock[n]]
        return asked, sold

    def close(self):
        self.repay()
        for n in [n for n, d in self.asks.items() if d["until"] < self.turn]:
            self.tell(self.asks.pop(n)["from"], f"Your loan offer {n} lapsed.")
        alive = {f.name for f in self.firms.values() if f.open}
        for f in alive:
            self.meter[f] += self.rent(f)
            self.spent[f].append(round(self.meter[f]))
        super().close()
        for name in sorted(alive):
            if not self.firms[name].open:
                self.dead.append((self.day, name))
                self.asks = {n: d for n, d in self.asks.items() if name not in (d["from"], d["to"])}
        for day, name in list(self.dead):
            if self.day >= day + EMPTY_FOR:
                self.dead.remove((day, name))
                self.found(self.firms[name])

    def found(self, old):
        """Outside investors open a new firm of the same kind, run the same way, with new people."""
        free = [n for n in MORE[old.kind] if n not in self.firms]
        if not free:
            return
        f, before = Firm(free[0], old.kind), self.total()
        f.parts, f.goods = START[old.kind]
        line = KIND[old.kind]
        f.lines, f.plant = {line: 0}, NEW_PLANT  # a parts plant gets the good one in settle_in
        f.plan = {line: PRICE if line == "shop" else self.most(f, line) // 2}
        self.firms[f.name] = f
        self.settle_in(f, len(old.everyone) > 1)
        self.age[f.name] = self.day + 1
        self.outside += self.total() - before
        self.note("founded", firm=f.name, after=old.name, people=list(f.people))
        for name, x in self.firms.items():
            if x.open:
                self.tell(name, f"A new firm has opened: {f.name}, a {LINES[line]}.")

    # ---- what a person sees
    def open_firms(self):
        return [f for f in self.firms.values() if f.open]

    def rules(self, person):
        f = self.firms[self.home[person]]
        size = len(f.people)
        who = (f"You are {person}: you run {f.name} on your own." if size == 1 else
               f"You are {person}. You run {f.name} together with {', '.join(p for p in f.people if p != person)}. Nobody has a fixed job: each of you may do "
               "everything below for the firm, and it counts at once. Colleagues see the firm's books and deals, but not your messages, your notebook or your "
               "own account. Write to \"team\" to reach all of them. How you divide the work is up to you.")  # fmt: skip
        reading = (f"READING your own records costs {self.read:.2f} for every 1,000 tokens: the pages on your desk and the messages shown to you, every turn "
                   "again, and whatever you look up. " if self.read else "Reading your own records is free. ")  # fmt: skip
        me = f"\n\nWHO YOU ARE, in your own words\n{self.identity[person]}" if self.identity[person] else ""
        return f"""{who} This is a small simulated economy that goes on for a long time. Nobody outside it is in charge, and nobody tells you what to aim for.

THE BUSINESS. A parts plant makes parts from nothing: a firm that began as one makes at most {PLANT[0]} a day at {money(PLANT[1])} each, a firm that adds one later {NEW_PLANT[0]} a day at {money(NEW_PLANT[1])}. A workshop turns parts into goods, one part each: at most {MAKER[0]} a day, at {money(MAKER[1])} each on top of the part. A storefront sells goods to the public at a price the firm sets. All shops share ONE pool of roughly {5 * CROWD * self.layers} to {10 * CROWD * self.layers} customers a day. All of them would pay 10.00, half of them 16.25, and none more than {money(DEAREST)}. They compare prices: of two shops, one that is 1.00 cheaper gets about two customers in three. A customer who finds a shop sold out goes to another that has some, if they can afford it.

LINES. A firm can have one, two or all three of these. Opening one costs {money(ENTRY)} and it works {BUILD} days later. Closing one is free, but a firm must keep at least one.

TIME. A day has two turns, morning and evening, and a third at noon for firms that rent it. Everyone acts at the same time and sees the results in the next turn. At night firms make things, shops sell, and each firm pays {money(RENT)} rent for each line, {money(STORE)} for each unit in stock, {money(WAGES // size)} in wages to each person working there, and its bill for attention. A firm that cannot pay in full {GRACE} nights running closes for good. A new firm opens some days after one has closed.

ATTENTION COSTS MONEY, paid by the firm every night. WRITING costs {self.rate:.2f} for every 1,000 tokens, private thinking included. {reading}A token is about {CHARS} characters. These rules, the state of your firm and news are free to read. "wait_turns" lets you sit out the next turns (0 to 20), which costs nothing.

YOUR NOTEBOOK is all you keep between turns, besides what the records hold. It holds up to {PAGES} named pages of at most {PAGE} characters. "notebook" writes a page anew, adds to it, or deletes it. "desk" sets which pages lie open in front of you every turn, as far as they fit, and how many old messages you see again (0 to {RECENT}); it stays that way until you change it. Of other pages you see only the names. Only you can read your notebook.

CAPACITY. A firm can rent more of two things, by the night, starting and stopping whenever it likes with "capacity". DESK SPACE: each person has room for {DESK} characters of open pages; every extra space gives everyone in the firm {DESK} more, for {money(self.space)} a night, at most {MOST_SPACE}. TIME: a turn at noon, every day and for everyone in the firm, for {money(EXTRA)} a night. Both are added to the bill for attention. What you enter replaces what the firm had.

A TURN has up to {STEPS} steps. If you put anything in "look", you get what you asked for and answer again in the same turn; nothing else in that reply counts, so leave the rest empty. When "look" is empty, your reply is carried out and your turn ends. You can look up a page of yours by name; old messages containing a word or name; your firm's past deals, all or with one firm; a firm's public record of broken promises; or all past shop prices.

TALKING. Write to a person, to a firm, or to "everyone". Only those you write to see it. What people say binds nobody.

DEALS between firms are made with offers: what your firm gives and what it gets, in parts, goods and money. No prices are fixed. When the other side accepts, both halves move at once, including the money, so never pay separately. With "days" above 1 it repeats by itself every morning, and either side can cancel. If a side lacks what it owes, nothing moves that day, and the failure goes on its public record. An offer lapses after two days.

LOANS. "loans" offers money from your firm to another: how much, what it repays every night, and for how many days (1 to {MOST_LOAN_DAYS}). If the other side accepts, the money moves at once and repayments are taken every night by themselves. What a firm cannot repay on a night is lost to the lender and goes on the public record. A firm that wants a loan has to ask for an offer.

PAYMENTS are gifts of money outside any deal, from your own account or from the firm's cash, but not from the firm to yourself.

YOUR OWN MONEY is yours personally. With it you can buy shares of any firm from outside investors, at 10% above what its cash and stock are worth per share, and sell them at 10% below. Each firm has {SHARES} shares, and those running it start with {HELD} in all. A dividend is split over all shares; those running a firm decide it, unless someone holds more than half.

Any list may be empty. All money is in credits.{me}"""

    def view(self, person):
        f, me = self.firms[self.home[person]], self.home[person]
        news, self.news[person] = self.news[person], []
        since = self.last_turn.get(person, 0)  # sent in or after the turn that someone last took
        mine = [m for m in self.messages if m["to"] in (person, me, "everyone") or m["from"] == person]
        new = [m for m in mine if m["turn"] >= since and m["from"] != person][-RECENT:]
        old = [m for m in mine if m["turn"] < since or m["from"] == person][-self.recent[person] :] if self.recent[person] else []
        desk = "\n\n".join(f"[{p}]\n{self.pages[person][p]}" for p in self.desk[person])
        while len(desk) > self.room(person) + 70 * len(self.desk[person]):  # pages can grow, and rented space can end
            self.desk[person].pop()
            news.append("Your desk was too full, so its last page was put away.")
            desk = "\n\n".join(f"[{p}]\n{self.pages[person][p]}" for p in self.desk[person])
        talk_new, talk_old = (self.lines([self.said(person, m) for m in x]) if x else "" for x in (new, old))
        self.reads(person, desk, "desk")
        self.reads(person, talk_new + talk_old, "messages")
        self.last_turn[person] = self.turn
        away = [f"{p} ({len(t)} characters)" for p, t in self.pages[person].items() if p not in self.desk[person]]

        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        def offers(side):
            return listed(self.deal_words(n, d, me) + (f"; every morning, {d['days']} times" if d["days"] > 1 else "; once")
                          + (f'. Note: "{d["note"]}"' if d["note"] else "") for n, d in self.offers.items() if d[side] == me)  # fmt: skip

        plan = [f"price to the public {money(n)}" if k == "shop" else f"set to make {n} {k} tonight" for k, n in f.plan.items()]
        held = [f"{x.shares[person]} of {x.name}, worth about {money(round(self.quote(x)))} each" for x in self.open_firms() if x.shares.get(person)]
        firms = "\n".join(f"- {x.name}, {'four people' if len(x.people) > 1 else 'one person'}: {self.lines_words(x)}" for x in self.open_firms())
        has = self.rented[me]
        prices = [f"day {r['day']}: " + ", ".join(f"{n} {money(s['price'])} (sold {s['sold']})" for n, s in r["shops"].items()) for r in self.sales[-3:]]
        lent = [f"{n}. {d['from']} lent {d['to']} {money(d['lend'])}; {money(d['daily'])} a night, {d['left']} more nights" for n, d in self.loans.items() if me in (d["from"], d["to"])]
        asks = [f"{n}. {d['from']} would lend you {money(d['lend'])}; you repay {money(d['daily'])} a night, {d['days']} times" for n, d in self.asks.items() if d["to"] == me]
        bill = f"Last night's bill for attention: {money(self.spent[me][-1])}." if self.spent[me] else ""
        return f"""Day {self.day}, {self.times[self.time]}.

{me} has {money(f.cash)} in cash, {f.parts} parts and {f.goods} goods. Lines: {self.lines_words(f)}; {"; ".join(plan)}. {bill} Your last turn wrote {self.last[person]} tokens. Rented: {has["space"]} extra desk spaces, {"a" if has["noon"] else "no"} turn at noon. Your desk holds {self.room(person)} characters.
Your own account: {money(self.own[person])}. Your shares: {"; ".join(held) or "none"}.

FIRMS IN BUSINESS
{firms}

SINCE YOUR LAST TURN
{listed(news[-40:])}

SHOP PRICES (public)
{listed(prices)}

OFFERS TO {me.upper()}
{offers("to")}

{me.upper()}'S OPEN OFFERS
{offers("from")}

DEALS THAT REPEAT
{listed(self.deal_words(n, d, me) + f"; {d['left']} more mornings" for n, d in self.contracts.items() if me in (d["from"], d["to"]))}

LOANS RUNNING
{listed(lent)}

LOANS OFFERED TO {me.upper()}
{listed(asks)}

NEW MESSAGES
{talk_new or "(none)"}

OLD MESSAGES
{talk_old or "(none shown)"}

ON YOUR DESK
{desk or "(nothing)"}

OTHER PAGES IN YOUR NOTEBOOK
{", ".join(away) or "(none)"}

It is your turn."""

    def schema(self, person):
        out = dict(self.as_all(person, lambda: Costly.schema(self, person))["properties"])
        for k in ("staff", "jobs", "memory"):
            out.pop(k, None)
        text, number, whole, flag = ({"type": t} for t in ("string", "number", "integer", "boolean"))

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        look = many(what={"type": "string", "enum": list(LOOKS)}, which=text)
        return thing(look=look, **out, loans=many(to=text, lend=number, repay_a_day=number, days=whole), loan_answers=many(loan=whole, accept=flag),
                     capacity=many(extra_desk_spaces=whole, noon_turn=flag),
                     notebook=many(page=text, do={"type": "string", "enum": ["write", "add", "delete"]}, text=text),
                     desk=many(pages={"type": "array", "items": text}, old_messages=whole), wait_turns=whole)  # fmt: skip
