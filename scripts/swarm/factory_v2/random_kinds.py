"""How much do the Factory baselines depend on what "random" means?

Protocol: docs/plans/factory_v2_random.md. CPU only. No server, no downloads.

    .venv/bin/python -m scripts.swarm.factory_v2.random_kinds --games 200 --workers 6 --out outputs/factory/random-kinds
"""

import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

from scripts.swarm.factory import AGENTS, GOODS
from scripts.swarm.factory_v2.baselines import (
    BUYERS,
    FIRST,
    KEEP,
    Baseline,
    ceiling,
    fill,
    options,
    table,
)
from scripts.swarm.factory_v2.metrics2 import summary
from scripts.swarm.factory_v2.stage2 import END2
from scripts.swarm.factory_v2.study import rows_from

KINDS = ("even", "moves", "cheap", "dear", "slips", "restful", "quiet", "solo", "no-tools", "gemma-mix")
PRICES = {"cheap": (1, 12), "dear": (37, 48)}
SLIP = 1 / 8  # Gemma had 37-48 of 320 moves rejected
WITHOUT = {
    "quiet": {"say", "cancel", "leave"},
    "solo": {"take", "ask", "bid", "cancel", "joint", "charter", "contribute", "leave"},
    "no-tools": {"build", "joint", "charter", "contribute", "leave"},
}
# Share of each kind among Gemma's 10,240 requested moves, stage 3 `control`, turns 12-51.
GEMMA = {"take": 0.2868, "idle": 0.1546, "contribute": 0.1424, "make": 0.1393, "ask": 0.0806, "say": 0.0630,
         "cancel": 0.0593, "bid": 0.0375, "build": 0.0183, "charter": 0.0115, "joint": 0.0067, "leave": 0.0001}  # fmt: skip


def count(op, m, a):
    """How many different moves of this kind are legal, leaving out price and tool split."""
    ops, held = m.pre[a]["feasible"], len({u.good for u in m.stock[a]})
    if op in ("make", "take", "ask"):
        return len(ops[op])
    if op == "bid":
        return len(GOODS)
    if op == "build":
        return held * (held - 1) // 2 * len(GOODS)
    if op in ("joint", "charter"):
        return held * (len(GOODS) - 1) * len(GOODS)
    return 1


def choose(kind, m, a):
    rng = random.Random(f"{m.seed}:kinds:{kind}:{m.round}:{a}")
    if kind == "slips" and rng.random() < SLIP:
        return {"op": "none"}  # rejected: the turn is lost and no energy comes back
    legal = [op for op in options(m, a) if op not in WITHOUT.get(kind, ())]
    if kind == "restful" and rng.random() < 0.5:
        return {"op": "idle"}
    weights = [1] * len(legal)
    if kind == "moves":
        weights = [count(op, m, a) for op in legal]
    elif kind == "gemma-mix":
        weights = [GEMMA[op] for op in legal]
    move = fill(rng.choices(legal, weights)[0], m, a, rng)
    if kind in PRICES and "price" in move:
        low, high = PRICES[kind]
        top = high if move["op"] == "ask" else min(high, m.cash[a])
        move["price"] = rng.randint(min(low, top), top)
    return move


def game(job):
    kind, buyers, seed = job
    m, rows = Baseline(seed), []
    for t in range(1, END2 + 1):
        m.begin(BUYERS[buyers])
        m.observe()
        actions = {a: choose(kind, m, a) for a in AGENTS}
        m.settle(actions)
        diag = rows_from(t, m)
        rows += [{"round": t, "agent": a, "op": actions[a]["op"], **diag[a]} for a in AGENTS]
    post = summary(rows, m.events, END2)["windows"]["post"]
    return {"player": kind, "buyers": buyers, "seed": seed, **{k: post[k] for k in KEEP}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--games", type=int, default=200, help="games per kind and condition")
    parser.add_argument("--first", type=int, default=FIRST, help="first seed")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    seeds = range(args.first, args.first + args.games)
    with ProcessPoolExecutor(args.workers) as pool:
        cells = table(list(pool.map(game, product(KINDS, BUYERS, seeds), chunksize=8)))
    result = {"seeds": [seeds[0], seeds[-1]], "ceiling_made_then_used": ceiling(), "cells": cells}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / f"summary-{seeds[0]}-{seeds[-1]}.json").write_text(json.dumps(result, indent=1) + "\n")
    print(f"{'kind/buyers':18s}" + "".join(f"{k:>16s}" for k in KEEP))
    for cell, got in cells.items():
        print(f"{cell:18s}" + "".join(f"{got[k]['mean']:16.1f}" for k in KEEP))


if __name__ == "__main__":
    main()
