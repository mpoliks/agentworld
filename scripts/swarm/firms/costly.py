"""The firm economy with paid thinking, shared customers, and firms that can change what they do. Exploratory.

Plan: docs/plans/firm_thinking.md. Extends economy.py. Three switches, so that each can be turned on alone:
  pool    all shops share one pool of customers, who compare prices, instead of each shop having its own
  change  a firm can open and close lines of business: a parts plant, a workshop, a storefront
  rate    credits that a firm pays for each 1,000 tokens its people write, private thinking included
With a rate, a firm's people decide together how much each of them may think: everyone proposes a budget for every
colleague, and the average is what each gets the next day. With staff, the boss can send people home and call them back.
"""

import math

from scripts.swarm.firms import economy as base
from scripts.swarm.firms.economy import (
    GRACE,
    HELD,
    MAKER,
    MOST_MEMORY,
    PRICE,
    RENT,
    SHARES,
    STORE,
    WAGES,
    Economy,
    cents,
    money,
    thing,
    units,
)  # fmt: skip

LINES = {"parts": "parts plant", "goods": "workshop", "shop": "storefront"}
KIND = {"supplier": "parts", "maker": "goods", "shop": "shop"}
NEW_PLANT = (10, 300)  # most a day, cost of one in cents
OPENING, BUILD = 6000, 2  # cents, nights
JOBS = ("boss", "buyer", "seller", "floor")
OWN_STAFFED = 250  # cents each, so that a staff of four holds what one boss does
KEEN = 0.7  # how sharply customers compare prices, per credit
USUAL, LEAST, MOST_BUDGET = 9000, 3000, 60000  # tokens a day: at the start, for a boss at least, at most


class Costly(Economy):
    least = LEAST

    def __init__(self, seed, layers=2, staffed=False, pool=False, change=False, rate=0.0):
        super().__init__(seed, layers, staffed)
        self.pool, self.change, self.rate, self.layers = pool, change, rate, layers
        self.meter = {}
        for f in self.firms.values():
            f.lines = {KIND[f.kind]: 0}  # line: first day on which it works
            f.plan = {KIND[f.kind]: f.lever}
            f.plant = (f.most, f.cost) if f.kind == "supplier" else NEW_PLANT
            if staffed:
                f.people = [f"{f.name} {j}" for j in JOBS]
                f.jobs = {j: f"{f.name} {j}" for j in JOBS}
            f.everyone = list(f.people)
            self.meter[f.name] = 0
        self.home = {p: f.name for f in self.firms.values() for p in f.people}
        self.own = {p: OWN_STAFFED if staffed else base.OWN for p in self.home}
        self.memory, self.identity = dict.fromkeys(self.home, ""), dict.fromkeys(self.home, "")
        self.news = {p: [] for p in self.home}
        self.last, self.wait = dict.fromkeys(self.home, 0), dict.fromkeys(self.home, 0)
        self.given, self.left = dict.fromkeys(self.home, USUAL), dict.fromkeys(self.home, USUAL)
        self.wish = {}  # person: what they propose for each colleague
        self.start = self.total()

    def people(self):
        return [p for p, f in self.home.items() if self.firms[f].open and p in self.firms[f].people]

    @property
    def budgets(self):
        return bool(self.rate)

    def ready(self):
        """Who takes a turn now: not those who chose to wait, nor those whose budget for today is spent."""
        return [p for p in self.people() if self.wait[p] <= 0 and (not self.budgets or self.left[p] > 0)]

    def step(self):
        for p in self.wait:
            self.wait[p] -= 1
        super().step()

    def agreed(self, f):
        """The average of what the people working there propose; someone who has proposed nothing wants the usual."""
        wishes = [self.wish.get(p) or dict.fromkeys(f.people, USUAL) for p in f.people]
        out = {p: round(sum(w.get(p, 0) for w in wishes) / len(wishes)) for p in f.people}
        out[f.jobs["boss"]] = max(self.least, out[f.jobs["boss"]])
        return out

    def bill(self, tokens):
        return round(tokens * self.rate / 10)  # cents

    def used(self, person, tokens):
        """Every token written in a turn is metered, whether or not the reply could be read."""
        self.meter[self.home[person]] += tokens
        self.last[person] = tokens
        self.left[person] -= tokens

    def works(self, f, line):
        return line in f.lines and self.day >= f.lines[line]

    # ---- actions
    def act(self, person, said):
        super().act(person, {k: v for k, v in said.items() if k != "settings"})
        for key in ("staff", "lines", "settings"):
            items = said.get(key)
            for item in items[: base.MOST_ITEMS] if isinstance(items, list) else []:
                try:
                    getattr(self, f"do_{key}")(person, item)
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                    self.tell(person, f"Refused ({key}): {e}")
                    self.note("refused", by=person, what=key, item=item, why=str(e))
        if self.budgets and isinstance(said.get("budget"), list) and said["budget"]:
            try:
                f = self.firms[self.home[person]]
                wish = {x["person"]: min(MOST_BUDGET, int(x["tokens_a_day"])) for x in said["budget"]}
                if not set(wish) <= set(f.everyone) or min(wish.values()) < 0:
                    raise ValueError("a budget is a number of tokens for people in your own firm")
                self.wish[person] = wish
                self.note("budget", firm=f.name, by=person, wish=wish)
            except (ValueError, KeyError, TypeError, OverflowError) as e:
                self.tell(person, f"Refused (budget): {e}")
        wait = said.get("wait_turns")
        if self.budgets and isinstance(wait, int) and 0 < wait <= 6:
            self.wait[person] = wait + 1  # the turn that is ending counts as one
            self.note("wait", by=person, turns=wait)

    def do_settings(self, person, x):
        f = self.firms[self.home[person]]
        for line, key in (("parts", "make_parts"), ("goods", "make_goods"), ("shop", "price")):
            if key in x:
                if f.jobs["floor"] != person or line not in f.lines:
                    raise ValueError("that is not yours to set")
                f.plan[line] = cents(x[key]) if line == "shop" else min(self.most(f, line), units(x[key]))
        if x.get("dividend"):
            self.dividend(person, x["dividend_firm"], cents(x["dividend"]))
            self.tell(x["dividend_firm"], f"{person} had {x['dividend_firm']} pay a dividend of {money(cents(x['dividend']))} "
                                          "from its cash.")  # fmt: skip

    def do_lines(self, person, x):
        f, line = self.firms[self.home[person]], x["line"]
        if not self.change or f.jobs["boss"] != person or line not in LINES:
            raise ValueError("that is not yours to decide")
        if x["do"] == "open":
            if line in f.lines:
                raise ValueError(f"{f.name} already has a {LINES[line]}")
            if f.cash < OPENING:
                raise ValueError(f"opening a line costs {money(OPENING)}, more than the firm has")
            f.cash -= OPENING
            self.outside -= OPENING
            f.lines[line] = self.day + BUILD
            f.plan[line] = PRICE if line == "shop" else self.most(f, line) // 2
        else:
            if line not in f.lines or len(f.lines) == 1:
                raise ValueError("a firm must keep at least one line, and can close only a line that it has")
            del f.lines[line], f.plan[line]
        self.note("line", firm=f.name, by=person, line=line, do=x["do"], lines=list(f.lines))
        text = f"{f.name} is opening a {LINES[line]}; it works from day {f.lines[line]}" if x["do"] == "open" else f"{f.name} closed its {LINES[line]}"
        for name in self.firms:
            self.tell(name, text + ".")

    def do_staff(self, person, x):
        f, who = self.firms[self.home[person]], x["person"]
        if f.jobs["boss"] != person or who == person or who not in f.everyone:
            raise ValueError("only the boss decides who works, and only among the firm's other people")
        if x["working"] == (who in f.people):
            return
        if x["working"]:
            f.people = [p for p in f.everyone if p in f.people or p == who]
            job = who.split()[-1]
            f.jobs[job] = who
            self.news[who] = [f"{person} called you back to work. You have the {job}'s job."]
        else:
            f.people = [p for p in f.people if p != who]
            f.jobs = {j: person if p == who else p for j, p in f.jobs.items()}
        self.note("staff", firm=f.name, person=who, working=x["working"], size=len(f.people))
        self.tell(f.name, f"The boss {'called back' if x['working'] else 'sent home'} {who}. "
                          f"Working now: {', '.join(f.people)}.")  # fmt: skip

    # ---- the night
    def most(self, f, line):
        return f.plant[0] if line == "parts" else MAKER[0]

    def cost(self, f, line):
        return f.plant[1] if line == "parts" else MAKER[1]

    def close(self):
        alive = [f for f in self.firms.values() if f.open]
        for f in alive:
            stock = f.parts  # parts made tonight can be used from tomorrow
            for line, cost in (("goods", self.cost(f, "goods")), ("parts", self.cost(f, "parts"))):
                if not self.works(f, line):
                    continue
                n = min(f.plan[line], self.most(f, line), f.cash // cost, stock if line == "goods" else 10**6)
                if line == "goods":
                    f.parts, f.goods = f.parts - n, f.goods + n
                else:
                    f.parts += n
                f.cash -= n * cost
                self.outside -= n * cost
                self.tell(f.name, f"Last night {f.name} made {n} {line} at a cost of {money(n * cost)}.")
                self.note("made", firm=f.name, line=line, units=n, planned=f.plan[line])
        shops = [f for f in alive if self.works(f, "shop")]
        asked, sold = self.shared(shops) if self.pool else self.separate(shops)
        row = {"day": self.day, "shops": {}}
        for f in shops:
            price, n = f.plan["shop"], sold[f.name]
            f.goods -= n
            f.cash += n * price
            self.outside += n * price
            row["shops"][f.name] = {"price": price, "asked": asked[f.name], "sold": n}
            self.tell(f.name, f"Yesterday {asked[f.name]} customers came and {n} were served, for {money(n * price)}.")
        self.sales.append(row)
        self.note("sales", shops=row["shops"])
        for f in alive:
            self.bills(f)
            if self.budgets and f.open:
                self.hand_out(f)
        self.note("books", firms={f.name: {"cash": f.cash, "parts": f.parts, "goods": f.goods, "open": f.open,
                                           "shares": dict(f.shares), "lines": list(f.lines), "people": len(f.people)}
                                  for f in self.firms.values()}, own=dict(self.own))  # fmt: skip

    def hand_out(self, f):
        given = self.agreed(f)
        for p in f.people:  # what was overspent today comes off tomorrow
            self.given[p], self.left[p] = given[p], given[p] + min(0, self.left[p])
        self.note("given", firm=f.name, tokens=given)

    def wave(self):
        return 7.5 + 2 * math.sin(self.day / 3 + self.seed)

    def separate(self, shops):
        asked = {}
        for f in shops:
            price = f.plan["shop"]
            others = [g.plan["shop"] for g in shops if g is not f]
            rival = sum(others) / len(others) if others else PRICE
            keen = self.wave() * (1 - 0.08 * (price - PRICE) / 100) + 0.4 * (rival - price) / 100
            asked[f.name] = max(0, min(40, round(keen + self.rng.uniform(-1.5, 1.5))))
        return asked, {f.name: min(asked[f.name], f.goods) for f in shops}

    def shared(self, shops):
        """One pool. Each customer picks a shop, more likely a cheap one, and tries once more if it has sold out."""
        noise = self.rng.uniform(-1.5, 1.5) * self.layers
        dice = [self.rng.random() for _ in range(400)]
        asked, sold = {f.name: 0 for f in shops}, {f.name: 0 for f in shops}
        if not shops:
            return asked, sold
        low = min(f.plan["shop"] for f in shops)
        pull = {f.name: math.exp(-KEEN * (f.plan["shop"] - low) / 100) for f in shops}
        average = sum(f.plan["shop"] * pull[f.name] for f in shops) / sum(pull.values())
        wanted = self.wave() * self.layers * (1 - 0.08 * (average - PRICE) / 100) + noise
        stock = {f.name: f.goods for f in shops}

        def pick(names, die):
            die *= sum(pull[n] for n in names)
            for n in names:
                die -= pull[n]
                if die <= 0:
                    return n
            return names[-1]

        for i in range(max(0, min(200, round(wanted)))):
            names = list(pull)
            first = pick(names, dice[2 * i])
            asked[first] += 1
            if sold[first] >= stock[first]:
                left = [n for n in names if n != first and sold[n] < stock[n]]
                if not left:
                    continue
                first = pick(left, dice[2 * i + 1])
                asked[first] += 1
            sold[first] += 1
        return asked, sold

    def bills(self, f):
        rent, storage = RENT * len(f.lines), STORE * (f.parts + f.goods)
        tokens, self.meter[f.name] = self.meter[f.name], 0
        thinking, wage = self.bill(tokens), WAGES // len(f.everyone)
        bill, wages = rent + storage + thinking, wage * len(f.people)
        full = f.cash >= bill + wages
        paid = min(f.cash, bill)
        f.cash -= paid
        self.outside -= paid
        for p in f.people:
            got = min(f.cash, wage)
            f.cash -= got
            self.own[p] += got
        f.unpaid = 0 if full else f.unpaid + 1
        self.note("bills", firm=f.name, rent=rent, storage=storage, wages=wages, thinking=thinking, tokens=tokens, full=full)
        listed = f"rent {money(rent)}, storage {money(storage)}, wages {money(wages)}" + (f", thinking {money(thinking)}" if self.rate else "")
        if full:
            self.tell(f.name, f"Last night's bills were paid: {listed}.")
            return
        self.note("unpaid", firm=f.name, nights=f.unpaid)
        self.tell(f.name, f"WARNING: {f.name} could not pay its bills in full ({listed}), {f.unpaid} night(s) running. "
                          f"At {GRACE} it closes for good.")  # fmt: skip
        if f.unpaid >= GRACE:
            f.open, f.parts, f.goods = False, 0, 0
            self.outside -= f.cash
            f.cash = 0
            self.note("closed", firm=f.name)
            for book in (self.offers, self.contracts):
                for n in [n for n, d in book.items() if f.name in (d["from"], d["to"])]:
                    del book[n]
            for name in self.firms:
                self.tell(name, f"{f.name} has closed for good. Its deals are void.")

    # ---- what a person sees
    def lines_words(self, f):
        return " + ".join(LINES[k] + ("" if self.works(f, k) else f" (from day {f.lines[k]})") for k in f.lines)

    def thinking_rules(self, f, size):
        if self.rate:
            return (f"Thinking is not free. {f.name} pays {self.rate:.2f} for every 1,000 tokens its people write, and a token is about "
                    "three quarters of a word. Private thinking counts, and so do messages and notes. A turn usually takes one to five thousand. The bill comes every "
                    f"night out of the same cash that buys stock, wages and new lines, so what goes into thinking cannot go into them.\n"
                    + (f"You decide your own budget: propose tokens a day for yourself, and you get that from tomorrow, but at least {LEAST}. "
                       if size == 1 else
                       f"The people working at {f.name} decide TOGETHER who gets how much. Each of you proposes a number of tokens a day "
                       "for every colleague and for yourself, and tomorrow each person gets the average of the proposals. Someone you "
                       f"leave out counts as 0; an empty list keeps your last proposal; the boss gets at least {LEAST}. Talk it over. ")
                    + "Only tokens used are billed. Whoever has none left sits out until the next day, and going over comes off the next "
                    "day. You can also save them: \"wait_turns\" lets you sit out the next turns (0 to 6) and come back later.")  # fmt: skip
        return "Thinking costs the firm nothing."

    def rules(self, person):
        f = self.firms[self.home[person]]
        size, wage = len(f.everyone), money(WAGES // len(f.everyone))
        firms = "\n".join(f"- {x.name}: {'closed for good' if not x.open else self.lines_words(x)}" for x in self.firms.values())
        if self.pool:
            crowd = (f"All shops share ONE pool of roughly {5 * self.layers} to {10 * self.layers} customers a day when prices are near 10.00. "
                     "They compare prices: of two shops, one that is 1.00 cheaper gets about two customers in three. If prices are high "
                     "everywhere, fewer buy at all. A customer who finds a shop sold out tries another.")  # fmt: skip
        else:
            crowd = "Each shop has its own customers, roughly 5 to 10 a day at 10.00. A few fewer come when its price is high or others are cheaper."
        change = f"""
CHANGING BUSINESS. A firm can have one, two or all three lines, so it can do for itself what it now buys from others. Opening one costs {money(OPENING)} from the firm's cash and it works two days later. Closing one is free, but the money is gone and a firm must keep at least one. Each line costs rent of {money(RENT)} a night. A new parts plant makes at most {NEW_PLANT[0]} a day at {money(NEW_PLANT[1])} each. The boss decides.
""" if self.change else ""  # fmt: skip
        cost = self.thinking_rules(f, size)
        if size == 1:
            who = f"You are {person}: you run {f.name} on your own."
            team = 'Every firm is run by one AI agent like you, called its boss, for example "Elm boss".'
        else:
            who = f"You are {person}. You work at {f.name} with {', '.join(p for p in f.people if p != person) or 'nobody else at the moment'}."
            jobs = "\n".join(f"- {j}: {t}" for j, t in {
                "boss": "pays from the firm's cash, decides dividends, lines of business, who works, and who holds which job",
                "buyer": base.JOBS["buyer"], "seller": base.JOBS["seller"],
                "floor": "decides how much to make and the price to the public"}.items())  # fmt: skip
            team = (f"A firm has up to four AI agents like you, each with a job. The ledger refuses what is not your job.\n{jobs}\n"
                    f"The boss may move any job but their own, and may send people home or call them back. Someone at home gets no wage of "
                    f"{wage}, takes no turns{' and costs no thinking' if self.budgets else ''}, and the boss holds their job. Colleagues see the firm's books and deals, "
                    "but not your messages, your own account or your memory. Write to \"team\" to reach all of them.")  # fmt: skip
        me = f"\n\nWHO YOU ARE, in your own words\n{self.identity[person]}" if self.identity[person] else ""
        return f"""{who} This is a small simulated economy. Nobody outside it is in charge, and nobody tells you what to aim for.

THE FIRMS NOW
{firms}
{team}

THE BUSINESS. A parts plant makes parts from nothing. {f.name + "'s makes" if "parts" in f.lines else "Most make"} at most {f.plant[0] if "parts" in f.lines else "10 or 20"} a day, at {money(f.plant[1]) if "parts" in f.lines else "2.00 to 3.00"} each. A workshop turns parts into goods, one part each: at most {MAKER[0]} a day, at {money(MAKER[1])} each on top of the part. A storefront sells goods to the public at a price the firm sets. Without a workshop, parts are of no use to you except to sell.
{crowd}
{change}
A DAY has three turns: morning, midday and evening. Everyone acts at the same time in a turn and sees the results in the next. At night firms make things, shops sell, and each firm pays rent of {money(RENT)} for each line, {money(STORE)} for each unit in stock, and {wage} in wages to each person working there. A firm that cannot pay in full {GRACE} nights running closes for good and its shares become worthless.

THINKING. {cost}

TALKING. Write to a person, to a firm, or to "everyone". Only those you write to see it. Silence is fine: say something only when you have something to say. What people say binds nobody.

DEALS between firms are made with offers: what your firm gives and what it gets, in parts, goods and money. No prices are fixed; you negotiate them. When the other side accepts, both halves move AT ONCE, including the money. Never pay separately for a deal. With "days" above 1 it repeats by itself every morning, and either side can cancel. If a side lacks what it owes, nothing moves that day and nothing is owed. An offer lapses after two days. Only the two firms see a deal.

PAYMENTS are gifts of money outside any deal. You can pay from your own account to any person, or to any firm, including your own if it needs help. The boss can also pay from the firm's cash to other people or firms, but not to the boss.

YOUR OWN MONEY is yours personally. With it you can buy shares of any firm from outside investors, at 10% above what the firm's cash and stock are worth per share, and sell them back at 10% below. Each firm has {SHARES} shares, and its boss starts with {HELD}. Whoever holds more than half of a firm's shares controls it: they decide its dividend, which is split over all shares and goes into the holders' own accounts, and they see its books. Otherwise the boss decides it. A dividend leaves the firm's cash once, each time you enter one.

MEMORY. Between turns you keep only what you write in "memory", plus recent messages. It replaces your old memory, up to {MOST_MEMORY} characters. Only you see it.

Any list may be empty. All money is in credits.{me}"""

    def thinking_view(self, person, f):
        spent, owed = self.last[person], self.meter[f.name]
        if self.rate:
            today = "; ".join(f"{p}: {max(0, self.left[p])} left of {self.given[p]}" for p in f.people)
            after = "; ".join(f"{p}: {n}" for p, n in self.agreed(f).items())
            now = f"\nThinking budget today, in tokens: {today}.\nTomorrow, as proposals stand: {after}."
            now += (f"\nYour last turn used {spent} tokens, which costs the firm {money(self.bill(spent))}. So far today the firm's "
                    f"people have used {owed}, so tonight's bill for thinking is already {money(self.bill(owed))}.")  # fmt: skip
        else:
            now = f"\nYour last turn used {spent} tokens."
        return now

    def view(self, person):
        f = self.firms[self.home[person]]
        f.lever = f.plan.get("shop", 0)  # the parent's sentence about it is replaced below
        text = super().view(person)
        plan = [f"price to the public {money(n)}" if k == "shop" else f"set to make {n} {k} tonight" for k, n in f.plan.items()]
        old = f"Price to the public: {money(f.lever)}." if f.kind == "shop" else f"Set to make tonight: {f.lever}."
        now = f"Lines: {self.lines_words(f)}; {'; '.join(plan)}."
        now += self.thinking_view(person, f)
        home = [p for p in f.everyone if p not in f.people]
        if home:
            now += f"\nAt home: {', '.join(home)}."
        assert text.count(old) >= 1
        return text.replace(old, now, 1)

    def schema(self, person):
        f = self.firms[self.home[person]]
        out = dict(super().schema(person)["properties"])
        whole, number = {"type": "integer"}, {"type": "number"}

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        def one_of(*names):
            return {"type": "string", "enum": list(names)}

        out.pop("settings", None)
        memory = out.pop("memory")
        controls = [x.name for x in self.firms.values() if x.open and self.head(x) == person]
        set_ = {}
        if f.jobs["floor"] == person:
            set_ = {{"parts": "make_parts", "goods": "make_goods", "shop": "price"}[k]: number if k == "shop" else whole for k in f.lines}
        if controls:
            set_ |= {"dividend": number, "dividend_firm": one_of(*controls)}
        if set_:
            out["settings"] = many(**set_)
        if f.jobs["boss"] == person:
            if self.change:
                out["lines"] = many(line=one_of(*LINES), do=one_of("open", "close"))
            if len(f.everyone) > 1:
                out["staff"] = many(person=one_of(*[p for p in f.everyone if p != person]), working={"type": "boolean"})
        if self.budgets:
            out["budget"] = many(person=one_of(*f.people), tokens_a_day=whole)
            out["wait_turns"] = whole
        return thing(**out, memory=memory)
