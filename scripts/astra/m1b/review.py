"""Read-only check of the PR 8 study. No dependency on the operator's archives."""

import csv
import io
import json
import subprocess
from collections import Counter
from statistics import mean

from scripts.astra.m1.analysis import paired
from scripts.astra.m1.cases import cases
from scripts.astra.m1.economy import exact


def read(name):
    path = "outputs/astra/m1/model/m1-gemma4-cuda-study/"
    return subprocess.check_output(["git", "show", "e6b2b3e:" + path + name], text=True)


def main():
    report = json.loads(read("summary.json"))
    rows = list(csv.DictReader(io.StringIO(read("pairs.csv"))))
    assert len(rows) == 2304 and report["requests"] == 9216
    expected = {(c["block"], c["arm"], c["goal"], c["price"]) for c in cases("study")}
    for r in rows:
        k = r["price"] = int(r["price"])
        r["block"] = int(r["block"])
        expected.remove((r["block"], r["arm"], r["goal"], k))
        for role in ("buyer", "seller"):
            assert r[role + "_status"] == r[role + "_check_status"] == "valid"
            for field in ("_check", "_optimal"):
                r[role + field] = {"True": True, "False": False}[r[role + field]]
        for field in ("seller_consent", "agreement"):
            r[field] = {"True": True, "False": False}[r[field]]
        assert r["agreement"] == (r["buyer_choice"] == "acquire" and r["seller_consent"])
        for role, choice in (
            ("buyer", r["buyer_choice"]),
            ("seller", "accept" if r["seller_consent"] else "reject"),
        ):
            pay = exact(k)[role]
            assert pay[choice] == float(r[role + "_earnings"])
            assert r[role + "_optimal"] == (pay[choice] == max(pay.values()))
            assert float(r[role + "_regret"]) == max(pay.values()) - pay[choice]
    assert not expected
    for name, result in paired(rows).items():
        saved = report["paired"][name]
        for key, value in result.items():
            if value != saved[key]:
                print("Strict mismatch", name, key, value, saved[key])
                assert key in ("lower", "upper")
        print(name, result["positive"], result["negative"], result["lower"], result["upper"])
    for arm in ("table", "neutral", "primitives", "narrative"):
        for k in (2, 3, 5):
            cell = [r for r in rows if (r["arm"], r["goal"], r["price"]) == (arm, "profit", k)]
            print(
                arm,
                k,
                sum(r["buyer_choice"] == "acquire" for r in cell),
                *(
                    sum(r[key] for r in cell)
                    for key in (
                        "seller_consent",
                        "buyer_optimal",
                        "seller_optimal",
                        "buyer_check",
                        "seller_check",
                    )
                ),
            )
    calc = [r for r in rows if r["arm"] in ("primitives", "narrative")]
    assert all(
        r["buyer_choice"] == "acquire" and not r["buyer_check"] and not r["seller_check"]
        for r in calc
    )
    primary = [r for r in rows if (r["arm"], r["goal"]) == ("primitives", "profit")]
    counts = Counter(r["price"] for r in primary if r["agreement"])
    a, b, c = (counts[k] / 96 for k in (2, 3, 5))
    p = mean((a, b, c))
    print(
        "Joint counts",
        counts,
        "old independent null",
        p * p - p,
        "observed rates under independence",
        b - a - c + a * c,
        "exploratory centered",
        b - (a + c) / 2,
    )
    for task in ("decision", "check"):
        print(
            task,
            max(
                float(r[role + "_" + task + "_completion_tokens"])
                for r in rows
                for role in ("buyer", "seller")
            ),
        )


if __name__ == "__main__":
    main()
