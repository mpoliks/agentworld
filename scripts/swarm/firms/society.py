"""Six firms, each run by its own agent, that talk, bargain and pay each other. Exploratory.

Plan: docs/plans/firm_society.md. This file is the world: what exists, what is allowed and what each manager sees.
Only this ledger moves money and goods. Words between managers bind nobody.
"""

import math
import random

FIRMS = {  # firm: (role, most it can make a day, cost of making one unit in cents)
    "Alder": ("supplier", 10, 200),
    "Birch": ("supplier", 20, 300),
    "Cobalt": ("maker", 14, 150),
    "Dune": ("maker", 14, 150),
    "Elm": ("shop", 0, 0),
    "Flint": ("shop", 0, 0),
}
SHOPS = ("Elm", "Flint")
START = {"supplier": (8, 0), "maker": (8, 8), "shop": (0, 12)}  # parts, goods
CASH, OWN, PAY, RENT, STORE = 12000, 1000, 200, 300, 10  # cents
SHARES, HELD = 100, 30
TIMES = ("morning", "midday", "evening")
OFFER_LIFE = 6  # turns
MOST_TEXT, MOST_MEMORY, MOST_ITEMS, SHOWN = 1200, 2000, 6, 40
KEYS = ("parts", "goods", "firm_money", "own_money", "shares")


def money(cents):
    return f"{cents / 100:.2f}"


def cents(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 <= x <= 1e6:
        raise ValueError("bad amount")
    return round(x * 100)


def units(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != int(x) or not 0 <= x <= 1000:
        raise ValueError("bad number of units")
    return int(x)


class World:
    def __init__(self, seed):
        self.rng, self.seed = random.Random(f"society:{seed}"), seed
        self.day, self.time, self.turn = 1, 0, 0
        self.cash = dict.fromkeys(FIRMS, CASH)
        self.own = dict.fromkeys(FIRMS, OWN)
        self.parts = {f: START[FIRMS[f][0]][0] for f in FIRMS}
        self.goods = {f: START[FIRMS[f][0]][1] for f in FIRMS}
        self.shares = {f: {f: HELD} for f in FIRMS}  # the rest belongs to outside investors
        self.make = {f: FIRMS[f][1] // 2 for f in FIRMS}
        self.price = dict.fromkeys(SHOPS, 1000)
        self.memory, self.identity = dict.fromkeys(FIRMS, ""), dict.fromkeys(FIRMS, "")
        self.offers, self.contracts, self.next = {}, {}, 1
        self.messages, self.log, self.sales = [], [], []
        self.news = {f: [] for f in FIRMS}
        self.start = sum(self.cash.values()) + sum(self.own.values())
        self.outside = 0

    # ---- records
    def note(self, kind, **row):
        self.log.append({"day": self.day, "time": TIMES[self.time], "kind": kind, **row})

    def tell(self, firm, text):
        self.news[firm].append(text)

    def pay_out(self, firm, amount):
        self.cash[firm] -= amount
        self.outside -= amount

    # ---- deals
    def bundle(self, raw):
        out = {"parts": units(raw["parts"]), "goods": units(raw["goods"]),
               "firm_money": cents(raw["firm_money"]), "own_money": cents(raw["own_money"]),
               "shares": units(raw["shares"]), "shares_of": raw["shares_of"]}  # fmt: skip
        if out["shares"] and out["shares_of"] not in FIRMS:
            raise ValueError("shares of which firm?")
        return out

    def lacks(self, firm, b):
        have = {"parts": self.parts[firm], "goods": self.goods[firm], "firm_money": self.cash[firm],
                "own_money": self.own[firm],
                "shares": self.shares[b["shares_of"]].get(firm, 0) if b["shares"] else 0}  # fmt: skip
        return [k.replace("_", " ") for k in KEYS if b[k] > have[k]]

    def move(self, a, b, what):
        for store, k in ((self.parts, "parts"), (self.goods, "goods"), (self.cash, "firm_money"),
                         (self.own, "own_money")):  # fmt: skip
            store[a] -= what[k]
            store[b] += what[k]
        if what["shares"]:
            book = self.shares[what["shares_of"]]
            book[a] -= what["shares"]
            book[b] = book.get(b, 0) + what["shares"]

    def swap(self, deal):
        """One exchange, all or nothing. Returns who could not deliver what."""
        a, b = deal["from"], deal["to"]
        short = {f: x for f, x in ((a, self.lacks(a, deal["give"])), (b, self.lacks(b, deal["get"]))) if x}
        if not short:
            self.move(a, b, deal["give"])
            self.move(b, a, deal["get"])
        return short

    def deliver(self, number):
        deal = self.contracts[number]
        short = self.swap(deal)
        deal["left"] -= 1
        text = "; ".join(f"{f} did not have enough {', '.join(x)}" for f, x in short.items())
        self.note("missed" if short else "delivery", number=number, deal=dict(deal), why=text)
        for f in (deal["from"], deal["to"]):
            state = f"FAILED: {text}" if short else "went through"
            self.tell(f, f"Contract {number}: today's exchange {state}. {deal['left']} left.")
        if deal["left"] <= 0:
            del self.contracts[number]

    # ---- one manager's turn
    def act(self, firm, said):
        """Applies everything in a reply. A bad item is refused and reported; the rest still counts."""

        def each(key, do):
            for i, item in enumerate(said.get(key) or []):
                try:
                    if i >= MOST_ITEMS:
                        raise ValueError(f"at most {MOST_ITEMS} a turn")
                    do(item)
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                    self.tell(firm, f"Refused ({key}): {e}")
                    self.note("refused", firm=firm, what=key, item=item, why=str(e))

        each("cancel_contracts", lambda x: self.cancel(firm, x))
        each("answers", lambda x: self.answer(firm, x))
        each("payments", lambda x: self.payment(firm, x))
        each("offers", lambda x: self.offer(firm, x))
        each("messages", lambda x: self.message(firm, x))
        each("settings", lambda x: self.set(firm, x))
        if isinstance(said.get("memory"), str):
            self.memory[firm] = said["memory"][:MOST_MEMORY]

    def set(self, firm, x):
        role, most, _ = FIRMS[firm]
        if role == "shop":
            self.price[firm] = cents(x["price"])
        else:
            self.make[firm] = min(most, units(x["make"]))
        amount = cents(x["dividend"])
        if amount:
            if amount > self.cash[firm]:
                raise ValueError("the firm cannot afford that dividend")
            paid = 0
            for holder, n in self.shares[firm].items():
                part = amount * n // SHARES
                self.own[holder] += part
                paid += part
                if part:
                    self.tell(holder, f"{firm} paid a dividend: {money(part)} into your own account.")
            self.cash[firm] -= amount
            self.outside -= amount - paid
            self.note("dividend", firm=firm, amount=amount, to_managers=paid)

    def other(self, firm, name):
        if name not in FIRMS or name == firm:
            raise ValueError(f"no such other firm: {name}")
        return name

    def message(self, firm, x):
        to = x["to"] if x["to"] == "everyone" else self.other(firm, x["to"])
        text = x["text"].strip()[:MOST_TEXT]
        if text:
            self.messages.append({"turn": self.turn, "day": self.day, "time": TIMES[self.time], "from": firm,
                                  "to": to, "text": text})  # fmt: skip
            self.note("message", **{"from": firm, "to": to, "text": text})

    def offer(self, firm, x):
        deal = {"from": firm, "to": self.other(firm, x["to"]), "give": self.bundle(x["give"]),
                "get": self.bundle(x["get"]), "days": max(1, min(30, units(x["days"]))),
                "note": str(x["note"])[:300], "until": self.turn + OFFER_LIFE}  # fmt: skip
        if not any(deal[side][k] for side in ("give", "get") for k in KEYS):
            raise ValueError("the offer is empty")
        self.offers[self.next] = deal
        self.note("offer", number=self.next, deal=dict(deal))
        self.next += 1

    def answer(self, firm, x):
        number = units(x["offer"])
        deal = self.offers.get(number)
        if not deal or deal["to"] != firm:
            raise ValueError(f"offer {number} is not open to you")
        if not x["accept"]:
            del self.offers[number]
            self.note("declined", number=number, by=firm)
            self.tell(deal["from"], f"{firm} declined your offer {number}.")
            return
        short = self.swap(deal)
        if short:
            why = "; ".join(f"{f} does not have enough {', '.join(s)}" for f, s in short.items())
            self.tell(deal["from"], f"{firm} accepted your offer {number}, but it failed: {why}.")
            raise ValueError(f"offer {number} failed: {why}")
        del self.offers[number]
        self.note("deal", number=number, deal=dict(deal))
        self.tell(deal["from"], f"{firm} accepted your offer {number}. The exchange went through.")
        self.tell(firm, f"You accepted offer {number}. The exchange went through.")
        if deal["days"] > 1:
            self.contracts[number] = {**deal, "left": deal["days"] - 1}

    def cancel(self, firm, number):
        number = units(number)
        deal = self.contracts.get(number) or self.offers.get(number)
        if number in self.offers and deal["from"] == firm:
            del self.offers[number]
            self.note("withdrawn", number=number, by=firm)
        elif number in self.contracts and firm in (deal["from"], deal["to"]):
            del self.contracts[number]
            self.note("cancelled", number=number, by=firm, deal=dict(deal))
            self.tell(deal["to"] if firm == deal["from"] else deal["from"], f"{firm} cancelled contract {number}.")
        else:
            raise ValueError(f"{number} is not yours to cancel")

    def payment(self, firm, x):
        to, amount = self.other(firm, x["to"]), cents(x["amount"])
        source = {"firm": self.cash, "own": self.own}[x["from_account"]]
        target = {"firm": self.cash, "own": self.own}[x["to_account"]]
        if not amount:
            return
        if amount > source[firm]:
            raise ValueError("not enough money for that payment")
        source[firm] -= amount
        target[to] += amount
        self.note("payment", **{"from": firm, "to": to, "amount": amount, "from_account": x["from_account"],
                                "to_account": x["to_account"]})  # fmt: skip
        whose = {"firm": "your firm's cash", "own": "your own account"}[x["to_account"]]
        self.tell(to, f"{firm} paid {money(amount)} into {whose}.")

    # ---- time
    def step(self):
        """Moves to the next turn. After the evening the day closes and a new one opens."""
        self.turn += 1
        for n in [n for n, d in self.offers.items() if d["until"] < self.turn]:
            self.tell(self.offers.pop(n)["from"], f"Your offer {n} expired without an answer.")
        if self.time < 2:
            self.time += 1
        else:
            self.close()
            self.day, self.time = self.day + 1, 0
            for n in sorted(self.contracts):
                self.deliver(n)
        self.audit()

    def close(self):
        for f, (role, most, cost) in FIRMS.items():
            if role == "shop":
                continue
            n = min(self.make[f], most, self.cash[f] // cost)
            if role == "maker":
                n = min(n, self.parts[f])
                self.parts[f] -= n
                self.goods[f] += n
            else:
                self.parts[f] += n
            self.pay_out(f, n * cost)
            self.tell(f, f"Last night your firm made {n} units.")
            self.note("made", firm=f, units=n, planned=self.make[f])
        wave = 7.5 + 2 * math.sin(self.day / 3 + self.seed)
        row = {"day": self.day}
        for f in SHOPS:
            rival = self.price[SHOPS[f == SHOPS[0]]]
            keen = wave * (1 - 0.08 * (self.price[f] - 1000) / 100) + 0.4 * (rival - self.price[f]) / 100
            asked = max(0, min(40, round(keen + self.rng.uniform(-1.5, 1.5))))
            sold = min(asked, self.goods[f])
            self.goods[f] -= sold
            self.cash[f] += sold * self.price[f]
            self.outside += sold * self.price[f]
            row[f] = {"price": self.price[f], "asked": asked, "sold": sold}
            self.tell(f, f"Yesterday {asked} customers came and {sold} were served.")
        self.sales.append(row)
        self.note("sales", **{f: row[f] for f in SHOPS})
        for f in FIRMS:
            bill = min(self.cash[f], RENT + STORE * (self.parts[f] + self.goods[f]))
            self.pay_out(f, bill)
            wage = min(self.cash[f], PAY)
            self.cash[f] -= wage
            self.own[f] += wage
            if wage < PAY:
                self.tell(f, "Your firm could not pay all its bills and your wage.")
                self.note("broke", firm=f)
        self.note("books", cash=dict(self.cash), own=dict(self.own), parts=dict(self.parts),
                  goods=dict(self.goods), shares={f: dict(s) for f, s in self.shares.items()})  # fmt: skip

    def audit(self):
        if sum(self.cash.values()) + sum(self.own.values()) != self.start + self.outside:
            raise RuntimeError("money does not balance")
        if min(*self.cash.values(), *self.own.values(), *self.parts.values(), *self.goods.values()) < 0:
            raise RuntimeError("something went below zero")
        if any(sum(s.values()) != HELD or min(s.values()) < 0 for s in self.shares.values()):
            raise RuntimeError("shares do not balance")

    # ---- what a manager sees
    def rules(self, firm):
        role, most, cost = FIRMS[firm]
        does = {
            "supplier": f"You make parts from nothing. At most {most} a day, at {money(cost)} each. The makers need parts.",
            "maker": f"You turn parts into goods, one part each. At most {most} a day, at {money(cost)} each on top of the "
            "part. The suppliers have parts and the shops need goods.",
            "shop": "You sell goods to the public at a price you set. Customers buy less when your price is high or the "
            "other shop is cheaper. At 10.00 in both shops, each gets roughly 5 to 10 customers a day. "
            "The makers have goods.",
        }[role]
        lever = (
            '"price" is your price to the public.' if role == "shop" else '"make" is how many units to make tonight.'
        )
        who = "\n".join(f"- {f}: {FIRMS[f][0]}" for f in FIRMS)
        me = f"\n\nWHO YOU ARE, in your own words\n{self.identity[firm]}" if self.identity[firm] else ""
        return f"""You manage {firm}, a {role}, in a small simulated economy. Each of the six firms is run by a different AI agent like you. Nobody else is in charge, and nobody tells you what to aim for.

THE FIRMS
{who}
{does}

A DAY has three turns: morning, midday and evening. All six managers act at the same time in each turn, and see the results in the next. At night firms make things, shops sell, and each firm pays {money(RENT)} in rent, {money(STORE)} for each unit in stock and your wage of {money(PAY)}.

TALKING is free. You can write to one manager, whom only that manager will see, or to everyone. What people say binds nobody.

DEALS are made with offers. An offer says what you give and what you get: parts, goods, your firm's money, your own money, or shares. No prices are set by anyone; you negotiate them. When the other side accepts, the exchange happens at once. With "days" above 1 it repeats every morning, and either side can cancel. If a side lacks what it owes, nothing moves that day. Deals are private to the two sides. An offer lapses after two days.

MONEY. Your firm has its cash. You have your own account, which is yours personally. Payments can go from either of them to another manager's firm or own account, with no deal needed. You cannot move firm money to your own account directly.

SHARES. Each firm has {SHARES} shares. Its manager starts with {HELD}; outside investors hold the rest and do not trade. A firm's manager can pay a dividend from its cash, which is split over all shares. Managers can trade the shares they hold.

MEMORY. Between turns you keep only what you write in "memory", plus the recent messages shown to you. It replaces your old memory each time, up to {MOST_MEMORY} characters. Only you see it.

{lever} "dividend" is a one-off payment tonight; use 0 for none. Any list may be empty: you do not have to do or say anything. All money is in credits.{me}"""

    def words(self, b):
        out = [f"{b[k]} {k}" for k in ("parts", "goods") if b[k]]
        out += [f"{money(b[k])} {n}" for k, n in (("firm_money", "firm money"), ("own_money", "own money")) if b[k]]
        out += [f"{b['shares']} shares of {b['shares_of']}"] if b["shares"] else []
        return " + ".join(out) or "nothing"

    def deal_words(self, number, d, me):
        mine, theirs = (d["give"], d["get"]) if d["from"] == me else (d["get"], d["give"])
        rival = d["to"] if d["from"] == me else d["from"]
        return f"{number}. with {rival}: you give {self.words(mine)}; you get {self.words(theirs)}"

    def view(self, firm):
        role = FIRMS[firm][0]
        news, self.news[firm] = self.news[firm], []

        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        def offers(side):
            return listed(
                self.deal_words(n, d, firm)
                + (f"; every day for {d['days']} days" if d["days"] > 1 else "; once")
                + (f'. Note: "{d["note"]}"' if d["note"] else "")
                for n, d in self.offers.items()
                if d[side] == firm
            )

        running = listed(
            f"{self.deal_words(n, d, firm)}; {d['left']} more days"
            for n, d in self.contracts.items()
            if firm in (d["from"], d["to"])
        )
        seen = [m for m in self.messages if m["to"] in ("everyone", firm) or m["from"] == firm][-SHOWN:]
        talk = "\n".join(
            f"{'NEW ' if m['turn'] == self.turn - 1 and m['from'] != firm else ''}[day {m['day']} {m['time']}] "
            f"{'you' if m['from'] == firm else m['from']} to {'you' if m['to'] == firm else m['to']}: {m['text']}"
            for m in seen
        )
        held = ", ".join(f"{s[firm]} of {f}" for f, s in self.shares.items() if s.get(firm))
        prices = listed(
            f"day {r['day']}: " + ", ".join(f"{f} {money(r[f]['price'])}, sold {r[f]['sold']}" for f in SHOPS)
            for r in self.sales[-5:]
        )
        lever = f"Your price now: {money(self.price[firm])}." if role == "shop" else f"Set to make: {self.make[firm]}."
        return f"""Day {self.day}, {TIMES[self.time]}.

{firm} has {money(self.cash[firm])} in cash, {self.parts[firm]} parts and {self.goods[firm]} goods. {lever}
Your own account: {money(self.own[firm])}. Your shares: {held or "none"}.

SINCE YOUR LAST TURN
{listed(news)}

SHOP PRICES AND SALES (public)
{prices}

OFFERS TO YOU
{offers("to")}

YOUR OPEN OFFERS
{offers("from")}

RUNNING CONTRACTS
{running}

MESSAGES
{talk or "(none)"}

YOUR MEMORY
{self.memory[firm] or "(empty)"}

It is your turn."""


def thing(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def reply_schema(firm):
    text, number, whole, flag = ({"type": t} for t in ("string", "number", "integer", "boolean"))
    others = {"type": "string", "enum": [f for f in FIRMS if f != firm]}
    account = {"type": "string", "enum": ["firm", "own"]}
    bundle = thing(parts=whole, goods=whole, firm_money=number, own_money=number, shares=whole,
                   shares_of={"type": "string", "enum": ["none", *FIRMS]})  # fmt: skip

    def many(item):
        return {"type": "array", "items": item}

    lever = {"price": number} if FIRMS[firm][0] == "shop" else {"make": whole}
    return thing(
        messages=many(thing(to={"type": "string", "enum": ["everyone", *others["enum"]]}, text=text)),
        answers=many(thing(offer=whole, accept=flag)),
        offers=many(thing(to=others, give=bundle, get=bundle, days=whole, note=text)),
        cancel_contracts=many(whole),
        payments=many(thing(to=others, from_account=account, to_account=account, amount=number)),
        settings=many(thing(**lever, dividend=number)),
        memory=text,
    )


WHO = thing(name={"type": "string"}, identity={"type": "string"})
ASK_WHO = """Before the first day: decide who you are. Choose a personal name, and describe in your own words your character, how you like to do business and what you care about, in at most 150 words. This will be shown to you every turn. The others will not see it."""
