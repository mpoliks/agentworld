"""Additional attribution controls, separately checkpointed from primary study."""

import csv
import sys
from pathlib import Path
from unittest.mock import patch

from scripts.astra import adaptive_bids as study


def path(i, arm, mode):
    decision = study.willing

    def variant(wins, n, net, cost, draw):
        if mode == "frozen":
            return decision(0, 0, net, cost, draw)
        if mode == "optimistic":
            return decision(wins + 2, n + 2, net, cost, draw)
        raise ValueError(mode)

    with patch.object(study, "willing", variant):
        for row in study.path(i, arm, "learn"):
            yield row | {"mode": mode}


def run(folder):
    folder.mkdir(exist_ok=True)
    for i in range(study.N):
        dest = folder / f"{i:02}.csv"
        if dest.exists():
            continue
        rows = [
            row
            for arm in ("main", "fixed")
            for mode in ("frozen", "optimistic")
            for row in path(i, arm, mode)
        ]
        with dest.with_suffix(".tmp").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        dest.with_suffix(".tmp").rename(dest)
        if i % 16 == 15:
            print(i + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
