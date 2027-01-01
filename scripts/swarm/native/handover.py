"""Grow whole economies in the sandbox, then split one morning and hand the seats over.

    python -m scripts.swarm.native.handover --box                                                          # free: can programs run here?
    python -m scripts.swarm.native.handover --grow 1201 --days 40 --cap N --spend-approved                 # one new world of 50, seed 1201
    python -m scripts.swarm.native.handover --split 1201 --way new-minds --from-day 41 --days 20 --cap N --spend-approved

The ways to go on from a morning of a grown world:
    as-it-was    the same minds with the same notes
    new-minds    the same mix of models over all seats, and every seat gets another model; it keeps its body, stores and notes
    no-notes     the same minds, and what each being had written in its memory is gone
    both         new minds, and no notes
Machines keep their code, their stores and their own records in every way. Nobody is told that anything has changed.

--cap is the most that this one run may spend, in dollars. A run that stops goes on where it was when the same command is given again.
If an answer never comes, nothing of that day is kept and it is begun again, up to ten times. What was answered is not asked twice. Then the run stops.
It has ended as it should only if it says DONE and names the morning it reached.
One grown world is one observation: its branches are compared with each other, and worlds are counted, not beings.
"""

import argparse
import pickle
import random
import subprocess

from scripts.swarm.native import hive_run as hr
from scripts.swarm.native import problems, sandbox_run

WAYS = {"as-it-was": (False, True), "new-minds": (True, True), "no-notes": (False, False), "both": (True, False)}  # (new minds, are notes kept)
AGAIN = 10
PEOPLE, JUDGE = 50, "gptoss120b"
PANEL = {"kimi31pro": ("low", 1, 410), "deepseek41": ("low", 8, 1290), "inkling2mini": ("low", 15, 175), "qwen4": ("none", 11, 275), "gptoss120b": ("low", 11, 430), "gemma4": ("none", 4, 190)}
# the cast of the Open World, approved on 1 January 2027; why these: docs/plans/open_world_shootout.md. The usual tokens of the three new ones are the middle of their answers in its scenes
OPEN_PANEL = {"kimi31pro": ("low", 1, 410), "deepseek41": ("low", 5, 1290), "inkling2mini": ("low", 10, 175), "qwen4": ("none", 8, 275), "gptoss120b": ("low", 7, 430), "gemma4": ("none", 3, 190),
              "aion2": ("low", 6, 1460), "mistral5flash": ("low", 6, 1260), "grok43": ("low", 4, 490)}  # fmt: skip


def seats(seed, new, people=PEOPLE, cast=None):
    """Which model each seat thinks with; more people are a multiple of the usual number, in the same mix. Anew: the same mix, and no seat keeps its model."""
    cast = cast or PANEL
    if people < 1 or people % PEOPLE:
        raise SystemExit(f"The number of people has to be a multiple of {PEOPLE}")
    panel = [m for m, v in cast.items() for _ in range(v[1] * people // PEOPLE)]
    random.Random(seed).shuffle(panel)  # as sandbox_run.Minds does it
    if not new:
        return panel
    rng = random.Random(f"{seed}:new")
    order = rng.sample(list(cast), len(cast))
    line = sorted(range(len(panel)), key=lambda i: (order.index(panel[i]), rng.random()))  # seats, model by model
    most = max(v[1] for v in cast.values()) * people // PEOPLE
    dealt = {i: panel[line[(k + most) % len(line)]] for k, i in enumerate(line)}
    return [dealt[i] for i in range(len(panel))]


def ended(name, day):
    last = hr.last_morning(hr.OUT / f"sandbox-{name}")
    if last != day:
        print(f"STOPPED EARLY: {name} reached the morning of day {last}, and nobody is awake", flush=True)
    else:
        print(f"DONE: {name} reached the morning of day {day}", flush=True)


def grow(seed, days, cap):
    name = f"grown-{seed}"
    sandbox_run.play(name, days=days, people=PEOPLE, seed=seed, panel=PANEL, judge=JUDGE, cap=cap, deal=seats(seed, False), whole=AGAIN)
    ended(name, days + 1)


def split(seed, way, first, days, cap):
    grown = hr.OUT / f"sandbox-grown-{seed}" / "days" / f"{first}.pkl"
    if not grown.exists():
        raise SystemExit(f"World {seed} has no morning of day {first}. Grow it until then first")
    new, notes = WAYS[way]
    name = f"grown-{seed}-{way}-from-{first}"
    kept = hr.OUT / f"sandbox-{name}" / "days" / f"{first}.pkl"
    if not kept.exists():
        w = pickle.loads(grown.read_bytes())  # our own files only
        if not notes:
            for p in w.people.values():
                p.memory = ""
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(pickle.dumps(w))
    sandbox_run.play(name, days=first + days - 1, people=PEOPLE, seed=seed, panel=PANEL, judge=JUDGE, cap=cap, deal=seats(seed, new), whole=AGAIN)
    ended(name, first + days)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--box", action="store_true")
    parser.add_argument("--grow", type=int)
    parser.add_argument("--split", type=int)
    parser.add_argument("--way", choices=list(WAYS))
    parser.add_argument("--from-day", type=int, help="the morning at which the world is split")
    parser.add_argument("--days", type=int)
    parser.add_argument("--cap", type=float)
    parser.add_argument("--spend-approved", action="store_true")
    a = parser.parse_args()
    if a.box:
        good = problems.run("print(1 + 1)") == ("2\n", "")
        print("Programs run here." if good else "Programs do NOT run here: a world of machines would not be the same. With Docker: scripts/in_docker.sh python -m scripts.swarm.native.handover --box")
        raise SystemExit(0 if good else 1)
    if (a.grow is None) == (a.split is None) or not a.days or not a.cap or (a.split is not None and not (a.way and a.from_day)):
        parser.error("give --grow, or --split with --way and --from-day, and always --days and --cap")
    if not a.spend_approved:
        raise SystemExit("This spends money: add --spend-approved")
    if problems.run("print(1 + 1)") != ("2\n", ""):
        raise SystemExit("Programs do not run here. Try --box")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *sandbox_run.SOURCES], cwd=sandbox_run.ROOT, text=True):
        raise SystemExit("Commit the plan and the code first")
    if a.grow is not None:
        grow(a.grow, a.days, a.cap)
    else:
        split(a.split, a.way, a.from_day, a.days, a.cap)


if __name__ == "__main__":
    main()
