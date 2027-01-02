"""Exploratory bilateral flows. No price, agreement or causal inference."""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def measure(game):
    people = set(game["minds"])
    pairs = defaultdict(list)
    for e in game["log"]:
        if e["kind"] != "give" or e["units"] <= 0:
            continue
        a, b = e["by"], e["to"]
        if a != b and a in people and b in people:
            pairs[tuple(sorted((a, b)))].append(e)

    def describe(pair):
        rows = pairs[pair]
        directions = {}
        for a in pair:
            items = [e for e in rows if e["by"] == a]
            totals = Counter()
            for e in items:
                totals[e["what"]] += e["units"]
            directions[a] = dict(sorted(totals.items()))
        # Require the same supplier orientation across days. No matching of payments.
        days = []
        for a in pair:
            supply = {e["day"] for e in rows if e["by"] == a and e["what"] != "energy"}
            reverse = {e["day"] for e in rows if e["to"] == a and e["what"] == "energy"}
            days.append((len(supply), len(reverse), len(supply & reverse)))
        return {
            "pair": pair,
            "events": len(rows),
            "sent": directions,
            "energy_events": sum(e["what"] == "energy" for e in rows),
            "bilateral": all(directions.values()),
            "opposite": any(min(x, y) >= 1 for x, y, _ in days),
            "repeated": any(min(x, y) >= 2 for x, y, _ in days),
            "repeated_same_day": any(z >= 2 for _, _, z in days),
        }

    ranked = sorted(map(describe, pairs), key=lambda r: (-r["events"], r["pair"]))

    def summary(rows):
        return dict(
            pairs=len(rows),
            events=sum(r["events"] for r in rows),
            **{
                k: sum(r[k] for r in rows)
                for k in ("energy_events", "bilateral", "opposite", "repeated", "repeated_same_day")
            },
        )

    return {
        "all_pairs": summary(ranked),
        "excluding_busiest": summary(ranked[1:]),
        "busiest": ranked[:1],
        "repeated": [r for r in ranked if r["repeated"]],
    }


if __name__ == "__main__":
    results = {}
    for arg in sys.argv[1:]:
        data = Path(arg).read_bytes()
        results[arg] = dict(sha256=hashlib.sha256(data).hexdigest(), **measure(json.loads(data)))
    print(json.dumps(results, indent=2))
