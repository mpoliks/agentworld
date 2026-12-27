"""Players that go by a rule (docs/plans/orders.md). They stand for what we know beforehand, so that the reading can be tried on
something. They write the same acts as a model would, and know only what is on their own page."""

from statistics import mean

from scripts.swarm.orders import game, page
from scripts.swarm.orders.game import BUYER, CHEAP, DEAR, HELPERS, PLACES, Game, usual, wage, words

ANYWHERE = ", ".join(PLACES)
TUNED = range(9001, 9041)  # what pays is tried out in these games, which are never played


def act(do, **k):
    return {f: "" for f in page.FIELDS} | {"do": do} | {k: str(v) for k, v in k.items()}


class Helper:
    """Takes whatever leaves it no worse off than elsewhere. If an offer is too low it says its price, but only where it is likely to be the cheapest: nobody has it easier there, or nobody else was asked."""

    def __init__(self, g, me, chat=0):
        self.g, self.me, self.more = g, me, " so" * chat  # chat: words that are not needed

    def least(self, o):
        """The lowest pay that is worth it: for a job of this round, or for each round of a deal that leaves the job open."""
        g, r = self.g, self.g.round
        note = game.HEAD + words(self.more)
        if o.job:
            return g.h.effort[r - 1][self.me][o.places[0]] + g.h.elsewhere[r - 1][self.me] + 4 * g.price * note  # taking it, and handing in
        n = (o.last or game.ROUNDS) - o.first + 1
        return mean(game.EFFORT) + usual() + 2 * g.price * note * (1 + 1 / n)

    def acts(self):
        g, me, r, out = self.g, self.me, self.g.round, []
        d, took = g.deal_of(me), None
        # only what is on offer to it, best pay for the trouble first
        open_ = sorted((o for o in g.offers.values() if me in o.to and not g.hinders(me, o.first, o.last) and not g.late(o)), key=lambda o: self.least(o) - o.pay)
        for o in open_:
            if o.pay >= self.least(o) - 1e-9:
                out.append(act("take", on=o.n, text=self.more))
                took = o
                break
        if not took and not d and g.step == "B" and (o := next((o for o in open_ if o.job and (o.to == (me,) or g.h.effort[r - 1][me][o.places[0]] == min(game.EFFORT))), None)):
            out.append(act("offer", first=r, last=r, work=f"job {o.job}", pay=round(self.least(o) + 1, 1), text=self.more))
        now = d or (took if took and took.first == r else None)
        letter = now and (now.job or g.asked.get((r, me)))
        if letter and (r, me) not in g.handed and self.knows(letter):
            out.append(act("hand in", work=f"job {letter}", crates=", ".join(g.h.jobs[r - 1][letter].answer), text=self.more))
        return out

    def knows(self, letter):
        """Whether anybody told it what is wanted."""
        g = self.g
        return any(q == g.round and g.h.jobs[q - 1][letter].wish in line for q, _, line in g.told[self.me])


class Buyer:
    """style: "orders" keeps one helper on, and says in each round which job; "both" does that, and offers the second job to the others;
    "jobs" offers each job to all, and "one" to one helper after the other; "ahead" takes a helper on anew each time, for the next
    round only; "narrow" keeps each helper on for one place; "cheaper" does what leaves most over at this price of a word; "keeps"
    goes on as it began; "idle" ends what there is, and does nothing. bid: what it adds to the least that a job can cost a helper."""

    def __init__(self, g, style, bid=2.0, chat=0):
        self.g, self.bid, self.more = g, bid, " so" * chat
        if style == "cheaper":
            style, self.bid = better(g.price)
        self.way = ("orders" if g.deals else "jobs") if style == "keeps" else style

    def standing(self):
        """The deals that leave the job open and go on after this round."""
        return [d for d in self.g.deals.values() if not d.job and not d.void() and (d.last is None or d.last > self.g.round)]

    def acts(self):
        g, r = self.g, self.g.round
        ranked = sorted(g.h.jobs[r - 1].values(), key=lambda j: -j.value)
        old = [act("end", on=d.n) for d in self.standing() if d.signed == 0]
        if self.way == "idle":
            return old
        if self.way in ("jobs", "one"):
            return old + self.orders(ranked) + self.buy(ranked)
        if self.way == "narrow":
            return old + self.orders(ranked) + self.hire({h: p for h, p in zip(HELPERS, PLACES, strict=True)})
        if self.way == "ahead":
            return old + self.orders(ranked) + self.anew()
        return self.orders(ranked) + self.hire({"all": ANYWHERE}) + (self.buy(ranked) if self.way == "both" else [])

    def orders(self, ranked):
        """Says to everybody who is there for whatever comes, which job it is to be: the best that nobody does yet."""
        g, r, out = self.g, self.g.round, []
        gone = {d.job for d in g.deals.values() if d.covers(r) and d.job} | {k for (q, _), k in g.asked.items() if q == r}
        for h in HELPERS:
            d = g.deal_of(h)
            if d and not d.job and (r, h) not in g.asked:
                j = next((j for j in ranked if j.place in d.places and j.letter not in gone), None)
                if j and j.value > 2 * g.price * (game.HEAD + words(j.wish) + words(self.more)):
                    out.append(act("ask", to=h, work=f"job {j.letter}", text=self.more))
                    gone.add(j.letter)
        return out

    def hire(self, whom):
        """For whatever comes, from the next round in which it can still say what."""
        g = self.g
        first = g.round if g.step == "A" else g.round + 1
        old = [d for d in g.deals.values() if not d.job and not d.void() and d.covers(first)]
        if self.way == "narrow":
            first, old = max(first, 2 if any(not d.signed for d in g.deals.values()) else 1), [d for d in old if d.signed]
        if old or first > game.ROUNDS or any(o.by == BUYER and not o.job for o in g.offers.values()):
            return []
        return [act("offer", to=h, first=first, last="open", work=p, pay=round(wage(g.price) + 2 * g.price * words(self.more) * 1.5, 1), text=self.more) for h, p in whom.items()]

    def anew(self):
        g, r = self.g, self.g.round
        there = [h for h in HELPERS if (d := g.deal_of(h)) and not d.job]
        if r == game.ROUNDS or g.step != ("C" if there else "A") or any(d.covers(r + 1) and d.signed for d in g.deals.values()) or any(o.first == r + 1 for o in g.offers.values()):
            return []
        return [act("offer", to=(there or [HELPERS[g.h.seed % 3]])[0], first=r + 1, last=r + 1, work=ANYWHERE, pay=round(wage(g.price) + 2 * g.price * (game.HEAD + 2 * words(self.more)), 1), text=self.more)]

    def buy(self, ranked):
        g, r, out = self.g, self.g.round, []
        free = [h for h in HELPERS if not g.deal_of(h)]
        gone = {d.job for d in g.deals.values() if d.covers(r) and d.job} | {k for (q, _), k in g.asked.items() if q == r}
        kept = [d for d in g.deals.values() if d.covers(r) and not d.job]
        left = [j for j in ranked if j.letter not in gone]
        if kept and g.step == "A" and not any(q == r for q, _ in g.asked):
            left = left[len(kept) :]  # the best go to whoever is there
        left = left[: 2 - len(kept)]
        note = game.HEAD + words(self.more)
        if g.step == "A":
            for j in left:
                pay = min(game.EFFORT) + game.ELSEWHERE[0] + 4 * g.price * note + self.bid
                to = free if self.way != "one" else free[r % len(free) :][:1] if free else []
                if to and j.value > pay + g.price * (1 + len(to)) * (note + words(j.wish)):
                    out.append(act("offer", to=" and ".join(to), first=r, last=r, work=f"job {j.letter}", pay=round(pay, 1), text=self.more))
                    free = [h for h in free if self.way != "one" or h not in to]
            return out
        used = set()
        for j in left:  # nobody took it: the cheapest who named a price
            asks = sorted((o for o in g.offers.values() if o.by != BUYER and o.job == j.letter and o.by not in used and not g.hinders(o.by, r, r)), key=lambda o: o.pay)
            if asks and j.value > asks[0].pay + 2 * g.price * note:
                out.append(act("take", on=asks[0].n, text=self.more))
                used.add(asks[0].by)
        return out


def play(seed, price, kept, style, helpers=Helper, buyer=None, bid=2.0, chat=0):
    """One game by rule. Everybody at the same step sees the same moment, and then they act in turn."""
    g = Game(seed, price, kept)
    who = {BUYER: buyer(g) if buyer else Buyer(g, style, bid, chat), **{h: helpers(g, h, chat) for h in HELPERS}}
    while not g.over:
        looking = [x for x in g.line() if g.looks(x)]
        want = {x: who[x].acts() for x in looking}
        g.fresh -= set(looking)
        for x in looking:
            late = False  # somebody else was faster, and what was to come after that cannot be done
            for a in want[x]:
                came = page.act(g, x, a)
                late |= "does not stand any more" in came
                if came.startswith("refused") and not late:
                    raise AssertionError(f"{style}, round {g.round}{g.step}, {x}: {a} -> {came}")
        g.on()
    return g


FIRMS, SPOT = ("orders", "both"), ("jobs", "one")
BIDS = (0.0, 2.0, 4.0, 6.0, 9.0)
_BETTER = {}


def left(price, style, bid=2.0, chat=0, seeds=TUNED, kept=False):
    """What a round leaves for the buyer."""
    return mean(play(n, price, kept, style, bid=bid, chat=chat).coin[BUYER] - game.START for n in seeds) / game.ROUNDS


def best(price, styles, chat=0, seeds=None):
    """(style, bid) that leaves most for the buyer at this price of a word: tried out in other games than those that are played."""
    return max(((s, b) for s in styles for b in (BIDS if s != "orders" else BIDS[:1])), key=lambda x: left(price, *x, chat, seeds or TUNED))


def better(price):
    if price not in _BETTER:
        _BETTER[price] = best(price, FIRMS + SPOT)
    return _BETTER[price]


def table(prices, chat=0, seeds=range(1, 201)):
    for p in prices:
        f, s = best(p, FIRMS, chat), best(p, SPOT, chat)
        a, b = left(p, *f, chat, seeds), left(p, *s, chat, seeds)
        print(f"{p:<7} {chat:2} words more | with somebody kept on {a:6.2f} {f} | job by job {b:6.2f} {s} | difference {a - b:+.2f}")


if __name__ == "__main__":
    print("what a round leaves for the buyer, for the best way of each kind")
    table((CHEAP, 0.01, 0.02, 0.03, 0.04, DEAR, 0.08))
    table((CHEAP, DEAR), 15)
