"""Read-only fold replay. State-independent transactions only."""

import copy
from pathlib import Path

import numpy as np

from engine.core.folding import _productive_share_at_depth, fold_surplus
from engine.core.topology import Topology
from engine.core.world import _build_rng_dict
from scripts.astra.cycle2.exposure import config


def read(folder, seed, r, g, name):
    with np.load(Path(folder) / f"{seed}-{r}-{g}-{name}.npz") as f:
        return config(name, seed, r, g), f["values"], float(f["cap"])


def ledger(c, values, cap, depth=None, mult=None):
    """Return step × account arrays of net base, nominal, unit credit and credit ceiling."""
    cfg = copy.deepcopy(c.topology)
    topo = Topology.build(cfg)
    # Pad lower depths with the same six-draw reference path each step.
    master = _build_rng_dict(c.seed, c.rng_split_mode)["folding"]
    reference = Topology.build(copy.deepcopy(c.topology))
    if depth is not None:
        cfg.folding_max_depth = depth
    if mult is not None:
        cfg.fold_nominal_multiplier = mult
    cfg.base_variance_absorption = 1.0
    result = []
    for i, step in enumerate(values):
        pressure = i / (c.n_steps - 1) * cfg.alpha if cfg.folding_pressure_feedback else None
        row = []
        for real, nominal in step:
            f = fold_surplus(
                real,
                nominal,
                topo,
                copy.deepcopy(master),
                cap_intermediating=cap,
                fold_pressure=pressure,
            )
            slope = sum(
                v * _productive_share_at_depth(cap, d, topo) * cfg.productive_decay ** (d - 1)
                for d, v in enumerate(f.per_depth_contribution, 1)
            )
            row.append(
                [
                    real - f.real_subtracted,
                    nominal + f.nominal_added,
                    slope,
                    real * cfg.max_productive_real_share,
                ]
            )
        fold_surplus(*step[0], reference, master, cap_intermediating=cap, fold_pressure=pressure)
        result.append(row)
    return np.array(result).transpose(2, 0, 1) / c.population.n_humans_real


def score(tape, absorption):
    net, nom, slope, ceiling = tape
    credit = np.minimum(slope * absorption, ceiling)
    welfare = (net + credit).sum(axis=0)
    return np.stack(
        [
            welfare,
            nom.sum(axis=0) / welfare,
            net.sum(axis=0),
            ((slope * absorption >= ceiling) & (ceiling > 0)).mean(axis=0),
        ],
        axis=-1,
    )


def estimate(x):
    x = np.asarray(x)
    boot = np.random.default_rng(20261216).choice(x, (20000, len(x))).mean(axis=1)
    return [float(x.mean()), *np.quantile(boot, [0.025, 0.975]).tolist(), int((x > 0).sum())]
