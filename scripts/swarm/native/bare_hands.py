"""The world with free words in which bare hands get less energy out of the ground, and in which nothing counts how many are there.

One who gathered energy by hand all day lived from it and laid by more than five a day, for good, and needed neither a machine nor anybody else. Now hands get
no more of it than unused hands always did, however practised they are. It is so for every pair of hands and every piece of work alike: alone or among fifty makes no difference. What a machine helps those near it depends on its
matter and on what it is, and no longer on how many stand around it. The plan: docs/plans/bare_hands.md
"""

from collections import Counter

from scripts.swarm.native.anything import DIG, FULL, HELPS
from scripts.swarm.native.free_words import FreeWords
from scripts.swarm.native.sandbox import BODY, REACH, WORKS, E, Sandbox, coin, dist
from scripts.swarm.native.shared import Shared

BY_HAND = 0.6  # what part of the most hands get of energy; it is what unused hands always got, and practised ones got all
TRADE = "My trade is gathering energy: my hands are practised in it."


class Bare:
    """What is different in the ground and in the machines; to be put before a world whose ground hangs together."""

    by_hand, helping = BY_HAND, WORKS  # the second: with how much work a machine helps in a day for each 24 of its matter

    def __init__(self, *a, **k):
        self.helped = Counter()  # with how many pieces of work each machine has helped today
        super().__init__(*a, **k)
        for p in self.people.values():
            p.memory = p.memory.replace(TRADE, "I have lived from gathering energy. Hands do not get better at that.")

    def reaches(self, p, s):
        store, part = super().reaches(p, s)
        return store, min(part, self.by_hand) if p.kind == "being" and s["what"] == E else part

    # ------------------------------------------------------------------ machines that help whoever is near
    def help(self, p, kind):
        """The best thing it holds, or a machine near by that has not yet given all its help for the day. Who comes first is helped first; how many there are is nothing to it."""
        best, d = Sandbox.help(self, p, kind)
        if kind in HELPS:
            for z in self.programs.values():
                if z.gone or z.carrier or z is p or not z.does.get(kind) or dist(z.at, p.at) > REACH or self.helped[z.name, self.day] >= self.helping * z.strength():
                    continue
                amount = min(100, round(100 * z.power(kind)))
                if amount > best:
                    best, d = amount, z.name
        return best, d

    def machines(self):
        return {z.name for z in self.programs.values()}

    def helps(self, d, n):
        """A machine has helped with n pieces of work; True if d is a machine."""
        if d not in self.machines():
            return False
        self.helped = Counter({k: v for k, v in self.helped.items() if k[1] == self.day})
        self.helped[d, self.day] += n
        return True

    def wear(self, p, d):
        if not self.helps(d, 1 if p.kind == "being" else self.helping):
            super().wear(p, d)

    def cost(self, p, kind, n):
        """To keep somebody awake for a day is as much help as three pieces of work. What a way takes less of is counted with the way."""
        amount, d = self.help(p, kind) if kind in ("live", "move") else (0, None)
        if d not in self.machines():
            return super().cost(p, kind, n)
        if kind == "live":
            self.helps(d, self.helping)
        return max(1, round(n * 100 / (100 + amount)))

    def with_help(self, p, kind, act, x):
        d, before = self.help(p, kind)[1], p.works
        said = act(p, x)
        self.helps(d, before - p.works)
        return said

    def do_move(self, p, x):
        return self.with_help(p, "move", super().do_move, x)

    def do_build(self, p, x):
        return self.with_help(p, "build", super().do_build, x)

    # ------------------------------------------------------------------ what is told
    def rules(self):
        text = super().rules()
        for old, new in (
            (f"gives {coin(FULL)} for a piece of work in practised hands;", f"gives {coin(FULL)} of matter for a piece of work in practised hands, or {coin(round(FULL * self.by_hand))} energy in any hands;"),
            (f"Hands get better at what they do often, up to {round(1 / self.raw, 1):g} times what unused hands get, and forget it bit by bit.", f"Hands get better at what they do often, up to {round(1 / self.raw, 1):g} times what unused hands get, and forget it bit by bit; only at gathering energy they do not."),
            (f"or {coin(FULL * DIG)} of matter at a full place.", f"or {coin(FULL * DIG)} of matter or energy at a full place on the ground."),
            ("What helps those who are near helps them without being asked.", f"What helps those who are near helps them without being asked, and whoever comes first: with {WORKS} pieces of work a day for each {coin(BODY)} of matter in it. To keep one being awake for a day, or to make one place grow back, counts as {WORKS}."),
        ):
            assert text.count(old) == 1, old
            text = text.replace(old, new)
        return text

    def view(self, name):
        """What its hands get is told in amounts: a part of the most would mean one thing for matter and another for energy."""
        p, text = self.people[name], super().view(name)
        a = text.index("Of what can be gathered in one piece of work, your hands get ")
        b = text.index("\n", a)
        used = {t: self.hands(p, t) for t, n in sorted((getattr(p, "habit", None) or {}).items()) if n >= 0.5 and t in self.matter}
        energy = self.reaches(p, {"what": E})[1]
        now = [f"{coin(FULL * energy)} energy", *(f"{coin(FULL * n)} {t}" for t, n in used.items()), f"{coin(FULL * self.raw)} of any {'other ' if used else ''}matter"]
        return f"{text[:a]}For one piece of work at a full place your hands get {', '.join(now)}.{text[b:]}"


class BareGround(Bare, Shared):
    """For the free check: the same ground and machines, without what is said and written."""


class BareHands(Bare, FreeWords):
    """For models."""
