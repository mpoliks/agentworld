"""Matched mandatory and voluntary rediscovery of expired options."""

import csv
import random
import sys
from collections import Counter
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch

from scripts.astra.hiring_memory import N, base, game, page, play, players

T = 120
START = 1040000
RULES = ("retry20", "retry40", "voluntary20", "voluntary40")


def choose(order, totals, counts, seed, mandatory):
    if mandatory or all(counts[s] for s in order):
        return base.strategy(order, totals, counts, seed)
    rng = random.Random(f"h6:buyer:{seed}")
    if rng.random() < 0.15:
        return rng.choice(base.STYLES)
    return max((s for s in order if counts[s]), key=lambda s: totals[s] / counts[s])


def schedule(i, study):
    return set(random.Random(f"h6:{study}:dates:{i}").sample(range(4, 21), 12))


def order_for(i, study, generation=0):
    order = list(base.STYLES)
    random.Random(f"h6:{study}:order:{i}:{generation}").shuffle(order)
    return order


def path(i, head, rule, arm, simulate):
    selected = schedule(i, "retry")
    order = order_for(i, "retry")
    memory = int(rule[-2:])
    records = []
    for t in range(1, T + 1):
        seed = START + i * T + t - 1
        totals, counts = Counter(), Counter()
        for option, coin, _ in records:
            totals[option] += coin
            counts[option] += 1
        forced = arm == "target" and t in selected
        style = (
            "one"
            if forced
            else choose(order, totals, counts, seed, t <= 3 or rule.startswith("retry"))
        )
        prior = [[0] * len(game.HELPERS) for _ in range(2)]
        for option, _, change in records:
            if option == style:
                for k, values in enumerate(change):
                    for j, v in enumerate(values):
                        prior[k][j] += v
        row, delta = simulate(head, seed, style, tuple(map(tuple, prior)))
        records.append((style, row["buyer"], delta))
        records = records[-memory:]
        yield {
            "history": i,
            "head": head,
            "rule": rule,
            "arm": arm,
            "t": t,
            "forced": int(forced),
            "targeted": int(style == "one"),
            "missing": int(len(counts) < 3),
            **row,
        }


def pair(i, head, rule, simulate):
    for arm in ("free", "target"):
        yield from path(i, head, rule, arm, simulate)


def history(i, rules=RULES, generate=pair, cached=True):
    simulate = lru_cache(maxsize=None)(play) if cached else play
    for head in (10, 25):
        with ExitStack() as stack:
            for module in (game, page, players):
                stack.enter_context(patch.object(module, "HEAD", head))
            for rule in rules:
                yield from generate(i, head, rule, simulate)


def run(folder, rules=RULES, generate=pair):
    folder.mkdir(exist_ok=True)
    for i in range(N):
        dest = folder / f"{i:02}.csv"
        if dest.exists():
            continue
        rows = list(history(i, rules, generate))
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
