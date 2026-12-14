"""Local open-weight models behind an OpenAI-compatible chat endpoint.

Works with Ollama (default http://localhost:11434/v1), vLLM, llama.cpp's
llama-server and LM Studio, on this machine or another one on the network
(e.g. a GPU laptop serving the model). Requests carry a JSON Schema
response_format and a per-request seed, so a run is reproducible on the same
weights, server and hardware.
"""

from __future__ import annotations

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import httpx

from agentworld_lab.models.base import ChatRequest, ModelResponse, Price

_THINK = re.compile(r"<think>(.*?)</think>", re.DOTALL)


@dataclass
class OpenAICompatBackend:
    name: str
    model: str
    base_url: str = "http://localhost:11434/v1"
    api_key_env: str | None = None
    temperature: float = 0.7
    max_concurrency: int = 4
    timeout_s: float = 120.0
    price: Price = field(default_factory=Price)
    kind: str = "chat"

    def __post_init__(self) -> None:
        headers = {}
        if self.api_key_env and os.environ.get(self.api_key_env):
            headers["Authorization"] = f"Bearer {os.environ[self.api_key_env]}"
        self._client = httpx.Client(base_url=self.base_url.rstrip("/"), headers=headers,
                                    timeout=self.timeout_s)

    def _one(self, r: ChatRequest) -> ModelResponse:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": r.system},
                         {"role": "user", "content": r.user}],
            "temperature": self.temperature,
            "seed": r.seed,
            "max_tokens": r.max_tokens,
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "action", "schema": r.schema,
                                                "strict": True}},
        }
        t0 = time.monotonic()
        try:
            resp = self._client.post("/chat/completions", json=body)
            resp.raise_for_status()
            data = resp.json()
        except (httpx.HTTPError, ValueError) as e:
            return ModelResponse(r.key, False, error=f"{type(e).__name__}: {e}",
                                 latency_s=time.monotonic() - t0, model=self.model)
        msg = data["choices"][0]["message"]
        text = msg.get("content") or ""
        reasoning = msg.get("reasoning_content") or msg.get("reasoning")
        m = _THINK.search(text)
        if m:
            reasoning = (reasoning or "") + m.group(1).strip()
            text = _THINK.sub("", text).strip()
        usage = data.get("usage") or {}
        it, ot = int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))
        return ModelResponse(r.key, True, text=text, reasoning=reasoning, input_tokens=it,
                             output_tokens=ot, latency_s=time.monotonic() - t0,
                             model=data.get("model", self.model), usd=self.price.usd(it, ot))

    def complete_many(self, requests: list[ChatRequest]) -> list[ModelResponse]:
        with ThreadPoolExecutor(max_workers=self.max_concurrency) as pool:
            return list(pool.map(self._one, requests))

    def weights_digest(self) -> str | None:
        """Ollama reports a content digest per model; other servers may not."""
        root = self.base_url.rstrip("/").removesuffix("/v1")
        try:
            tags = httpx.get(f"{root}/api/tags", timeout=5).json()
        except (httpx.HTTPError, ValueError):
            return None
        for m in tags.get("models", []):
            if m.get("name") == self.model or m.get("model") == self.model:
                return m.get("digest")
        return None

    def describe(self) -> dict:
        return {"backend": self.name, "kind": "openai_compat", "model": self.model,
                "base_url": self.base_url, "temperature": self.temperature,
                "weights_digest": self.weights_digest(),
                "price_per_mtok": [self.price.input_per_mtok, self.price.output_per_mtok]}
