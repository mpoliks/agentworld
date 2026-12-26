"""Fresh replication. Keep the 925 series separate from discovery."""

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .extend import extend
from .run import ARMS, FIELDS, job


def run(folder, out):
    folder.mkdir()
    with ProcessPoolExecutor(2) as pool:
        chunks = list(pool.map(job, [(list(range(s, s + 64)), folder) for s in (925100, 925164)]))
        values = np.concatenate(list(pool.map(extend, [(s, folder) for s in chunks])), axis=1)
    groups = []
    for first in chunks:
        with np.load(folder / f"{first}.npz") as f:
            groups.extend(
                f["values"][ARMS.index("archive"), :, 224 - 161, FIELDS.index("majority")].astype(
                    int
                )
            )

    def diff(a, b, start, end):
        return (values[a] - values[b])[:, start - 161 : end - 160].mean(axis=1)

    with out.open("x", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "seed",
                "marker_majority_224",
                "board_late",
                "archives_late",
                "reload_early",
                "board_during",
                "board_early",
            ]
        )
        w.writerows(
            zip(
                range(925100, 925228),
                groups,
                diff(2, 0, 561, 640),
                diff(1, 0, 561, 640),
                diff(3, 2, 257, 288),
                diff(2, 0, 225, 256),
                diff(2, 0, 257, 288),
                strict=True,
            )
        )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
