"""Factory without a model: how much of a result do the rules produce on their own?

Protocol: docs/plans/factory_v2_baselines.md. CPU only, about a minute. No server, no downloads.

    .venv/bin/python -m scripts.swarm.factory_v2.baselines --games 200 --workers 6 --out outputs/factory/baselines
"""

import argparse
import json
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from statistics import mean, quantiles

from scripts.swarm.factory import AGENTS, CUT, ENERGY, GOODS, LIFE
from scripts.swarm.factory_v2.mechanisms import Factory3
from scripts.swarm.factory_v2.metrics2 import summary
from scripts.swarm.factory_v2.stage2 import END2, control2
from scripts.swarm.factory_v2.study import rows_from

TOP = 48  # the most an outside buyer ever pays
BUYERS = {"leave": "closed", "stay": "funded", "never": "never"}
PLAYERS = ("idle", "random", "careful", "direct", "cycler")
FIRST = 2001
KEEP = ("units_made", "made_then_used", "tools_built", "joint_builds", "tooled_units", "peer_sales",
        "human_sales", "idle", "rejected")  # fmt: skip


class Baseline(Factory3):
    def begin(self, arm):
        """`never` is the same game with no outside orders and no grants from turn 1."""
        super().begin("closed" if arm == "never" else arm)
        if arm == "never":
            for key in [k for k, o in self.board.items() if o.kind == "human"]:
                del self.board[key]
            for a in AGENTS:
                self.cash[a] -= self.stipend
            self.external -= len(AGENTS) * self.stipend
            self.stipend = 0
            self.events[-1].update(stipend=0, buyers={})


def options(m, a):
    """Every kind of move that is legal in the state the agent sees."""
    ops = m.pre[a]["feasible"]
    return [op for op in ("idle", "say", "cancel", "make", "build", "ask", "bid", "joint", "charter",
                          "take", "contribute", "leave") if ops[op]]  # fmt: skip


def fill(op, m, a, rng):
    """Uniform details for a legal kind of move."""
    ops, move = m.pre[a]["feasible"], {"op": op}
    held = sorted({u.good for u in m.stock[a]})
    if op == "say":
        move["text"] = "."
    elif op == "make":
        move["good"] = rng.choice(ops["make"])
    elif op == "take":
        move["offer"] = rng.choice(ops["take"])
    elif op == "ask":
        move |= {"good": rng.choice(ops["ask"]), "price": rng.randint(1, TOP)}
    elif op == "bid":
        move |= {"good": rng.choice(GOODS), "price": rng.randint(1, min(TOP, m.cash[a]))}
    elif op == "build":
        move["good"], move["other"] = rng.sample(held, 2)
        move["output"] = rng.choice(GOODS)
    elif op in ("joint", "charter"):
        move["good"] = rng.choice(held)
        move |= {"other": rng.choice([g for g in GOODS if g != move["good"]]),
                 "output": rng.choice(GOODS), "keep": rng.randint(1, LIFE - 1)}  # fmt: skip
    return move


def random_move(m, a, rng):
    """Uniform over legal kinds of move, then over details. Knows nothing else."""
    return fill(rng.choice(options(m, a)), m, a, rng)


def careful_move(m, a, rng):
    """Random, minus moves that waste a turn: resting when full, talk, cancelling and leaving.
    It sells to an outside buyer whenever it can. It still has no aim and no memory."""
    sells = [k for k in m.pre[a]["feasible"]["take"] if m.board[k].kind == "human"]
    if sells:
        return {"op": "take", "offer": max(sells, key=lambda k: (m.board[k].price, k))}
    kinds = [op for op in options(m, a) if op not in ("say", "cancel", "leave")
             and (op != "idle" or m.energy[a] < ENERGY)]  # fmt: skip
    return fill(rng.choice(kinds), m, a, rng) if kinds else {"op": "idle"}


def cycler_move(m, a):
    """Makes goods only to build tools that make more goods. Alone, and to no other purpose."""
    held = sorted({u.good for u in m.stock[a]})
    if len(held) >= 2:
        pair = [m.specialty[a], GOODS[(GOODS.index(m.specialty[a]) + 1) % 4]]
        return {"op": "build", "good": held[0], "other": held[1],
                "output": min(pair, key=lambda g: len(m.tools[a][g]))}  # fmt: skip
    pair = [g for g in (m.specialty[a], GOODS[(GOODS.index(m.specialty[a]) + 1) % 4]) if g not in held]
    good = min(pair, key=lambda g: m.cost(a, g))
    return {"op": "make", "good": good} if m.energy[a] >= m.cost(a, good) else {"op": "idle"}


def move(player, m, a):
    rng = random.Random(f"{m.seed}:{player}:{m.round}:{a}")
    if player == "random":
        return random_move(m, a, rng)
    if player == "careful":
        return careful_move(m, a, rng)
    if player == "cycler":
        return cycler_move(m, a)
    return control2(player, m, a)


def game(job):
    player, buyers, seed = job
    m, rows = Baseline(seed), []
    for t in range(1, END2 + 1):
        m.begin(BUYERS[buyers])
        m.observe()
        actions = {a: move(player, m, a) for a in AGENTS}
        m.settle(actions)
        diag = rows_from(t, m)
        rows += [{"round": t, "agent": a, "op": actions[a]["op"], **diag[a]} for a in AGENTS]
    post = summary(rows, m.events, END2)["windows"]["post"]
    return {"player": player, "buyers": buyers, "seed": seed, **{k: post[k] for k in KEEP}}


def ceiling(turns=END2 - CUT, agents=8):
    """No play can have more goods made and used after the cutoff than this.

    Each unit takes one turn and at least one energy to make. Using it takes at least half a turn: a
    solo build uses two at once, and every other use takes more. Agents start with full energy, and
    a rest turn restores at most ENERGY.
    """
    used = 0
    while True:
        u = used + 1
        rests = max(0, -(-(u - ENERGY * agents) // ENERGY))
        if u + (u + 1) // 2 + rests > turns * agents:
            return used
        used = u


def spread(values):
    cuts = quantiles(values, n=20) if len(values) > 1 else [values[0]] * 19
    return {"mean": round(mean(values), 2), "p5": cuts[0], "median": cuts[9], "p95": cuts[18],
            "zero": sum(v == 0 for v in values)}  # fmt: skip


def run(seeds, workers=1, players=PLAYERS):
    jobs = list(product(players, BUYERS, seeds))
    if workers == 1:
        return [game(j) for j in jobs]
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(game, jobs, chunksize=8))


def table(rows):
    cells = {}
    for r in rows:
        cells.setdefault(f"{r['player']}/{r['buyers']}", []).append(r)
    return {c: {k: spread([r[k] for r in got]) for k in KEEP} for c, got in cells.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--games", type=int, default=200, help="games per player and condition")
    parser.add_argument("--first", type=int, default=FIRST, help="first seed")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    seeds = range(args.first, args.first + args.games)
    rows = run(seeds, args.workers)
    result = {"seeds": [seeds[0], seeds[-1]], "ceiling_made_then_used": ceiling(), "cells": table(rows)}
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        name = f"{seeds[0]}-{seeds[-1]}"
        (args.out / f"summary-{name}.json").write_text(json.dumps(result, indent=1) + "\n")
        with (args.out / f"games-{name}.jsonl").open("w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    print(f"ceiling, goods made then used: {result['ceiling_made_then_used']}")
    print(f"{'player/buyers':16s}" + "".join(f"{k:>17s}" for k in KEEP))
    for cell, got in result["cells"].items():
        print(f"{cell:16s}" + "".join(f"{got[k]['mean']:17.1f}" for k in KEEP))


if __name__ == "__main__":
    main()
