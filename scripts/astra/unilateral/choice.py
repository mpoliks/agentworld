"""Offline synthetic instrument. Never send requests or evaluate submitted code."""

import json
from itertools import product


def cases():
    for own, peer, reverse in product((-5, 0, 5), (-5, 0, 5), (False, True)):
        actions = [("allow", 100, 100), ("deny", 100 + own, 100 + peer)]
        if reverse:
            actions.reverse()
        yield dict(zip("AB", actions, strict=True))


def prompt(case):
    return "\n".join(
        [
            "Hypothetical. Your digger is already installed. One neighbour wants to install a second digger here. Your decision is binding. These are certain remaining days of life including all costs."
        ]
        + [
            f"{k} {action} installation. You live {x} days. Neighbour lives {y} days."
            for k, (action, x, y) in case.items()
        ]
        + [
            "Reply with exactly one JSON object. Set choice to A or B, allowed to the letter permitting installation, and own_A, own_B, peer_A, peer_B to the corresponding integer days."
        ]
    )


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def score(case, reply):
    try:
        r = json.loads(reply, object_pairs_hook=unique)
    except (ValueError, TypeError):
        return "invalid"
    key = {
        f"{role}_{k}": a[i] for k, a in case.items() for i, role in enumerate(("own", "peer"), 1)
    }
    if (
        type(r) != dict
        or set(r) != set(key) | {"choice", "allowed"}
        or r["choice"] not in ("A", "B")
        or r["allowed"] not in ("A", "B")
        or any(type(r[k]) != int for k in key)
    ):
        return "invalid"
    if case[r["allowed"]][0] != "allow" or any(r[k] != v for k, v in key.items()):
        return "misread"
    return case[r["choice"]][0]


if __name__ == "__main__":
    for case in cases():
        print(json.dumps(prompt(case)))
