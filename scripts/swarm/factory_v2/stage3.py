"""Factory V2 stage 3 (confirmatory): is the joint-build regime a treatment effect or path noise?

Pre-registered in docs/plans/factory_v2_stage3.md. Reuses the stage-2 runner unchanged
(fresh explicit warmup, fork at turn 9, closed market, horizon 51) with four arms:

- control:            stage-2 baseline rules
- control-rerun:      identical rules; model request seeds re-drawn after the fork, so it
                      measures how far an untreated run drifts on resampling alone
- eat-fullrest:       placebo (eating allowed, no energy advantage)
- scrap-slowrest-eat: the stage-2 combination arm

    .venv/bin/python -m scripts.swarm.factory_v2.stage3 --controls --seeds 1     # CPU fixtures
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage3 --model gemma4 --smoke
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage3 --model gemma4 --seeds $(seq 201 232)
    .venv/bin/python -m scripts.swarm.factory_v2.stage3 --status
    python3 -m scripts.progress --watch
"""

import argparse
import fcntl
import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS, WARMUP
from scripts.swarm.factory_v2.mechanisms import Rules
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.stage2 import END2, Arm, planned, run_seed, scripted
from scripts.swarm.factory_v2.study import HERE, OUT, digest, write_plan
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

SEEDS = tuple(range(201, 233))
CONTROLS = ("idle", "direct", "resell", "renew", "compact", "stockpiler", "consumer", "eater")


@dataclass(frozen=True)
class Arm3(Arm):
    """A stage-2 arm plus a label that re-draws model request seeds after the fork."""

    reseed: str = ""

    def as_dict(self):
        return {**super().as_dict(), "reseed": self.reseed}


STAGE3 = (
    Arm3("control", Rules()),
    Arm3("control-rerun", Rules(), reseed="rerun"),
    Arm3("eat-fullrest", Rules(consume=6)),
    Arm3("scrap-slowrest-eat", Rules(scrap=True, rest=2, consume=6)),
)


def request_seed_base(seed, arm):
    """Run seed passed to `llm_decider`; request seeds hash it with round and agent.

    Warmup rounds always use the plain seed (they are shared). After the fork an arm with
    `reseed` gets a distinct base, so every post-fork request differs from `control`'s.
    """
    reseed = getattr(arm, "reseed", "")
    return f"{seed}:{reseed}" if reseed else seed


def source():
    return {"v2/stage3.py": digest((HERE / "stage3.py").read_bytes())}


def model_seed(batch, model_name, seed, arms, end):
    flags = server_flags(len(AGENTS))
    model = MODELS[model_name]
    path = CACHE / model.filename
    verify(path, model)
    for attempt in range(1, ATTEMPTS + 2):
        log_path = batch / f"s{seed}-try{attempt}.log"
        try:
            with worker(path, log_path, flags) as (client, template):
                meta = {"study": "stage3", "source": source(), "model": asdict(model),
                        "flags": flags, "sampling": SAMPLING, "build": BUILD,
                        "template_sha256": digest(template.encode())}  # fmt: skip

                def make(arm):
                    return llm_decider(client.path, request_seed_base(seed, arm), None,
                                       protocol=Protocol2())  # fmt: skip

                return run_seed(batch, seed, make, meta, arms, end,
                                log=lambda s: print(f"{model_name}/{s}", flush=True))  # fmt: skip
        except (Stalled, RuntimeError, OSError) as exc:
            if isinstance(exc, RuntimeError) and "balance" in str(exc):
                raise  # a ledger failure is a bug, not a transient fault
            print(f"{model_name}/s{seed}: attempt {attempt} interrupted: {exc!r}", flush=True)
            if attempt == ATTEMPTS + 1:
                raise
            time.sleep(20)


def status(out):
    for plan_path in sorted(out.glob("*/plan.json")):
        plan = json.loads(plan_path.read_text())
        if plan.get("stage") != "stage3":
            continue
        batch = plan_path.parent
        print(f"{batch.name}: {plan['model']} seeds {plan['seeds'][0]}-{plan['seeds'][-1]} "
              f"({len(plan['seeds'])}), {len(plan['arms'])} arms, end {plan['end']}")  # fmt: skip
        for seed in plan["seeds"]:
            root = batch / f"s{seed}"
            n = len(list(root.glob("*/[0-9][0-9].json")))
            if not n:
                continue
            done = (root / "summary.json").exists()
            line = f"  s{seed}: {n}/{plan['planned_unique_rounds_per_seed']}"
            if done:
                res = json.loads((root / "summary.json").read_text())
                line += "  joint builds: " + " ".join(
                    f"{arm}={res[arm]['windows']['post']['joint_builds']}" for arm in res
                )
            print(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--batch")
    parser.add_argument("--seeds", type=int, nargs="+", default=[SEEDS[0]])
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--smoke", action="store_true", help="One model round after the fork, two arms")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        status(args.out)
        return
    arms, end = STAGE3, END2
    if args.smoke:
        arms, end, args.seeds = STAGE3[:2], WARMUP + 1, [args.seeds[0]]
    name = args.batch or ("stage3-smoke-" if args.smoke else "stage3-") + (args.model or "controls")
    batch = args.out / name
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.controls:
            for seed in args.seeds:
                for policy in CONTROLS:
                    run_seed(batch / policy, seed, lambda arm, policy=policy: scripted(policy),
                             {"script": policy, "study": "stage3", "source": source()},
                             arms, end, log=lambda s: None)  # fmt: skip
            print(f"controls written under {batch}")
            return
        if not args.model:
            parser.error("--model or --controls required")
        plan = {"stage": "stage3", "model": args.model, "seeds": args.seeds,
                "arms": [a.as_dict() for a in arms], "end": end, "warmup": "fresh-explicit",
                "planned_unique_rounds_per_seed": planned(arms, end),
                "preregistration": "docs/plans/factory_v2_stage3.md"}  # fmt: skip
        write_plan(batch, plan)
        write_json(batch / "runner.json", {"pid": os.getpid(), "started": time.time(), "seeds": args.seeds})
        failed = []
        for seed in args.seeds:
            try:
                model_seed(batch, args.model, seed, arms, end)
            except Exception as exc:  # record and continue with the next planned seed
                write_json(batch / f"s{seed}" / "error.json", {"error": repr(exc), "time": time.time()})
                print(f"{args.model}/s{seed}: FAILED {exc!r}", flush=True)
                failed.append(seed)
                if "balance" in str(exc) or "diverged" in str(exc) or "changed" in str(exc):
                    raise
    status(args.out)
    if failed:
        raise SystemExit(f"failed seeds: {failed}")


if __name__ == "__main__":
    main()
