"""How much of what beings give goes to somebody they already gave to before the split.

    python -m scripts.swarm.native.whole_ties 1201        # reads outputs/native/whole

Counted: gifts from one being to another on days 41 to 60. Old: the same giver gave to the same receiver at least once on days 21 to 40.
Gifts to and from machines do not count. This measure was found by looking at world 1201, so that world is no test of it. For every later
world it is fixed as it stands here.
"""

import json
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parents[3] / "outputs" / "native" / "whole"
WAYS = ("as-it-was", "new-minds", "no-notes", "both")


def gifts(log, beings, first, last):
    found = Counter()
    for e in log:
        if e["kind"] == "give" and first <= e["day"] <= last and e["by"] in beings:
            for to in e["to"] if isinstance(e["to"], list) else [e["to"]]:
                if to in beings and to != e["by"]:
                    found[e["by"], to] += 1
    return found


def old_share(log, beings, without=None):
    """(gifts to old partners, all gifts) on days 41 to 60, with one giver left out if named."""
    old = gifts(log, beings, 21, 40)
    new = {pair: n for pair, n in gifts(log, beings, 41, 60).items() if pair[0] != without}
    return sum(n for pair, n in new.items() if pair in old), sum(new.values())


def main(seed):
    for way in WAYS:
        path = OUT / f"grown-{seed}-{way}-from-41.json"
        if path.exists():
            game = json.loads(path.read_text())
            beings = set(game["minds"]) | {e["name"] for e in game["log"] if e["kind"] == "born"}
            a, b = old_share(game["log"], beings)
            each = [x / y for x, y in (old_share(game["log"], beings, who) for who in beings) if y]
            print(f"{way:10} {a} of {b} gifts to old partners, {a / b:.0%}; {min(each):.0%} to {max(each):.0%} when any one giver is left out")


if __name__ == "__main__":
    main(int(sys.argv[1]))
