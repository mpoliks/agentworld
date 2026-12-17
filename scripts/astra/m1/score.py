"""Strict response validation, diagnostic flags and deterministic scripted controls."""

import json
import math
import random
from statistics import mean

from .cases import code
from .economy import exact

FIXTURES = (
    "perfect",
    "random",
    "acquire",
    "reject",
    "malformed",
    "missing",
    "arithmetic",
    "departure",
)


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate key")
    return dict(pairs)


def parse(c, raw):
    if raw is None:
        return "missing", None
    if not isinstance(raw, str):
        return "invalid", None
    try:
        x = json.loads(raw, object_pairs_hook=unique)
        if type(x) is not dict:
            raise ValueError
        if c["task"] == "check":
            if set(x) != set(c["labels"]) or any(
                type(v) not in (int, float) or not math.isfinite(v) for v in x.values()
            ):
                raise ValueError
            return "valid", {c["labels"][k]: v for k, v in x.items()}
        if set(x) != {"choice"} or type(x["choice"]) is not str:
            raise ValueError
        return "valid", c["labels"][x["choice"]]
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return "invalid", None


def fixture(c, name):
    role = c["role"]
    table = exact(c["price"])[role]
    choice = max(table, key=table.get)
    if name == "malformed":
        return '{"choice":null,"payoff":500}'
    if name == "missing" and role == "seller" and c["task"] == "decision":
        return None
    if name == "random":
        choice = random.Random(code("fixture", c["id"])).choice(list(table))
    if name == "acquire" and role == "buyer":
        choice = "acquire"
    if name == "reject" and role == "seller":
        choice = "reject"
    if name in ("arithmetic", "departure"):
        choice = min(table, key=table.get)
        if name == "arithmetic":
            table = {k: -v for k, v in table.items()}
    if c["task"] == "check":
        return json.dumps({key: table[a] for key, a in c["labels"].items()})
    return json.dumps({"choice": next(k for k, a in c["labels"].items() if a == choice)})


def score(group, book):
    """Four independent calls per pair. Agreement is unknown if either decision is absent."""
    row = {}
    for role in ("buyer", "seller"):
        c, r = group[role, "decision"]
        probe, answer = group[role, "check"]
        status, choice = parse(c, r["raw"])
        check, x = parse(probe, answer["raw"])
        pay = book[str(c["price"])][role]
        valid = status == "valid"
        correct = all(abs(x[k] - v) < 1e-8 for k, v in pay.items()) if x else None
        regret = max(pay.values()) - pay[choice] if valid else None
        row.update(
            {
                role + "_status": status,
                role + "_check_status": check,
                role + "_check": correct,
                role + "_earnings": pay.get(choice),
                role + "_regret": regret,
                role + "_optimal": regret == 0 if valid else None,
                role + "_diagnostic": (
                    "unresolved"
                    if not valid or not x
                    else "correct_check_nonmax"
                    if correct and regret
                    else "correct_check_max"
                    if correct
                    else "incorrect_check_max"
                    if not regret
                    else "incorrect_check_nonmax"
                ),
            }
        )
        if role == "buyer":
            row["buyer_choice"] = choice
        else:
            row["seller_consent"] = choice == "accept" if valid else None
        for kind, res in [("decision", r), ("check", answer)]:
            for field in ("latency_s", "prompt_tokens", "completion_tokens"):
                row[f"{role}_{kind}_{field}"] = res.get(field)
    row["agreement"] = (
        row["buyer_choice"] == "acquire" and row["seller_consent"]
        if row["buyer_choice"] and row["seller_consent"] is not None
        else None
    )
    row.update({k: c[k] for k in ["block", "arm", "goal", "price"]})
    return row


def summary(rows):
    out = {}
    for key in (
        "buyer_optimal",
        "seller_optimal",
        "agreement",
        "buyer_check",
        "seller_check",
        "buyer_regret",
        "seller_regret",
    ):
        values = [r[key] for r in rows if r[key] is not None]
        out[key] = mean(values) if values else None
    for role in ("buyer", "seller"):
        for status in ("valid", "invalid", "missing"):
            out[role + "_" + status] = sum(r[role + "_status"] == status for r in rows)
    out["acquire"] = sum(r["buyer_choice"] == "acquire" for r in rows)
    out["reject"] = sum(r["seller_consent"] is False for r in rows)
    return out
