"""Generate a throughput note from aggregate benchmark records only."""

import argparse
import json
from pathlib import Path

from .benchmark import LOADS, MODEL, REV, VLLM


def note(root):
    plan = json.loads((root / "plan.json").read_text())
    if (plan["model"], plan["revision"], plan["vllm"]) != (MODEL, REV, VLLM):
        raise ValueError("Unexpected deployment")
    lines = [
        "# Factory prompt speed test · preliminary operator report",
        "",
        f"{MODEL} at {REV}, vLLM {VLLM}. Config digest {plan['configuration']}.",
        f"Setup {plan['setup_s']} s. Compute USD {plan['usd_h']}/h. Timed rates include drain.",
        "Cost estimates exclude setup, warmup, storage and idle time. No game outcomes.",
        "",
        "| Load | Mode | Calls | Calls/h | Median s | p95 s | Valid % | Prompt | Output | Thinking | Cap % | USD/1k | USD/408 | USD/408 valid | Warmup s | Status |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]

    def fmt(x):
        return "—" if x is None else f"{x:.3f}"

    for load in LOADS:
        for on in (False, True):
            mode = "on" if on else "off"
            path = root / f"{load}-{mode}" / "summary.json"
            if not path.exists():
                lines.append(f"| {load} | {mode} |" + " — |" * 13 + " unavailable |")
                continue
            r = json.loads(path.read_text())
            if (r["load"], r["thinking"]) != (load, on):
                raise ValueError("Mislabeled cell")
            toks = r["mean_tokens"]
            values = [
                r["calls_h"],
                r["median_s"],
                r["p95_s"],
                100 * r["valid_fraction"] if r["attempts"] else None,
                toks["prompt"],
                toks["output"],
                toks["thinking"],
                None if r["cap_fraction"] is None else 100 * r["cap_fraction"],
                r["usd_1000_calls"],
                r["usd_408_calls"],
                r["usd_408_valid"],
                r["warmup_s"],
            ]
            lines.append(
                f"| {load} | {mode} | {r['attempts']} | "
                + " | ".join(map(fmt, values))
                + " | "
                + (r["reason"] or "complete")
                + f" (over 180s {r.get('slow_over_180s', '—')}, timeouts {r.get('timeouts', '—')})"
                + " |"
            )
    return "\n".join(
        [
            *lines,
            "",
            "Operator review required before publication. Add GPU and peak memory, any failed loads, actual total charges, shutdown verification and comparison with API estimates.",
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(note(parser.parse_args().root))
