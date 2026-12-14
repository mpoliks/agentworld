"""Experiment cards: a YAML file declaring one experiment.

A card names the environment, the populations to compare (which policy plays
each role), the model backends those policies use, the seeds, and a spending
cap. Paid backends are refused unless the cap is above zero.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DoubleAuctionEnv(_Strict):
    kind: Literal["double_auction"] = "double_auction"
    n_buyers: int = 6
    n_sellers: int = 6
    units_per_trader: int = 3
    value_range: tuple[int, int] = (60, 200)
    cost_range: tuple[int, int] = (1, 140)
    price_range: tuple[int, int] = (1, 200)
    rounds_per_period: int = 30
    periods: int = 3
    improvement_rule: bool = True
    clear_on_trade: bool = True


class PolicySpec(_Strict):
    policy: Literal["zic", "ziu", "markup", "chat", "choice"]
    backend: str | None = None
    framing: Literal["standard", "neutral"] = "standard"
    params: dict = Field(default_factory=dict)


class Population(_Strict):
    name: str
    buyers: PolicySpec
    sellers: PolicySpec


class BackendSpec(_Strict):
    kind: Literal["openai_compat", "jev", "fake_chat", "fake_choice"]
    model: str | None = None
    base_url: str | None = None
    api_key_env: str | None = None
    temperature: float = 0.7
    max_concurrency: int = 4
    price_per_mtok: tuple[float, float] = (0.0, 0.0)
    malformed_rate: float = 0.0

    @property
    def paid(self) -> bool:
        return any(p > 0 for p in self.price_per_mtok)


class Card(_Strict):
    name: str
    description: str = ""
    environment: DoubleAuctionEnv
    populations: list[Population]
    backends: dict[str, BackendSpec] = Field(default_factory=dict)
    seeds: int = 10
    seed_offset: int = 0
    max_usd: float = 0.0

    def digest(self) -> str:
        blob = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]

    def validate_refs(self) -> None:
        for pop in self.populations:
            for spec in (pop.buyers, pop.sellers):
                if spec.policy in ("chat", "choice"):
                    if spec.backend not in self.backends:
                        raise ValueError(f"population {pop.name}: unknown backend {spec.backend!r}")
                    want = "chat" if spec.policy == "chat" else "choice"
                    kind = self.backends[spec.backend].kind
                    have = "choice" if kind in ("jev", "fake_choice") else "chat"
                    if want != have:
                        raise ValueError(f"population {pop.name}: policy {spec.policy} cannot use "
                                         f"{kind} backend {spec.backend!r}")


def load_card(path: str | Path) -> Card:
    card = Card.model_validate(yaml.safe_load(Path(path).read_text()))
    card.validate_refs()
    return card
