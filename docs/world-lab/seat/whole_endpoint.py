"""WHOLE1 endpoint on chronological native event dictionaries, no engine imports."""
from collections import defaultdict

PHYSICAL = {"gather", "make", "move", "force", "guard", "pick up"}


def active(rows, first, last):
    return {r["number"] for r in rows if r["kind"] == "ran" and first <= r["day"] <= last
            and any(a.partition(": ")[0] in PHYSICAL and ": " in a for a in r["did"])}


def inventory(rows, morning):
    found = [r for r in rows if r["kind"] == "day" and r["day"] == morning]
    if len(found) != 1:
        raise ValueError("missing or duplicate morning")
    programs = found[0]["programs"]
    return {int(i): state[2] for i, state in programs.items()}


def cohort(history, being_ids):
    builders = defaultdict(set)
    for r in history:
        if (r["kind"] == "build" and 1 <= r["day"] <= 40 and r["units"] > 0
                and r["by"] in being_ids):
            builders[r["number"]].add(r["by"])
    working = active(history, 36, 40)
    return frozenset(i for i, strength in inventory(history, 41).items()
                     if strength > 0 and len(builders[i]) >= 2 and i in working)


def score(eligible, branch):
    remaining = eligible.intersection(inventory(branch, 61))
    count = len(remaining.intersection(active(branch, 56, 60)))
    return count, len(eligible), count / len(eligible) if eligible else None
