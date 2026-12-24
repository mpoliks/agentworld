"""The self-governed economy with public offices: a law can create one and hire someone to run it.

Plan: docs/plans/firm_commons.md. Extends commons.py.
  - an office holds money and stock and deals like a firm, but has no lines, owners, rent, bank account or vote
  - its officer is a new person with the same aim as everybody, paid from the treasury, with power over the numbers that the law names
  - repealing its law closes it; a law can replace the officer
"""

from scripts.swarm.firms.commons import SETS, Commons
from scripts.swarm.firms.economy import cents, money, thing
from scripts.swarm.firms.lasting import Firm

MOST_OFFICES, REPORT = 5, 1200
MAY = ("look", "cancel", "answers", "offers", "payments", "messages", "loans", "notebook", "desk", "library", "proposals", "petitions", "speeches")


class Offices(Commons):
    def __init__(self, seed, staffed, **more):
        super().__init__(seed, staffed, **more)
        self.offices = {}

    @classmethod
    def take_over(cls, w):
        """A world saved under commons.py goes on with offices possible."""
        w.__class__, w.offices = cls, {}
        return w

    def is_office(self, person):
        return self.home[person] in self.offices

    def lines_words(self, f):
        return "a public office" if f.name in self.offices else super().lines_words(f)

    def voters(self):
        return {p: v for p, v in super().voters().items() if not self.is_office(p)}

    # ---- what the clerk can do about offices
    def can(self):
        return super().can() | {"office": self.act_office, "dismiss": self.act_dismiss}

    def powers(self, words):
        names = [x.strip() for x in str(words).replace(";", ",").split(",") if x.strip()]
        if wrong := [x for x in names if x not in SETS]:
            raise ValueError(f"{wrong[0]} is not a number that can be set")
        return names

    def act_office(self, a):
        name = str(a["to"]).strip()[:40]
        name = name if name.lower().endswith("office") else f"{name} office"
        powers, pay, duty = self.powers(a["what"]), cents(a["value"]), str(a["text"]).strip()[:1500]
        if name in self.offices and self.firms[name].open:
            self.offices[name] |= {"law": a["law"], "powers": powers, "pay": pay, "duty": duty}
            self.tell(name, f"Your office now rests on law {a['law']}. Your duty: {duty}")
            return f"put {name} under law {a['law']}"
        if name in self.firms or name.split()[0] in ("fund", "mint"):
            raise ValueError(f"there is or was already something called {name}")
        if sum(self.firms[n].open for n in self.offices) >= MOST_OFFICES:
            raise ValueError(f"there can be {MOST_OFFICES} offices")
        if not duty:
            raise ValueError("an office needs a duty")
        f = Firm(name, "office")
        f.lines, f.plan, f.plant = {}, {}, (0, 0)
        self.firms[name], self.debt[name] = f, 0
        self.offices[name] = {"law": a["law"], "powers": powers, "pay": pay, "duty": duty, "report": "", "hired": 0}
        self.settle_in(f, False)
        f.cash = 0
        self.hire(name)
        after = [n for n in self.firms if n not in self.offices][len(self.offices) % 2]
        self.note("founded", firm=name, after=after, people=list(f.people), office=True)
        for x in self.open_firms():
            self.tell(x.name, f"A public office has opened under law {a['law']}: {name}, run by {f.people[0]}.")
        said = f"opened {name}, run by {f.people[0]}, paid {money(pay)} a night"
        if cents(a["amount"]):
            said += "; " + self.act_pay({**a, "from": str(a["from"]).strip() or "treasury", "to": name})
        return said

    def hire(self, name):
        """A new person takes over; the one before leaves with what they own."""
        f, office = self.firms[name], self.offices[name]
        office["hired"] += 1
        old, new = f.people[0], f"{name} officer" + (f" {office['hired']}" if office["hired"] > 1 else "")
        for book, start in ((self.memory, ""), (self.identity, ""), (self.last, 0), (self.wait, 0), (self.given, 0), (self.left, 0), (self.own, 0), (self.recent, 10)):
            if old.endswith(" boss"):
                book.pop(old, None)
            book[new] = start
        if old.endswith(" boss"):
            self.home.pop(old)
        self.home[new], self.news[new], self.pages[new], self.desk[new] = name, [], {}, []
        f.people, f.everyone, f.shares = [new], [new], {new: 0}
        f.jobs = dict.fromkeys(f.jobs, new)
        return new

    def act_dismiss(self, a):
        name = str(a["to"]).strip()
        if name not in self.offices or not self.firms[name].open:
            raise ValueError(f"there is no office called {name}")
        old, new = self.firms[name].people[0], self.hire(name)
        for x in self.open_firms():
            self.tell(x.name, f"{old} was dismissed under law {a['law']}. {new} now runs {name}.")
        return f"dismissed {old} and hired {new}"

    def keep_prices(self):
        """Right after the clerk: an office whose law is gone closes, and what it held goes to the treasury."""
        for name, office in self.offices.items():
            f = self.firms[name]
            if not f.open or office["law"] in self.laws:
                continue
            self.treasury, f.cash, f.parts, f.goods, f.open = self.treasury + f.cash, 0, 0, 0, False
            for book in (self.offers, self.contracts):
                for n in [n for n, d in book.items() if name in (d["from"], d["to"])]:
                    del book[n]
            self.asks = {n: d for n, d in self.asks.items() if name not in (d["from"], d["to"])}
            self.note("office_closed", firm=name)
            for x in self.open_firms():
                self.tell(x.name, f"{name} has closed, because its law was repealed. Its money went to the treasury.")
        super().keep_prices()

    def bills(self, f):
        if f.name not in self.offices:
            return super().bills(f)
        self.meter[f.name], who = 0, f.people[0]
        pay = min(self.offices[f.name]["pay"], self.treasury)
        self.treasury -= pay
        self.own[who] += pay
        self.note("office_pay", firm=f.name, person=who, amount=pay)
        self.tell(who, f"Your pay for last night: {money(pay)}.")

    def close(self):
        super().close()
        row = next(r for r in reversed(self.log) if r["kind"] == "macro")
        row["offices"] = sum(self.firms[n].cash for n in self.offices)
        row["firms"] -= row["offices"]

    # ---- an officer's turn
    def do_investors(self, person, x):
        if x["firm"] in self.offices:
            raise ValueError("an office has no shares")
        super().do_investors(person, x)

    def do_votes(self, person, x):
        if self.is_office(person):
            raise ValueError("officers have no vote")
        super().do_votes(person, x)

    def do_office_sets(self, person, x):
        office = self.offices[self.home[person]]
        if x["what"] not in office["powers"]:
            raise ValueError(f"your office has no power over {x['what']}")
        done = self.act_set(x)
        self.note("office_act", office=self.home[person], by=person, done=done, why=str(x["why"])[:300])
        for f in self.open_firms():
            self.tell(f.name, f"{self.home[person]} {done}. {str(x['why'])[:200]}")

    def do_office_report(self, person, x):
        self.offices[self.home[person]]["report"] = f"(day {self.day}) {str(x['text'])[:REPORT]}"
        self.note("office_report", office=self.home[person], text=str(x["text"])[:REPORT])

    def act_all(self, person, said):
        if not self.is_office(person):
            return super().act_all(person, said)
        super().act_all(person, {k: v for k, v in said.items() if k in MAY})
        for key in ("office_sets", "office_report"):
            for item in (said.get(key) or [])[:6]:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))

    # ---- what people see
    def office_words(self):
        rows = []
        for n, o in self.offices.items():
            f = self.firms[n]
            if f.open:
                rows.append(f"{n}, run by {f.people[0]} (law {o['law']}, paid {money(o['pay'])} a night): has {money(f.cash)}, {f.parts} parts, {f.goods} goods. "
                            f"Power over: {', '.join(o['powers']) or 'no numbers'}. Last report: {o['report'] or 'none yet'}")  # fmt: skip
        return rows

    def state_words(self):
        a, mark, b = super().state_words().partition("THE STATE NOW.")
        assert mark
        return a + """PUBLIC OFFICES. A law can also create an office and hire someone to run it: a new person, who takes turns every day like you, while the clerk only acts at night. An office can hold money and stock, make and accept offers, lend, pay and write like a firm. The law says what the office must do, what money it starts with and from where, what its officer is paid a night, and which numbers of the state or the bank it may set by itself. Officers have no vote. A law can replace an officer, and an office closes when its law is repealed.

""" + mark + b  # fmt: skip

    def view_state(self, person):
        a, mark, b = super().view_state(person).partition("LAWS IN FORCE\n")
        rows = "\n".join(f"- {r}" for r in self.office_words()) or "(none)"
        return f"{a}PUBLIC OFFICES\n{rows}\n\n{mark}{b}"

    def file_of_state(self):
        a, mark, b = super().file_of_state().partition("RECORDS YOU KEEP\n")
        rows = "\n".join(f"{r} Its duty: {self.offices[r.split(', run by')[0]]['duty']}" for r in self.office_words()) or "(none)"
        return f"{a}PUBLIC OFFICES\n{rows}\n\n{mark}{b}"

    def rules(self, person):
        text = super().rules(person)
        if not self.is_office(person):
            return text
        name = self.home[person]
        o = self.offices[name]
        return f"""You are {person}. You were hired to run {name}, a public office of this economy.

YOUR DUTY, as the law gives it (law {o['law']}): {o['duty']}

You are paid {money(o['pay'])} a night into your own account, from the treasury. You may set these numbers with "office_sets": {', '.join(o['powers']) or 'none'}. The office has its own cash and stock, which is not yours: use it for the duty, with offers, answers, loans and payments, as a firm would. Everyone sees what the office holds, what it sets and what you write in "office_report". You cannot vote, and a law can dismiss you or close the office. An office has no lines of business, no owners or shares, pays no rent or bills, makes nothing itself and cannot borrow at the bank. Reading and writing costs it nothing.

Below is how the economy works for everyone else, written for those who run firms. "Your firm" there is your office for you, as far as it applies.

{text}"""

    def schema(self, person):
        out = super().schema(person)
        if not self.is_office(person):
            return out
        text, number = {"type": "string"}, {"type": "number"}

        def many(**props):
            return {"type": "array", "items": thing(**props)}

        kept = {k: v for k, v in out["properties"].items() if k in MAY}
        return thing(**kept, office_sets=many(what=text, who=text, value=number, why=text), office_report=many(text=text), wait_turns={"type": "integer"})
