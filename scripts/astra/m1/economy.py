"""Reconcile C8 with a second closed-form calculation in half units."""

import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRICES = (2, 3, 5)
ACTIONS = ("abandon", "protect", "function", "acquire")
CONSENT = ("accept", "reject")


def exact(price):
    if price not in PRICES:
        raise ValueError(price)
    margin = 12 - 4 - price
    # Expected deliveries from A are 3.5. B supplies three for certain.
    buyer = dict(
        zip(
            ACTIONS,
            (6.5 * margin, 8 * margin - 8, 8 * margin - 6, 8 * margin + 5 * (price - 1) - 8 - 4),
            strict=True,
        )
    )
    return {"buyer": buyer, "seller": {"reject": 3.5 * (price - 1), "accept": 8}}


def ledger():
    data = json.loads(subprocess.check_output(["node", str(HERE / "ledger.mjs")], timeout=20))
    if data["cases"] != {str(k): exact(k) for k in PRICES}:
        raise ValueError("C8 and independent calculation disagree")
    digest = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return data["cases"], digest


if __name__ == "__main__":
    cases, digest = ledger()
    print(
        json.dumps(
            {"evidence": "SCRIPTED BENCHMARK", "ledger_sha256": digest, "cases": cases}, indent=2
        )
    )
