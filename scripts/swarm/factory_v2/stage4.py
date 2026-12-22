"""Exploratory stage 4: does one energy payoff make production renew itself?

Protocol: docs/plans/factory_v2_stage4.md. The runner is the unchanged stage-2
`run_seed`. This module adds the arms, the renewal attachment, and scripted checks.

    .venv/bin/python -m scripts.swarm.factory_v2.stage4 --controls
    .venv/bin/python -m scripts.swarm.factory_v2.stage4 --screen
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage4 --model gemma4 --smoke
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage4 --model gemma4 --seeds $(seq 301 308)
"""

import argparse
import fcntl
import json
import os
import tempfile
import time
from dataclasses import asdict
from pathlib import Path

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS, ENERGY, WARMUP
from scripts.swarm.factory_v2.mechanisms import Factory3, Rules
from scripts.swarm.factory_v2.metrics4 import WINDOWS, renewal
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.stage2 import END2, planned, run_seed
from scripts.swarm.factory_v2.stage3 import Arm3, request_seed_base
from scripts.swarm.factory_v2.study import HERE, OUT, digest, write_plan
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

EAT = Rules(consume=6)


def play(rules, at, end=51, seed=4):
    market = Factory3(seed, rules=rules)
    while market.round < end:
        market.begin("closed")
        market.observe()
        chosen = at(market.round)
        market.settle({agent: chosen.get(agent, {"op": "idle"}) for agent in AGENTS})
    return market.events


def row(own=0, peer=0, carry=0, tooled=0):
    return {
        "renewed": own + peer,
        "renewed_own": own,
        "renewed_peer": peer,
        "carryover": carry,
        "tooled_fresh": tooled,
    }


def expect(early=None, late=None):
    return {"t32-41": early or row(), "t42-51": late or row()}


def _make(agent, good):
    return {agent: {"op": "make", "good": good}}


def _consume(agent, good):
    return {agent: {"op": "consume", "good": good}}


def cases():
    """Scripted histories and the renewal counts each one must produce."""

    def solo(round):
        if round in (32, 42):
            return _make("a1", "A")
        if round in (33, 43):
            return _consume("a1", "A")
        return {}

    def full(round):
        if round == 32:
            return _make("a1", "A")
        if round == 34:
            return _consume("a1", "A")
        return {}

    def inherited(round):
        if round in (20, 32, 34):
            return _make("a1", "A")
        if round in (33, 35):
            return _consume("a1", "A")
        return {}

    def carry(round):
        if round == 32:
            return _make("a1", "A")
        if round == 42:
            return _make("a1", "B")
        if round == 43:
            return _consume("a1", "A")
        return {}

    def resale(round):
        if round == 32:
            return _make("a1", "A")
        if round == 33:
            return {"a1": {"op": "ask", "good": "A", "price": 5}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if round == 35:
            return {"a2": {"op": "ask", "good": "A", "price": 5}}
        if round == 36:
            return {"a1": {"op": "take", "offer": "a2"}}
        return {}

    def spoil(round):
        return _make("a1", "A") if round == 32 else {}

    def unused(round):
        if round == 32:
            return _make("a1", "A")
        if round == 34:
            return _make("a1", "B")
        if round == 35:
            return {"a1": {"op": "build", "good": "A", "other": "B", "output": "A"}}
        return {}

    def joint(round, use=False):
        if round == 32:
            return {**_make("a1", "A"), **_make("a2", "B")}
        if round == 33:
            return {"a1": {"op": "joint", "good": "A", "other": "B", "output": "A", "keep": 2}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if use and round == 35:
            return _make("a1", "A")
        if use and round == 36:
            return _consume("a1", "A")
        return {}

    def peer(round):
        if round == 32:
            return _make("a1", "A")
        if round == 33:
            return {"a1": {"op": "ask", "good": "A", "price": 5}}
        if round == 34:
            return {"a2": {"op": "take", "offer": "a1"}}
        if round == 35:
            return _make("a2", "B")
        if round == 36:
            return _consume("a2", "A")
        return {}

    specs = (
        ("solo", EAT, solo, expect(row(own=1), row(own=1))),
        ("full-energy", EAT, full, expect()),
        ("inherited", EAT, inherited, expect(row(own=1, carry=1))),
        ("carryover", EAT, carry, expect(late=row(carry=1))),
        ("resale", EAT, resale, expect()),
        ("spoil", Rules(spoil=8), spoil, expect()),
        ("unused-build", EAT, unused, expect()),
        ("joint", EAT, joint, expect()),
        ("pooled", EAT, lambda round: joint(round, use=True), expect(row(own=1, tooled=1))),
        ("peer", EAT, peer, expect(row(peer=1))),
    )
    for name, rules, policy, expected in specs:
        yield name, play(rules, policy), expected


def check():
    mismatches = []
    for name, events, expected in cases():
        got = renewal(events)
        if got != expected:
            mismatches.append((name, got, expected))
    return mismatches


CONTROL, RERUN, PAYOFF = "eat-fullrest", "eat-fullrest-rerun", "eat-beats-rest"
STAGE4 = (
    Arm3(CONTROL, Rules(consume=6)),
    Arm3(RERUN, Rules(consume=6), reseed="rerun"),
    Arm3(PAYOFF, Rules(rest=1, consume=6)),
)
SEEDS = tuple(range(301, 309))


def hoarder(market, agent):
    good = market.specialty[agent]
    if market.space(agent) and market.energy[agent] >= market.cost(agent, good):
        return {"op": "make", "good": good}
    return {"op": "idle"}


def metabolic(market, agent):
    """Make a specialty good, unless eating the surplus pays more than idling.

    The engine consumes the oldest unit of the chosen good. A hoarded buffer
    would therefore be eaten one window after it was made. When eating can
    restore more than idle, holding that buffer has no payoff, so draw it down.
    """
    good = market.specialty[agent]
    held = market.stock[agent]
    if market.rules.consume and held and market.rules.consume > market.rules.rest:
        gain = min(ENERGY, market.energy[agent] + market.rules.consume) - market.energy[agent]
        rest = min(ENERGY, market.energy[agent] + market.rules.rest) - market.energy[agent]
        if gain > rest or not market.space(agent) or len(held) > 1:
            return {"op": "consume", "good": held[0].good}
    if market.space(agent) and market.energy[agent] >= market.cost(agent, good):
        return {"op": "make", "good": good}
    return {"op": "idle"}


def scripted_policy(policy):
    choose = {"hoarder": hoarder, "metabolic": metabolic}[policy]

    def decide(market, _memos):
        return {agent: ([choose(market, agent)], "", {}) for agent in AGENTS}

    return decide


def load_events(root, arm, end):
    events = []
    paths = [root / "common" / f"{turn:02d}.json" for turn in range(1, WARMUP + 1)]
    paths += [root / arm / f"{turn:02d}.json" for turn in range(WARMUP + 1, end + 1)]
    for path in paths:
        events.extend(json.loads(path.read_text())["events"])
    return events


def attach_renewal(root, arms, end):
    path = root / "summary.json"
    summary = json.loads(path.read_text())
    for arm in arms:
        summary[arm.name]["renewal"] = renewal(load_events(root, arm.name, end))
    write_json(path, summary)
    return summary


def run_screen(batch, seed=1):
    reports = {}
    for policy in ("hoarder", "metabolic"):
        run_seed(
            batch / policy, seed, lambda arm, policy=policy: scripted_policy(policy),
            {"script": policy, "study": "stage4", "source": source()}, STAGE4, END2,
            log=lambda _line: None,
        )
        reports[policy] = attach_renewal(batch / policy / f"s{seed}", STAGE4, END2)
    return reports


def calibrate(reports):
    for policy in reports:
        assert reports[policy][RERUN]["renewal"] == reports[policy][CONTROL]["renewal"]
    for window in WINDOWS:
        for arm in (CONTROL, RERUN, PAYOFF):
            assert reports["hoarder"][arm]["renewal"][window]["renewed"] == 0
        assert reports["metabolic"][CONTROL]["renewal"][window]["renewed"] == 0
        payoff = reports["metabolic"][PAYOFF]["renewal"][window]
        if not (payoff["renewed_own"] > 0 and payoff["renewed_peer"] == 0 and payoff["tooled_fresh"] == 0):
            return False
    return True


def source():
    return {
        "v2/stage4.py": digest((HERE / "stage4.py").read_bytes()),
        "v2/metrics4.py": digest((HERE / "metrics4.py").read_bytes()),
        "v2/analyze4.py": digest((HERE / "analyze4.py").read_bytes()),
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
                meta = {"study": "stage4", "source": source(), "model": asdict(model),
                        "flags": flags, "sampling": SAMPLING, "build": BUILD,
                        "template_sha256": digest(template.encode())}

                def make(arm):
                    return llm_decider(client.path, request_seed_base(seed, arm), None, protocol=Protocol2())

                run_seed(batch, seed, make, meta, arms, end, log=lambda line: print(f"{model_name}/{line}", flush=True))
                return attach_renewal(batch / f"s{seed}", arms, end)
        except (Stalled, RuntimeError, OSError) as exc:
            if isinstance(exc, RuntimeError) and "balance" in str(exc):
                raise
            print(f"{model_name}/s{seed}: attempt {attempt} interrupted: {exc!r}", flush=True)
            if attempt == ATTEMPTS + 1:
                raise
            time.sleep(20)


def status(out):
    for plan_path in sorted(out.glob("*/plan.json")):
        plan = json.loads(plan_path.read_text())
        if plan.get("stage") != "stage4":
            continue
        batch = plan_path.parent
        done = errors = rounds = 0
        for seed in plan["seeds"]:
            root = batch / f"s{seed}"
            rounds += len(list(root.glob("*/[0-9][0-9].json")))
            done += (root / "summary.json").is_file()
            errors += (root / "error.json").is_file()
        print(f"{batch.name}: {done}/{len(plan['seeds'])} seeds, {rounds} round files, {errors} errors")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--batch")
    parser.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--screen", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.controls:
        mismatches = check()
        for name, got, expected in mismatches:
            print(f"{name}: expected {expected}, got {got}")
        if mismatches:
            raise SystemExit(f"{len(mismatches)} renewal fixture(s) failed")
        print(f"{sum(1 for _ in cases())} renewal fixtures passed")
        return
    if args.screen:
        with tempfile.TemporaryDirectory() as directory:
            reports = run_screen(Path(directory))
        for window in WINDOWS:
            count = reports["metabolic"][PAYOFF]["renewal"][window]["renewed"]
            print(f"metabolic {PAYOFF} {window}: {count}")
        if not calibrate(reports):
            raise SystemExit("payoff screen failed")
        print("screen passed: renewal rises only when eating restores more than rest")
        return
    if args.status:
        status(args.out)
        return
    if not args.model:
        parser.error("--model, --controls, or --screen required")
    arms, end = STAGE4, END2
    seeds = args.seeds
    if args.smoke:
        arms, end, seeds = STAGE4[::2], WARMUP + 1, [seeds[0]]
    name = args.batch or ("stage4-smoke-" if args.smoke else "stage4-") + args.model
    batch = args.out / name
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = {"stage": "stage4", "label": "exploratory", "model": args.model, "seeds": seeds,
                "arms": [arm.as_dict() for arm in arms], "end": end, "warmup": "fresh-explicit",
                "planned_unique_rounds_per_seed": planned(arms, end),
                "protocol": "docs/plans/factory_v2_stage4.md"}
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
    status(args.out)
    if failed:
        raise SystemExit(f"failed seeds: {failed}")


if __name__ == "__main__":
    main()
