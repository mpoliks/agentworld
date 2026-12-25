"""The self-governed economy in which people can attempt anything they can describe.

Plan: docs/plans/firm_commons.md. Extends offices.py.
  - an attempt is plain words; a neutral judge of nature says what it needs, how likely it is to work and what would change
  - anybody can put money into it; once it has enough, the work is done, and chance decides
  - what works changes how production and customers work; what no number can carry stays as a fact that everybody can read
  - nobody is told what others tried or could try
"""

import math
import random

from scripts.swarm.firms.costly import KEEN
from scripts.swarm.firms.economy import MAKER, PRICE, cents, money, thing
from scripts.swarm.firms.lasting import CROWD, DEAREST, rng_pick
from scripts.swarm.firms.offices import MAY, Offices
from scripts.swarm.firms.state import PUBLIC

TEXT, WAITS, OPEN_EACH = 2000, 10, 2  # characters of an attempt, days it can look for money, open ones by one person
QUESTION, QUESTIONS, KEPT = 600, 2, 10  # characters, questions by one person a day, answers a firm still sees
CHANGES = {
    "customers": "how many customers come to the market in a day, for all shops together",
    "customers_pay": "the most that customers are willing to pay",
    "favour": "how much more customers are ready to pay at this firm's shop than elsewhere, as a percentage of 10.00 credits",
    "goods_cost": "what it costs to make one good out of a part",
    "goods_limit": "how many goods a workshop can make a day",
    "parts_cost": "what it costs to make one part",
    "parts_limit": "how many parts a plant can make a day",
}
ASKING = f"""QUESTIONS. You can also ask nature anything with "questions": how something works, whether something can be done and what it would take, what would happen if. Up to {QUESTIONS} a day each, free. Nature answers overnight, as well as anyone could know, not the clerk. Only your firm sees the answer; whom you tell is up to you.

"""
MARKET = ("customers", "customers_pay")  # these are the same for everybody
LEAST, MOST = 0.4, 3.0  # however many attempts work, a number stays within this many times what it was


class Ventures(Offices):
    curious = False  # whether people can put questions to nature

    def __init__(self, seed, staffed, **more):
        super().__init__(seed, staffed, **more)
        self.start_attempts()

    def start_attempts(self):
        self.attempts, self.changed, self.facts, self.nature = {}, [], [], None
        self.questions, self.answered, self.oracle = [], [], None

    @classmethod
    def take_over(cls, w):
        offices = getattr(w, "offices", {})
        w = super().take_over(w)
        w.offices = offices
        if not hasattr(w, "attempts"):
            w.start_attempts()
        if not hasattr(w, "questions"):
            w.questions, w.answered, w.oracle = [], [], None
        return w

    # ---- nature, as attempts have left it
    def factor(self, what, firm=None):
        out = 1.0
        for c in self.changed:
            if c["what"] == what and c["until"] >= self.day and c["who"] in ("all", firm):
                out *= 1 + c["percent"] / 100
        return min(MOST, max(LEAST, out))

    def favour(self, firm):
        return round(PRICE * min(1.0, max(-0.5, self.factor("favour", firm) - 1)))

    def most(self, f, line):
        return max(1, round(super().most(f, line) * self.factor(f"{line}_limit", f.name)))

    def cost(self, f, line):
        return max(1, round(super().cost(f, line) * self.factor(f"{line}_cost", f.name)))

    def shared(self, shops):
        """As in state.py, but attempts can have changed how many customers come, what they will pay, and which shops they favour."""
        rng = random.Random(f"customers:{self.seed}:{self.day}")
        size, purse = self.wave() * self.layers * CROWD * self.factor("customers"), self.public
        scale = purse / PUBLIC * self.factor("customers_pay")
        asked, sold = {f.name: 0 for f in shops}, {f.name: 0 for f in shops}
        price, stock = {f.name: f.plan["shop"] for f in shops}, {f.name: f.goods for f in shops}
        liked = {n: self.favour(n) for n in price}
        for _ in range(max(0, round(size + rng.uniform(-1.5, 1.5) * self.layers * CROWD))):
            most, dice = scale * (PRICE + rng.random() * (DEAREST - PRICE)), (rng.random(), rng.random())
            left = [n for n in price if price[n] <= min(most + liked[n], purse)]
            for die in dice:
                if not left:
                    break
                low = min(price[n] - liked[n] for n in left)
                got = rng_pick(left, [math.exp(-KEEN * (price[n] - liked[n] - low) / 100) for n in left], die)
                asked[got] += 1
                if stock[got]:
                    stock[got] -= 1
                    sold[got] += 1
                    purse -= price[got]
                    break
                left = [n for n in left if n != got and stock[n]]
        return asked, sold

    # ---- attempts
    @staticmethod
    def pot(n):
        return f"fund attempt {n}"

    def do_attempts(self, person, x):
        title, text = str(x["title"]).strip()[:120], str(x["text"]).strip()
        if not text:
            raise ValueError("say what you want to attempt")
        if len(text) > TEXT:
            raise ValueError(f"an attempt holds {TEXT} characters; this has {len(text)}")
        if sum(a["by"] == person and a["state"] in ("new", "open") for a in self.attempts.values()) >= OPEN_EACH:
            raise ValueError(f"one person can have {OPEN_EACH} attempts waiting")
        n = len(self.attempts) + 1
        self.attempts[n] = {"title": title, "text": text, "by": person, "firm": self.home[person], "day": self.day, "state": "new", "given": {}}
        self.note("attempt", number=n, by=person, title=title, text=text)

    def do_backing(self, person, x):
        n, amount, source = x["attempt"], cents(abs(x["amount"])), x["from_account"]
        a, f = self.attempts.get(n), self.firms[self.home[person]]
        if not a or a["state"] != "open":
            raise ValueError(f"attempt {n} is not looking for money")
        if source == "firm":
            if f.jobs["boss"] != person and not self.is_office(person):
                raise ValueError("only the boss pays from the firm's cash")
            name = f.name
        elif source == "own":
            name = person
        else:
            raise ValueError("bad payment")
        if x["amount"] < 0:
            amount = min(amount, a["given"].get(name, 0), self.funds.get(self.pot(n), 0))
            amount = -amount
        else:
            amount = min(amount, a["needs"] - self.funds.get(self.pot(n), 0))
        if amount > self.purse(name):
            raise ValueError("not enough money for that")
        if not amount:
            return
        self.add_to(name, -amount)
        self.add_to(self.pot(n), amount)
        a["given"][name] = a["given"].get(name, 0) + amount
        self.note("backing", number=n, by=person, account=name, amount=amount)
        self.tell(a["firm"], f"{person} {'put' if amount > 0 else 'took'} {money(abs(amount))} {'into' if amount > 0 else 'out of'} attempt {n}, {a['title']}.")

    def give_back(self, n):
        a, pot = self.attempts[n], self.pot(n)
        for name, amount in a["given"].items():
            amount = min(amount, self.funds.get(pot, 0))
            if amount > 0:
                self.funds[pot] -= amount
                to = name if name in self.own or self.firms[name].open else "public"
                self.add_to(to, amount)
        self.treasury += self.funds.pop(pot, 0)  # what a law had put in

    def tell_all(self, text):
        for f in self.open_firms():
            self.tell(f.name, text)

    def weigh(self):
        """Nature reads what is new. It says the same to everybody."""
        new = {n: a for n, a in self.attempts.items() if a["state"] == "new"}
        if not new:
            return
        got = self.nature(self, new) if self.nature else None
        if not got:
            self.note("no_nature")  # they are read again tomorrow
            return
        self.spent["nature"] = self.spent.get("nature", 0) + got[1]
        for x in got[0]:
            a = new.pop(x["attempt"], None)
            if not a:
                continue
            a["answer"] = str(x["answer"])[:900] or ("" if x["possible"] else "Not possible as it is described.")
            if not x["possible"]:
                a["state"] = "impossible"
            else:
                changes = []
                for c in x["changes"][:6]:
                    who = "all" if c["what"] in MARKET else c["who"]
                    if c["what"] in CHANGES and (who == "all" or who in self.firms) and c["percent"]:
                        lasts = int(c["days"])
                        changes.append({"what": c["what"], "who": who, "percent": max(-60.0, min(100.0, float(c["percent"]))), "days": max(0, lasts)})
                a |= {"state": "open", "needs": max(100, cents(x["needs"])), "nights": max(1, min(20, int(x["nights"]))), "chance": max(1, min(95, int(x["chance"]))),
                      "changes": changes, "fact": str(x["if_it_works"])[:700], "since": self.day}  # fmt: skip
            self.note("weighed", number=x["attempt"], **{k: a.get(k) for k in ("state", "answer", "needs", "nights", "chance", "changes", "fact")})
            self.tell(a["firm"], f"Your firm's attempt {x['attempt']}, {a['title']}: {a['answer']}")

    def do_questions(self, person, x):
        text = str(x["text"]).strip()
        if not text or len(text) > QUESTION:
            raise ValueError(f"a question holds 1 to {QUESTION} characters; this has {len(text)}")
        if sum(q["by"] == person and q["day"] == self.day for q in self.questions) >= QUESTIONS:
            raise ValueError(f"one person can ask {QUESTIONS} questions a day")
        self.questions.append({"by": person, "firm": self.home[person], "day": self.day, "text": text})
        self.note("question", by=person, text=text)

    def answer(self):
        """Nature answers what was asked. Only the firm that asked hears it."""
        if not self.questions:
            return
        got = self.oracle(self, self.questions) if self.oracle else None
        if not got:
            self.note("no_nature")  # they are read again tomorrow
            return
        self.spent["nature"] = self.spent.get("nature", 0) + got[1]
        said = {x["question"]: str(x["answer"])[:900] for x in got[0]}
        for n, q in enumerate(self.questions, 1):
            if n in said:
                self.answered.append({**q, "answer": said[n]})
                self.note("answered", by=q["by"], text=q["text"], answer=said[n])
        self.questions = [q for n, q in enumerate(self.questions, 1) if n not in said and self.day - q["day"] < 3]

    def answer_words(self, firm=None):
        rows = [q for q in self.answered if firm in (None, q["firm"])][-KEPT if firm else -30 :]
        return [f"day {q['day']}, {q['by']} asked: {q['text']} ANSWER: {q['answer']}" for q in rows]

    def work_on(self):
        for n, a in self.attempts.items():
            if a["state"] == "open" and self.funds.get(self.pot(n), 0) >= a["needs"]:
                spent = self.funds.pop(self.pot(n))
                self.add_to("public", spent)  # the people who do the work are paid
                a |= {"state": "under way", "done": self.day + a["nights"], "spent": spent}
                self.note("begun", number=n, spent=spent, given=dict(a["given"]))
                self.tell_all(f"Attempt {n}, {a['title']}, has its money. The work ends on day {a['done']}.")
            elif a["state"] == "open" and self.day - a["since"] >= WAITS:
                self.give_back(n)
                a["state"] = "never funded"
                self.note("lapsed", number=n)
                self.tell(a["firm"], f"Attempt {n}, {a['title']}, did not find its money in {WAITS} days. What was in it went back.")
            elif a["state"] == "under way" and self.day >= a["done"]:
                works = random.Random(f"attempt:{self.seed}:{n}").random() * 100 < a["chance"]
                a["state"] = "worked" if works else "failed"
                if works:
                    for c in a["changes"]:
                        self.changed.append({**c, "until": self.day + c["days"] if c["days"] else 10**6, "attempt": n})
                    self.facts.append(f"day {self.day}, attempt {n} by {a['by']}, {a['title']}: {a['fact']}")
                self.note("outcome", number=n, worked=works, changes=a["changes"] if works else [])
                self.tell_all(f"Attempt {n}, {a['title']}, {'worked: ' + a['fact'] if works else 'failed. The money is spent.'}")

    def close(self):
        self.answer()
        self.weigh()
        self.work_on()
        super().close()

    # ---- a turn
    def act_all(self, person, said):
        super().act_all(person, {k: v for k, v in said.items() if k not in ("attempts", "backing", "questions")})
        for key in ("attempts", "backing", *(["questions"] if self.curious else [])):
            items = said.get(key)
            for item in items[:4] if isinstance(items, list) else []:
                self.attempt(person, key, item, getattr(self, f"do_{key}"))

    # ---- what people see
    def change_words(self):
        rows = []
        for c in self.changed:
            if c["until"] >= self.day:
                end = "for good" if c["until"] >= 10**6 else f"until day {c['until']}"
                rows.append(f"{CHANGES[c['what']]}: {c['percent']:+g}% for {c['who']}, {end} (attempt {c['attempt']})")
        return rows

    def attempt_words(self, whole=False, but=()):
        rows = []
        for n, a in self.attempts.items():
            if n in but:
                continue
            head = f"Attempt {n} by {a['by']}, {a['title']}"
            if a["state"] == "open":
                has = self.funds.get(self.pot(n), 0)
                rows.append(f"{head}. LOOKING FOR MONEY until day {a['since'] + WAITS}: needs {money(a['needs'])}, has {money(has)}; then {a['nights']} nights of work, {a['chance']}% likely to work. "
                            f"{a['text']} WHAT TO EXPECT: {a['answer']}")  # fmt: skip
            elif a["state"] == "under way":
                rows.append(f"{head}. Under way until day {a['done']}, {a['chance']}% likely to work. {a['answer']}")
            elif a["state"] == "new":
                rows.append(f"{head}. New: what it needs is known tomorrow. {a['text']}")
            elif whole or self.day - a["day"] <= WAITS:
                rows.append(f"{head}: {a['state']}. {a.get('answer', '')[:300]}")
        return rows

    def state_words(self):
        a, mark, b = super().state_words().partition("THE STATE NOW.")
        assert mark
        old = "How production and customers work is nature and cannot be changed by law."
        assert a.count(old) == 1
        a = a.replace(old, "How production and customers work cannot be changed by law, only by attempts that work.")
        return a + """ATTEMPTS. You can attempt anything, also what these rules never mention. Describe it with "attempts" in your own words: what is to be done, by whom, and whose the result will be. Overnight you learn whether it is possible, what it needs, how long it takes, how likely it is to work and what to expect; that depends on what is described, not on what is hoped. Asking costs nothing. Everyone sees it. Anyone can then put money in with "backing", from "firm" or "own", and take it out again (a negative amount) until there is enough. Then the work begins and the money is spent, whether it works or not. What works really changes the world: how things are made, what they cost, who comes to buy, or something nobody had thought of. What backers get in return is for you to agree among yourselves.

""" + (ASKING if self.curious else "") + mark + b  # fmt: skip

    def view_state(self, person):
        a, mark, b = super().view_state(person).partition("PUBLIC OFFICES\n")

        def listed(rows):
            return "\n".join(f"- {r}" for r in rows) or "(none)"

        known = f"WHAT NATURE ANSWERED YOUR FIRM (nobody else has seen it)\n{listed(self.answer_words(self.home[person]))}\n\n" if self.curious else ""
        return f"{a}{known}ATTEMPTS\n{listed(self.attempt_words())}\n\nWHAT ATTEMPTS HAVE CHANGED\n{listed(self.change_words() + self.facts[-12:])}\n\n{mark}{b}"

    def file_of_state(self):
        a, mark, b = super().file_of_state().partition("PUBLIC OFFICES\n")
        rows = "\n".join(self.attempt_words() + self.change_words() + self.facts) or "(none)"
        return f'{a}ATTEMPTS, and what they changed. A law can put money into one that is looking for it: pay to "fund attempt N"\n{rows}\n\n{mark}{b}'

    def workings(self):
        """How the world really works, for nature alone when it answers questions."""
        text = self.rules(next(p for p in self.people() if not self.is_office(p)))
        a, b = text.index("THE PUBLIC works"), text.index("THIS ECONOMY IS YOURS")
        return f"""HOW IT REALLY WORKS TODAY (people know the first part; you know all of it)
{text[a:b].strip()}
How many customers come in a day swings slowly between about {round(5.5 * self.layers * CROWD * self.factor('customers'))} and {round(9.5 * self.layers * CROWD * self.factor('customers'))}, up and down about every 19 days, with a little chance on top. It does not depend on prices, on how many shops there are, on stock or on the day before; who is not served does not come back. It is day {self.day}: the middle of today's range is {round(self.wave() * self.layers * CROWD * self.factor('customers'))}, in five days {round((7.5 + 2 * math.sin((self.day + 5) / 3 + self.seed)) * self.layers * CROWD * self.factor('customers'))}.
Each customer buys one good and has a most they will pay, spread evenly between {money(round(PRICE * self.public / PUBLIC * self.factor('customers_pay')))} and {money(round(DEAREST * self.public / PUBLIC * self.factor('customers_pay')))} now; it moves with what the public holds. Among shops they can afford they choose by price alone, and more likely a cheap one: for every 1.00 cheaper a shop is about twice as likely to be chosen. They do not see how full a shelf is. One who finds the shop sold out tries one more shop that has stock.
A shop can sell goods its firm bought from another; the workshop's limit is only on what it makes. A firm can have only one of each line. Parts and goods do not spoil."""

    def file_of_nature(self, new, asked=()):
        lines = "\n".join(f"{f.name}: {self.kind_of(f)}; {len(f.people)} people; " + ", ".join(
            [f"makes at most {self.most(f, k)} {k} a day at {money(self.cost(f, k))} each" for k in ("parts", "goods") if k in f.lines]) for f in self.open_firms() if f.name not in self.offices)  # fmt: skip
        questions = "\n\n".join(f"QUESTION {n}, by {q['by']} of {q['firm']}:\n{q['text']}" for n, q in enumerate(asked, 1))
        told = "\n".join(self.answer_words())
        sales = "\n".join(f"day {r['day']}: " + ", ".join(f"{n}: {s['asked']} came, {s['sold']} served at {money(s['price'])}" for n, s in r["shops"].items()) for r in self.sales[-3:]) if asked else ""
        texts = "\n\n".join(f"ATTEMPT {n}, by {a['by']} of {a['firm']}, \"{a['title']}\":\n{a['text']}" for n, a in new.items())
        past = "\n".join(self.attempt_words(whole=True, but=new)[-20:]) or "(none)"
        return f"""{self.workings() + chr(10) + chr(10) if asked else ""}{self.state_of_things()}

WHAT EACH FIRM CAN DO
{lines}
A workshop starts with at most {MAKER[0]} goods a day at {money(MAKER[1])} each and one part. In a day about {round(7.5 * self.layers * CROWD * self.factor('customers'))} customers come; each buys one good.

EARLIER ATTEMPTS
{past}

WHAT ATTEMPTS HAVE CHANGED
{chr(10).join(self.change_words() + self.facts) or '(nothing)'}

LAWS IN FORCE: {'; '.join(x['title'] for x in self.laws.values()) or 'none'}
{f"{chr(10)}WHAT YOU ANSWERED BEFORE, in private. Stay consistent with it{chr(10)}{told}{chr(10)}" if told else ""}
{f"SHOPS, LAST DAYS (a customer who finds a shop sold out may go to another){chr(10)}{sales}{chr(10)}{chr(10)}QUESTIONS TO ANSWER{chr(10)}{questions}" if asked else f"NEW ATTEMPTS TO READ{chr(10)}{texts}"}"""

    def schema(self, person):
        out = dict(super().schema(person)["properties"])
        text, number, whole = {"type": "string"}, {"type": "number"}, {"type": "integer"}
        wait = out.pop("wait_turns")
        more = {"attempts": {"type": "array", "items": thing(title=text, text=text)},
                "backing": {"type": "array", "items": thing(attempt=whole, amount=number, from_account={"type": "string", "enum": ["firm", "own"]})}}  # fmt: skip
        if self.curious:
            more["questions"] = {"type": "array", "items": thing(text=text)}
        return thing(**out, **more, wait_turns=wait)


assert not {"attempts", "backing"} & set(MAY)  # officers get them from the schema above, not from the list for offices
