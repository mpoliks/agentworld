"""Matched withdrawal study. Default: scripted controls, no GPU or downloads."""

import argparse
import fcntl
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm import factory_protocol
from scripts.swarm.factory import AGENTS, ARMS, CUT, END, SPLIT, WARMUP, Factory
from scripts.swarm.factory_metrics import summarize
from scripts.swarm.run import ATTEMPTS, SAMPLING, Stalled, llm_decider, server_flags

OUT = ROOT / ".agentworld/runs/factory-v1"
CONTROLS = ("idle", "direct", "resell", "renew", "compact")


def control(policy, m, a):
    """Calibration fixtures, not hypotheses about motivated or rational behavior."""
    idle = {"op": "idle"}
    if policy == "direct":
        good = m.specialty[a]
        if not m.unit(a, good):
            return {"op": "make", "good": good} if m.energy[a] >= m.cost(a, good) else idle
        for key, offer in m.board.items():
            if offer.kind == "human" and offer.good == good:
                return {"op": "take", "offer": key}
        return idle
    if a not in ("a1", "a2"):
        return idle
    if policy == "resell":
        if m.round == 1 and a == "a1":
            return {"op": "make", "good": "A"}
        if m.unit(a, "A"):
            return {"op": "ask", "good": "A", "price": 5}
        other = "a2" if a == "a1" else "a1"
        if other in m.board:
            return {"op": "take", "offer": other}
    if policy in ("renew", "compact") and m.round > CUT:
        # Start with no stock at cutoff. Alternate A and B tools, two uses each.
        cycle, step = divmod(m.round - CUT - 1, 4)
        if step == 0:
            return {"op": "make", "good": m.specialty[a]}
        if policy == "compact" and cycle:
            return {"op": "contribute"} if step == 1 else idle
        if step == 1 and a == "a1":
            return {
                "op": "joint" if policy == "renew" else "charter",
                "good": "A",
                "other": "B",
                "output": "A" if cycle % 2 == 0 else "B",
                "keep": 2,
            }
        if step == 2 and a == "a2":
            return {"op": "take", "offer": "a1"}
    return idle


def scripted(policy):
    def decide(m, memos):
        return {a: ([control(policy, m, a)], "", {}) for a in AGENTS}

    return decide


def digest(data):
    return hashlib.sha256(data).hexdigest()


def protocol(seed, metadata):
    m = Factory(seed)
    files = (
        "factory.py",
        "factory_protocol.py",
        "factory_study.py",
        "factory_metrics.py",
        "agents.py",
        "run.py",
    )
    return {
        "seed": seed,
        "policy": metadata,
        "source": {name: digest(Path(__file__).with_name(name).read_bytes()) for name in files},
        "schema": factory_protocol.schema(m),
        "prompts": {a: factory_protocol.system_prompt(m, a, None) for a in AGENTS},
    }


def segment(arm, t):
    if t <= WARMUP:
        return "common"
    if arm == "shock" and t <= SPLIT:
        return "closed"
    return arm


def trial(root, seed, decide, metadata):
    """Replay atomically saved actions, not resampled approximations to initial states."""
    root.mkdir(parents=True, exist_ok=True)
    cfg = protocol(seed, metadata)
    manifest = root / "manifest.json"
    if manifest.exists():
        if json.loads(manifest.read_text()) != cfg:
            raise ValueError(f"Study changed; use a fresh --out: {root}")
    else:
        write_json(manifest, cfg)
    results = {}
    for arm in ARMS:
        m = Factory(seed)
        previous = digest(manifest.read_bytes())
        for t in range(1, END + 1):
            path = root / segment(arm, t) / f"{t:02d}.json"
            before = len(m.events)
            m.begin(arm)
            if path.exists():
                saved = json.loads(path.read_text())
                if saved["previous"] != previous:
                    raise ValueError(f"Wrong checkpoint ancestry: {path}")
                turns = saved["turns"]
            else:
                turns = decide(m, m.memo)
                for agent in AGENTS:
                    actions, _, info = turns[agent]
                    if info.get("error") or len(actions) != 1:
                        raise Stalled(f"Turn {t}, {agent}: {info.get('error') or 'invalid reply'}")
            m.settle({a: turns[a][0][0] for a in AGENTS})
            m.memo = {a: turns[a][1] for a in AGENTS}
            delta = m.events[before:]
            if path.exists():
                if delta != saved["events"] or m.receipts != saved["receipts"]:
                    raise ValueError(f"Replay diverged at {path}")
            else:
                path.parent.mkdir(exist_ok=True)
                write_json(
                    path,
                    {"previous": previous, "turns": turns, "events": delta, "receipts": m.receipts},
                )
                if "model" in metadata:
                    print(f"{root.name}/{segment(arm, t)} saved turn {t}", flush=True)
            previous = digest(path.read_bytes())
        results[arm] = summarize(m.events)
        write_json(root / arm / "metrics.json", results[arm])
    write_json(root / "summary.json", results)
    return results


def status(out):
    total = len({(segment(arm, t), t) for arm in ARMS for t in range(1, END + 1)})
    for manifest in sorted(out.glob("*/s*/manifest.json")):
        root = manifest.parent
        count = len(list(root.glob("*/[0-9][0-9].json")))
        print(f"{root.relative_to(out)}: {count}/{total} unique rounds saved")
        if (root / "summary.json").exists():
            for arm, windows in json.loads((root / "summary.json").read_text()).items():
                late = windows["late"]
                print(
                    f"  {arm}: late sales={late['agent_sales']}, units={late['units_made']}, "
                    f"peer tools first used={late['first_use_peer_tools']}, "
                    f"generation={late['max_fresh_generation_used']}, "
                    f"peer reinvestment used={late['peer_reinvestment_used']}, "
                    f"charter renewals={late['charter_repeat_builds']}, invalid={late['invalid']}"
                )


def model_trial(out, model_name, seed, path):
    flags = server_flags(len(AGENTS))
    for attempt in range(1, ATTEMPTS + 1):
        log = out / f"{model_name}-s{seed}-try{attempt}.log"
        try:
            with worker(path, log, flags) as (client, template):
                meta = {
                    "model": asdict(MODELS[model_name]),
                    "flags": flags,
                    "sampling": SAMPLING,
                    "build": BUILD,
                    "template_sha256": digest(template.encode()),
                }
                decide = llm_decider(client.path, seed, None, protocol=factory_protocol)
                return trial(out / model_name / f"s{seed}", seed, decide, meta)
        except Stalled as exc:
            print(f"{model_name}/s{seed}: attempt {attempt} interrupted: {exc}", flush=True)
            if attempt == ATTEMPTS:
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1])
    parser.add_argument(
        "--model", choices=MODELS, help="Use a cached checkpoint instead of controls"
    )
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()
    if args.status:
        status(args.out)
        return
    args.out.mkdir(exist_ok=True, parents=True)
    with (args.out / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not args.model:
            for seed in args.seeds:
                for policy in CONTROLS:
                    trial(
                        args.out / policy / f"s{seed}", seed, scripted(policy), {"script": policy}
                    )
        else:
            model = MODELS[args.model]
            path = CACHE / model.filename
            verify(path, model)
            for seed in args.seeds:
                model_trial(args.out, args.model, seed, path)
    status(args.out)


if __name__ == "__main__":
    main()
