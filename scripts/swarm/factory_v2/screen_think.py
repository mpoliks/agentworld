"""The model screen again, with reasoning on. Same questions, game seeds and pass marks.

Protocol: docs/plans/factory_v2_screen.md, "With reasoning". gpt-oss cannot switch reasoning off, so
it runs only here, at its low setting, next to Gemma and Qwen4 with reasoning on.

    python -m scripts.swarm.factory_v2.screen_think --questions gptoss --operator-approved
    python -m scripts.swarm.factory_v2.screen_think --game 701 --model gptoss
    python -m scripts.swarm.factory_v2.screen_think --score gptoss gemma4 qwen4
"""

import argparse
import json
import sys

from scripts.local_llama import LocalConnection
from scripts.swarm import run
from scripts.swarm.factory_v2 import gate, screen, stage3
from scripts.swarm.factory_v2 import interview as iv

SOURCE = "scripts/swarm/factory_v2/screen_think.py"
PANEL = ("gptoss", "gemma4", "qwen4")
SLOTS, CONTEXT = 4, 8192
LIMIT = 2000  # thinking tokens; then the server ends the thinking and the model has to answer
TIME_UP = "I have run out of time to think, so I will answer now."
REPLY_TIMEOUT, ROUND_TIMEOUT = 1500, 1800
KWARGS = {"enable_thinking": True, "reasoning_effort": "low"}  # only gpt-oss reads the second


class Patient(LocalConnection):
    """Waits long enough for a reply that starts with reasoning and may queue for a slot."""

    def __init__(self, path):
        super().__init__(path)
        self.timeout = REPLY_TIMEOUT


def flags(_agents):
    out = run.server_flags(SLOTS)
    out[out.index("--reasoning") + 1] = "auto"
    out[out.index("--ctx-size") + 1] = str(SLOTS * CONTEXT)
    return [*out, "--reasoning-format", "deepseek", "--reasoning-budget", str(LIMIT),
            "--reasoning-budget-message", f"\n{TIME_UP}"]  # fmt: skip


def plan(snaps):
    first, cells = screen.plan(snaps)
    for c in cells:
        p = c["payload"]
        c["payload"] = {**p, "max_tokens": p["max_tokens"] + LIMIT + 100, "chat_template_kwargs": KWARGS}
    return first, cells


def use():
    screen.use()
    iv.plan = plan
    iv.folder = lambda model, out=iv.OUT: out / f"screen-think-{model}"
    iv.SOURCES = tuple(dict.fromkeys((*iv.SOURCES, SOURCE)))
    iv.server_flags = stage3.server_flags = flags
    iv.LocalConnection = run.LocalConnection = Patient
    run.ROUND_TIMEOUT = ROUND_TIMEOUT
    # One shared dict: the games send it and stage3 records it.
    run.SAMPLING.update(max_tokens=700 + LIMIT + 100, chat_template_kwargs=KWARGS)


def game(model, seed):
    return f"screen-think-game-{model}-{seed}"


def score(model, out=iv.OUT):
    items = iv.load(model, out)
    said = screen.answers(items)
    played = [gate.warmup(out / game(model, s) / f"s{s}") for s in screen.GAMES]
    turns = [json.loads((out / game(model, s) / f"s{s}/common/{t:02d}.json").read_text())["turns"]
             for s in screen.GAMES for t in range(1, 9)]  # fmt: skip
    why = screen.verdict(said, played)
    used = [r["completion_tokens"] for _, r in items]
    spent = [x[2]["completion_tokens"] or 0 for t in turns for x in t.values()]
    return {**said, "games": played, "at_limit": {"questions": sum(n >= LIMIT for n in used) / len(used),
            "games": sum(n >= LIMIT for n in spent) / len(spent)}, "fails": why, "pass": not why}  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--questions", choices=PANEL)
    action.add_argument("--game", type=int, choices=screen.GAMES)
    action.add_argument("--score", nargs="+", choices=PANEL)
    parser.add_argument("--model", choices=PANEL)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    use()
    if args.questions:
        iv.launch(args.questions, args.operator_approved)
    elif args.score:
        print(json.dumps({m: score(m) for m in args.score}, indent=2))
    elif not args.model:
        parser.error("--game needs --model")
    else:
        sys.argv = ["stage3", "--model", args.model, "--smoke", "--seeds", str(args.game),
                    "--batch", game(args.model, args.game)]  # fmt: skip
        stage3.main()


if __name__ == "__main__":
    main()
