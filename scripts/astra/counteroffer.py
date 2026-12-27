"""Explore ex ante unilateral incentives in the restricted strategy set."""

import json
import sys
from itertools import product
from pathlib import Path
from statistics import mean

from scripts.astra.buyer_welfare import EPS, STYLES, NoCounter, estimate, sample
from scripts.swarm.orders import game, players


def panels(ids):
    rows = {}
    for bits in product("01", repeat=3):
        mask = "".join(bits)
        types = {
            h: players.Helper if b == "1" else NoCounter
            for h, b in zip(game.HELPERS, bits, strict=True)
        }

        def factory(g, h, types=types):
            return types[h](g, h)

        games = sample(ids, helper_factory=factory)
        for style in STYLES:
            rows[style, mask] = [r[style] for r in games]
    return rows


def assess(rows):
    results = []
    for (style, mask), base in rows.items():
        others = [("buyer", s, mask) for s in STYLES if s != style]
        for i, h in enumerate(game.HELPERS):
            flip = mask[:i] + str(1 - int(mask[i])) + mask[i + 1 :]
            others.append((h, style, flip))
        moves = {}
        for name, s, b in others:
            gains = [x[name] - y[name] for x, y in zip(rows[s, b], base, strict=True)]
            moves[f"{name} to {s} {b}"] = estimate(gains)
        results.append(
            {
                "strategy": style,
                "counter": mask,
                "payoffs": {k: mean(r[k] for r in base) for k in ("buyer", *game.HELPERS, "joint")},
                "best_responses": all(d["mean"] <= EPS for d in moves.values()),
                "deviations": moves,
            }
        )
    return results


if __name__ == "__main__":
    result = assess(panels(range(985200, 985500)))
    with Path(sys.argv[1]).open("x") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
