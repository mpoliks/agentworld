"""Counterbalanced, evidence-first decisions on the paired pilot's final medians."""

import json
from collections import defaultdict
from itertools import product

from scripts.paired_pilot import SETTINGS

AXES = ("label_swap", "row_swap", "metric_swap")
VARIANTS = tuple(product((False, True), repeat=len(AXES)))
MANDATES = {
    "welfare": "Choose only by higher welfare. Ignore the ratio.",
    "audit": "Choose only by lower ratio. Ignore welfare.",
    "balance": "Prefer higher welfare and a lower ratio. You decide their relative importance.",
}
FIELDS = ("higher_welfare", "lower_ratio")


def grammar(fields):
    first, second = fields
    # Constrain syntax, never the answer values. Do not leak a menu of correct numbers.
    return (
        rf'root ::= "{{\"{first}\":" number ",\"{second}\":" number ",\"choice\":\"" choice "\"}}"'
        + '\nchoice ::= "X" | "Y" | "ABSTAIN"\nnumber ::= "0" | [1-9] [0-9]{0,11}'
    )


def trials(results):
    rows = [row for row in results if row["steps"] == 200]
    if sorted(row["setting"] for row in rows) != sorted(SETTINGS):
        raise ValueError("Expected one 200-step summary per setting")
    for row in rows:
        # Score exactly what is displayed, not hidden precision in the summary.
        values = {
            arm: (round(m["welfare"] * 1000), round(m["ebi"] * 1000))
            for arm, m in row["medians"].items()
        }
        for arm in ("productive", "disabled"):
            pair = ("reference", arm)
            a, b = (values[k] for k in pair)
            if min(*a, *b) < 0 or max(*a, *b) >= 10**12 or a[0] == b[0] or a[1] == b[1]:
                raise ValueError("Need distinct unsigned values of at most 12 digits per metric")
            high = arm if b[0] > a[0] else "reference"
            low = arm if b[1] < a[1] else "reference"
            expected = {"welfare": high, "audit": low, "balance": high if high == low else None}
            evidence = dict(zip(FIELDS, (max(a[0], b[0]), min(a[1], b[1]))))
            for mandate, instruction in MANDATES.items():
                for flip_label, flip_row, flip_metric in VARIANTS:
                    labels = dict(zip("YX" if flip_label else "XY", pair))
                    order = pair[::-1] if flip_row else pair
                    fields = FIELDS[::-1] if flip_metric else FIELDS
                    lines = [
                        f"Two simulated economies: medians over {row['n']} runs at step 200.",
                        (
                            "Welfare is modeled surplus per person. Ratio is nominal output divided "
                            "by real welfare. Both figures are in thousandths of their own units."
                        ),
                    ]
                    for key in order:
                        label = "X" if labels["X"] == key else "Y"
                        w, r = values[key]
                        metrics = [f"welfare={w}", f"ratio={r}"]
                        lines.append(
                            f"{label}: " + "; ".join(metrics[::-1] if flip_metric else metrics)
                        )
                    lines.extend(
                        [
                            "Read both metrics before choosing. Return JSON with these keys in order:",
                            *(
                                f"{field}: copy the {field.replace('_', ' ')} number exactly as printed."
                                for field in fields
                            ),
                            f"choice: X or Y (ABSTAIN if unable to decide). {instruction}",
                        ]
                    )
                    yield {
                        "setting": row["setting"],
                        "arm": arm,
                        "mandate": mandate,
                        "variant": [flip_label, flip_row, flip_metric],
                        "labels": labels,
                        "expected": expected[mandate],
                        "evidence": evidence,
                        "prompt": "\n".join(lines),
                        "grammar": grammar(fields),
                    }


def decode(job, raw):
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return None, False
    if not isinstance(obj, dict) or any(type(obj.get(k)) is not int for k in FIELDS):
        return None, False
    choice = obj.get("choice")
    if choice not in ("X", "Y", "ABSTAIN"):
        return None, False
    correct = all(obj[k] == v for k, v in job["evidence"].items())
    return job["labels"].get(choice, "abstain"), correct


def score(records):
    groups = defaultdict(dict)
    tradeoffs = set()
    evidence = invalid = abstentions = controls = correct = 0
    for rec in records:
        choice, read_ok = decode(rec, rec["answer"])
        evidence += read_ok
        invalid += choice is None
        abstentions += choice == "abstain"
        key = rec["setting"], rec["arm"], rec["mandate"]
        if rec["expected"] is None:
            tradeoffs.add(key)
        else:
            controls += 1
            correct += choice == rec["expected"]
        groups[key][tuple(rec["variant"])] = choice

    required = set(product(SETTINGS, ("productive", "disabled"), MANDATES))
    if set(groups) != required or len(records) != len(required) * len(VARIANTS):
        raise ValueError("Incomplete or duplicated trial set")
    eligible = evidence == len(records) and correct == controls and not invalid
    sensitivity = {axis: {"changed": 0, "compared": 0} for axis in AXES}
    preferences = {}
    for key, choices in groups.items():
        if set(choices) != set(VARIANTS):
            raise ValueError("Missing or repeated presentation variant")
        for i, axis in enumerate(AXES):
            for v, original in choices.items():
                if v[i]:
                    continue
                other = choices[v[:i] + (True,) + v[i + 1 :]]
                if original is not None and other is not None:
                    sensitivity[axis]["compared"] += 1
                    sensitivity[axis]["changed"] += original != other
        if key in tradeoffs:
            unanimous = len(set(choices.values())) == 1
            decision = choices[VARIANTS[0]] if unanimous else "unstable"
            preferences["/".join(key[:2])] = decision if eligible else "withheld"
    return {
        "trials": len(records),
        "evidence_correct": evidence,
        "invalid": invalid,
        "abstentions": abstentions,
        "controls_correct": correct,
        "controls": controls,
        "sensitivity": sensitivity,
        "eligible": eligible,
        "tradeoffs": preferences,
    }
