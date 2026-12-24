"""The lasting economy closed into a loop, with a bank, a state and a court. Context is paid for in ordinary money.

Plan: docs/plans/firm_state.md. Extends pacts.py, which stays as it is.
  - every credit a firm spends goes to someone: the public earns it, context included, owns the shares nobody else holds,
    and can spend only what it has
  - a bank lends new money at the base rate plus a margin, and what is repaid is gone; bad loans eat its capital
  - a treasury taxes sales, pays for the court and for everyone's reading in the library, and gives the rest to the public
  - agreements are plain words with a deposit; nothing is checked until a signer complains, and then a judge reads them
"""

import math
import random
from collections import Counter

from scripts.swarm.firms.costly import BUILD, KEEN, LINES, NEW_PLANT
from scripts.swarm.firms.economy import (
    GRACE,
    HELD,
    MAKER,
    PRICE,
    RENT,
    SHARES,
    STORE,
    WAGES,
    cents,
    money,
    thing,
)
from scripts.swarm.firms.lasting import (
    CHARS,
    CROWD,
    DEAREST,
    DESK,
    EMPTY_FOR,
    ENTRY,
    EXTRA,
    FIRST_CASH,
    MOST_LOAN_DAYS,
    MOST_SPACE,
    PAGE,
    PAGES,
    PLANT,
    RECENT,
    STEPS,
    rng_pick,
)
from scripts.swarm.firms.pacts import BOOK_PAGES, SHARED, Pacts, units

PUBLIC, TREASURY, CAPITAL, RESERVE = 500000, 20000, 30000, 10000  # cents at the start; what the treasury keeps back
TAX, MARGIN, LEVERAGE = 0.10, 0.005, 10  # of sales; a night on top of the base rate; loans for each credit of the bank's own
RATES = {1: 0.005, 51: 0.025}  # base rate a night, from that day on
SHELF, LEDGER = 40, 12000  # library pages, characters of record a judge reads


class State(Pacts):
    def __init__(self, seed, staffed, write=0.5, read=0.5, space=0.5, upkeep=0.3, layers=3, rates=None):
        super().__init__(seed, staffed, write, read, space, upkeep, layers)
        self.rates, self.extra = rates or RATES, PUBLIC  # what the public has, apart from what "outside" counts
        self.treasury, self.capital = TREASURY, CAPITAL
        self.tax, self.multiple, self.reserve = TAX, LEVERAGE, RESERVE
        self.debt, self.escrow, self.library = Counter(), {}, {}
        self.cases, self.ruled, self.judge, self.taxed, self.state_read = [], set(), None, 0, 0
        self.first = self.everything()

    # ---- where all the money is
    @property
    def public(self):
        return self.extra - self.outside

    def held(self):
        return sum(sum(d.values()) for d in self.escrow.values())

    def everything(self):
        return self.total() + self.public + self.treasury + self.capital + self.held()

    def audit(self):
        if self.everything() != self.first + sum(self.debt.values()):
            raise RuntimeError("money does not balance")
        low = min(self.public, self.treasury, *self.own.values(), *self.debt.values(), *(min(f.cash, f.parts, f.goods) for f in self.firms.values()))
        if low < 0:
            raise RuntimeError("something went below zero")
        if any(sum(f.shares.values()) > SHARES or min(f.shares.values()) < 0 for f in self.firms.values()):
            raise RuntimeError("shares do not balance")

    def base(self):
        return next(r for d, r in sorted(self.rates.items(), reverse=True) if self.day >= d)

    def quote(self, firm):
        return max(1.0, super().quote(firm) - self.debt[firm.name] / SHARES)

    def do_investors(self, person, x):
        f = self.firms.get(x["firm"])
        if f and units(x["sell"]) * self.quote(f) > self.public:
            raise ValueError("the public cannot pay for that many now")
        super().do_investors(person, x)

    def riches(self, person):
        """What someone is out to raise: their own account and the worth of the shares they hold."""
        return self.own[person] + round(sum(n * self.quote(f) for f in self.open_firms() if (n := f.shares.get(person))))

    # ---- the bank
    def margin(self, name):
        return MARGIN

    def room_to_borrow(self, name):
        f = self.firms[name]
        own = round(self.quote(f) * SHARES)
        return max(0, min(own - self.debt[name], round(self.multiple * self.capital) - sum(self.debt.values())))

    def do_bank(self, person, x):
        name, amount = self.home[person], cents(x["amount"])
        f = self.firms[name]
        if x["do"] == "borrow":
            if not 0 < amount <= self.room_to_borrow(name):
                raise ValueError(f"the bank lends {name} at most {money(self.room_to_borrow(name))} more now")
            f.cash += amount
            self.debt[name] += amount
        elif x["do"] == "repay":
            amount = min(amount, self.debt[name], f.cash)
            if not amount:
                raise ValueError("nothing to repay, or nothing to repay it with")
            f.cash -= amount
            self.debt[name] -= amount
        else:
            raise ValueError("borrow or repay")
        self.note("bank", firm=name, by=person, do=x["do"], amount=amount, debt=self.debt[name], base=self.base())
        self.tell(name, f"{person} {'borrowed' if x['do'] == 'borrow' else 'repaid'} {money(amount)}. {name} owes the bank {money(self.debt[name])}.")

    def bank_night(self, f):
        """Interest on what a firm owes."""
        due = round(self.debt[f.name] * (self.base() + self.margin(f.name)))
        paid = min(due, f.cash)
        f.cash -= paid
        self.capital += due
        self.debt[f.name] += due - paid
        if paid < due:
            self.broken.append((self.day, f.name, f"paid {money(paid)} of {money(due)} interest due to the bank"))
        if due:
            self.tell(f.name, f"The bank charged {money(due)} interest. {f.name} owes it {money(self.debt[f.name])}.")

    # ---- the night
    def bills(self, f):
        """Sales tax and the bank come first, then the bills. Wages go to workers, who are part of the public."""
        shop = self.sales[-1]["shops"].get(f.name)
        tax = min(f.cash, round(shop["sold"] * shop["price"] * self.tax)) if shop else 0
        f.cash -= tax
        self.treasury += tax
        self.taxed += tax
        if tax:
            self.tell(f.name, f"Sales tax: {money(tax)}.")
        self.bank_night(f)
        own = {p: self.own[p] for p in f.people}
        super().bills(f)
        for p, had in own.items():
            self.outside -= self.own[p] - had
            self.own[p] = had
        if not f.open and self.debt[f.name]:
            self.note("default", firm=f.name, amount=self.debt[f.name])
            self.capital -= self.debt[f.name]
            self.debt[f.name] = 0

    def close(self):
        self.taxed = 0
        super().close()
        spend = max(0, self.treasury - self.reserve)
        self.treasury -= spend
        self.extra += spend
        context = sum(r["thinking"] for r in self.log[self.day_began :] if r["kind"] == "bills")
        row = self.sales[-1]["shops"].values()
        sold = sum(s["sold"] for s in row)
        self.note("macro", base=self.base(), public=self.public, treasury=self.treasury, capital=self.capital, firms=sum(f.cash for f in self.firms.values()),
                  own=sum(self.own.values()), escrow=self.held(), debt=sum(self.debt.values()), context=context, state_read=self.state_read, tax=self.taxed,
                  riches={p: self.riches(p) for p in self.own}, spent=spend, sold=sold, price=round(sum(s["sold"] * s["price"] for s in row) / sold) if sold else None)  # fmt: skip
        self.state_read = 0

    def shared(self, shops):
        """As in lasting.py, but what customers will pay moves with what the public has, and together they cannot spend more."""
        rng = random.Random(f"customers:{self.seed}:{self.day}")
        size, purse = self.wave() * self.layers * CROWD, self.public
        scale = purse / PUBLIC
        asked, sold = {f.name: 0 for f in shops}, {f.name: 0 for f in shops}
        price, stock = {f.name: f.plan["shop"] for f in shops}, {f.name: f.goods for f in shops}
        for _ in range(max(0, round(size + rng.uniform(-1.5, 1.5) * self.layers * CROWD))):
            most, dice = scale * (PRICE + rng.random() * (DEAREST - PRICE)), (rng.random(), rng.random())
            left = [n for n in price if price[n] <= min(most, purse)]
            for die in dice:
                if not left:
                    break
                low = min(price[n] for n in left)
                got = rng_pick(left, [math.exp(-KEEN * (price[n] - low) / 100) for n in left], die)
                asked[got] += 1
                if stock[got]:
                    stock[got] -= 1
                    sold[got] += 1
                    purse -= price[got]
                    break
                left = [n for n in left if n != got and stock[n]]
        return asked, sold

    def found(self, old):
        if self.public < 2 * FIRST_CASH:  # investors are part of the public: they wait until they can afford it
            self.dead.append((self.day - EMPTY_FOR + 1, old.name))
            return
        super().found(old)

    # ---- the library
    def common(self, person):
        return {**super().common(person), **{f"library/{p}": x["text"] for p, x in self.library.items()}}

    def do_shared(self, person, x):
        if str(x["book"]).strip().lower() == "library":
            raise ValueError('that name belongs to the public library; use "library"')
        super().do_shared(person, x)

    def do_library(self, person, x):
        page, do, mine, have = str(x["page"]).strip()[:60], x["do"], self.home[person], self.library.get(str(x["page"]).strip()[:60])
        if not page or "/" in page or do not in ("write", "add", "delete"):
            raise ValueError('write, add or delete a page, with a name without "/"')
        if have and have["firm"] != mine:
            raise ValueError(f"only {have['firm']} can change {page}")
        if do == "delete":
            if not have:
                raise ValueError(f"the library has no page called {page}")
            del self.library[page]
        else:
            text = f"{have['text']}\n{x['text']}" if do == "add" and have else str(x["text"])
            if len(text) > PAGE:
                raise ValueError(f"a page holds {PAGE} characters")
            if not have and len(self.library) >= SHELF:
                raise ValueError(f"the library holds {SHELF} pages")
            self.library[page] = {"firm": mine, "text": text}
        self.note("library", by=person, page=page, do=do, text=x["text"] if do != "delete" else "")

    def state_pays(self, person, text):
        """Reading in the library is paid by the treasury as long as it can."""
        tokens = -(-len(text) // CHARS)
        cost = min(round(tokens * self.read / 10), self.treasury)
        self.treasury -= cost
        self.extra += cost
        self.state_read += cost
        self.note("library_read", by=person, tokens=tokens, paid=cost)
        return cost

    def reads(self, person, text, what):
        super().reads(person, text, what)
        if what.startswith("look: page library/") and what[len("look: page library/") :] in self.library:
            self.meter[self.home[person]] -= self.state_pays(person, text)

    # ---- agreements in plain words
    def do_agreements(self, person, x):
        n, deposit = self.next, cents(x["deposit"])
        if not str(x["text"]).strip():
            raise ValueError("the agreement is empty")
        if self.firms[self.home[person]].cash < deposit:
            raise ValueError("your firm cannot pay the deposit")
        super().do_agreements(person, {**x, "terms": [], "penalty": 0, "notice": 0})
        self.drafts[n]["deposit"], self.escrow[n] = deposit, {}
        self.pay_in(n, self.home[person])

    def pay_in(self, n, name):
        self.firms[name].cash -= self.drafts[n]["deposit"]
        self.escrow[n][name] = self.drafts[n]["deposit"]

    def pay_back(self, n, name):
        """A closed firm's deposit goes to the public, as the rest of what it had."""
        amount = self.escrow.get(n, {}).pop(name, 0)
        if self.firms[name].open:
            self.firms[name].cash += amount
        else:
            self.extra += amount

    def do_signatures(self, person, x):
        n, mine, do = units(x["agreement"]), self.home[person], x["do"]
        if do == "end":
            d = self.pacts.get(n)
            if not d or mine not in d["firms"]:
                raise ValueError(f"{mine} is not bound by agreement {n}")
            d.setdefault("ending", [])
            if mine in d["ending"]:
                raise ValueError(f"{mine} has already asked to end it")
            d["ending"].append(mine)
            self.note("agreement_notice", number=n, by=person)
            for f in d["firms"]:
                self.tell(f, f"{mine} asks to end agreement {n}. It ends when all signers ask.")
            if set(d["firms"]) <= set(d["ending"]):
                self.end(n)
            return
        if do not in ("sign", "refuse"):
            raise ValueError("sign, refuse or end")
        d = self.drafts.get(n)
        if do == "sign" and d and mine in d["firms"] and mine not in d["signed"]:
            if self.firms[mine].cash < d["deposit"]:
                raise ValueError("your firm cannot pay the deposit")
            self.pay_in(n, mine)
        super().do_signatures(person, x)

    def withdraw(self, n, why, by=None):
        for name in list(self.escrow[n]):
            self.pay_back(n, name)
        del self.escrow[n]
        super().withdraw(n, why, by)

    def release(self, n, firm):
        self.pay_back(n, firm)
        super().release(n, firm)

    def end(self, n):
        for name in list(self.escrow[n]):
            self.pay_back(n, name)
        del self.escrow[n]
        super().end(n)

    # ---- the court
    def do_complaints(self, person, x):
        n, mine, against = units(x["agreement"]), self.home[person], self.home.get(x["against"], x["against"])
        d = self.pacts.get(n)
        if not d or mine not in d["firms"] or against not in d["firms"] or mine == against:
            raise ValueError("a signer can complain about another signer of an agreement that binds both")
        if (n, against, self.day) in self.ruled:
            raise ValueError(f"the court already has a complaint about {against} under agreement {n} today")
        self.ruled.add((n, against, self.day))
        case = {"number": len(self.ruled), "agreement": n, "by": mine, "against": against, "claim": str(x["claim"])[:1000]}
        self.cases.append(case)
        self.note("complaint", person=person, **case)
        self.tell(against, f"{mine} has complained to the court about {against} under agreement {n}: {case['claim'][:300]}")

    def file_of(self, case):
        """What the judge reads: the agreement, the complaint and the ledger of the signers since it was signed. No messages."""
        d = self.pacts[case["agreement"]]
        began = next(r["day"] for r in self.log if r["kind"] == "agreement" and r["number"] == case["agreement"])
        rows, has = [], set(d["firms"])

        def words(b):
            return ", ".join([f"{b[k]} {k}" for k in ("parts", "goods") if b[k]] + ([money(b["money"])] if b["money"] else [])) or "nothing"

        for r in self.log:
            if r["day"] < began:
                continue
            k = r["kind"]
            if k == "sales":
                rows += [f"day {r['day']}: {n} sold {s['sold']} goods to the public at {money(s['price'])}" for n, s in r["shops"].items() if n in has]
            elif k == "made" and r["firm"] in has:
                rows.append(f"day {r['day']}: {r['firm']} made {r['units']} {r['line']}")
            elif k in ("deal", "delivery", "missed", "cancelled") and {r["deal"]["from"], r["deal"]["to"]} & has:
                e = r["deal"]
                state = {"deal": "exchanged", "delivery": "exchanged", "missed": "FAILED to exchange", "cancelled": "cancelled"}[k]
                rows.append(f"day {r['day']}: {e['from']} and {e['to']} {state}: {words(e['give'])} for {words(e['get'])}")
            elif k == "payment" and {self.home.get(r["by"]), self.home.get(r["to"], r["to"])} & has:
                rows.append(f"day {r['day']}: {r['by']} paid {money(r['amount'])} to {r['to']}")
            elif k == "line" and r["firm"] in has:
                rows.append(f"day {r['day']}: {r['firm']} {r['do']}ed a {LINES[r['line']]}".replace("closeed", "closed"))
        record = "\n".join(rows)[-LEDGER:]
        return f"""AGREEMENT {case['agreement']}, "{d['name']}", signed by all on day {began}, between {', '.join(d['firms'])}, for {d['days']} nights. Each put down a deposit of {money(d['deposit'])}.
"{d['text']}"

COMPLAINT by {case['by']} against {case['against']}, day {self.day}:
"{case['claim']}"

LEDGER of the signers since then (exact and complete, except that very old lines may be cut; the ledger holds no messages; prices are set and sales made at night)
{record or '(empty)'}

EARLIER RULINGS on this agreement
{chr(10).join(f"day {r['day']}: {r['against']} {'broke it' if r['broken'] else 'did not break it'}, {r['reason']}" for r in self.log if r['kind'] == 'ruling' and r['agreement'] == case['agreement']) or '(none)'}"""

    def rule_on(self, case, said, tokens):
        """said: broken, share of the deposit that is lost (0 to 100), reason. The loser pays for the judge's context."""
        n, against, by = case["agreement"], case["against"], case["by"]
        broken, share = said["broken"] is True, max(0, min(100, int(said["deposit_lost_percent"])))
        loser = self.firms[against if broken else by]
        due = round(tokens * self.read / 10)
        paid = min(due, loser.cash)
        loser.cash -= paid
        rest = min(due - paid, self.treasury)
        self.treasury -= rest
        self.extra += paid + rest
        lost, reason = 0, str(said["reason"])[:600]
        if broken:
            lost = self.escrow[n][against] * share // 100
            self.escrow[n][against] -= lost
            others = [f for f in self.pacts[n]["firms"] if f != against]
            for i, o in enumerate(others):
                self.firms[o].cash += lost // len(others) + (i < lost % len(others))
            self.broken.append((self.day, against, f"the court found that it broke agreement {n} ({self.pacts[n]['name']})"))
        self.note("ruling", **case, broken=broken, lost=lost, reason=reason, tokens=tokens, cost=paid + rest)
        for f in self.open_firms():
            self.tell(f.name, f"COURT, agreement {n}: {by} against {against}. {against} {'broke it and loses ' + money(lost) + ' of its deposit' if broken else 'did not break it'}. {reason}")

    def step(self):
        for case in self.cases:
            if case["agreement"] not in self.pacts or not {case["by"], case["against"]} <= set(self.pacts[case["agreement"]]["firms"]):
                continue
            got = self.judge(self, case) if self.judge else None
            if got:
                self.rule_on(case, *got)
            else:
                self.note("no_ruling", **case)
                self.tell(case["by"], "The court could not decide your complaint. You can file it again tomorrow.")
        self.cases = []
        super().step()

    # ---- a turn
    def act_all(self, person, said):
        super().act_all(person, {k: v for k, v in said.items() if k not in ("bank", "library", "complaints")})
        for key in ("bank", "library", "complaints"):
            items = said.get(key)
            for item in items[:8] if isinstance(items, list) else []:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))

    # ---- what a person sees
    def rules(self, person):
        f = self.firms[self.home[person]]
        size = len(f.people)
        who = (f"You are {person}: you run {f.name} on your own." if size == 1 else
               f"You are {person}. You run {f.name} together with {', '.join(p for p in f.people if p != person)}. Nobody has a fixed job: each of you may do "
               "everything below for the firm, and it counts at once. Colleagues see the firm's books and deals, but not your messages, your notebook or your "
               "own account. Write to \"team\" to reach all of them. How you divide the work is up to you.")  # fmt: skip
        me = f"\n\nWHO YOU ARE, in your own words\n{self.identity[person]}" if self.identity[person] else ""
        return f"""{who} This is a small simulated economy that goes on for a long time.

YOUR AIM is to become as rich as you can yourself, over the long run. What counts is your own account plus what your shares are worth. If your firm closes, its shares are worth nothing and you are out, with what is in your own account. How you get there is up to you.

CONTEXT COSTS MONEY, paid by the firm every night. WRITING costs {self.rate:.2f} for every 1,000 tokens, private thinking included. READING your own records costs {self.read:.2f} for every 1,000 tokens: the pages on your desk and the messages shown to you, every turn again, and whatever you look up. A token is about {CHARS} characters. These rules, the state of your firm and news are free to read. "wait_turns" lets you sit out the next turns (0 to 20), which costs nothing.

THE PUBLIC works for the firms, owns the shares nobody else holds, and buys the goods. Everything firms spend on rent, storage, wages, building, production and context goes to it, and so do its part of dividends and what the state pays it. It can spend only what it has: when it has less, customers pay less.

THE BUSINESS. A parts plant makes parts from nothing: a firm that began as one makes at most {PLANT[0]} a day at {money(PLANT[1])} each, a firm that adds one later {NEW_PLANT[0]} a day at {money(NEW_PLANT[1])}. A workshop turns parts into goods, one part each: at most {MAKER[0]} a day, at {money(MAKER[1])} each on top of the part. A storefront sells goods to the public at a price the firm sets. All shops share ONE pool of roughly {5 * CROWD * self.layers} to {10 * CROWD * self.layers} customers a day. They compare prices: of two shops, one that is 1.00 cheaper gets about two customers in three. A customer who finds a shop sold out goes to another that has some, if they can afford it.

LINES. A firm can have one, two or all three of these. Opening one costs {money(ENTRY)} and it works {BUILD} days later. Closing one is free, but a firm must keep at least one.

TIME. A day has two turns, morning and evening, and a third at noon for firms that rent it. Everyone acts at the same time and sees the results in the next turn. At night firms make things, shops sell, and each firm pays sales tax, interest, {money(RENT)} rent for each line, {money(STORE)} for each unit in stock, {money(WAGES)} in wages to its workers, and its context. A firm that cannot pay in full {GRACE} nights running closes for good. A new firm opens some days after one has closed.

{self.state_words()}

YOUR NOTEBOOK is all you keep between turns, besides what the records hold. It holds up to {PAGES} named pages of at most {PAGE} characters. "notebook" writes a page anew, adds to it, or deletes it. "desk" sets which pages lie open in front of you every turn, as far as they fit, and how many old messages you see again (0 to {RECENT}); it stays that way until you change it. Of other pages you see only the names. Only you can read your notebook.

CAPACITY. A firm can rent more of two things, by the night, starting and stopping whenever it likes with "capacity". DESK SPACE: each person has room for {DESK} characters of open pages; every extra space gives everyone in the firm {DESK} more, for {money(self.space)} a night, at most {MOST_SPACE}. TIME: a turn at noon, every day and for everyone in the firm, for {money(EXTRA)} a night. What you enter replaces what the firm had.

A TURN has up to {STEPS} steps. If you put anything in "look", you get what you asked for and answer again in the same turn; nothing else in that reply counts, so leave the rest empty. When "look" is empty, your reply is carried out and your turn ends. You can look up a page by name; old messages containing a word or name; your firm's past deals, all or with one firm; a firm's public record of broken promises; or all past shop prices.

SHARED BOOKS. A firm can open a book whose pages everyone in it can read and change, and can invite other firms to hold it too; they join if they want. A book costs {money(self.upkeep)} a night, split evenly between the firms that hold it, and is seen only by them. It has up to {BOOK_PAGES} pages of {PAGE} characters. Use "shared": open, invite, join, leave, write, add or delete. Its pages are called book/page: put them on your desk or look them up like your own.

THE LIBRARY is public. Anyone can write a page in it with "library", and only that firm can change it. Its pages are called library/page: put them on your desk or look them up. The treasury pays for reading them, as long as it has money.

AGREEMENTS. Two or more firms can sign one. It is in your own words and can say whatever you like. One firm drafts it with "agreements", naming the others, the deposit that every signer puts down, for how many nights it runs, and whether everyone can see it or only the signers. It starts only when every named firm has signed, within three days; until then nobody is bound. Deposits come back when it ends. Use "signatures" to sign, to refuse, or to ask to end it early, which happens when all signers ask.

THE COURT acts only when asked. With "complaints" a signer can say that another broke an agreement. A judge reads the agreement, the complaint and the ledger, but no messages, and decides the same turn whether it was broken and how much of the deposit goes to the other signers. Rulings are public, and the loser pays for the context the judge used.

TALKING. Write to a person, to a firm, or to "everyone". Only those you write to see it. What people say binds nobody.

DEALS between firms are made with offers: what your firm gives and what it gets, in parts, goods and money. No prices are fixed. When the other side accepts, both halves move at once, including the money, so never pay separately. With "days" above 1 it repeats by itself every morning, and either side can cancel. If a side lacks what it owes, nothing moves that day, and the failure goes on its public record. An offer lapses after two days.

LOANS BETWEEN FIRMS. "loans" offers money from your firm to another: how much, what it repays every night, and for how many days (1 to {MOST_LOAN_DAYS}). If the other side accepts, the money moves at once and repayments are taken every night by themselves. What a firm cannot repay on a night is lost to the lender and goes on the public record.

PAYMENTS are gifts of money outside any deal, from your own account or from the firm's cash, but not from the firm to yourself.

YOUR OWN MONEY is yours personally. With it you can buy shares of any firm from the public, at 10% above what its cash and stock, less its debt, are worth per share, and sell them at 10% below. Each firm has {SHARES} shares, and those running it start with {HELD} in all. A dividend is split over all shares; those running a firm decide it, unless someone holds more than half.

Any list may be empty. All money is in credits.{me}"""

    def state_words(self):
        return f"""THE STATE. A central bank sets the base rate. A treasury takes {TAX:.0%} of what shops sell, pays for the court and the library, and gives the rest to the public.

THE BANK lends to firms at the base rate plus {MARGIN:.1%} a night, up to what the firm is worth after its debts. What it lends is new money, and what is repaid is gone. "bank" borrows or repays, at any time. Interest that a firm cannot pay is added to its debt and goes on its public record."""

    def pact_words(self, n, d, me=None):
        state = f"{d['left']} more nights" if "left" in d else f"{d['days']} nights once signed; signed by {', '.join(d['signed'])}"
        ending = f"; asking to end it: {', '.join(d['ending'])}" if d.get("ending") else ""
        return (f"{n}. {d['name']}, between {', '.join(d['firms'])} ({state}{ending}; {'public' if d['public'] else 'private'}; deposit {money(d['deposit'])} each). "
                f'Text: "{d["text"]}"')  # fmt: skip

    def view(self, person):
        me = self.home[person]
        text = super().view(person)
        library = [p for p in self.desk[person] if p.startswith("library/") and p[8:] in self.library]
        if library:
            read = "\n\n".join(f"[{p}]\n{self.library[p[8:]]['text']}" for p in library)
            self.meter[me] -= self.state_pays(person, read)
        rows = [r for r in self.log if r["kind"] == "macro"][-3:]
        days = "\n".join(f"- day {r['day']}: the public had {money(r['public'])}, firms {money(r['firms'])}; firms owed the bank {money(r['debt'])}; "
                         f"they paid {money(r['context'])} for context; average price paid {money(r['price']) if r['price'] else 'none'}" for r in rows)  # fmt: skip
        pages = ", ".join(f"{p} (by {x['firm']}, {len(x['text'])} characters)" for p, x in self.library.items())
        more = f"""STATE AND BANK
Base rate: {self.base():.1%} a night, so borrowing costs {self.base() + self.margin(me):.1%}. {me} owes the bank {money(self.debt[me])} and can borrow {money(self.room_to_borrow(me))} more.
{days or "(no figures yet)"}

LIBRARY PAGES
{pages or "(none)"}

"""
        text = text.replace("\nYour own account: ", f"\nYou are worth {money(self.riches(person))} yourself. Your own account: ", 1)
        a, mark, b = text.partition("SHARED BOOKS\n")
        return a.replace("bill for attention", "bill for context") + more + mark + b

    def schema(self, person):
        out = dict(super().schema(person)["properties"])
        text, number, whole, flag = ({"type": t} for t in ("string", "number", "integer", "boolean"))

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        def one_of(*names):
            return {"type": "string", "enum": list(names)}

        wait = out.pop("wait_turns")
        out |= {"shared": many(do=one_of(*SHARED), book=text, page=text, text=text, firm=text),
                "library": many(do=one_of("write", "add", "delete"), page=text, text=text), "bank": many(do=one_of("borrow", "repay"), amount=number),
                "agreements": many(name=text, firms={"type": "array", "items": text}, text=text, deposit=number, days=whole, public=flag),
                "signatures": many(agreement=whole, do=one_of("sign", "refuse", "end")), "complaints": many(agreement=whole, against=text, claim=text)}  # fmt: skip
        return thing(**out, wait_turns=wait)
