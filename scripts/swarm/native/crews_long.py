"""Exploratory Crews history, offline, after a saved morning.

python -B -m scripts.swarm.native.crews_long outputs/native/whole/*-1650.json

Only 1751 days 1–3 had already been seen before dropping the refusal stop.
Per-look rates are counts, not probabilities. Windows pool numerators and
denominators. A swap belongs to the day of its second leg, even across a
window boundary. Recurrence follows Rev 3 and uses distinct payment days.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scripts.swarm.native import crews_counts, crews_review
from scripts.swarm.native import institutions_v2 as v2

# Freeze known categories from 2a2b4f9. Unrecognized reasons stay unknown
# even if they contain words suggestive of a particular type of error.
FORMAT = {
    "unknown item", "unknown target", "ground or unspecified take", "destination",
    "missing writing", "orders syntax", "units", "machine name", "cannot think",
}
STATE = {
    "inventory", "energy depleted", "range", "transfer permission",
    "empty gathering site", "nothing to pick up", "time",
}


def refusals(events):
    looks = sum(e["kind"] == "look" for e in events)
    causes, buckets = Counter(), Counter()
    for e in events:
        if e["kind"] != "refused":
            continue
        category = crews_review.reason(e.get("why") or "")
        bucket = "format" if category in FORMAT else "state" if category in STATE else "unknown"
        causes[category if bucket != "unknown" else "unknown"] += 1
        buckets[bucket] += 1

    def rates(counts):
        return {k: round(n * 100 / looks, 3) if looks else None for k, n in counts.items()}

    counts = {k: buckets[k] for k in ("format", "state", "unknown")}
    counts["total"] = sum(counts.values())
    return {
        "looks": looks, "refused": counts, "per_100_looks": rates(counts),
        "causes": dict(causes), "causes_per_100_looks": rates(causes),
    }


def freight(events):
    """Same-day movement and delivery are leads only. Ordered actions are tallied at close."""
    moving = set()
    for e in events:
        if e["kind"] == "ways":
            for who, path in e["ways"].items():
                if crews_counts.machine(who) and len({tuple(row[1:]) for row in path}) > 1:
                    moving.add((e["day"], who))
        elif e["kind"] == "move" and crews_counts.machine(e["by"]) and e.get("from") != e["to"]:
            moving.add((e["day"], e["by"]))
    units = Counter()
    for e in events:
        if e["kind"] != "give" or e.get("what") not in {"ore", "coal"} or e["units"] <= 0:
            continue
        if crews_counts.machine(e["by"]):
            units["machine"] += e["units"]
            if (e["day"], e["by"]) in moving:
                units["moving_machine"] += e["units"]
        elif e.get("by_orders"):
            units["body_orders"] += e["units"]
    return {
        "moving_machine_days": len(moving),
        "ore_coal_given": {k: units[k] / 100 for k in ("machine", "moving_machine", "body_orders")},
    }


def summarize(game):
    log = game["log"]
    mornings = [e["day"] for e in log if e["kind"] == "day"]
    if not mornings or mornings != list(range(2, 2 + len(mornings))):
        raise ValueError("Expected consecutive morning snapshots starting on morning 2")
    n = len(mornings)
    if any(e["day"] > n + 1 or (e["day"] == n + 1 and e["kind"] in {
        "look", "refused", "build", "program", "give", "ways", "orders",
    }) for e in log):
        raise ValueError("Use a saved morning, not a partial day")
    score = v2.score(game, audit_limit=0)
    if score["revision"] != 3:
        raise ValueError("Expected a Crews recording")
    firms, ov = score["firms"], score["overview"]
    history = v2.History(game)
    swaps = v2.swaps(history.gives)
    daily = []
    by_day = defaultdict(list)
    for e in log:
        by_day[e["day"]].append(e)
    for row in crews_counts.by_day(log):
        d = row["day"]
        events = by_day[d]
        daily.append({
            "day": d, "awake": row["awake"], "living": len(history.snapshots[d + 1]["people"]),
            "above_original_limit": row["refused"] >= 25,
            "unread": sum(e["kind"] == "look" and not e.get("read", True) for e in events),
            "lost": sum(e["kind"] == "look" and bool(e.get("lost")) for e in events),
            **refusals(events),
        })

    def period(start, end):
        events = [e for d in range(start, end + 1) for e in by_day[d]]
        kinds = Counter(e["kind"] for e in events)
        paid = defaultdict(set)
        matched = 0
        for a, b in swaps:
            if not start <= b["day"] <= end:
                continue
            matched += 1
            pay, lot = (a, b) if a["what"] == "energy" else (b, a)
            if pay["what"] == "energy" and lot["units"] > 0:
                paid[lot["by"], pay["by"]].add(pay["day"])
        built = Counter()
        for e in events:
            if e["kind"] == "build" and e.get("what") and e["what"] != "energy":
                machine = history.machines[int(e["number"])]
                initial = not machine.starting and machine.day == e["day"]
                built["creation_day" if initial else "existing"] += e["units"]
        return {
            "first": start, "last": end, "days": end - start + 1,
            **refusals(events), **freight(events),
            "swaps": matched, "recurring_pairs_within_period": sum(len(ds) >= 2 for ds in paid.values()),
            "force_events": kinds["force"], "weapon_events": kinds["weapon"],
            "nonempty_orders": sum(e["kind"] == "orders" and bool(e.get("text")) for e in events),
            "gross_matter": sum(built.values()) / 100,
            "creation_day_matter": built["creation_day"] / 100,
            "existing_machine_matter": built["existing"] / 100,
        }

    windows = [period(d, min(n, d + 9)) for d in range(1, n + 1, 10)]
    total = period(1, n)
    if ([w["gross_matter"] for w in windows] != ov["matter_built_by_10d_window"]
            or total["swaps"] != firms["total_swaps"]
            or total["recurring_pairs_within_period"] != firms["recurring_supplier_pairs_count"]
            or total["looks"] != ov["answers_total"]):
        raise ValueError("Totals disagree with revision 3")
    return {
        "seed": game["seed"], "completed_days": n, "daily": daily,
        "ten_day_windows": windows, "total": total,
        "already_seen": period(1, min(n, 3)) if game["seed"] == 1751 else None,
        "extension": period(4, n) if game["seed"] == 1751 and n >= 4 else None,
        "energy_in_machines_end": ov["energy_in_machines_end"],
        "firms": {k: firms[k] for k in (
            "enterprise_hubs_count", "multi_builder_machines_count", "new_machines_begun",
            "enterprise_hubs_that_built_in_what_they_bought",
        )},
        "candidate_machine_ids": {k: [m["machine"] for m in firms[k]] for k in (
            "partner_split_machines", "co_funded_machines", "active_utility_machines",
        )},
        "credit_signals": {k: score["credit"][k] for k in (
            "debt_pairs_total", "written_debt_lines", "pairs_with_matter_then_energy",
            "pairs_with_matter_then_only_a_rescue", "pairs_without_subsequent_energy",
        )},
        "continuity": {k: score["continuity"][k] for k in (
            "eligible_10d_window", "persisted_production_10d", "strict_ground_pass",
        )},
        "interpretation": (
            "Descriptive. Later energy does not prove repayment. Shared payouts do not prove title. "
            "Existing-machine work includes expansion and upkeep. Movement plus a delivery on the "
            "same day does not establish a route. Accounting comprehension and deterrence are unscored."
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", type=Path)
    print(json.dumps(summarize(json.loads(parser.parse_args().recording.read_text())), indent=2))
