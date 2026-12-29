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


def validate_log(rows, last):
    """Check native day boundaries and recorded losses, not external transport state."""
    expected = previous = 1
    for r in rows:
        day = r["day"]
        if type(day) is not int or day < previous:
            raise ValueError("invalid day")
        previous = day
        if r["kind"] == "day":
            if day != expected + 1:
                raise ValueError("missing or duplicate morning")
            expected = day
        elif day not in (expected, expected + 1) or (
                day == expected + 1 and r["kind"] not in {"asleep", "woke", "died", "lock fell"}):
            raise ValueError("event outside day")
        if r["kind"] == "look" and r.get("lost") is not None:
            raise ValueError("unresolved look")
    if expected != last or not rows or rows[-1]["kind"] != "day":
        raise ValueError("incomplete endpoint")


def matched(history, branches, being_ids):
    """All four full logs must reproduce the unchanged morning-41 event prefix."""
    if set(branches) != {"as-it-was", "new-minds", "no-notes", "both"}:
        raise ValueError("incomplete treatment set")
    validate_log(history, 41)
    eligible = cohort(history, being_ids)
    result = {}
    for way, rows in branches.items():
        validate_log(rows, 61)
        if rows[:len(history)] != history:
            raise ValueError("different prehistory")
        result[way] = score(eligible, rows)
    return result
