"""Exploratory occupancy-only diagnostic, no production or beneficiaries."""

import json
from statistics import mean
from unittest.mock import patch

from scripts.astra.machines.grants import estimate, game, serial


@patch("scripts.swarm.native.sandbox.ThreadPoolExecutor", serial)
def run():
    levels = []
    diffs = []
    for seed in range(912000, 912024):
        values = {k: mean(x[0] for x in game(seed, k)) for k in ("marker", "none")}
        levels.append(values["marker"])
        diffs.append(values["marker"] - values["none"])
    return {"marker": estimate(levels), "marker_minus_none": estimate(diffs), "differences": diffs}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
