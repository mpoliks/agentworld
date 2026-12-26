"""Exploratory extension using a closed form for arbitrary even group sizes."""

import sys
from functools import lru_cache
from itertools import product
from math import exp, log
from pathlib import Path

from scripts.astra.authority_claims import choices, describe, write


@lru_cache(None)
def closed(p, k, z, r):
    laplace = (1 - z) * (1 - p + p * exp(-r / k)) ** k + z * (1 - p + p * exp(-r))
    v = p * (1 - p)
    return (-log(laplace) / r if r else p, v * (z + (1 - z) / k), 2 * v * (1 - z) * (1 - 1 / k))


SIZES = (2, 4, 8, 16, 32, 64)
CASES = ("base", "flat", "half", "common", "directed", "rising")


def scale(size, p, fee, r, case):
    admin = 0.01 * max(1, size / 4) if case == "rising" else 0.01
    z = {"half": 0.5, "common": 1}.get(case, 0)
    rows = list(
        choices(
            p,
            fee,
            fee,
            r=r,
            admin=admin,
            z=z,
            flat=case == "flat",
            directed=case == "directed",
            size=size,
            law=closed,
        )
    )
    return {"size": size, "r": r, **describe(p, fee, fee, case, rows)}


def ranges(size, p, r, case):
    rows = [scale(size, p, j / 200, r, case) for j in range(51)]
    strict = [x for x in rows if x["direct_gain"] > 0]
    return {
        "size": size,
        "p": p,
        "r": r,
        "case": case,
        "strict_count": len(strict),
        "fees": " ".join(str(x["f"]) for x in strict),
        "max_gain": max(x["direct_gain"] for x in rows),
        "at_06": rows[12]["direct_gain"],
        "at_20": rows[40]["direct_gain"],
    }


if __name__ == "__main__":
    path = Path(sys.argv[1])
    write(path / "scale.csv", [ranges(*v) for v in product(SIZES, (0.60, 0.98), (2, 4), CASES)])
    write(
        path / "scale_corners.csv",
        [scale(*v) for v in product(SIZES, (0.60, 0.98), (0.20, 0.06), (2, 4), CASES)],
    )
