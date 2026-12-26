"""Finite two-party bargaining benchmark, entirely independent of Transition."""

import csv
import sys
from functools import lru_cache
from itertools import product
from pathlib import Path
from typing import NamedTuple

COSTS = (0, 0.02, 0.05, 0.1, 0.2)
EPS = 1e-10


def error(n, curve):
    if curve == "constant":
        return 0.4
    if curve == "hyperbolic":
        return 0.4 / (1 + n / 4)
    if curve != "learning":
        raise ValueError(curve)
    return 0.4 * 2 ** (-n / 4)


def static(n, h, c, curve, setup):
    direct = min(error(n, curve), c)
    gap = (direct - 0.02) * h - setup
    return {
        "experience": n,
        "horizon": h,
        "cost": c,
        "curve": curve,
        "setup": setup,
        "delegation_advantage": round(gap, 10),
        "delegate": int(gap > EPS),
    }


class Plan(NamedTuple):
    value: float
    tasks: float
    ever: float
    choice: str


def solve(horizon, c, curve, survival, allowed=True):
    block = sum(survival**j for j in range(10))

    @lru_cache(None)
    def opt(t, n):
        if not t:
            return Plan(0.0, 0.0, 0.0, "end")
        lose = error(n, curve)
        a, b = opt(t - 1, n + 1), opt(t - 1, n)

        def mix(x, y):
            return survival * ((1 - lose) * x + lose * y)

        best = Plan(
            1 - lose + mix(a.value, b.value), mix(a.tasks, b.tasks), mix(a.ever, b.ever), "self"
        )
        deal = Plan(1 - c + survival * a.value, survival * a.tasks, survival * a.ever, "bargain")
        if deal.value > best.value + EPS:
            best = deal
        if allowed and t >= 10:
            after = opt(t - 10, n + 10)
            delegated = Plan(
                0.98 * block - 1 + survival**10 * after.value,
                block + survival**10 * after.tasks,
                1.0,
                "delegate",
            )
            if delegated.value > best.value + EPS:
                best = delegated
        return best

    result = opt(horizon, 0)
    opt.cache_clear()
    return result


def dynamic(h, c, curve, p):
    plan = solve(h, c, curve, p)
    gain = plan.value - solve(h, c, curve, p, False).value
    assert gain >= -EPS
    return {
        "horizon": h,
        "cost": c,
        "curve": curve,
        "survival": p,
        "first": plan.choice,
        "ever": round(plan.ever, 10),
        "delegated_tasks": round(plan.tasks, 10),
        "gain": round(gain, 10),
        "value": round(plan.value, 10),
    }


def write(path, rows):
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.mkdir()
    curves = ("learning", "constant", "hyperbolic")
    write(
        path / "static.csv",
        [
            static(*r)
            for r in product((0, 1, 4, 8, 16, 32), (1, 10, 40, 100), COSTS, curves, (0, 1))
        ],
    )
    write(
        path / "dynamic.csv",
        [dynamic(*r) for r in product((10, 40, 100), COSTS, curves, (0.9, 0.98, 1))],
    )
