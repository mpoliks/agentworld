"""Grow whole economies in the sandbox, then split one morning and hand the seats over.

    python -m scripts.swarm.native.handover --box                                                          # free: can programs run here?
    python -m scripts.swarm.native.handover --grow 1201 --days 40 --cap N --spend-approved                 # one new world of 50, seed 1201
    python -m scripts.swarm.native.handover --split 1201 --way new-minds --days 20 --cap N --spend-approved

The ways to go on from the last morning of a grown world:
    as-it-was    the same minds with the same notes
    new-minds    the same mix of models, dealt out anew over the seats; every seat keeps its body, stores and notes
    no-notes     the same minds, and what each being had written in its memory is gone
    both         new minds, and no notes
Machines keep their code, their stores and their own records in every way. Nobody is told that anything has changed.

--cap is the most that this one run may spend, in dollars. A run that stops goes on where it was when the same command is given again.
One grown world is one observation: its branches are compared with each other, and worlds are counted, not beings.
"""

import argparse
import pickle
import subprocess

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import problems, sandbox_run

WAYS = {"as-it-was": (0, True), "new-minds": (1000, True), "no-notes": (0, False), "both": (1000, False)}  # (added to the seed that deals out the minds, are notes kept)
PEOPLE, JUDGE = 50, "gptoss120b"
PANEL = {"kimi31pro": ("low", 1, 410), "deepseek41": ("low", 8, 1290), "inkling2mini": ("low", 15, 175), "qwen4": ("none", 11, 275), "gptoss120b": ("low", 11, 430), "gemma4": ("none", 4, 190)}


def grow(seed, days, cap):
    sandbox_run.play(f"grown-{seed}", days=days, people=PEOPLE, seed=seed, panel=PANEL, judge=JUDGE, cap=cap)


def split(seed, way, days, cap):
    first = hr.last_morning(hr.OUT / f"sandbox-grown-{seed}")
    if not first:
        raise SystemExit(f"Grow {seed} first")
    more, notes = WAYS[way]
    name = f"grown-{seed}-{way}-from-{first}"
    kept = hr.OUT / f"sandbox-{name}" / "days" / f"{first}.pkl"
    if not kept.exists():
        w = pickle.loads((hr.OUT / f"sandbox-grown-{seed}" / "days" / f"{first}.pkl").read_bytes())  # our own files only
        if not notes:
            for p in w.people.values():
                p.memory = ""
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(pickle.dumps(w))
    sandbox_run.play(name, days=first + days - 1, people=PEOPLE, seed=seed + more, panel=PANEL, judge=JUDGE, cap=cap)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--box", action="store_true")
    parser.add_argument("--grow", type=int)
    parser.add_argument("--split", type=int)
    parser.add_argument("--way", choices=list(WAYS))
    parser.add_argument("--days", type=int)
    parser.add_argument("--cap", type=float)
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.box:
        good = problems.run("print(1 + 1)") == ("2\n", "")
        print("Programs run here." if good else "Programs do NOT run here: a world of machines would not be the same.")
        raise SystemExit(0 if good else 1)
    if (a.grow is None) == (a.split is None) or not a.days or not a.cap or (a.split is not None and not a.way):
        parser.error("give --grow or --split with --way, and --days and --cap")
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if problems.run("print(1 + 1)") != ("2\n", ""):
        raise SystemExit("Programs do not run here. Try --box")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *sandbox_run.SOURCES], cwd=sandbox_run.ROOT, text=True):
        raise SystemExit("Commit the plan and the code first")
    if a.grow is not None:
        grow(a.grow, a.days, a.cap)
    else:
        split(a.split, a.way, a.days, a.cap)


if __name__ == "__main__":
    main()
