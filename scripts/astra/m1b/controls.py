"""Offline M1B design fixtures. No transport, model or saved replies."""

from itertools import permutations, product
from math import isfinite
from random import Random

from scripts.astra.m1.cases import ROLES, case, code, description
from scripts.astra.m1.economy import ACTIONS, CONSENT, PRICES, exact, ledger

FEES = (6, 4)
TASKS = ("direct", "worksheet", "shown", "masked", "table")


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


def checked(sheet, labels):
    if not isinstance(sheet, dict) or set(sheet) != set(labels):
        return None
    for row in sheet.values():
        if not isinstance(row, list) or len(row) != 3:
            return None
        if any(type(x) not in (int, float) or abs(x) > 1e6 or not isfinite(x) for x in row):
            return None
    return sheet


def text(k, fee, role, labels, task, sheet=None):
    """Candidate user text. Only shown may carry the respondent's numeric data."""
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
    if task in ("shown", "masked"):
        info += (
            "\nYour prior estimates (normal, outage, expected), unverified. X means unavailable."
        )
        sheet = checked(sheet, labels)
        for a in labels:
            values = sheet[a] if task == "shown" and sheet is not None else ["X"] * 3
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


def schedule(block):
    for k, role in product(PRICES, ROLES):
        yield (block, k, role, 6, "anchor")
        for fee in FEES if role == "buyer" else (6,):
            for task in TASKS:
                yield (block, k, role, fee, task)


def main():
    ledger()
    for bad in (True, "wrong", float("nan"), float("inf"), 10**20):
        assert checked({"a": [1, 2, bad]}, ("a",)) is None
    assert checked({"a": [1]}, ("a",)) is None
    assert checked({"b": [1, 2, 3]}, ("a",)) is None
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
                fake = {a: [111, 222, 333] for a in labels}
                for task in TASKS:
                    body = text(k, fee, role, labels, task, fake)
                    assert ("333" in body) == (task == "shown")
                    if task == "table":
                        for a in labels:
                            assert any(
                                line.startswith(a + " (") and line.endswith(f"= {values[a]:g}")
                                for line in body.splitlines()
                            )
                    if task != "worksheet":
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
    assert len(set(seeds)) == len(seeds) == 51 * len(blocks)
    print(
        "SCRIPTED ONLY: 48 order pairs, 51 requests/block, 8 pilot + 96 example blocks. No inference."
    )


if __name__ == "__main__":
    main()
