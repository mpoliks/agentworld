"""Exploratory stage-5 readout. Not a significance test.

    .venv/bin/python -m scripts.swarm.factory_v2.analyze5 [--batch stage5-gemma4] [--runs]

Counts renewed goods in t32-41 and t42-51 and asks the protocol's one question: does
eat-stated have a positive paired median against eat-beats-rest in both windows?
Protocol: docs/plans/factory_v2_stage5.md.
"""

import argparse
from statistics import median

from scripts.swarm.factory_v2.analyze2 import load
from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.metrics4 import WINDOWS
from scripts.swarm.factory_v2.stage5 import PLAIN, STATED
from scripts.swarm.factory_v2.study import OUT


def renewed(data, arm, window):
    return [data[seed][arm]["renewal"][window]["renewed"] for seed in sorted(data)]


def paired(data, window):
    return [s - p for s, p in zip(renewed(data, STATED, window), renewed(data, PLAIN, window))]


def decision(data):
    if all(median(paired(data, window)) > 0 for window in WINDOWS):
        return "RENEWS: the stated comparison has a positive paired median in both windows."
    return "NOT ENOUGH: stating the comparison does not renew production in both windows."


def report(data):
    seeds = sorted(data)
    lines = [f"seeds: {len(seeds)} ({seeds[0]}-{seeds[-1]})  count: renewed"]
    for window in WINDOWS:
        lines.append(f"\n{window}")
        for arm in (PLAIN, STATED):
            row = f"  {arm:16s} " + " ".join(f"{v:>3}" for v in renewed(data, arm, window))
            if arm == STATED:
                diffs = paired(data, window)
                up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
                row += f"   median Δ {median(diffs):>5}  (+{up}/-{down} of {len(diffs)})"
            lines.append(row)
    return "\n".join([*lines, "", decision(data)])


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--batch", default="stage5-gemma4")
    parser.add_argument("--runs", action="store_true", help="read .agentworld/runs instead")
    args = parser.parse_args()
    print(report(load(args.batch, OUT if args.runs else EXPORT)))


if __name__ == "__main__":
    main()
