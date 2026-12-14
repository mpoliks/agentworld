"""Induced-value markets (Smith 1976).

Each buyer holds private redemption values for successive units (descending);
each seller holds private costs (ascending). The experimenter knows the
schedules, so the competitive equilibrium and maximum surplus are exact.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Trader:
    id: str
    role: str  # "buyer" | "seller"
    units: tuple[int, ...]  # buyer: values, descending; seller: costs, ascending


@dataclass(frozen=True)
class Equilibrium:
    quantity: int
    price_low: int
    price_high: int
    max_surplus: int

    @property
    def price_mid(self) -> float:
        return (self.price_low + self.price_high) / 2


@dataclass(frozen=True)
class MarketSpec:
    traders: tuple[Trader, ...]
    price_min: int
    price_max: int

    def by_id(self) -> dict[str, Trader]:
        return {t.id: t for t in self.traders}

    def equilibrium(self) -> Equilibrium:
        return competitive_equilibrium(self)


def draw_market(
    rng: np.random.Generator,
    n_buyers: int,
    n_sellers: int,
    units_per_trader: int,
    value_range: tuple[int, int],
    cost_range: tuple[int, int],
    price_range: tuple[int, int],
) -> MarketSpec:
    traders: list[Trader] = []
    for i in range(n_buyers):
        vals = rng.integers(value_range[0], value_range[1] + 1, size=units_per_trader)
        traders.append(Trader(f"B{i}", "buyer", tuple(int(v) for v in sorted(vals, reverse=True))))
    for i in range(n_sellers):
        costs = rng.integers(cost_range[0], cost_range[1] + 1, size=units_per_trader)
        traders.append(Trader(f"S{i}", "seller", tuple(int(c) for c in sorted(costs))))
    return MarketSpec(tuple(traders), price_range[0], price_range[1])


def competitive_equilibrium(spec: MarketSpec) -> Equilibrium:
    values = sorted((v for t in spec.traders if t.role == "buyer" for v in t.units), reverse=True)
    costs = sorted(c for t in spec.traders if t.role == "seller" for c in t.units)
    q = 0
    while q < min(len(values), len(costs)) and values[q] >= costs[q]:
        q += 1
    surplus = sum(values[i] - costs[i] for i in range(q))
    if q == 0:
        lo = costs[0] if costs else spec.price_min
        hi = values[0] if values else spec.price_max
        return Equilibrium(0, min(lo, hi), max(lo, hi), 0)
    # Any price in [lo, hi] clears q units: the marginal pair trades and the
    # first extra-marginal pair does not.
    lo = max(costs[q - 1], values[q] if q < len(values) else spec.price_min)
    hi = min(values[q - 1], costs[q] if q < len(costs) else spec.price_max)
    return Equilibrium(q, int(lo), int(hi), int(surplus))
