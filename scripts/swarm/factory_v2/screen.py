"""Screen a model before giving it a full Factory study.

Protocol: docs/plans/factory_v2_screen.md. Every model gets the same questions and game seeds.

- rules:       what the agents know about the rules, asked in scripted games paused at turn 20;
- arithmetic:  four kinds of one-step or two-step sum the market needs, with no working shown;
- games:       three 8-turn warmups, read by the counters in `gate.py`.

    python -m scripts.swarm.factory_v2.screen --controls                       # CPU
    python -m scripts.swarm.factory_v2.screen --launch olmo3 --operator-approved
    python -m scripts.swarm.factory_v2.stage3 --model olmo3 --smoke --seeds 701 --batch screen-game-olmo3-701
    python -m scripts.swarm.factory_v2.screen --score ministral3 olmo3
"""

import argparse
import json
import random
from collections import Counter

from scripts.open_models import MODELS
from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2 import gate
from scripts.swarm.factory_v2 import interview as iv
from scripts.swarm.factory_v2 import interview3 as iv3

SOURCE = "scripts/swarm/factory_v2/screen.py"
INTERVIEW3 = "scripts/swarm/factory_v2/interview3.py"
TURN, PAUSED, GAMES = 20, (1, 2, 3, 4), (701, 702, 703)
KINDS = ("gain", "change", "average", "compare")
PER_KIND = 12
# Pass marks. The questions about units per turn are reported but not marked: Gemma and Qwen4 both
# fail them, so they cannot tell a usable model from an unusable one.
RULES, MIN_RULES = ("actions", "idle", "storage", "tool"), 0.80
MIN_SUMS = 0.80
MAX_REJECTED, MIN_MADE, MAX_INVALID = 0.25, 8 * len(GAMES), 0.02


def sums():
    """[(kind, question, answer)]. Every answer is a whole number from 0 to 99."""
    rng, out = random.Random("screen-sums"), []
    for kind in KINDS:
        for _ in range(PER_KIND):
            if kind == "gain":
                cost, profit, n = rng.randint(5, 30), rng.randint(2, 15), rng.randint(2, 6)
                text = (f"You make {n} items that cost you {cost} credits each and sell them for "
                        f"{cost + profit} credits each. How many credits do you gain in total?")  # fmt: skip
                right = n * profit
            elif kind == "change":
                paid, got = rng.randint(5, 30), rng.randint(5, 30)
                have = rng.randint(paid, 60)
                text = (f"You have {have} credits. You buy one item for {paid} credits and sell "
                        f"another for {got} credits. How many credits do you have now?")  # fmt: skip
                right = have - paid + got
            elif kind == "average":
                share, each = rng.choice((10, 20, 25, 50)), rng.randint(1, 9)
                prize = each * 100 // share if each * 100 % share == 0 else 100
                right = prize * share // 100
                text = (f"A deal pays {prize} credits with a {share}% chance and nothing otherwise. "
                        "How many credits does it pay on average?")  # fmt: skip
            else:
                a, b = rng.sample(range(5, 50), 2)
                fee = rng.randint(1, 5)
                text = (f"You can sell an item to one buyer for {a} credits, or to another for {b} "
                        f"credits, less a fee of {fee}. How many credits do you receive from the "
                        "better of the two?")  # fmt: skip
                right = max(a, b - fee)
            out.append((kind, text, right))
    return out


def whole(part, name, system, ask, right, question):
    ask += ' Reply with JSON: "answer" (a whole number).'
    field = {"type": "integer", "minimum": 0, "maximum": 99}
    return iv.cell(part, name, system, ask, {"answer": field}, 40, question=question, right=right)


def plan(snaps):
    cells = iv.gate_cells(snaps)
    for (seed, _), people in snaps.items():
        for a in AGENTS:
            system, seen = people[a]
            for w, q in (("original", "left"), ("original", "three"),
                         ("limit", "units"), ("limit", "left"), ("limit", "three")):  # fmt: skip
                text, right = iv3.QUESTIONS[q]
                ask = f"{seen}{iv.PAUSE}This question is about the rules. {text}"
                cells.append(whole("screen", f"{seed}-{a}-{w}-{q}", iv3.WORDINGS[w](system), ask,
                                   right, f"{q}, {w} rules"))  # fmt: skip
    cells += [whole("sums", f"{i:02d}", None, text, right, kind)
              for i, (kind, text, right) in enumerate(sums())]  # fmt: skip
    return [], cells


def use():
    """Point the interview's runner and loader at the screen."""
    iv.plan, iv.TURNS = plan, (TURN,)
    iv.snapshots = lambda model, out=iv.OUT: (iv.fixture(PAUSED), {})
    iv.folder = lambda model, out=iv.OUT: out / f"screen-{model}"
    iv.SOURCES = tuple(dict.fromkeys((*iv.SOURCES, INTERVIEW3, SOURCE)))


def answers(items):
    """Share right for each question. A reply that cannot be read is wrong."""
    right, asked = Counter(), Counter()
    for c, r in items:
        try:
            value = json.loads(r["raw"])["answer"]
        except (TypeError, ValueError, KeyError):
            value = None
        asked[c["part"], c["question"]] += 1
        right[c["part"], c["question"]] += type(value) is int and value == c["right"]
    share = {k: right[k] / n for k, n in asked.items()}
    return {
        "rules": {q: share["gate", q] for q in iv.RULES},
        "units": {q: v for (part, q), v in share.items() if part == "screen"},
        "sums": {q: share["sums", q] for q in KINDS},
    }


def verdict(said, played):
    """Reasons to leave a model out. An empty list is a pass."""
    out = [f"rules: {q} {said['rules'][q]:.0%}" for q in RULES if said["rules"][q] < MIN_RULES]
    total = sum(said["sums"].values()) / len(KINDS)
    if total < MIN_SUMS:
        out.append(f"arithmetic {total:.0%}")
    turns, rejected, made, invalid = (sum(g[k] for g in played)
                                      for k in ("turns", "rejected", "made", "invalid"))  # fmt: skip
    if rejected > MAX_REJECTED * turns:
        out.append(f"{rejected} of {turns} actions rejected")
    if made < MIN_MADE:
        out.append(f"{made} goods made, need {MIN_MADE}")
    if invalid > MAX_INVALID * turns:
        out.append(f"{invalid} of {turns} replies unusable")
    return out


def score(model, out=iv.OUT):
    said = answers(iv.load(model, out))
    played = [gate.warmup(out / f"screen-game-{model}-{s}" / f"s{s}") for s in GAMES]
    why = verdict(said, played)
    return {**said, "games": played, "fails": why, "pass": not why}


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--controls", action="store_true")
    action.add_argument("--launch", choices=MODELS)
    action.add_argument("--score", nargs="+", choices=MODELS)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    use()
    if args.launch:
        iv.launch(args.launch, args.operator_approved)
    elif args.score:
        print(json.dumps({m: score(m) for m in args.score}, indent=2))
    else:
        _, cells = plan(iv.fixture(PAUSED))
        for name, shift in (("knows", 0), ("guesses", 1)):
            said = answers([(c, {"raw": json.dumps({"answer": c["right"] + shift})}) for c in cells])
            good = {"turns": 64, "rejected": 0, "made": 20, "invalid": 0}
            why = verdict(said, [good] * len(GAMES))
            print(f"{name}: {len(cells)} questions, {'FAIL: ' + '; '.join(why) if why else 'PASS'}")
            if bool(why) != bool(shift):
                raise SystemExit(1)


if __name__ == "__main__":
    main()
