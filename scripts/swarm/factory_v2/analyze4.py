"""Exploratory stage-4 readout. Not a significance test.

    .venv/bin/python -m scripts.swarm.factory_v2.analyze4 [--batch stage4-gemma4] [--runs]

Primary count: renewed goods in t32-41 and t42-51. The comparison is the paired
median difference from eat-fullrest. eat-fullrest-rerun is the resampling band.
Advance only when the payoff clears that band in both windows.
"""

import argparse
from statistics import median

from scripts.swarm.factory_v2.analyze2 import load
from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.metrics4 import WINDOWS
from scripts.swarm.factory_v2.stage4 import CONTROL, PAYOFF, RERUN
from scripts.swarm.factory_v2.study import OUT

ARMS = (CONTROL, RERUN, PAYOFF)


def paired(data, arm, window):
    seeds = sorted(data)
    return [data[seed][arm]["renewal"][window]["renewed"] - data[seed][CONTROL]["renewal"][window]["renewed"]
            for seed in seeds]  # fmt: skip


def decision(data):
    shifts = {arm: [median(paired(data, arm, window)) for window in WINDOWS] for arm in (RERUN, PAYOFF)}
    if all(pay > 0 and pay > noise for pay, noise in zip(shifts[PAYOFF], shifts[RERUN])):
        return "ADVANCE: design a confirmation. This exploratory margin is not a finding."
    return "STOP: the payoff does not clear the eating-enabled control by more than resampling."


def report(data):
    seeds = sorted(data)
    lines = [f"seeds: {len(seeds)} ({seeds[0]}-{seeds[-1]})  count: renewed"]
    for window in WINDOWS:
        lines.append(f"\n{window}")
        for arm in ARMS:
            values = [data[seed][arm]["renewal"][window]["renewed"] for seed in seeds]
            row = f"  {arm:20s} " + " ".join(f"{value:>4}" for value in values)
            if arm != CONTROL:
                diffs = paired(data, arm, window)
                up, down = sum(diff > 0 for diff in diffs), sum(diff < 0 for diff in diffs)
                row += f"   median Δ {median(diffs):>6}  (+{up}/-{down} of {len(diffs)})"
            lines.append(row)
    lines.append("\n" + decision(data))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--batch", default="stage4-gemma4")
    parser.add_argument("--runs", action="store_true")
    args = parser.parse_args()
    print(report(load(args.batch, OUT if args.runs else EXPORT)))


if __name__ == "__main__":
    main()
