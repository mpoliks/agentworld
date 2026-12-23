"""Does the same closed market run differently when its agents may reason first?

Protocol: docs/plans/ability_market.md. One seed plays the stage-3 control game twice, with reasoning
off and on. Rules, prompts, request seeds and server are the same. The reasoning text is kept.

    python -m scripts.swarm.factory_v2.ability_market --play qwen4 --mode on --seed 901 --operator-approved
    python -m scripts.swarm.factory_v2.ability_market --score qwen4
"""

import argparse
import fcntl
import json
import os
import subprocess
import threading
import time
from dataclasses import asdict
from itertools import product
from statistics import mean, median
from unittest.mock import patch

from scripts.local_llama import BUILD, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm import run
from scripts.swarm.factory_v2 import screen_think
from scripts.swarm.factory_v2.protocol2 import Protocol2
from scripts.swarm.factory_v2.stage2 import END2, planned, run_seed
from scripts.swarm.factory_v2.stage3 import STAGE3
from scripts.swarm.factory_v2.study import OUT, digest, write_plan

SOURCES = ("docs/plans/ability_market.md", "scripts/swarm/factory_v2/ability_market.py",
           "scripts/swarm/factory_v2/screen_think.py")  # fmt: skip
SEEDS = tuple(range(901, 909))
MODES = ("off", "on")
ARMS = STAGE3[:1]  # the control rules only
PRIMARY = "made_then_used"
ALSO = ("units_made", "tools_built", "tooled_units", "peer_sales", "joint_builds", "idle",
        "idle_with_make_feasible", "rejected", "messages")  # fmt: skip


def sampling(mode):
    on = mode == "on"
    return {**run.SAMPLING, "max_tokens": 700 + (screen_think.LIMIT + 100 if on else 0),
            # Qwen4's template refuses an effort setting when reasoning is off.
            "chat_template_kwargs": screen_think.KWARGS if on else {"enable_thinking": False}}  # fmt: skip


def recorder(path):
    """A patient connection that also keeps each reply's reasoning."""
    lock = threading.Lock()

    class Recorder(screen_think.Patient):
        def query(self, endpoint, payload=None):
            reply = super().query(endpoint, payload)
            if payload and "messages" in payload:
                row = {"request": digest(json.dumps(payload, sort_keys=True).encode()),
                       "seed": payload["seed"], "user": payload["messages"][-1]["content"][:40],
                       "reasoning": reply["choices"][0]["message"].get("reasoning_content") or "",
                       "tokens": reply["usage"]["completion_tokens"]}  # fmt: skip
                with lock, path.open("a") as f:
                    f.write(json.dumps(row) + "\n")
            return reply

    return Recorder


def folder(model, mode, seed, out=OUT):
    return out / f"ability-market-{model}-{mode}-{seed}"


def play(model, mode, seed, approved):
    if not approved:
        raise SystemExit("Only the GPU operator launches: add --operator-approved")
    if subprocess.check_output(["git", "status", "--porcelain", "--", *SOURCES], cwd=ROOT, text=True):
        raise SystemExit("Commit the protocol and code first")
    if not subprocess.call(["pgrep", "-x", "llama-server"], stdout=subprocess.DEVNULL):
        raise SystemExit("Another model server is running")
    batch, spec, flags = folder(model, mode, seed), MODELS[model], screen_think.flags(8)
    batch.mkdir(parents=True, exist_ok=True)
    with (batch / "study.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        write_plan(batch, {"stage": "stage3-pilot", "label": f"reasoning {mode}", "model": model,
                           "seeds": [seed], "arms": [a.as_dict() for a in ARMS], "end": END2,
                           "warmup": "fresh-explicit", "planned_unique_rounds_per_seed": planned(ARMS, END2),
                           "preregistration": SOURCES[0]})  # fmt: skip
        write_json(batch / "runner.json", {"pid": os.getpid(), "started": time.time(), "seeds": [seed]})
        verify(CACHE / spec.filename, spec)
        with (
            patch.object(run, "SAMPLING", sampling(mode)),
            patch.object(run, "ROUND_TIMEOUT", screen_think.ROUND_TIMEOUT),
            patch.object(run, "LocalConnection", recorder(batch / "reasoning.jsonl")),
            worker(CACHE / spec.filename, batch / f"{time.time_ns()}.log", flags) as (client, template),
        ):
            meta = {"study": "ability-market", "mode": mode, "model": asdict(spec), "flags": flags,
                    "source": {p: digest((ROOT / p).read_bytes()) for p in SOURCES},
                    "sampling": sampling(mode), "build": BUILD,
                    "template_sha256": digest(template.encode())}  # fmt: skip
            run_seed(batch, seed, lambda _arm: run.llm_decider(client.path, seed, None, protocol=Protocol2()),
                     meta, ARMS, END2, log=lambda s: print(f"{model}/{mode}/{s}", flush=True))  # fmt: skip


def flip(diffs):
    """Exact two-sided paired sign-flip test on the mean difference."""
    seen = abs(sum(diffs))
    signs = list(product((1, -1), repeat=len(diffs)))
    return sum(abs(sum(s * d for s, d in zip(row, diffs))) >= seen for row in signs) / len(signs)


def score(model, out=OUT):
    got = {}
    for mode, seed in product(MODES, SEEDS):
        path = folder(model, mode, seed, out) / f"s{seed}/summary.json"
        if path.exists():
            got[mode, seed] = json.loads(path.read_text())["control"]["windows"]
    pairs = [s for s in SEEDS if all((m, s) in got for m in MODES)]
    result = {"pairs": pairs, "complete": len(pairs) == len(SEEDS)}
    for name in (PRIMARY, *ALSO):
        row = {m: [got[m, s]["post"][name] for s in SEEDS if (m, s) in got] for m in MODES}
        out_row = {**row, "mean": {m: mean(v) for m, v in row.items() if v}}
        if pairs:
            diffs = [got["on", s]["post"][name] - got["off", s]["post"][name] for s in pairs]
            out_row |= {"median_difference": median(diffs), "up": sum(d > 0 for d in diffs),
                        "down": sum(d < 0 for d in diffs)}  # fmt: skip
            if name == PRIMARY and result["complete"]:
                out_row["p"] = flip(diffs)
        result[name] = out_row
    result["made_by_window"] = {m: {w: mean(got[k][w]["units_made"] for k in got if k[0] == m)
                                    for w in next(v for k, v in got.items() if k[0] == m)}
                                for m in MODES if any(k[0] == m for k in got)}  # fmt: skip
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--play", choices=screen_think.PANEL)
    action.add_argument("--score", nargs="+", choices=screen_think.PANEL)
    parser.add_argument("--mode", choices=MODES)
    parser.add_argument("--seed", type=int, choices=SEEDS)
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    if args.score:
        print(json.dumps({m: score(m) for m in args.score}, indent=2))
    elif not (args.mode and args.seed):
        parser.error("--play needs --mode and --seed")
    elif args.play == "gptoss" and args.mode == "off":
        parser.error("gpt-oss cannot switch reasoning off")
    else:
        play(args.play, args.mode, args.seed, args.operator_approved)


if __name__ == "__main__":
    main()
