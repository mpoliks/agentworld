"""Model backends.

Two request shapes exist because two kinds of model exist:

- ChatRequest: a generative model writes a JSON action (local open-weight
  models behind an OpenAI-compatible server: Ollama, vLLM, llama.cpp, LM Studio).
- ChoiceRequest: a typed-decision model (TypeSafe's Jev, or the local-jev
  bridge) returns a probability for each named option.

Every backend returns ModelResponse records carrying token counts and dollars,
so the cost ledger is complete whatever the substrate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ChatRequest:
    key: str
    system: str
    user: str
    schema: dict
    seed: int
    max_tokens: int = 512
    meta: dict = field(default_factory=dict)  # not sent; used by the fake backend and logs


@dataclass
class ChoiceRequest:
    key: str
    state: dict | str
    question: str
    instructions: str
    options: dict[str, str]  # option name -> description
    seed: int
    meta: dict = field(default_factory=dict)


@dataclass
class ModelResponse:
    key: str
    ok: bool
    text: str | None = None  # chat: raw text; choice: chosen option
    reasoning: str | None = None
    probabilities: dict[str, float] | None = None
    confidence: float | None = None
    error: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0
    model: str | None = None
    usd: float = 0.0


class Backend(Protocol):
    name: str
    kind: str  # "chat" | "choice"

    def complete_many(self, requests: list) -> list[ModelResponse]: ...

    def describe(self) -> dict: ...


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens. Local models cost 0."""

    input_per_mtok: float = 0.0
    output_per_mtok: float = 0.0

    def usd(self, input_tokens: int, output_tokens: int) -> float:
        return (input_tokens * self.input_per_mtok + output_tokens * self.output_per_mtok) / 1e6
