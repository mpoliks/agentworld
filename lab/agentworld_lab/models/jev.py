"""TypeSafe Jev, a typed-decision model, via its /v1/systemone wire format.

Jev does not write free text: given a `state` and named questions, it returns
for a "choice" question a probability over every option. The policy offers the
legal moves as options and samples from the returned distribution with a
recorded seed, so the whole decision distribution is logged, not just the move.

Wire format as documented by the local-jev project README (a compatible,
unofficial local server, default http://127.0.0.1:8765). For hosted Jev, set
TYPESAFE_BASE_URL and TYPESAFE_API_KEY (the variable names the official SDK
reads). TO VERIFY against docs.typesafe.ai before a paid run: the hosted base
URL, that hosted auth is a Bearer token, and the price per token.
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import httpx

from agentworld_lab.models.base import ChoiceRequest, ModelResponse, Price

MAX_OPTIONS = 255


@dataclass
class JevBackend:
    name: str
    model: str = "jev-1.13.0"
    base_url: str | None = None
    api_key_env: str = "TYPESAFE_API_KEY"
    max_concurrency: int = 4
    timeout_s: float = 60.0
    price: Price = field(default_factory=Price)
    kind: str = "choice"

    def __post_init__(self) -> None:
        url = self.base_url or os.environ.get("TYPESAFE_BASE_URL") or "http://127.0.0.1:8765"
        self.base_url = url.rstrip("/")
        headers = {}
        if os.environ.get(self.api_key_env):
            headers["Authorization"] = f"Bearer {os.environ[self.api_key_env]}"
        self._client = httpx.Client(base_url=self.base_url, headers=headers, timeout=self.timeout_s)

    def _one(self, r: ChoiceRequest) -> ModelResponse:
        if len(r.options) > MAX_OPTIONS:
            return ModelResponse(r.key, False, error=f"{len(r.options)} options > {MAX_OPTIONS}")
        body = {
            "model": self.model,
            "state": r.state,
            "questions": {r.question: {"type": "choice", "instructions": r.instructions,
                                       "criteria": r.options}},
        }
        t0 = time.monotonic()
        try:
            resp = self._client.post("/v1/systemone", json=body)
            resp.raise_for_status()
            data = resp.json()
            ans = data["answers"][r.question]
        except (httpx.HTTPError, ValueError, KeyError) as e:
            return ModelResponse(r.key, False, error=f"{type(e).__name__}: {e}",
                                 latency_s=time.monotonic() - t0, model=self.model)
        usage = data.get("usage") or {}
        it, ot = int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
        return ModelResponse(
            r.key, True, text=ans.get("choice"), probabilities=ans.get("probabilities"),
            confidence=ans.get("confidence"), input_tokens=it, output_tokens=ot,
            latency_s=time.monotonic() - t0, model=data.get("model", self.model),
            usd=self.price.usd(it, ot))

    def complete_many(self, requests: list[ChoiceRequest]) -> list[ModelResponse]:
        with ThreadPoolExecutor(max_workers=self.max_concurrency) as pool:
            return list(pool.map(self._one, requests))

    def describe(self) -> dict:
        return {"backend": self.name, "kind": "jev", "model": self.model,
                "base_url": self.base_url,
                "price_per_mtok": [self.price.input_per_mtok, self.price.output_per_mtok]}
