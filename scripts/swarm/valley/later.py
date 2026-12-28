"""Who offered something now for something later? Read from the published records of the valley, without playing anything again.

    python -m scripts.swarm.valley.later                  # how many such offers there were in each history
    python -m scripts.swarm.valley.later --stage gap      # one stage, and what each of these offers said

Our counter of institutions (forms.py) looks at deals that were signed. It has missed credit before. This looks at offers, taken or not,
and knows only one thing about them: that what one side gives is due at least two days before what the other gives, on average.
It needs no engine, so it also reads histories that were played with older code.
"""

import argparse
import gzip
import json
from collections import defaultdict

from scripts.swarm.valley import lines as L
from scripts.swarm.valley import live

APART = 2  # days


def halfway(rows, today):
    """For each who gives: the day on which half of it is given. None if that cannot be read, or if it goes on without an end."""
    out = defaultdict(list)
    for x in rows:
        try:
            w = L.when(x.get("when"), today)
        except (L.Refused, ValueError, TypeError, AttributeError):
            return None
        if w["last"] is None:
            return None
        out[str(x.get("who"))].append(((w["first"] or today) + (w["last"] or today)) / 2)
    return {k: sum(v) / len(v) for k, v in out.items()}


def uneven(rows, today):
    days = halfway(rows, today)
    return bool(days) and len(days) > 1 and max(days.values()) - min(days.values()) >= APART


def offers(record):
    """(day, who, the lines, what the game said) of each offer; whether it is uneven."""
    for t in record["turns"]:
        for a, came in zip(t.get("acts") or [], t.get("came") or [], strict=False):
            if a.get("do") == "offer" and isinstance(a.get("lines"), list):
                yield t["day"], t["who"], a["lines"], came, uneven(a["lines"], t["day"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage")
    a = parser.parse_args()
    for f in sorted(live.PUBLISHED.glob(f"{a.stage or '*'}/*.json.gz")):
        rows = list(offers(json.loads(gzip.decompress(f.read_bytes()))))
        some = [r for r in rows if r[4]]
        print(f"{f.parent.name} {f.name.removesuffix('.json.gz')}: {len(rows)} offers, {len(some)} give now for later, by {len({r[1] for r in some})} people")
        if a.stage:
            for day, who, lines, came, _ in some:
                print(f"   day {day}, {who}: " + "; ".join(f"{x.get('who')} gives {x.get('to')} {x.get('gives')}, {x.get('when')}" for x in lines) + f" | {came.split(',')[0][:60]}")


if __name__ == "__main__":
    main()
