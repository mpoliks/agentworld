"""Exploratory representability check. Toggle accounting on the dynamic Cathedral."""

import argparse
import json
from itertools import product

import numpy as np

from engine.core.world import World
from scripts.astra.cycle2.exposure import POINT, config

FIELDS = ("wealth", "capability", "firm_id", "sector", "stack")
ARMS = ("never", "withdraw", "retain", "no_credit")


def probe(seed, graph, mode, stress=False):
    arms = (*ARMS, "sham") if stress else ARMS
    worlds = {}
    for arm in arms:
        c = config("cathedral", seed, 1, graph)
        c.rng_split_mode = mode
        if stress:
            c.topology.institutions.formation_surplus_threshold = 0.0001
        if arm == "sham":
            c.topology.fold_real_efficiency = 1.0
        worlds[arm] = World.build(c)
    depth = c.topology.folding_max_depth
    phases = {
        "initial": range(1, 6),
        "active": range(6, 16),
        "withdrawal": range(16, 21),
        "removed": range(21, 31),
    }
    rows = {}
    changed = False
    for phase, steps in phases.items():
        gaps = {arm: [] for arm in arms[1:]}
        mismatches = {arm: set() for arm in arms[1:]}
        for t in steps:
            reference = worlds["never"].population
            for arm, w in worlds.items():
                enabled = arm != "never" and t >= 6 and (t <= 20 or arm == "retain")
                w.topology.cfg.folding_max_depth = depth if enabled else 0
                w.topology.cfg.base_variance_absorption = (
                    POINT["base_variance_absorption"]
                    if enabled and t <= 15 and arm not in ("no_credit", "sham")
                    else 0.0
                )
                step = w.step()
                if arm == "withdraw":
                    withdrawal_flow = step.real_welfare_step
                if arm == "sham":
                    assert all(
                        np.array_equal(
                            getattr(worlds["withdraw"].population, k), getattr(w.population, k)
                        )
                        for k in FIELDS
                    )
                    if t > 20:
                        assert step.real_welfare_step == withdrawal_flow
                if arm == "never":
                    base = step.real_welfare_step
                    changed |= bool((reference.firm_id >= 0).any())
                    continue
                gaps[arm].append((step.real_welfare_step - base) / c.population.n_humans_real)
                for k in FIELDS:
                    if not np.array_equal(getattr(reference, k), getattr(w.population, k)):
                        mismatches[arm].add(k)
        rows[phase] = {
            a: {
                "flow_delta": sum(gaps[a]),
                "different_fields": sorted(mismatches[a]),
                "peak_abs_gap": max(map(abs, gaps[a])),
            }
            for a in gaps
        }
    return {
        "seed": seed,
        "graph": graph,
        "mode": mode,
        "observed_membership": changed,
        "phases": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stress", action="store_true")
    args = parser.parse_args()
    seeds = range(74001, 74007) if args.stress else range(73001, 73007)
    print(
        json.dumps(
            [
                probe(*job, stress=args.stress)
                for job in product(seeds, (0, 1), ("per_component", "legacy"))
            ],
            indent=2,
        )
    )
