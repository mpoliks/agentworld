"""Did the model play the game? Descriptive check, pooled over seeds within each arm.

    .venv/bin/python -m scripts.swarm.factory_v2.engagement stage3-gemma4 stage3-granite42

A null on joint building means little if agents never make anything. This reports, for the
post-cutoff window, how many actions the market rejected, how often agents tried to make a
good, and how many seeds produced any. It is not part of any registered decision rule.
"""

import argparse
from collections import Counter

from scripts.swarm.factory_v2.analyze2 import load, windows
from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.study import OUT


def engagement(data, arm, window="post"):
    rows = [windows(data[seed][arm])[window] for seed in sorted(data)]
    turns = sum(r["agent_turns"] for r in rows)
    reasons, ops = Counter(), Counter()
    for r in rows:
        reasons.update(r["rejection_reasons"])
        ops.update(r["ops"])
    return {
        "seeds": len(rows),
        "turns": turns,
        "rejected": sum(r["rejected"] for r in rows),
        "make_attempts": sum(r["make_attempts"] for r in rows),
        "units_made": sum(r["units_made"] for r in rows),
        "seeds_producing": sum(r["units_made"] > 0 for r in rows),
        "ops": ops,
        "reasons": reasons,
    }


def report(batch, data, window="post"):
    lines = [f"{batch}  window: {window}"]
    for arm in data[min(data)]:
        e = engagement(data, arm, window)
        t = e["turns"]
        lines.append(
            f"  {arm:20s} rejected {e['rejected']:>5}/{t} ({e['rejected'] / t:.1%})  "
            f"make attempts {e['make_attempts']:>4} ({e['make_attempts'] / t:.1%})  "
            f"units made {e['units_made']:>4}  seeds producing {e['seeds_producing']}/{e['seeds']}"
        )
        for name in ("ops", "reasons"):
            top = ", ".join(f"{k} {v}" for k, v in e[name].most_common(5))
            lines.append(f"      {name}: {top}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--window", default="post")
    parser.add_argument("--runs", action="store_true", help="read .agentworld/runs instead")
    args = parser.parse_args()
    root = OUT if args.runs else EXPORT
    print("\n\n".join(report(b, load(b, root), args.window) for b in args.batches))


if __name__ == "__main__":
    main()
