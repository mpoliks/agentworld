"""Post-hoc count of rules implementing a durable one-bit completion mark."""

import csv
import sys
from pathlib import Path

import numpy as np

from .run import START, mutations, play, tape, update


def marker(pop):
    src, act, dst, out, enable = np.moveaxis(pop, -1, 0)
    return (
        (src == 3)
        & (act == 1)
        & (dst == 3)
        & ((enable & out & 2) != 0)
        & ((enable & out & 1) == 0)
        & ((enable & ~out & 4) == 0)
    )


def trace(path):
    arms = ("individual", "team", "drift")
    streams = [np.random.default_rng(s) for s in range(923100, 923228)]
    pops = {a: np.tile(START, (128, 24, 1)) for a in arms}
    seen = {a: np.zeros(128, dtype=bool) for a in arms}
    with path.open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "generation",
                "arm",
                "ever",
                "present",
                "majority",
                "example923186",
                "example_exact",
                "origin",
            ]
        )
        for t in range(160):
            scene = tape(streams, 6)
            changes = mutations(streams)
            for arm, pop in pops.items():
                score, _ = play(pop, scene, arm)
                new = update(pop, score, changes, arm)
                count = marker(new).sum(axis=1)
                exact = (new[86] == [3, 1, 3, 15, 10]).all(axis=1)
                previous = (pop[86] == [3, 1, 3, 15, 10]).all(axis=1)
                origin = ""
                if not previous.any() and exact.any():
                    target = np.flatnonzero(exact)[0]
                    peer = int(changes[0, 86, target] * 24)
                    parent = (
                        peer
                        if (
                            changes[1, 86, target] < 0.5
                            if arm == "drift"
                            else score[86, peer] > score[86, target]
                        )
                        else target
                    )
                    origin = " ".join(map(str, pop[86, parent]))
                seen[arm] |= count > 0
                w.writerow(
                    [
                        t + 1,
                        arm,
                        seen[arm].sum(),
                        (count > 0).sum(),
                        (count > 12).sum(),
                        count[86],
                        exact.sum(),
                        origin,
                    ]
                )
                pops[arm] = new
            if t % 40 == 39:
                tape(streams, 24)


if __name__ == "__main__":
    trace(Path(sys.argv[1]))
