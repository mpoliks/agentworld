"""Vectorized matched settlement controls. All amounts in six-unit lots internally."""

import csv
import sys
from itertools import product
from pathlib import Path

import numpy as np

FAULTS = ("perfect", "borrower", "lender", "independent", "shared", "missing", "false", "both")
RULES = ("solo", "consent", "key", "receipt")
ARMS = list(product((12, 60), FAULTS, RULES))


def settings():
    f = np.array([a[1] for a in ARMS])[:, None, None]
    r = np.array([a[2] for a in ARMS])[:, None, None]
    return (
        np.isin(f, ["missing", "both"]),
        np.isin(f, ["false", "both"]),
        np.isin(f, ["borrower", "independent", "shared", "both"]),
        np.isin(f, ["lender", "independent", "shared", "both"]),
        f == "shared",
        r == "consent",
        r == "key",
        r == "receipt",
    )


FLAGS = settings()


def transact(lender, borrower, u):
    missing, false, stale_b, stale_l, shared, consent, key, receipt = FLAGS
    funded = lender >= 1
    b = funded & ~(missing & (u[0] < 0.1))
    l = funded & ~(false & (u[1] < 0.1))
    paid = np.zeros_like(lender)
    stopped = np.zeros_like(lender)
    ops = np.zeros_like(lender)
    for i in (2, 5, 8):
        request = b & (borrower + funded - paid >= 1) & (u[i] < 0.75)
        done = request & (~consent | l) & (~key | (paid == 0))
        ops += ((consent | key) & request) | (receipt & done)
        stopped += request & ~done
        paid += done
        b &= ~done | (stale_b & ~receipt & (u[i + 1] < 0.2))
        l &= ~done | (stale_l & (np.where(shared, u[i + 1], u[i + 2]) < 0.2))
    diff = paid - funded
    return diff, {
        "unfunded": ~funded,
        "excess": np.maximum(0, diff),
        "unpaid": diff < 0,
        "stopped": stopped,
        "disagree": b != l,
        "operations": ops,
        "errors": 6 * np.abs(diff),
    }


def simulate(seeds):
    # Draw entire schedules before decisions, one independent stream per history.
    pairings = []
    shocks = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        pairings.append([rng.permutation(24) for _ in range(120)])
        shocks.append(rng.random((120, 11, 12)))
    pairs = np.asarray(pairings)
    draws = np.asarray(shocks)
    balances = np.broadcast_to(
        np.array([a[0] // 6 for a in ARMS])[:, None, None], (len(ARMS), len(seeds), 24)
    ).copy()
    initial = balances.copy()
    totals = {}
    h = np.arange(len(seeds))[:, None]
    for t in range(120):
        a, b = pairs[:, t, :12], pairs[:, t, 12:]
        diff, m = transact(balances[:, h, a], balances[:, h, b], draws[:, t].transpose(1, 0, 2))
        balances[:, h, a] += diff
        balances[:, h, b] -= diff
        for k, v in m.items():
            totals[k] = totals.get(k, 0) + v.sum(axis=2)
        assert balances.min() >= 0 and np.array_equal(balances.sum(axis=2), initial.sum(axis=2))
    s = np.sort(balances, axis=2)
    result = {k: v * 100 / 1440 for k, v in totals.items()}
    result.update(
        gini=(s * (2 * np.arange(24) - 23)).sum(axis=2) / (24 * s.sum(axis=2)),
        below=(balances < initial).mean(axis=2),
        minimum=6 * s[:, :, 0],
        maximum=6 * s[:, :, -1],
    )
    return result


def write(path, result):
    with path.open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["initial", "fault", "rule", "metric", "mean", "se", "low", "high"])

        def emit(arm, k, v):
            m = v.mean()
            se = v.std(ddof=1) / np.sqrt(len(v))
            half = 1.964617 * se
            w.writerow([*arm, k, *[round(x, 7) for x in (m, se, m - half, m + half)]])

        for i, arm in enumerate(ARMS):
            start, fault, rule = arm
            for k, values in result.items():
                emit(arm, k, values[i])
                if rule != "solo":
                    j = ARMS.index((start, fault, "solo"))
                    emit((start, fault, rule + "-solo"), k, values[i] - values[j])
                elif fault != "perfect":
                    j = ARMS.index((start, "perfect", "solo"))
                    emit((start, fault, "solo-perfect"), k, values[i] - values[j])


if __name__ == "__main__":
    write(Path(sys.argv[1]), simulate(range(921100, 921612)))
