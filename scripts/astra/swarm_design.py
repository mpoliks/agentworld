"""Reproduce the public-data analysis. No credentials or private inputs."""

import json
from itertools import product
from pathlib import Path
from statistics import NormalDist

import numpy as np


def estimate(diff, n, delta, seed=8055522216):
    # Draw independently from symmetrized, centered map residuals with df correction.
    rng = np.random.default_rng(seed + n)
    residual = (diff - diff.mean()) * np.sqrt(8 / 7)
    samples = rng.choice(residual, (4000, n)) * rng.choice([-1, 1], (4000, n)) + delta
    if n == 8:
        signs = np.array(list(product((-1, 1), repeat=n)), dtype=float)
        p = (np.abs(samples @ signs.T) >= np.abs(samples.sum(1))[:, None] - 1e-8).mean(1)
    else:
        # Independent batches, with 1,999 randomly sampled flips shared per 100 trials
        p = []
        for block in np.split(samples, 40):
            signs = rng.choice([-1.0, 1.0], (n, 1999))
            tail = np.abs(block @ signs) >= np.abs(block.sum(1))[:, None] - 1e-8
            p.extend((1 + tail.sum(1)) / 2000)
        p = np.array(p)
    return round(float(np.mean((p < 0.05) & (samples.sum(1) > 0))), 4)


def main():
    data = json.loads(Path("docs/research/swarm_maps.json").read_text())
    suite = json.loads(Path("outputs/native/suite.json").read_text())

    def vec(a, k):
        return np.array([data[f"hive-{a}-s{i}"].get(k, 0) for i in range(2, 10)])

    for a in ("one", "looks", "squads", "silent"):
        x = vec("many", "awake") - vec(a, "awake")
        s = suite["repeat" if a == "one" else a]
        flips = np.array(list(product((-1, 1), repeat=8))) @ x
        assert np.mean(abs(flips) >= abs(x.sum())) == s["p"] and x.mean() == s["mean"]
        z = NormalDist().inv_cdf(0.975) + NormalDist().inv_cdf(0.80)
        print(
            a,
            x.tolist(),
            "SD",
            round(x.std(ddof=1), 1),
            "normal approximation for 90,135,180",
            np.ceil((z * x.std(ddof=1) / np.array([90, 135, 180])) ** 2),
        )
        if a == "looks":
            for n in (8, 32, 48, 64, 80, 96, 144):
                print(n, [estimate(-x, n, d) for d in (0, 90, 135, 180)])
    for a in ("many", "looks", "one", "squads", "silent"):
        print(
            a,
            {
                k: round(sum(vec(a, k)).item(), 4)
                for k in (
                    "awake",
                    "early",
                    "work_requests",
                    "queued",
                    "shift",
                    "early_requests",
                    "early_queued",
                    "early_shift",
                    "early_crowded",
                    "early_excluded",
                    "crowded",
                    "excluded",
                    "extra_shifts",
                    "extra_awake",
                    "above90",
                    "cost",
                    "calls",
                    "flat_delta",
                )
            },
        )
    for k in ("early_shift", "early_queued", "early_requests", "shift", "awake", "cost"):
        print("looks - many", k, (vec("looks", k) - vec("many", k)).round(3))
    price = vec("one", "prompt_tokens") * 0.26e-6 + vec("one", "tokens") * 0.38e-6
    print(
        "DeepSeek proxy USD per map",
        price.round(3),
        price.mean(),
        "paired with many",
        (price + vec("many", "cost")).mean(),
    )
    print(
        "Exchange totals",
        {
            k: sum(v.get(k, 0) for v in data.values())
            for k in sorted(set().union(*data.values()))
            if k.startswith(
                ("free_", "paid", "small", "proposed", "crossed", "eligible", "morning")
            )
        },
    )


if __name__ == "__main__":
    main()
