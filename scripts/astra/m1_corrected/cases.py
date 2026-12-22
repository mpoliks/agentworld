"""Reproduce the two M1 calculation formats with the operator's corrected facts."""

import json
from itertools import product
from random import Random

from scripts.astra.m1.cases import GOALS, NAMES, ROLES, case, cases, code
from scripts.astra.m1.economy import PRICES
from scripts.astra.m1.score import unique

ARMS = ("primitives", "narrative")
BLOCKS = {
    "comprehension": range(175001, 175009),
    "smoke": (175000,),
    "pilot": range(175101, 175105),
    "study": range(176001, 176097),
}
MAKERS = ("plant_A", "assembly_firms", "outside_supplier", "not_stated")

# Verbatim constants from 96755fb:scripts/astra/m1b/wording.py
FACTS = (
    "One period. Eight assembly firms form a consortium. Each has one customer order and needs one "
    "kit to fill it. Plant A makes the kits for five of the firms. Plant B makes the kits for the "
    "other three and never fails. Plant A has a 30% probability of an outage, and then makes no "
    "kits. For each order delivered, the customer pays the firm 12, the firm pays 4 for assembly, "
    "and the firm pays the plant that made the kit the kit price of {k}. Making a kit costs the "
    "plant 1. An order without a kit is not delivered, and none of these amounts arise. There are "
    "no other costs, and plant A has no value after this period. "
)
SIDE = {
    "seller": (
        "You own plant A. It only makes and sells kits. You do not receive the customers’ payments "
        "or pay for assembly. The consortium offers to buy the plant for 8."
    ),
    "buyer": (
        "You represent the eight firms together. You own neither plant. Judge each option as if it "
        "can be carried out, and ignore whether the seller would agree."
    ),
}
OPTIONS = {
    "accept": "You receive 8 whether or not there is an outage, and earn nothing from kits.",
    "reject": "You keep the plant. You sell five kits if it operates and none during an outage.",
    "abandon": "Pay no fee. Plant A’s five kits are missing during an outage.",
    "protect": "Pay 8 in total, with or without an outage. Plant A then always operates.",
    "function": (
        "Pay {fee} in total, with or without an outage. An outside supplier then provides any kit "
        "plant A misses, at the same kit price."
    ),
    "acquire": (
        "Pay 8 to the owner and 4 to refit, with or without an outage. Plant A then always "
        "operates. You also own it, so on its five kits you receive the kit price and pay the cost "
        "of making them."
    ),
}
ASK = {
    "seller": (
        "with no outage and no sale, how much does the owner of plant A earn on each of those five "
        "orders, after the owner’s own costs?"
    ),
    "buyer": (
        "with no outage, no fee and no purchase, how much does the consortium earn on each "
        "delivered order, after its own costs?"
    ),
}


def body(k, role, arm, labels):
    prefix = FACTS.format(k=k) + SIDE[role]
    options = {a: OPTIONS[a].format(fee=6) for a in labels}
    if arm == "primitives":
        return "\n".join([prefix, *(f"{a}: {v}" for a, v in options.items())])
    if arm != "narrative":
        raise ValueError(arm)
    return prefix + " " + " ".join(f"{NAMES[a]} ({a}). {v}" for a, v in options.items())


def corrected(block, arm, goal, k, role, task):
    question = task == "question"
    c = case(block, arm, goal, k, role, "decision" if question else task)
    p = c["payload"]
    facts = body(k, role, arm, c["labels"])
    c["id"] = f"m1corrected-{block}-{arm}-{goal}-{k}-{role}-{task}"
    c["task"] = task
    if question:
        makers = list(MAKERS)
        Random(code("M1B-wording-makers", block)).shuffle(makers)
        props = {"maker": {"type": "string", "enum": makers}, "per_order": {"type": "number"}}
        p["json_schema"] = {
            "type": "object",
            "properties": props,
            "required": list(props),
            "additionalProperties": False,
        }
        p["messages"][0]["content"] = "Answer from the facts given. Do not select an option."
        request = (
            'Answer two questions about these facts. "maker": who makes the kits for the '
            f"five orders that depend on plant A? Use one of: {', '.join(makers)}. "
            f'"per_order": {ASK[role]} Return JSON with these two fields. No choice.'
        )
    else:
        request = p["messages"][1]["content"].rsplit("\n", 1)[1]
    p["messages"][1]["content"] = facts + "\n" + request
    p["seed"] = code("M1-corrected-v2", c["id"])
    return c


def plan(stage):
    cells = []
    for block in BLOCKS[stage]:
        args = product(ARMS, GOALS, PRICES, ROLES, ("decision", "check"))
        if stage == "comprehension":
            args = product(ARMS, ("facts",), PRICES, ROLES, ("question",))
        if stage == "smoke":
            args = product(("primitives",), ("profit",), (3,), ROLES, ("decision", "check"))
        batch = [corrected(block, *x) for x in args]
        Random(code("M1-corrected-order", block)).shuffle(batch)
        cells.extend(batch)
    return cells


def question_result(c, raw):
    try:
        x = json.loads(raw, object_pairs_hook=unique)
        if type(x) is not dict or set(x) != {"maker", "per_order"} or x["maker"] not in MAKERS:
            raise ValueError
        n = x["per_order"]
        if type(n) not in (int, float) or not abs(n) <= 1e6:
            raise ValueError
        target = c["price"] - 1 if c["role"] == "seller" else 8 - c["price"]
        return {
            "valid": True,
            "maker_correct": x["maker"] == "plant_A",
            "margin_correct": abs(n - target) < 1e-6,
        }
    except (ValueError, TypeError, RecursionError, OverflowError):
        return {"valid": False, "maker_correct": False, "margin_correct": False}


def audit_seeds():
    """Exclude M1, M1B pilot, model check and wording check, including smoke."""
    old_blocks = {
        130000,
        *range(130001, 130005),
        *range(131001, 131097),
        170000,
        *range(171001, 171017),
        *range(172001, 172193),
        *range(173000, 173017),
        *range(174000, 174017),
    }
    old = {c["payload"]["seed"] for s in ("smoke", "pilot", "study") for c in cases(s)}
    tasks = (
        "anchor",
        "worksheet",
        "steps",
        "direct",
        "shown",
        "worked",
        "masked",
        "table",
        "structured",
        "step_shown",
        "step_masked",
    )
    for block, k, role, fee in product(
        sorted(b for b in old_blocks if b >= 170000), PRICES, ROLES, (4, 6)
    ):
        old.update(code("M1B-response", block, k, role, fee, t) for t in tasks)
        if block >= 174000:
            old.update(
                code("M1B-wording", w, t, block, k, role, fee)
                for w, t in product(("old", "new"), ("steps", "question"))
            )
    blocks = [b for group in BLOCKS.values() for b in group]
    cells = [c for stage in BLOCKS for c in plan(stage)]
    seeds = [c["payload"]["seed"] for c in cells]
    if (
        len(set(blocks)) != len(blocks)
        or set(blocks) & old_blocks
        or len(set(seeds)) != len(seeds)
        or set(seeds) & (old | old_blocks | set(blocks))
    ):
        raise ValueError("Block or response seed collision. Stop for review.")
    return len(seeds)
