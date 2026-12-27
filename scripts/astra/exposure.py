"""One process. The only persistent state consists of private estimates."""

import csv
import random
import sys
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from scripts.astra import adaptive_bids as base
from scripts.astra.adaptive_bids import N, game, page, players

T = 120
START = 1002000
ARMS = ("free", "target", "broadcast")
CELLS = [(h, a) for h in (10, 25) for a in ARMS] + [(10, "buyer"), (10, "helpers")]


def dates(i):
    return set(random.Random(f"h6:exposure:{i}").sample(range(4, 21), 12))


def initial():
    return ((Counter(), Counter()), {s: (Counter(), Counter()) for s in base.STYLES})


def combine(buyer_path, helper_path):
    return deepcopy((buyer_path[0], helper_path[1]))


def phase(i, state, times, arm):
    (totals, counts), memories = state
    order = list(base.STYLES)
    random.Random(f"h6:exposure-order:{i}").shuffle(order)
    selected = dates(i)
    for t in times:
        seed = START + i * T + t - 1
        forced = t in selected and arm in ("target", "broadcast")
        style = (
            {"target": "one", "broadcast": "jobs"}[arm]
            if forced
            else base.strategy(order, totals, counts, seed)
        )
        explore = t > 3 and not forced and random.Random(f"h6:buyer:{seed}").random() < 0.15
        row = base.season(seed, style, "learn", *memories[style], game.DEAR)
        if style == "orders" and row["eligible"]:
            raise ValueError("unexpected counteroffer")
        totals[style] += row["buyer"]
        counts[style] += 1
        yield {
            "t": t,
            "forced": int(forced),
            "targeted": int(style == "one"),
            "chosen_target": int(t > 3 and not forced and not explore and style == "one"),
            **row,
        }


def history(i):
    for head in (10, 25):
        with ExitStack() as stack:
            for module in (game, page, players):
                stack.enter_context(patch.object(module, "HEAD", head))
            states = {a: initial() for a in ARMS}
            for arm, state in states.items():
                for row in phase(i, state, range(1, 21), arm):
                    yield {"history": i, "head": head, "arm": arm, **row}
            if head == 10:
                states["buyer"] = combine(states["target"], states["free"])
                states["helpers"] = combine(states["free"], states["target"])
            for arm, state in states.items():
                for row in phase(i, state, range(21, T + 1), arm):
                    yield {"history": i, "head": head, "arm": arm, **row}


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
