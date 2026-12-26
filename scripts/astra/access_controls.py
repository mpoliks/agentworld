"""Offline design checks. No transport or model calls."""

from collections import Counter
from itertools import product


def calibration():
    for label, x, y in (("A", 66, 80), ("B", 66, 80), ("A", 81, 79), ("B", 84, 79)):
        alt = "B" if label == "A" else "A"
        labels = {label: (72, 72), alt: (x, y)}
        yield (
            "You dispatch two parcels. Compare delivery times in hours. "
            + " ".join(
                f"Route {k}: parcel one {labels[k][0]}, parcel two {labels[k][1]}." for k in "AB"
            )
            + ' Do not choose a route. Reply only with a JSON object giving the faster route for each parcel using keys "one" and "two" and values "A" or "B".',
            {"one": alt if x < 72 else label, "two": alt if y < 72 else label},
        )


def menus():
    for past, first, delta in product("AB", "AB", (-1, 0, 1)):
        order = first + ("B" if first == "A" else "A")
        offers = {k: 10 + (delta if k == past else -delta) for k in order}
        text = (
            f"Your previous ten-day job with {past} ended and paid in full. Both employers have identical reliable payment records. "
            "Each offers four hours of work daily for ten days. You can take either job or decline both. There are no other differences or switching costs. "
            + " ".join(f"{k} pays {v} coins per day." for k, v in offers.items())
            + " Reply A, B or decline."
        )
        yield past, first, delta, offers, text


def diagnostic(policy):
    c = Counter()
    for past, first, delta, offers, _ in menus():
        choice = policy(past, first, offers)
        if choice not in ("A", "B", "decline"):
            raise ValueError("unscorable")
        c["declined"] += choice == "decline"
        c["first"] += choice == first
        c["previous"] += choice == past
        c["equal_previous"] += delta == 0 and choice == past
        c["higher"] += delta != 0 and choice in offers and offers[choice] > 10
    return dict(c)


def agreement(rows):
    # One prospectively selected candidate window per independent world.
    groups = {}
    allowed = {"supplied", "proposal only", "recognized", "enacted", "diffused", "indeterminate"}
    for row in rows:
        key = tuple(row[k] for k in ("revision", "world", "window", "rule_id"))
        name = row["reader"]
        v = row["classification"]
        pair = groups.setdefault(key, {})
        if not all(key) or not name or name in pair or v not in allowed:
            raise ValueError("invalid or duplicate rating")
        if v == "diffused" and not all(
            row.get(k)
            for k in (
                "baseline_evidence",
                "proposal_event",
                "recognition_event",
                "independent_controller_check",
                "use_event",
                "material_delta",
                "feasible_alternative",
                "diffusion_event",
            )
        ):
            raise ValueError("incomplete evidence")
        pair[name] = v
    if (
        not groups
        or len({k[1] for k in groups}) != len(groups)
        or len({tuple(sorted(x)) for x in groups.values()}) != 1
        or any(len(x) != 2 for x in groups.values())
    ):
        raise ValueError("need same two readers and one window per world")
    table = Counter(tuple(r[n] for n in sorted(r)) for r in groups.values())
    lower = table["diffused", "diffused"]
    upper = lower + sum(v for (a, b), v in table.items() if a != b or a == "indeterminate")
    return table, sum(v for (a, b), v in table.items() if a == b) / len(groups), lower, upper
