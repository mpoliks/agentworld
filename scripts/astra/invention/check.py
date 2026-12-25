"""Post-hoc replication, new project draws within the same trained histories."""

import csv
import json
import sys
from pathlib import Path

import numpy as np

from .analyse import estimate
from .run import START, mutations, play, tape, update


def check(folder, out):
    arms = ("individual", "team", "drift")
    streams = [np.random.default_rng(s) for s in range(923100, 923228)]
    pops = {a: np.tile(START, (128, 24, 1)) for a in arms}
    for t in range(160):
        scene = tape(streams, 6)
        changes = mutations(streams)
        for arm, pop in pops.items():
            score, _ = play(pop, scene, arm)
            pops[arm] = update(pop, score, changes, arm)
        if t % 40 == 39:
            scene = tape(streams, 24)
            with np.load(folder / f"{t + 1}.npz") as data:
                for arm, pop in pops.items():
                    for cut, i in (("intact", 0), ("foreign", -1)):
                        assert np.array_equal(play(pop, scene, arm, cut)[1], data[arm][i])
    new = [np.random.default_rng([s, 1]) for s in range(923100, 923228)]
    totals = {a: np.zeros((128, 7)) for a in arms}
    for _ in range(12):
        scene = tape(new, 24)
        for arm, pop in pops.items():
            totals[arm] += (play(pop, scene, arm)[1] - play(pop, scene, arm, "foreign")[1]) / 12
    examples = {}
    with (out / "holdout.csv").open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["history", *arms])
        for i in range(128):
            w.writerow([923100 + i, *[totals[a][i, 0] for a in arms]])
    for arm in arms:
        with np.load(folder / "160.npz") as data:
            original = data[arm][0, :, 0] - data[arm][-1, :, 0]
        i = int(original.argmax())
        d = totals[arm][:, 0]
        examples[arm] = {
            "seed": 923100 + i,
            "original": original[i].item(),
            "new": d[i].item(),
            "rules": pops[arm][i].tolist(),
        }
        print(
            arm,
            estimate(d),
            "relative to drift",
            estimate(d - totals["drift"][:, 0])[:4],
            "excluding largest original",
            np.delete(d, i).mean(),
        )
    with (out / "examples.json").open("x") as f:
        json.dump(examples, f, indent=1)


if __name__ == "__main__":
    check(*map(Path, sys.argv[1:]))
