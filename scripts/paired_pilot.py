"""Run the local, paired productive-folding experiment without updating baselines."""

import argparse
import hashlib
import json
import platform
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy

from engine.core.world import World
from engine.runner import _serializable_config
from engine.scenarios import _apply_empirical_topology, coasean_paradise
from engine.validation.adversarial import _build_cfg, _RunSpec

ROOT = Path(__file__).resolve().parents[1]
POINT = ROOT / "outputs/validation/adversarial_search.json"
RUN = ROOT / ".agentworld/runs/folding-v1"
SETTINGS = ("well_mixed", "networked")
ARMS = ("reference", "productive", "disabled")
CHECKPOINTS = (30, 100, 200)


def configs(point, seed, setting, spec):
    # Use the raw factory, not the registry wrapper which forces the network on.
    reference = coasean_paradise()
    reference.population.n_human_prototypes = spec.n_human_prototypes
    reference.population.n_agent_prototypes = spec.n_agent_prototypes
    reference.pairs_per_step = spec.pairs_per_step
    reference.n_steps = spec.n_steps
    reference.seed = seed
    reference.population.seed = seed + 7
    arms = {
        "reference": reference,
        "productive": _build_cfg(point, seed, spec),
        "disabled": _build_cfg(point, seed, spec),
    }
    arms["disabled"].topology.base_variance_absorption = 0.0
    for cfg in arms.values():
        cfg.rng_split_mode = "per_component"
        if setting == "networked":
            # The full substrate wrapper would also clear the treatment.
            _apply_empirical_topology(cfg)
    return arms


def run_pair(job):
    seed, setting = job[1:3]
    return {"seed": seed, "setting": setting, "arms": run_arms(*job, ARMS)}


def run_arms(point, seed, setting, spec, checkpoints, arms):
    data = {}
    for arm, cfg in configs(point, seed, setting, spec).items():
        if arm not in arms:
            continue
        world = World.build(cfg)
        if (world.population.adjacency is not None) != (setting == "networked"):
            raise RuntimeError("Network fallback would invalidate this comparison")
        history = world.run(progress=False).history.steps
        data[arm] = {}
        for t in checkpoints:
            m = history[t - 1]
            data[arm][str(t)] = {
                "welfare": m.real_per_capita_welfare,
                "ebi": m.exo_baroque_index,
                "legibility": m.human_legibility_index,
                "gini": m.gini_wealth,
            }
    return data


def summarize(rows, checkpoints):
    results = []
    for setting in SETTINGS:
        group = [r["arms"] for r in rows if r["setting"] == setting]
        for t in checkpoints:
            values = {
                arm: {
                    k: np.array([row[arm][str(t)][k] for row in group])
                    for k in group[0][arm][str(t)]
                }
                for arm in ARMS
            }

            medians = {
                arm: {k: float(np.median(v)) for k, v in values[arm].items()} for arm in ARMS
            }
            contrasts = {}
            for a, b in [
                ("productive", "reference"),
                ("disabled", "reference"),
                ("productive", "disabled"),
            ]:
                delta = values[a]["welfare"] - values[b]["welfare"]
                contrasts[f"{a}_vs_{b}"] = {
                    "welfare_delta_p10_p50_p90": np.quantile(delta, [0.1, 0.5, 0.9]).tolist(),
                    "higher_welfare_and_ebi_gt_10": int(
                        np.sum((delta > 0) & (values[a]["ebi"] > 10))
                    ),
                }
            results.append(
                {
                    "setting": setting,
                    "steps": t,
                    "n": len(group),
                    "medians": medians,
                    "contrasts": contrasts,
                }
            )
    return results


def write_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RUN)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--seeds", type=int, default=32)
    parser.add_argument("--start", type=int, default=61001)
    args = parser.parse_args()
    if args.seeds < 1 or args.workers < 1 or args.start < 0:
        parser.error("Need positive seeds and workers, nonnegative start")

    spec = _RunSpec(n_steps=CHECKPOINTS[-1])
    raw = POINT.read_bytes()
    point = json.loads(raw)["best_point"]
    seeds = list(range(args.start, args.start + args.seeds))
    templates = {
        setting: {
            k: _serializable_config(v) for k, v in configs(point, seeds[0], setting, spec).items()
        }
        for setting in SETTINGS
    }
    meta = {
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "search_sha256": hashlib.sha256(raw).hexdigest(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "world_seeds": seeds,
        "population_seed_offset": 7,
        "checkpoints": CHECKPOINTS,
        "first_seed_configs": templates,
    }
    args.out.mkdir(exist_ok=False, parents=True)
    write_json(args.out / "manifest.json", meta)
    jobs = [(point, s, setting, spec, CHECKPOINTS) for s in seeds for setting in SETTINGS]
    rows = []
    with (args.out / "pairs.jsonl").open("x") as log, ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(run_pair, jobs):
            log.write(json.dumps(row, allow_nan=False) + "\n")
            log.flush()
            rows.append(row)
            if len(rows) % 8 == 0:
                print(f"{len(rows)}/{len(jobs)} matched triples", flush=True)
    results = summarize(rows, CHECKPOINTS)
    write_json(args.out / "summary.json", results)
    for r in results:
        wins = [c["higher_welfare_and_ebi_gt_10"] for c in r["contrasts"].values()]
        print(
            r["setting"], r["steps"], f"vs reference: on {wins[0]}/{r['n']}, off {wins[1]}/{r['n']}"
        )


if __name__ == "__main__":
    main()
