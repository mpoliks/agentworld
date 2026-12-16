"""Read-only paired comparison of stage-2 arms against the matched control, seed by seed.

    .venv/bin/python -m scripts.swarm.factory_v2.analyze2 [--batch stage2-gemma4] [--window post]

Seeds are the paired unit. Shows raw per-seed values, per-seed differences from `control`,
the median difference and how many seeds moved each way. Not a significance test.
"""

import argparse
import json
from statistics import median

from scripts.swarm.factory_v2.study import OUT

METRICS = (
    "units_made", "made_then_used", "share_made_then_used", "consumed", "energy_from_consumption",
    "scrapped", "spoiled", "peer_sales", "median_peer_price", "human_sales", "tools_built",
    "joint_builds", "builds_from_post_cut_inputs", "tooled_units", "fraction_full",
    "idle", "idle_with_make_feasible", "rejected", "lost_races", "active_agents", "closing_units",
)  # fmt: skip


def load(batch):
    out = {}
    for path in sorted((OUT / batch).glob("s*/summary.json")):
        out[int(path.parent.name[1:])] = json.loads(path.read_text())
    return out


def table(data, window, metrics=METRICS):
    seeds = sorted(data)
    arms = list(data[seeds[0]]) if seeds else []
    lines = [f"seeds complete: {seeds}  window: {window}"]
    for metric in metrics:
        lines.append(f"\n{metric}")
        for arm in arms:
            vals = [data[s][arm]["windows"][window][metric] for s in seeds]
            row = f"  {arm:20s} " + " ".join(f"{_fmt(v):>6}" for v in vals)
            if arm != "control":
                base = [data[s]["control"]["windows"][window][metric] for s in seeds]
                diffs = [v - b for v, b in zip(vals, base) if v is not None and b is not None]
                if diffs:
                    up, down = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
                    row += f"   median Δ {_fmt(median(diffs)):>6}  (+{up}/-{down} of {len(diffs)})"
            lines.append(row)
    return "\n".join(lines)


def _fmt(v):
    if v is None:
        return "–"
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", default="stage2-gemma4")
    parser.add_argument("--window", default="post")
    parser.add_argument("--metrics", nargs="+", default=list(METRICS))
    args = parser.parse_args()
    print(table(load(args.batch), args.window, args.metrics))


if __name__ == "__main__":
    main()
