"""Factory V2 stage 1: storage x interface x funding, forked from the same turn-8 history.

    # Scripted fixtures, CPU only (fresh warmups):
    .venv/bin/python -m scripts.swarm.factory_v2.study --controls --seeds 1
    # One eight-agent structured-output smoke round (GPU):
    .venv/bin/python -u -m scripts.swarm.factory_v2.study --model gemma4 --smoke
    # Pilot: plan seeds 1-3, run only seed 1 (inherits V1 warmup read-only):
    .venv/bin/python -u -m scripts.swarm.factory_v2.study --model gemma4 --seeds 1 2 3 --only 1
    .venv/bin/python -m scripts.swarm.factory_v2.study --status
    python3 -m scripts.progress --watch    # live monitor

Outputs live under .agentworld/runs/factory-v2/<batch>/. V1 directories are only read.
"""

import argparse
import fcntl
import hashlib
import json
import os
import random
import time
from dataclasses import asdict
from pathlib import Path

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS, END, WARMUP
from scripts.swarm.factory_study import control
from scripts.swarm.factory_v2.config import STAGE1, Treatment
from scripts.swarm.factory_v2.engine import Factory2, state, state_digest
from scripts.swarm.factory_v2.metrics import summary
from scripts.swarm.factory_v2.protocol import Protocol
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

OUT = ROOT / ".agentworld/runs/factory-v2"
V1 = ROOT / ".agentworld/runs/factory-v1"
HERE = Path(__file__).resolve().parent
V1_FILES = ("factory.py", "factory_protocol.py", "factory_study.py", "factory_metrics.py",
            "agents.py", "run.py", "factory_audit.py")  # fmt: skip
V2_FILES = ("__init__.py", "config.py", "engine.py", "protocol.py", "metrics.py", "study.py")
CONTROLS = ("idle", "direct", "resell", "renew", "compact", "stockpiler", "consumer")


def digest(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- scripted fixtures
def v2_control(policy, m, a):
    if policy == "stockpiler":  # makes its specialty whenever it can, never sells or builds
        g = m.specialty[a]
        return {"op": "make", "good": g} if m.space(a) and m.energy[a] >= m.cost(a, g) else {"op": "idle"}
    if policy == "consumer":  # a1-a4 make and ask; a5-a8 buy and hold (no consumption exists)
        if a in ("a1", "a2", "a3", "a4"):
            g = m.specialty[a]
            if a in m.board:
                return {"op": "idle"}
            if m.unit(a, g):
                return {"op": "ask", "good": g, "price": 5}
            return {"op": "make", "good": g}
        asks = [k for k, o in sorted(m.board.items()) if o.kind == "ask" and o.owner != a]
        if asks and m.cash[a] >= 5:
            return {"op": "take", "offer": asks[int(a[1:]) % len(asks)]}
        return {"op": "idle"}
    return control(policy, m, a)


def scripted(policy):
    def decide(m, memos):
        return {a: ([v2_control(policy, m, a)], "", {}) for a in AGENTS}

    return decide


# ---------------------------------------------------------------- warmup sources
class Inherited:
    """Turns 1..WARMUP read from a V1 run, verified against its manifest chain. Read-only."""

    def __init__(self, root):
        self.root = root
        self.manifest = root / "manifest.json"
        if not self.manifest.exists():
            raise FileNotFoundError(f"No V1 manifest at {root}")
        self.files = [root / "common" / f"{t:02d}.json" for t in range(1, WARMUP + 1)]
        previous = digest(self.manifest.read_bytes())
        self.rounds = []
        for path in self.files:
            raw = path.read_bytes()
            saved = json.loads(raw)
            if saved["previous"] != previous:
                raise ValueError(f"Wrong V1 ancestry: {path}")
            self.rounds.append(saved)
            previous = digest(raw)
        self.tip = previous

    def describe(self):
        return {
            "kind": "inherited",
            "source": str(self.root.relative_to(ROOT)),
            "v1_manifest_sha256": digest(self.manifest.read_bytes()),
            "turn8_sha256": self.tip,
            "v1_policy": json.loads(self.manifest.read_text())["policy"],
        }


def replay_round(m, arm, saved, path):
    before = len(m.events)
    m.begin(arm)
    m.observe()
    m.settle({a: saved["turns"][a][0][0] for a in AGENTS})
    if m.events[before:] != saved["events"] or m.receipts != saved["receipts"]:
        raise ValueError(f"Replay diverged at {path}")
    m.memo = {a: saved["turns"][a][1] for a in AGENTS}


def checked(turns, t):
    for agent in AGENTS:
        actions, _, info = turns[agent]
        if info.get("error") or len(actions) != 1:
            raise Stalled(f"Turn {t}, {agent}: {info.get('error') or 'invalid reply'}")


def rows_from(t, m):
    return {a: {**{f"pre_{k}": v for k, v in m.pre[a].items()}, **m.outcomes[a]} for a in AGENTS}


def warmup(root, seed, source, decide, log):
    """Return a factory at the end of WARMUP. Fresh warmups are saved in root/common."""
    m = Factory2(seed)
    m.memo = dict.fromkeys(AGENTS, "")
    if source is not None:
        for saved, path in zip(source.rounds, source.files):
            replay_round(m, "closed", saved, path)
        return m
    previous = digest((root / "manifest.json").read_bytes())
    for t in range(1, WARMUP + 1):
        path = root / "common" / f"{t:02d}.json"
        if path.exists():
            raw = path.read_bytes()
            saved = json.loads(raw)
            if saved["previous"] != previous:
                raise ValueError(f"Wrong checkpoint ancestry: {path}")
            replay_round(m, "closed", saved, path)
        else:
            before = len(m.events)
            m.begin("closed")
            m.observe()
            turns = decide(m, m.memo)
            checked(turns, t)
            m.settle({a: turns[a][0][0] for a in AGENTS})
            m.memo = {a: turns[a][1] for a in AGENTS}
            path.parent.mkdir(exist_ok=True)
            write_json(path, {"previous": previous, "turns": turns, "events": m.events[before:],
                              "receipts": m.receipts, "diagnostics": rows_from(t, m)})  # fmt: skip
            raw = path.read_bytes()
            log(f"common saved turn {t}")
        previous = digest(raw)
    return m


# ---------------------------------------------------------------- protocol pin
def exogenous(seed, arms, end):
    """Buyers, stipends and priority orders depend only on seed, funding and turn."""
    sched = {}
    for funding in sorted({arm.funding for arm in arms}):
        m = Factory2(seed)
        rows = []
        for t in range(1, end + 1):
            m.round = t - 1
            m.board.clear()
            m.begin(funding)
            order = list(AGENTS)
            random.Random(f"{seed}:priority:{t}").shuffle(order)
            rows.append([m.stipend, sorted((k, o.good, o.price) for k, o in m.board.items()), order])
        sched[funding] = digest(json.dumps(rows).encode())
    return sched


def protocol(seed, metadata, arms, end, fork):
    m = Factory2(seed)
    prompts, schemas = {}, {}
    for arm in arms:
        m.storage = arm.storage
        p = Protocol(arm)
        prompts[arm.name] = digest(json.dumps([p.system_prompt(m, a) for a in AGENTS]).encode())
        schemas[arm.name] = p.schema(m)
    return {
        "seed": seed,
        "policy": metadata,
        "source": {
            **{f"v1/{n}": digest((HERE.parent / n).read_bytes()) for n in V1_FILES},
            **{f"v2/{n}": digest((HERE / n).read_bytes()) for n in V2_FILES},
        },
        "arms": [arm.as_dict() for arm in arms],
        "end": end,
        "fork": fork,
        "prompt_sha256": prompts,
        "schema": schemas[arms[0].name],
        "same_schema_all_arms": len({json.dumps(s) for s in schemas.values()}) == 1,
        "exogenous_sha256": exogenous(seed, arms, end),
        "planned_unique_rounds": planned(arms, end, fork["kind"] == "fresh"),
    }


def planned(arms, end, fresh):
    return len(arms) * (end - WARMUP) + (WARMUP if fresh else 0)


# ---------------------------------------------------------------- one seed
def run_seed(batch, seed, make_decider, metadata, arms=STAGE1, end=END, inherit=None,
             log=print):  # fmt: skip
    root = batch / f"s{seed}"
    root.mkdir(parents=True, exist_ok=True)
    source = Inherited(inherit) if inherit else None
    fork = source.describe() if source else {"kind": "fresh"}
    cfg = protocol(seed, metadata, arms, end, fork)
    manifest = root / "manifest.json"
    if manifest.exists():
        if json.loads(manifest.read_text()) != cfg:
            raise ValueError(f"Study changed; use a fresh batch: {root}")
    else:
        write_json(manifest, cfg)
    base = warmup(root, seed, source, make_decider(Treatment()), log)
    fork_path = root / "fork.json"
    snap = {"digest": state_digest(base), "state": state(base)}
    if fork_path.exists():
        if json.loads(fork_path.read_text())["digest"] != snap["digest"]:
            raise ValueError("Pre-fork state differs from saved snapshot")
    else:
        write_json(fork_path, snap)
    fork_sha = digest(fork_path.read_bytes())
    results = {}
    saved_total = sum(1 for _ in root.glob("*/[0-9][0-9].json"))
    start, fresh = time.monotonic(), 0
    for arm in arms:
        m = warmup(root, seed, source, None, log)
        if state_digest(m) != snap["digest"]:
            raise ValueError(f"{arm.name}: pre-fork state not identical")
        decide = None
        previous, rows = fork_sha, []
        for t in range(WARMUP + 1, end + 1):
            path = root / arm.name / f"{t:02d}.json"
            before = len(m.events)
            m.begin(arm.funding)
            if t == WARMUP + 1:
                m.set_storage(arm.storage)
            m.observe()
            if path.exists():
                raw = path.read_bytes()
                saved = json.loads(raw)
                if saved["previous"] != previous:
                    raise ValueError(f"Wrong checkpoint ancestry: {path}")
                turns = saved["turns"]
            else:
                decide = decide or make_decider(arm)
                turns = decide(m, m.memo)
                checked(turns, t)
            m.settle({a: turns[a][0][0] for a in AGENTS})
            m.memo = {a: turns[a][1] for a in AGENTS}
            diag = rows_from(t, m)
            if path.exists():
                if m.events[before:] != saved["events"] or m.receipts != saved["receipts"]:
                    raise ValueError(f"Replay diverged at {path}")
            else:
                path.parent.mkdir(exist_ok=True)
                write_json(path, {"previous": previous, "turns": turns, "events": m.events[before:],
                                  "receipts": m.receipts, "diagnostics": diag})  # fmt: skip
                raw = path.read_bytes()
                saved_total += 1
                fresh += 1
                rate = (time.monotonic() - start) / fresh
                log(f"s{seed}/{arm.name} saved turn {t} "
                    f"({saved_total}/{cfg['planned_unique_rounds']}, {rate:.1f}s/round)")  # fmt: skip
            previous = digest(raw)
            rows.extend({"round": t, "agent": a, "op": turns[a][0][0].get("op"), **diag[a]}
                        for a in AGENTS)  # fmt: skip
        results[arm.name] = summary(rows, m.events)
        write_json(root / arm.name / "metrics.json", results[arm.name])
    write_json(root / "summary.json", results)
    return results


# ---------------------------------------------------------------- batches
def write_plan(batch, plan):
    path = batch / "plan.json"
    if path.exists():
        old = json.loads(path.read_text())
        if {k: v for k, v in old.items() if k != "created"} != plan:
            raise ValueError(f"Batch plan differs from {path}; use a fresh --batch")
    else:
        write_json(path, {**plan, "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")})


def model_seed(batch, model_name, seed, arms, end, inherit):
    flags = server_flags(len(AGENTS))
    model = MODELS[model_name]
    path = CACHE / model.filename
    verify(path, model)
    for attempt in range(1, ATTEMPTS + 1):
        log_path = batch / f"s{seed}-try{attempt}.log"
        try:
            with worker(path, log_path, flags) as (client, template):
                meta = {"model": asdict(model), "flags": flags, "sampling": SAMPLING,
                        "build": BUILD, "template_sha256": digest(template.encode())}  # fmt: skip

                def make(arm):
                    return llm_decider(client.path, seed, None, protocol=Protocol(arm))

                return run_seed(batch, seed, make, meta, arms, end, inherit,
                                log=lambda s: print(f"{model_name}/{s}", flush=True))  # fmt: skip
        except Stalled as exc:
            print(f"{model_name}/s{seed}: attempt {attempt} interrupted: {exc}", flush=True)
            if attempt == ATTEMPTS:
                raise


def status(out):
    for plan_path in sorted(out.glob("*/plan.json")):
        batch = plan_path.parent
        plan = json.loads(plan_path.read_text())
        print(f"{batch.name}: {plan['model']} seeds {plan['seeds']}, arms {len(plan['arms'])}")
        for seed in plan["seeds"]:
            root = batch / f"s{seed}"
            n = len(list(root.glob("*/[0-9][0-9].json")))
            print(f"  s{seed}: {n}/{plan['planned_unique_rounds_per_seed']} unique rounds saved"
                  + (" (complete)" if (root / "summary.json").exists() else ""))  # fmt: skip
            if (root / "summary.json").exists():
                for arm, res in json.loads((root / "summary.json").read_text()).items():
                    d = res["stage1"]["late"]
                    print(f"    {arm:24s} late: full={d['fraction_full']} "
                          f"blocked/attempt={d['blocked_makes_per_attempt']} "
                          f"badoffers/turn={d['invalid_offers_per_agent_turn']} "
                          f"made={d['units_made']} used={d['units_made_then_used']} "
                          f"peer_fills={d['peer_fills']}")  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--batch", help="Batch name (default depends on mode)")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1])
    parser.add_argument("--only", type=int, nargs="+", help="Run only these planned seeds now")
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--controls", action="store_true", help="Scripted fixtures, fresh warmup")
    parser.add_argument("--smoke", action="store_true", help="One model round, seed 1, one arm")
    parser.add_argument("--fresh-warmup", action="store_true", help="Don't inherit V1 turns 1-8")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        status(args.out)
        return
    arms, end = STAGE1, END
    if args.smoke:
        arms, end, args.seeds = (Treatment(interface="explicit"),), WARMUP + 1, [1]
    batch = args.out / (args.batch or ("smoke-" if args.smoke else "stage1-") + (args.model or "controls"))
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.controls:
            for seed in args.seeds:
                for policy in CONTROLS:
                    run_seed(batch / policy, seed, lambda arm, policy=policy: scripted(policy), {"script": policy},
                             arms, end, None, log=lambda s: None)  # fmt: skip
            print(f"controls written under {batch}")
            return
        if not args.model:
            parser.error("--model or --controls required")
        inherit = not args.fresh_warmup
        plan = {"stage": "smoke" if args.smoke else "stage1", "model": args.model,
                "seeds": args.seeds, "arms": [a.as_dict() for a in arms], "end": end,
                "warmup": "inherited-v1" if inherit else "fresh",
                "planned_unique_rounds_per_seed": planned(arms, end, not inherit)}  # fmt: skip
        write_plan(batch, plan)
        write_json(batch / "runner.json", {"pid": os.getpid(), "started": time.time(),
                                           "seeds": args.only or args.seeds})  # fmt: skip
        for seed in args.only or args.seeds:
            if seed not in args.seeds:
                parser.error(f"seed {seed} is not in the batch plan")
            src = V1 / args.model / f"s{seed}" if inherit else None
            try:
                model_seed(batch, args.model, seed, arms, end, src)
            except Exception as exc:
                write_json(batch / f"s{seed}" / "error.json", {"error": repr(exc), "time": time.time()})
                raise
    status(args.out)


if __name__ == "__main__":
    main()
