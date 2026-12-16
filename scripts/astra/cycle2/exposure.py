"""Generate local, frozen transaction paths for paired accounting experiments."""

import argparse
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from engine.core.transactions import _sample_partners, coasean_step
from engine.core.world import World
from engine.scenarios import _apply_empirical_topology, coasean_paradise, get_scenario
from engine.validation.adversarial import _build_cfg, _RunSpec

SEEDS = {"discovery": range(71001, 71007), "holdout": range(72001, 72013)}
CASES = ("candidate", "paradise", "cathedral")
LEDGERS = ("canonical", "ratio", "draw")
POINT = json.loads(Path("outputs/validation/adversarial_search.json").read_text())["best_point"]


def config(name, seed, r, graph):
    if name == "candidate":
        c = _build_cfg(POINT, seed, _RunSpec())
    elif name == "paradise":
        c = coasean_paradise()
    elif name == "cathedral":
        c = get_scenario("baroque_cathedral")
    else:
        raise ValueError(name)
    _apply_empirical_topology(c)
    c.population.network_model = "sbm" if graph else "well_mixed"
    c.population.n_human_prototypes = 600 * r
    c.population.n_agent_prototypes = 6000 * r
    c.population.seed = seed + 7
    c.seed = seed
    c.rng_split_mode = "per_component"
    c.n_steps = 30
    c.pairs_per_step = 20000 * r
    return c


def accounts(weighted, plain, mass, m, h):
    """Return canonical and two fixed-exposure totals for arbitrary flow vectors."""
    return np.stack((weighted, weighted * (h / mass), plain * (h / m)))


def path(c):
    w = World.build(c)
    p = w.population
    assert (p.adjacency is not None) == (c.population.network_model == "sbm")
    # Sampling uses cached class probabilities. Replace only the aggregation
    # weights on a shallow shadow so every draw has unit mass in the second call.
    dynamic = c.topology.institutions.enabled or c.topology.pop_dynamics.enabled
    m = c.pairs_per_step
    h = p.config.n_humans_real
    tape = []
    for _ in range(c.n_steps):
        shadow = copy.copy(p)
        shadow.weight = np.ones(p.n, dtype=float)
        shadow.total_weight = 1.0
        rng = copy.deepcopy(w.rngs)
        net = copy.deepcopy(rng["network"])
        a, b = _sample_partners(p, w.topology, m, net)
        mass = np.dot(p.weight[a].astype(float), p.weight[b].astype(float)) / p.total_weight

        def flows(pop, streams):
            tx = coasean_step(pop, w.topology, streams, n_pairs=m)
            return np.array([tx.real_surplus_added, tx.nominal_volume])

        orig = flows(p, copy.deepcopy(w.rngs) if dynamic else w.rngs)
        plain = flows(shadow, rng)
        if dynamic:
            w.step()  # Keep the canonical state transition, including firm and capability updates.
        assert (
            net.bit_generator.state
            == rng["network"].bit_generator.state
            == w.rngs["network"].bit_generator.state
        )
        tape.append(accounts(orig, plain, mass, m, h))
    return np.array(tape), w._cap_intermediating_mean


def job(args):
    folder, seed, r, g, name = args
    values, cap = path(config(name, seed, r, g))
    with (folder / f"{seed}-{r}-{g}-{name}.npz").open("xb") as f:
        np.savez(f, values=values, cap=cap)
    return (seed, r, g, name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=SEEDS)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    with ProcessPoolExecutor(2) as pool:
        for record in pool.map(job, product([args.out], SEEDS[args.panel], (1, 2), (0, 1), CASES)):
            print(*record, flush=True)
