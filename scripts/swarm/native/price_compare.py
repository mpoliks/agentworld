"""Does the price of thinking change how agents deal with each other? Compares matched worlds. The plan: docs/plans/thinking_price.md

    python -m scripts.swarm.native.price_compare --days 20 USUAL.json:QUARTER.json [more pairs]
    python -m scripts.swarm.native.price_compare --days 20 --blind A.json B.json [more]   only whether there is enough to count, without saying which price a world had

Reads the history of a world (game.json, or a recording in outputs/native/whole) and asks no model.
"""

import argparse
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

from scripts.swarm.native.industry_counts import swaps
from scripts.swarm.native.sandbox import E

LEAST = 10  # trading pairs in a world, in the middle of those looked at blind, below which there is too little to compare


def count(game, days):
    """What the first days of a world came to. A pair is a supplier and a buyer who swapped matter for energy."""
    log = [e for e in game["log"] if e.get("day", 0) <= days]
    mornings = [e for e in game["log"] if e["kind"] == "day" and 2 <= e["day"] <= days + 1]
    if len(mornings) < days:
        raise ValueError(f"{game.get('name')}: only {len(mornings)} of {days} days are played")
    deals = defaultdict(list)
    beings = set(game["minds"])
    for a, b in swaps([e for e in log if e["kind"] == "give" and e["by"] in beings and e.get("to") in beings]):
        pay, lot = (a, b) if a["what"] == E else (b, a)
        if pay["what"] == E and lot["what"] != E and lot["units"] > 0:
            deals[lot["by"], pay["by"]].append(pay["units"])
    n, awake = sum(map(len, deals.values())), sum(bool(p[1]) for e in mornings for p in e["people"].values())
    return {
        "seed": game["seed"],
        "think_scale": game.get("think_scale", 1.0),
        "pairs": len(deals),
        "swaps": n,
        "again": round(sum(len(d) - 1 for d in deals.values()) / n, 3) if n else None,
        "traders": len({x for pair in deals for x in pair}),
        "energy_paid": sum(map(sum, deals.values())) / 100,
        "awake_mornings": awake,
        "pairs_per_100_awake_mornings": round(100 * len(deals) / awake, 2),
        "held_at_the_end": sum(p[2] for p in mornings[-1]["people"].values()) / 100,
        "mixes": sum(e["kind"] == "relay" for e in log),
        "mixes_of_several": sum(e["kind"] == "relay" and len(e.get("brought") or {}) > 1 for e in log),
        "force": sum(e["kind"] == "blow" for e in log),
    }


def chance(differences):
    """How often differences at least as large on average come about if the two prices do the same (exact, both sides)."""
    d = [x for x in differences if x is not None]
    if not d:
        return None
    seen = abs(sum(d))
    flips = [abs(sum(s * x for s, x in zip(signs, d, strict=True))) for signs in itertools.product((1, -1), repeat=len(d))]
    return sum(f >= seen - 1e-9 for f in flips) / len(flips)


def compare(matched, days):
    rows = []
    for usual, cheap in matched:
        a, b = count(usual, days), count(cheap, days)
        both = usual["minds"].keys() & cheap["minds"].keys()  # whoever was born later lives in one of the two only
        if a["seed"] != b["seed"] or any(usual["minds"][k] != cheap["minds"][k] for k in both):
            raise ValueError("the two worlds of a pair need the same map with the same minds")
        if not a["think_scale"] > b["think_scale"]:
            raise ValueError("first the world with the higher price, then the other")
        rows.append((a, b))
    if len({a["seed"] for a, _ in rows}) < len(rows):
        raise ValueError("each map counts once")
    more = [math.log((b["pairs"] + 0.5) / (a["pairs"] + 0.5)) for a, b in rows]
    again = [b["again"] - a["again"] if None not in (a["again"], b["again"]) else None for a, b in rows]
    known = [x for x in again if x is not None]
    return {
        "days": days,
        "maps": len(rows),
        "pairs": {"times_as_many": round(math.exp(sum(more) / len(more)), 2), "chance": chance(more)},
        "again": {"difference": round(sum(known) / len(known), 3) if known else None, "maps": len(known), "chance": chance(again)},
        "worlds": [{"usual": a, "quarter": b} for a, b in rows],
    }


def blind(games, days):
    """Is there enough to count? Nothing here says which price a world had, or which two belong together."""
    pairs = sorted(count(g, days)["pairs"] for g in games)
    middle = (pairs[(len(pairs) - 1) // 2] + pairs[len(pairs) // 2]) / 2
    return {"worlds": len(pairs), "pairs_sorted": pairs, "middle": middle, "enough": middle >= LEAST}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--days", type=int, required=True)
    parser.add_argument("--blind", action="store_true")
    a = parser.parse_args()
    load = lambda f: json.loads(Path(f).read_text())
    print(json.dumps(blind([load(f) for f in a.files], a.days) if a.blind else compare([tuple(load(f) for f in pair.split(":")) for pair in a.files], a.days), indent=1))


if __name__ == "__main__":
    main()
