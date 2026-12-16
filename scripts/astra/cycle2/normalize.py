"""Generate paired normalization summary. Read-only input directory, stdout JSON."""

import json
import sys
from itertools import product

import numpy as np

from scripts.astra.cycle2.exposure import CASES, LEDGERS, SEEDS
from scripts.astra.cycle2.ledger import estimate, ledger, read, score


def report(folder, panel):
    result = {
        "seeds": list(SEEDS[panel]),
        "metrics": ["credited", "ebi", "net", "cap_fraction"],
        "interval": ["mean", "lower", "upper", "positive_count"],
        "cases": {},
    }
    for name in CASES:
        blocks = {}
        for r, g in product((1, 2), (0, 1)):
            rows = []
            for seed in SEEDS[panel]:
                c, v, cap = read(folder, seed, r, g, name)
                rows.append(score(ledger(c, v, cap), c.topology.base_variance_absorption))
            blocks[r, g] = np.array(rows)
        case = {}
        for i, k in enumerate(LEDGERS):
            x = {f"{r}x-g{g}": b[:, i] for (r, g), b in blocks.items()}
            case[k] = {
                "means": {key: vals.mean(axis=0).tolist() for key, vals in x.items()},
                "resolution": {
                    g: [estimate(blocks[2, g][:, i, j] / blocks[1, g][:, i, j]) for j in (0, 1)]
                    for g in (0, 1)
                },
                "local_minus_global": {
                    r: [estimate(blocks[r, 1][:, i, j] - blocks[r, 0][:, i, j]) for j in (0, 1)]
                    for r in (1, 2)
                },
                "seed_metrics": {key: vals.tolist() for key, vals in x.items()},
            }
        result["cases"][name] = case
    return result


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1], sys.argv[2]), indent=2))
