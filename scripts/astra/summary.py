"""Summarise terminal seed metrics only. Usage: python -m scripts.astra.summary LEGACY SPLIT."""

import json
import sys
from pathlib import Path

import numpy as np

from scripts.astra.scale import ARMS, SEEDS


def estimate(x):
    means = np.random.default_rng(20261216).choice(x, (20000, len(x))).mean(axis=1)
    return [float(x.mean()), *np.quantile(means, [0.025, 0.975]).tolist(), int((x > 0).sum())]


def report(folder, split):
    arms = ["small", "mixed", "medium", "chunk"] if split else list(ARMS)
    seeds = range(12) if split else SEEDS
    data = {}
    states = {}
    for a in arms:
        rows = []
        for s in seeds:
            obj = json.loads((folder / f"{a}-{s}.json").read_text())
            assert (obj["seed"], obj["arm"]) == (s, a)
            assert obj["adjacency"] == (a in {"small", "global_sbm"})
            if split:
                assert states.setdefault(s, obj["fold_state"]) == obj["fold_state"]
            rows.append([obj[k] for k in ("ebi", "nominal", "real", "welfare")])
        data[a] = np.array(rows)
        assert np.isfinite(data[a]).all()
        np.testing.assert_allclose(data[a][:, 0], data[a][:, 1] / data[a][:, 2], rtol=1e-10)
    comparisons = [("small", "medium"), ("small", "mixed"), ("mixed", "medium"), ("chunk", "mixed")]
    if not split:
        comparisons += [(a, "mixed") for a in ("population", "pairs", "mass", "global_sbm")]
        np.testing.assert_array_equal(data["global_sbm"], data["mixed"])
        np.testing.assert_allclose(data["mass"][:, 0], data["mixed"][:, 0], rtol=1e-8)
    results = {}
    for a, b in comparisons:
        x, y = data[a], data[b]
        results[f"{a} minus {b}"] = {
            "ebi": estimate(x[:, 0] - y[:, 0]),
            "welfare": estimate(x[:, 3] - y[:, 3]),
            "welfare_pct": estimate(100 * (x[:, 3] / y[:, 3] - 1)),
        }
    return {
        "columns": ["ebi", "nominal", "real", "welfare"],
        "seeds": list(seeds),
        "terminal": {k: v.tolist() for k, v in data.items()},
        "means": {k: v.mean(axis=0).tolist() for k, v in data.items()},
        "paired": results,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "interval": ["mean", "percentile_025", "percentile_975", "positive_count"],
                "legacy": report(Path(sys.argv[1]), False),
                "split": report(Path(sys.argv[2]), True),
            },
            indent=2,
        )
    )
