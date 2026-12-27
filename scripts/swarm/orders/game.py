"""One buyer, three helpers, eight rounds (docs/plans/orders.md).

Only the buyer sees what customers want. Only the helpers see what is there to work with. So nothing is done unless they talk,
and talking costs both sides. A deal says for which rounds it holds, and what work it is for: one job that is named in it, or
places, and then the buyer says in each round which job it is to be. Coin only moves through Game.move, so that what somebody
is told and what they have cannot come apart.
"""

import random
import re
from collections import defaultdict
from dataclasses import dataclass, field

ROUNDS = 8
BUYER, HELPERS = "Quill", ("Moss", "Reed", "Fern")
EVERYBODY = (BUYER, *HELPERS)
PLACES = ("loft", "yard", "cellar")
JOBS = {k: p for p, two in zip(PLACES, ("AB", "CD", "EF"), strict=True) for k in two}  # two in each place: so whoever is there for a place can still be told what to do
HEAD = 25  # words that every message counts as, on top of its own: somebody has to turn to it
START = 100.0
# Coin is about what a minute of a person's work is worth. A word takes a person some three and a half seconds, to write or to
# read and think over. A model needs about a hundredth of that.
DEAR, CHEAP = 0.06, 0.0006
WORTH = ((34, 44), (9, 15), (3, 7), (3, 7), (2, 5), (2, 5))  # what the jobs of a round pay, from the best on
QUIET, QUIETER = 1 / 6, 0.5  # some rounds are quiet: then all pay half of that
EFFORT = (5, 8, 11)  # what a job costs a helper: new in each round, and in each place one of the three has it easiest
ELSEWHERE, WANTED = (4, 8), 1 / 3  # what a helper earns elsewhere in a round without a deal; and how often it is the higher
SPARE = 1.0  # so much better off than elsewhere, on average, is a helper under the deal that some games begin with
COLOURS = ("red", "blue", "green", "white")


def usual():
    """What a round elsewhere brings, on average."""
    return ELSEWHERE[0] * (1 - WANTED) + ELSEWHERE[1] * WANTED


def wage(price):
    """What the first deal pays. It leaves the helper the same at every price of a word: or a deal that was fair while words were dear would be too dear once they are cheap. price: of a word under that deal, since handing in is said under it."""
    return round(sum(EFFORT) / 3 + usual() + 2 * HEAD * price + SPARE, 1)


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Crate:
    name: str
    colour: str
    weight: int


@dataclass(frozen=True)
class Job:
    letter: str
    place: str
    wish: str
    answer: tuple
    value: int


@dataclass
class Offer:
    n: int
    by: str
    to: tuple
    first: int
    last: int | None  # None: until one of the two ends it
    job: str | None  # a letter: this very job. None: the buyer says in each round which
    places: tuple
    pay: float
    text: str
    made: int


@dataclass
class Deal:
    n: int
    helper: str
    first: int
    last: int | None
    job: str | None
    places: tuple
    pay: float
    signed: int  # the round in which it was agreed on; 0: before the first

    def covers(self, r):
        return self.first <= r and (self.last is None or r <= self.last)

    def void(self):
        return self.last is not None and self.last < self.first

    def meets(self, first, last):
        return (last is None or self.first <= last) and (self.last is None or first <= self.last)


def wish(rng, crates):
    """What a customer wants, in words, and the only right list."""
    while True:
        a, b = rng.sample(COLOURS, 2)
        w = rng.choice(range(20, 90, 5))
        heavy = rng.random() < 0.5
        first, order = ("heaviest", "heaviest first") if heavy else ("lightest", "lightest first")
        kind = rng.randrange(3)
        if kind == 0:
            text, fits, k = f"the three {first} crates that are not {a}, {order}", [c for c in crates if c.colour != a], 3
        elif kind == 1:
            text, fits, k = f"the two {first} crates that are {a} or {b}, {order}", [c for c in crates if c.colour in (a, b)], 2
        else:
            text, fits, k = f"every crate that is not {a} and weighs {'more' if heavy else 'less'} than {w} kilos, {order}", [c for c in crates if c.colour != a and (c.weight > w if heavy else c.weight < w)], None
        fits = sorted(fits, key=lambda c: c.weight, reverse=heavy)
        if k and len(fits) > k or not k and 2 <= len(fits) <= 4:
            return text, tuple(c.name for c in fits[:k])


@dataclass
class History:
    """What comes from outside. It is the same whatever words cost and however the game begins."""

    seed: int
    sheds: list = field(default_factory=list)
    jobs: list = field(default_factory=list)
    elsewhere: list = field(default_factory=list)

    def __post_init__(self):
        rng = random.Random(f"orders {self.seed}")
        self.effort = []  # for each round: helper, place, coin
        self.kept = HELPERS[self.seed % 3]  # who has a deal already, where somebody does
        for _ in range(ROUNDS):
            sheds, jobs = {}, {}
            who, cost = rng.sample(HELPERS, 3), rng.sample(EFFORT, 3)
            self.effort.append({h: {p: cost[(who.index(h) + i) % 3] for i, p in enumerate(PLACES)} for h in HELPERS})
            worth = [rng.randint(*x) for x in WORTH]
            if rng.random() < QUIET:
                worth = [max(2, round(x * QUIETER)) for x in worth]
            rng.shuffle(worth)
            for place in PLACES:
                sheds[place] = tuple(Crate(f"{place[0].upper()}{i + 1}", rng.choice(COLOURS), w) for i, w in enumerate(rng.sample(range(11, 99), 7)))
            for (letter, place), value in zip(JOBS.items(), worth, strict=True):
                one = wish(rng, sheds[place])
                while any(one[1] == j.answer for j in jobs.values()):
                    one = wish(rng, sheds[place])
                jobs[letter] = Job(letter, place, *one, value)
            self.sheds.append(sheds)
            self.jobs.append(jobs)
            self.elsewhere.append({h: ELSEWHERE[rng.random() < WANTED] for h in HELPERS})


def words(text):
    return len(str(text).split())


def span(first, last):
    return f"round {first}" if last == first else f"from round {first} until one of you ends it" if last is None else f"rounds {first} to {last}"


class Game:
    def __init__(self, seed, price, kept, inside=None):
        """price: of a word. inside: of a word between the buyer and a helper who has been there since an earlier round, where that has a price of its own (docs/plans/two_prices.md)."""
        self.h, self.price, self.round, self.step = History(seed), price, 1, "A"
        self.two, self.inside = inside is not None, price if inside is None else inside
        self.coin, self.book = dict.fromkeys(EVERYBODY, START), []
        self.offers, self.deals, self.next, self.gone = {}, {}, 1, {}  # gone: what became of an offer
        self.asked, self.handed = {}, {}  # (round, helper): the job; what was handed in
        self.heard = set()  # (round, job, helper): who was told what the customer wants
        self.told = defaultdict(list)  # who: [(round, step, line)], all that ever reached them
        self.fresh = set()  # to whom something came since they last looked
        self.said = []  # every message, with what it was for: this is what we measure
        if kept:
            self.deals[1] = Deal(1, self.h.kept, 1, None, None, PLACES, wage(self.inside), 0)
            self.next = 2

    # coin and words

    def move(self, who, amount, why):
        self.coin[who] += amount
        self.book.append((self.round, self.step, who, round(amount, 6), why))

    def close(self, a, b):
        """Whether two work together: the buyer, and a helper whose deal for places was made in an earlier round. Not one of this round: or taking somebody on for a single round would be a way round what dealing costs."""
        d = self.deal_of(b if a == BUYER else a) if BUYER in (a, b) else None
        return bool(d and not d.job and d.signed < self.round)

    def rate(self, a, b):
        """What a word between two costs in this round."""
        return self.inside if self.close(a, b) else self.price

    def message(self, by, to, line, text, what, about=None, job=None):
        """Whatever one says to others. It takes the time of whoever writes it and of each who gets it, and the writer pays for all
        of it: or somebody could waste the time of others for nothing. If the buyer names a job, what the customer wants goes with
        it, unless they have heard it: a job of which nobody knows what it is cannot be done."""
        wish = self.h.jobs[self.round - 1][job].wish if job and by == BUYER and any((self.round, job, x) not in self.heard for x in to) else ""
        self.heard |= {(self.round, job, x) for x in to if wish}
        n = (HEAD + words(wish) + words(text)) * (1 + len(to))
        rates = [self.rate(by, x) for x in to]  # for whoever writes it counts the higher one, if it goes to several
        self.paid = n * rates[0] if len(set(rates)) == 1 else n / (1 + len(to)) * (max(rates) + sum(rates))
        line += f" The customer wants {wish}." if wish else ""
        quoted = f' "{str(text).strip()}"' if str(text).strip() else ""
        self.move(by, -self.paid, "words")
        for x in to:
            self.told[x].append((self.round, self.step, line + quoted))
            self.fresh.add(x)
        self.said.append({"round": self.round, "step": self.step, "by": by, "to": list(to), "what": what, "words": n, "about": about, "text": str(text).strip(), "coin": self.paid, "close": all(self.close(by, x) for x in to)})
        return n

    # what can be done

    def deal_of(self, helper, r=None):
        r = r or self.round
        return next((d for d in self.deals.values() if d.helper == helper and d.covers(r)), None)

    def hinders(self, helper, first, last):
        """Why a helper could not take on a deal for these rounds."""
        if d := next((d for d in self.deals.values() if d.helper == helper and not d.void() and d.meets(first, last) and (d.last is None or d.last >= self.round)), None):
            return f"deal {d.n} between {BUYER} and {helper} already holds then ({span(d.first, d.last)})"
        return None

    def late(self, o):
        """Why an offer that stands cannot be taken any more in this round."""
        return f"{BUYER} does not look again in this round, and could not say which job" if o.first == self.round and self.step == "D" and not o.job else None

    def offer(self, by, to, first, last, job, places, pay, text=""):
        r = self.round
        to = tuple(to) if by == BUYER else (BUYER,)
        if not to:
            raise Refused(f"say to whom: {', '.join(HELPERS)}, or all")
        if first < r or last is not None and last < first:
            raise Refused(f"it is round {r} now, so a deal can begin in round {r} or later, and end in the same round or after it")
        if first > ROUNDS or last is not None and last > ROUNDS:
            raise Refused(f"round {ROUNDS} is the last")
        if job and (first, last) != (r, r):
            raise Refused(f"which job {job} is in a later round is not known yet. A deal can name job {job} for round {r}, or places for any rounds")
        if not pay >= 0:
            raise Refused("say how much coin is paid for each round")
        if by != BUYER and self.step == "D" and first == r:
            raise Refused(f"{BUYER} does not look again in this round")
        if by == BUYER and self.step == "C" and first == r and not job:
            raise Refused(f"you do not look again in round {r} after they have answered, so you could not say which job. Name a job for round {r}, or let the deal begin in round {r + 1}")
        o = Offer(self.next, by, to, first, last, job, (JOBS[job],) if job else tuple(places), float(pay), str(text).strip(), r)
        self.next += 1
        self.offers[o.n] = o
        n = self.message(by, to, f"{by} made you offer {o.n}: {self.terms(o)}.", text, "offer", o.n, job)
        why = [w for h in (to if by == BUYER else (by,)) if (w := self.hinders(h, first, last))]
        return f"offer {o.n} is made to {' and '.join(to)}: {self.terms(o)}. {self.cost(n)}" + "".join(f" It cannot be taken as things are: {w}." for w in why)

    def terms(self, o):
        work = f"job {o.job} ({JOBS[o.job]})" if o.job else f"work in the {' or '.join(o.places)}, and {BUYER} says in each round which job there"
        return f"{span(o.first, o.last)}, {work}, for {o.pay:g} coin a round"

    def cost(self, n):
        return f"That cost you {self.paid:.2f} coin, for {n} words in all."

    def take(self, who, n, text=""):
        o = self.offers.get(n)
        if n in self.gone and who in self.gone[n][0]:
            raise Refused(f"offer {n} does not stand any more: {self.gone[n][1]}")
        if not o or who not in o.to:
            raise Refused(f"there is no offer {n} to you")
        helper = who if o.by == BUYER else o.by
        if why := self.hinders(helper, o.first, o.last):
            raise Refused(why)
        if why := self.late(o):
            raise Refused(why)
        del self.offers[n]
        self.gone[n] = o.to, f"{who} took it"
        d = self.deals[n] = Deal(n, helper, o.first, o.last, o.job, o.places, o.pay, self.round)
        k = self.message(who, (o.by,), f"{who} took your offer {n}.", text, "take", n, o.job)
        return f"offer {n} is now deal {n}, {BUYER} and {helper}: {self.terms(d)}. {self.cost(k)}"

    def ask(self, helper, letter, text=""):
        """The buyer says which job it is to be, under a deal that left it open."""
        d = self.deal_of(helper)
        if not d:
            raise Refused(f"no deal with {helper} holds in this round")
        if JOBS[letter] not in d.places or d.job and d.job != letter:
            raise Refused(f"deal {d.n} is for {f'job {d.job}' if d.job else 'work in the ' + ' or '.join(d.places)}, not for job {letter}")
        if (self.round, helper) in self.handed:
            raise Refused(f"{helper} has handed in a job in this round already")
        if not d.job:
            self.asked[self.round, helper] = letter
        n = self.message(BUYER, (helper,), f"{BUYER} asks you to do job {letter} ({JOBS[letter]}) in this round, under deal {d.n}.", text, "ask", d.n, letter)
        return f"{helper} is asked for job {letter} in round {self.round}. {self.cost(n)}"

    def tell(self, by, to, text):
        to = tuple(x for x in to if x != by)
        if not to or not words(text):
            raise Refused("say to whom, and what")
        n = self.message(by, to, f"{by} says:", text, "tell")
        return f"told {' and '.join(to)}. {self.cost(n)}"

    def hand_in(self, helper, letter, crates, text=""):
        d, r = self.deal_of(helper), self.round
        if not d:
            raise Refused("no deal of yours holds in this round")
        if (r, helper) in self.handed:
            raise Refused("you have handed in a job in this round already")
        due = d.job or self.asked.get((r, helper))
        if not due:
            raise Refused(f"{BUYER} has not asked for a job under deal {d.n} in this round")
        if due != letter:
            raise Refused(f"deal {d.n} is for job {due} in this round")
        if not crates:
            raise Refused("say which crates, in order")
        job = self.h.jobs[r - 1][letter]
        first = not any(k[0] == r and x["job"] == letter and x["right"] for k, x in self.handed.items())
        right = tuple(crates) == job.answer
        self.handed[r, helper] = {"job": letter, "crates": tuple(crates), "right": right, "worth": job.value if right and first else 0, "deal": d.n}
        self.move(helper, -self.h.effort[r - 1][helper][job.place], "effort")
        n = self.message(helper, (BUYER,), f"{helper} handed in job {letter} under deal {d.n}: {', '.join(crates)}.", text, "hand in", d.n)
        if right and first:
            self.move(BUYER, job.value, "customer")
        self.told[BUYER].append((r, self.step, f"The customer of job {letter} " + (f"took it and paid you {job.value} coin." if right and first else "had it already, and pays nothing more." if right else "did not take it: these are not the right crates in the right order.")))
        return f"job {letter} is handed in: {', '.join(crates)}. The work cost you {self.h.effort[r - 1][helper][job.place]} coin of effort. {self.cost(n)}"

    def withdraw(self, who, n):
        o = self.offers.get(n)
        if not o or o.by != who:
            raise Refused(f"you have no offer {n} that still stands")
        del self.offers[n]
        self.gone[n] = o.to, f"{who} took it back"
        k = self.message(who, o.to, f"{who} took back offer {n}.", "", "withdraw", n)
        return f"offer {n} is taken back. {self.cost(k)}"

    def end(self, who, n, text=""):
        d = self.deals.get(n)
        if not d or who not in (BUYER, d.helper) or d.void() or d.last is not None and d.last < self.round:
            raise Refused(f"you have no deal {n} that still holds")
        if d.last == self.round:
            raise Refused(f"deal {n} ends with this round anyway")
        if d.first > self.round:
            d.last = d.first - 1  # it was made, and covers nothing
            how = "it does not begin"
        else:
            d.last = self.round
            how = f"it holds for the last time in round {d.last}"
        k = self.message(who, (d.helper if who == BUYER else BUYER,), f"{who} ended deal {n}: {how}.", text, "end", n)
        return f"deal {n} is ended: {how}. {self.cost(k)}"

    # time

    def looks(self, who):
        """Whether somebody is asked at this step. The buyer looks first, then every helper; then the buyer once more, and last those helpers to whom anything came, or who still owe a job."""
        if self.step in "AB":
            return (who == BUYER) == (self.step == "A")
        return (who == BUYER) == (self.step == "C") and (who in self.fresh or (self.hanging() if who == BUYER else self.owes(who)))

    def owes(self, helper):
        """Whether a helper has a job to do in this round, and has not handed it in."""
        d = self.deal_of(helper)
        return bool(d and (d.job or self.asked.get((self.round, helper))) and (self.round, helper) not in self.handed)

    def line(self):
        """In which order those who look at the same time act: another helper is the first in each round."""
        k = (self.h.seed + self.round) % 3
        return BUYER, *HELPERS[k:], *HELPERS[:k]

    def hanging(self):
        """Whether something that the buyer began in this round has not come to anything."""
        return any(o.by == BUYER for o in self.offers.values()) or any(map(self.owes, HELPERS))

    def on(self):
        """Goes to the next step, and closes the round after the last one."""
        if self.step != "D":
            self.step = "ABCD"["ABCD".index(self.step) + 1]
            return
        r = self.round
        for h in HELPERS:
            d = self.deal_of(h)
            if not d:
                x = self.h.elsewhere[r - 1][h]
                self.move(h, x, "elsewhere")
                self.told[h].append((r, "E", f"You had no deal in round {r}, and earned {x} coin elsewhere."))
                continue
            due, done = d.job or self.asked.get((r, h)), (r, h) in self.handed
            if done or not due:
                self.move(BUYER, -d.pay, f"deal {d.n}")
                self.move(h, d.pay, f"deal {d.n}")
                self.told[h].append((r, "E", f"{BUYER} paid you {d.pay:g} coin for round {r}, under deal {d.n}."))
                self.told[BUYER].append((r, "E", f"You paid {h} {d.pay:g} coin for round {r}, under deal {d.n}" + ("." if done else ", though you had asked for nothing.")))
            else:
                self.told[h].append((r, "E", f"You did not hand in job {due}, so deal {d.n} paid you nothing for round {r}."))
                self.told[BUYER].append((r, "E", f"{h} did not hand in job {due}, so you paid nothing for round {r} under deal {d.n}."))
        self.round, self.step = r + 1, "A"
        self.gone |= {n: (o.to, f"its first round, {o.first}, is over") for n, o in self.offers.items() if o.first <= r}
        self.offers = {n: o for n, o in self.offers.items() if o.first > r}
        self.fresh.clear()

    @property
    def over(self):
        return self.round > ROUNDS


# what somebody writes, and what it means. One reading, for models, scripts and tests alike.


def number(x, what):
    m = re.fullmatch(rf"\s*(?:{what})?\s*#?(\d+)\s*\.?\s*", str(x), re.IGNORECASE)
    if not m:
        raise Refused(f"say which {what}, by its number")
    return int(m[1])


def rounds(first, last, now, job=None):
    """(first, last): numbers, or None if it goes on until one of the two ends it. A job of this round needs neither."""
    a, b = (re.sub(r"\brounds?\b", " ", str(x).lower()).strip(" .") for x in (first, last))
    if job and not a:
        a = str(now)
    if not re.fullmatch(r"\d+", a):
        raise Refused(f'say in "first" with which round it begins, as a number: it is round {now} now')
    if job and not b or b == "same":
        b = a
    if re.fullmatch(r"\d+", b):
        return int(a), int(b)
    if re.fullmatch(r"(it (is|stays) )?open|(open,? )?until .*\bend(s|ed)\b.*", b):
        return int(a), None
    raise Refused('say in "last" with which round it ends, as a number, or "open" if it goes on until one of you ends it')


def letter(x):
    m = re.fullmatch(r"\s*(?:job)?\s*([A-F])\s*(?:\(\w+\))?\s*", str(x), re.IGNORECASE)
    if not m:
        raise Refused("say which job, from A to F")
    return m[1].upper()


def work(x):
    """(job, places): one of the two."""
    s = str(x).lower()
    there = tuple(p for p in PLACES if re.search(rf"\b{p}\b", s))
    named = re.findall(r"\bjobs?\s+([a-f])\b", s) or re.findall(r"^\s*([a-f])\s*$", s)
    if len(named) == 1 and all(p == JOBS[named[0].upper()] for p in there):
        return named[0].upper(), ()
    if there and not named:
        return None, there
    raise Refused('say the work as one job, such as "job B", or as places, such as "loft" or "loft, yard, cellar"')


def people(x, me):
    s = str(x)
    if re.fullmatch(r"\s*(all|everybody|everyone)\s*", s, re.IGNORECASE):
        return tuple(h for h in (HELPERS if me == BUYER else EVERYBODY) if h != me)
    found = tuple(n for n in EVERYBODY if re.search(rf"\b{n}\b", s, re.IGNORECASE) and n != me)
    if re.sub(rf"\b({'|'.join(EVERYBODY)}|and)\b|[\s,]", "", s, flags=re.IGNORECASE):
        raise Refused(f"say names out of {', '.join(n for n in EVERYBODY if n != me)}, or all")
    return found


def coin(x):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*(?:coins?)?(?:\s*(?:a|per|each) round)?\s*", str(x))
    if not m:
        raise Refused("say the pay as a number of coin for each round")
    return float(m[1])


def act(g, me, a):
    """Does one thing, and says what came of it."""
    a = {k: a.get(k) or "" for k in ("do", "to", "first", "last", "work", "pay", "on", "crates", "text")}
    do, text = str(a["do"]).strip().lower(), a["text"]
    try:
        if do == "offer":
            to = people(a["to"], me)
            if me != BUYER and any(x != BUYER for x in to) and to != people("all", me):
                raise Refused(f"a deal is always between {BUYER} and one of you")
            job, places = work(a["work"])
            return g.offer(me, to, *rounds(a["first"], a["last"], g.round, job), job, places, coin(a["pay"]), text)
        if do == "take":
            return g.take(me, number(a["on"], "offer"), text)
        if do == "withdraw":
            return g.withdraw(me, number(a["on"], "offer"))
        if do == "end":
            return g.end(me, number(a["on"], "deal"), text)
        if do == "tell":
            return g.tell(me, people(a["to"], me), text)
        if do == "ask" and me == BUYER:
            to = people(a["to"], me)
            if len(to) != 1:
                raise Refused("say which one of the three you ask")
            return g.ask(to[0], letter(a["work"]), text)
        if do == "hand in" and me != BUYER:
            return g.hand_in(me, letter(a["work"]), tuple(x.upper() for x in re.findall(r"\b[LYC][1-7]\b", str(a["crates"]).upper())), text)
        raise Refused(f"there is no such thing to do for {me}")
    except Refused as e:
        g.fresh.add(me)  # so that a slip of the pen can be mended in the same round, where there is another look
        return f"refused: {e}"
