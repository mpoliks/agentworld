"""The corrected M1 prompts, unchanged, with a clearer seller comprehension question."""

from itertools import product
from random import Random

from scripts.astra.m1.cases import GOALS, ROLES, cases, code
from scripts.astra.m1.economy import PRICES
from scripts.astra.m1_corrected import cases as v1

ARMS = v1.ARMS
BLOCKS = {
    "comprehension": range(177001, 177009),
    "smoke": (177000,),
    "pilot": range(177101, 177105),
    "study": range(178001, 178097),
}
# v1 asked "with no outage and no sale", which can be read as no kits sold.
SELLER = (
    "if the owner keeps plant A and there is no outage, how much does the owner earn on each of "
    "those five orders, after the owner’s own costs?"
)
question_result = v1.question_result


def corrected(block, arm, goal, k, role, task):
    c = v1.corrected(block, arm, goal, k, role, task)
    c["id"] = c["id"].replace("m1corrected-", "m1corrected2-", 1)
    if task == "question" and role == "seller":
        message = c["payload"]["messages"][1]
        if message["content"].count(v1.ASK["seller"]) != 1:
            raise ValueError("The first version's question changed")
        message["content"] = message["content"].replace(v1.ASK["seller"], SELLER)
    c["payload"]["seed"] = code("M1-corrected2", c["id"])
    return c


def plan(stage, arms=ARMS):
    cells = []
    for block in BLOCKS[stage]:
        args = product(arms, GOALS, PRICES, ROLES, ("decision", "check"))
        if stage == "comprehension":
            args = product(ARMS, ("facts",), PRICES, ROLES, ("question",))
        if stage == "smoke":
            args = product(("primitives",), ("profit",), (3,), ROLES, ("decision", "check"))
        batch = [corrected(block, *x) for x in args]
        Random(code("M1-corrected2-order", block)).shuffle(batch)
        cells.extend(batch)
    return cells


def audit_seeds():
    """No block or response seed may repeat one from M1, M1B or the first corrected version."""
    m1b = [170000, *range(171001, 171017), *range(172001, 172193)]
    m1b += [*range(173000, 173017), *range(174000, 174017)]
    old_blocks = {130000, *range(130001, 130005), *range(131001, 131097), *m1b}
    old_blocks |= {b for group in v1.BLOCKS.values() for b in group}
    old = {c["payload"]["seed"] for s in ("smoke", "pilot", "study") for c in cases(s)}
    old |= {c["payload"]["seed"] for s in v1.BLOCKS for c in v1.plan(s)}
    tasks = ("anchor", "worksheet", "steps", "direct", "shown", "worked", "masked", "table")
    tasks += ("structured", "step_shown", "step_masked")
    for key in product(m1b, PRICES, ROLES, (4, 6)):
        old.update(code("M1B-response", *key, t) for t in tasks)
        if key[0] >= 174000:
            for w, t in product(("old", "new"), ("steps", "question")):
                old.update((code("M1B-wording", w, t, *key),))
    blocks = [b for group in BLOCKS.values() for b in group]
    seeds = [c["payload"]["seed"] for stage in BLOCKS for c in plan(stage)]
    if (
        len(set(blocks)) != len(blocks)
        or set(blocks) & old_blocks
        or len(set(seeds)) != len(seeds)
        or set(seeds) & (old | old_blocks | set(blocks))
    ):
        raise ValueError("Block or response seed collision. Stop for review.")
    return len(seeds)
