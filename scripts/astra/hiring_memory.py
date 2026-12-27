"""Calendar memory in scripted Orders. Run one process per output directory."""

import csv
import random
import sys
from collections import Counter
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

from scripts.astra import adaptive_bids as base
from scripts.astra.adaptive_bids import N, game, page, players

START = 1020000
T = 120
RULES = ("all", "last20", "last40", "delete", "helpers_first", "buyer_first", "reset")
CELLS = [
    (h, r, a)
    for h in (10, 25)
    for r in (RULES if h == 10 else RULES[:2])
    for a in ("free", "target")
]


def cutoffs(rule, t):
    """Number of calendar games excluded from each side's memory."""
    if rule in ("last20", "last40"):
        n = max(0, t - 1 - int(rule[4:]))
        return n, n
    if rule == "delete" and t >= 61:
        return 20, 20
    if rule == "reset" and t >= 61:
        return 60, 60
    if rule in ("helpers_first", "buyer_first"):
        first = 40 if t >= 41 else 0
        second = 60 if t >= 61 else 0
        return (first, second) if rule == "buyer_first" else (second, first)
    if rule not in RULES:
        raise ValueError(rule)
    return 0, 0


def dates(i):
    return set(random.Random(f"h6:memory-dates:{i}").sample(range(4, 21), 12))


def play(head, seed, style, prior):
    if game.HEAD != head:
        raise ValueError("wrong overhead")
    wins, bids = (Counter(dict(zip(game.HELPERS, v, strict=True))) for v in prior)
    row = base.season(seed, style, "learn", wins, bids, game.DEAR)
    change = tuple(
        tuple(c[h] - old for h, old in zip(game.HELPERS, v, strict=True))
        for c, v in zip((wins, bids), prior, strict=True)
    )
    return row, change


def path(i, head, rule, arm, simulate):
    order = list(base.STYLES)
    random.Random(f"h6:memory-order:{i}").shuffle(order)
    selected = dates(i)
    records = []
    for t in range(1, T + 1):
        seed = START + i * T + t - 1
        buyer, helpers = cutoffs(rule, t)
        totals, counts = Counter(), Counter()
        for option, coin, _ in records[buyer:]:
            totals[option] += coin
            counts[option] += 1
        forced = arm == "target" and t in selected
        style = "one" if forced else base.strategy(order, totals, counts, seed)
        prior = [[0] * len(game.HELPERS) for _ in range(2)]
        for option, _, change in records[helpers:]:
            if option == style:
                for k, values in enumerate(change):
                    for j, v in enumerate(values):
                        prior[k][j] += v
        row, delta = simulate(head, seed, style, tuple(map(tuple, prior)))
        records.append((style, row["buyer"], delta))
        yield {
            "history": i,
            "head": head,
            "rule": rule,
            "arm": arm,
            "t": t,
            "forced": int(forced),
            "targeted": int(style == "one"),
            "missing": int(any(not counts[s] for s in order)),
            **row,
        }


def history(i, cached=True):
    simulate = lru_cache(maxsize=None)(play) if cached else play
    for head, rule, arm in CELLS:
        with ExitStack() as stack:
            for module in (game, page, players):
                stack.enter_context(patch.object(module, "HEAD", head))
            yield from path(i, head, rule, arm, simulate)


def run(folder):
    folder.mkdir(exist_ok=True)
    for i in range(N):
        dest = folder / f"{i:02}.csv"
        if dest.exists():
            continue
        rows = list(history(i))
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
