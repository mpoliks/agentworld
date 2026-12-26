"""Exploratory follow-up. Reload the generation-224 rulebook at the first new cohort."""

import copy
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .analyse import estimate
from .run import ARMS, START, Archive, mutations, play, tape, update

NAMES = ("archive", "both_down", "board_down", "restore")


def extend(job):
    first, folder = job
    seeds = range(first, first + 64)
    rs = [np.random.default_rng(s) for s in seeds]
    turns = [np.random.default_rng([s, 1]) for s in seeds]
    start = np.tile(START, (64, 24, 1))
    book = Archive(64)
    for g in range(1, 161):
        scene = tape(rs, 6)
        score, _ = play(start, scene, "team")
        book.store(start, score, "archive", g)
        start = update(start, score, mutations(rs), "team")
    books = [copy.deepcopy(book) for _ in NAMES]
    pops = [start.copy() for _ in NAMES]
    values = np.zeros((4, 64, 480))
    for g in range(161, 641):
        scene = tape(rs, 6)
        shock = mutations(rs)
        if g % 8 == 1:
            positions = np.stack([r.permutation(24)[:6] for r in turns])
        if g == 225:
            backup = copy.deepcopy(books[2])
        if g == 257:
            books[3] = backup
        for i, name in enumerate(NAMES):
            book = books[i]
            p = pops[i]
            fee = book.inherit(p, name, g - 1, positions, None)[0]
            cut = "board" if i >= 2 and 225 <= g <= 256 else "intact"
            score, m = play(p, scene, "team", cut)
            values[i, :, g - 161] = m[:, 0] - fee
            book.store(p, score, name, g)
            pops[i] = update(p, score, shock, "team")
    with np.load(folder / f"{first}.npz") as f:
        for i, name in enumerate(NAMES[:3]):
            assert np.array_equal(values[i, :, :160], f["values"][ARMS.index(name), :, :, 0])
    assert np.array_equal(values[2, :, :96], values[3, :, :96])
    return values


if __name__ == "__main__":
    with ProcessPoolExecutor(2) as pool:
        data = np.concatenate(
            list(pool.map(extend, [(s, Path(sys.argv[1])) for s in (924100, 924164)])), axis=1
        )
    with Path(sys.argv[2]).open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "start",
                "end",
                "contrast",
                "mean",
                "se",
                "low",
                "high",
                "median",
                "minimum",
                "maximum",
                "positive",
                "ties",
                "negative",
            ]
        )
        for start, end in [
            (257, 264),
            (257, 288),
            (289, 320),
            (321, 400),
            (401, 480),
            (481, 560),
            (561, 640),
            (257, 640),
        ]:
            v = data[:, :, start - 161 : end - 160].mean(axis=2)
            for i, j in [(1, 0), (2, 0), (3, 2), (3, 0)]:
                w.writerow([start, end, NAMES[i] + "-" + NAMES[j], *estimate(v[i] - v[j])])
