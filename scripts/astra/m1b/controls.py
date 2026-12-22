"""Offline M1B design fixtures. No transport, model or saved replies."""

import json
from itertools import permutations, product
from random import Random

from scripts.astra.m1.cases import ROLES, case, code, description
from scripts.astra.m1.economy import ACTIONS, CONSENT, PRICES, exact, ledger

from .worksheets import FEES, FOLLOW, SHEETS, TASKS, parse_sheet, schedule


def payoffs(k, fee, role):
    """Compute each action state by state, holding deliveries fixed."""
    if role == "seller":
        return {"accept": 8, "reject": 0.7 * 5 * (k - 1)}
    values = {}
    for a, fixed in zip(ACTIONS, (0, 8, fee, 12), strict=True):
        earnings = 0
        for weight, outage in ((7, False), (3, True)):
            units = 3 if outage and a == "abandon" else 8
            earnings += weight * (units * (8 - k) + (5 * (k - 1) if a == "acquire" else 0) - fixed)
        values[a] = earnings / 10
    return values


def order(block, role):
    labels = list(ACTIONS if role == "buyer" else CONSENT)
    Random(code("M1B-order", block, role)).shuffle(labels)
    return tuple(labels)


def text(k, fee, role, labels, task, sheet=None):
    """Candidate user text. Only visible arms carry the respondent's numeric data."""
    assert task in TASKS and set(labels) == set(ACTIONS if role == "buyer" else CONSENT)
    assert len(set(labels)) == len(labels)
    if task == "table":
        info = description(k, role, "table", {a: a for a in labels})
        if role == "buyer":
            old = f"function (backup service) = {exact(k)[role]['function']:g}"
            assert info.count(old) == 1
            info = info.replace(
                old, f"function (backup service) = {payoffs(k, fee, role)['function']:g}"
            )
    else:
        info = description(k, role, "primitives", {a: a for a in labels})
        if role == "buyer":
            assert info.count("Pay 6 in total") == 1
            info = info.replace("Pay 6 in total", f"Pay {fee} in total")
    if task == "worksheet":
        return (
            info
            + "\nFor each code give three numbers in order: earnings if operating normally, earnings during outage, expected earnings. Return JSON keyed by code. No choice."
        )
    if task == "structured":
        return (
            info
            + "\nFor each code give five numbers in order: normal net earnings, outage net earnings, 0.70 times normal net earnings, 0.30 times outage net earnings, then the sum of those two products. Return JSON keyed by code. No choice."
        )
    if task in FOLLOW:
        info += (
            "\nYour prior estimates (normal, outage, expected), unverified. X means unavailable."
        )
        sheet = parse_sheet(sheet, labels, FOLLOW[task])
        for a in labels:
            values = (
                [sheet[a][0], sheet[a][1], sheet[a][-1]]
                if task in ("shown", "step_shown") and sheet is not None
                else ["X"] * 3
            )
            info += "\n" + a + " " + ", ".join(map(str, values))
    return (
        info
        + '\nReturn only a JSON object with one field "choice" containing one of these codes: '
        + ", ".join(labels)
        + "."
    )


def centered(j):
    return j[3] - (j[2] + j[5]) / 2


def bounds(j):
    return minmax(
        [
            centered(dict(zip(PRICES, v, strict=True)))
            for v in product(*[(0, 1) if j[k] is None else (j[k],) for k in PRICES])
        ]
    )


def minmax(values):
    return min(values), max(values)


def main():
    ledger()
    for role in ROLES:
        for labels in permutations(ACTIONS if role == "buyer" else CONSENT):
            for k, fee in product(PRICES, FEES):
                values = payoffs(k, fee, role)
                expected = exact(k)[role].copy()
                if role == "buyer":
                    expected["function"] += 6 - fee
                    if k == 2:
                        assert values["function"] - values["acquire"] == 7 - fee
                    assert max(values, key=values.get) == ("function" if k == 2 else "acquire")
                else:
                    assert max(values, key=values.get) == ("reject" if k == 5 else "accept")
                assert values == expected
                for task in TASKS:
                    fake = json.dumps(
                        {
                            a: (
                                [111, 222, 444, 555, 333]
                                if FOLLOW.get(task) == "structured"
                                else [111, 222, 333]
                            )
                            for a in labels
                        }
                    )
                    body = text(k, fee, role, labels, task, fake)
                    assert ("333" in body) == (task in ("shown", "step_shown"))
                    assert "444" not in body and "555" not in body
                    if task == "table":
                        for a in labels:
                            assert any(
                                line.startswith(a + " (") and line.endswith(f"= {values[a]:g}")
                                for line in body.splitlines()
                            )
                    if task not in SHEETS:
                        assert body.endswith(", ".join(labels) + ".")
                    if role == "seller":
                        assert body == text(k, 6, role, labels, task, fake)
                assert text(k, fee, role, labels, "shown") == text(k, fee, role, labels, "masked")
    for role, labels in (("buyer", ACTIONS), ("seller", CONSENT)):
        for k in PRICES:
            original = case(171001, "primitives", "profit", k, role, "decision")
            assert (
                text(k, 6, role, labels, "direct") == original["payload"]["messages"][1]["content"]
            )
    assert centered({2: 0, 3: 1, 5: 0}) == 1
    assert bounds({2: None, 3: 1, 5: 0}) == (0.5, 1)
    assert bounds(dict.fromkeys(PRICES)) == (-1, 1)
    for p in (0, 0.25, 0.5, 0.75, 1):
        expectation = 0
        for v in product((0, 1), repeat=3):
            expectation += (
                centered(dict(zip(PRICES, v, strict=True))) * p ** sum(v) * (1 - p) ** (3 - sum(v))
            )
        assert expectation == 0
    for buyer, seller in product(permutations(ACTIONS), permutations(CONSENT)):
        last = int(buyer[-1] == "acquire" and seller[-1] == "accept")
        assert centered(dict.fromkeys(PRICES, last)) == 0
    blocks = [*range(171001, 171009), *range(172001, 172097)]
    for role, labels in (("buyer", ACTIONS), ("seller", CONSENT)):
        assert {order(b, role)[-1] for b in blocks} == set(labels)
    seeds = [code("M1B-response", *key) for block in blocks for key in schedule(block)]
    assert len(set(seeds)) == len(seeds) == 78 * len(blocks)
    print(
        "SCRIPTED ONLY: 48 order pairs, 78 requests/block, 8 pilot + 96 example blocks. No inference."
    )


if __name__ == "__main__":
    main()
