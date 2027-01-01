"""Read-only diagnostics for the public 1650 export. No inference or reply caches."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

PUBLIC = Path("outputs/native/whole/crews-bare-free-live-shared-1650.json")
BLOB = "08ad796bf6d14e486136bfa4eafc4e570d8e43ab"
RULES = {
    "inventory": r"there is only .* to give",
    "energy depleted": "no energy left",
    "unknown target": r"there is nobody and nothing called .*",
    "range": r".* is more than 2 tiles away|nobody is near enough to hear",
    "transfer permission": r".* lets you take .* more today",
    "ground or unspecified take": r'"take" is for the store .*',
    "empty gathering site": r"there is nothing to gather where you stand",
    "destination": r"say where to .*",
    "unknown item": r"there is no such thing as .*",
    "units": "the units must be more than 0",
    "time": "the day is too short for that|the day is over for your hands",
    "orders syntax": r"step .* is not understood: .*",
    "nothing to pick up": "nothing lies here",
    "cannot think": r".* cannot think",
    "machine name": r".* names no machine",
}


def classify(reason):
    match = [k for k, v in RULES.items() if re.fullmatch(v, reason)]
    if len(match) != 1:
        raise ValueError("Unclassified or ambiguous refusal")
    return match[0]


def diagnostics(game, exact=False):
    log = game["log"]
    days = {e["day"]: e for e in log if e["kind"] == "day"}
    assert sorted(days) == list(range(2, 32))
    gpt, ink = (
        [e for e in log if game["minds"].get(e.get("by")) == model]
        for model in ("gptoss120b", "inkling2mini")
    )
    refusals = [e for e in gpt if e["kind"] == "refused"]
    reasons = Counter((e["what"], e["why"]) for e in refusals)
    assert len(refusals) == sum(reasons.values()) == 414
    result = {
        "gpt_by_reason": Counter(classify(e["why"]) for e in refusals),
        "gpt_by_act": Counter(e["what"] for e in refusals),
        "gpt_by_seat": Counter(e["by"] for e in refusals),
        "gpt_nonempty_orders": sum(
            e["kind"] == "orders" and bool(e["text"]) for e in gpt
        ),
        "gpt_give_take_reasons": {
            act: Counter(classify(e["why"]) for e in refusals if e["what"] == act)
            for act in ("give", "take")
        },
        "ink_looks": sum(e["kind"] == "look" for e in ink),
        "ink_gather_manual": Counter(
            e["by"] for e in ink if e["kind"] == "gather" and not e.get("by_orders")
        ),
        "ink_orders": [
            (e["day"], e["by"], bool(e["text"])) for e in ink if e["kind"] == "orders"
        ],
        "ink_refused_orders": sum(
            e["kind"] == "refused" and e["what"] == "orders" for e in ink
        ),
        "ink_by_orders": sum(bool(e.get("by_orders")) for e in ink),
        "machine_stock": sum(
            p[1].get("energy", 0) for p in days[31]["programs"].values()
        )
        / 100,
    }
    if exact:
        result["exact_refusals"] = [
            [act, why, n] for (act, why), n in sorted(reasons.items())
        ]
    for num in (3, 5, 17):
        owner = next(
            e["by"] for e in log if e["kind"] == "program" and e["number"] == num
        )
        assert not any(e["kind"] == "lock" and e["number"] == num for e in log)
        stock = {}
        near = []
        for day, state in days.items():
            if str(num) not in state["programs"]:
                continue
            at, holds, *_ = state["programs"][str(num)]
            stock[day] = holds.get("energy", 0) / 100
            for name, (place, awake, energy, _) in state["people"].items():
                if (
                    awake
                    and stock[day] > 0
                    and max(abs(a - b) for a, b in zip(place, at)) <= 2
                ):
                    near.append((day, name, energy / 100))
        source = f"program {num}"
        takes = [
            e
            for e in log
            if e["kind"] == "take" and e["of"] == source and e["what"] == "energy"
        ]
        gifts = [
            e
            for e in log
            if e["kind"] == "give" and e["to"] == source and e["what"] == "energy"
        ]
        late = [e for e in takes if e["day"] >= 24]
        result[source] = {
            "builder": owner,
            "stock_by_morning": stock,
            "awake_builder_near": [
                (d, v) for d, n, v in near if n == owner and d <= 30
            ],
            "unique_awake_near_mornings_2_30": sorted(
                {n for d, n, _ in near if d <= 30}
            ),
            "take_events": len(takes),
            "taken": sum(e["units"] for e in takes) / 100,
            "given_by": Counter(e["by"] for e in gifts),
            "given": sum(e["units"] for e in gifts) / 100,
            "late_takes": Counter(e["by"] for e in late),
            "late_taken": sum(e["units"] for e in late) / 100,
        }
    result["hode_take_refusals"] = Counter(
        e["why"] for e in refusals if e["by"] == "Hode" and e["what"] == "take"
    )
    result["hode_day19_receipts"] = [
        (e["by"], e["units"] / 100)
        for e in log
        if e["day"] == 19
        and e["kind"] == "give"
        and e["to"] == "Hode"
        and e["what"] == "energy"
    ]
    assert sum(result["gpt_by_reason"].values()) == 414
    assert sum(result["ink_gather_manual"].values()) == 962
    assert result["ink_orders"] == [(7, "Sorn", False)]
    assert result["machine_stock"] == 199.8
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", nargs="?", type=Path, default=PUBLIC)
    parser.add_argument(
        "--exact",
        action="store_true",
        help="Include exact public refusal counts by act",
    )
    args = parser.parse_args()
    raw = args.export.read_bytes()
    if hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != BLOB:
        parser.error("Expected the published 1650 export from d993fff")
    print(json.dumps(diagnostics(json.loads(raw), args.exact), indent=2))
