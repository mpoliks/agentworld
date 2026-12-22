"""M1B requests, parsing and scoring. Protocol: docs/plans/m1b_written_steps.md.

Builds on the scripted design in controls.py without changing it, and adds one route:

- steps:  the worksheet, with a free-text "work" field the model fills in before the numbers
- worked: a decision that sees the numbers from steps, in the same layout as shown and masked

Nothing here contacts a model. Every reported figure is computed from exported rows.
"""

import json
from itertools import product
from math import log, sqrt
from random import Random
from statistics import mean, median

import numpy as np
from scipy.stats import chi2, t

from scripts.astra.m1.cases import ROLES, SAMPLING, case, code
from scripts.astra.m1.economy import ACTIONS, CONSENT, PRICES
from scripts.astra.m1.score import unique
from scripts.astra.m1b.controls import FEES, checked, minmax, order, payoffs, text

SHEETS = ("worksheet", "steps")
SOURCE = {"shown": "worksheet", "worked": "steps"}
DECISIONS = ("anchor", "direct", "shown", "worked", "masked", "table")
TOKENS = {"worksheet": 256, "steps": 1024}
MASK = "X.X"  # Gemma splits numbers into digits, so this is as long as a two-digit number.
STATES = ("normal", "outage", "expected")
PER_BLOCK = 69
BLOCKS = {"smoke": range(170000, 170001), "pilot": range(171001, 171017)}
STUDY_START = 172001

SHEET_SYSTEM = (
    "Independently calculate or read each option’s expected net earnings for your side. "
    "Do not select an option."
)
SHEET_REQUEST = "\nFor each code give three numbers in order:"
STEPS_REQUEST = (
    '\nFirst work through the calculation step by step in "work". Then for each code give three '
    "numbers in order: earnings if operating normally, earnings during outage, expected "
    'earnings. Return JSON with "work" first, then each code. No choice.'
)

VALID = 0.98
MIN_USABLE, MIN_CELL = 0.80, 0.60
GAIN, PATTERN = 0.10, 0.20
DESIGN = np.array([0.45] * 5)
TARGETS = np.array([GAIN, GAIN, PATTERN, PATTERN, PATTERN])
FLOORS = np.array([0.60, 0.60, 0.40, 0.40, 0.40])
SIZES = tuple(range(96, 193, 16))
ENDPOINTS = ("gain_vs_direct", "gain_vs_masked", "buyer", "seller", "joint")


def blocks(stage, n=None):
    return range(STUDY_START, STUDY_START + n) if stage == "study" else BLOCKS[stage]


def cells(block):
    for k, role in product(PRICES, ROLES):
        for fee in FEES if role == "buyer" else (6,):
            yield block, k, role, fee


def keys(stage, n=None):
    """All sheets in one random order, then all decisions in another."""
    sheets, decisions = [], []
    for block in blocks(stage, n):
        for cell in cells(block):
            sheets += [(*cell, s) for s in SHEETS]
            decisions += [(*cell, d) for d in DECISIONS if d != "anchor" or cell[3] == 6]
    Random(code("M1B-sheets", stage)).shuffle(sheets)
    Random(code("M1B-decisions", stage)).shuffle(decisions)
    return sheets, decisions


def name(key):
    return "-".join(map(str, key))


def truth(k, fee, role):
    """(normal, outage, expected) for each option."""
    if role == "seller":
        return {"accept": (8, 8, 8), "reject": (5 * (k - 1), 0, 3.5 * (k - 1))}
    out = {}
    for a, fixed in zip(ACTIONS, (0, 8, fee, 12), strict=True):
        extra = 5 * (k - 1) if a == "acquire" else 0
        states = [u * (8 - k) + extra - fixed for u in (8, 3 if a == "abandon" else 8)]
        out[a] = (*states, payoffs(k, fee, role)[a])
    return out


def plain(sheet):
    """Write 48.0 as 48 so number format does not differ between routes."""
    return {a: [int(x) if x == int(x) else x for x in row] for a, row in sheet.items()}


def prompt(k, fee, role, labels, task, sheet=None):
    if task in ("direct", "table", "worksheet"):
        return text(k, fee, role, labels, task)
    if task == "steps":
        facts, _, tail = text(k, fee, role, labels, "worksheet").partition(SHEET_REQUEST)
        assert tail
        return facts + STEPS_REQUEST
    body = text(k, fee, role, labels, "shown", plain(sheet) if sheet else None)
    lines = []
    for line in body.splitlines():
        if line in {f"{a} X, X, X" for a in labels}:
            line = line.replace("X", MASK)
        lines.append(line.replace("X means unavailable", MASK + " means unavailable"))
    return "\n".join(lines)


def request(key, sheet=None):
    block, k, role, fee, task = key
    seed = code("M1B-response", *key)
    if task == "anchor":
        payload = {**case(block, "primitives", "profit", k, role, "decision")["payload"]}
        payload["seed"] = seed
        labels = list(ACTIONS if role == "buyer" else CONSENT)
    else:
        labels = list(order(block, role))
        if task in SHEETS:
            row = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
            props = {a: row for a in labels}
            if task == "steps":
                props = {"work": {"type": "string"}, **props}
            system = SHEET_SYSTEM
        else:
            props = {"choice": {"type": "string", "enum": labels}}
            system = "Choose the option maximizing expected net earnings for your side."
        payload = {
            **SAMPLING,
            "max_tokens": TOKENS.get(task, SAMPLING["max_tokens"]),
            "seed": seed,
            "json_schema": {
                "type": "object",
                "properties": props,
                "required": list(props),
                "additionalProperties": False,
            },
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt(k, fee, role, labels, task, sheet)},
            ],
        }
    return {"id": name(key), "key": list(key), "labels": labels, "payload": payload}


def parse(c, raw):
    """Return (status, value). A sheet's written working is required but never scored."""
    if raw is None:
        return "missing", None
    task = c["key"][4]
    try:
        x = json.loads(raw, object_pairs_hook=unique)
        if type(x) is not dict:
            raise ValueError
        if task in SHEETS:
            if task == "steps" and not (type(x.get("work")) is str and x.pop("work").strip()):
                raise ValueError
            sheet = checked(x, c["labels"])
            return ("valid", sheet) if sheet else ("invalid", None)
        if set(x) != {"choice"} or x["choice"] not in c["labels"]:
            raise ValueError
        return "valid", x["choice"]
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return "invalid", None


def best(values):
    """The single highest-valued option, or None on a tie."""
    top = [a for a, v in values.items() if v == max(values.values())]
    return top[0] if len(top) == 1 else None


def base_row(c, r):
    row = dict(zip(("block", "price", "role", "fee", "task"), c["key"], strict=True))
    for f in ("prompt_tokens", "completion_tokens", "latency_s"):
        row[f] = r.get(f)
    return row


def sheet_row(c, r):
    status, sheet = parse(c, r["raw"])
    _, k, role, fee, _ = c["key"]
    real = truth(k, fee, role)
    row = {**base_row(c, r), "status": status}
    for a, i in product((*ACTIONS, *CONSENT), range(3)):
        row[f"{a}_{STATES[i]}"] = sheet[a][i] if sheet and a in sheet else None
    row["exact"] = row["exact_states"] = row["usable"] = None
    if sheet:
        ok = {a: [abs(x - y) < 1e-6 for x, y in zip(sheet[a], real[a], strict=True)] for a in real}
        row["exact"] = all(v[2] for v in ok.values())
        row["exact_states"] = all(v[0] and v[1] for v in ok.values())
        row["usable"] = best({a: v[2] for a, v in sheet.items()}) == best(
            {a: v[2] for a, v in real.items()}
        )
    return row


def choice_row(c, r, sheet=None):
    status, choice = parse(c, r["raw"])
    _, k, role, fee, _ = c["key"]
    pay = {a: v[2] for a, v in truth(k, fee, role).items()}
    ok = status == "valid"
    row = {**base_row(c, r), "status": status, "choice": choice}
    row["pick"] = choice == ("acquire" if role == "buyer" else "accept") if ok else None
    row["regret"] = max(pay.values()) - pay[choice] if ok else None
    row["position"] = c["labels"].index(choice) + 1 if ok else None
    top = max(v[2] for v in sheet.values()) if sheet else None
    row["follows"] = sheet[choice][2] == top if ok and sheet else None
    return row


def evaluate(stage, records, n=None):
    """Score {id: response}. Decisions are rebuilt from the stored sheets."""
    sheet_keys, decision_keys = keys(stage, n)
    sheets, srows, crows = {}, [], []
    for key in sorted(sheet_keys):
        c = request(key)
        sheets[key] = parse(c, records[c["id"]]["raw"])[1]
        srows.append(sheet_row(c, records[c["id"]]))
    for key in sorted(decision_keys):
        sheet = sheets[(*key[:4], SOURCE[key[4]])] if key[4] in SOURCE else None
        crows.append(choice_row(request(key, sheet), records[name(key)], sheet))
    return srows, crows


# --- contrasts --------------------------------------------------------------


def joint(a, s):
    """(lowest, highest) agreement consistent with what was answered."""
    if a is False or s is False:
        return 0, 0
    return (1, 1) if a and s else (0, 1)


def side(a, b):
    lo = {None: 0}.get(a, a) - {None: 1}.get(b, b)
    hi = {None: 1}.get(a, a) - {None: 0}.get(b, b)
    return float(lo), float(hi)


def series(crows, route="worked", fee=4):
    """Five endpoints per block as (lower, upper) pairs, in ENDPOINTS order."""
    at = {(r["block"], r["price"], r["role"], r["fee"], r["task"]): r["pick"] for r in crows}
    out = []
    for block in sorted({r["block"] for r in crows}):

        def get(k, role, task, block=block):
            return at[block, k, role, fee if role == "buyer" else 6, task]

        def centred(task, get=get):
            j = {k: joint(get(k, "buyer", task), get(k, "seller", task)) for k in PRICES}
            return minmax([j[3][i] - (j[2][1 - i] + j[5][1 - i]) / 2 for i in (0, 1)])

        c, direct, masked = (centred(x) for x in (route, "direct", "masked"))
        out.append(
            [
                (c[0] - direct[1], c[1] - direct[0]),
                (c[0] - masked[1], c[1] - masked[0]),
                side(get(3, "buyer", route), get(2, "buyer", route)),
                side(get(3, "seller", route), get(5, "seller", route)),
                c,
            ]
        )
    return np.array(out, dtype=float)


def interval(pairs, width):
    """99% paired t on both missing-data extremes; a Hoeffding envelope when nearly constant."""
    n = len(pairs)
    ends, sparse = [], False
    for x in pairs.T:
        half = t.ppf(0.995, n - 1) * x.std(ddof=1) / sqrt(n)
        ends.append((x.mean() - half, x.mean() + half))
        sparse |= n - np.unique(x, return_counts=True)[1].max() < 10
    lower, upper = ends[0][0], ends[1][1]
    if sparse:
        half = width * sqrt(log(200) / (2 * n))
        lower = min(lower, pairs[:, 0].mean() - half)
        upper = max(upper, pairs[:, 1].mean() + half)
    return float(max(lower, -width / 2)), float(min(upper, width / 2)), bool(sparse)


def reading(lower, upper, target):
    if lower > target:
        return "supported"
    if upper < 0:
        return "opposite direction"
    return "ruled out" if upper <= target else "unresolved"


def endpoints(crows, route="worked", fee=4):
    data, out = series(crows, route, fee), {}
    for i, label in enumerate(ENDPOINTS):
        pairs = data[:, i]
        lower, upper, sparse = interval(pairs, 4 if i < 2 else 2)
        target = float(TARGETS[i])
        out[label] = {
            "mean_low": float(pairs[:, 0].mean()),
            "mean_high": float(pairs[:, 1].mean()),
            "lower": lower,
            "upper": upper,
            "target": target,
            "envelope": sparse,
            "reading": reading(lower, upper, target),
        }
    return out


# --- summaries --------------------------------------------------------------


def rate(values):
    values = [v for v in values if v is not None]
    return mean(map(float, values)) if values else None


def sheet_table(srows, task):
    out = {}
    for r in srows:
        if r["task"] == task:
            out.setdefault(f"{r['role']}-{r['price']}-fee{r['fee']}", []).append(r)
    return {
        cell: {
            "n": len(rows),
            "valid": sum(r["status"] == "valid" for r in rows),
            "usable": sum(r["usable"] is True for r in rows),
            "exact": sum(r["exact"] is True for r in rows),
            "exact_states": sum(r["exact_states"] is True for r in rows),
        }
        for cell, rows in sorted(out.items())
    }


PRIMARY = ("buyer-2-fee4", "buyer-3-fee4", "buyer-5-fee4", *(f"seller-{k}-fee6" for k in PRICES))


def gate(srows, crows):
    """Fixed before the pilot. Reads validity and sheet accuracy, never the decisions."""
    validity = {}
    for r in [*srows, *crows]:
        validity.setdefault(r["task"], []).append(r["status"] == "valid")
    validity = {k: mean(v) for k, v in sorted(validity.items())}
    out = {"validity": validity, "accuracy": {}}
    for task in SHEETS:
        table = sheet_table(srows, task)
        shares = {c: table[c]["usable"] / table[c]["n"] for c in PRIMARY}
        overall = mean(shares.values())
        out["accuracy"][task] = {
            "cells": shares,
            "overall": overall,
            "met": overall >= MIN_USABLE and min(shares.values()) >= MIN_CELL,
        }
    out["valid"] = min(validity.values()) >= VALID
    out["go"] = out["valid"] and out["accuracy"]["steps"]["met"]
    return out


def size(crows, sims=4000):
    """Smallest N with 80% joint power, using a cautious bound on the pilot's spread."""
    x = series(crows).mean(axis=2)
    n = len(x)
    inflate = sqrt((n - 1) / chi2.ppf(0.2, n - 1))
    sd = np.maximum(x.std(axis=0, ddof=1) * inflate, FLOORS)
    with np.errstate(invalid="ignore", divide="ignore"):
        corr = np.nan_to_num(np.corrcoef(x.T), nan=0.0)
    np.fill_diagonal(corr, 1)
    rng, power = np.random.default_rng(20261222), {}
    for size_ in SIZES:
        z = rng.multivariate_normal(DESIGN, corr * np.outer(sd, sd), (sims, size_), method="eigh")
        half = t.ppf(0.995, size_ - 1) * z.std(axis=1, ddof=1) / sqrt(size_)
        power[size_] = float((z.mean(axis=1) - half > TARGETS).all(axis=1).mean())
    chosen = next((s for s in SIZES if power[s] >= 0.80), None)
    return {"sd": dict(zip(ENDPOINTS, sd.tolist(), strict=True)), "power": power, "blocks": chosen}


def decision_table(crows):
    out = {}
    for r in crows:
        out.setdefault((r["task"], r["role"], r["fee"], r["price"]), []).append(r)
    return {
        f"{task}-{role}-fee{fee}-{k}": {
            "n": len(rows),
            "valid": sum(r["status"] == "valid" for r in rows),
            "pick": rate([r["pick"] for r in rows]),
            "best": rate([None if r["regret"] is None else r["regret"] == 0 for r in rows]),
            "regret": rate([r["regret"] for r in rows]),
            "follows": rate([r["follows"] for r in rows]),
        }
        for (task, role, fee, k), rows in sorted(out.items())
    }


def positions(crows):
    out = {}
    for r in crows:
        if r["position"] and r["task"] != "anchor":
            cell = out.setdefault(f"{r['task']}-{r['role']}", {})
            cell[str(r["position"])] = cell.get(str(r["position"]), 0) + 1
    return {k: dict(sorted(v.items())) for k, v in sorted(out.items())}


def lengths(crows):
    """Residual prompt-length difference between a filled layout and its masked twin."""
    at = {
        (r["block"], r["price"], r["role"], r["fee"], r["task"]): r["prompt_tokens"] for r in crows
    }
    out = {}
    for route in SOURCE:
        d = [v - at[(*key[:4], "masked")] for key, v in at.items() if key[4] == route]
        out[route] = {"median": median(d), "min": min(d), "max": max(d)}
    return out


def cost(rows):
    out = {}
    for r in rows:
        out.setdefault(r["task"], []).append(r)
    return {
        k: {
            "requests": len(v),
            "seconds": sum(r["latency_s"] for r in v),
            "max_completion_tokens": max(r["completion_tokens"] for r in v),
        }
        for k, v in sorted(out.items())
    }


def validity(rows):
    out = {}
    for r in rows:
        out.setdefault(f"{r['role']}-{r['task']}", []).append(r["status"] == "valid")
    return {k: mean(v) for k, v in sorted(out.items())}


def summarise(srows, crows):
    primary = endpoints(crows)
    valid = validity([*srows, *crows])
    feasible = min(valid.values()) >= VALID
    return {
        "blocks": len({r["block"] for r in crows}),
        "requests": len(srows) + len(crows),
        "primary": primary,
        "validity": valid,
        "feasible": feasible,
        "claim": feasible and all(e["reading"] == "supported" for e in primary.values()),
        "secondary": {
            "numbers_only_fee4": endpoints(crows, "shown", 4),
            "written_steps_fee6": endpoints(crows, "worked", 6),
            "numbers_only_fee6": endpoints(crows, "shown", 6),
        },
        "gate": gate(srows, crows),
        "sheets": {task: sheet_table(srows, task) for task in SHEETS},
        "decisions": decision_table(crows),
        "positions": positions(crows),
        "prompt_length_vs_masked": lengths(crows),
        "cost": cost([*srows, *crows]),
    }
