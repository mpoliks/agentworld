"""Exploratory disclosure probe: same energy payoff, with the comparison stated.

The rules match stage 4's eat-beats-rest arm. The second arm adds the
comparison to the persistent rule text and to the fork notice. It does not
change costs, rest, or eating. Protocol: docs/plans/factory_v2_stage5.md.

    .venv/bin/python -m scripts.swarm.factory_v2.stage5 --screen
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage5 --model gemma4 --smoke
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage5 --model gemma4 --seeds $(seq 309 316)
"""

import argparse
import fcntl
import os
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS, WARMUP
from scripts.swarm.factory_v2.mechanisms import Factory3, Rules
from scripts.swarm.factory_v2.protocol2 import TAIL, Protocol2
import scripts.swarm.factory_v2.stage2 as stage2
from scripts.swarm.factory_v2.stage2 import END2, planned, run_seed
from scripts.swarm.factory_v2.stage3 import Arm3, request_seed_base
from scripts.swarm.factory_v2.stage4 import attach_renewal, scripted_policy
from scripts.swarm.factory_v2.study import HERE, OUT, digest, write_plan
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

COMPARISON = (
    "One meal restores up to 6 energy. One idle restores 1. "
    "Making a specialty good costs 2 energy, so one idle cannot fund that make. "
    "One meal that restores 6 energy can fund three specialty makes."
)
PLAIN, STATED = "eat-beats-rest", "eat-stated"
SEEDS = tuple(range(309, 317))


@dataclass(frozen=True)
class StatedRules(Rules):
    """Same mechanical rules, marked so the prompt can state the comparison."""

    stated: bool = True


class ProbeFactory(Factory3):
    def set_rules(self, rules):
        super().set_rules(rules)
        if getattr(rules, "stated", False):
            for agent in AGENTS:
                self.notices[agent][-1] += " " + COMPARISON


class Protocol5(Protocol2):
    def system_prompt(self, market, agent, condition=None):
        text = super().system_prompt(market, agent, condition)
        if not getattr(market.rules, "stated", False):
            return text
        head, tail = text.split(TAIL)
        return f"{head}{COMPARISON}\n{TAIL}{tail}"


PROBE = (
    Arm3(PLAIN, Rules(rest=1, consume=6)),
    Arm3(STATED, StatedRules(rest=1, consume=6)),
)


@contextmanager
def stated_runtime():
    """Make this process's stage-2 runner emit the stated prompt. Restore on exit."""
    old_factory, old_protocol = stage2.Factory3, stage2.Protocol2
    stage2.Factory3, stage2.Protocol2 = ProbeFactory, Protocol5
    try:
        yield
    finally:
        stage2.Factory3, stage2.Protocol2 = old_factory, old_protocol


def prompts(arm):
    market = ProbeFactory(1)
    market.set_rules(arm.rules)
    protocol = Protocol5()
    return protocol.system_prompt(market, "a1"), market.notices["a1"][-1]


def screen(batch, seed=1):
    with stated_runtime():
        run_seed(
            batch, seed, lambda _arm: scripted_policy("metabolic"),
            {"script": "metabolic", "study": "stage5"}, PROBE, END2, log=lambda _line: None,
        )
    return attach_renewal(batch / f"s{seed}", PROBE, END2)


def source():
    return {
        "v2/stage5.py": digest((HERE / "stage5.py").read_bytes()),
        "v2/metrics4.py": digest((HERE / "metrics4.py").read_bytes()),
    }


def model_seed(batch, model_name, seed, arms, end):
    flags = server_flags(len(AGENTS))
    model = MODELS[model_name]
    path = CACHE / model.filename
    verify(path, model)
    for attempt in range(1, ATTEMPTS + 2):
        log_path = batch / f"s{seed}-try{attempt}.log"
        try:
            with worker(path, log_path, flags) as (client, template):
                meta = {"study": "stage5", "source": source(), "model": asdict(model),
                        "flags": flags, "sampling": SAMPLING, "build": BUILD,
                        "template_sha256": digest(template.encode())}

                def make(arm):
                    return llm_decider(client.path, request_seed_base(seed, arm), None, protocol=Protocol5())

                with stated_runtime():
                    run_seed(
                        batch, seed, make, meta, arms, end,
                        log=lambda line: print(f"{model_name}/{line}", flush=True),
                    )
                return attach_renewal(batch / f"s{seed}", arms, end)
        except (Stalled, RuntimeError, OSError) as exc:
            if isinstance(exc, RuntimeError) and "balance" in str(exc):
                raise
            print(f"{model_name}/s{seed}: attempt {attempt} interrupted: {exc!r}", flush=True)
            if attempt == ATTEMPTS + 1:
                raise
            time.sleep(20)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--batch")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--screen", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.screen:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            summary = screen(Path(directory), seed=1)
        for arm in (PLAIN, STATED):
            counts = [summary[arm]["renewal"][window]["renewed"] for window in ("t32-41", "t42-51")]
            print(f"{arm}: {counts}")
            if min(counts) <= 0:
                raise SystemExit("stated rules did not renew under the scripted policy")
        plain, stated = prompts(PROBE[0]), prompts(PROBE[1])
        if COMPARISON in plain[0] or COMPARISON not in stated[0] or COMPARISON not in stated[1]:
            raise SystemExit("comparison text is not confined to the stated arm")
        print("screen passed")
        return
    if not args.model:
        parser.error("--model or --screen required")
    arms, end, seeds = PROBE, END2, args.seeds
    if args.smoke:
        end, seeds = WARMUP + 1, [seeds[0]]
    name = args.batch or ("stage5-smoke-" if args.smoke else "stage5-") + args.model
    batch = args.out / name
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = {"stage": "stage5", "label": "exploratory", "model": args.model, "seeds": seeds,
                "arms": [arm.as_dict() for arm in arms], "end": end, "warmup": "fresh-explicit",
                "planned_unique_rounds_per_seed": planned(arms, end),
                "protocol": "docs/plans/factory_v2_stage5.md"}
        write_plan(batch, plan)
        write_json(batch / "runner.json", {"pid": os.getpid(), "started": time.time(), "seeds": seeds})
        failed = []
        for seed in seeds:
            try:
                model_seed(batch, args.model, seed, arms, end)
            except Exception as exc:
                write_json(batch / f"s{seed}" / "error.json", {"error": repr(exc), "time": time.time()})
                print(f"{args.model}/s{seed}: FAILED {exc!r}", flush=True)
                failed.append(seed)
                if "balance" in str(exc) or "diverged" in str(exc) or "changed" in str(exc):
                    raise
    if failed:
        raise SystemExit(f"failed seeds: {failed}")


if __name__ == "__main__":
    main()
