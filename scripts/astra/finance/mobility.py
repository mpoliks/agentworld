"""Post hoc short-run persistence audit. Read the same deterministic paths."""

import json
from itertools import product
from statistics import mean

from scripts.astra.finance.study import estimate, history, shocks


def retention(record, lag):
    groups = [set(row[1]) for row in record["days"]]
    assert all(len(group) == 4 for group in groups)
    return mean(len(groups[d] & groups[d - lag]) / 4 for d in range(lag, 100))


def run():
    data = {}
    for seed in range(100, 356):
        draws = shocks(seed)
        for c, policy, credit in product([2, 4], ["private", "recover"], [False, True]):
            if credit and policy == "recover":
                continue
            _, record = history(draws, c, policy, credit, True)
            for lag in (1, 5, 20):
                data.setdefault(f"{c}/{policy}/{int(credit)}/{lag}", []).append(
                    retention(record, lag)
                )
    out = {k: estimate(v) for k, v in data.items()}
    for c, lag in product((2, 4), (1, 5, 20)):
        out[f"{c}/private_minus_credit/{lag}"] = estimate(
            [
                x - y
                for x, y in zip(
                    data[f"{c}/private/0/{lag}"], data[f"{c}/private/1/{lag}"], strict=True
                )
            ]
        )
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
