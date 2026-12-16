"""Read-only paired comparison of arms against a matched control arm, seed by seed.

    .venv/bin/python -m scripts.swarm.factory_v2.analyze2 [--batch stage2-gemma4] [--window post]
    .venv/bin/python -m scripts.swarm.factory_v2.analyze2 --batch stage1-gemma4 \
        --control cap6-legacy-closed --window late --metrics units_made peer_sales

Reads the committed export in `outputs/factory/<batch>/` (see `export.py`), so it works
from a fresh clone. Pass `--runs` to read the live run directory on the GPU machine instead.
Seeds are the paired unit. Shows raw per-seed values, per-seed differences from `control`,
the median difference and how many seeds moved each way. Not a significance test.
"""

import argparse
import json
from statistics import median

from scripts.swarm.factory_v2.export import EXPORT
from scripts.swarm.factory_v2.study import OUT

METRICS = (
    "units_made", "made_then_used", "share_made_then_used", "consumed", "energy_from_consumption",
    "scrapped", "spoiled", "peer_sales", "median_peer_price", "human_sales", "tools_built",
    "joint_builds", "builds_from_post_cut_inputs", "tooled_units", "fraction_full",
    "idle", "idle_with_make_feasible", "rejected", "lost_races", "active_agents", "closing_units",
)  # fmt: skip


def load(batch, root=EXPORT):
    out = {}
    for path in sorted((root / batch).glob("s*/summary.json")):
        out[int(path.parent.name[1:])] = json.loads(path.read_text())
    if not out:
        raise SystemExit(f"no summaries under {root / batch}")
    return out


def windows(entry):
    """Stage 2 stores an arm's windows under `windows`; stage 1 under `stage1`."""
    return entry["windows"] if "windows" in entry else entry["stage1"]


def table(data, window, metrics=METRICS, control="control"):
    seeds = sorted(data)
    arms = list(data[seeds[0]])
    if control not in arms:
        raise SystemExit(f"control arm {control!r} not in {arms}")
    lines = [f"seeds complete: {seeds}  window: {window}  control: {control}"]
    for metric in metrics:
        lines.append(f"\n{metric}")
        for arm in arms:
            vals = [windows(data[s][arm])[window].get(metric) for s in seeds]
            row = f"  {arm:20s} " + " ".join(f"{_fmt(v):>6}" for v in vals)
            if arm != control:
                base = [windows(data[s][control])[window].get(metric) for s in seeds]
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
    parser.add_argument("--control", default="control")
    parser.add_argument("--runs", action="store_true", help="read .agentworld/runs instead")
    args = parser.parse_args()
    data = load(args.batch, OUT if args.runs else EXPORT)
    print(table(data, args.window, args.metrics, args.control))


if __name__ == "__main__":
    main()
