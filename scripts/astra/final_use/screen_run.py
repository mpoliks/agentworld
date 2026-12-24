"""Exploratory rule checks only. Run from the pinned hosted checkout."""

import argparse
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .model import eligible, screen

MODELS = ("qwen4", "inkling2mini")
CAP = 1.0
LIMIT = 2048


def assess(name, ask):
    records = []

    def record(payload):
        got = ask(payload)
        if got["served"]["model"] != ask.host.model:
            raise ValueError("Unexpected model")
        records.append((got["finish"], got["tokens"], got["cost"]))
        return got

    counts = screen(record, name)
    assert len(records) == 30
    return {
        "counts": counts,
        "pass": eligible(counts),
        "nonstop": sum(f != "stop" for f, _, _ in records),
        "tokens": sum(t for _, t, _ in records),
        "reply_cost": sum(c for _, _, c in records),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--screen-only", action="store_true", required=True)
    args = parser.parse_args()
    from scripts.swarm.firms import hosted
    from scripts.swarm.firms.economy_run import CHEAP

    class Probe(hosted.Asker):
        def body(self, payload):
            return {**super().body(payload), "max_tokens": LIMIT}

    os.umask(0o077)
    with hosted.alone(args.out):
        ledger = hosted.Ledger(args.out / "ledger.jsonl", CAP)

        def run(name):
            h = CHEAP[name]
            if (h.model, h.endpoint) != {
                "qwen4": ("qwen/qwen4-35b-a3b", "primeintellect/fp8"),
                "inkling2mini": ("thinkingmachines/inkling-2-mini", "primeintellect/fp4"),
            }[name]:
                raise ValueError("Unexpected route")
            return assess(name, Probe(name, ledger, args.out / name, host=h))

        with ThreadPoolExecutor(max_workers=2) as pool:
            report = dict(zip(MODELS, pool.map(run, MODELS), strict=True))
        report["ledger_usd"] = ledger.total()
        text = json.dumps(report, indent=2)
        with (args.out / "screen.json").open("x") as f:
            f.write(text + "\n")
        print(text)


if __name__ == "__main__":
    main()
