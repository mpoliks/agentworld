"""Exploratory post-hoc diagnostics, same histories. No additional independent samples."""

import csv
import sys
from pathlib import Path

import numpy as np

from .run import offer, ranks, schedules, simulate


def diagnostic(path):
    seeds = range(922100, 922612)
    pairs, draws = schedules(seeds)

    def outcomes(arm):
        return simulate(arm, pairs, draws)

    # From a common local history, turn on full access just before round 81.
    full, local, stay = outcomes("full"), outcomes("local"), outcomes("no_outage")
    switch = outcomes("full")
    stats = []

    def record(label, d):
        m = d.mean()
        half = 1.964617 * d.std(ddof=1) / np.sqrt(len(d))
        stats.append([label, m, m - half, m + half])

    for a, b, c, e in zip(full, local, stay, switch, strict=True):
        t = a[0]
        if t == 79:
            e[2][:] = b[2]
        if t == 119:
            record("common_local_start_81_120", (e[3]["unfunded"] - b[3]["unfunded"]) / 4.8)
        if t == 239:
            balances = np.stack((a[2], c[2]))
    # At 1% risk, every cash tier chooses free memory. Use the same rule for another 960 rounds.
    assert not ranks(*offer("full", 5)).any()
    ix = np.arange(len(seeds))[:, None]
    rng = np.random.default_rng(922900)
    for block in range(24):
        missing = np.zeros((2, len(seeds)))
        for _ in range(40):
            order = rng.permuted(np.broadcast_to(np.arange(24), (len(seeds), 24)), axis=1)
            lender, borrower = order[:, :12], order[:, 12:]
            funded = balances[:, ix, lender] > 0
            missing += (~funded).sum(axis=2)
            cash = balances[:, ix, borrower]
            owed = funded.copy()
            paid = np.zeros_like(cash)
            for _ in range(3):
                go, fail = rng.random((2, len(seeds), 12))
                done = owed & (go < 0.75) & (paid < cash + 1)
                paid += done
                owed &= ~done | (fail < 0.01)
            balances[:, ix, lender] += paid - funded
            balances[:, ix, borrower] -= paid - funded
            assert np.all(balances.sum(axis=2) == 48) and balances.min() >= 0
        record(
            f"outage_minus_continuous_{241 + 40 * block}_{280 + 40 * block}",
            (missing[0] - missing[1]) / 4.8,
        )
    with path.open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["comparison", "unfunded_pp", "low", "high"])
        w.writerows(stats)


if __name__ == "__main__":
    diagnostic(Path(sys.argv[1]))
