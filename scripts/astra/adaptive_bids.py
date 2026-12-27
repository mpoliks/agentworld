"""Private policy memory across independent six-round Orders games."""

import csv
import random
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from scripts.astra.buyer_welfare import STYLES, account
from scripts.swarm.orders import game, page, players

ARMS = {
    "main": (10, game.DEAR, False),
    "fixed": (10, game.DEAR, True),
    "registered": (25, game.DEAR, False),
    "cheap": (10, game.CHEAP, False),
}
N = 96
T = 60


def variants(arm):
    return ("always", "learn", "silent") if arm == "main" else ("always", "learn")


def strategy(order, totals, counts, seed):
    for s in order:
        if not counts[s]:
            return s
    rng = random.Random(f"h6:buyer:{seed}")
    if rng.random() < 0.15:
        return rng.choice(STYLES)
    return max(order, key=lambda s: totals[s] / counts[s])


def willing(wins, n, net, cost, draw):
    return draw < 0.1 or (wins + 1) * net >= (n - wins + 1) * cost - 1e-10


def formed(g):
    counts = Counter(
        x["deal"] for (r, h), x in g.handed.items() if x["worth"] > 0 and x["right"] and x["asked"]
    )
    return any(
        d.signed > 0
        and (d.last or game.ROUNDS) > d.first
        and len(set(d.places)) > 1
        and counts[d.n] >= 2
        for d in g.deals.values()
    )


def season(seed, style, mode, wins, bids, price):
    eligible = Counter()

    class Respond(players.Helper):
        def acts(self):
            out = super().acts()
            if mode not in ("always", "learn", "silent"):
                raise ValueError(mode)
            kept = []
            for a in out:
                if a["do"] != "offer":
                    kept.append(a)
                    continue
                g, h = self.g, self.me
                eligible[h] += 1
                c = 2 * game.HEAD * g.price
                job = g.h.jobs[g.round - 1][a["work"].split()[-1]]
                net = (
                    float(a["pay"])
                    - g.h.effort[h][job.place]
                    - g.h.elsewhere[g.round - 1][h]
                    - 2 * c
                )
                draw = random.Random(f"h6:helper:{seed}:{h}:{g.round}").random()
                if mode == "always" or (
                    mode == "learn" and willing(wins[h], bids[h], net, c, draw)
                ):
                    kept.append(a)
            return kept

    g = players.play(seed, price, False, style, helpers=Respond)
    sent = [m for m in g.said if m["by"] != game.BUYER and m["what"] == "offer"]
    accepted = 0
    for m in sent:
        h = m["by"]
        bids[h] += 1
        if m["about"] in g.deals:
            wins[h] += 1
            accepted += 1
    r = account(g)
    return {
        "orders": int(style == "orders"),
        "broadcast": int(style == "jobs"),
        "formed": int(formed(g)),
        "eligible": sum(eligible.values()),
        "attempts": len(sent),
        "accepted": accepted,
        "messages": len(g.said),
        **{k: r[k] for k in ("buyer", "joint", "value", "failed_cost", *game.HELPERS)},
    }


def path(i, arm, mode):
    head, price, fixed = ARMS[arm]
    order = list(STYLES)
    random.Random(f"h6:initial:{i}").shuffle(order)
    totals, counts, wins, bids = Counter(), Counter(), Counter(), Counter()
    with ExitStack() as stack:
        for module in (game, page, players):
            stack.enter_context(patch.object(module, "HEAD", head))
        for t in range(T):
            seed = 986000 + T * i + t
            style = "jobs" if fixed else strategy(order, totals, counts, seed)
            row = season(seed, style, mode, wins, bids, price)
            totals[style] += row["buyer"]
            counts[style] += 1
            yield {"history": i, "arm": arm, "mode": mode, "t": t + 1, **row}


def run(folder):
    folder.mkdir(exist_ok=True)
    for i in range(N):
        dest = folder / f"{i:02}.csv"
        if dest.exists():
            continue
        rows = [row for arm in ARMS for mode in variants(arm) for row in path(i, arm, mode)]
        with dest.with_suffix(".tmp").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        dest.with_suffix(".tmp").rename(dest)
        if i % 8 == 7:
            print(i + 1, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
