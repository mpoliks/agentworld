"""How much of the search region lets high folding coexist with higher welfare?

The archived adversarial search found one point where EBI > 10 and welfare beat
the Coasean reference. This samples the whole search box instead. Each point
runs on matched seeds in both trading settings, with productive folding as
specified and with `base_variance_absorption` set to zero. The reference does
not depend on the point, so it runs once per seed and setting.
"""

import argparse
import hashlib
import json
import math
import subprocess
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np
from scipy.stats import qmc, spearmanr

from engine.validation.adversarial import SEARCH_BOUNDS, _RunSpec
from scripts.paired_pilot import POINT, ROOT, SETTINGS, run_arms, write_json

OUT = ROOT / ".agentworld/runs/robustness-v1"
CHECKPOINTS = (30, 200)
EBI_TARGET = 10.0
NAMES = [name for name, _, _ in SEARCH_BOUNDS]


def finite(value):
    value = float(value)
    return value if math.isfinite(value) else None


def sample_points(n, seed):
    if n & (n - 1):
        raise ValueError("Sobol sample size must be a power of two")
    unit = qmc.Sobol(len(SEARCH_BOUNDS), scramble=True, seed=seed).random(n)
    lows, highs = zip(*((lo, hi) for _, lo, hi in SEARCH_BOUNDS))
    scaled = qmc.scale(unit, lows, highs)
    points = {f"s{i:04d}": dict(zip(NAMES, map(float, row))) for i, row in enumerate(scaled)}
    points["best"] = json.loads(POINT.read_text())["best_point"]
    return points


def run_job(job):
    key, point, seed, setting, steps = job
    arms = ("reference",) if key == "reference" else ("productive", "disabled")
    data = run_arms(point, seed, setting, _RunSpec(n_steps=steps), CHECKPOINTS, arms)
    return {"point": key, "seed": seed, "setting": setting, "arms": data}


def jobs(points, seeds):
    # Any valid point builds the reference arm; its parameters don't affect it.
    anchor = points["best"]
    for seed in seeds:
        for setting in SETTINGS:
            yield ("reference", anchor, seed, setting, CHECKPOINTS[-1])
            for key, point in points.items():
                yield (key, point, seed, setting, CHECKPOINTS[-1])


def key_of(row):
    return row["point"], row["seed"], row["setting"]


def load_rows(path):
    if not path.exists():
        return []
    rows = []
    with path.open() as src:
        for line in src:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                break  # a torn final line from an interrupted write
    return rows


def summarize(points, rows, seeds):
    index = {key_of(r): r["arms"] for r in rows}
    need = math.ceil(0.875 * len(seeds))
    sampled = [k for k in points if k != "best"]
    results, per_point = [], defaultdict(dict)
    for setting in SETTINGS:
        for t in map(str, CHECKPOINTS):
            ref = np.array(
                [index["reference", s, setting]["reference"][t]["welfare"] for s in seeds]
            )
            stats = {}
            for key in points:
                arms = [index[key, s, setting] for s in seeds]
                on_w = np.array([a["productive"][t]["welfare"] for a in arms])
                on_e = np.array([a["productive"][t]["ebi"] for a in arms])
                off_w = np.array([a["disabled"][t]["welfare"] for a in arms])
                off_e = np.array([a["disabled"][t]["ebi"] for a in arms])
                stats[key] = {
                    "welfare_vs_reference": float(np.median(on_w / ref - 1)),
                    "ebi": float(np.median(on_e)),
                    "coexist_seeds": int(np.sum((on_w > ref) & (on_e > EBI_TARGET))),
                    "off_welfare_vs_reference": float(np.median(off_w / ref - 1)),
                    "off_coexist_seeds": int(np.sum((off_w > ref) & (off_e > EBI_TARGET))),
                    "on_vs_off_welfare": float(np.median(on_w / off_w - 1)),
                }
                per_point[key][f"{setting}/{t}"] = stats[key]
            s = [stats[k] for k in sampled]
            high = [x for x in s if x["ebi"] > EBI_TARGET]
            robust = [x["coexist_seeds"] >= need for x in s]
            x = np.array([[points[k][n] for n in NAMES] for k in sampled])
            gain = np.array([v["welfare_vs_reference"] for v in s])
            quintiles = {}
            for j, name in enumerate(NAMES):
                edges = np.quantile(x[:, j], [0.2, 0.4, 0.6, 0.8])
                bins = np.digitize(x[:, j], edges)
                quintiles[name] = [
                    finite(np.mean(np.array(robust)[bins == b])) if np.any(bins == b) else None
                    for b in range(5)
                ]
            results.append(
                {
                    "setting": setting,
                    "steps": int(t),
                    "points": len(s),
                    "seeds": len(seeds),
                    "robust_rule": f"EBI > {EBI_TARGET:g} and welfare above reference "
                    f"in at least {need}/{len(seeds)} matched seeds",
                    "median_ebi_gt_target": len(high),
                    "median_welfare_above_reference": int(np.sum(gain > 0)),
                    "robust_coexistence": int(np.sum(robust)),
                    "robust_given_high_ebi": int(sum(x["coexist_seeds"] >= need for x in high)),
                    "robust_with_absorption_off": int(
                        sum(x["off_coexist_seeds"] >= need for x in s)
                    ),
                    "on_beats_off": int(sum(x["on_vs_off_welfare"] > 0 for x in s)),
                    "welfare_gain_p10_p50_p90": np.quantile(gain, [0.1, 0.5, 0.9]).tolist(),
                    "spearman_with_welfare_gain": {
                        name: finite(spearmanr(x[:, j], gain).statistic)
                        for j, name in enumerate(NAMES)
                    },
                    "robust_share_by_quintile": quintiles,
                    "archived_best_point": stats["best"],
                }
            )
    return results, per_point


def report(results):
    for r in results:
        n = r["points"]
        print(
            f"{r['setting']:>10} t={r['steps']:>3}: robust coexistence "
            f"{r['robust_coexistence']}/{n}; median EBI>10 {r['median_ebi_gt_target']}/{n}; "
            f"of those robust {r['robust_given_high_ebi']}; absorption off "
            f"{r['robust_with_absorption_off']}/{n}; best point "
            f"{r['archived_best_point']['coexist_seeds']}/{r['seeds']} seeds"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--points", type=int, default=1024)
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--start", type=int, default=71001)
    parser.add_argument("--sobol-seed", type=int, default=20261215)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--status", action="store_true", help="Read only progress report")
    args = parser.parse_args()

    points = sample_points(args.points, args.sobol_seed)
    seeds = list(range(args.start, args.start + args.seeds))
    todo = list(jobs(points, seeds))
    log = args.out / "rows.jsonl"
    rows = load_rows(log)
    done = {key_of(r) for r in rows}
    if args.status:
        print(f"{len(done)}/{len(todo)} simulation jobs saved in {args.out}")
        if (args.out / "summary.json").exists():
            report(json.loads((args.out / "summary.json").read_text()))
        return

    manifest = {
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "search_sha256": hashlib.sha256(POINT.read_bytes()).hexdigest(),
        "bounds": [list(b) for b in SEARCH_BOUNDS],
        "sobol_seed": args.sobol_seed,
        "world_seeds": seeds,
        "checkpoints": CHECKPOINTS,
        "points": points,
    }
    args.out.mkdir(parents=True, exist_ok=True)
    saved = args.out / "manifest.json"
    if saved.exists():
        old = json.loads(saved.read_text())
        if {k: v for k, v in old.items() if k != "git_head"} != {
            k: v for k, v in json.loads(json.dumps(manifest)).items() if k != "git_head"
        }:
            parser.error(f"{saved} describes a different study; use a new --out")
    else:
        write_json(saved, manifest)

    # Rewrite without any torn tail so appends stay line-aligned.
    with log.open("w") as dst:
        dst.writelines(json.dumps(r, allow_nan=False) + "\n" for r in rows)
    pending = [j for j in todo if (j[0], j[2], j[3]) not in done]
    print(f"{len(done)}/{len(todo)} saved; running {len(pending)}", flush=True)
    with log.open("a") as dst, ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(run_job, j) for j in pending]
        for i, future in enumerate(as_completed(futures), 1):
            row = future.result()
            dst.write(json.dumps(row, allow_nan=False) + "\n")
            dst.flush()
            rows.append(row)
            if i % 500 == 0 or i == len(pending):
                print(f"{len(done) + i}/{len(todo)} jobs", flush=True)

    results, per_point = summarize(points, rows, seeds)
    write_json(args.out / "points.json", per_point)
    write_json(args.out / "summary.json", results)
    report(results)


if __name__ == "__main__":
    main()
