"""The firm economy in which a fixed supply of thinking is auctioned every night. Exploratory.

Plan: docs/plans/firm_bidding.md. Extends costly.py: thinking has no set price. Each firm holds a stock of tokens, bids
for more, and can sell what it has. Its bid is the average of what its people propose.
"""

import math

from scripts.swarm.firms.costly import MOST_BUDGET, Costly, thing
from scripts.swarm.firms.economy import cents, money

RESCUE = 1  # cents for 1,000: where the bid of a firm that ran dry starts at the lowest
FIRST_TURN = 500  # tokens a person needs before their usual turn is known
ENOUGH = 0.75  # of a usual turn: with less than this left, a person sits out
TOP_PRICE = 5000  # cents for 1,000


class Bidding(Costly):
    least, budgets = 0, True

    def __init__(self, seed, layers=2, staffed=False, supply=20000):
        super().__init__(seed, layers, staffed, pool=True, change=True)
        self.supply, self.auctions = supply, []
        self.stock = dict.fromkeys(self.firms, 2 * supply // len(self.firms))
        self.bids, self.asks = {}, {}  # person: (tokens, cents for 1,000)
        self.turns = {p: [] for p in self.home}
        self.past = {f: [] for f in self.firms}
        self.raised = dict.fromkeys(self.firms, 1.0)
        for f in self.firms.values():
            self.divide(f)

    def usual(self, person):
        took = self.turns[person]
        return round(sum(took) / len(took)) if took else FIRST_TURN

    def able(self, person):
        return self.left[person] >= max(1, ENOUGH * self.usual(person))

    def ready(self):
        return [p for p in self.people() if self.wait[p] <= 0 and self.able(p)]

    def bill(self, tokens):
        return 0  # it was paid for at the auction

    def used(self, person, tokens):
        super().used(person, tokens)
        self.turns[person].append(tokens)
        self.stock[self.home[person]] -= tokens  # a turn that runs over leaves a debt, repaid from the next purchase

    def hand_out(self, f):
        """Nothing yet: the auction comes first."""

    def divide(self, f):
        """The whole stock, in the proportions that the firm's people agreed on."""
        have, want = max(0, self.stock[f.name]), self.agreed(f)
        if not sum(want.values()):
            want = dict.fromkeys(want, 1)
        for p, n in want.items():
            self.given[p] = self.left[p] = have * n // sum(want.values())
        boss = f.jobs["boss"]
        if not any(self.able(p) for p in f.people):  # spread too thin for anyone to act: the boss gets it all
            for p in f.people:
                self.given[p] = self.left[p] = have if p == boss else 0
        self.note("given", firm=f.name, tokens={p: self.given[p] for p in want}, stock=self.stock[f.name])

    # ---- bids
    def act(self, person, said):
        super().act(person, said)
        for key, book in (("bid", self.bids), ("sell", self.asks)):
            items = said.get(key)
            if not isinstance(items, list) or not items:
                continue
            try:
                tokens, price = items[-1]["tokens"], cents(items[-1]["price_per_1000"])
                if isinstance(tokens, bool) or not isinstance(tokens, int) or not 0 <= tokens <= MOST_BUDGET or price > TOP_PRICE:
                    raise ValueError(f"tokens go from 0 to {MOST_BUDGET} and the price from 0 to {money(TOP_PRICE)}")
                book[person] = (tokens, price)
                self.raised[self.home[person]] = 1.0
                self.note("order", firm=self.home[person], by=person, side=key, tokens=tokens, price=price)
            except (ValueError, KeyError, TypeError, OverflowError) as e:
                self.tell(person, f"Refused ({key}): {e}")

    def order(self, f, book):
        """The average of what those working there propose; those who proposed nothing do not count."""
        said = [book[p] for p in f.people if p in book]
        if not said:
            return 0, 0
        tokens = sum(t for t, _ in said)
        price = sum(t * c for t, c in said) / tokens if tokens else 0  # weighted by tokens, so that "0 at 0" is no price
        return round(tokens / len(said)), round(price)

    def auction(self):
        firms = [f for f in self.firms.values() if f.open]
        self.rng.shuffle(firms)
        buyers, sellers = [], [[0, self.supply, None]]
        for f in firms:
            tokens, price = self.order(f, self.bids)
            if self.raised[f.name] > 1:  # nobody there can act: it asks for at least one turn, at a rising price
                boss = f.jobs["boss"]
                tokens = max(tokens, self.usual(boss) - self.stock[f.name])
                price = min(TOP_PRICE, math.ceil(max(price, RESCUE) * self.raised[f.name]))
            if price:
                tokens = min(tokens, f.cash * 1000 // price)
            give, ask = self.order(f, self.asks)
            give = min(give, max(0, self.stock[f.name]))
            if give and tokens and ask <= price:  # nobody trades with themselves
                give, tokens = max(0, give - tokens), max(0, tokens - give)
            if tokens:
                buyers.append([price, tokens, f])
            if give:
                sellers.append([ask, give, f])
        buyers.sort(key=lambda b: -b[0])
        sellers.sort(key=lambda s: s[0])
        got, sold, floor = {}, {}, 0
        i = j = 0
        while i < len(buyers) and j < len(sellers) and buyers[i][0] >= sellers[j][0]:
            n = min(buyers[i][1], sellers[j][1])
            b, s = buyers[i][2].name, sellers[j][2]
            got[b] = got.get(b, 0) + n
            if s:
                sold[s.name] = sold.get(s.name, 0) + n
            floor = max(floor, sellers[j][0])
            buyers[i][1] -= n
            sellers[j][1] -= n
            i += not buyers[i][1]
            j += not sellers[j][1]
        # One price for all: the best bid that was left wanting, or what the dearest seller needed.
        price = max(floor, buyers[i][0] if i < len(buyers) else 0) if got else 0
        paid = {}
        for name, n in got.items():
            paid[name] = min(self.firms[name].cash, n * price // 1000)
            self.firms[name].cash -= paid[name]
            self.stock[name] += n
        earned = {}
        for name, n in sold.items():
            earned[name] = n * price // 1000
            self.firms[name].cash += earned[name]
            self.stock[name] -= n
        self.outside += sum(earned.values()) - sum(paid.values())
        short = sum(b[1] for b in buyers)
        self.auctions.append({"day": self.day, "price": price, "tokens": sum(got.values()), "short": short})
        self.note("auction", price=price, got=got, sold=sold, paid=paid, earned=earned, wanted=short + sum(got.values()))
        for f in firms:
            text = f"Last night's thinking auction closed at {money(price)} for 1,000 tokens."
            if f.name in got:
                text += f" {f.name} bought {got[f.name]} tokens for {money(paid[f.name])}."
            if f.name in sold:
                text += f" {f.name} sold {sold[f.name]} tokens for {money(earned[f.name])}."
            if f.name not in got and f.name not in sold:
                text += f" {f.name} bought nothing."
            self.tell(f.name, text)

    def close(self):
        used = {f: self.meter[f] for f in self.firms}
        super().close()
        self.auction()
        for f in self.firms.values():
            self.past[f.name].append((used[f.name], f.cash))
        for f in self.firms.values():
            if f.open:
                self.share(f)

    def share(self, f):
        self.divide(f)
        if any(self.able(p) for p in f.people):
            self.raised[f.name] = 1.0
        else:  # nobody can act, so the standing bid climbs by itself until the firm can think again
            self.raised[f.name] *= 1.5
            self.note("silent", firm=f.name, raised=self.raised[f.name])

    # ---- what a person sees
    def thinking_rules(self, f, size):
        how = ("You make the firm's bid." if size == 1 else
               f"The people working at {f.name} bid TOGETHER: each of you proposes how many tokens to buy and the most to pay, and the "
               "firm's bid is the average of the proposals. Selling works the same way.")  # fmt: skip
        split = ("" if size == 1 else
                 " You also share the stock out together: each of you proposes tokens a day for every colleague and for yourself, and each "
                 "night the whole stock is divided in the proportions of your average proposal. Someone you leave out counts as 0. If that "
                 "leaves nobody with enough for a turn, the boss gets it all. Talk it over.")  # fmt: skip
        return (f"Thinking is scarce. The whole economy gets {self.supply} new tokens a day, for all firms together. A token is about three "
                "quarters of a word; private thinking counts, and so do messages and notes. A turn usually takes several hundred to five "
                f"thousand. Every night, after the bills, the new tokens are auctioned together with any that firms put up for sale. {how} "
                "The highest bids are served first, and everyone who buys pays the same price: the best bid that was not fully served. "
                "It can be far below your bid. New tokens that nobody buys are lost. "
                "Tokens a firm holds keep until used or sold. A bid or an offer to sell stands every night until you change it, "
                f"and 0 tokens stops it. A firm that has made no bid buys nothing. Money spent on thinking cannot buy stock or new lines.{split} Whoever has "
                "too few left for a turn sits out until the firm has more, and a turn that runs over is repaid from the next purchase. If nobody in a firm can think, "
                "it bids for one more turn, at a price that rises by half each night, until somebody can. \"wait_turns\" lets you sit out the next turns (0 to 6) and "
                "save tokens.")  # fmt: skip

    def thinking_view(self, person, f):
        (n, price), (m, ask) = self.order(f, self.bids), self.order(f, self.asks)
        past = "; ".join(f"day {a['day']}: {money(a['price'])} for 1,000, {a['tokens']} sold, {a['short']} more wanted at lower prices" for a in self.auctions[-4:]) or "none yet"
        today = "; ".join(f"{p}: {max(0, self.left[p])} left of {self.given[p]}" for p in f.people)
        week = self.past[f.name][-4:]
        worth = (f"\nOver the last {len(week) - 1} days {f.name} used {sum(t for t, _ in week[1:])} tokens and its cash went from "
                 f"{money(week[0][1])} to {money(week[-1][1])}.") if len(week) > 1 else ""  # fmt: skip
        full = 3 * sum(self.usual(p) for p in f.people if self.turns[p])
        size = f" At your usual length, three turns a day for {'you' if len(f.people) == 1 else 'everyone'} take about {full} tokens." if full else ""
        plan = "" if len(f.people) == 1 else "\nWanted a day, as proposals stand: " + "; ".join(f"{p}: {t}" for p, t in self.agreed(f).items()) + "."
        return (f"\nThinking: {f.name} holds {self.stock[f.name]} tokens. For today: {today}.{size}{plan}\nStanding bid: {f'{n} tokens at up to {money(price)} for 1,000' if n else 'none'}"
                f". For sale: {f'{m} tokens at {money(ask)} or more' if m else 'none'}.\nPast auctions: {past}.{worth}\n"
                f"Your last turn used {self.last[person]} tokens" + (f"; your turns take {self.usual(person)} on average." if self.turns[person] else "."))  # fmt: skip

    def schema(self, person):
        out = dict(super().schema(person)["properties"])
        if len(self.firms[self.home[person]].everyone) == 1:
            del out["budget"]  # someone alone has the whole stock
        memory = out.pop("memory")
        order = {"type": "array", "items": thing(tokens={"type": "integer"}, price_per_1000={"type": "number"})}
        return thing(**out, bid=order, sell=order, memory=memory)
