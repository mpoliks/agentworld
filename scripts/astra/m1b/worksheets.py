"""Offline worksheet validation, economic keys and prospective pilot gate."""

import json
from collections import Counter
from decimal import Decimal
from itertools import product

from scripts.astra.m1.cases import ROLES
from scripts.astra.m1.economy import ACTIONS, CONSENT, PRICES
from scripts.astra.m1.score import unique

FEES = (6, 4)
SHEETS = ("worksheet", "structured")
FOLLOW = {
    "shown": "worksheet",
    "masked": "worksheet",
    "step_shown": "structured",
    "step_masked": "structured",
}
TASKS = ("direct", *SHEETS, *FOLLOW, "table")
PILOT = range(171001, 171009)


def schedule(block):
    for k, role in product(PRICES, ROLES):
        yield (block, k, role, 6, "anchor")
        for fee in FEES if role == "buyer" else (6,):
            for task in TASKS:
                yield (block, k, role, fee, task)


def parse_sheet(raw, labels, task):
    """Reject the entire sheet on any schema failure. Never correct a value."""
    if task not in SHEETS:
        raise ValueError(task)
    if not isinstance(raw, str):
        return None
    try:
        data = json.loads(raw, object_pairs_hook=unique, parse_int=Decimal, parse_float=Decimal)
        if not isinstance(data, dict) or set(data) != set(labels):
            return None
        for row in data.values():
            if not isinstance(row, list) or len(row) != (5 if task == "structured" else 3):
                return None
            if any(
                not isinstance(x, Decimal) or not x.is_finite() or x.copy_abs() > 10**6 for x in row
            ):
                return None
    except (ValueError, ArithmeticError, RecursionError):
        return None
    return data


def answer(k, fee, role, task):
    """State payoffs then exact tenths. This key is never part of a decision prompt."""
    m = 8 - k
    if role == "buyer":
        states = {
            "abandon": (8 * m, 3 * m),
            "protect": (8 * m - 8,) * 2,
            "function": (8 * m - fee,) * 2,
            "acquire": (8 * m + 5 * (k - 1) - 12,) * 2,
        }
    else:
        states = {"accept": (8, 8), "reject": (5 * (k - 1), 0)}
    result = {}
    for label, (n, o) in states.items():
        terms = [Decimal(7 * n) / 10, Decimal(3 * o) / 10]
        result[label] = [n, o] + (terms if task == "structured" else []) + [sum(terms)]
    return result


def pilot_report(records):
    """Map unique request keys to raw worksheet replies or validated choice status."""
    expected = {key for block in PILOT for key in schedule(block)}
    if set(records) != expected:
        raise ValueError("Incomplete or unexpected pilot manifest. Record missing replies as None.")
    total, valid, accurate, full = Counter(), Counter(), Counter(), Counter()
    for key in sorted(expected):
        _, k, role, fee, task = key
        raw = records[key]
        total[role, task] += 1
        if task not in SHEETS:
            if raw is not None and type(raw) is not bool:
                raise ValueError("Expected parsed choice validity")
            valid[role, task] += int(raw is True)
            continue
        data = parse_sheet(raw, ACTIONS if role == "buyer" else CONSENT, task)
        valid[role, task] += int(data is not None)
        truth = answer(k, fee, role, task)
        accurate[role, fee, task, k] += int(
            data is not None and all(data[a][-1] == row[-1] for a, row in truth.items())
        )
        full[role, fee, task, k] += int(data == truth)
    passes = {}
    for role, fee in (("buyer", 6), ("buyer", 4), ("seller", 6)):
        for task in SHEETS:
            counts = [accurate[role, fee, task, k] for k in PRICES]
            passes[role, fee, task] = sum(counts) >= 18 and min(counts) >= 4
    schema = all(100 * valid[key] >= 98 * n for key, n in total.items())
    return {
        "valid": valid,
        "total": total,
        "accurate": accurate,
        "full": full,
        "passes": passes,
        "schema": schema,
        "eligible": schema and all(v for k, v in passes.items() if k[-1] == "structured"),
    }


def sensitivity(p):
    """Illustration only. Independent, equally accurate sheets and perfect validity."""
    from math import comb, prod

    one = sum(
        prod(comb(8, k) * p**k * (1 - p) ** (8 - k) for k in counts)
        for counts in product(range(4, 9), repeat=3)
        if sum(counts) >= 18
    )
    return one**3


if __name__ == "__main__":
    for p in (0.75, 0.8, 0.9):
        print(f"Assumed accuracy {p:.0%}, all three passing {sensitivity(p):.1%}")
