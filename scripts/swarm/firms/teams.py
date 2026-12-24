"""One agent or a staff of four, side by side in one economy, on the same supply of thinking.

Plan: docs/plans/firm_teams.md. Extends bidding.py without its auction: every firm is handed the same number of tokens
a day as its rival, which runs on the same model. The rival firms of each kind are identical at the start.
"""

from scripts.swarm.firms.bidding import Bidding
from scripts.swarm.firms.economy import OWN, WAGES, money

PLANT = (20, 150)  # the two original parts plants: most a day, cost of one in cents
CASH = 24000  # cents a firm starts with


class Teams(Bidding):
    times = ("morning", "noon", "afternoon", "evening")

    def __init__(self, seed, teams, daily):
        """teams: names of the firms run by four people. daily: tokens a day for each firm."""
        self.teams, self.daily = set(teams), daily
        super().__init__(seed, 2, True, supply=0)
        for f in self.firms.values():
            f.cash = CASH
            if f.kind == "supplier":
                f.plant, f.plan["parts"] = PLANT, PLANT[0] // 2
            if f.name not in self.teams:
                boss = f"{f.name} boss"
                f.people, f.everyone, f.jobs = [boss], [boss], dict.fromkeys(f.jobs, boss)
        gone = [p for p, f in self.home.items() if p not in self.firms[f].everyone]
        for book in (self.home, self.own, self.memory, self.identity, self.news, self.last, self.wait, self.given, self.left, self.turns):
            for p in gone:
                del book[p]
        for p, f in self.home.items():
            self.own[p] = OWN // len(self.firms[f].everyone)
        self.start = self.total()
        self.log.clear()
        for f in self.firms.values():
            for p in f.people:
                self.left[p] = 0
            self.stock[f.name] = daily[f.name]
            self.divide(f)

    def able(self, person):
        return self.left[person] > 0 if not self.turns[person] else super().able(person)

    def divide(self, f):
        """The new tokens, in the proportions that the firm's people agreed on. What someone has left stays theirs."""
        new, want = self.daily[f.name], self.agreed(f)
        if not sum(want.values()):
            want = dict.fromkeys(want, 1)
        for p, n in want.items():
            self.given[p] = new * n // sum(want.values())
        self.given[f.jobs["boss"]] += new - sum(self.given[p] for p in f.people)  # what rounding left over
        for p in f.people:
            self.left[p] += self.given[p]
        self.note("given", firm=f.name, tokens={p: self.given[p] for p in want}, stock=self.stock[f.name])

    def auction(self):
        """No auction: each firm gets its own supply. What it has left keeps."""
        for f in self.firms.values():
            if f.open:
                self.stock[f.name] += self.daily[f.name]

    def do_staff(self, person, x):
        raise ValueError("nobody can be sent home")

    # ---- what a person sees
    def thinking_rules(self, f, size):
        split = ("" if size == 1 else
                 f" The people working at {f.name} share it out TOGETHER: each of you proposes tokens a day for every colleague and for "
                 "yourself, and each night the new tokens are divided in the proportions of your average proposal. What someone does not use "
                 "stays theirs. Someone you leave out counts as 0; an empty list keeps your last proposal.")  # fmt: skip
        return (f"Thinking is limited. {f.name} gets {self.daily[f.name]} new tokens a day, however many people work there; that is enough for "
                "about four usual turns. A token is about three quarters of a word; private thinking counts, and so do messages and notes. "
                f"Thinking costs no money, cannot be traded, and keeps until used.{split} Whoever has too few left for a turn sits out until "
                "there is more, and a turn that runs over is taken from what comes next. \"wait_turns\" lets you sit out the next turns (0 to 6) "
                "and save tokens.")  # fmt: skip

    def rules(self, person):
        text, size = super().rules(person), len(self.firms[self.home[person]].everyone)

        def put(old, new):
            nonlocal text
            if text.count(old) != 1:
                raise RuntimeError(f"rule text changed: {old[:50]}")
            text = text.replace(old, new)

        four = [f for f in self.firms if f in self.teams]
        mix = (f"{', '.join(four)} are each run by four AI agents like you: a boss, a buyer, a seller and a floor manager, for example "
               f"\"{four[0]} buyer\". The other firms are each run by one, called the boss.") if four else ""  # fmt: skip
        if size == 1:
            put('Every firm is run by one AI agent like you, called its boss, for example "Elm boss".', mix)
        else:
            put("A firm has up to four AI agents like you, each with a job. The ledger refuses", f"{mix}\nEach of you has a job. The ledger refuses")
            put(f"The boss may move any job but their own, and may send people home or call them back. Someone at home gets no wage of "
                f"{money(WAGES // size)}, takes no turns and costs no thinking, and the boss holds their job. Colleagues",
                "The boss may move any job but their own. Colleagues")  # fmt: skip
            put("dividends, lines of business, who works, and who holds", "dividends, lines of business, and who holds")
        put("A DAY has three turns: morning, midday and evening.", f"A DAY has four turns: {', '.join(self.times[:-1])} and {self.times[-1]}.")
        if "parts" not in self.firms[self.home[person]].lines:
            put("Most make at most 10 or 20 a day, at 2.00 to 3.00 each.",
                f"The original plants of Alder and Birch make at most {PLANT[0]} a day, at {money(PLANT[1])} each.")  # fmt: skip
        return text

    def thinking_view(self, person, f):
        today = "; ".join(f"{p}: {self.left[p]}" for p in f.people)
        plan = "" if len(f.people) == 1 else "\nProposed shares, on average: " + "; ".join(f"{p}: {t}" for p, t in self.agreed(f).items()) + "."
        return (f"\nThinking: {f.name} holds {self.stock[f.name]} tokens and gets {self.daily[f.name]} more tonight. Left now: {today}.{plan}\n"
                f"Your last turn used {self.last[person]} tokens" + (f"; your turns take {self.usual(person)} on average." if self.turns[person] else "."))  # fmt: skip

    def schema(self, person):
        out = super().schema(person)
        for k in ("bid", "sell", "staff"):
            out["properties"].pop(k, None)
        out["required"] = list(out["properties"])
        return out
