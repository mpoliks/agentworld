"""Private, operator-only timed replay of scripted Factory observations. No game decisions persisted."""

import argparse
import hashlib
import json
import math
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from statistics import mean, median

from jsonschema import Draft202012Validator

from scripts.paired_pilot import write_json
from scripts.swarm.factory import AGENTS
from scripts.swarm.factory_v2.stage2 import Factory3, Protocol2, scripted
from scripts.swarm.run import SAMPLING

from .games import Server

MODEL = "cyankiwi/gemma-4-12B-it-AWQ-INT4"
REV = "26b1ea81593d6a085d7bd2c202f6c7b697741f14"
VLLM = "0.35.0"
LOADS = (8, 32, 64, 128)
CAP = 2000
ANSWER = 700
LIMIT = 2_000_000


def prompts():
    protocol = Protocol2()
    bank = []
    for seed, policy in enumerate(("direct", "resell", "renew", "compact"), 830001):
        m = Factory3(seed)
        m.memo = dict.fromkeys(AGENTS, "")
        systems = {a: protocol.system_prompt(m, a) for a in AGENTS}
        for _ in range(51):
            m.begin("closed")
            m.observe()
            for a in AGENTS:
                bank.append(
                    [
                        {"role": "system", "content": systems[a]},
                        {"role": "user", "content": protocol.observation(m, a, "")},
                    ]
                )
            moves = scripted(policy)(m, m.memo)
            m.settle({a: moves[a][0][0] for a in AGENTS})
    return bank, protocol.schema(m)


def payload(bank, schema, slot, index, thinking, budget=CAP):
    if not 0 <= index < LIMIT:
        raise ValueError("Request index out of range")
    data = {
        **SAMPLING,
        "json_schema": schema,
        "messages": bank[(index * 37 + slot * 113) % len(bank)],
        "seed": 830_000_000 + slot * LIMIT + index,
        "chat_template_kwargs": {"enable_thinking": thinking},
        "max_tokens": ANSWER + (budget if thinking else 0),
    }
    if thinking:
        data["thinking_token_budget"] = budget
    return data


def measure(server, validator, body):
    start = time.monotonic()
    record = {"seed": body["seed"], "valid": False, "error": None}
    try:
        reply = server.query(body)
        choice = reply["choices"][0]
        usage = reply["usage"]
        inp, out, thought = (
            usage["prompt_tokens"],
            usage["completion_tokens"],
            usage["completion_tokens_details"]["reasoning_tokens"],
        )
        if any(type(n) is not int for n in (inp, out, thought)) or not (
            inp > 0 and 0 <= thought <= out <= body["max_tokens"]
        ):
            raise ValueError("Bad accounting")
        record.update(prompt=inp, output=out, thinking=thought)
        if thought > body.get("thinking_token_budget", 0):
            record["error"] = "budget"
        elif choice["finish_reason"] != "stop":
            record["error"] = "unfinished"
        else:
            try:
                content = json.loads(choice["message"]["content"])
                record["valid"] = validator.is_valid(content)
            except (TypeError, ValueError, RecursionError):
                pass
            if not record["valid"]:
                record["error"] = "schema"
    except (
        OSError,
        HTTPException,
        RuntimeError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ) as exc:
        record["error"] = type(exc).__name__
    record["seconds"] = time.monotonic() - start
    return record


def summary(rows, elapsed, rate, thinking):
    latencies = sorted(row["seconds"] for row in rows)
    n = len(rows)
    valid = sum(row["valid"] for row in rows)
    measured = [r for r in rows if "output" in r]
    cost = elapsed * rate / 3600
    return {
        "attempts": n,
        "valid": valid,
        "valid_fraction": valid / n if n else None,
        "elapsed_s": elapsed,
        "calls_h": 3600 * n / elapsed,
        "valid_h": 3600 * valid / elapsed,
        "median_s": median(latencies) if n else None,
        "p95_s": latencies[math.ceil(0.95 * n) - 1] if n else None,
        "token_records": len(measured),
        "mean_tokens": {
            k: mean(r[k] for r in measured) if measured else None
            for k in ("prompt", "output", "thinking")
        },
        "cap_fraction": mean(r["thinking"] == CAP for r in measured)
        if measured and thinking
        else None,
        "compute_usd": cost,
        "usd_1000_calls": cost * 1000 / n if n else None,
        "usd_408_calls": cost * 408 / n if n else None,
        "usd_408_valid": cost * 408 / valid if valid else None,
    }


def cell(server, bank, schema, root, slot, load, thinking, seconds, rate, deadline):
    """Fixed concurrency, bounded admission window, include drain in elapsed time."""
    root.mkdir()
    validator = Draft202012Validator(schema)
    rows = []
    reason = None
    with (root / "calls.jsonl").open("x", buffering=1) as log:

        def save(row, phase):
            log.write(json.dumps({**row, "phase": phase}) + "\n")

        warm_start = time.monotonic()
        for i in range(8):
            if time.monotonic() >= deadline or (root.parent / "STOP").exists():
                reason = "stop"
                break
            budget = 32 if i == 0 and thinking else CAP
            row = measure(server, validator, payload(bank, schema, slot, i, thinking, budget))
            save(row, "probe" if budget == 32 else "warmup")
            if (
                not row["valid"]
                or (thinking and not row["thinking"])
                or (budget == 32 and row["thinking"] != 32)
            ):
                reason = "preflight"
                break
        start = time.monotonic()
        pending = set()
        count = 8
        with ThreadPoolExecutor(max_workers=load) as pool:
            while True:
                if (root.parent / "STOP").exists() or time.monotonic() >= deadline:
                    reason = "stop"
                while not reason and len(pending) < load and time.monotonic() - start < seconds:
                    data = payload(bank, schema, slot, count, thinking)
                    pending.add(pool.submit(measure, server, validator, data))
                    count += 1
                if not pending:
                    break
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    r = future.result()
                    save(r, "timed")
                    rows.append(r)
                    if r["error"] == "TimeoutError":
                        reason = reason or "TimeoutError"
                    elif r["error"] not in (None, "unfinished", "schema"):
                        reason = r["error"]
        elapsed = time.monotonic() - start
    result = summary(rows, elapsed, rate, thinking)
    if not reason and thinking and not any(r.get("thinking", 0) for r in rows):
        reason = "no timed reasoning"
    if not reason and (len(rows) < load or result["valid_fraction"] < 0.98):
        reason = "insufficient coverage or validity"
    result["timeouts"] = sum(r["error"] == "TimeoutError" for r in rows)
    result["slow_over_180s"] = sum(r["seconds"] > 180 for r in rows)
    result.update(warmup_s=start - warm_start, reason=reason, load=load, thinking=thinking)
    write_json(root / "summary.json", result)
    return result


def check_server(port):
    for path in ("/version", "/v1/models"):
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request("GET", path)
            r = conn.getresponse()
            if r.status != 200:
                raise RuntimeError(f"Server check failed: {path}")
            info = json.loads(r.read())
            if path == "/version":
                if info["version"] != VLLM:
                    raise ValueError("Unexpected vLLM release")
            elif MODEL not in {m["id"] for m in info["data"]}:
                raise ValueError("Unexpected model")
        finally:
            conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--port", type=int)
    parser.add_argument("--usd-hour", type=float)
    parser.add_argument("--setup-seconds", type=float)
    parser.add_argument("--configuration", help="SHA256 of operator launch record")
    parser.add_argument("--operator-approved", action="store_true")
    args = parser.parse_args()
    bank, schema = prompts()
    report = {
        "model": MODEL,
        "revision": REV,
        "vllm": VLLM,
        "prompts": len(bank),
        "loads": LOADS,
        "cap": CAP,
        "answer": ANSWER,
        "sampling": SAMPLING,
        "source": {
            f: hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()
            for f in ("games.py", "benchmark.py")
        },
        "bank_sha256": hashlib.sha256(json.dumps([bank, schema]).encode()).hexdigest(),
    }
    if not args.operator_approved:
        print(json.dumps(report, indent=2))
        return
    if not (
        args.port
        and args.usd_hour
        and 0 < args.usd_hour <= 3
        and args.setup_seconds is not None
        and 0 <= args.setup_seconds < 3600
        and args.configuration
        and len(args.configuration) == 64
        and all(c in "0123456789abcdef" for c in args.configuration)
    ):
        parser.error("Need tunnel port, hourly rate <= $3, setup seconds <3600 and launch SHA256")
    check_server(args.port)
    server = Server(args.port, MODEL, REV, args.configuration, timeout=600)
    args.out.mkdir(parents=True)
    write_json(
        args.out / "plan.json",
        {
            **report,
            "setup_s": args.setup_seconds,
            "usd_h": args.usd_hour,
            "configuration": args.configuration,
            "window_s": 180,
        },
    )
    deadline = time.monotonic() + 3600
    blocked = set()
    for slot, load in enumerate(LOADS):
        for on in (False, True):
            if on in blocked:
                continue
            name = f"{load}-{'on' if on else 'off'}"
            result = cell(
                server, bank, schema, args.out / name, slot, load, on, 180, args.usd_hour, deadline
            )
            print(name, json.dumps(result), flush=True)
            if result["reason"] in ("TimeoutError", "insufficient coverage or validity"):
                blocked.add(on)
            elif result["reason"]:
                raise SystemExit("Stopped for operator review. Shut down the rented GPU.")
    if blocked:
        raise SystemExit("Partial benchmark. Review failed loads.")


if __name__ == "__main__":
    main()
