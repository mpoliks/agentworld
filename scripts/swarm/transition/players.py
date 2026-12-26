"""Players that follow fixed rules, to see what the world allows before any model is asked (docs/plans/transition.md).

They differ in two things. *Route*: grain goes through dealers, or straight from farms to eaters. *Finance*: savings go
through the bank, straight to farms, through pools that spread risk, or into paper written on paper; or nobody lends.
PEOPLE stand in for people: they see little, keep to those they know and use what is in common use. They are not people.
"""

import math
from dataclasses import dataclass

from scripts.swarm.transition.minds import DEAL, LOOK
from scripts.swarm.transition.world import (
    BANK,
    BEND,
    BLIGHT,
    CYCLE,
    FULL,
    MOST,
    PATIENCE,
    ROAD,
    TERM,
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
    lobby: bool = False  # among nations: writes to the governor, or signs what others wrote, for the rate that suits it
    moves: float = 0.0  # goes where people of its kind eat this many times as well; 0 is never
    hire: str = "firm"  # among nations: keeps people on for forty days, or hires "daily", or whichever takes less time ("cheaper"), or whichever does for as many as it needs, thinking included ("weighs")
    own: str = "self"  # who runs its land: itself, or a firm that an agent runs, as a "tool" that it can take back, or "closed": for good
    grow: int | None = None  # land goes to whoever has the most of it within so many borders
    purse: float = 45.0  # coin for each farm that it means to have before it buys
    living: float = 0.2  # of what is sold: what whoever gives land up lives on
    fixed: bool = False  # or a daily sum, whatever the harvest: then whoever takes the land takes the risk
    thinks: float = 1.0  # what a turn of its agent burns, in ordinary turns
    fee: float | None = 2.0  # coin every ten days for a copy of its agent; None is that it does not let itself be copied


PEOPLE = Style()
DIRECT = Style("direct", "direct", None, 2.0, hire="cheaper")
POOL = Style("direct", "pool", None, 2.0, hire="cheaper")
TOWER = Style("direct", "tower", None, 2.0, hire="cheaper")
DEBT = Style("direct", "debt", None, 2.0, hire="cheaper")  # a tower of fixed promises: whoever wrote one owes it, whatever the paper under it pays
SPIRAL = Style("direct", "spiral", None, 2.0, hire="cheaper")  # paper on paper, and nobody wants to lend to a farm any more
OPEN = Style("direct", "open", None, 2.0, hire="cheaper")  # buys whatever will pay best, and writes no paper itself
NONE = Style("direct", "none", None, 2.0, hire="cheaper")  # nobody lends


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
        self.market = (None, {})
        self.m.setdefault("wage", 0.3)
        self.m.setdefault("ask", 1.8)
        self.m.setdefault("shelf", 2.1)
        self.m.setdefault("sales", 9.0)

    def rate(self, what):
        return self.w.rate(what, self.s.nation)

    @property
    def farms(self):
        return bool(self.w.runs(self.me))

    # among nations: what things cost in one's own coin

    def cost(self, b):
        """What it takes to hand over the coin in a bundle, in one's own."""
        if not b.coin or b.of == self.s.nation:
            return b.coin
        return b.coin * self.changers().get(("sells", b.of), (math.inf, None))[0]

    def gets(self, amount, of):
        """What coin of another nation is good for, in one's own."""
        return amount if of == self.s.nation else amount * self.changers().get(("buys", of), (0.0, None))[0]

    def changers(self):
        """The best that anybody offers for each coin, this minute."""
        w, home = self.w, self.s.nation
        if self.market[0] != (w.day, w.next_offer, len(w.offers)):
            best = {}
            for o in w.coins:
                if o.n not in w.offers or o.by == self.me or not w.open_to(self.me, o) or self.style.strangers is not None and self.s.kind != "bank" and w.far(self.me, o.by) and not w.knows(self.me, o.by, "coin"):
                    continue
                if o.want.of == home and w.all[o.by].purse[o.give.of] >= o.give.coin:
                    k, each = ("sells", o.give.of), o.want.coin / o.give.coin
                    if k not in best or each < best[k][0]:
                        best[k] = (each, o)
                elif o.give.of == home and w.all[o.by].purse[home] >= o.give.coin:
                    k, each = ("buys", o.want.of), o.give.coin / o.want.coin
                    if k not in best or each > best[k][0]:
                        best[k] = (each, o)
            self.market = ((w.day, w.next_offer, len(w.offers)), best)
        return self.market[1]

    def swap(self, side, of, amount):
        """Changes money until amount of the other coin is had, or gone."""
        for _ in range(6):
            left = amount - self.s.purse[of] if side == "sells" else min(amount, self.s.purse[of])
            best = self.changers().get((side, of))
            if left < (1e-9 if side == "sells" else 0.2) or not best:
                break
            o = best[1]
            unit = o.give.coin if side == "sells" else o.want.coin
            k = min(o.times, math.ceil(left / unit) if side == "sells" else int(left / unit), int(self.w.all[o.by].purse[o.give.of] / o.give.coin), int(self.s.purse[o.want.of] / o.want.coin))
            if k < 1 or not tried(self.w.take, self.me, o.n, k):
                break
        return self.s.purse[of] >= amount - 1e-9

    def buy(self, o, k):
        if o.want.coin and o.want.of != self.s.nation and not self.swap("sells", o.want.of, k * o.want.coin):
            return None
        return tried(self.w.take, self.me, o.n, k)

    def tidy(self):
        """Other coin goes to whoever changes it, but for what a bank keeps to change."""
        if self.s.kind != "bank":
            for of in sorted(self.s.purse):
                if of != self.s.nation and self.s.purse[of] > 1:
                    self.swap("buys", of, self.s.purse[of])

    def changes(self):
        """A bank sells and buys other coin, dearer when it has little of it."""
        w, s, home, mid = self.w, self.s, self.s.nation, self.m.setdefault("change", {})
        for of in w.place:
            if of != home:
                q = s.purse[of]
                mid[of] = m = mid.get(of, 1.0) * (1.05 if q < 5 else 1.02 if q < 12 else 0.96 if q > 40 else 0.98 if q > 20 else 1.0)
                if q < 12 and s.coin > 60 and self.changers().get(("sells", of), (math.inf, None))[0] < 1.05 * m:
                    self.swap("sells", of, 25.0)  # from another bank
                    q = s.purse[of]
                elif q > 40 and self.changers().get(("buys", of), (0.0, None))[0] > 0.95 * m:
                    self.swap("buys", of, q - 25)
                    q = s.purse[of]
                if q >= 2:
                    tried(w.post, self.me, Bundle(coin=1.0, of=of), Bundle(coin=1.01 * m), int(q))
                if q < 80 and s.coin > 30:
                    tried(w.post, self.me, Bundle(coin=0.99 * m), Bundle(coin=1.0, of=of), int(min(30, s.coin / 6 / m)))

    def refinance(self):
        """New coin from the governor, when it can be lent on for more."""
        w, s = self.w, self.s
        low = 150 if self.style.finance == "bank" else 60
        lent = self.m.get("yield", 0.05)  # for ten days, on what was last bought
        for o in w.visible(self.me):
            if w.all[o.by].kind == "governor" and o.want.promise and s.coin < low + 100 * (self.style.finance != "bank") and lent > w.base(s.nation) + 0.01:
                tried(w.take, self.me, o.n, min(o.times, math.ceil((low + 100 * (self.style.finance != "bank") - s.coin) / o.give.coin)))

    def staff(self):
        """Keeps on as many as are needed every day, or as many as it is less trouble to keep; the rest come by the day."""
        w, s, m = self.w, self.s, self.m
        if self.style.hire == "daily":
            return
        mine = w.runs(self.me)
        places = list(dict.fromkeys(f.nation for f in mine))
        for place in places:
            there = [f for f in mine if f.nation == place]
            have = sum(u * w.value(k) for k in w.open.values() if k.terms.what == "hours" and k.terms.last > w.day + 1 and (len(places) == 1 or w.all[k.by].nation == place) for u in [k.held.get(self.me, 0.0)] if u)
            own = 10 if s.kind != "firm" and place == places[0] else 0
            gap = 0.85 * (sum(m.get("plans", {}).get(f.name, FULL) for f in there) / w.sowing - own) - have
            pay = self.part(there[0])["wage"]
            if self.style.hire in ("weighs", "cheaper"):
                gap = min(gap, 4 * self.keeps(max(0.0, gap + have) / 4) - have)
            if gap >= 4:
                first, last, step = w.day + 1, w.day + w.bond, min(5, w.bond)  # days between one pay and the next
                tried(w.post, self.me, Bundle(promise=(1.0, Terms(f"{4 * step * pay:.3f}", first + step - 1, last, step), "wages")), Bundle(promise=(1.0, Terms("4", first, last, what="hours"), "work")), int(gap / 4), to=w.of(place))

    def keeps(self, lots):
        """Of so many pairs of hands, how many is it least trouble to keep on, if the others are found anew every day? Each one
        more that is kept on takes more telling than the one before, and each one more by the day takes the same."""
        w = self.w
        hour = self.rate("hours") / self.rate("grain")
        mind = DEAL * self.style.thinks if w.minds and self.style.hire == "weighs" else 0.0

        def trouble(hands, kept):
            """In grain, for a day. What is thought about is a deal, however many hands come by it."""
            deals = math.ceil(hands / 3) if w.costs.each else hands
            return w.hiring(hands, deals, kept) * hour + ((1 + deals) * mind / (w.bond if kept else 1) if hands else 0.0)

        lots = int(lots)
        return min(range(lots + 1), key=lambda k: (trouble(k, True) + trouble(lots - k, False), -k))

    def part(self, f):
        """What it knows about hiring for one field. Who farms several does for each what a small farm does for its one."""
        m, names = self.m, [x.name for x in self.w.runs(self.me)]
        if m.get("home") not in names:
            m["home"] = names[0]
        if f.name == m["home"]:
            return m
        return m.setdefault("parts", {}).setdefault(f.name, {"wage": self.w.rate("hours", f.nation) * self.w.change(f.nation, self.s.nation)})

    def job(self):
        """Work for forty days, if it pays nearly what the day does and there is time for it."""
        w, s = self.w, self.s
        rate = min(self.rate("hours"), self.m.get("pay", 9.9))
        bound = sum(c.units * w.value(c) for c in w.open.values() if c.by == self.me and c.terms.what == "hours" and c.terms.last > w.day)
        free = {"worker": 20, "dealer": 14, "bank": 12, "investor": 6, "farm": 8}.get(s.kind, 0) - bound
        for o in self.seen():
            if o.give.promise and o.want.promise and o.want.promise[1].what == "hours" and free >= 4:
                hours, pay = float(o.want.promise[1].pays), float(o.give.promise[1].pays) / o.give.promise[1].every * w.change(o.give.promise[1].coin or w.all[o.by].nation, s.nation)
                if pay / hours > 0.85 * rate:
                    k = min(o.times, int(free / hours))
                    if k and tried(w.take, self.me, o.n, k):
                        free -= k * hours

    def politics(self):
        """Who owes coin wants it cheap, and who is owed wants it dear."""
        w, me, home = self.w, self.me, self.s.nation
        if (w.day + 1 + list(w.place).index(home)) % TERM:
            return
        owes = sum(c.out() * (c.price or 0) for c in w.live() if c.by == me and c.kind.startswith("once: "))
        owed = sum(c.held.get(me, 0.0) * (c.price or 0) for c in w.live() if c.by != me and c.kind.startswith("once: ")) + 0.3 * self.s.coin
        if abs(owed - owes) < 5:
            return
        ask = max(0.0, w.base(home) + (0.03 if owed > owes else -0.03))
        mine = [x for x in w.letters if x["nation"] == home and x["day"] == w.day and x["ask"] == ask]
        if mine:
            tried(w.sign, me, mine[0]["n"])
        else:
            tried(w.letter, me, home, f"The rate should be {ask:.0%}.", ask)

    def move(self):
        w, s = self.w, self.s
        if w.day % 10 or self.farms or s.kind == "firm" or s.moving or len(w.days) < 20:
            return
        ate = {}
        for n, x in w.seats.items():
            if x.kind == s.kind:
                ate.setdefault(x.nation, []).extend(d["ate"][n] for d in w.days[-20:])
        ate = {k: sum(v) / len(v) for k, v in ate.items()}
        best = max(ate, key=ate.get)
        if best != s.nation and ate[best] > self.style.moves * max(0.2, ate[s.nation]) and w.luck("move", self.me, w.day).random() < 0.25:  # not all at once
            tried(w.leave, self.me, best)

    def offers_work(self, turn):
        """Who has hours over says what they would work for, and asks for less the longer that lasts."""
        w, s, m = self.w, self.s, self.m
        if turn == 0:
            m["pay"] = min(3.0, max(0.03, m.get("pay", self.rate("hours")) * (0.93 if m.get("idle", 0) > 5 else 1.04)))
            if s.hours > 8:
                tried(w.post, self.me, Bundle(hours=2.0), Bundle(coin=2 * m["pay"]), int((s.hours - 5) / 2), to=dict.fromkeys(f.run for f in w.fields.values() if f.nation == s.nation))
        else:
            m["idle"] = s.hours

    def seen(self):
        w, out = self.w, self.w.visible(self.me)
        if w.many:
            out = [o for o in out if o.kind != "coin"]
        if self.style.strangers is None:
            return out
        if w.many and self.s.kind == "dealer":  # it is a merchant's work to know what grain is offered at anywhere, and to weigh what looking into a stranger takes
            return [o for o in out if o.kind == "grain" or w.knows(self.me, o.by, o.kind)]
        near = [o for o in out if w.knows(self.me, o.by, o.kind)]
        far = [o for o in out if not w.knows(self.me, o.by, o.kind)]
        w.luck("glance", self.me, w.day, len(w.log)).shuffle(far)
        return near + far[: self.style.strangers]

    def fee(self, o, times=1):
        """What taking an offer costs, in coin, by what an hour is worth."""
        return self.w.price_of(self.me, o, times)[0] * self.rate("hours")

    # land and who runs it

    def biggest(self, near):
        """Does nobody within so many borders run more land?"""
        w, size = self.w, {}
        for f in w.fields.values():
            size[f.run] = size.get(f.run, 0.0) + w.land(f.name)
        mine = size.get(self.me, 0.0)
        return not any(x > mine or x == mine and n < self.me for n, x in size.items() if n != self.me and w.far(self.me, n) <= near)

    def estate(self):
        """Sells its land, or buys what is sold, or hands it all to an agent. Each only when it owes little."""
        w, s, how = self.w, self.s, self.style
        mine = [f for f in w.runs(self.me) if f.owner == self.me]
        first = how.grow is None or bool(mine) and self.biggest(how.grow)
        if how.grow is not None and self.farms and first:
            for o in sorted((o for o in w.visible(self.me) if o.give.only("land") and o.want.only("promise") and w.far(self.me, o.by) <= how.grow), key=lambda o: (w.far(self.me, o.by), o.n)):
                if s.coin > how.purse * (1 + len(w.runs(self.me))):  # no more than it can pay the hands for
                    tried(w.take, self.me, o.n)
        if not mine:
            return
        for f in mine if not first else ():
            tried(w.post, self.me, Bundle(land={f.name: None}), Bundle(promise=(1.0, self.lives_on([f], f.name), "for the land")), 1)
        owes = sum(c.out() * w.value(c) + sum(c.owed.values()) for c in w.open.values() if c.by == self.me and c.kind.startswith("once"))
        if first and how.own != "self" and s.kind != "firm" and s.coin - owes > 15 and len(mine) >= (1 if how.grow is None else 3):  # who means to grow does so first
            stake = Bundle(coin=s.coin - owes - 10, grain=max(0.0, s.grain - 8), land={f.name: None for f in mine}, contracts={c.n: c.held[self.me] for c in w.open.values() if c.terms.what == "hours" and c.by != self.me and c.held.get(self.me)})
            name = tried(w.found, self.me, stake, "Work the land well, and pay what was promised.", how.own != "closed", promises=[(1.0, self.lives_on(mine), "what the founder lives on")] if how.fixed else ())
            if name and not how.fixed:  # its name is known only now
                n = w.write(name, 1.0, self.lives_on(mine, name), "what the founder lives on", free=True)
                w.move(w.contracts[n], name, self.me, 1.0)
                w.contracts[n].price = w.worth(n)
            if name:
                w.seats[name].memo.update({k: v for k, v in self.m.items() if k in ("wage", "ask", "plan", "plans", "rate", "parts", "home")})

    def lives_on(self, fields, name=None):
        w = self.w
        if not self.style.fixed:
            return Terms(f'{self.style.living} * sales("{name}")', w.day + 1, w.day + 400)
        return Terms(f"{self.style.living * sum(w.usual(f.name) for f in fields) / CYCLE:.3f} * price", w.day + 1, w.day + 400)

    def act(self, turn):
        kind = self.s.kind
        if turn == 0:
            self.w.withdraw(self.me)
        farms = self.farms
        if self.w.many:
            if turn == 0 and (self.style.own != "self" or self.style.grow is not None):
                self.estate()
                farms = self.farms
            if turn == 0 and self.style.moves:
                self.move()
            if turn == 1 and self.style.lobby:
                self.politics()
            self.tidy()
            if kind == "bank" and turn == 0:
                self.changes()
                if self.style.finance != "none":
                    self.refinance()
            if farms and turn == 0:
                self.staff()
            elif not farms and kind != "firm":
                self.job()
        if farms:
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
        if self.w.minds:
            self.runs_on()
        if kind != "bank" or self.style.finance != "bank":
            self.invest()
        if kind == "firm":
            return
        if kind == "worker" or not farms and turn == 1:  # the others with what their business leaves them
            self.work(turn)
        if self.w.many and not farms:
            self.offers_work(turn)

    def runs_on(self):
        """Keeps enough in the tank for ten days, once its people have eaten; and lets itself be copied."""
        w, s, day = self.w, self.s, 2 * LOOK * self.style.thinks
        if s.kind != "firm" and w.tank(self.me) < 5 * day and s.grain > s.need + 0.1:
            tried(w.fuel, self.me, self.me, min(10 * day - w.tank(self.me), s.grain - s.need))
        if s.need and s.mind.fee is None and self.style.fee is not None:
            w.copies(self.me, self.style.fee)

    # hours

    def work(self, turn):
        keep = 2 * self.w.costs.sign * self.w.costs.at("hours") if turn == 0 else 0
        def pay(o):
            return self.gets(o.give.coin, o.give.of) or o.give.grain * self.rate("grain")

        jobs = [o for o in self.seen() if o.want.only("hours") and (o.give.only("coin") and (o.give.of == self.s.nation or not self.w.reach(self.me, o.by)) or o.give.only("grain"))]  # the coin of another nation too, from whoever has land here
        for o in sorted(jobs, key=lambda o: -(pay(o) / o.want.hours - self.fee(o) / 12)):
            left = self.s.hours - keep
            times = min(o.times, int(left / o.want.hours), int(self.w.seats[o.by].purse[o.give.of] / o.give.coin if o.give.coin else self.w.seats[o.by].grain / o.give.grain))
            while times >= 1 and times * o.want.hours + self.w.price_of(self.me, o, times)[0] > left:
                times -= 1
            if times >= 1 and pay(o) / o.want.hours > 0.5 * self.rate("hours"):
                tried(self.w.take, self.me, o.n, times)

    # a farm

    def farm(self, turn):
        w, s, m, mine = self.w, self.s, self.m, self.w.runs(self.me)
        p = max(w.phase(f.name) for f in mine)  # of what is harvested next
        parts, one = {f.name: self.part(f) for f in mine}, len(mine) == 1
        offered = sorted((o for o in self.seen() if o.give.only("hours") and o.want.only("coin")), key=lambda o: self.cost(o.want) / o.give.hours) if w.many else []
        hands = {f.name: [o for o in offered if one or w.all[o.by].nation == f.nation] for f in mine}
        price = self.rate("grain") * (0.88 if self.style.route == "dealers" else 0.97) / (1 + w.base(s.nation))
        if w.many:
            price *= 1 - w.rent  # it does not keep what goes to the owners
        plans = m.setdefault("plans", {})
        for f in mine:  # hours that pay for themselves, and what paid lately, not only today
            d = parts[f.name]
            if hands[f.name]:
                first = hands[f.name][0]
                d["wage"] = min(d["wage"], 1.02 * self.cost(first.want) / first.give.hours)
            best = min(700.0, (BEND * YIELD * w.land(f.name) * USUAL * price * (1 - ROAD * w.apart(f.nation, s.nation)) / d["wage"]) ** (1 / (1 - BEND)))
            if turn == 0:
                plans[f.name] = 0.85 * plans.get(f.name, float(FULL)) + 0.15 * best
        if turn == 0:
            m["plan"] = sum(plans[f.name] for f in mine)
        sown = {f.name: f for f in mine if w.phase(f.name) < w.sowing}
        if sown:
            need = {n: max(0.0, plans.get(n, FULL) - f.ground) / (w.sowing - w.phase(n)) for n, f in sown.items()}
            whole, had = sum(need.values()), s.hours
            share = {n: x / whole if whole else 1 / len(sown) for n, x in need.items()}
            if not one:
                s.sow = need if whole else {}
            if turn == 0:
                bill = 0.0
                for n, f in sown.items():
                    d = parts[n]
                    if d.get("asked", (-9, 0))[0] == w.day - 1:  # did yesterday's jobs find hands?
                        d["wage"] = min(1.5, max(0.05, d["wage"] * (1.08 if f.ground < 0.8 * d["asked"][1] else 0.96)))
                    bill += max(0.0, plans[n] - f.ground) * d["wage"]
                if s.coin < bill:
                    self.borrow(bill - s.coin, max(w.phase(n) for n in sown), price, mine)
            for n, f in sown.items():
                d, today, came = parts[n], max(0.0, need[n] - had * share[n]), 0.0
                for o in hands[n]:
                    each = self.cost(o.want)
                    if each == math.inf or o.n not in w.offers:
                        continue
                    k = min(o.times, int(today / o.give.hours), int(s.coin / each), int(w.seats[o.by].hours / o.give.hours))
                    if each / o.give.hours <= 1.05 * d["wage"] and k * o.give.hours >= 4 and self.buy(o, k):
                        today -= k * o.give.hours
                        came += k * o.give.hours
                lots = int(min(today, s.coin / d["wage"]) / 2)
                if lots:
                    w.withdraw(self.me, d.pop("jobs", None) or -1)
                    d["jobs"] = tried(w.post, self.me, Bundle(coin=2 * d["wage"]), Bundle(hours=2.0), lots, to=None if one else w.of(f.nation))
                    if turn == 0:
                        d["asked"] = (w.day, f.ground + (s.hours if one else had * share[n] + came) + 2 * lots)
            wage = m["wage"]
            if s.kind == "firm" and s.hours < 2 and s.coin < 10 and s.grain > 6:  # no coin and nobody to carry anything: it pays with what is in the store
                tried(w.post, self.me, Bundle(grain=2.2 * wage / self.rate("grain")), Bundle(hours=2.0), int(min(20, (s.grain - 5) / (2.2 * wage / self.rate("grain")))), to=w.of(s.nation))
        spare = s.grain - s.burns * 1.2 * (CYCLE - p + 1 if p != CYCLE - 1 else 2)
        if w.many and spare > 1:
            for o in sorted((o for o in self.seen() if o.give.only("coin") and o.want.only("grain")), key=lambda o: -o.give.coin / o.want.grain):
                k = min(o.times, int(spare / o.want.grain), int(w.seats[o.by].coin / o.give.coin))
                if o.give.coin / o.want.grain > 0.9 * m["ask"] and k * o.want.grain > 2 and tried(w.take, self.me, o.n, k):
                    m["ask"] = max(m["ask"], o.give.coin / o.want.grain)
                    spare -= k * o.want.grain
        if turn == 0 and spare > 1:
            days = (CYCLE - 1 - p) or CYCLE  # until there is more
            if "left" not in m:  # a new harvest is offered at what grain goes for, or more if the last was gone early
                m["ask"] = self.rate("grain") * (0.88 if self.style.route == "dealers" else 1.12 if m.pop("gone", 0) else 0.98)
            else:
                pace = (m["left"] - spare) / m["left"] * (days + 1)  # 1: gone just in time for the next harvest
                m["ask"] *= 0.95 if pace < 0.6 else 1.07 if pace > 1.5 else 1.0
            m["left"], m["gone"] = spare, days > 3 and spare < 6
            today = spare if self.style.route == "dealers" else min(spare, max(3.0, 2 * spare / days))  # a dealer takes it all; eaters come back
            tried(w.post, self.me, Bundle(grain=0.5), Bundle(coin=0.5 * m["ask"]), int(today / 0.5))
        elif spare <= 1:
            m.pop("left", None)

    def borrow(self, need, p, price, fields):
        w, owes = self.w, sum(c.out() for c in self.w.live() if c.by == self.me and c.kind.startswith("once"))
        room = 0.5 * YIELD * sum(w.land(f.name) for f in fields) * FULL**BEND * USUAL * price - owes
        need = min(need, room)
        if need < 4:
            return
        for o in sorted((o for o in self.seen() if o.want.promise and o.give.only("coin") and o.to and o.give.of == self.s.nation), key=lambda o: w.value_of(o.want.promise, self.me) / o.give.coin):
            k = min(o.times, math.ceil(need / o.give.coin))
            if w.value_of(o.want.promise, self.me) / o.give.coin < 1.25 and k and tried(w.take, self.me, o.n, k):
                need -= k * o.give.coin
            if need < 4:
                return
        due = w.day + (CYCLE - 1 - p) + 4
        rate = self.m.setdefault("rate", 1.05) + w.base(self.s.nation)
        n = tried(w.write, self.me, float(int(need)), Terms(f"{rate:.3f}", due, due), "a loan")
        if n:
            self.m["loan"] = n
            tried(w.post, self.me, Bundle(contracts={n: 1.0}), Bundle(coin=1.0), int(need), days=2)

    # the middle

    def grain(self, o):
        """What a unit costs in one's own coin, when it has arrived."""
        return self.cost(o.want) / (o.give.grain * (1 - ROAD * self.w.far(self.me, o.by)))

    def dealer(self, turn):
        w, s, m = self.w, self.s, self.m
        if turn == 0:
            sold = m.pop("had", s.grain) - s.grain
            m["sales"] = 0.8 * m["sales"] + 0.2 * max(sold, 0.0)
            aim = max(12.0, 4 * m["sales"])
            m["shelf"] *= 0.95 if s.grain > 1.4 * aim else 1.05 if s.grain < 0.6 * aim else 1.0
            m["aim"] = aim
        room = 1.5 * m["aim"] - s.grain
        if w.many and s.coin < 50 and w.net(self.me, s.nation) > 0:
            for o in w.visible(self.me):
                if o.want.promise and o.give.only("coin") and o.to == (self.me,) and w.value_of(o.want.promise, self.me) / o.give.coin < 1.25:
                    tried(w.take, self.me, o.n, min(o.times, math.ceil((50 - s.coin) / o.give.coin)))
        if w.many and turn == 0 and room > 3:  # it says what it pays, so that a price is known also when nothing is sold
            each = 0.8 * m["shelf"]
            tried(w.post, self.me, Bundle(coin=0.5 * each), Bundle(grain=0.5), int(min(room, (s.coin - 5) / each) / 0.5), to=w.of(s.nation))
        for o in sorted((o for o in self.seen() if o.give.only("grain") and o.want.only("coin") and (w.all[o.by].kind in ("farm", "firm") or w.far(self.me, o.by))), key=self.grain):
            each = self.grain(o)
            if each >= 0.86 * m["shelf"]:
                break
            k = min(o.times, int(room / o.give.grain), int(max(0, s.coin - 5) / self.cost(o.want)))
            if w.many and k and each + self.fee(o) / (k * o.give.grain) >= 0.9 * m["shelf"]:
                continue
            if k * o.give.grain > 3 and self.buy(o, k):
                room = 1.5 * m["aim"] - s.grain
        w.withdraw(self.me, m.pop("shelved", None) or -1)
        if s.grain > 4:
            m["shelved"] = tried(w.post, self.me, Bundle(grain=0.5), Bundle(coin=0.5 * m["shelf"]), int((s.grain - 2) / 0.5))
        if turn == 1:
            m["had"] = s.grain

    def bank(self):
        w, s, m = self.w, self.s, self.m
        farms = [n for n in w.of(s.nation) if w.runs(n)]
        lost = sum(r["owed"] for r in w.log if r["kind"] == "struck off" and r["by"] in farms and r["day"] > w.day - 30)
        rate = 1.08 + w.base(s.nation) + min(0.1, lost / 400)
        for f in farms + (w.of(s.nation, "dealer") if w.many else []):  # merchants too must pay before they can sell
            p = max((w.phase(x.name) for x in w.runs(f)), default=0)
            if p < w.sowing or w.all[f].kind == "dealer":
                due = w.day + (CYCLE - 1 - p) + 4 if f in farms else w.day + 10
                owes = sum(c.out() for c in w.live() if c.by == f and c.kind.startswith("once"))
                lots = int(min(60 * max(1, len(w.runs(f))) - owes, s.coin - 25) / 5)
                if lots > 0:
                    tried(w.post, self.me, Bundle(coin=5.0), Bundle(promise=(5.0, Terms(f"{rate:.3f}", due, due), "a loan")), lots, to=(f,))
        if s.coin < 200 and w.day - m.get("series", -9) >= 3:
            n = tried(w.write, self.me, 100.0, Terms(f"{1.03 + w.base(s.nation):.4g}", w.day + 10, w.day + 10), "a deposit for ten days")
            m["series"], m["deposit"] = w.day, n
        if m.get("deposit") and (left := w.contracts[m["deposit"]].held.get(self.me, 0)) >= 5:
            tried(w.post, self.me, Bundle(contracts={m["deposit"]: 5.0}), Bundle(coin=5.0), int(left / 5))

    def insure(self):
        """A farm's harvest, against what it can be expected to cost."""
        w = self.w
        investors = w.of(self.s.nation, "investor")
        for i, f in enumerate(f for f, x in w.fields.items() if x.nation == self.s.nation):
            p = w.phase(f)
            if p != 1 or self.me != investors[(i + w.day // CYCLE) % len(investors)] or self.s.coin < 40:
                continue
            due, price = w.day + CYCLE - 1 - p, self.rate("grain")
            cost = BLIGHT[0] * (60 - BLIGHT[1] * YIELD * w.place[self.s.nation].land * FULL**BEND) * price * 1.25
            tried(w.post, self.me, Bundle(promise=(1.0, Terms(f'max(0, 60 - harvest("{f}")) * price', due, due), "insurance")), Bundle(coin=cost), 1, to=(w.fields[f].run,), days=2)

    def package(self, turn):
        """Writes one contract on all that it holds, sells it, and has coin again."""
        w, m = self.w, self.m
        own = m.setdefault("pledged", {})
        most = 1 if self.style.finance == "pool" else 99
        free = {}
        for c in w.live():
            u = c.held.get(self.me, 0.0) - own.get(c.n, 0.0)
            if c.by != self.me and u > 0.5 and not c.terms.on_demand and w.day < c.terms.last and (c.terms.last < w.day + 60 or self.style.finance == "spiral") and c.level <= most and w.worth(c.n) > 0 and c.terms.what == "coin" and c.price:
                free[c.n] = u
        home = self.s.nation
        worth = {n: w.worth(n) * w.change(w.contracts[n].coin, home) for n in free}
        total = sum(u * worth[n] for n, u in free.items())
        gain = 0.02 * total  # what is kept, against the time that it takes
        if total > 8 and len(free) >= (2 if self.style.finance == "pool" else 1):
            chosen = sorted(free.items())[:12]
            last = min(max(w.contracts[n].terms.last for n, _ in chosen), w.day + 60)
            terms = Terms(" + ".join(f"{0.98 * u / 100:.5f} * paid({n})" + ("" if w.contracts[n].coin == home else f' * change("{w.contracts[n].coin}")') for n, u in chosen), w.day + 1, last + PATIENCE)  # passed on as it comes in, late or not
            if self.style.finance == "debt":
                terms = Terms(f"{0.98 * sum(u * worth[n] for n, u in chosen) / 100:.5f}", last + 1, last + 1)
            work = (w.costs.at("paper") * (2 * w.costs.post + 2 * w.costs.sign) + w.writing(terms)[0]) * self.rate("hours")
            n = tried(w.write, self.me, 100.0, terms, "a share in what I hold") if gain > work else None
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
        w, s, price = self.w, self.s, self.rate("grain")
        eats = s.need or s.burns
        notes = [c for c in w.live() if c.terms.on_demand and c.held.get(self.me) and c.by != self.me]
        rich = min(s.coin + sum(c.held[self.me] for c in notes), max(0.0, w.net(self.me, s.nation)))  # other people's money is not for eating
        want = eats * min(MOST, max(0.7, 0.5 + rich / (12 * eats * price))) if s.need else eats
        s.eat = want
        if s.grain < 1.2 * want:
            need = self.style.days * want - s.grain
            if s.coin < need * price * 1.2:
                for c in notes:
                    tried(w.call, self.me, c.n, max(5.0, need * price * 1.5))
            offers = [o for o in self.seen() if o.give.only("grain") and o.want.only("coin")]
            for o in sorted(offers, key=lambda o: self.grain(o) + self.fee(o) / need):
                each = self.cost(o.want)
                if each == math.inf:
                    break
                k = min(o.times, math.ceil(need / o.give.grain), int(s.coin / each), int(w.seats[o.by].grain / o.give.grain))
                if k >= 1 and self.buy(o, k):
                    need = self.style.days * want - s.grain
                if need < 0.5:
                    break

    def invest(self):
        w, s = self.w, self.s
        keep = 8 * s.need * self.rate("grain") + (60 if s.kind == "dealer" and self.style.route == "dealers" else 0)
        if self.farms:
            offers = [o for o in self.seen() if o.to and o.give.promise and "harvest" in o.give.promise[1].pays]
            for o in offers:  # insurance of its own harvest, out of habit
                if s.coin > 3 * o.want.coin:
                    tried(w.take, self.me, o.n)
            if s.kind != "firm":
                return
        if s.kind == "firm":
            keep = 40 + 0.5 * self.m.get("plan", 0.0) * self.m["wage"]
        spare = s.coin - keep
        if spare < 5 or self.style.finance == "none":
            return
        good = []
        for o in self.seen():
            if o.want.only("coin") and o.give.only("contracts") and len(o.give.contracts) == 1:
                ((n, u),) = o.give.contracts.items()
                c = w.contracts[n]
                writer = w.all[c.by].kind
                writer = {"governor": "bank", "firm": "farm"}.get(writer, writer)
                allowed = {"bank": writer in ("bank", "farm"), "direct": writer == "farm", "pool": writer == "farm" if s.kind not in ("worker", "farm", "firm") else bool(c.refs), "tower": True, "debt": True, "open": True, "spiral": bool(c.refs)}[self.style.finance]
                if not allowed or w.worth(n) <= 0 or w.many and w.all[c.by].kind == "governor" and s.kind == "bank":
                    continue
                each = self.cost(o.want)
                k = min(o.times, int(min(spare, max(20, spare / 3)) / each))
                if k >= 1 and not c.terms.on_demand:
                    gain = k * (self.gets(u * w.worth(n), c.coin) - each) - self.fee(o, k) - w.costs.collect * w.costs.at("paper" if c.level > 1 else "credit") * self.rate("hours")
                    if gain > 0:
                        good.append((gain / (k * each) / max(1, c.terms.last - w.day), o, k))
        for _, o, k in sorted(good, key=lambda g: -g[0]):
            k = min(k, int((s.coin - keep) / self.cost(o.want)))
            if k >= 1:
                self.buy(o, k)
        if good:
            self.m["yield"] = 10 * max(g for g, _, _ in good)


class Governor:
    """Sets the rate by a rule. steady: two points for ten days, and half of what prices have risen on top. easy: nothing, and
    it lends and buys much. tight: ten points, and hardly lends. swayed: what those who are heard ask for, by what they have."""

    def __init__(self, w, nation, school="steady"):
        self.w, self.nation, self.school = w, nation, school

    def act(self):
        w = self.w
        if not w.decides(self.nation) or len(w.days) < TERM:
            return
        x = w.figures(self.nation)
        rise = x["now"]["price of grain"] / x["before"]["price of grain"] - 1 if x["before"] else 0.0
        rate, lend, buy = 0.02 + 0.5 * min(0.1, max(-0.04, rise)), 60, 0
        if self.school == "easy":
            rate, lend, buy = 0.0, 400, 30
        elif self.school == "tight":
            rate, lend = 0.1, 20
        elif self.school == "swayed":
            heard = [(y["ask"], h) for y, h in w.hearing(self.nation) if y["ask"] is not None]
            if heard:
                rate = sum(a * h for a, h in heard) / sum(h for _, h in heard)
                lend = 60 if rate >= 0.02 else 200
        w.decree(self.nation, rate, lend, buy, f"I am {self.school}.")


def day(w, players, turns=2, governors=(), fresh=()):
    """fresh: ways of dealing that an agent can have who is nobody's copy; else it deals as the one before."""
    for g in governors:
        g.act()
    w.window()
    for t in range(turns):
        for n in [n for n in players if n not in w.seats]:
            del players[n]
        for n in [n for n in w.seats if n not in players]:  # a firm deals as its founder would
            players[n] = Player(w, n, players[w.seats[n].founder].style)
        order = sorted(players)
        w.luck("order", w.day, t).shuffle(order)
        for n in order:
            if not w.minds or w.ask(n, LOOK * players[n].style.thinks):
                before = w.tries[n]
                players[n].act(t)
                if w.minds and n in w.seats:  # an agent thinks about each deal, whether or not words also take time
                    w.burn(n, DEAL * players[n].style.thinks * (w.tries[n] - before))
    seen = len(w.log)
    w.night()
    if w.minds:
        for r in w.log[seen:]:
            if r["kind"] == "replaced":  # a copy deals as the first of its line did; anybody else as chance has it
                old = players[r["by"]].style
                players[r["by"]] = Player(w, r["by"], players[r["of"]].style if r["of"] else w.luck("new agent", r["now"]).choice(fresh) if fresh else old)


def seat(w, styles):
    """styles: one for all, or by name."""
    return {n: Player(w, n, styles[n] if isinstance(styles, dict) else styles) for n in w.seats}


__all__ = ["BANK", "DEBT", "DIRECT", "NONE", "OPEN", "PEOPLE", "POOL", "SPIRAL", "TOWER", "Governor", "Player", "Style", "day", "seat"]
