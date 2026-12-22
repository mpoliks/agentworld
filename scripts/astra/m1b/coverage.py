"""Check the interval rule before the freeze: how often does it support a claim that is false?

Each scenario sets the true value exactly at its target, so any "supported" reading is an
error. The nominal rate is 0.5% per endpoint. SIMULATION ONLY, no model calls.
"""

from math import log, sqrt

import numpy as np
from scipy.stats import t

from scripts.astra.m1b.study import GAIN, PATTERN, interval

SIMS = 20000
SIZES = (96, 128, 192)


def centred(rng, n, middle, outer):
    j = (rng.random((SIMS, n, 3)) < (outer, middle, outer)).astype(float)
    return j[..., 1] - (j[..., 0] + j[..., 2]) / 2


def difference(rng, n, high, low):
    return (rng.random((SIMS, n)) < high) * 1.0 - (rng.random((SIMS, n)) < low)


def bounds(x, width):
    """Vector form of study.interval for complete data."""
    n = x.shape[1]
    m = x.mean(axis=1)
    half = t.ppf(0.995, n - 1) * x.std(axis=1, ddof=1) / sqrt(n)
    counts = np.stack([(x == v).sum(axis=1) for v in np.arange(-2, 2.5, 0.5)])
    wide = np.where(n - counts.max(axis=0) < 10, width * sqrt(log(200) / (2 * n)), 0)
    half = np.maximum(half, wide)
    return np.maximum(m - half, -width / 2), np.minimum(m + half, width / 2)


def scenarios(rng, n):
    for p in (0.0, 0.1, 0.4, 0.8):
        yield f"joint .20, outer rate {p}", centred(rng, n, p + PATTERN, p), 2, PATTERN
        yield f"one side .20, base rate {p}", difference(rng, n, p + PATTERN, p), 2, PATTERN
    for p in (0.0, 0.3, 0.6):
        route = centred(rng, n, p + GAIN, p / 2)
        base = centred(rng, n, p, p / 2)
        yield f"gain .10, middle rate {p}", route - base, 4, GAIN
        shared = rng.random((SIMS, n)) < 1 - GAIN
        yield f"gain .10, paired, rate {p}", np.where(shared, 0.0, 1.0), 4, GAIN


def main():
    rng = np.random.default_rng(20261222)
    worst = 0
    for n in SIZES:
        for label, x, width, target in scenarios(rng, n):
            assert abs(x.mean() - target) < 0.005, label
            lower, upper = bounds(x, width)
            for i in range(3):
                assert np.allclose(
                    interval(np.stack([x[i], x[i]], 1), width)[:2], (lower[i], upper[i])
                )
            false = float((lower > target).mean())
            covered = float(((lower <= target) & (upper >= target)).mean())
            worst = max(worst, false)
            print(f"N={n:3d}  {label:30s} false support {false:.4f}  coverage {covered:.4f}")
    print(f"worst false-support rate {worst:.4f} (nominal 0.0050)")


if __name__ == "__main__":
    main()
