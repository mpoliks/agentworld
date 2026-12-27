"""Single-process, CPU-only invitation memory controls."""

import csv
import random
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from scripts.astra import adaptive_bids as base
from scripts.astra.adaptive_bids import N, T, game, page, players

CELLS = [
    (a, m)
    for a in ("fixed", "main", "registered", "cheap")
    for m in ("pooled", "separate", "random")
    if m != "random" or a in ("fixed", "main")
]


def bucket(mode, style, seed):
    if mode == "pooled":
        return 0
    if mode == "separate":
        return int(style == "one")
    if mode == "random":
        return random.Random(f"h6:split:{seed}").randrange(2)
    raise ValueError(mode)


def path(i, arm, mode):
    head, price, fixed = base.ARMS[arm]
    order = list(base.STYLES)
    random.Random(f"h6:initial:{i}").shuffle(order)
    totals, counts = Counter(), Counter()
    memories = defaultdict(lambda: (Counter(), Counter()))
    original = game.Game.offer

    def checked(g, by, to, first, last, job, *args, **kwargs):
        if by == game.BUYER and job:
            expected = {"one": 1, "jobs": len(game.HELPERS)}[style]
            if len(set(to)) != expected:
                raise ValueError("unexpected invitation audience")
        return original(g, by, to, first, last, job, *args, **kwargs)

    with ExitStack() as stack:
        for module in (game, page, players):
            stack.enter_context(patch.object(module, "HEAD", head))
        stack.enter_context(patch.object(game.Game, "offer", checked))
        for t in range(T):
            seed = 992000 + i * T + t
            style = (
                ("one", "jobs")[(i + t) % 2]
                if fixed
                else base.strategy(order, totals, counts, seed)
            )
            wins, bids = memories[bucket(mode, style, seed)]
            row = base.season(seed, style, "learn", wins, bids, price)
            if style == "orders" and row["eligible"]:
                raise ValueError("counteroffer on standing agreement")
            totals[style] += row["buyer"]
            counts[style] += 1
            yield {
                "history": i,
                "arm": arm,
                "mode": mode,
                "t": t + 1,
                "targeted": int(style == "one"),
                **row,
            }


def run(folder):
    folder.mkdir(exist_ok=True)
    for i in range(N):
        dest = folder / f"{i:02}.csv"
        if dest.exists():
            continue
        rows = [r for a, m in CELLS for r in path(i, a, m)]
        tmp = dest.with_suffix(".tmp")
        with tmp.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        tmp.rename(dest)
        if i % 16 == 15:
            print(i + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
