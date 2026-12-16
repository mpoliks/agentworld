"""Factory V2 stage 2: uses for goods, one mechanism at a time, on the frozen explicit interface.

Each seed runs a fresh warmup (turns 1-8) under the explicit interface with V1 rules, then
forks every arm at turn 9 with outside orders and grants withdrawn on V1's taper. Arms differ
only in the rules switched on at the fork (disclosed once). Horizon extends to turn 51.

    .venv/bin/python -m scripts.swarm.factory_v2.stage2 --controls --seeds 1   # CPU fixtures
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage2 --model gemma4 --smoke
    .venv/bin/python -u -m scripts.swarm.factory_v2.stage2 --model gemma4 --seeds 101 102 ...
    .venv/bin/python -m scripts.swarm.factory_v2.stage2 --status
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
from scripts.swarm.factory_v2.engine import state, state_digest
from scripts.swarm.factory_v2.mechanisms import Factory3, Rules
from scripts.swarm.factory_v2.metrics2 import summary
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.study import (
    HERE,
    OUT,
    V1_FILES,
    checked,
    digest,
    exogenous,
    rows_from,
    v2_control,
    write_plan,
)
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

END2 = 51
V2_FILES = ("__init__.py", "config.py", "engine.py", "protocol.py", "metrics.py", "study.py",
            "mechanisms.py", "protocol2.py", "metrics2.py", "stage2.py")  # fmt: skip


@dataclass(frozen=True)
class Arm:
    name: str
    rules: Rules
    funding: str = "closed"
    storage: int = 6

    def as_dict(self):
        return {"name": self.name, "funding": self.funding, "storage": self.storage,
                "rules": asdict(self.rules)}  # fmt: skip


STAGE2 = (
    Arm("control", Rules()),
    Arm("scrap", Rules(scrap=True)),
    Arm("spoil8", Rules(spoil=8)),
    Arm("slowrest", Rules(rest=2)),
    Arm("slowrest-eat", Rules(rest=2, consume=6)),
    Arm("eat-fullrest", Rules(consume=6)),  # placebo: consumption with no energy advantage
    Arm("scrap-slowrest-eat", Rules(scrap=True, rest=2, consume=6)),
)


def control2(policy, m, a):
    """Calibration fixtures. 'eater' consumes when energy is low and a unit is held."""
    if policy == "eater":
        if m.rules.consume and (m.energy[a] < 4 or not m.space(a)) and m.stock[a]:
            return {"op": "consume", "good": m.stock[a][0].good}
        if m.rules.scrap and not m.space(a):
            return {"op": "scrap", "good": m.stock[a][0].good}
        g = m.specialty[a]
        return {"op": "make", "good": g} if m.space(a) and m.energy[a] >= m.cost(a, g) else {"op": "idle"}
    return v2_control(policy, m, a)


def scripted(policy):
    def decide(m, memos):
        return {a: ([control2(policy, m, a)], "", {}) for a in AGENTS}

    return decide


def protocol(seed, metadata, arms, end):
    prompts, schemas = {}, {}
    for arm in arms:
        m = Factory3(seed, arm.storage, arm.rules)
        p = Protocol2()
        prompts[arm.name] = digest(json.dumps([p.system_prompt(m, a) for a in AGENTS]).encode())
        schemas[arm.name] = digest(json.dumps(p.schema(m)).encode())
    return {
        "stage": 2,
        "seed": seed,
        "policy": metadata,
        "source": {
            **{f"v1/{n}": digest((HERE.parent / n).read_bytes()) for n in V1_FILES},
            **{f"v2/{n}": digest((HERE / n).read_bytes()) for n in V2_FILES},
        },
        "interface": "explicit (frozen after stage 1)",
        "warmup": "fresh, explicit interface, V1 rules, storage 6",
        "arms": [arm.as_dict() for arm in arms],
        "end": end,
        "prompt_sha256": prompts,
        "schema_sha256": schemas,
        "exogenous_sha256": exogenous(seed, arms, end),
        "planned_unique_rounds": planned(arms, end),
    }


def planned(arms, end):
    return WARMUP + len(arms) * (end - WARMUP)


def play_round(m, path, previous, decide, funding, log, before_observe=None):
    """Replay a saved round (verifying it) or decide and save it. Returns (raw, turns, diag)."""
    before = len(m.events)
    m.begin(funding)
    if before_observe:
        before_observe(m)
    m.observe()
    saved = None
    if path.exists():
        raw = path.read_bytes()
        saved = json.loads(raw)
        if saved["previous"] != previous:
            raise ValueError(f"Wrong checkpoint ancestry: {path}")
        turns = saved["turns"]
    else:
        turns = decide()(m, m.memo)
        checked(turns, m.round)
    m.settle({a: turns[a][0][0] for a in AGENTS})
    m.memo = {a: turns[a][1] for a in AGENTS}
    diag = rows_from(m.round, m)
    if saved is not None:
        if m.events[before:] != saved["events"] or m.receipts != saved["receipts"]:
            raise ValueError(f"Replay diverged at {path}")
    else:
        path.parent.mkdir(exist_ok=True)
        write_json(path, {"previous": previous, "turns": turns, "events": m.events[before:],
                          "receipts": m.receipts, "diagnostics": diag})  # fmt: skip
        raw = path.read_bytes()
        log(path)
    return raw, turns, diag


def run_seed(batch, seed, make_decider, metadata, arms=STAGE2, end=END2, log=print):
    root = batch / f"s{seed}"
    root.mkdir(parents=True, exist_ok=True)
    cfg = protocol(seed, metadata, arms, end)
    manifest = root / "manifest.json"
    if manifest.exists():
        if json.loads(manifest.read_text()) != cfg:
            raise ValueError(f"Study changed; use a fresh batch: {root}")
    else:
        write_json(manifest, cfg)
    total = cfg["planned_unique_rounds"]
    count = [sum(1 for _ in root.glob("*/[0-9][0-9].json"))]
    start, fresh = time.monotonic(), [0]

    def saved(path):
        count[0] += 1
        fresh[0] += 1
        rate = (time.monotonic() - start) / fresh[0]
        log(f"s{seed}/{path.parent.name} saved turn {int(path.stem)} "
            f"({count[0]}/{total}, {rate:.1f}s/round)")  # fmt: skip

    def warm(decide):
        m = Factory3(seed)
        m.memo = dict.fromkeys(AGENTS, "")
        previous = digest(manifest.read_bytes())
        for t in range(1, WARMUP + 1):
            raw, _, _ = play_round(m, root / "common" / f"{t:02d}.json", previous, decide,
                                   "closed", saved)  # fmt: skip
            previous = digest(raw)
        return m

    cache = {}

    def base_decider():
        cache.setdefault("base", make_decider(Arm("warmup", Rules())))
        return cache["base"]

    base = warm(base_decider)
    fork_path = root / "fork.json"
    snap = {"digest": state_digest(base), "state": state(base)}
    if fork_path.exists():
        if json.loads(fork_path.read_text())["digest"] != snap["digest"]:
            raise ValueError("Pre-fork state differs from saved snapshot")
    else:
        write_json(fork_path, snap)
    fork_sha = digest(fork_path.read_bytes())
    results = {}
    for arm in arms:
        m = warm(None)
        if state_digest(m) != snap["digest"]:
            raise ValueError(f"{arm.name}: pre-fork state not identical")
        previous, rows = fork_sha, []
        arm_decider = {}

        def decide(arm=arm, arm_decider=arm_decider):
            arm_decider.setdefault("d", make_decider(arm))
            return arm_decider["d"]

        for t in range(WARMUP + 1, end + 1):
            hook = (lambda m, arm=arm: m.set_rules(arm.rules)) if t == WARMUP + 1 else None
            raw, turns, diag = play_round(m, root / arm.name / f"{t:02d}.json", previous, decide,
                                          arm.funding, saved, hook)  # fmt: skip
            previous = digest(raw)
            rows.extend({"round": t, "agent": a, "op": turns[a][0][0].get("op"), **diag[a]}
                        for a in AGENTS)  # fmt: skip
        results[arm.name] = summary(rows, m.events, end)
        write_json(root / arm.name / "metrics.json", results[arm.name])
    write_json(root / "summary.json", results)
    return results


def model_seed(batch, model_name, seed, arms, end):
    flags = server_flags(len(AGENTS))
    model = MODELS[model_name]
    path = CACHE / model.filename
    verify(path, model)
    for attempt in range(1, ATTEMPTS + 2):
        log_path = batch / f"s{seed}-try{attempt}.log"
        try:
            with worker(path, log_path, flags) as (client, template):
                meta = {"model": asdict(model), "flags": flags, "sampling": SAMPLING,
                        "build": BUILD, "template_sha256": digest(template.encode())}  # fmt: skip

                def make(arm):
                    return llm_decider(client.path, seed, None, protocol=Protocol2())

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
        if plan.get("stage") != "stage2":
            continue
        batch = plan_path.parent
        print(f"{batch.name}: {plan['model']} seeds {plan['seeds']}, {len(plan['arms'])} arms, end {plan['end']}")
        for seed in plan["seeds"]:
            root = batch / f"s{seed}"
            n = len(list(root.glob("*/[0-9][0-9].json")))
            done = (root / "summary.json").exists()
            print(f"  s{seed}: {n}/{plan['planned_unique_rounds_per_seed']}" + (" complete" if done else ""))
            if done:
                for arm, res in json.loads((root / "summary.json").read_text()).items():
                    w = res["windows"]["post"]
                    print(f"    {arm:20s} made={w['units_made']} used={w['made_then_used']} "
                          f"consumed={w['consumed']} scrapped={w['scrapped']} spoiled={w['spoiled']} "
                          f"peer_sales={w['peer_sales']} tools={w['tools_built']} "
                          f"tooled={w['tooled_units']} full={w['fraction_full']}")  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--batch")
    parser.add_argument("--seeds", type=int, nargs="+", default=[101])
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--smoke", action="store_true", help="One model round after the fork")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        status(args.out)
        return
    arms, end = STAGE2, END2
    if args.smoke:
        arms, end, args.seeds = (STAGE2[-1],), WARMUP + 1, [args.seeds[0]]
    name = args.batch or ("stage2-smoke-" if args.smoke else "stage2-") + (args.model or "controls")
    batch = args.out / name
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.controls:
            for seed in args.seeds:
                for policy in ("idle", "direct", "resell", "renew", "compact", "stockpiler", "consumer", "eater"):
                    run_seed(batch / policy, seed, lambda arm, policy=policy: scripted(policy),
                             {"script": policy}, arms, end, log=lambda s: None)  # fmt: skip
            print(f"controls written under {batch}")
            return
        if not args.model:
            parser.error("--model or --controls required")
        plan = {"stage": "stage2", "model": args.model, "seeds": args.seeds,
                "arms": [a.as_dict() for a in arms], "end": end, "warmup": "fresh-explicit",
                "planned_unique_rounds_per_seed": planned(arms, end)}  # fmt: skip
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
