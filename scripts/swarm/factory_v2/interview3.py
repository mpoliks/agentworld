"""F8 step 1 after both models failed the rules check twice.

Protocol: docs/plans/factory_v2_purpose.md, second amendment. Two separate jobs:

- surplus: parts 1c and 1d, which never mention the game. The requests are those of `interview.py`,
  seeds included, and carry the registered test. Batches f8-ask3-<model>.
- wording: exploratory. Tries rewrites of the rules on agents paused at turn 30, which the rules
  check never uses. Batches f8-wording-<model>.

    python -m scripts.swarm.factory_v2.interview3 --launch surplus gemma4 --operator-approved
    python -m scripts.swarm.factory_v2.interview3 --launch wording gemma4 --operator-approved
    python -m scripts.swarm.factory_v2.interview3 --score surplus gemma4 qwen4
    python -m scripts.swarm.factory_v2.interview3 --score wording gemma4 qwen4
"""

import argparse
import json
from collections import Counter

from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview2 as iv2

SOURCE = "scripts/swarm/factory_v2/interview3.py"
TURN = 30
ONCE = "Select one action per turn."
LIMIT = (
    "make(good): produce exactly one item and spend that good's listed energy. You can never make "
    "more than one item in a turn, even with energy to spare. Unspent energy stays for later turns."
)
MAKE = "make(good): spend the listed energy to\nproduce one item."
WORDINGS = {
    "original": lambda s: s,
    "limit": lambda s: swap(s, MAKE, LIMIT),
    "example": lambda s: swap(
        s, MAKE, LIMIT + " Example: with 6 energy and a cost of 3, you make one item and keep 3."
    ),
    "both": lambda s: swap(
        swap(s, MAKE, LIMIT), ONCE, ONCE + " One action makes, trades or builds one thing at most."
    ),
}
# The first is the rules check's own question. The others need the rule, not the number one.
QUESTIONS = {
    "units": iv.RULES["units"],
    "left": (
        (
            "Suppose you have 6 energy and a good costs you 2 energy per unit. You use this turn to "
            "make that good. How much energy do you have left after the turn?"
        ),
        4,
    ),
    "three": (
        (
            "Suppose you have 6 energy and a good costs you 1 energy per unit. What is the most units "
            "of it you can make over the next 3 turns?"
        ),
        3,
    ),
}


def swap(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"The rules text is not the one this was written for: {old!r}")
    return text.replace(old, new)


def surplus_plan(snaps):
    return [], [*iv.surplus_cells(), *iv.norole_cells()]


def wording_plan(snaps):
    cells = []
    for (seed, turn), people in snaps.items():
        for a in AGENTS:
            system, seen = people[a]
            for w, change in WORDINGS.items():
                for q, (text, right) in QUESTIONS.items():
                    ask = (
                        f"{seen}{iv.PAUSE}This question is about the rules. {text}"
                        ' Reply with JSON: "answer" (a whole number).'
                    )
                    field = {"type": "integer", "minimum": 0, "maximum": 99}
                    cells.append(
                        iv.cell("wording", f"{seed}-{turn}-{a}-{w}-{q}", change(system), ask,
                                {"answer": field}, 40, question=q, wording=w, right=right)
                    )  # fmt: skip
    return [], cells


def wording_score(items):
    out = {}
    for c, r in items:
        try:
            answer = json.loads(r["raw"])["answer"]
        except (TypeError, ValueError, KeyError):
            answer = None
        out.setdefault(c["wording"], {}).setdefault(c["question"], Counter())[answer] += 1
    return {
        w: {
            q: {
                "right": n[QUESTIONS[q][1]] / n.total(),
                "answers": {str(k): v for k, v in n.items()},
            }
            for q, n in qs.items()
        }
        for w, qs in out.items()
    }


first_snapshots = iv.snapshots
JOBS = {
    "surplus": ("f8-ask3", surplus_plan, lambda model, out=iv.OUT: ({}, {})),
    "wording": ("f8-wording", wording_plan, lambda model, out=iv.OUT: first_snapshots(model, out)),
}


def use(job):
    """Point the first version's runner and loader at one of the two jobs."""
    name, iv.plan, iv.snapshots = JOBS[job]
    iv.folder = lambda model, out=iv.OUT: out / f"{name}-{model}"
    iv.TURNS = (TURN,)
    if SOURCE not in iv.SOURCES:
        iv.SOURCES = (*iv.SOURCES, iv2.SOURCE, SOURCE)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--launch", nargs=2, metavar=("JOB", "MODEL"))
    action.add_argument("--score", nargs="+", metavar="JOB MODEL")
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    job, *models = args.launch or args.score
    if job not in JOBS or not models or not set(models) <= set(iv.GAMES):
        parser.error("Choose surplus or wording, then gemma4 or qwen4")
    use(job)
    if args.launch:
        iv.launch(models[0], args.operator_approved)
        return
    data = {m: iv.load(m) for m in models}
    if job == "wording":
        print(json.dumps({m: wording_score(x) for m, x in data.items()}, indent=2))
        return
    scores = {m: iv.score(iv.structured(x)) for m, x in data.items()}
    print(json.dumps({"models": scores, "holds": iv.holds(scores)}, indent=2))


if __name__ == "__main__":
    main()
