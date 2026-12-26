"""One representative per regular graph degree. Exact one-date outcome probabilities."""

import sys
from functools import lru_cache
from itertools import product
from math import exp, log
from pathlib import Path

from scripts.astra.delegation import write

EPS = 1e-10
SCENARIOS = {
    "base": {},
    "half_common": {"z": 0.5},
    "common": {"z": 1},
    "neutral": {"r": 0},
    "low_risk_aversion": {"r": 1},
    "high_risk_aversion": {"r": 4},
    "perfect_spec": {"q": 1},
    "high_admin": {"admin": 0.04},
    "zero_admin": {"admin": 0},
    "free_instructions": {"command": 0},
    "flat": {"flat": True},
    "directed": {"directed": True},
}
MODES = ("self", "bargain", "delegate")


@lru_cache(None)
def moments(p, k, z, r):
    # Own outcome first. The other k-1 members are exchangeable.
    mean = second = absolute = laplace = mass = 0.0
    for outcomes in product((0, 1), repeat=k):
        wins = sum(outcomes)
        marginal = p if wins == k else 1 - p if not wins else 0
        prob = (1 - z) * p**wins * (1 - p) ** (k - wins) + z * marginal
        mass += prob
        net = wins / k
        mean += prob * net
        second += prob * net**2
        absolute += prob * abs(outcomes[0] - net)
        laplace += prob * exp(-r * net)
    assert abs(mean - p) < EPS and abs(mass - 1) < EPS
    return -log(laplace) / r if r else mean, max(0.0, second - mean**2), absolute


def choices(
    p,
    c,
    f,
    z=0,
    r=2,
    q=0.95,
    admin=0.01,
    command=0.02,
    flat=False,
    directed=False,
    size=4,
    law=moments,
):
    if size < 2 or size % 2:
        raise ValueError(size)
    for power, (mode, success, expense) in enumerate(
        zip(MODES, (p, q, q), (0, c, 0.1 + command), strict=True)
    ):
        menus = [("none", 1, 0, 0, 0)]
        menus.extend(
            (f"degree{d}", d + 1, 1, d * size // 2, d * f * (1 if directed else 0.5))
            for d in range(1, size)
        )
        menus.append(("pool", size, 2, size, (2 if directed else 1) * f + admin))
        if flat:
            menus.append(("flat", size, 1, size, f))
        for form, k, depth, links, fee in menus:
            ce, var, delta = law(success, k, z, r)
            cost = expense + fee
            external = success * (k - 1) / k
            yield {
                "mode": mode,
                "form": form,
                "delegated": int(power == 2),
                "depth": depth,
                "agreements": links,
                "production": success,
                "operating": expense,
                "finance": fee,
                "net": success - cost,
                "variance": var,
                "gross_claims": 2 * success if depth == 2 else external,
                "external": external,
                "absolute_transfer": delta,
                "ce": ce - cost,
            }


def best(rows):
    high = max(x["ce"] for x in rows)
    top = [x for x in rows if high - x["ce"] <= EPS]
    return min(top, key=lambda x: (x["depth"], x["agreements"], MODES.index(x["mode"]))), len(top)


def solve(p, c, f, scenario="base"):
    rows = list(choices(p, c, f, **SCENARIOS[scenario]))
    return describe(p, c, f, scenario, rows)


def describe(p, c, f, scenario, rows):
    x, ties = best(rows)
    out = {"case": scenario, "p": p, "c": c, "f": f, **x, "ties": ties}
    for key, selected in [
        ("direct", [a for a in rows if a["depth"] < 2]),
        ("uninsured", [a for a in rows if not a["depth"]]),
        ("other_power", [a for a in rows if a["delegated"] != x["delegated"]]),
    ]:
        alt, _ = best(selected)
        out[key + "_gain"] = max(0.0, x["ce"] - alt["ce"])
        if key != "other_power":
            out[key + "_net"] = alt["net"]
            out[key + "_mode"] = alt["mode"]
            out[key + "_form"] = alt["form"]
    return {k: round(v, 10) if isinstance(v, float) else v for k, v in out.items()}


def scan(scenario):
    rows = [solve(i / 100, j / 200, j / 200, scenario) for i in range(50, 101) for j in range(51)]
    return rows


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    write(
        folder / "corners.csv",
        [
            solve(p, c, f, s)
            for s, p, c, f in product(SCENARIOS, (0.6, 0.98), (0.2, 0.06), (0.2, 0.06))
        ],
    )
    counts = []
    for s in SCENARIOS:
        rows = scan(s)
        if s == "base":
            write(folder / "surface.csv", rows)
        counts.append(
            {
                "case": s,
                "cells": len(rows),
                "ties": sum(x["ties"] > 1 for x in rows),
                **{
                    a + str(b): sum(x["mode"] == a and x["depth"] == b for x in rows)
                    for a, b in product(MODES, range(3))
                },
            }
        )
    write(folder / "counts.csv", counts)
