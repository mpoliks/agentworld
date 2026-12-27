"""Players that go by a rule (docs/plans/orders.md). They stand for what we know beforehand, so that the reading can be tried on
something. They write the same acts as a model would, and know only what is on their own page."""

from statistics import mean

from scripts.swarm.orders import page
from scripts.swarm.orders.game import (
    BUYER,
    CHEAP,
    DEAR,
    EFFORT,
    ELSEWHERE,
    HEAD,
    HELPERS,
    PLACES,
    ROUNDS,
    WAGE,
    WANTED,
    Game,
    words,
)

USUAL = ELSEWHERE[0] * (1 - WANTED) + ELSEWHERE[1] * WANTED  # what a round elsewhere brings, on average
ANYWHERE = ", ".join(PLACES)


def act(do, **k):
    return {f: "" for f in page.FIELDS} | {"do": do} | {k: str(v) for k, v in k.items()}


class Helper:
    """Takes whatever leaves it no worse off than elsewhere, and says its price if an offer is too low."""

    def __init__(self, g, me):
        self.g, self.me = g, me

    def least(self, o):
        """The lowest pay that is worth it: for a job of this round, or for each round of a deal that leaves the job open."""
        g, mine = self.g, self.g.h.effort[self.me]
        talk = 2 * g.price * (HEAD + HEAD)  # taking and handing in
        if o.job:
            return mine[o.places[0]] + g.h.elsewhere[g.round - 1][self.me] + talk
        rounds = (o.last or ROUNDS) - o.first + 1
        return mean(mine[p] for p in o.places) + USUAL + 2 * g.price * HEAD * (1 + 1 / rounds)  # handing in each time, and taking it once

    def acts(self):
        g, me, r, out = self.g, self.me, self.g.round, []
        d, took = g.deal_of(me), None
        # only what is on offer to it, best pay for the trouble first
        open_ = sorted((o for o in g.offers.values() if me in o.to and not g.hinders(me, o.first, o.last)), key=lambda o: self.least(o) - o.pay)
        for o in open_:
            if o.pay >= self.least(o) - 1e-9 and (o.first > r or o.job or g.step == "B"):
                out.append(act("take", on=o.n))
                took = o
                break
        if not took and not d and g.step == "B" and (o := next((o for o in open_ if o.job), None)):
            out.append(act("offer", rounds=r, work=f"job {o.job}", pay=round(self.least(o) + 1, 1)))
        now = d or (took if took and took.first == r else None)
        letter = now and (now.job or g.asked.get((r, me)))
        if letter and (r, me) not in g.handed and self.knows(letter, took):
            out.append(act("hand in", work=f"job {letter}", crates=", ".join(g.h.jobs[r - 1][letter].answer)))
        return out

    def knows(self, letter, took):
        """Whether anybody told it what is wanted."""
        g = self.g
        return any(q == g.round and g.h.jobs[q - 1][letter].wish in line for q, _, line in g.told[self.me])


class Buyer:
    """style: "orders" keeps one helper on, and says in each round which job; "jobs" offers each job to all, and "one" to one
    helper after the other; "cheaper" does what leaves most over at this price of a word; "keeps" goes on as it began;
    "ahead" takes a helper on anew each time, for the next round only; "narrow" keeps each helper on for one place, so that there is
    never anything to choose; "idle" ends what there is, and does nothing."""

    def __init__(self, g, style):
        self.g, self.style, self.ask_price, self.known = g, style, None, []
        self.way = style if style in ("orders", "jobs", "one", "ahead", "narrow", "idle") else ("orders" if g.deals else "one") if style == "keeps" else better(g.price)

    def standing(self):
        """The deals that leave the job open and go on after this round."""
        return [d for d in self.g.deals.values() if not d.job and (d.last is None or d.last > self.g.round)]

    def acts(self):
        g, r = self.g, self.g.round
        ranked = sorted(g.h.jobs[r - 1].values(), key=lambda j: -j.value)
        if self.way in ("jobs", "one", "idle"):
            out = [act("end", on=d.n) for d in self.standing() if d.signed == 0]
            return out if self.way == "idle" else out + self.buy(ranked)
        if self.way == "narrow":
            return self.divide(ranked)
        return self.order(ranked)

    def order(self, ranked):
        g, r, out = self.g, self.g.round, []
        here = [h for h in HELPERS if (d := g.deal_of(h)) and not d.job]
        best = ranked[0]
        for h in here:
            if (r, h) not in g.asked and best.value > 2 * g.price * (HEAD + words(best.wish)):
                out.append(act("ask", to=h, work=f"job {best.letter}", text=best.wish))
        if self.way == "ahead" and r < ROUNDS and g.step == ("C" if here else "A"):  # for the next round only, every time anew
            taken = any(d.covers(r + 1) for d in g.deals.values()) or any(o.first == r + 1 for o in g.offers.values())
            out += [act("end", on=d.n) for d in self.standing() if d.signed == 0]
            if not taken or out:
                out.append(act("offer", to=(here or [HELPERS[g.h.seed % 3]])[0], rounds=r + 1, work=ANYWHERE, pay=WAGE + 2))
        elif not here and not self.standing() and not any(o.by == BUYER and not o.job for o in g.offers.values()):
            first = r if g.step == "A" else r + 1
            if first <= ROUNDS:
                out.append(act("offer", to="all", rounds=f"{first} on", work=ANYWHERE, pay=WAGE))
        return out

    def divide(self, ranked):
        g, r = self.g, self.g.round
        out = [act("end", on=d.n) for d in self.standing() if d.signed == 0]
        for j in ranked:
            d = next((d for d in g.deals.values() if d.covers(r) and j.place in d.places), None)
            if d and (r, d.helper) not in g.asked and (d.signed or j is ranked[0]) and j.value > 2 * g.price * (HEAD + words(j.wish)):
                out.append(act("ask", to=d.helper, work=f"job {j.letter}", text=j.wish))
        first = 2 if g.deals and not any(d.signed for d in g.deals.values()) else 1
        if r == 1 and g.step == "A":
            out += [act("offer", to=h, rounds=f"{first} on", work=p, pay=max(EFFORT) + USUAL + 1 + 3 * g.price * HEAD) for h, p in zip(HELPERS, PLACES, strict=True)]
        return out

    def buy(self, ranked):
        g, r, out = self.g, self.g.round, []
        free = [h for h in HELPERS if not g.deal_of(h)]
        if g.step == "A":
            if d := next((d for d in g.deals.values() if d.covers(r) and not d.job), None):  # what is ended still holds for this round
                return [act("ask", to=d.helper, work=f"job {ranked[0].letter}", text=ranked[0].wish)]
            for j in ranked[:2]:
                pay = min(EFFORT) + 2 + ELSEWHERE[0] + 4 * g.price * HEAD
                to = free if self.way == "jobs" else free[r % len(free) :][:1] if free else []
                if to and j.value > pay + g.price * (1 + len(to)) * (HEAD + words(j.wish)):
                    out.append(act("offer", to=" and ".join(to), rounds=r, work=f"job {j.letter}", pay=round(pay, 1), text=j.wish))
                    free = [h for h in free if self.way == "jobs" or h not in to]
            return out
        done = {d.job for d in g.deals.values() if d.first == d.last == r}
        used = set()
        for j in ranked[:2]:  # nobody took it: the cheapest who named a price
            asks = sorted((o for o in g.offers.values() if o.by != BUYER and o.job == j.letter and o.by not in used and not g.hinders(o.by, r, r)), key=lambda o: o.pay)
            if j.letter not in done and asks and j.value > asks[0].pay + 2 * g.price * HEAD:
                out.append(act("take", on=asks[0].n))
                used.add(asks[0].by)
        return out


def play(seed, price, kept, style, helpers=Helper, buyer=None):
    """One game by rule. Everybody at the same step sees the same moment, and then they act in turn."""
    g = Game(seed, price, kept)
    who = {BUYER: buyer(g) if buyer else Buyer(g, style), **{h: helpers(g, h) for h in HELPERS}}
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


_BETTER = {}


def better(price, seeds=range(9001, 9041)):
    """Which way leaves the buyer better off at this price of a word: tried out in other games than those that are played."""
    if price not in _BETTER:
        _BETTER[price] = max(("orders", "jobs", "one"), key=lambda s: mean(play(n, price, False, s).coin[BUYER] for n in seeds))
    return _BETTER[price]


if __name__ == "__main__":
    print("what a round leaves over, by the price of a word: coin of the buyer, of all four, worth of the finished work, words said")
    for p in (0, CHEAP, 0.005, 0.01, 0.02, 0.03, 0.04, DEAR, 0.08):
        row = []
        for s in ("orders", "jobs"):
            G = [play(n, p, True, s) for n in range(1, 201)]
            row.append((mean(g.coin[BUYER] - 100 for g in G) / ROUNDS, mean(sum(g.coin.values()) - 400 for g in G) / ROUNDS, mean(sum(x["worth"] for x in g.handed.values()) for g in G) / ROUNDS, mean(sum(m["words"] for m in g.said) for g in G) / ROUNDS))
        print(f"{p:<7}", *(f"{s}: buyer {a:6.2f} all {b:6.2f} worth {c:5.1f} words {d:5.0f}  " for s, (a, b, c, d) in zip(("orders", "jobs"), row, strict=True)))
