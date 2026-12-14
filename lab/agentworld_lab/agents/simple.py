"""Behaviour-free baselines: zero-intelligence and scripted traders.

ZI-C and ZI-U follow Gode & Sunder (1993). ZI-C draws a uniform price that
cannot lose money on the next unit; ZI-U draws over the whole price range.
Markup is a fixed-rule trader that shades its next unit by a fraction and
improves on the book one tick at a time.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from agentworld_lab.market.double_auction import Action


def _side(obs: dict) -> str:
    return "bid" if obs["role"] == "buyer" else "ask"


@dataclass
class ZIC:
    name: str = "zic"
    substrate: str = "zero_intelligence"

    def act(self, obs: dict, rng: np.random.Generator) -> Action:
        u = obs["next_unit"]
        if u is None:
            return Action.pass_()
        if obs["role"] == "buyer":
            return Action("bid", int(rng.integers(obs["price_min"], u + 1)))
        return Action("ask", int(rng.integers(u, obs["price_max"] + 1)))

    def describe(self) -> dict:
        return {"policy": self.name, "substrate": self.substrate}


@dataclass
class ZIU:
    name: str = "ziu"
    substrate: str = "zero_intelligence"

    def act(self, obs: dict, rng: np.random.Generator) -> Action:
        if obs["next_unit"] is None:
            return Action.pass_()
        return Action(_side(obs), int(rng.integers(obs["price_min"], obs["price_max"] + 1)))

    def describe(self) -> dict:
        return {"policy": self.name, "substrate": self.substrate}


@dataclass
class Markup:
    """Ask for `markup` of the unit's value as profit; accept the book when it pays."""

    markup: float = 0.2
    name: str = "markup"
    substrate: str = "scripted"

    def act(self, obs: dict, rng: np.random.Generator) -> Action:
        u = obs["next_unit"]
        if u is None:
            return Action.pass_()
        if obs["role"] == "buyer":
            target = int(u * (1 - self.markup))
            if obs["best_ask"] is not None and obs["best_ask"] <= target:
                return Action("bid", obs["best_ask"])
            best = obs["best_bid"]
            price = target if best is None else min(target, best + 1)
            if best is not None and price <= best:
                return Action.pass_()
            return Action("bid", max(price, obs["price_min"]))
        target = int(np.ceil(u * (1 + self.markup)))
        if obs["best_bid"] is not None and obs["best_bid"] >= target:
            return Action("ask", obs["best_bid"])
        best = obs["best_ask"]
        price = target if best is None else max(target, best - 1)
        if best is not None and price >= best:
            return Action.pass_()
        return Action("ask", min(price, obs["price_max"]))

    def describe(self) -> dict:
        return {"policy": self.name, "substrate": self.substrate, "markup": self.markup}


INSTANT = {"zic": ZIC, "ziu": ZIU, "markup": Markup}
