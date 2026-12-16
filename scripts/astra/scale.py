"""Exploratory H3 matched-seed decomposition. Write only to a new scratch directory."""

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from engine.core.world import World
from engine.scenarios import get_scenario

# Prototype multiplier, pair multiplier, requested network, real mass multiplier, chunk cap.
ARMS = {
    "small": (1, 1, "sbm", 1, 1000000),
    "medium": (10, 10, "sbm", 1, 1000000),
    "mixed": (1, 1, "well_mixed", 1, 1000000),
    "population": (10, 1, "well_mixed", 1, 1000000),
    "pairs": (1, 10, "well_mixed", 1, 1000000),
    "mass": (1, 1, "well_mixed", 0.1, 1000000),
    "chunk": (1, 1, "well_mixed", 1, 100000),
    "global_sbm": (1, 1, "sbm", 1, 1000000),
}
SEEDS = range(6)


def run(job):
    out, arm, seed, split = job
    n, pairs, network, mass, chunk = ARMS[arm]
    cfg = get_scenario("baroque_cathedral")
    if split:
        cfg.rng_split_mode = "per_component"
    cfg.seed, cfg.n_steps = seed, 30
    cfg.pairs_per_step *= pairs
    cfg.pair_chunk_size = chunk
    p = cfg.population
    p.seed = 1000000 + seed
    p.network_model = network
    if arm == "global_sbm":
        p.network_p_local = 0
    p.n_human_prototypes *= n
    p.n_agent_prototypes *= n
    p.n_humans_real *= mass
    p.n_agents_real *= mass
    world = World.build(cfg)
    world.run(progress=False)
    m = world.metrics.history.steps[-1]
    row = {
        "seed": seed,
        "arm": arm,
        "adjacency": world.population.adjacency is not None,
        "ebi": m.exo_baroque_index,
        "nominal": m.nominal_gdp_cumulative,
        "real": m.real_welfare_cumulative,
        "welfare": m.real_per_capita_welfare,
    }
    if split:
        state = json.dumps(world.rngs["folding"].bit_generator.state, sort_keys=True)
        row["fold_state"] = hashlib.sha256(state.encode()).hexdigest()
    with (out / f"{arm}-{seed}.json").open("x") as f:
        json.dump(row, f)
    return arm, seed, row["ebi"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--split", action="store_true")
    args = parser.parse_args()
    args.out.mkdir()
    seeds = range(12) if args.split else SEEDS
    arms = ("small", "mixed", "medium", "chunk") if args.split else ARMS
    with ProcessPoolExecutor(args.workers) as pool:
        for record in pool.map(run, [(args.out, a, s, args.split) for s in seeds for a in arms]):
            print(*record, flush=True)
