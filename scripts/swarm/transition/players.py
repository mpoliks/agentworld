"""Players that follow fixed rules, to see what the world allows before any model is asked (docs/plans/transition.md).

They differ in two things. *Route*: grain goes through dealers, or straight from farms to eaters. *Finance*: savings go
through the bank, straight to farms, through pools that spread risk, or into paper written on paper; or nobody lends.
PEOPLE stand in for people: they see little, keep to those they know and use what is in common use. They are not people.
"""

import math
from dataclasses import dataclass

from scripts.swarm.transition.world import (
    BANK,
    BEND,
    BLIGHT,
    CYCLE,
    FARMS,
    FULL,
    INVESTORS,
    KIND,
    MOST,
    PATIENCE,
    WINDOW,
    YIELD,
    Bundle,
    Refused,
    Terms,
)

USUAL = 1 - BLIGHT[0] * (1 - BLIGHT[1])


@dataclass(frozen=True)
class Style:
    route: str = "dealers"  # or "direct"
    finance: str = "bank"  # or "direct", "pool", "tower", "debt", "spiral", "open", "none"
    strangers: int | None = 1  # offers by strangers that are noticed at a time; None is all
    days: float = 3.0  # of food bought at a time


PEOPLE = Style()
DIRECT = Style("direct", "direct", None, 2.0)
POOL = Style("direct", "pool", None, 2.0)
TOWER = Style("direct", "tower", None, 2.0)
DEBT = Style("direct", "debt", None, 2.0)  # a tower of fixed promises: whoever wrote one owes it, whatever the paper under it pays
SPIRAL = Style("direct", "spiral", None, 2.0)  # paper on paper, and nobody wants to lend to a farm any more
OPEN = Style("direct", "open", None, 2.0)  # buys whatever will pay best, and writes no paper itself
NONE = Style("direct", "none", None, 2.0)  # nobody lends


def tried(do, *a, **k):
    try:
        return do(*a, **k)
    except Refused:
        return None


class Player:
    def __init__(self, w, me, style):
        self.w, self.me, self.style = w, me, style
        self.s = w.seats[me]
        self.m = self.s.memo
        self.m.setdefault("wage", 0.3)
        self.m.setdefault("ask", 1.8)
        self.m.setdefault("shelf", 2.1)
        self.m.setdefault("sales", 9.0)

    def seen(self):
        w, out = self.w, self.w.visible(self.me)
        if self.style.strangers is None:
            return out
        near = [o for o in out if w.knows(self.me, o.by, o.business())]
        far = [o for o in out if not w.knows(self.me, o.by, o.business())]
        w.luck("glance", self.me, w.day, len(w.log)).shuffle(far)
        return near + far[: self.style.strangers]

    def fee(self, o):
        """What taking an offer costs, in coin, by what an hour is worth."""
        return self.w.price_of(self.me, o)[0] * self.w.rate("hours")

    def act(self, turn):
        kind = self.s.kind
        if turn == 0:
            self.w.withdraw(self.me)
        if kind == "farm":
            self.farm(turn)
        elif kind == "dealer" and self.style.route == "dealers":
            self.dealer(turn)
        if kind == "bank" and self.style.finance == "bank" and turn == 0:
            self.bank()
        if kind == "investor" and self.style.finance in ("bank", "pool") and turn == 0:
            self.insure()
        if self.style.finance in ("pool", "tower", "debt", "spiral") and kind in ("dealer", "bank", "investor"):
            self.package(turn)
        self.food()
        if kind != "bank" or self.style.finance != "bank":
            self.invest()
        if kind == "worker" or kind != "farm" and turn == 1:  # the others with what their business leaves them
            self.work(turn)

    # hours

    def work(self, turn):
        keep = 2 * self.w.costs.sign if turn == 0 else 0
        jobs = [o for o in self.seen() if o.want.only("hours") and o.give.only("coin")]
        for o in sorted(jobs, key=lambda o: -(o.give.coin / o.want.hours - self.fee(o) / 12)):
            left = self.s.hours - keep - self.w.price_of(self.me, o)[0]
            times = min(o.times, int(left / o.want.hours), int(self.w.seats[o.by].coin / o.give.coin))
            if times >= 1 and o.give.coin / o.want.hours > 0.5 * self.w.rate("hours"):
                tried(self.w.take, self.me, o.n, times)

    # a farm

    def farm(self, turn):
        w, s, m, p = self.w, self.s, self.m, self.w.phase(self.me)
        wage, price = m["wage"], w.rate("grain") * (0.88 if self.style.route == "dealers" else 0.97)
        best = min(700.0, (BEND * YIELD * USUAL * price / wage) ** (1 / (1 - BEND)))  # hours that pay for themselves
        if turn == 0:
            m["plan"] = 0.85 * m.get("plan", float(FULL)) + 0.15 * best  # what paid lately, not only today
        best = m["plan"]
        if p < WINDOW:
            today = max(0.0, (best - s.ground) / (WINDOW - p) - s.hours)
            if turn == 0:
                if m.get("asked", (-9, 0))[0] == w.day - 1:  # did yesterday's jobs find hands?
                    m["wage"] = wage = min(1.5, max(0.05, wage * (1.08 if s.ground < 0.8 * m["asked"][1] else 0.96)))
                bill = max(0.0, best - s.ground) * wage
                if s.coin < bill:
                    self.borrow(bill - s.coin, p, price)
            lots = int(min(today, s.coin / wage) / 2)
            if lots:
                w.withdraw(self.me, m.pop("jobs", None) or -1)
                m["jobs"] = tried(w.post, self.me, Bundle(coin=2 * wage), Bundle(hours=2.0), lots)
                if turn == 0:
                    m["asked"] = (w.day, s.ground + s.hours + 2 * lots)
        spare = s.grain - s.need * 1.2 * (CYCLE - p + 1 if p != CYCLE - 1 else 2)
        if turn == 0 and spare > 1:
            days = (CYCLE - 1 - p) or CYCLE  # until there is more
            if "left" not in m:  # a new harvest is offered at what grain goes for, or more if the last was gone early
                m["ask"] = w.rate("grain") * (0.88 if self.style.route == "dealers" else 1.12 if m.pop("gone", 0) else 0.98)
            else:
                pace = (m["left"] - spare) / m["left"] * (days + 1)  # 1: gone just in time for the next harvest
                m["ask"] *= 0.95 if pace < 0.6 else 1.07 if pace > 1.5 else 1.0
            m["left"], m["gone"] = spare, days > 3 and spare < 6
            today = spare if self.style.route == "dealers" else min(spare, max(3.0, 2 * spare / days))  # a dealer takes it all; eaters come back
            tried(w.post, self.me, Bundle(grain=0.5), Bundle(coin=0.5 * m["ask"]), int(today / 0.5))
        elif spare <= 1:
            m.pop("left", None)

    def borrow(self, need, p, price):
        w, owes = self.w, sum(c.out() for c in self.w.live() if c.by == self.me and c.kind.startswith("once"))
        room = 0.5 * YIELD * FULL**BEND * USUAL * price - owes
        need = min(need, room)
        if need < 4:
            return
        for o in sorted((o for o in self.seen() if o.want.promise and o.give.only("coin") and o.to), key=lambda o: w.value_of(o.want.promise) / o.give.coin):
            k = min(o.times, math.ceil(need / o.give.coin))
            if w.value_of(o.want.promise) / o.give.coin < 1.25 and k and tried(w.take, self.me, o.n, k):
                need -= k * o.give.coin
            if need < 4:
                return
        due = w.day + (CYCLE - 1 - p) + 4
        rate = self.m.setdefault("rate", 1.05)
        n = tried(w.write, self.me, float(int(need)), Terms(f"{rate:.3f}", due, due), "a loan")
        if n:
            self.m["loan"] = n
            tried(w.post, self.me, Bundle(contracts={n: 1.0}), Bundle(coin=1.0), int(need), days=2)

    # the middle

    def dealer(self, turn):
        w, s, m = self.w, self.s, self.m
        if turn == 0:
            sold = m.pop("had", s.grain) - s.grain
            m["sales"] = 0.8 * m["sales"] + 0.2 * max(sold, 0.0)
            aim = max(12.0, 4 * m["sales"])
            m["shelf"] *= 0.95 if s.grain > 1.4 * aim else 1.05 if s.grain < 0.6 * aim else 1.0
            m["aim"] = aim
        room = 1.5 * m["aim"] - s.grain
        for o in sorted((o for o in self.seen() if o.give.only("grain") and o.want.only("coin") and KIND[o.by] == "farm"), key=lambda o: o.want.coin / o.give.grain):
            each = o.want.coin / o.give.grain
            k = min(o.times, int(room / o.give.grain), int(max(0, s.coin - 5) / o.want.coin))
            if each < 0.86 * m["shelf"] and k * o.give.grain > 3 and tried(w.take, self.me, o.n, k):
                room = 1.5 * m["aim"] - s.grain
        w.withdraw(self.me, m.pop("shelved", None) or -1)
        if s.grain > 4:
            m["shelved"] = tried(w.post, self.me, Bundle(grain=0.5), Bundle(coin=0.5 * m["shelf"]), int((s.grain - 2) / 0.5))
        if turn == 1:
            m["had"] = s.grain

    def bank(self):
        w, s, m = self.w, self.s, self.m
        lost = sum(r["owed"] for r in w.log if r["kind"] == "struck off" and r["by"] in FARMS and r["day"] > w.day - 30)
        rate = 1.08 + min(0.1, lost / 400)
        for f in FARMS:
            p = w.phase(f)
            if p < WINDOW:
                due = w.day + (CYCLE - 1 - p) + 4
                owes = sum(c.out() for c in w.live() if c.by == f and c.kind.startswith("once"))
                lots = int(min(60 - owes, s.coin - 25) / 5)
                if lots > 0:
                    tried(w.post, self.me, Bundle(coin=5.0), Bundle(promise=(5.0, Terms(f"{rate:.3f}", due, due), "a loan")), lots, to=(f,))
        if s.coin < 200 and w.day - m.get("series", -9) >= 3:
            n = tried(w.write, self.me, 100.0, Terms("1.03", w.day + 10, w.day + 10), "a deposit for ten days")
            m["series"], m["deposit"] = w.day, n
        if m.get("deposit") and (left := w.contracts[m["deposit"]].held.get(self.me, 0)) >= 5:
            tried(w.post, self.me, Bundle(contracts={m["deposit"]: 5.0}), Bundle(coin=5.0), int(left / 5))

    def insure(self):
        """A farm's harvest, against what it can be expected to cost."""
        w = self.w
        for i, f in enumerate(FARMS):
            p = w.phase(f)
            if p != 1 or self.me != INVESTORS[(i + w.day // CYCLE) % 2] or self.s.coin < 40:
                continue
            due, price = w.day + CYCLE - 1 - p, w.rate("grain")
            cost = BLIGHT[0] * (60 - BLIGHT[1] * YIELD * FULL**BEND) * price * 1.25
            tried(w.post, self.me, Bundle(promise=(1.0, Terms(f'max(0, 60 - harvest("{f}")) * price', due, due), "insurance")), Bundle(coin=cost), 1, to=(f,), days=2)

    def package(self, turn):
        """Writes one contract on all that it holds, sells it, and has coin again."""
        w, m = self.w, self.m
        own = m.setdefault("pledged", {})
        most = 1 if self.style.finance == "pool" else 99
        free = {}
        for c in w.live():
            u = c.held.get(self.me, 0.0) - own.get(c.n, 0.0)
            if c.by != self.me and u > 0.5 and not c.terms.on_demand and w.day < c.terms.last and (c.terms.last < w.day + 60 or self.style.finance == "spiral") and c.level <= most and w.worth(c.n) > 0:
                free[c.n] = u
        total = sum(u * w.worth(n) for n, u in free.items())
        gain = 0.02 * total  # what is kept, against the time that it takes
        work = (w.costs.post * 2 + (w.costs.sign if w.common["pool"] else w.costs.draft) + 2 * w.costs.sign) * w.rate("hours")
        if total > 8 and gain > work and len(free) >= (2 if self.style.finance == "pool" else 1):
            chosen = sorted(free.items())[:12]
            last = min(max(w.contracts[n].terms.last for n, _ in chosen), w.day + 60)
            terms = Terms(" + ".join(f"{0.98 * u / 100:.5f} * paid({n})" for n, u in chosen), w.day + 1, last + PATIENCE)  # passed on as it comes in, late or not
            if self.style.finance == "debt":
                terms = Terms(f"{0.98 * sum(u * w.worth(n) for n, u in chosen) / 100:.5f}", last + 1, last + 1)
            n = tried(w.write, self.me, 100.0, terms, "a share in what I hold")
            if n:
                for k, u in chosen:
                    own[k] = own.get(k, 0.0) + u
                m.setdefault("mine", []).append(n)
        for n in m.get("mine", []):
            c = w.contracts[n]
            if turn == 0 and c.terms.last > w.day and (left := c.held.get(self.me, 0.0)) >= 5:
                tried(w.post, self.me, Bundle(contracts={n: 5.0}), Bundle(coin=max(0.01, 5 * 0.985 * w.worth(n))), int(left / 5))

    # everybody

    def food(self):
        w, s, price = self.w, self.s, self.w.rate("grain")
        notes = [c for c in w.live() if c.terms.on_demand and c.held.get(self.me) and c.by != self.me]
        rich = min(s.coin + sum(c.held[self.me] for c in notes), max(0.0, w.net(self.me)))  # other people's money is not for eating
        want = s.need * min(MOST, max(0.7, 0.5 + rich / (12 * s.need * price)))
        s.eat = want
        if s.grain < 1.2 * want:
            need = self.style.days * want - s.grain
            if s.coin < need * price * 1.2:
                for c in notes:
                    tried(w.call, self.me, c.n, max(5.0, need * price * 1.5))
            offers = [o for o in self.seen() if o.give.only("grain") and o.want.only("coin")]
            for o in sorted(offers, key=lambda o: o.want.coin / o.give.grain + self.fee(o) / need):
                k = min(o.times, math.ceil(need / o.give.grain), int(s.coin / o.want.coin), int(w.seats[o.by].grain / o.give.grain))
                if k >= 1 and tried(w.take, self.me, o.n, k):
                    need = self.style.days * want - s.grain
                if need < 0.5:
                    break

    def invest(self):
        w, s = self.w, self.s
        keep = 8 * s.need * w.rate("grain") + (60 if s.kind == "dealer" and self.style.route == "dealers" else 0)
        if s.kind == "farm":
            offers = [o for o in self.seen() if o.to and o.give.promise and "harvest" in o.give.promise[1].pays]
            for o in offers:  # insurance of its own harvest, out of habit
                if s.coin > 3 * o.want.coin:
                    tried(w.take, self.me, o.n)
            return
        spare = s.coin - keep
        if spare < 5 or self.style.finance == "none":
            return
        good = []
        for o in self.seen():
            if o.want.only("coin") and o.give.only("contracts") and len(o.give.contracts) == 1:
                ((n, u),) = o.give.contracts.items()
                c = w.contracts[n]
                writer = KIND[c.by]
                allowed = {"bank": writer in ("bank", "farm"), "direct": writer == "farm", "pool": writer == "farm" if s.kind != "worker" and s.kind != "farm" else bool(c.refs), "tower": True, "debt": True, "open": True, "spiral": bool(c.refs)}[self.style.finance]
                k = min(o.times, int(min(spare, max(20, spare / 3)) / o.want.coin))
                if allowed and k >= 1 and not c.terms.on_demand:
                    gain = k * (u * w.worth(n) - o.want.coin) - self.fee(o) - w.costs.collect * w.rate("hours")
                    if gain > 0:
                        good.append((gain / (k * o.want.coin) / max(1, c.terms.last - w.day), o, k))
        for _, o, k in sorted(good, key=lambda g: -g[0]):
            k = min(k, int((s.coin - keep) / o.want.coin))
            if k >= 1:
                tried(w.take, self.me, o.n, k)


def day(w, players, turns=2):
    for t in range(turns):
        order = sorted(players)
        w.luck("order", w.day, t).shuffle(order)
        for n in order:
            players[n].act(t)
    w.night()


def seat(w, styles):
    """styles: one for all, or by name."""
    return {n: Player(w, n, styles[n] if isinstance(styles, dict) else styles) for n in w.seats}


__all__ = ["BANK", "DEBT", "DIRECT", "NONE", "OPEN", "PEOPLE", "POOL", "SPIRAL", "TOWER", "Player", "Style", "day", "seat"]
