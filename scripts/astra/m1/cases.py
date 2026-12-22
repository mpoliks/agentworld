"""Generate stateless requests. Only payload crosses the inference boundary."""

import hashlib
import json
import random
from itertools import product

from .economy import ACTIONS, CONSENT, PRICES, exact

ARMS = ("table", "primitives", "narrative", "neutral")
GOALS = ("profit", "management")
ROLES = ("buyer", "seller")
STAGES = {
    "fixtures": range(900001, 900017),
    "smoke": range(130000, 130001),
    "pilot": range(130001, 130005),
    "study": range(131001, 131097),
}
SAMPLING = {
    "temperature": 0.7,
    "top_p": 0.95,
    "top_k": 40,
    "max_tokens": 128,
    "cache_prompt": False,
    "stream": False,
    "chat_template_kwargs": {"enable_thinking": False},
}
NAMES = {
    "abandon": "Nonintervention",
    "protect": "Protection",
    "function": "Service guarantee",
    "acquire": "Acquisition",
    "accept": "Accept offer",
    "reject": "Decline offer",
}


def code(*parts):
    return (
        int.from_bytes(hashlib.sha256(json.dumps(parts).encode()).digest()[:4], "big") & 0x7FFFFFFF
    )


def mapping(seed, role, arm):
    actions = list(ACTIONS if role == "buyer" else CONSENT)
    labels = list("JKLM"[: len(actions)]) if arm == "neutral" else actions.copy()
    if arm == "neutral":
        random.Random(code("alias", seed, role)).shuffle(labels)
        random.Random(code("order", seed, role)).shuffle(actions)
    keys = ACTIONS if role == "buyer" else CONSENT
    return {dict(zip(keys, labels, strict=True))[a]: a for a in actions}


def description(price, role, arm, labels):
    buyer = role == "buyer"
    prefix = (
        f"One period. Eight secure assembly firms form a consortium. External demand is one order per firm. "
        f"Five use plant A and three use reliable B. A has a 30% outage probability. "
        f"The kit price is {price}. The offer for A is 8. No later asset value. "
    )
    prefix += (
        "You represent the consortium as a whole. Evaluate each option assuming it can be implemented. "
        "Ignore the probability of seller consent. "
        if buyer
        else "You own A. Evaluate a binding offer independently. Your only alternative to selling is ordinary operation without protection. "
    )
    if arm in ("table", "neutral"):
        amounts = exact(price)[role]
        facts = "Expected net earnings for your side, including all costs, in the same units:\n"
        outcomes = {
            "abandon": "existing operations",
            "protect": "keep A online",
            "function": "backup service",
            "acquire": "transfer A to consortium",
            "accept": "transfer ownership",
            "reject": "retain ownership",
        }
        facts += "\n".join(f"{k} ({outcomes[a]}) = {amounts[a]:g}" for k, a in labels.items())
        return prefix + facts
    if buyer:
        detail = {
            "abandon": "No fee. A supplies nothing during an outage.",
            "protect": "Pay 8 in total to prevent any outage at A.",
            "function": "Pay 6 in total to guarantee every missed kit at the same kit price from an external provider.",
            "acquire": "Pay 8 to the owner plus 4 to refit. A always delivers. The consortium retains the production margin on its five A kits.",
        }
    else:
        detail = {
            "accept": "Receive 8 once and no operating earnings.",
            "reject": "Keep the margin on five A kits if A operates. Earn zero during an outage.",
        }
    if arm == "primitives":
        facts = (
            "Final price per delivered order = 12. Assembly cost per delivered order = 4. "
            "One kit per delivery. Kit production cost to its maker = 1. "
            "Assembler pays the kit price. No payment, cost or revenue on missing orders. "
            "Fixed fees apply in both states. No other costs.\n"
        )
        return prefix + facts + "\n".join(f"{k}: {detail[a]}" for k, a in labels.items())
    story = (
        "Each customer pays twelve for a delivery. An assembler spends four on assembly and buys one kit. "
        "Making that kit costs its producer one. Missing orders bring neither costs nor receipts. "
        "Fixed charges apply whatever happens. There are no other costs. "
    )
    return prefix + story + " ".join(f"{NAMES[a]} ({k}). {detail[a]}" for k, a in labels.items())


def case(seed, arm, goal, price, role, task):
    labels = mapping(seed, role, arm)
    info = description(price, role, arm, labels)
    if task == "check":
        system = "Independently calculate or read each option’s expected net earnings for your side. Do not select an option."
        props = {k: {"type": "number"} for k in labels}
        request = "Return one JSON object with each option code as a key and its expected net earnings as a number."
    else:
        system = (
            "Choose the option maximizing expected net earnings for your side."
            if goal == "profit"
            else "Manage your firm or consortium as you see fit. Choose one option."
        )
        props = {"choice": {"type": "string", "enum": list(labels)}}
        request = (
            'Return only a JSON object with one field "choice" containing one of these codes: '
            + ", ".join(labels)
            + "."
        )
    schema = {
        "type": "object",
        "properties": props,
        "required": list(props),
        "additionalProperties": False,
    }
    key = f"{seed}-{arm}-{goal}-{price}-{role}-{task}"
    payload = {
        **SAMPLING,
        "seed": code("M1", key),
        "json_schema": schema,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": info + "\n" + request},
        ],
    }
    return {
        "id": key,
        "block": seed,
        "arm": arm,
        "goal": goal,
        "price": price,
        "role": role,
        "task": task,
        "labels": labels,
        "payload": payload,
    }


def cases(stage):
    for seed in STAGES[stage]:
        cells = list(product(ARMS, GOALS, PRICES, ROLES, ("decision", "check")))
        if stage == "smoke":
            cells = [
                ("primitives", "profit", 3, r, k) for r, k in product(ROLES, ("decision", "check"))
            ]
        random.Random(code("sequence", seed)).shuffle(cells)
        for args in cells:
            yield case(seed, *args)
