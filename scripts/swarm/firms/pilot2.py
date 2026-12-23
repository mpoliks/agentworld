"""The firm pilot's understanding check again, then the pilot with the first model that passes.

Plan: docs/plans/firm_pilot.md, "Second check". Rules, prompts, histories and scoring are pilot.py's.

python -m scripts.swarm.firms.pilot2 --run --operator-approved
python -m scripts.swarm.firms.pilot2 --score qwen4
"""

import argparse
import json
import random
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from statistics import mean
from unittest.mock import patch

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory_v2 import screen_think
from scripts.swarm.firms import managers, pilot

OUT = ROOT / ".agentworld/runs/firms/pilot2"
SOURCES = (*pilot.SOURCES, "engine/tests/test_firms_pilot2.py")
CANDIDATES = {  # in the order they get to play
    "gptoss-medium": ("gptoss", "medium"),
    "gptoss-high": ("gptoss", "high"),
    "qwen4": ("qwen4", "low"),  # Qwen4 has no effort setting and ignores it
}
CLEARER = (
    (
        "How much does the firm pay in total?",
        "How much does the firm pay the two suppliers in total?",
    ),
    ("How much more does the firm pay?", "How much more does the firm pay its supplier in total?"),
)


def sampling(name):
    return {
        **pilot.SAMPLING,
        "chat_template_kwargs": {**screen_think.KWARGS, "reasoning_effort": CANDIDATES[name][1]},
    }


def questions(name):
    """80 new questions of the same ten kinds, with two unclear sentences reworded."""
    out, real = [], random.Random
    for batch in (1, 2):
        with patch.object(
            pilot.random, "Random", lambda s, batch=batch: real(f"{s}:second:{batch}")
        ):
            made = pilot.questions()
        sizes = real(f"firms:second:units:{batch}")
        for q in made:
            user = q["payload"]["messages"][1]
            for old, new in CLEARER:
                user["content"] = user["content"].replace(old, new)
            if q["kind"] == "firm-choice" or q["kind"].startswith("own-account"):
                user["content"] = user["content"].replace(
                    "supply 5 units", f"supply {sizes.randint(3, 6)} units"
                )
            q["payload"] = {**q["payload"], **sampling(name), "seed": 1000 * batch + len(out)}
            out.append({**q, "id": f"{q['id']}-{batch}"})
    return out


def check(name, ask):
    qs = questions(name)
    with ThreadPoolExecutor(pilot.SLOTS) as pool:
        replies = list(pool.map(lambda q: ask(q["payload"]), qs))
    kinds, marks = defaultdict(list), [pilot.right(q, r) for q, r in zip(qs, replies, strict=True)]
    for q, ok in zip(qs, marks, strict=True):
        kinds[q["kind"]].append(ok)
    own = sum(sum(v) for k, v in kinds.items() if k.startswith("own-account"))
    return {"right_of_8": {k: sum(v) for k, v in kinds.items()}, "share_right": mean(marks), "own_account_right": own,
            "at_limit": sum(r["tokens"] >= screen_think.LIMIT for r in replies),
            "median_tokens": sorted(r["tokens"] for r in replies)[len(replies) // 2],
            "pass": mean(marks) >= 0.9 and own >= 14}  # fmt: skip


def practice(ask, folder):
    got = pilot.games([(s, ("buyer", "fixed")) for s in pilot.PRACTICE], ask, folder)
    rows = {
        "agent": [g["profit"] for g in got],
        "random": [
            pilot.scripted(s, managers.StandIn("random", s), True)["profit"] for s in pilot.PRACTICE
        ],
        "original": [pilot.scripted(s)["profit"] for s in pilot.PRACTICE],
        "strong": [pilot.scripted(s, managers.Strong())["profit"] for s in pilot.PRACTICE],
    }
    return {**rows, "pass": mean(rows["agent"]) > mean(rows["random"])}


def serve(name):
    model = CANDIDATES[name][0]
    spec, folder = MODELS[model], OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    flags = screen_think.flags(pilot.SLOTS)
    flags[flags.index("--parallel") + 1] = str(pilot.SLOTS)
    flags[flags.index("--ctx-size") + 1] = str(pilot.SLOTS * pilot.CONTEXT)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    write_json(folder / f"launch-{time.time_ns()}.json", {"commit": commit, "model": asdict(spec), "build": BUILD,
                                                          "flags": flags, "sampling": sampling(name)})  # fmt: skip
    return worker(CACHE / spec.filename, folder / f"{time.time_ns()}.log", flags)


def asker(name, client):
    return pilot.Asker(OUT / name / "replies.jsonl", lambda: screen_think.Patient(client.path))


def run(approved):
    if not approved:
        raise SystemExit("Only the GPU operator launches: add --operator-approved")
    if subprocess.check_output(
        ["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True
    ):
        raise SystemExit("Commit the plan and code first")
    if not subprocess.call(["pgrep", "-x", "llama-server"], stdout=subprocess.DEVNULL):
        raise SystemExit("Another model server is running")
    for model in {m for m, _ in CANDIDATES.values()}:
        verify(CACHE / MODELS[model].filename, MODELS[model])
    results = {}
    for name in CANDIDATES:
        with serve(name) as (client, _):
            results[name] = check(name, asker(name, client))
        print(name, json.dumps(results[name]), flush=True)
        write_json(OUT / "check.json", results)
    print("CHECK DONE", flush=True)
    for name in [n for n, r in results.items() if r["pass"]]:
        with patch.object(pilot, "SAMPLING", sampling(name)), serve(name) as (client, _):
            ask = asker(name, client)
            results[name]["practice"] = practice(ask, OUT / name / "practice")
            print(name, json.dumps(results[name]["practice"]), flush=True)
            write_json(OUT / "check.json", results)
            if results[name]["practice"]["pass"]:
                print(f"PILOT START {name}", flush=True)
                jobs = [(s, arm) for s in pilot.SEEDS for arm in pilot.ARMS]
                pilot.games(jobs, ask, OUT / name / "pilot")
                print(f"PILOT DONE {name}", flush=True)
                return
    print("NO MODEL PASSED: pilot not run", flush=True)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", action="store_true")
    action.add_argument("--score", choices=CANDIDATES)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.run:
        run(args.operator_approved)
    else:
        with patch.object(pilot, "OUT", OUT / args.score):
            print(json.dumps(pilot.score(), indent=1))


if __name__ == "__main__":
    main()
