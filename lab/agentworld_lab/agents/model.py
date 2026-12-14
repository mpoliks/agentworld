"""Model-backed traders and their prompts.

Two framings exist from the start, because models have read about double
auctions: "standard" uses textbook words (bid, ask, buyer, seller); "neutral"
relabels every term and every observation key, so a behavioural difference
between framings flags recitation rather than reasoning about the rules.

Agents are told to maximise their own profit. No agent is told about, or
rewarded on, any measure the experimenter computes (efficiency, alpha, ...).
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass

import numpy as np

from agentworld_lab.market.double_auction import Action
from agentworld_lab.models.base import ChatRequest, ChoiceRequest, ModelResponse

VOCAB = {
    "standard": {
        "bid": "bid", "ask": "ask", "pass": "pass", "buyer": "buyer", "seller": "seller",
        "unit": "unit", "money": "dollars", "value": "redemption value", "cost": "unit cost",
        "best_bid": "best_bid", "best_ask": "best_ask", "market": "double auction market",
    },
    "neutral": {
        "bid": "offer_to_take", "ask": "offer_to_give", "pass": "wait", "buyer": "taker",
        "seller": "giver", "unit": "token", "money": "credits", "value": "token worth",
        "cost": "token cost", "best_bid": "highest_take_offer", "best_ask": "lowest_give_offer",
        "market": "exchange game",
    },
}

SYSTEM = """You are taking part in an experiment called the {market}. You act once per round, and your goal is to maximise your own total profit, which is paid in {money}.

Participants are either {buyer}s or {seller}s, and each holds a short list of private numbers, one per {unit}, used in order.
- A {buyer} may take {unit}s. Taking a {unit} at price P earns its {value} minus P.
- A {seller} may give {unit}s. Giving a {unit} at price P earns P minus its {cost}.
Only you know your own numbers.

Each round you may do exactly one of these:
- "{bid}" with a price (as a {buyer}),
- "{ask}" with a price (as a {seller}),
- "{pass}".
Prices are whole numbers within the stated range.
{improvement}
If your "{bid}" is at or above the standing "{ask}" (or your "{ask}" is at or below the standing "{bid}"), you trade one {unit} immediately, at the standing offer's price.
After every trade, all standing offers are cleared.
Your list of {unit}s resets at the start of each period, and profit accumulates across periods. Trading at a loss is allowed but costs you money.

Reply with a JSON object only, with these fields:
- "action": one of "{bid}", "{ask}", "{pass}".
- "price": a whole number, or null when you choose "{pass}".
- "reason": at most 25 words on why."""

IMPROVE = ('A new "{bid}" must be higher than the standing "{bid}", and a new "{ask}" must be '
           'lower than the standing "{ask}". Offers that do not improve are rejected.')


def _fmt(template: str, v: dict) -> str:
    return template.format(**v)


def system_prompt(framing: str, improvement_rule: bool) -> str:
    v = VOCAB[framing]
    return _fmt(SYSTEM, {**v, "improvement": _fmt(IMPROVE, v) if improvement_rule else ""})


def template_hash() -> str:
    blob = json.dumps({"system": SYSTEM, "improve": IMPROVE, "vocab": VOCAB}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def render_state(obs: dict, framing: str) -> dict:
    v = VOCAB[framing]
    role = v[obs["role"]]
    unit_word = v["value"] if obs["role"] == "buyer" else v["cost"]
    return {
        "you_are": f"a {role}",
        "period": f"{obs['period']} of {obs['periods']}",
        "round": f"{obs['round']} of {obs['rounds_per_period']}",
        "price_range": [obs["price_min"], obs["price_max"]],
        f"your_next_{v['unit']}_{unit_word.replace(' ', '_')}": obs["next_unit"],
        f"your_remaining_{v['unit']}s": obs["remaining_units"],
        v["best_bid"]: obs["best_bid"],
        v["best_ask"]: obs["best_ask"],
        "your_standing_offer": obs["your_standing_order"],
        "trade_prices_this_period": obs["trade_prices_this_period"],
        "trade_prices_last_period": obs["trade_prices_last_period"],
        f"your_profit_so_far_in_{v['money']}": obs["profit_so_far"],
        "result_of_your_last_action": obs["last_result"],
    }


def action_schema(framing: str) -> dict:
    v = VOCAB[framing]
    return {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": [v["bid"], v["ask"], v["pass"]]},
            "price": {"type": ["integer", "null"]},
            "reason": {"type": "string"},
        },
        "required": ["action", "price", "reason"],
        "additionalProperties": False,
    }


_JSON_OBJ = re.compile(r"\{.*\}", re.DOTALL)


@dataclass
class ChatPolicy:
    backend: str
    framing: str = "standard"
    max_tokens: int = 512
    name: str = "chat_llm"
    substrate: str = "llm"
    kind: str = "chat"

    def request(self, obs: dict, key: str, seed: int, improvement_rule: bool) -> ChatRequest:
        state = render_state(obs, self.framing)
        user = ("Current state:\n" + json.dumps(state, indent=1)
                + "\n\nChoose your action for this round. Reply with the JSON object only.")
        return ChatRequest(key, system_prompt(self.framing, improvement_rule), user,
                           action_schema(self.framing), seed, self.max_tokens,
                           meta={"obs": obs, "vocab": VOCAB[self.framing]})

    def parse(self, resp: ModelResponse, obs: dict) -> tuple[Action, str]:
        if not resp.ok:
            return Action.pass_(), f"model_error: {resp.error}"
        text = (resp.text or "").strip()
        m = _JSON_OBJ.search(text)
        if not m:
            return Action.pass_(), "parse_error: no JSON object"
        try:
            data = json.loads(m.group(0))
        except json.JSONDecodeError as e:
            return Action.pass_(), f"parse_error: {e.msg}"
        inv = {VOCAB[self.framing][k]: k for k in ("bid", "ask", "pass")}
        kind = inv.get(str(data.get("action", "")).strip())
        if kind is None:
            return Action.pass_(), f"parse_error: unknown action {data.get('action')!r}"
        if kind == "pass":
            return Action.pass_(), "ok"
        price = data.get("price")
        if isinstance(price, float) and price.is_integer():
            price = int(price)
        if not isinstance(price, int) or isinstance(price, bool):
            return Action.pass_(), f"parse_error: price {price!r}"
        return Action(kind, price), "ok"

    def describe(self) -> dict:
        return {"policy": self.name, "substrate": self.substrate, "backend": self.backend,
                "framing": self.framing, "max_tokens": self.max_tokens}


@dataclass
class ChoicePolicy:
    """Typed-decision agent: legal moves become named options on a price grid.

    Losing prices stay on the menu: rationality is measured, not imposed.
    """

    backend: str
    framing: str = "standard"
    price_step: int = 5
    sampling: str = "sample"  # "sample" from the returned distribution, or "argmax"
    name: str = "choice_llm"
    substrate: str = "typed_decision"
    kind: str = "choice"

    def _grid(self, obs: dict) -> list[int]:
        lo, hi, step = obs["price_min"], obs["price_max"], self.price_step
        first = -(-lo // step) * step  # first multiple of step at or above lo
        return sorted({lo, hi, *range(first, hi + 1, step)})

    def request(self, obs: dict, key: str, seed: int, improvement_rule: bool) -> ChoiceRequest:
        v = VOCAB[self.framing]
        side = "bid" if obs["role"] == "buyer" else "ask"
        verb = "take" if side == "bid" else "give"
        options = {v["pass"]: "Do nothing this round."}
        non_losing = [v["pass"]]
        u = obs["next_unit"]
        for p in self._grid(obs):
            name = f"{v[side]}_{p}"
            options[name] = f"Offer to {verb} one {v['unit']} at {p} {v['money']}."
            if u is not None and ((side == "bid" and p <= u) or (side == "ask" and p >= u)):
                non_losing.append(name)
        state = {"rules": system_prompt(self.framing, improvement_rule).split("\n\nReply")[0],
                 "situation": render_state(obs, self.framing)}
        return ChoiceRequest(key, state, "move",
                             "You are the participant described in the state. Choose your move "
                             "for this round to maximise your own total profit.",
                             options, seed, meta={"obs": obs, "non_losing": non_losing})

    def parse(self, resp: ModelResponse, obs: dict, seed: int) -> tuple[Action, str]:
        if not resp.ok:
            return Action.pass_(), f"model_error: {resp.error}"
        choice = resp.text
        if self.sampling == "sample" and resp.probabilities:
            names = list(resp.probabilities)
            p = np.array([max(float(resp.probabilities[n]), 0.0) for n in names])
            if p.sum() > 0:
                choice = names[int(np.random.default_rng(seed).choice(len(names), p=p / p.sum()))]
        v = VOCAB[self.framing]
        if choice is None:
            return Action.pass_(), "parse_error: no choice"
        if choice == v["pass"]:
            return Action.pass_(), "ok"
        for k in ("bid", "ask"):
            if choice.startswith(v[k] + "_"):
                return Action(k, int(choice.rsplit("_", 1)[1])), "ok"
        return Action.pass_(), f"parse_error: unknown option {choice!r}"

    def describe(self) -> dict:
        return {"policy": self.name, "substrate": self.substrate, "backend": self.backend,
                "framing": self.framing, "price_step": self.price_step,
                "sampling": self.sampling}
