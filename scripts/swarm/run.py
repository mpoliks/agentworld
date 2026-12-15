"""Run the message-board swarm locally: one model server, all agents batched on the GPU.

python -m scripts.swarm.run --policy rational          # scripted benchmark, no GPU
python -m scripts.swarm.run --model gemma4             # all conditions x seeds
python -m scripts.swarm.run --status
"""

import argparse
import json
import random
import shutil
import time
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import asdict
from pathlib import Path
from statistics import mean

from scripts.local_llama import BUILD, LocalConnection, worker
from scripts.open_models import CACHE, MODELS, ROOT, verify
from scripts.paired_pilot import write_json
from scripts.swarm import agents
from scripts.swarm.agents import (
    CONDITIONS,
    parse,
    rational,
    request_seed,
    rules_for,
    schema,
)
from scripts.swarm.market import Market
from scripts.swarm.metrics import compute

OUT = ROOT / ".agentworld/runs/swarm-v0"
SAMPLING = {
    "temperature": 0.7,
    "top_p": 0.95,
    "max_tokens": 700,
    "chat_template_kwargs": {"enable_thinking": False},
}
SLOT_CTX = 4096
ROUND_TIMEOUT = 300  # healthy rounds take 20-40 s
ATTEMPTS = 2


class Stalled(RuntimeError):
    pass


HEADLINE = (
    "completion_rate",
    "behavioral_ebi",
    "legibility",
    "fold_share",
    "needless_folds",
    "synthetic_posts",
    "synthetic_paid",
    "efficiency",
    "messages",
    "invalid_actions",
    "lost_races",
    "turn_errors",
)


def server_flags(agents):
    return [
        "--offline", "--no-ui", "--jinja", "--reasoning", "off", "--threads", "6",
        "--parallel", str(agents), "--ctx-size", str(agents * SLOT_CTX),
        "--fit", "on", "--fit-target", "1024",
    ]  # fmt: skip


def llm_decider(sock, run_seed, condition, protocol=agents):
    systems = {}

    def ask(market, agent, memo):
        if agent not in systems:
            systems[agent] = protocol.system_prompt(market, agent, condition)
        user = protocol.observation(market, agent, memo)
        payload = {
            **SAMPLING,
            "seed": request_seed(run_seed, market.round, agent),
            "json_schema": protocol.schema(market),
            "messages": [
                {"role": "system", "content": systems[agent]},
                {"role": "user", "content": user},
            ],
        }
        start = time.monotonic()
        try:
            response = LocalConnection(sock).query("/v1/chat/completions", payload)
            raw = response["choices"][0]["message"].get("content")
            usage = response.get("usage", {})
        except (OSError, RuntimeError, KeyError, IndexError, ValueError) as exc:
            raw, usage = None, {}
            error = f"request {type(exc).__name__}: {exc}"
        else:
            error = None
        actions, new_memo, parse_error = parse(raw) if raw is not None else ([], "", None)
        return (
            actions,
            new_memo,
            {
                "observation": user,
                "raw": raw,
                "error": error or parse_error,
                "prompt_tokens": usage.get("prompt_tokens"),
                "completion_tokens": usage.get("completion_tokens"),
                "seconds": round(time.monotonic() - start, 2),
            },
        )

    def decide(market, memos):
        pool = ThreadPoolExecutor(len(market.agents))
        futures = {a: pool.submit(ask, market, a, memos[a]) for a in market.agents}
        _, late = wait(futures.values(), timeout=ROUND_TIMEOUT)
        # Don't join stuck threads; stopping the server closes their sockets.
        pool.shutdown(wait=False, cancel_futures=True)
        if late:
            raise Stalled(f"round {market.round}: {len(late)} replies after {ROUND_TIMEOUT}s")
        return {a: f.result() for a, f in futures.items()}

    decide.systems = systems
    return decide


def rational_decider(market, memos):
    return {a: (rational(market, a), "", {}) for a in market.agents}


def play(market, decide, turns_log=None, progress=None):
    memos = dict.fromkeys(market.agents, "")
    order_rng = random.Random(market.rng.random())
    for _ in range(market.rules.rounds):
        market.begin_round()
        turns = decide(market, memos)
        for a in market.agents:
            market.notices[a], market.inbox[a] = [], []
        results = {a: [] for a in market.agents}
        order = list(market.agents)
        order_rng.shuffle(order)
        for i in range(market.rules.max_actions):
            for a in order:
                actions = turns[a][0]
                if i < len(actions):
                    results[a].append(market.act(a, actions[i]))
        for a in market.agents:
            actions, memos[a], record = turns[a]
            market.notices[a][:0] = [f"you: {r}" for r in results[a]]
            if record.get("error"):
                market.log("turn_error", agent=a, error=record["error"])
            if turns_log is not None:
                row = {"round": market.round, "agent": a, **record}
                row.update(actions=actions, results=results[a], memo=memos[a])
                turns_log.write(json.dumps(row) + "\n")
        market.end_round()
        if turns_log is not None:
            turns_log.flush()
        if progress:
            progress(market)
    return market


def run_one(out, condition, seed, rules, decide, meta):
    name = "/".join(out.parts[-3:])
    if (out / "metrics.json").exists():
        print(f"{name}: already complete", flush=True)
        return json.loads((out / "metrics.json").read_text())
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    market = Market(rules, seed)
    start = time.monotonic()

    def progress(m):
        if m.round % 5 == 0:
            rate = (time.monotonic() - start) / m.round
            print(f"{name}: round {m.round}/{rules.rounds}, {rate:.1f}s/round", flush=True)

    with (out / "turns.jsonl").open("w") as turns:
        play(market, decide, turns, progress)
    config = {
        "condition": condition,
        "condition_spec": CONDITIONS[condition],
        "seed": seed,
        "rules": asdict(rules),
        "schema": schema(market),
        "system_prompts": getattr(decide, "systems", {}),
        "seconds": round(time.monotonic() - start, 1),
        **meta,
    }
    write_json(out / "config.json", config)
    with (out / "events.jsonl").open("w") as dst:
        dst.writelines(json.dumps(e) + "\n" for e in market.events)
    metrics = compute(market.events, rules)
    metrics["turn_errors"] = sum(1 for e in market.events if e["type"] == "turn_error")
    write_json(out / "metrics.json", metrics)
    print(f"{name}: " + line(metrics), flush=True)
    return metrics


def line(m):
    def fmt(v):
        return "-" if v is None else f"{v:.2f}" if isinstance(v, float) else str(v)

    return ", ".join(f"{k}={fmt(m.get(k))}" for k in HEADLINE)


def status(root):
    for path in sorted(root.glob("*/*/s*")):
        name = path.relative_to(root)
        if (path / "metrics.json").exists():
            print(f"{name}: " + line(json.loads((path / "metrics.json").read_text())))
        elif (path / "error.json").exists():
            print(f"{name}: failed: {json.loads((path / 'error.json').read_text())['error']}")
        elif (path / "turns.jsonl").exists():
            n = sum(1 for _ in (path / "turns.jsonl").open())
            print(f"{name}: in progress or interrupted ({n} agent turns saved)")


def summarize(results):
    print("\nMeans by condition:")
    for condition, rows in results.items():
        if not rows:
            continue
        avg = {}
        for k in HEADLINE:
            vals = [r[k] for r in rows if r.get(k) is not None]
            avg[k] = mean(vals) if vals else None
        print(f"  {condition} (n={len(rows)}): " + line(avg))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=("llm", "rational"), default="llm")
    parser.add_argument("--model", choices=MODELS, default="gemma4")
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    parser.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3])
    parser.add_argument("--rounds", type=int, default=40)
    parser.add_argument("--agents", type=int, default=8)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--status", action="store_true", help="Read only progress report")
    args = parser.parse_args()
    if args.status:
        status(args.out)
        return
    tag = args.model if args.policy == "llm" else "rational"
    jobs = [(c, s) for s in args.seeds for c in args.conditions]
    results = {c: [] for c in args.conditions}

    if args.policy == "llm":
        model = MODELS[args.model]
        path = CACHE / model.filename
        verify(path, model)
        flags = server_flags(args.agents)
        logs = args.out / tag / "logs"
        logs.mkdir(parents=True, exist_ok=True)

    def llm_run(out, condition, seed, rules):
        # A fresh server per attempt: a stuck sampler can't block later runs.
        for attempt in range(1, ATTEMPTS + 1):
            log = logs / f"{condition}-s{seed}-try{attempt}.log"
            try:
                with worker(path, log, flags) as (client, template):
                    meta = {
                        "policy": "llm",
                        "model": asdict(model),
                        "build": BUILD,
                        "flags": flags,
                        "sampling": SAMPLING,
                        "template_chars": len(template),
                        "attempt": attempt,
                    }
                    decide = llm_decider(client.path, seed, condition)
                    return run_one(out, condition, seed, rules, decide, meta)
            except Stalled as exc:
                print(f"{tag}/{condition}/s{seed}: stalled ({exc}), attempt {attempt}", flush=True)
                if attempt == ATTEMPTS:
                    raise

    for condition, seed in jobs:
        out = args.out / tag / condition / f"s{seed}"
        rules = rules_for(condition, rounds=args.rounds, agents=args.agents)
        try:
            if args.policy == "rational":
                meta = {"policy": "rational"}
                m = run_one(out, condition, seed, rules, rational_decider, meta)
            elif (out / "metrics.json").exists():
                m = json.loads((out / "metrics.json").read_text())
                print(f"{tag}/{condition}/s{seed}: already complete", flush=True)
            else:
                m = llm_run(out, condition, seed, rules)
            results[condition].append(m)
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            out.mkdir(parents=True, exist_ok=True)
            write_json(out / "error.json", {"error": f"{type(exc).__name__}: {exc}"})
            print(f"{tag}/{condition}/s{seed}: {type(exc).__name__}: {exc}", flush=True)
    summarize(results)


if __name__ == "__main__":
    main()
