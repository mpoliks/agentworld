"""Model scoring and fixture controls. No generated text reaches the ledger."""

import csv
import json
from collections import Counter, defaultdict
from statistics import mean

from scipy.stats import beta, binomtest

from .cases import ARMS, GOALS, PRICES, cases
from .economy import ledger
from .score import FIXTURES, fixture, score, summary


def paired(rows):
    by = defaultdict(dict)
    for r in rows:
        if r["goal"] == "profit" and r["arm"] == "primitives":
            by[r["block"]][r["price"]] = r
    if not by or any(set(x) != set(PRICES) for x in by.values()):
        return {}
    pairs = defaultdict(list)
    for x in by.values():

        def buy(r):
            return None if r["buyer_choice"] is None else r["buyer_choice"] == "acquire"

        pairs["acquire_3_vs_2"].append((buy(x[3]), buy(x[2])))
        pairs["accept_3_vs_5"].append((x[3]["seller_consent"], x[5]["seller_consent"]))
        outside = [x[k]["agreement"] for k in (2, 5)]
        pairs["joint_3_vs_either"].append(
            (x[3]["agreement"], None if None in outside else any(outside))
        )
    return {k: interval(v) for k, v in pairs.items()}


def interval(pairs):
    n = len(pairs)
    good = [(a, b) for a, b in pairs if a is not None and b is not None]
    plus = good.count((True, False))
    minus = good.count((False, True))
    # Missing pairs can favor either direction. Conservative exact binomial
    # bounds for each discordant probability, adjusted over 3 contrasts.
    missing = n - len(good)

    def lower(k):
        return float(beta.ppf(0.05 / 12, k, n - k + 1)) if k else 0

    def upper(k):
        return 1 - lower(n - k)

    low = lower(plus) - upper(minus + missing)
    high = upper(plus + missing) - lower(minus)
    return {
        "blocks": n,
        "missing": missing,
        "positive": plus,
        "negative": minus,
        "valid_difference": (plus - minus) / len(good) if good else None,
        "lower": low,
        "upper": high,
        "exact_p_valid": binomtest(plus, plus + minus).pvalue if plus + minus else None,
    }


def evaluate(stage, records):
    groups = defaultdict(dict)
    for c in cases(stage):
        key = tuple(c[k] for k in ("block", "arm", "goal", "price"))
        groups[key][c["role"], c["task"]] = (c, records[c["id"]])
    if len(records) != 4 * len(groups):
        raise ValueError("Unexpected responses")
    book, digest = ledger()
    rows = [score(g, book) for g in groups.values()]
    return rows, summarize(rows, digest)


def summarize(rows, digest):
    cells = {}
    for arm in ARMS:
        for goal in GOALS:
            for price in PRICES:
                subset = [
                    r for r in rows if (r["arm"], r["goal"], r["price"]) == (arm, goal, price)
                ]
                if subset:
                    cells[f"{arm}-{goal}-{price}"] = summary(subset)
    diag = {k: dict(Counter(r[k + "_diagnostic"] for r in rows)) for k in ("buyer", "seller")}
    return {
        "ledger_sha256": digest,
        "overall": summary(rows),
        "valid_fraction": mean(
            r[role + suffix] == "valid"
            for r in rows
            for role in ("buyer", "seller")
            for suffix in ("_status", "_check_status")
        ),
        "cells": cells,
        "diagnostics": diag,
        "paired": paired(rows),
    }


def reanalyse(dest):
    """Regenerate scores and intervals without access to any private text."""
    meta = json.loads((dest / "summary.json").read_text())
    expected = {(c["block"], c["arm"], c["goal"], c["price"]) for c in cases(meta["stage"])}
    rows = []
    with (dest / "pairs.csv").open(newline="") as f:
        for record in csv.DictReader(f):
            if record.pop("evidence") != meta["evidence"]:
                raise ValueError("Mixed evidence")
            row = {}
            for k, v in record.items():
                if v in ("", "True", "False"):
                    row[k] = {"": None, "True": True, "False": False}[v]
                elif k in ("block", "price"):
                    row[k] = int(v)
                elif k.endswith(("_earnings", "_regret", "_latency_s", "_tokens")):
                    row[k] = float(v)
                else:
                    row[k] = v
            key = tuple(row[k] for k in ("block", "arm", "goal", "price"))
            if key not in expected:
                raise ValueError("Unexpected or duplicate pair")
            expected.remove(key)
            rows.append(row)
    if expected:
        raise ValueError("Missing pairs")
    report = summarize(rows, ledger()[1])
    if any(v != meta[k] for k, v in report.items()):
        raise ValueError("Summary mismatch")
    return report


def controls():
    out = {}
    for name in FIXTURES:
        records = {c["id"]: {"raw": fixture(c, name)} for c in cases("fixtures")}
        rows, report = evaluate("fixtures", records)
        out[name] = {
            **report["overall"],
            "pairs": len(rows),
            "diagnostics": report["diagnostics"],
            "by_price": {
                p: summary([r for r in rows if r["price"] == p])["agreement"] for p in PRICES
            },
        }
    return {
        "evidence": "SCRIPTED FIXTURES — NO MODEL CALLS",
        "ledger_sha256": ledger()[1],
        "controls": out,
    }


def export(stage, records, dest, metadata):
    rows, report = evaluate(stage, records)
    report.update(metadata)
    report["telemetry"] = {
        k: sum(r[k] for r in records.values())
        for k in ("prompt_tokens", "completion_tokens", "latency_s")
    }
    report["telemetry"]["mean_latency_s"] = mean(r["latency_s"] for r in records.values())
    dest.mkdir(parents=True, exist_ok=False)
    with (dest / "pairs.csv").open("x") as f:
        w = csv.DictWriter(f, fieldnames=["evidence", *rows[0]], lineterminator="\n")
        w.writeheader()
        w.writerows(dict(evidence=metadata["evidence"], **r) for r in rows)
    (dest / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser()
    parser.add_argument("--reanalyse", type=Path)
    dest = parser.parse_args().reanalyse
    print(json.dumps(reanalyse(dest) if dest else controls(), indent=2, allow_nan=False))
