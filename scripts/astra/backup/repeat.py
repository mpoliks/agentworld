"""Fresh replication plus nested exogenous assignment of a board convention."""

import copy
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .analyse import primary
from .run import (
    ARMS,
    CHALLENGER,
    START,
    Archive,
    label,
    mutations,
    play,
    private,
    project,
    run,
    tape,
    update,
)

BOARD = [3, 1, 3, 15, 10]
GRID = [(n, k) for n in (0, 12, 24) for k in (0, 1, 6)]


def sample(s):
    seeds = range(s, s + 64)
    group, raw = run(seeds)
    original = dict(zip(map(label, ARMS), raw, strict=True))
    rs = [np.random.default_rng(i) for i in seeds]
    turns = [np.random.default_rng([i, 1]) for i in seeds]
    intro = np.stack([np.random.default_rng([i, 3]).permutation(24) for i in seeds])
    impose = np.stack([np.random.default_rng([i, 4]).permutation(24) for i in seeds])
    pop = np.tile(START, (64, 24, 1))
    book = Archive(64)
    for g in range(1, 225):
        scene = tape(rs, 6)
        changes = mutations(rs)
        if g > 160 and g % 8 == 1:
            positions = np.stack([r.permutation(24)[:6] for r in turns])
            book.inherit(pop, "archive", g - 1, positions, None)
        score, _ = play(pop, scene, "team")
        book.store(pop, score, "archive", g)
        pop = update(pop, score, changes, "team")
    books = [copy.deepcopy(book) for _ in GRID]
    pops = [pop.copy() for _ in GRID]
    data = np.zeros((len(GRID), 64, 192, 2))
    for g in range(225, 417):
        scene = tape(rs, 6)
        changes = mutations(rs)
        if g % 8 == 1:
            positions = np.stack([r.permutation(24)[:6] for r in turns])
        for j, (n, k) in enumerate(GRID):
            p = pops[j]
            book = books[j]
            fee = book.inherit(p, "archive", g - 1, positions, None)[0]
            if g == 225:
                p[np.arange(64)[:, None], impose[:, :n]] = BOARD
                p[np.arange(64)[:, None], intro[:, :k]] = CHALLENGER
            score, m = project.play(p, scene, "team", need=2)
            data[j, :, g - 225, 0] = m[:, 0] - fee
            data[j, :, g - 225, 1] = private(p).mean(axis=1)
            book.store(p, score, "archive", g)
            pops[j] = update(p, score, changes, "team")
    for j, key in enumerate(("2-up", "2-up-1", "2-up-6")):
        assert np.array_equal(data[j], original[key][:, :, [0, 4]])
    values = primary(original)
    values["prior"] = group.astype(int)
    for n in ("1", "2"):
        values["reload_" + n] = (
            original[n + "-down-reload"][:, :64, 0] - original[n + "-down"][:, :64, 0]
        )[:, 32:].mean(axis=1)
    for j, (n, k) in enumerate(GRID):
        for a, b, phase in [(0, 32, "early"), (128, 192, "late")]:
            v = data[j, :, a:b]
            values[f"{phase}_{n}_{k}_net"] = v[:, :, 0].mean(axis=1)
            values[f"{phase}_{n}_{k}_majority"] = (v[:, :, 1] > 0.5).any(axis=1).astype(int)
            values[f"{phase}_{n}_{k}_share"] = v[:, :, 1].mean(axis=1)
    return values


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        a, b = pool.map(sample, (927100, 927164))
    with Path(sys.argv[1]).open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["seed", *a])
        w.writerows(
            zip(range(927100, 927228), *[np.concatenate([a[k], b[k]]) for k in a], strict=True)
        )
