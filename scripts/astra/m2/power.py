"""Planning sensitivity only. No fitted model variance or outcome data."""

import json
from math import ceil, sqrt

from scipy.stats import norm


def sensitivity(n, sd):
    se = sd / sqrt(n)
    return {
        "networks": n,
        "assumed_paired_sd": sd,
        "effect_80": se * (2.43 + norm.ppf(0.8)),
        "power_plus_10pp": norm.cdf(0.10 / se - 2.43),
        "equivalence_at_zero": max(0, 2 * norm.cdf(0.10 / se - 2.43) - 1),
        "networks_80_equivalence": ceil(((2.43 + norm.ppf(0.90)) * sd / 0.10) ** 2),
    }


if __name__ == "__main__":
    print(json.dumps([sensitivity(n, s) for n in (143, 192) for s in (0.2, 0.3, 0.5)], indent=2))
