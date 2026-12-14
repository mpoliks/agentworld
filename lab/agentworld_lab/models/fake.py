"""Offline stand-in backends for tests and dry runs.

They exercise the full model path (prompting, parsing, logging, costing)
without a model: the fake chat model answers like a ZI-C trader in JSON and
can be told to emit malformed output at a set rate; the fake choice model puts
uniform probability on every option that would not lose money.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np

from agentworld_lab.models.base import ChatRequest, ChoiceRequest, ModelResponse, Price


@dataclass
class FakeChatBackend:
    name: str = "fake_chat"
    malformed_rate: float = 0.0
    price: Price = field(default_factory=Price)
    kind: str = "chat"
    model: str = "fake-zic"

    def complete_many(self, requests: list[ChatRequest]) -> list[ModelResponse]:
        out = []
        for r in requests:
            rng = np.random.default_rng(r.seed)
            obs = r.meta["obs"]
            vocab = r.meta["vocab"]
            u = obs["next_unit"]
            if rng.random() < self.malformed_rate:
                text = "I think I will bid around " + str(u)
            elif obs["role"] == "buyer":
                text = json.dumps({"action": vocab["bid"],
                                   "price": int(rng.integers(obs["price_min"], u + 1)),
                                   "reason": "random price at or below value"})
            else:
                text = json.dumps({"action": vocab["ask"],
                                   "price": int(rng.integers(u, obs["price_max"] + 1)),
                                   "reason": "random price at or above cost"})
            it, ot = (len(r.system) + len(r.user)) // 4, len(text) // 4
            out.append(ModelResponse(r.key, True, text=text, reasoning=None, input_tokens=it,
                                     output_tokens=ot, model=self.model,
                                     usd=self.price.usd(it, ot)))
        return out

    def describe(self) -> dict:
        return {"backend": self.name, "kind": "fake_chat", "model": self.model,
                "malformed_rate": self.malformed_rate}


@dataclass
class FakeChoiceBackend:
    name: str = "fake_choice"
    price: Price = field(default_factory=Price)
    kind: str = "choice"
    model: str = "fake-choice"

    def complete_many(self, requests: list[ChoiceRequest]) -> list[ModelResponse]:
        out = []
        for r in requests:
            ok = r.meta.get("non_losing") or list(r.options)
            p = {o: (1 / len(ok) if o in ok else 0.0) for o in r.options}
            best = max(p, key=p.get)
            it = len(json.dumps(r.state)) // 4
            out.append(ModelResponse(r.key, True, text=best, probabilities=p, confidence=p[best],
                                     input_tokens=it, output_tokens=1, model=self.model,
                                     usd=self.price.usd(it, 1)))
        return out

    def describe(self) -> dict:
        return {"backend": self.name, "kind": "fake_choice", "model": self.model}
