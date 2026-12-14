"""Policy interface.

A policy maps an observation (a JSON-serialisable dict) to an Action.
Instant policies (zero-intelligence, scripted) decide in-process. Model
policies build a request for a model backend; the runner gathers those requests
across all agents and runs in a round and sends them to the backend together.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np

from agentworld_lab.market.double_auction import Action


class InstantPolicy(Protocol):
    name: str
    substrate: str

    def act(self, obs: dict, rng: np.random.Generator) -> Action: ...

    def describe(self) -> dict: ...
