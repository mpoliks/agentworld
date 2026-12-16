"""Cross-check archived seed summaries and print the preregistered-in-branch checks."""

import json
from pathlib import Path

import numpy as np

from scripts.astra.cycle2.exposure import SEEDS
from scripts.astra.cycle2.sweep import PIN

ROOT = Path("outputs/astra/cycle2")


def check(panel):
    exposure, sweep = [
        json.loads((ROOT / f"{kind}-{panel}.json").read_text()) for kind in ("exposure", "sweep")
    ]
    assert exposure["seeds"] == sweep["seeds"] == list(SEEDS[panel])
    assert len(sweep["cells"]) == 24
    pin = sweep["absorption"].index(PIN)
    count = len(SEEDS[panel])
    checks = []
    for key, c in sweep["cells"].items():
        scale, g, account, mult = key.split("-")
        cell = c["depth"]["6"]
        if mult == "m3":
            data = exposure["cases"]["candidate"][account]["seed_metrics"][f"{scale}-{g}"]
            np.testing.assert_allclose(np.mean(data, axis=0), cell["curve"][pin])
            np.testing.assert_allclose(np.array(data)[:, 0] - c["reference"], cell["on_seed"])
        for d in c["depth"].values():
            curves = np.array(d["curve"])
            np.testing.assert_allclose(curves[:, 2], curves[0, 0])
        checks.append(
            (
                cell["on_delta"][1] > 0,
                cell["off_delta"][2] < 0,
                c["paired_crossings"] == count and c["d2_minus_d6"][1] > 0,
            )
        )
    print(
        panel,
        "positive credit margin, negative off margin, d2 > d6 (intervals)",
        np.sum(checks, axis=0),
        "/ 24",
    )


if __name__ == "__main__":
    for panel in SEEDS:
        check(panel)
