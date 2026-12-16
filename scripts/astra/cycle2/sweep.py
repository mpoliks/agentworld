"""Frozen-seed sensitivity of credited and pre-credit welfare."""

import json
import sys
from itertools import product

import numpy as np

from scripts.astra.cycle2.exposure import LEDGERS, POINT, SEEDS
from scripts.astra.cycle2.ledger import estimate, ledger, read, score

PIN = POINT["base_variance_absorption"]
GRID = [0.0, 1e-6, 1e-5, 1e-4, 0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.4, PIN, 0.6]
DEPTHS = [0, 1, 2, 4, 6]


def crossing(tape, ref):
    # First strict improvement, infinity for unreachable. Never extrapolate.
    lo = np.zeros_like(ref)
    hi = np.full_like(ref, 0.6)
    for _ in range(40):
        mid = (lo + hi) / 2
        wins = score(tape, mid)[:, 0] > ref
        hi = np.where(wins, mid, hi)
        lo = np.where(wins, lo, mid)
    return np.where(score(tape, 0.6)[:, 0] > ref, hi, np.inf)


def summary(folder, panel):
    result = {
        "seeds": list(SEEDS[panel]),
        "absorption": GRID,
        "curve_columns": ["welfare", "EBI", "pre_credit", "cap_fraction"],
        "interval": ["mean", "lower", "upper", "positive_count"],
        "cells": {},
    }
    for r, g in product((1, 2), (0, 1)):
        refs = []
        samples = []
        for seed in SEEDS[panel]:
            refs.append(score(ledger(*read(folder, seed, r, g, "paradise")), 0.0)[:, 0])
            samples.append(read(folder, seed, r, g, "candidate"))
        refs = np.array(refs)
        for mult in (3, 1):
            pairs = {}
            for depth in DEPTHS:
                tapes = [ledger(*s, depth=depth, mult=mult) for s in samples]
                curve = np.array([[score(t, a) for a in GRID] for t in tapes])
                roots = np.array([crossing(t, ref) for t, ref in zip(tapes, refs, strict=True)])
                for idx, label in enumerate(LEDGERS):
                    rows = curve[:, :, idx]
                    base = refs[:, idx]
                    margin = rows[:, GRID.index(PIN), 0] - base
                    off = rows[:, 0, 0] - base
                    roots_i = roots[:, idx]
                    key = f"{r}x-g{g}-{label}-m{mult}"
                    cell = result["cells"].setdefault(
                        key, {"reference": base.tolist(), "depth": {}}
                    )
                    cell["depth"][depth] = {
                        "curve": rows.mean(axis=0).tolist(),
                        "on_delta": estimate(margin),
                        "off_delta": estimate(off),
                        "on_seed": margin.tolist(),
                        "off_seed": off.tolist(),
                        "crossings": [float(x) if np.isfinite(x) else None for x in roots_i],
                        "crossing_interval": estimate(roots_i)
                        if np.isfinite(roots_i).all()
                        else None,
                    }
                    if depth == 2:
                        pairs[idx] = roots_i
                    if depth == 6:
                        ok = np.isfinite(pairs[idx]) & np.isfinite(roots_i)
                        cell["paired_crossings"] = int(ok.sum())
                        cell["d2_minus_d6"] = (
                            estimate(pairs[idx][ok] - roots_i[ok]) if ok.all() else None
                        )
    return result


if __name__ == "__main__":
    print(json.dumps(summary(sys.argv[1], sys.argv[2]), allow_nan=False, separators=(",", ":")))
