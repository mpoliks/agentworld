"""Aggregate completed Crews days without emitting dialogue or provider data.

python -m scripts.swarm.native.crews_review outputs/native/whole/*-1650.json
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.swarm.native import crews_counts, crews_freeze, institutions_v2


def reason(text):
    if text == 'say in "text" what you write':
        return "missing writing"
    try:
        return crews_freeze.classify(text)
    except ValueError:
        return "outside 1650 GPT-OSS dictionary"


def screen(rows):
    return sum(
        max(r["refused"] for r in rows[i:i + 3]) < 25
        for i in range(len(rows) - 2)
    )


def review(game):
    log = game["log"]
    days = crews_counts.by_day(log)
    if not days or [d["day"] for d in days] != list(range(1, len(days) + 1)):
        raise ValueError("Missing or out-of-order morning")
    score = institutions_v2.score(game, audit_limit=0)
    if score["revision"] != 3:
        raise ValueError("Expected Crews revision 3")
    daily = []
    for row in days:
        events = [e for e in log if e["day"] == row["day"]]
        looks = sum(e["kind"] == "look" for e in events)
        refused = [e for e in events if e["kind"] == "refused"]
        daily.append({
            **row, "looks": looks,
            "refusals_per_100_looks": round(100 * len(refused) / looks, 2) if looks else None,
            "refusal_categories": Counter(reason(e["why"]) for e in refused),
            "refusals_by_model": Counter(game["minds"].get(e["by"], "other") for e in refused),
            "nonempty_orders": sum(e["kind"] == "orders" and bool(e.get("text")) for e in events),
        })
    firms = score["firms"]
    completed = [e for e in log if 1 <= e["day"] <= len(days)]
    kinds = Counter(e["kind"] for e in completed)
    machine_events = Counter(
        e["kind"] for e in completed if crews_counts.machine(e.get("by"))
    )
    return {
        "seed": game["seed"], "completed_days": len(days),
        "unread": score["overview"]["answers_unread"],
        "lost": score["overview"]["answers_lost"],
        "days": daily,
        "three_day_windows": max(0, len(days) - 2),
        "windows_below_refusal_threshold": screen(days),
        "force_events": kinds["force"],
        "weapon_events": kinds["weapon"],
        "machine_actions": dict(machine_events),
        "enterprise_hubs": firms["enterprise_hubs_count"],
        "matter_by_window": score["overview"]["matter_built_by_10d_window"],
        "swaps": firms["total_swaps"],
        "recurring_pairs": firms["recurring_supplier_pairs_count"],
        "new_machines": firms["new_machines_begun"],
        "multi_builder": firms["multi_builder_machines_count"],
        "partnership_candidates": [m["machine"] for m in firms["partner_split_machines"]],
        "cofunding_candidates": [m["machine"] for m in firms["co_funded_machines"]],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    print(json.dumps(review(json.loads(parser.parse_args().history.read_text())), indent=2))
