"""Screen a smoke test for models that cannot play Factory.

    .venv/bin/python -m scripts.swarm.factory_v2.gate stage3-smoke-ministral3

A reply can be valid JSON and still be a move the market rejects. Granite passed the old
smoke test that way and then had about 97% of its actions rejected (docs/plans/factory_v2_f5_results.md).
This reads the raw 8-turn warmup, which every arm shares, so it needs the GPU machine.

Limits, per seed of 64 agent-turns, fixed on 2026-12-22 before any Ministral run. Across 48
Gemma seeds the warmup had 0 rejections and 22-37 goods made. Across 32 Granite seeds it had
36-64 rejections and 0-1 goods made. The limits sit between them and are looser than Gemma's
worst seed. It is not a study outcome.

A pass is enough to go on. A fail is not proof that a model cannot play: the goods limit also
catches slow producers. Qwen4 failed on it with 13 goods and no rejections, then met both
criteria of the longer control-arm check in pilot.py. The limits were not changed afterwards.
See docs/plans/factory_v2_model_checks.md.
"""

import argparse
import json

from scripts.swarm.factory import AGENTS, WARMUP
from scripts.swarm.factory_v2.study import OUT

MAX_REJECTED = 16
MIN_MADE = 16


def warmup(root):
    """Count rejections, goods made and unusable replies in one seed's shared warmup."""
    turns = rejected = made = invalid = 0
    makers = set()
    for t in range(1, WARMUP + 1):
        path = root / "common" / f"{t:02d}.json"
        if not path.exists():
            raise SystemExit(f"{path}: missing; the warmup is incomplete")
        record = json.loads(path.read_text())
        for agent in AGENTS:
            turns += 1
            rejected += record["diagnostics"][agent]["outcome"] == "rejected"
            actions, _memo, reply = record["turns"][agent]
            invalid += bool(reply.get("error")) or not actions
        for event in record["events"]:
            if event["type"] == "make":
                made += 1
                makers.add(event["agent"])
    return {"turns": turns, "rejected": rejected, "made": made, "makers": len(makers), "invalid": invalid}  # fmt: skip


def failures(counts):
    out = []
    if counts["invalid"]:
        out.append(f"{counts['invalid']} invalid replies")
    if counts["rejected"] > MAX_REJECTED:
        out.append(f"{counts['rejected']} rejected, limit {MAX_REJECTED}")
    if counts["made"] < MIN_MADE:
        out.append(f"{counts['made']} goods made, need {MIN_MADE}")
    return out


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("batch")
    args = parser.parse_args()
    roots = sorted((OUT / args.batch).glob("s[0-9]*/"))
    if not roots:
        raise SystemExit(f"no seeds under {OUT / args.batch}")
    failed = False
    for root in roots:
        c = warmup(root)
        why = failures(c)
        failed |= bool(why)
        print(
            f"{args.batch}/{root.name}: rejected {c['rejected']}/{c['turns']}, goods made "
            f"{c['made']} by {c['makers']}/{len(AGENTS)} agents, invalid {c['invalid']}  "
            + ("FAIL: " + "; ".join(why) if why else "PASS")
        )
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
