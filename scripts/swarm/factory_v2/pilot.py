"""Exploratory pilot: is a model usable for Factory before it gets a full batch?

Runs the stage-3 control arm alone, with stage 3's engine, prompt, sampling and horizon, on
fresh seeds. There is no treatment arm, so it says nothing about any mechanism. Its seeds are
never pooled with a later batch.

Criteria, written into plan.json before the first round:

1. every seed makes goods after the cutoff (turns 12-51);
2. at least one seed has a joint build in the same window.

    .venv/bin/python -u -m scripts.swarm.factory_v2.pilot --model qwen4 --seeds 435 436 437 438
    .venv/bin/python -m scripts.swarm.factory_v2.pilot --read stage3-qwen4-pilot

`--read` uses the committed export. Add `--runs` to read the live run directory instead.
"""

import argparse
import fcntl
import json
import os
import time

from scripts.open_models import MODELS
from scripts.paired_pilot import write_json
from scripts.swarm.factory_v2.analyze2 import windows
from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.stage2 import END2, planned
from scripts.swarm.factory_v2.stage3 import STAGE3, model_seed
from scripts.swarm.factory_v2.study import OUT, write_plan

ARMS = STAGE3[:1]
CRITERIA = [
    "every seed: units_made > 0 in turns 12-51",
    "at least one seed: joint_builds > 0 in turns 12-51",
]


def plan(model, seeds):
    return {
        "stage": "stage3-pilot",
        "label": "exploratory",
        "model": model,
        "seeds": seeds,
        "arms": [arm.as_dict() for arm in ARMS],
        "end": END2,
        "warmup": "fresh-explicit",
        "planned_unique_rounds_per_seed": planned(ARMS, END2),
        "criteria": CRITERIA,
    }


def verdict(posts):
    """Apply both criteria to {seed: post-window metrics}."""
    producing = [s for s, w in posts.items() if w["units_made"] > 0]
    joint = [s for s, w in posts.items() if w["joint_builds"] > 0]
    return {"producing": producing, "joint": joint, "usable": len(producing) == len(posts) and bool(joint)}  # fmt: skip


def report(batch):
    spec = json.loads((batch / "plan.json").read_text())
    data = {}
    for seed in spec["seeds"]:
        path = batch / f"s{seed}" / "summary.json"
        if not path.exists():
            raise SystemExit(f"{path}: missing; read the pilot only when every seed has finished")
        data[seed] = windows(json.loads(path.read_text())["control"])
    lines = [f"{batch.name}: {spec['model']}, control arm, exploratory"]
    for seed, w in data.items():
        post = w["post"]
        by = {k: [w[t][k] for t in ("t12-21", "t22-31", "t32-41", "t42-51")] for k in ("units_made", "joint_builds")}  # fmt: skip
        lines.append(
            f"  s{seed}: rejected {post['rejected']}/{post['agent_turns']}  "
            f"made {post['units_made']} {by['units_made']}  joint builds {post['joint_builds']} "
            f"{by['joint_builds']}  peer sales {post['peer_sales']}  idle {post['idle']}"
        )
    v = verdict({s: w["post"] for s, w in data.items()})
    n = len(data)
    lines.append(f"  1. seeds producing after the cutoff: {len(v['producing'])}/{n} (need {n})")
    lines.append(f"  2. seeds with a joint build: {len(v['joint'])}/{n} (need 1)")
    lines.append("USABLE: both criteria met." if v["usable"] else "NOT USABLE: a criterion failed.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--read", metavar="BATCH")
    parser.add_argument("--runs", action="store_true", help="with --read, use .agentworld/runs")
    args = parser.parse_args()
    if args.read:
        print(report((OUT if args.runs else EXPORT) / args.read))
        return
    if not args.model or not args.seeds:
        parser.error("--model and --seeds, or --read, required")
    batch = OUT / f"stage3-{args.model}-pilot"
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        write_plan(batch, plan(args.model, args.seeds))
        write_json(
            batch / "runner.json",
            {"pid": os.getpid(), "started": time.time(), "seeds": args.seeds},
        )
        failed = []
        for seed in args.seeds:
            try:
                model_seed(batch, args.model, seed, ARMS, END2)
            except Exception as exc:  # record it and continue with the next planned seed
                write_json(
                    batch / f"s{seed}" / "error.json", {"error": repr(exc), "time": time.time()}
                )
                print(f"{args.model}/s{seed}: FAILED {exc!r}", flush=True)
                failed.append(seed)
                if "balance" in str(exc) or "diverged" in str(exc) or "changed" in str(exc):
                    raise
    if failed:
        raise SystemExit(f"failed seeds: {failed}")


if __name__ == "__main__":
    main()
