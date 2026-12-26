"""Exploratory duration learning. Backward choice, forward mass accounting."""

import json
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

from scripts.astra.delegation import COSTS, EPS, error, write


def evaluate(a, b, c, curve, mode, h=100):
    hazard = [(a + t) / (a + b + t) for t in range(h)]
    fixed = [a / (a + b)] * h
    beliefs = hazard if mode == "learn" else fixed
    actual = fixed if mode == "constant" else hazard

    def products(p, t):
        vals = [1.0]
        for s in p[t : t + 10]:
            vals.append(vals[-1] * s)
        return vals

    values, actions = defaultdict(float), {}
    for t in reversed(range(h)):
        ps = products(beliefs, t)
        for n in range(t + 1):
            fail = error(n, curve)
            win = 1 + ps[1] * values[t + 1, n + 1]
            v = (1 - fail) * win + fail * ps[1] * values[t + 1, n]
            choice = "self"
            if win - c > v + EPS:
                v, choice = win - c, "bargain"
            if t + 10 <= h:
                alt = 0.98 * sum(ps[:-1]) - 1 + ps[-1] * values[t + 10, n + 10]
                if alt > v + EPS:
                    v, choice = alt, "delegate"
            values[t, n] = v
            actions[t, n] = choice

    # Follow the optimal policy for each belief under the evaluation world's actual survival.
    mass = [defaultdict(float) for _ in range(h + 1)]
    mass[0][0, False, False] = 1
    first = defaultdict(float)
    release = defaultdict(float)
    tasks = value = 0.0
    for t in range(h):
        ps = products(actual, t)
        for (n, used, left), prob in mass[t].items():
            if not prob:
                continue
            move = actions[t, n]
            if move == "delegate":
                if not used:
                    first[t + 1] += prob
                tasks += prob * sum(ps[:-1])
                value += prob * (0.98 * sum(ps[:-1]) - 1)
                mass[t + 10][n + 10, True, left] += prob * ps[-1]
            else:
                if used and not left:
                    release[t + 1] += prob
                fail = error(n, curve) if move == "self" else 0
                value += prob * (1 - fail - (c if move == "bargain" else 0))
                for success, p in [(0, fail), (1, 1 - fail)]:
                    mass[t + 1][n + success, used, used or left] += prob * ps[1] * p
    if mode != "frozen":
        assert abs(values[0, 0] - value) < 1e-8
    assert sum(release.values()) <= sum(first.values()) + EPS <= 1 + 2 * EPS
    return {
        "a": a,
        "b": b,
        "cost": c,
        "curve": curve,
        "mode": mode,
        "initial": actions[0, 0],
        "ever": round(sum(first.values()), 10),
        "delegated_tasks": round(tasks, 10),
        "exit": round(sum(release.values()), 10),
        "value": round(value, 10),
        "first_by_task": json.dumps({k: round(v, 12) for k, v in first.items()}),
        "exit_by_task": json.dumps({k: round(v, 12) for k, v in release.items()}),
    }


if __name__ == "__main__":
    write(
        Path(sys.argv[1]),
        [
            evaluate(a, b, c, s, m)
            for (a, b), c, s, m in product(
                [(1, 1), (2, 2), (1, 3)],
                COSTS,
                ("constant", "learning", "hyperbolic"),
                ("learn", "constant", "frozen"),
            )
        ],
    )
