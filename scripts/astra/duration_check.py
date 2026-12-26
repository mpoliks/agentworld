"""Independent exact interval scheduling when skill is constant and c=.20."""

import json
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

from scripts.astra.delegation import write
from scripts.astra.duration import evaluate


def schedule(a, b, h):
    # With no skill gain every direct task uses fresh bargaining (0.8 > 0.6).
    survival = [Fraction(1)]
    for j in range(h):
        survival.append(survival[-1] * Fraction(a + j, a + b + j))
    base = sum(survival[:h]) * Fraction(4, 5)
    gain = [Fraction(0)] * (h + 1)
    first = [None] * (h + 1)
    for t in reversed(range(h)):
        gain[t], first[t] = gain[t + 1], first[t + 1]
        if t + 10 <= h:
            benefit = sum(survival[t : t + 10]) * Fraction(9, 50) - survival[t] + gain[t + 10]
            if benefit > gain[t]:
                gain[t], first[t] = benefit, t + 1
    return first[0], float(base + gain[0]), float(survival[first[0] - 1]) if first[0] else 0.0


def compare(a, b, h):
    first, value, prob = schedule(a, b, h)
    r = evaluate(a, b, 0.2, "constant", "learn", h)
    assert abs(r["value"] - value) < 1e-8 and abs(prob - r["ever"]) < 1e-8
    assert list(json.loads(r["first_by_task"])) == ([str(first)] if first else [])
    return {"a": a, "b": b, "horizon": h, "first_task": first, "probability": prob, "value": value}


if __name__ == "__main__":
    write(
        Path(sys.argv[1]),
        [
            compare(a, b, h)
            for (a, b), h in product([(1, 1), (2, 2), (1, 3)], (40, 80, 90, 100, 110, 120, 160))
        ],
    )
