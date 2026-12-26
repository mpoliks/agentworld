"""Records carry executable rules. A project's board still resets each time."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from scripts.astra.invention.run import START, mutations, play, tape, update
from scripts.astra.invention.trace import marker

ARMS = (
    "stable",
    "blank",
    "tutor",
    "archive",
    "local",
    "individual",
    "one_down",
    "both_down",
    "board_down",
    "random",
)
FIELDS = (
    "net",
    "gross",
    "productive",
    "excess",
    "work",
    "storage",
    "slots",
    "markers",
    "majority",
    "both_visible",
    "different",
    "conflict",
    "A_recruits",
    "B_recruits",
    "switch",
)
WINDOWS = ((161, 224), (225, 256), (257, 288), (289, 320))


class Archive:
    def __init__(self, n):
        self.rules = np.zeros((n, 8, 2, 5), dtype=int)
        self.scores = np.full((n, 8, 2), -np.inf)
        self.last = np.full(n, -1)
        self.i = np.arange(n)

    def store(self, pop, score, arm, g):
        winners = score.reshape(len(pop), 2, 12).argmax(axis=2) + np.array([0, 12])
        self.rules[:, 1:] = self.rules[:, :-1].copy()
        self.scores[:, 1:] = self.scores[:, :-1].copy()
        self.rules[:, 0] = pop[self.i[:, None], winners]
        self.scores[:, 0] = score[self.i[:, None], winners]
        if 225 <= g <= 256:
            if arm == "one_down":
                self.scores[:, 0, 0] = -np.inf
            if arm == "both_down":
                self.scores[:, 0, :] = -np.inf

    def inherit(self, new, arm, g, positions, random_index):
        n = len(new)
        active = arm not in ("stable", "blank", "tutor")
        valid = np.isfinite(self.scores)
        slots = valid.sum(axis=(1, 2)) if active else np.zeros(n)
        writes = valid[:, 0].sum(axis=1) if active else np.zeros(n)
        accessible = valid.copy()
        if arm == "tutor":
            accessible[:, 1:] = False
        if arm in ("blank", "stable"):
            accessible[:] = False
        if 225 <= g <= 256:
            if arm == "one_down":
                accessible[:, :, 0] = False
            if arm == "both_down":
                accessible[:] = False
        scores = np.where(accessible, self.scores, -np.inf)
        age = scores.argmax(axis=1)
        options = self.rules[self.i[:, None], age, np.arange(2)]
        both = accessible.any(axis=1).all(axis=1)
        different = both & (options[:, 0] != options[:, 1]).any(axis=1)
        conflict = both & (options[:, 0, 1] != options[:, 1, 1])
        a = np.zeros(n, dtype=int)
        b = a.copy()
        switch = a.copy()
        if g % 8 == 0 and arm != "stable":
            best = scores.reshape(n, 16).argmax(axis=1)
            if arm == "random":
                best = random_index
            school = best % 2
            idx = np.broadcast_to(best[:, None], positions.shape)
            if arm == "local":
                s = positions // 12
                idx = 2 * age[self.i[:, None], s] + s
            ok = accessible.reshape(n, 16)[self.i[:, None], idx]
            teachers = self.rules.reshape(n, 16, 5)[self.i[:, None], idx]
            new[self.i[:, None], positions] = np.where(ok[:, :, None], teachers, START)
            a = (ok & (idx % 2 == 0)).sum(axis=1)
            b = (ok & (idx % 2 == 1)).sum(axis=1)
            if arm != "local":
                switch = (a + b > 0) & (self.last >= 0) & (school != self.last)
                self.last = np.where(a + b > 0, school, -1)
        fee = 0.02 * (slots + writes + a + b) / 48
        return fee, slots, both, different, conflict, a, b, switch


def controls(seeds):
    # Separate from project and mutation streams.
    turns = np.stack(
        [
            [r.permutation(24)[:6] for _ in range(20)]
            for r in [np.random.default_rng([s, 1]) for s in seeds]
        ]
    )
    picks = np.stack([np.random.default_rng([s, 2]).integers(16, size=20) for s in seeds])
    return turns, picks


def simulate(seeds):
    n = len(seeds)
    rs = [np.random.default_rng(s) for s in seeds]
    turns, picks = controls(seeds)
    pop = np.tile(START, (n, 24, 1))
    common = Archive(n)
    for g in range(1, 161):
        scene = tape(rs, 6)
        shocks = mutations(rs)
        score, _ = play(pop, scene, "team")
        common.store(pop, score, "archive", g)
        pop = update(pop, score, shocks, "team")
    import copy

    stores = {arm: copy.deepcopy(common) for arm in ARMS}
    pops = {arm: pop.copy() for arm in ARMS}
    result = np.empty((len(ARMS), n, 160, len(FIELDS)))
    for g in range(161, 321):
        scene = tape(rs, 6)
        shocks = mutations(rs)
        k = (g - 161) // 8
        for j, arm in enumerate(ARMS):
            p = pops[arm]
            store = stores[arm]
            fee, slots, *diag = store.inherit(p, arm, g - 1, turns[:, k], picks[:, k])
            mode = "individual" if arm == "individual" else "team"
            cut = "board" if arm == "board_down" and 225 <= g <= 256 else "intact"
            score, m = play(p, scene, mode, cut)
            marks = marker(p).sum(axis=1)
            result[j, :, g - 161] = np.stack(
                [m[:, 0] - fee, *m[:, :4].T, fee, slots, marks / 24, marks > 12, *diag], axis=1
            )
            store.store(p, score, arm, g)
            pops[arm] = update(p, score, shocks, mode)
    assert np.isfinite(result).all()
    assert np.allclose(
        result[:, :, :, 0],
        5 * result[:, :, :, 2] - result[:, :, :, 3] - result[:, :, :, 4] - result[:, :, :, 5],
    )
    for arm in ("one_down", "both_down", "board_down"):
        assert np.array_equal(result[ARMS.index(arm), :, :64], result[3, :, :64])
    return result


def job(args):
    seeds, folder = args
    path = folder / f"{seeds[0]}.npz"
    data = simulate(seeds)
    with path.open("xb") as f:
        np.savez_compressed(f, values=data, seeds=seeds)
    return seeds[0]


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir()
    seeds = {"dev": range(924000, 924002), "held": range(924100, 924228)}[sys.argv[1]]
    size = len(seeds) // 2
    with ProcessPoolExecutor(2) as pool:
        for first in pool.map(job, [(list(seeds[i : i + size]), folder) for i in (0, size)]):
            print(first, flush=True)
