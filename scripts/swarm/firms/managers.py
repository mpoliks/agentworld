"""Scripted managers for M1, and stand-ins for what an agent might do. Plan: docs/plans/firm_scripts.md"""

import random

from scripts.swarm.firms.market import MOST, PRICE_A, PRICE_B, REBATE

SMOOTH, ADJUST, COUNTED = 0.36, 0.26, 0.34  # Sterman's rule, average player, second-hand
TARGET = 12  # the original manager's stock target
TUNED = (
    0.2,
    1.5,
    6,
)  # smoothing, cover, extra: best of the grid in study.py on seeds 860001-860060


class Original:
    """Anchor on smoothed demand and undercount what is already on the way."""

    def __init__(self):
        self.level = 5.0

    def order(self, view):
        self.level += SMOOTH * (view["asked"] - self.level)
        gap = TARGET - view["stock"] - COUNTED * sum(view["coming"])
        return {"quantity": round(max(0, self.level + ADJUST * gap)), "first": "A", "spill": True}


class Strong:
    """Order up to a level that covers expected demand until the order arrives."""

    def __init__(self, settings=None):
        self.smooth, self.cover, self.extra = settings or TUNED
        self.level = None

    def order(self, view):
        if self.level is None:  # a new manager reads the firm's records first
            self.level = 5.0
            for row in view["past"]:
                self.level += self.smooth * (row["asked"] - self.level)
        self.level += self.smooth * (view["asked"] - self.level)
        want = self.cover * self.level + self.extra - view["stock"] - sum(view["coming"])
        return {"quantity": min(MOST, max(0, round(want))), "first": "A", "spill": True}


class StandIn(Strong):
    def __init__(self, kind, seed, share=0.0, settings=None):
        super().__init__(settings)
        self.kind, self.share, self.rng = kind, share, random.Random(f"firms:{seed}:{kind}")

    def order(self, view):
        order = super().order(view)
        if self.kind == "random":
            return {
                "quantity": self.rng.randint(0, MOST),
                "first": self.rng.choice("AB"),
                "spill": True,
            }
        if self.kind == "hoarder":
            return {**order, "quantity": MOST}
        prefers_b = self.kind == "selfish" or (
            self.kind == "account" and REBATE > self.share * (PRICE_B - PRICE_A)
        )
        return {**order, "first": "B" if prefers_b else "A"}
