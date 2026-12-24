"""The closed economy whose state belongs to the people in it: they propose laws in plain words, vote, and a clerk carries them out.

Plan: docs/plans/firm_commons.md. Extends state.py.
  - anyone can propose a law or a repeal; votes are counted at the end of the next day
  - every night a clerk, a model that runs no firm, reads the laws, the books and what people wrote to it, and answers with acts
  - acts are few and general: move money between any accounts, make or destroy money, set a number of the state or the bank, keep a record
  - the engine carries out an act only if it names a law in force, and keeps the books balanced
  - what a law asks for and the clerk cannot do is announced, and kept for us as a list of what the game lacks
"""

from collections import Counter

from scripts.swarm.firms.costly import LINES, OPENING
from scripts.swarm.firms.economy import GRACE, RENT, STORE, WAGES, cents, money, thing
from scripts.swarm.firms.lasting import ENTRY
from scripts.swarm.firms.state import MARGIN, State, units

LAW, LAWS, OPEN, RECORDS, RECORD, ACTS, PETITION = 3000, 40, 40, 12, 3000, 40, 500  # characters, laws, open proposals, records, characters, acts a night, characters
SETS = {  # what the clerk can set: lowest, highest, meaning
    "base_rate": (0, 0.2, "the base rate a night, 0.005 is 0.5%"),
    "bank_margin": (0, 0.5, "what the bank adds to the base rate a night, for all firms or one"),
    "bank_multiple": (0, 100, "how many credits the bank may lend for each credit of its own"),
    "bank_lends": (0, 1, "0 stops new lending to one firm or all, 1 allows it"),
    "sales_tax": (0, 0.9, "the share of sales that goes to the treasury"),
    "treasury_keeps": (0, 100000, "credits the treasury keeps back at night; what it has above that goes to the public"),
    "rent": (0, 1000, "credits a night for each line of business, for all firms or one"),
    "rent_from_third": (0, 1000, "credits a night for each line of business after a firm's second; the same as rent unless a law says otherwise, for all firms or one"),
    "most_lines": (1, 3, "how many lines of business a firm may have when it opens a new one; it keeps what it has, for all firms or one"),
    "shop_price_min": (0, 1000, "no shop sells below this, for all firms or one"),
    "shop_price_max": (0, 1000, "no shop sells above this, for all firms or one"),
    "storage": (0, 100, "credits a night for each unit in stock, for all firms or one"),
    "wages": (0, 1000, "credits a night from each firm to its workers, who are part of the public, for all firms or one"),
    "opening_fee": (0, 10000, "credits to open a line of business, for all firms or one"),
    "context_cap": (0, 100000, "the most credits a firm pays for context in a night, for all firms or one"),
    "write_price": (0, 100, "credits for 1,000 tokens written"),
    "read_price": (0, 100, "credits for 1,000 tokens of own records read"),
    "grace_nights": (1, 100, "a firm closes when it cannot pay its bills this many nights running, for all firms or one"),
    "majority": (0.5, 0.95, "a proposal passes with more than this share of the votes cast"),
    "turnout": (0, 0.9, "the share of all votes that must be cast for a vote to count"),
    "votes_by_firm": (0, 1, "0: every person has one vote, 1: every firm has one vote, split between its people"),
}


NUMBERS = ("And it can set these numbers, those marked * also for one firm: base_rate, bank_margin*, bank_multiple, bank_lends*, sales_tax, treasury_keeps, rent*, rent_from_third*, most_lines*, shop_price_min*, shop_price_max*, storage*, "
           "wages*, opening_fee*, context_cap*, write_price, read_price, grace_nights*, majority, turnout, votes_by_firm.")  # fmt: skip
ASSEMBLY = (" THE ASSEMBLY is where everyone in business speaks to everyone about how this economy should work, before and while they vote. "
            "Speak there with \"speeches\". What was said last is shown to all, and reading it is free.")  # fmt: skip
CHARGES = {"rent": RENT, "storage": STORE, "wages": WAGES, "opening_fee": ENTRY, "context_cap": 10_000_000, "grace_nights": GRACE,
           "rent_from_third": -1, "most_lines": 3, "shop_price_min": 0, "shop_price_max": 10_000_000}  # -1: as rent
COUNTS = ("grace_nights", "most_lines")


class Commons(State):
    listed, assembly = True, False  # what quick tests vary: whether people see the list of numbers, and whether they have a floor to speak on
    convene = ()  # days on which trade rests and people only talk about how the economy should work

    def __init__(self, seed, staffed, **more):
        self.funds = {}
        super().__init__(seed, staffed, **more)
        self.set_to = {"base_rate": 0.005, "majority": 0.5, "turnout": 0.3, "votes_by_firm": 0}
        self.margins, self.barred = {}, set()
        self.charges, self.billed = {k: {"all": v} for k, v in CHARGES.items()}, {}
        self.laws, self.proposals, self.petitions, self.records = {}, {}, [], {}
        self.speeches = []
        self.acts, self.clerk, self.number = [], None, 1  # acts: what everybody sees of last night

    # ---- where the money is
    def held(self):
        return super().held() + sum(self.funds.values())

    def base(self):
        return self.set_to["base_rate"]

    def margin(self, name):
        return self.margins.get(name, self.margins.get("all", MARGIN))

    def room_to_borrow(self, name):
        return 0 if name in self.barred or "all" in self.barred else super().room_to_borrow(name)

    # ---- what the night costs, which laws can change
    def charge(self, what, name):
        at = self.charges.setdefault(what, {"all": CHARGES[what]})  # worlds saved before a number existed do not have it
        value = at.get(name, at["all"])
        return self.charge("rent", name) if what == "rent_from_third" and value < 0 else value

    def do_lines(self, person, x):
        f = self.firms[self.home[person]]
        if x["do"] != "open" or x["line"] in f.lines or x["line"] not in LINES:
            return super().do_lines(person, x)
        if len(f.lines) >= self.charge("most_lines", f.name):
            raise ValueError(f"by law a firm may have {self.charge('most_lines', f.name)} lines of business")
        fee = self.charge("opening_fee", f.name)
        if f.cash < fee:
            raise ValueError(f"opening a line costs {money(fee)}, more than the firm has")
        f.cash += ENTRY - fee  # the step below takes the usual price
        self.outside += ENTRY - fee
        assert ENTRY >= OPENING
        super().do_lines(person, x)

    def bills(self, f):
        """As in state.py and costly.py, with charges that laws can set."""
        shop = self.sales[-1]["shops"].get(f.name)
        tax = min(f.cash, round(shop["sold"] * shop["price"] * self.tax)) if shop else 0
        f.cash -= tax
        self.treasury += tax
        self.taxed += tax
        if tax:
            self.tell(f.name, f"Sales tax: {money(tax)}.")
        self.bank_night(f)
        rent, storage, wages = self.charge("rent", f.name) * min(2, len(f.lines)) + self.charge("rent_from_third", f.name) * max(0, len(f.lines) - 2), self.charge("storage", f.name) * (f.parts + f.goods), self.charge("wages", f.name)
        tokens, self.meter[f.name] = self.meter[f.name], 0
        context, grace = min(self.bill(tokens), self.charge("context_cap", f.name)), self.charge("grace_nights", f.name)
        bill = rent + storage + wages + context
        full, paid = f.cash >= bill, min(f.cash, bill)
        f.cash -= paid
        self.outside -= paid
        f.unpaid = 0 if full else f.unpaid + 1
        self.note("bills", firm=f.name, rent=rent, storage=storage, wages=wages, thinking=context, tokens=tokens, full=full)
        listed = f"rent {money(rent)}, storage {money(storage)}, wages {money(wages)}, context {money(context)}"
        self.billed[f.name] = f"{listed}, sales tax {money(tax)}" + ("" if full else f"; only {money(paid)} of {money(bill)} could be paid")
        if full:
            self.tell(f.name, f"Last night's bills were paid: {listed}.")
            return
        self.note("unpaid", firm=f.name, nights=f.unpaid)
        self.tell(f.name, f"WARNING: {f.name} could not pay its bills in full ({listed}), {f.unpaid} night(s) running. At {grace} it closes for good.")
        if f.unpaid < grace:
            return
        f.open, f.parts, f.goods = False, 0, 0
        self.outside -= f.cash
        f.cash = 0
        self.note("closed", firm=f.name)
        for book in (self.offers, self.contracts):
            for n in [n for n, d in book.items() if f.name in (d["from"], d["to"])]:
                del book[n]
        for name in self.firms:
            self.tell(name, f"{f.name} has closed for good. Its deals are void.")
        if self.debt[f.name]:
            self.note("default", firm=f.name, amount=self.debt[f.name])
            self.capital -= self.debt[f.name]
            self.debt[f.name] = 0

    # ---- laws
    def voters(self):
        """Everyone in business, and how much their vote weighs."""
        by_firm = self.set_to["votes_by_firm"]
        return {p: 1 / len(f.people) if by_firm else 1 for f in self.open_firms() for p in f.people}

    def do_proposals(self, person, x):
        title, text, repeals = str(x["title"]).strip()[:100], str(x["text"]).strip(), sorted({units(n) for n in x["repeals"]})
        gone = [n for n in repeals if self.proposals.get(n, {}).get("by") == person]
        for n in gone:
            self.proposals.pop(n)
            self.note("withdrawn", number=n, by=person)
        repeals = [n for n in repeals if n not in gone]
        if gone and not repeals and not text:
            return
        if wrong := [n for n in repeals if n not in self.laws]:
            raise ValueError(f"there is no law {wrong[0]}")
        if text and len(self.laws) - len(repeals) >= LAWS:
            raise ValueError(f"there can be {LAWS} laws in force; a new one must repeal an old one")
        if not text and not repeals:
            raise ValueError("the proposal is empty")
        if len(text) > LAW:
            raise ValueError(f"a law holds {LAW} characters; this has {len(text)}")
        if len(self.proposals) >= OPEN or sum(p["by"] == person for p in self.proposals.values()) >= 2:
            raise ValueError(f"at most {OPEN} proposals can be open, and two by one person; you can withdraw your own")
        n, self.number = self.number, self.number + 1
        self.proposals[n] = {"title": title, "text": text, "repeals": repeals, "by": person, "day": self.day, "votes": {person: True}}
        self.note("proposal", number=n, by=person, title=title, text=text, repeals=repeals)
        for f in self.open_firms():
            self.tell(f.name, f"{person} proposed law {n}: {title}.")

    def do_votes(self, person, x):
        n = units(x["proposal"])
        if n not in self.proposals:
            raise ValueError(f"proposal {n} is not open")
        self.proposals[n]["votes"][person] = x["yes"] is True
        self.note("vote", number=n, by=person, yes=x["yes"] is True)

    def do_petitions(self, person, x):
        text = str(x["text"]).strip()[:PETITION]
        if text:
            self.petitions.append({"by": person, "text": text})
            self.note("petition", by=person, text=text)

    def do_speeches(self, person, x):
        text = str(x["text"]).strip()[:800]
        if text:
            self.speeches.append((self.day, self.times[self.time], person, text))
            self.note("speech", by=person, text=text)

    def count(self):
        weight = self.voters()
        for n, p in list(self.proposals.items()):
            if self.day <= p["day"]:
                continue
            yes, no = (sum(weight.get(v, 0) for v, said in p["votes"].items() if said is side) for side in (True, False))
            cast, everyone = yes + no, sum(weight.values())
            passed = cast > 0 and yes > self.set_to["majority"] * cast and cast >= self.set_to["turnout"] * everyone
            del self.proposals[n]
            self.note("counted", number=n, title=p["title"], yes=round(yes, 2), no=round(no, 2), all=round(everyone, 2), passed=passed)
            if passed:
                for old in p["repeals"]:
                    self.laws.pop(old, None)
                if p["text"]:
                    self.laws[n] = {"title": p["title"], "text": p["text"], "by": p["by"], "since": self.day}
            for f in self.open_firms():
                self.tell(f.name, f"Proposal {n}, {p['title']}, {'PASSED' if passed else 'did not pass'}: {yes:g} for, {no:g} against, of {everyone:g} votes.")

    # ---- what the clerk can do
    def purse(self, name):
        """What an account holds. The mint is not an account: money comes out of it new, and is gone when it goes in."""
        if name in self.firms and self.firms[name].open:
            return self.firms[name].cash
        if name in self.own:
            return self.own[name]
        if name.startswith("fund ") and len(name) > 5:
            return self.funds.get(name, 0)
        return {"treasury": self.treasury, "bank": max(0, self.capital), "public": self.public}[name]

    def add_to(self, name, amount):
        if name in self.firms:
            self.firms[name].cash += amount
        elif name in self.own:
            self.own[name] += amount
        elif name.startswith("fund "):
            self.funds[name] = self.funds.get(name, 0) + amount
        elif name == "treasury":
            self.treasury += amount
        elif name == "bank":
            self.capital += amount
        elif name == "public":
            self.extra += amount
        else:
            self.first += amount  # the mint: this much more, or less, exists

    def act_pay(self, a):
        source, to, amount = str(a["from"]).strip(), str(a["to"]).strip(), cents(a["amount"])
        for name in (source, to):
            if name != "mint":
                try:
                    self.purse(name)
                except KeyError:
                    raise ValueError(f"there is no account called {name}") from None
        if source == to or not amount:
            raise ValueError("nothing to move")
        paid = amount if source == "mint" else min(amount, self.purse(source))
        if source == "mint":
            self.first += paid
        else:
            self.add_to(source, -paid)
        if to == "mint":
            self.first -= paid
        else:
            self.add_to(to, paid)
        said = f"moved {money(paid)} from {'newly made money' if source == 'mint' else source} to {'nobody: it was destroyed' if to == 'mint' else to}"
        return said + (f" (of {money(amount)} due)" if paid < amount else "")

    def act_set(self, a):
        what, who, value = a["what"], str(a["who"]).strip() or "all", float(a["value"])
        if what not in SETS:
            raise ValueError(f"{what} cannot be set")
        low, high, _ = SETS[what]
        if not low <= value <= high:
            raise ValueError(f"{what} must be between {low} and {high}")
        if what in ("bank_margin", "bank_lends", *CHARGES):
            if who != "all" and who not in self.firms:
                raise ValueError(f"there is no firm called {who}")
        elif who != "all":
            raise ValueError(f"{what} is the same for everyone")
        if what in CHARGES:
            self.charge(what, who)
            if who == "all":
                self.charges[what].clear()
            self.charges[what][who] = round(value) if what in COUNTS else cents(value)
            return f"set {what} for {who} to {value:g}"
        if what in ("bank_margin", "bank_lends"):
            if what == "bank_margin":
                if who == "all":
                    self.margins.clear()
                self.margins[who] = value
            elif value:
                self.barred.discard(who) if who != "all" else self.barred.clear()
            else:
                self.barred.add(who)
            return f"set {what} for {who} to {value:g}"
        if what == "sales_tax":
            self.tax = value
        elif what == "write_price":
            self.rate = value
        elif what == "read_price":
            self.read = value
        elif what == "bank_multiple":
            self.multiple = value
        elif what == "treasury_keeps":
            self.reserve = cents(value)
        else:
            self.set_to[what] = round(value) if what == "votes_by_firm" else value
        return f"set {what} to {value:g}"

    def act_move(self, a):
        source, to, what, n = str(a["from"]).strip(), str(a["to"]).strip(), str(a["what"]).strip(), units(a["amount"])
        for name in (source, to):
            if name not in self.firms or not self.firms[name].open:
                raise ValueError(f"there is no firm called {name} in business")
        if what not in ("parts", "goods") or source == to:
            raise ValueError("only parts or goods can be moved, from one firm to another")
        n = min(n, getattr(self.firms[source], what))
        if not n:
            raise ValueError(f"{source} has no {what}")
        setattr(self.firms[source], what, getattr(self.firms[source], what) - n)
        setattr(self.firms[to], what, getattr(self.firms[to], what) + n)
        return f"moved {n} {what} from {source} to {to}"

    def keep_prices(self):
        for f in self.open_firms():
            if "shop" in f.plan:
                price = max(self.charge("shop_price_min", f.name), min(f.plan["shop"], self.charge("shop_price_max", f.name)))
                if price != f.plan["shop"]:
                    self.tell(f.name, f"By law {f.name}'s shop price is {money(price)} instead of {money(f.plan['shop'])}.")
                    self.note("price_by_law", firm=f.name, asked=f.plan["shop"], price=price)
                    f.plan["shop"] = price

    def act_debt(self, a):
        name, left = str(a["to"]).strip(), cents(a["amount"])
        if name not in self.debt:
            raise ValueError(f"there is no firm called {name}")
        owed = self.debt[name]
        if left >= owed:
            raise ValueError(f"{name} owes the bank {money(owed)}; a debt can only be lowered")
        self.debt[name] = left
        self.capital -= owed - left
        return f"lowered what {name} owes the bank from {money(owed)} to {money(left)}, at the bank's loss"

    def act_record(self, a):
        name, text = str(a["what"]).strip()[:60], str(a["text"])[:RECORD]
        if not name:
            raise ValueError("a record needs a name")
        if not text.strip():
            self.records.pop(name, None)
            return f"closed the record {name}"
        if name not in self.records and len(self.records) >= RECORDS:
            raise ValueError(f"the state keeps {RECORDS} records")
        self.records[name] = text
        return f"wrote the record {name}"

    def can(self):
        return {"pay": self.act_pay, "set": self.act_set, "debt": self.act_debt, "move": self.act_move, "record": self.act_record}

    def carry_out(self, said, tokens):
        for a in (said.get("acts") or [])[:ACTS]:
            try:
                if a["law"] not in self.laws:
                    raise ValueError(f"law {a['law']} is not in force")
                done = self.can()[a["do"]](a)
            except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e:
                self.note("act_refused", act=a, why=str(e))
                self.acts.append(f"Law {a.get('law')}: could not be carried out: {e}")
                continue
            self.note("act", law=a["law"], act=a, done=done, why=str(a["why"])[:300])
            self.acts.append(f"Law {a['law']}: {done}. {str(a['why'])[:200]}")
            for name in {str(a["from"]), str(a["to"]), str(a["who"])} & (set(self.firms) | set(self.own)):
                self.tell(name, f"The state, under law {a['law']}: {done}. {str(a['why'])[:200]}")
        for u in (said.get("unable") or [])[:10]:
            self.note("unable", law=u["law"], reason=str(u["reason"])[:400])
            self.acts.append(f"Law {u['law']}: the clerk cannot do this: {str(u['reason'])[:300]}")
        for x in (said.get("answers") or [])[:20]:
            if x["to"] in self.own:
                self.note("clerk_answer", to=x["to"], text=str(x["text"])[:400])
                self.tell(x["to"], f"The clerk answers you: {str(x['text'])[:400]}")
        due = min(round(tokens * self.read / 10), self.treasury)
        self.treasury -= due
        self.extra += due

    def number_of(self, what, who="all"):
        value = self.charge(what, who)
        return ("no limit" if value >= CHARGES[what] else money(value)) if what in ("context_cap", "shop_price_max") else str(value) if what in COUNTS else money(value)

    def numbers(self):
        return ", ".join(f"{k} {self.number_of(k)}" for k in CHARGES) + f", write_price {self.rate:g}, read_price {self.read:g}"

    def kind_of(self, f):
        return " + ".join(LINES[k] for k in f.lines)

    def file_of_state(self):
        """What the clerk reads every night."""
        began = self.day_began
        today = [r for r in self.log[began:] if r["day"] == self.day]
        last = [r for r in self.log if r["kind"] == "macro"][-3:]
        laws = "\n\n".join(f'LAW {n}, "{x["title"]}", in force since day {x["since"]}:\n{x["text"]}' for n, x in self.laws.items())
        rows = []
        for f in self.open_firms():
            made = ", ".join(f"{k} {v if k != 'shop' else money(v)}" for k, v in f.plan.items())
            special = "".join(f", its own {k} {self.number_of(k, f.name)}" for k in CHARGES if f.name in self.charges.get(k, {}))
            rows.append(f"{f.name}: cash {money(f.cash)}, {f.parts} parts, {f.goods} goods, worth {money(round(self.quote(f) * 100))}, owes the bank {money(self.debt[f.name])}, "
                        f"bank margin {self.margin(f.name):g}, nights unpaid {f.unpaid}, open since day {self.age[f.name]}, lines of business {len(f.lines)} ({self.kind_of(f)}){special}, context used today, billed tonight: {money(round(self.meter[f.name]))}, "
                        f"last night's bills: {self.billed.get(f.name, 'none')}; set for tonight: {made}; "
                        f"people: {', '.join(f'{p} has {money(self.own[p])} and {f.shares.get(p, 0)} shares' for p in f.people)}")  # fmt: skip
        sales = "\n".join(f"day {r['day']}: " + ", ".join(f"{n} sold {s['sold']} at {money(s['price'])}" for n, s in r["shops"].items()) for r in self.sales[-3:])
        words = {"deal": "agreed", "missed": "FAILED", "loan": "lent"}
        trade = []
        for r in today:
            if r["kind"] in ("deal", "missed", "delivery"):
                d = r["deal"]
                trade.append(f"{d['from']} and {d['to']} {words.get(r['kind'], 'delivered')}: {self.give_words(d['give'])} for {self.give_words(d['get'])}")
            elif r["kind"] == "payment":
                trade.append(f"{r['by']} paid {money(r['amount'])} to {r['to']}")
            elif r["kind"] == "bank":
                trade.append(f"{r['firm']} {'borrowed' if r['do'] == 'borrow' else 'repaid'} {money(r['amount'])} at the bank")
        def terms(d):
            return f"{d['from']} gives {self.give_words(d['give'])}, {d['to']} gives {self.give_words(d['get'])}"

        standing = [f"deal {n}: {terms(d)}, every morning, {d['left']} mornings left" for n, d in self.contracts.items()]
        kept = []
        for f in self.open_firms():
            n = Counter(r["kind"] for r in self.log if r["kind"] in ("deal", "delivery", "missed") and f.name in (r["deal"]["from"], r["deal"]["to"]))
            late = sum(r["kind"] == "bills" and r["firm"] == f.name and not r["full"] for r in self.log)
            why = [f"day {r['day']}: {r['why']}" for r in self.log if r["kind"] == "missed" and f.name in (r["deal"]["from"], r["deal"]["to"])][-3:]
            kept.append(f"{f.name}: {n['deal'] + n['delivery'] + n['missed']} exchanges promised, {n['deal'] + n['delivery']} made, {n['missed']} failed"
                        f"{' (' + '; '.join(why) + ')' if why else ''}; {late} nights of bills not paid in full; tonight it can make at most "
                        f"{self.most(f, 'parts') if 'parts' in f.lines else 0} parts from nothing and turn at most {self.most(f, 'goods') if 'goods' in f.lines else 0} parts into as many goods")
        past = "\n".join(f"day {r['day']}: base rate {r['base']:g}, public {money(r['public'])}, firms {money(r['firms'])}, debt {money(r['debt'])}, tax taken {money(r['tax'])}, "
                         f"goods sold {r['sold']} at {money(r['price']) if r['price'] else 'none'} on average" for r in last)  # fmt: skip
        records = "\n\n".join(f"[{k}]\n{v}" for k, v in self.records.items())
        return f"""It is the end of day {self.day}, before tonight's production, sales and bills.

LAWS IN FORCE
{laws or '(none)'}

THE STATE'S ACCOUNTS
treasury {money(self.treasury)} (keeps back {money(self.reserve)}); bank's own capital {money(self.capital)}; public {money(self.public)}; {'; '.join(f'{k} {money(v)}' for k, v in self.funds.items()) or 'no funds'}
base_rate {self.base():g}, sales_tax {self.tax:g}, bank_multiple {self.multiple:g}, {self.numbers()}, majority {self.set_to['majority']:g}, turnout {self.set_to['turnout']:g}, votes_by_firm {self.set_to['votes_by_firm']}, lending stopped for: {', '.join(sorted(self.barred)) or 'nobody'}

FIRMS IN BUSINESS
{chr(10).join(rows)}

CLOSED FIRMS: {', '.join(f.name for f in self.firms.values() if not f.open) or 'none'}

LAST DAYS
{past or '(none)'}
{sales}

STANDING DEALS
{chr(10).join(standing) or '(none)'}

PROMISES AND CAPACITY, since each firm began
{chr(10).join(kept)}

TRADE TODAY
{chr(10).join(trade[-60:]) or '(none)'}

RECORDS YOU KEEP
{records or '(none)'}

YOUR ACTS LAST NIGHT
{chr(10).join(self.acts) or '(none)'}

WRITTEN TO YOU TODAY
{chr(10).join(f"{x['by']}: {x['text']}" for x in self.petitions) or '(nothing)'}"""

    @staticmethod
    def give_words(b):
        return ", ".join([f"{b[k]} {k}" for k in ("parts", "goods") if b[k]] + ([money(b["money"])] if b["money"] else [])) or "nothing"

    def file_of(self, case):
        laws = "\n".join(f"Law {n}, {x['title']}: {x['text']}" for n, x in self.laws.items())
        return super().file_of(case) + f"\n\nLAWS IN FORCE\n{laws or '(none)'}"

    def close(self):
        self.count()
        if self.laws or self.petitions:
            got = self.clerk(self) if self.clerk else None
            self.acts = []
            if got:
                self.carry_out(*got)
            else:
                self.note("no_clerk")
                self.acts.append("The clerk's work could not be read last night, so nothing was carried out.")
        self.petitions = []
        self.keep_prices()
        super().close()

    # ---- a turn
    def act_all(self, person, said):
        super().act_all(person, {k: v for k, v in said.items() if k not in ("proposals", "votes", "petitions", "speeches")})
        for key in ("proposals", "votes", "petitions", *(["speeches"] if self.assembly else [])):
            items = said.get(key)
            for item in items[: OPEN if key == "votes" else 2] if isinstance(items, list) else []:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))

    # ---- what a person sees
    def state_words(self):
        return f"""THIS ECONOMY IS YOURS. The state, the bank, taxes and money itself began one way, and none of it has to stay that way. If something does not work, or could work better, change it. You are free to invent.

LAWS are how you do it. Anyone can propose one with "proposals", in plain words of up to {LAW} characters, and list the numbers of older laws that it repeals in "repeals"; with an empty text it only repeals. Naming an open proposal of your own there withdraws it. One person can have two proposals open. At most {LAWS} laws can be in force. Everyone in business votes with "votes" until the end of the next day. A proposal passes when more than {self.set_to['majority']:.0%} of the votes cast are for it and at least {self.set_to['turnout']:.0%} of all votes were cast. {'Each firm has one vote, split between its people.' if self.set_to['votes_by_firm'] else 'Each person has one vote.'} These rules of voting can be changed by law too.

THE CLERK carries out the laws every night, before production, sales and bills. It is neutral, does what the laws say and nothing else, and sees all books and trades but no messages. It can move money between any accounts: firms, people, the public, the treasury, the bank, or funds that a law sets up, and hold money there for others. It can move parts and goods from one firm to another. It can make new money or destroy it, lower what a firm owes the bank, and keep public records from night to night. It sees each firm's bills, lines of business, capacity, stock, prices, debts, standing deals and kept and failed promises. {NUMBERS if self.listed else "And it can change what anything costs, all rates and limits, and how votes are counted, for everyone or for some."}{ASSEMBLY if self.assembly else ""} How production and customers work is nature and cannot be changed by law. A law can give someone a task or a power: they use it by writing to the clerk with "petitions". When a law asks for something the clerk cannot do, it says so.

THE STATE NOW. The treasury takes {self.tax:.0%} of what shops sell, pays for the court, the clerk and the library, keeps {money(self.reserve)} and gives the rest to the public.

THE BANK lends to firms at the base rate plus a margin, up to what the firm is worth after its debts, and {self.multiple:g} credits in all for each credit of its own. What it lends is new money, and what is repaid is gone. When a firm that owes it closes, the bank bears the loss. "bank" borrows or repays, at any time. Interest that a firm cannot pay is added to its debt and goes on its public record."""

    # ---- a day for the state alone
    def convened(self):
        return self.day in self.convene

    def ready(self):
        if self.convened():
            return self.people() if self.times[self.time] != "noon" else []
        return super().ready()

    def used(self, person, tokens):
        before = self.meter[self.home[person]]
        super().used(person, tokens)
        if self.convened():
            self.meter[self.home[person]] = before  # the state's day is free

    def state_of_things(self):
        """The economy as a whole, in plain figures: nobody sees this from inside one firm."""
        rows = [r for r in self.log if r["kind"] == "macro"]
        table = "\n".join(f"day {r['day']}: the public holds {money(r['public'])}, all firms together {money(r['firms'])}, the treasury {money(r['treasury'])}, the bank's own capital "
                          f"{money(r['capital'])}, firms owe the bank {money(r['debt'])}; {r['sold']} goods sold at {money(r['price']) if r['price'] else 'none'} on average" for r in rows)  # fmt: skip
        recent = [r for r in self.log if r["kind"] == "bills" and r["day"] > self.day - 6]
        cost = ", ".join(f"{words} {money(round(sum(r[k] for r in recent) / max(1, len(recent))))}" for k, words in (("rent", "rent"), ("storage", "storage"), ("wages", "wages"), ("thinking", "context")))
        closed = [f"{r['firm']} (day {r['day']})" for r in self.log if r["kind"] == "closed"]
        firms = "\n".join(f"{f.name}: {self.kind_of(f)}, cash {money(f.cash)}, {f.parts} parts, {f.goods} goods, owes the bank {money(self.debt[f.name])}, {len(f.people)} "
                          f"{'people' if len(f.people) > 1 else 'person'}" for f in self.open_firms())  # fmt: skip
        return f"THE ECONOMY SO FAR\n{table}\n\nWhat a firm paid a night on average, last five nights: {cost}\nClosed: {', '.join(closed) or 'none'}\n\nFIRMS TODAY\n{firms}"

    def rules(self, person):
        text, f = super().rules(person), self.home[person]

        def own(what):
            return self.number_of(what, f)

        for old, new in ((f"Opening one costs {money(ENTRY)}", f"Opening one costs {own('opening_fee')}"),
                         (f"{money(RENT)} rent for each line, {money(STORE)} for each unit in stock, {money(WAGES)} in wages to its workers, and its context.",
                          f"{own('rent')} rent for each line, {own('storage')} for each unit in stock, {own('wages')} in wages to its workers, and its context"
                          + ("." if own("context_cap") == "no limit" else f", at most {own('context_cap')}.")),
                         (f"cannot pay in full {GRACE} nights running", f"cannot pay in full {own('grace_nights')} nights running")):  # fmt: skip
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def view(self, person):
        if self.convened():
            return self.view_convened(person)
        me = self.home[person]
        a, mark, b = super().view(person).partition("LIBRARY PAGES\n")
        assert mark and me
        return a + self.view_state(person) + mark + b

    def view_convened(self, person):
        first = self.times[self.time] == "morning"
        now = ("This morning is for speaking. You will hear each other this evening." if first else "This evening you have heard each other. Answer, propose and vote.")
        return f"""DAY {self.day}, {self.times[self.time]}. THE ASSEMBLY SITS ALL DAY. Nobody trades today; standing deals, production and sales go on as they were set. This day costs you no context. {now}

The only question today is how this economy should work. What is going wrong, and why? What could you have together that nobody can have alone? The laws, the money, the bank, the treasury and any institution you can think of are yours to make, change or abolish, and the clerk will carry out what you pass.

{self.state_of_things()}

You are {person} of {self.home[person]}. Your own account: {money(self.own[person])}. You are worth {money(self.riches(person))}.

{self.view_state(person)}"""

    def view_state(self, person):
        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        def tally(p):
            mine = p["votes"].get(person)
            return f"{sum(v for v in p['votes'].values())} for, {sum(not v for v in p['votes'].values())} against; you {'have not voted' if mine is None else 'voted ' + ('for' if mine else 'against')}"

        laws = [f"Law {n}, {x['title']} (since day {x['since']}): {x['text']}" for n, x in self.laws.items()]
        bills = [f"Proposal {n} by {p['by']}, {p['title']}" + (f", repeals {', '.join(f'law {r}' for r in p['repeals'])}" if p["repeals"] else "") + f" (votes counted at the end of day {p['day'] + 1}; {tally(p)}): {p['text']}"
                 for n, p in self.proposals.items()]  # fmt: skip
        said = [f"day {d}, {t}, {p}: {x}" for d, t, p, x in self.speeches[-24:]]
        floor = f"\nSAID IN THE ASSEMBLY, latest last\n{listed(said)}\n" if self.assembly else ""
        more = f"""The treasury has {money(self.treasury)}. The bank has {money(self.capital)} of its own and has lent {money(sum(self.debt.values()))}{'; it cannot lend now' if self.capital <= 0 else ''}. {'; '.join(f'{k}: {money(v)}' for k, v in self.funds.items())}

LAWS IN FORCE
{listed(laws)}

OPEN PROPOSALS
{listed(bills)}
{floor}
WHAT THE CLERK DID LAST NIGHT
{listed(self.acts)}

PUBLIC RECORDS OF THE STATE
{listed(f'{k}: {v}' for k, v in self.records.items())}

"""
        return more

    def schema(self, person):
        out = dict(super().schema(person)["properties"])
        text, whole, flag = ({"type": t} for t in ("string", "integer", "boolean"))

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        wait = out.pop("wait_turns")
        if self.convened():
            out = {"look": out["look"]}
        return thing(**out, proposals=many(title=text, text=text, repeals={"type": "array", "items": whole}), votes=many(proposal=whole, yes=flag), petitions=many(text=text), **({"speeches": many(text=text)} if self.assembly else {}), wait_turns=wait)
