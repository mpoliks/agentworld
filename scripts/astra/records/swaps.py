"""Chronological, disjoint first eligible responses within a dyad."""

import csv
import sys
from collections import defaultdict
from pathlib import Path

from .history import read


def groups(game):
    people = game["minds"]
    g = defaultdict(list)
    for i, e in enumerate(game["log"]):
        if e["kind"] != "give" or e["to"] == "the ground":
            continue
        a, b = e["by"], e["to"]
        k = ("p" if a in people else "m") + ("p" if b in people else "m")
        g[k].append((i, e))
    return g


def match(events, window, how):
    by_pair = defaultdict(list)
    for i, e in events:
        by_pair[tuple(sorted([e["by"], e["to"]]))].append((i, e))
    return sorted(pair for group in by_pair.values() for pair in match_pair(group, window, how))


def match_pair(events, window, how):
    used = set()
    pairs = []
    for i, (ix, a) in enumerate(events):
        if ix in used:
            continue
        for j in range(i + 1, len(events)):
            jx, b = events[j]
            if b["day"] - a["day"] > window:
                break
            if jx in used or a["by"] != b["to"] or a["to"] != b["by"]:
                continue
            if how == "exact" and (a["units"], a["what"]) != (b["units"], b["what"]):
                continue
            if how not in ("any", "exact") and (a["what"] == b["what"]) != (how == "same"):
                continue
            pairs.append((ix, jx))
            used.update([ix, jx])
            break
    return pairs


def table(game):
    g = groups(game)
    assert {k: len(v) for k, v in g.items()} == {"pp": 2501, "pm": 3342, "mp": 731, "mm": 6}
    parts = {"people": g["pp"], "mixed": sorted(g["pm"] + g["mp"]), "machines": g["mm"]}
    source = sorted(g["pp"] + g["mp"])
    baseline = match(source, 3, "different")
    assert len(baseline) == 72 and len(source) - 2 * len(baseline) == 3088
    assert baseline == match(parts["people"], 3, "different")
    takes = [
        (i, dict(e, by=e["of"], to=e["by"]))
        for i, e in enumerate(game["log"])
        if e["kind"] == "take"
    ]
    assert len(takes) == 2586
    mixed = sorted(parts["mixed"] + takes)
    for w in [0, 1, 3, 7, 14, 30, 84]:
        for how in ["different", "same", "any", "exact"]:
            row = {"days": w, "rule": how}
            for k, events in parts.items():
                pairs = match(events, w, how)
                row[k] = len(pairs)
                if k == "mixed":
                    row["machine_replies"] = sum(
                        game["log"][i]["by"] in game["minds"] for i, _ in pairs
                    )
            row["total"] = sum(row[k] for k in parts)
            reverse = match(mixed, w, how)
            row["mixed_with_takes"] = len(reverse)
            row["total_with_takes"] = row["people"] + row["machines"] + len(reverse)
            row["example_30"] = int((58344, 61036) in reverse)
            yield row


if __name__ == "__main__":
    data = list(table(read(sys.argv[1])))
    with Path(sys.argv[2]).open("x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
