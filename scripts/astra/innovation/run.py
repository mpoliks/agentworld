"""Finite rule search, no externally proposed alternatives."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from scripts.astra.backup.run import private, project
from scripts.astra.invention.run import LIMITS, START, tape
from scripts.astra.invention.trace import marker

ARMS = (
    "uniform",
    "diverse",
    "central",
    "central_diverse",
    "free",
    "fee",
    "risk",
    "prize",
    "fixed_risk",
    "drift",
    "individual",
    "frozen",
    "unchanged",
    "always",
)
RATES = np.array([0, 0.05, 0.15, 0.30, 0.60])
VALUES = np.array([i for i in range(16) if i & 2])
FIELDS = (
    "net",
    "productive",
    "excess",
    "work",
    "private",
    "board",
    "trial",
    "cost",
    "prize",
    "propensity",
)
ADAPT = ("free", "fee", "risk", "prize")


def initial(seeds):
    base = np.tile([3, 1, 3, 2, 10], (len(seeds), 24, 1))
    alt = base.copy()
    for i, seed in enumerate(seeds):
        r = np.random.default_rng([seed, 1])
        base[i, :, 3] = r.choice(VALUES)
        alt[i, :, 3] = r.permutation(np.repeat(VALUES, 3))
    return base, alt


def advance(pop, level, score, shocks, arm):
    peer, coin, change, field, value, step, up, _ = shocks
    peer = (peer * 24).astype(int)
    if arm.startswith("central"):
        peer = np.broadcast_to(peer[:, :1], peer.shape)
    i = np.arange(len(pop))[:, None]
    copy = coin < 0.5 if arm == "drift" else score[i, peer] > score
    new = np.where(copy[:, :, None], pop[i, peer], pop)
    if arm in ADAPT:
        level = np.where(copy, level[i, peer], level)
        level = np.clip(level + (step < 0.1) * np.where(up < 0.5, -1, 1), 0, 4)
    trying = change < RATES[level]
    f = (field * 5).astype(int)
    old = new[i, np.arange(24), f]
    new[i, np.arange(24), f] = np.where(trying, (value * LIMITS[f]).astype(int), old)
    return new, level, trying


def evaluate(pop, arm, scene, trying, hazard):
    mode = "individual" if arm == "individual" else "team"
    points, m = project.play(pop, scene, mode, need=1 if arm == "unchanged" else 2)
    # Exact integer scores in units of 1/150. Team score is 3x an equal share in fiftieths.
    gross = points * (3 if mode == "individual" else 1)
    cost = np.zeros_like(points)
    reward = np.zeros_like(points)
    if arm in ("fee", "risk", "fixed_risk", "prize"):
        cost = trying * (0.5 + 3 * ((hazard < 0.1) & (arm != "fee")))
    if arm == "prize":
        reward = 2 * (trying & (gross > np.median(gross, axis=1, keepdims=True)))
    score = gross + 150 * (reward - cost)
    score -= 150 * reward.mean(axis=1, keepdims=True)
    projects = scene[0].shape[1]
    net = m[:, 0] - cost.sum(axis=1) / projects
    assert np.allclose(score.sum(axis=1) / (150 * projects), net)
    return score, np.stack(
        [
            net,
            *m[:, 1:4].T,
            private(pop).mean(axis=1),
            marker(pop).mean(axis=1),
            trying.mean(axis=1),
            cost.sum(axis=1) / projects,
            reward.sum(axis=1) / projects,
        ],
        axis=1,
    )


def run(seeds):
    streams = [np.random.default_rng(s) for s in seeds]
    base, alt = initial(seeds)
    n = len(seeds)
    data = np.zeros((len(ARMS), n, 193, len(FIELDS)))
    states = {}
    hazard = np.ones((n, 24))
    for arm in ARMS:
        p = alt if "diverse" in arm else base
        if arm == "always":
            p = np.tile(START, (n, 24, 1))
        states[arm] = (
            p,
            np.full((n, 24), 0 if arm in ("always", "frozen") else 2),
            np.zeros((n, 24), bool),
        )
    for g in range(193):
        scene = tape(streams, 24 if g == 192 else 6)
        shocks = np.stack([r.random((8, 24)) for r in streams], axis=1)
        for j, arm in enumerate(ARMS):
            p, level, trying = states[arm]
            if g == 192:
                trying = np.zeros_like(trying)
            score, m = evaluate(p, arm, scene, trying, hazard)
            data[j, :, g, :-1] = m
            data[j, :, g, -1] = RATES[level].mean(axis=1)
            if g < 191:
                states[arm] = advance(p, level, score, shocks, arm)
        if g == 0:
            assert np.array_equal(data[0, :, 0], data[1, :, 0])
            assert not data[0, :, 0, 1].any()
        hazard = shocks[7]
    assert not data[ARMS.index("frozen"), :, :, 1].any()
    assert np.array_equal(data[:, :, 191, 4:6], data[:, :, 192, 4:6])
    return data


def job(args):
    seeds, folder = args
    data = run(seeds)
    with (folder / f"{seeds[0]}.npz").open("xb") as f:
        np.savez_compressed(f, data=data, seeds=seeds)
    return seeds[0]


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir()
    seeds = {"dev": range(928000, 928002), "held": range(928100, 928228)}[sys.argv[1]]
    size = len(seeds) // 2
    with ProcessPoolExecutor(2) as pool:
        for first in pool.map(job, [(list(seeds[i : i + size]), folder) for i in (0, size)]):
            print(first, flush=True)
