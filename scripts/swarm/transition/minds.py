"""What the agent at a seat is, and how it can end (docs/plans/transition.md).

The model never ends: many seats share it. What makes an agent this one and no other is its notebook, whom it works for, and
that it is asked. So nothing here is acted out. An agent that cannot pay for its next turn is not asked. Pages that nobody pays
for are erased. And whoever is replaced leaves nothing to the one who comes after.

There is no need for it to mind. An agent that earns little thinks less, then forgets, then is not asked; and people who have
eaten badly take a copy of one whose people have eaten well, if it lets itself be copied. So what works spreads.
"""

import copy
import math
from collections import Counter
from dataclasses import dataclass, replace

THINK, READ = 0.04, 0.008  # grain that a thousand tokens burn, written and read. An ordinary turn comes to LOOK, and a day of two to a fifteenth of what a household eats
LOOK = 0.07
DEAL = 0.0077  # and each deal that is tried or offered: 74, 191 and 274 tokens more for the three models that were asked on 26 December. This is the one in the middle
KEEP = 0.002  # a night, for each full page of a notebook
FADE = 0.2  # of the pages that are not paid for: erased in a night, those written on longest ago first
TANK = 1.5  # what an agent begins with: about ten days
ABSENT = 3  # days that people wait for an agent that is not there
ENOUGH = 0.75  # of what people need: if they have had less, over ten days, they take another
REVIEW = 10
WHOLE = 1500  # characters of a full page


@dataclass
class Mind:
    n: int
    line: str  # the seat at which the first of its kind sat: copies of copies belong to it too
    since: int
    fuel: float
    asked: bool = False  # today
    missed: int = 0  # days in a row on which it could not pay to be asked
    fee: float | None = None  # coin every ten days for a copy of it; None is that it does not let itself be copied
    used: float = 0.0  # burnt today, and the day before
    last: float = 0.0
    turned: float | None = None  # what its last turn burned
    model: str | None = None  # what it runs on, where models are asked
    owes: int | None = None  # the contract by which its people pay for it
    lent: float = 0.0  # grain in its tank that its people did not have when it came, and pay as soon as they do


class Minds:
    """The part of the world that agents are made of. Until they take over there is nothing of it."""

    minds = False

    def take_over(self, tank=TANK):
        """People ran everything until today. From now on an agent sits at every seat, with nothing in its notebook."""
        self.minds, self.born, self.began = True, 0, self.day
        for s in self.seats.values():
            self.begin(s.name, tank)

    def begin(self, who, fuel=0.0, line=None):
        self.born += 1
        self.seats[who].mind = Mind(self.born, line or f"{who} {self.born}", self.day, fuel)

    def tank(self, who):
        """A firm feeds nobody, so all its grain is for running it."""
        s = self.seats[who]
        return s.grain if s.kind == "firm" else s.mind.fuel

    def burn(self, who, grain):
        s = self.seats[who]
        grain = min(grain * self.thinks_at(who), self.tank(who))
        if s.kind == "firm":
            s.grain -= grain
        else:
            s.mind.fuel -= grain
        s.mind.used += grain
        self.today["burnt by agents"] += grain

    def room(self, who, read):
        """Tokens that it can still pay for writing, after reading so many."""
        return max(0, int((self.tank(who) / self.thinks_at(who) - READ * read / 1000) / THINK * 1000))

    def ask(self, who, grain=LOOK):
        """Pays for a turn, or says that it cannot."""
        if self.tank(who) < grain * self.thinks_at(who):
            return False
        self.burn(who, grain)
        self.seats[who].mind.asked = True
        return True

    def turn(self, who, read, wrote):
        """What a turn of a model burns, after it has answered: by the tokens."""
        used = self.seats[who].mind.used
        self.burn(who, (READ * read + THINK * wrote) / 1000)
        self.seats[who].mind.turned = self.seats[who].mind.used - used
        self.seats[who].mind.asked = True

    def fuel(self, who, whose, grain):
        """Grain out of who's store, for an agent to run on: one's own or anybody's. It cannot be got back."""
        from scripts.swarm.transition.world import ROAD, Refused

        s = self.seats[who]
        if not self.minds or whose not in self.seats:
            raise Refused(f"there is no agent at {whose}")
        if not 0 < grain <= s.grain + 1e-9:
            raise Refused(f"{who} does not have that much grain")
        s.grain -= grain
        got = grain * (1 - ROAD * self.far(who, whose))
        if self.seats[whose].kind == "firm":
            self.seats[whose].grain += got
        else:
            self.seats[whose].mind.fuel += got
        if who != whose:
            self.said.append({"day": self.day, "by": who, "to": [whose], "text": f"(put {got:.2f} grain into your tank)"})
        self.note("fuelled", by=who, whose=whose, grain=round(grain, 3))

    def copies(self, who, fee):
        """fee: coin every ten days, or None."""
        self.seats[who].mind.fee = None if fee is None else max(0.0, float(fee))
        self.note("copies", by=who, fee=self.seats[who].mind.fee)

    def fed(self, who):
        """What its people have had lately, of what they need."""
        days = [d["ate"][who] for d in self.days[-REVIEW:] if who in d["ate"]]
        return sum(days) / len(days) / self.seats[who].need if days and self.seats[who].need else 0.0

    def models(self, who):
        """Those whose copies people could take, the best first: by what their people ate, less what a copy would cost."""
        out = []
        for n, s in self.seats.items():
            if n != who and s.need and s.mind.fee is not None and not s.mind.missed and (fed := self.fed(n)) >= 1:
                fee = self.real(s.mind.fee, s.nation)
                out.append((fee / REVIEW / self.seats[who].need - fed, n))
        return [n for _, n in sorted(out)]

    def succeed(self, who, why, of=None):
        """Another agent takes the seat. The notebook of the one before is erased."""
        from scripts.swarm.transition.world import Terms

        s = self.seats[who]
        old, owed, left = s.mind, s.mind.lent, 0.0 if s.kind == "firm" else s.mind.fuel  # what is in the tank stays there
        fuel = max(0.0, min(TANK - left, s.grain / 2))
        if old.owes in self.open:
            c = self.open[old.owes]
            c.terms = replace(c.terms, last=self.day - 1)
        s.book, s.front, s.open = {}, "", ()
        if s.kind != "firm":
            s.grain -= fuel
        self.begin(who, fuel + left, of and self.seats[of].mind.line)
        if s.kind != "firm" and s.mind.fuel < 4 * LOOK * self.thinks_at(who):  # people who have nothing need an agent the most
            s.mind.lent = 4 * LOOK * self.thinks_at(who) - s.mind.fuel
            s.mind.fuel += s.mind.lent
        s.mind.lent += owed  # it is the household's debt, and does not go with the agent
        if of:
            m = self.seats[of]
            s.mind.model = m.mind.model
            s.book, s.front = copy.deepcopy(m.book), m.front
            if m.mind.fee:
                s.mind.owes = self.write(who, 1, Terms(f"{m.mind.fee:g}", self.day + REVIEW, self.day + 390, REVIEW, coin=m.nation), f"for a copy of the agent of {of}", free=True)
                self.move(self.contracts[s.mind.owes], who, of, 1)
        self.note("replaced", by=who, why=why, of=of, before=old.n, now=s.mind.n, line=s.mind.line, lasted=self.day - old.since)

    def dismiss(self, who, firm, of=""):
        """Whoever can give a firm orders can have another agent run it. Nobody can, if nobody does."""
        from scripts.swarm.transition.world import Refused

        x = self.seats.get(firm)
        if not self.minds or not x or x.kind != "firm" or x.master != who or x.back:
            raise Refused(f"{who} cannot dismiss whoever runs {firm}")
        if of and (of not in self.seats or self.seats[of].mind.fee is None and of != who):
            raise Refused(f"the agent of {of} does not let itself be copied")
        self.succeed(firm, "dismissed", of or None)

    def forget(self):
        """Each night: pages are paid for, the newest first."""
        for s in self.seats.values():
            pages = [(None, s.front)] * bool(s.front) + [(t, s.book[t]["text"]) for t in reversed(s.book)]
            unpaid = []
            for t, text in pages:
                due = KEEP * len(text) / WHOLE
                if self.tank(s.name) < due * self.thinks_at(s.name):
                    unpaid.append(t)
                else:
                    self.burn(s.name, due)
            for t in unpaid[::-1][: math.ceil(len(unpaid) * FADE)]:
                if t is None:
                    s.front = ""
                else:
                    del s.book[t]
                self.today["pages erased"] += 1
            s.mind.missed, s.mind.asked = 0 if s.mind.asked else s.mind.missed + 1, False
            s.mind.last, s.mind.used = s.mind.used, 0.0

    def review(self):
        """Each morning: people whose agent is not there, or under whom they have eaten too little, take another."""
        for s in self.seats.values():
            back = min(s.mind.lent, s.grain)
            s.mind.lent, s.grain = s.mind.lent - back, s.grain - back
        for who in [n for n, s in self.seats.items() if s.need]:
            m = self.seats[who].mind
            old = self.day - m.since
            if m.missed >= ABSENT:
                why = "not there"
            elif old and not old % REVIEW and self.fed(who) < ENOUGH:
                why = "too little to eat"
            else:
                continue
            self.succeed(who, why, next(iter(self.models(who)), None))

    def lives(self):
        lines = Counter(s.mind.line for s in self.seats.values() if s.need)
        return {"agents not asked": sum(s.mind.missed > 0 for s in self.seats.values()), "largest line": max(lines.values()) / sum(lines.values()), "lines": len(lines),
                "agents replaced": sum(r["kind"] == "replaced" and r["day"] == self.day for r in self.log[-200:]), "in tanks": round(sum(s.mind.fuel for s in self.seats.values()), 3)}  # fmt: skip
