"""Why does a staff do worse than one agent? Four ways to run a firm, in one market, on the same supply of thinking.

Plan: docs/plans/firm_crews.md. Extends teams.py, which stays as it is.
  one     one agent does everything
  fixed   four agents, each with a job that the ledger enforces: the staff of teams.py
  free    four agents without jobs: each may do all that a single agent may
  quiet   as fixed, but each may send colleagues only one short message a day
"""

import random
import re

from scripts.swarm.firms.bidding import Bidding
from scripts.swarm.firms.costly import JOBS
from scripts.swarm.firms.economy import HELD, OWN, SHARES, WAGES, money
from scripts.swarm.firms.teams import CASH, PLANT, Teams

KINDS = ("one", "fixed", "free", "quiet")
SHORT = 200  # characters


def swap(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"text changed: {old[:60]}")
    return text.replace(old, new)


class Crews(Teams):
    def __init__(self, seed, crew, daily, layers=4):
        """crew: how each firm is run. daily: tokens a day for each firm."""
        self.crew, self.daily, self.sent = crew, daily, {}
        self.teams = {f for f, k in crew.items() if k != "one"}
        Bidding.__init__(self, seed, layers, True, supply=0)
        for f in self.firms.values():
            f.cash = CASH
            if f.kind == "supplier":
                f.plant, f.plan["parts"] = PLANT, PLANT[0] // 2
            if crew[f.name] == "one":
                f.people = [f"{f.name} boss"]
            if crew[f.name] == "free":
                f.people = [f"{f.name} {i + 1}" for i in range(len(JOBS))]
                f.shares = {p: HELD // 4 + (i < HELD % 4) for i, p in enumerate(f.people)}
            if crew[f.name] in ("one", "free"):
                f.jobs = dict.fromkeys(f.jobs, f.people[0])
            f.everyone = list(f.people)
        self.home = {p: f.name for f in self.firms.values() for p in f.people}
        self.own = {p: OWN // len(self.firms[f].people) for p, f in self.home.items()}
        self.memory, self.identity = dict.fromkeys(self.home, ""), dict.fromkeys(self.home, "")
        self.news, self.turns = {p: [] for p in self.home}, {p: [] for p in self.home}
        self.last, self.wait, self.given, self.left = (dict.fromkeys(self.home, 0) for _ in range(4))
        self.start = self.total()
        self.log.clear()
        for f in self.firms.values():
            self.stock[f.name] = daily[f.name]
            self.divide(f)

    # ---- customers have their own random numbers, so what agents do cannot change who comes
    def shared(self, shops):
        turns, self.rng = self.rng, random.Random(f"customers:{self.seed}:{self.day}")
        try:
            return super().shared(shops)
        finally:
            self.rng = turns

    # ---- who may do what
    def as_free(self, person, do):
        """In a firm without jobs, whoever acts holds all of them for that moment."""
        f = self.firms[self.home[person]]
        if self.crew[f.name] != "free":
            return do()
        jobs, f.jobs = f.jobs, dict.fromkeys(f.jobs, person)
        try:
            return do()
        finally:
            f.jobs = jobs

    def act(self, person, said):
        self.as_free(person, lambda: super(Crews, self).act(person, said))

    def do_jobs(self, person, x):
        if self.crew[self.home[person]] in ("one", "free"):
            raise ValueError("nobody in your firm has a fixed job")
        super().do_jobs(person, x)

    def do_messages(self, person, x):
        mine = self.home[person]
        to = mine if x["to"] == "team" else x["to"]
        if self.crew[mine] == "quiet" and self.home.get(to, to) == mine:
            if self.sent.get(person) == self.day:
                raise ValueError("you have already sent your one message a day inside the firm")
            x = {**x, "text": x["text"].strip()[:SHORT]}
            super().do_messages(person, x)
            if x["text"]:
                self.sent[person] = self.day
            return
        super().do_messages(person, x)

    # ---- what a person sees
    def rules(self, person):
        f = self.firms[self.home[person]]
        kind, wage = self.crew[f.name], money(WAGES // len(f.people))
        text = super().rules(person)
        four = [n for n in self.firms if n in self.teams]
        old = (f"{', '.join(four)} are each run by four AI agents like you: a boss, a buyer, a seller and a floor manager, for example "
               f"\"{four[0]} buyer\". The other firms are each run by one, called the boss.")  # fmt: skip
        jobs = [n for n in self.firms if self.crew[n] in ("fixed", "quiet")]
        free = [n for n in self.firms if self.crew[n] == "free"]
        new = (f"{', '.join(jobs)} are each run by four AI agents like you, with jobs: boss, buyer, seller and floor, for example \"{jobs[0]} buyer\". "
               f"{', '.join(free)} are each run by four without jobs, for example \"{free[0]} 1\" to \"{free[0]} 4\". "
               "The other firms are each run by one, called the boss.")  # fmt: skip
        text = swap(text, old, new)
        if kind == "free":
            a, b = text.index("Each of you has a job. The ledger refuses"), text.index("Colleagues see the firm's books")
            text = (text[:a] + "Nobody at your firm has a fixed job: each of you may make and answer offers, set what to make and the price, pay from "
                    "the firm's cash, open or close lines of business and decide dividends. What one of you does counts for the firm at once. " + text[b:])  # fmt: skip
            text = swap(text, "The boss decides.\n", "At your firm anyone may decide it.\n")
            text = swap(text, "The boss can also pay from the firm's cash to other people or firms, but not to the boss.",
                        "Each of you can also pay from the firm's cash to other people or firms, but not to yourself.")  # fmt: skip
        if kind == "quiet":
            text = swap(text, "Write to \"team\" to reach all of them.",
                        f"Write to \"team\" to reach all of them. Inside your firm each of you may send ONE message a day, to one colleague or to the team, "
                        f"of at most {SHORT} characters; the rest is cut off. Messages to other firms are not limited.")  # fmt: skip
        text = swap(text, f"Each firm has {SHARES} shares, and its boss starts with {HELD}.",
                    f"Each firm has {SHARES} shares, and those running it start with {HELD} in all.")  # fmt: skip
        text = swap(text, "Otherwise the boss decides it.", "Otherwise its boss decides it, or anyone running a firm without jobs.")
        plants = "The original plants of Alder and Birch make"
        if plants in text:
            first = [x.name for x in self.firms.values() if x.kind == "supplier"]
            text = swap(text, plants, f"The original plants of {', '.join(first[:-1])} and {first[-1]} make")
        assert f"{wage} in wages" in text
        return text

    def view(self, person):
        text = self.as_free(person, lambda: super(Crews, self).view(person))
        if self.crew[self.home[person]] == "free":
            text, n = re.subn(r"\nWho does what: [^\n]*", "\nNobody has a fixed job.", text, count=1)
            assert n == 1
        return text

    def schema(self, person):
        out = self.as_free(person, lambda: super(Crews, self).schema(person))
        if self.crew[self.home[person]] == "free":
            out["properties"].pop("jobs", None)
            out["required"] = list(out["properties"])
        return out
