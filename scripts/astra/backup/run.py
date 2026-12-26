"""Branch the same history at generation 225. One worker per seed block."""

import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from scripts.astra.history.run import Archive
from scripts.astra.invention.run import START, mutations, play, tape, update
from scripts.astra.invention.trace import marker

from . import project

CHALLENGER = np.array([1, 1, 1, 15, 10])
ARMS = [
    (need, outage, reload, 0)
    for need in [1, 2]
    for outage in [False, True]
    for reload in [False, True]
] + [(need, False, False, k) for need in [1, 2] for k in (1, 6, 24)]
FIELDS = ("net", "productive", "excess", "work", "private", "board")


def private(pop):
    tmp = pop.copy()
    for i in [0, 2]:
        tmp[:, :, i] = np.where(pop[:, :, i] == 1, 3, 0)
    return marker(tmp)


def label(arm):
    n, o, r, k = arm
    return f"{n}-" + ("down" if o else "up") + ("-reload" if r else "") + (f"-{k}" if k else "")


def run(seeds):
    n = len(seeds)
    rs = [np.random.default_rng(s) for s in seeds]
    turns = [np.random.default_rng([s, 1]) for s in seeds]
    intro = np.stack([np.random.default_rng([s, 3]).permutation(24) for s in seeds])
    p = np.tile(START, (n, 24, 1))
    book = Archive(n)
    for g in range(1, 225):
        scene = tape(rs, 6)
        changes = mutations(rs)
        if g > 160:
            if g % 8 == 1:
                positions = np.stack([r.permutation(24)[:6] for r in turns])
            book.inherit(p, "archive", g - 1, positions, None)
        score, _ = play(p, scene, "team")
        if g == 224:
            prior = marker(p).sum(axis=1) > 12
        book.store(p, score, "archive", g)
        p = update(p, score, changes, "team")
    books = [copy.deepcopy(book) for _ in ARMS]
    pops = [p.copy() for _ in ARMS]
    result = np.empty((len(ARMS), n, 192, len(FIELDS)))
    for g in range(225, 417):
        scene = tape(rs, 6)
        changes = mutations(rs)
        if g % 8 == 1:
            positions = np.stack([r.permutation(24)[:6] for r in turns])
        for i, (need, outage, reload, k) in enumerate(ARMS):
            if g == 257 and reload:
                books[i] = copy.deepcopy(book)
            b = books[i]
            current = pops[i]
            fee = b.inherit(current, "archive", g - 1, positions, None)[0]
            if g == 225 and k:
                current[np.arange(n)[:, None], intro[:, :k]] = CHALLENGER
            cut = "board" if outage and g <= 256 else "intact"
            score, m = project.play(current, scene, "team", cut, need)
            result[i, :, g - 225] = np.stack(
                [
                    m[:, 0] - fee,
                    *m[:, 1:4].T,
                    private(current).mean(axis=1),
                    marker(current).mean(axis=1),
                ],
                axis=1,
            )
            b.store(current, score, "archive", g)
            pops[i] = update(current, score, changes, "team")
    for j in (0, 2, 4, 6):
        assert np.array_equal(result[j, :, :32], result[j + 1, :, :32])
    assert np.isfinite(result).all()
    return prior, result


def job(args):
    seeds, folder = args
    prior, result = run(seeds)
    with (folder / f"{seeds[0]}.npz").open("xb") as f:
        np.savez_compressed(f, prior=prior, result=result, seeds=seeds)
    return seeds[0]


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir()
    seeds = {"dev": range(926000, 926002), "held": range(926100, 926228)}[sys.argv[1]]
    half = len(seeds) // 2
    with ProcessPoolExecutor(2) as pool:
        for first in pool.map(job, [(list(seeds[i : i + half]), folder) for i in [0, half]]):
            print(first, flush=True)
