"""Exact marginal sensitivity under stated multinomial scenarios, no inference."""

import json

from scipy.stats import multinomial

from .analysis import interval


def power(n, plus, minus):
    p = [plus, minus, 1 - plus - minus]
    one = [
        interval([(True, False)] * j + [(False, False)] * (n - j))["lower"] for j in range(n + 1)
    ]
    # L(j) = lower(j) - upper(0), subtract the incremental upper bound.
    other = [
        interval([(False, True)] * j + [(False, False)] * (n - j))["lower"] for j in range(n + 1)
    ]
    wins = [
        [a, b, n - a - b]
        for a in range(n + 1)
        for b in range(n - a + 1)
        if one[a] + other[b] - other[0] > 0.2
    ]
    return float(multinomial.pmf(wins, n, p).sum()) if wins else 0


if __name__ == "__main__":
    print(
        json.dumps(
            {
                f"{n}-{a}-{b}": power(n, a, b)
                for n in (48, 96)
                for a, b in [(0.5, 0.1), (0.65, 0.05), (0.75, 0.05)]
            },
            indent=2,
        )
    )
