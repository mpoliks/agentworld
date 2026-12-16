"""Generate held-out estimates from seed summaries only."""

import json
import sys

import numpy as np
import pandas as pd

from scripts.astra.passive.holdout import SEEDS, SETTINGS
from scripts.astra.passive.market import POLICIES


def summarize(frame):
    assert set(frame.case) == set(SETTINGS)
    assert set(frame.policy) == set(POLICIES)
    assert set(frame.maintenance) == {0, 1}
    assert (frame.replacement_diff == 0).all()
    ix = np.random.default_rng(20261216).integers(0, len(SEEDS), (20000, len(SEEDS)))

    def stats(x):
        x = np.asarray(x, float)
        assert np.isfinite(x).all()
        return [
            float(x.mean()),
            *np.quantile(x[ix].mean(axis=1), [0.025, 0.975]).tolist(),
            int((x > 0).sum()),
        ]

    cells = {}
    for (setting, kind, maintenance), s in frame.groupby(["case", "policy", "maintenance"]):
        s = s.sort_values("seed")
        assert list(s.seed) == list(SEEDS)
        cell = {}
        for name in s.columns:
            if name in ("seed", "case", "maintenance", "policy"):
                continue
            if name.endswith("_recovery"):
                y = s[name].dropna()
                cell[name] = {
                    "censored": len(s) - len(y),
                    "median_observed": float(y.median()) if len(y) else None,
                }
            else:
                cell[name] = stats(s[name])
        cell["discount_increment"] = stats(s.early_loss_welfare - s.early_parity_loss_welfare)
        cell["late_above_margin"] = stats(s.late_deficit_welfare - 0.05 * s.never_late)
        if maintenance:
            free = frame[
                (frame.case == setting) & (frame.policy == kind) & (frame.maintenance == 0)
            ].sort_values("seed")
            cell["maintenance_effect"] = stats(
                s.early_deficit_welfare.to_numpy() - free.early_deficit_welfare.to_numpy()
            )
        cells[f"{setting}/{kind}/{maintenance}"] = cell
    assert len(cells) == len(SETTINGS) * len(POLICIES) * 2
    return {"columns": ["mean", "lower", "upper", "positive_count"], "cells": cells}


if __name__ == "__main__":
    print(json.dumps(summarize(pd.read_csv(sys.argv[1])), indent=2, allow_nan=False))
