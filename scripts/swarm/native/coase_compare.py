"""Matched-seed Coasean comparator and split format-vs-state Day-3 gate checker.

Check the split Day-3 prospective gate on one recording:
    python -m scripts.swarm.native.coase_compare --gate outputs/native/whole/crews-bare-free-live-shared-1650.json

Compare matched baseline vs. low-think-cost runs (pairs passed as BASE:LOW):
    python -m scripts.swarm.native.coase_compare --pair base_1752.json:low_1752.json --pair base_1753.json:low_1753.json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.swarm.native import crews_comprehension, crews_counts, crews_review, institutions_v2

FORMAT_GATE_MAX = 10  # max format/field refusals per day in Days 1..3


def split_refusals_by_day(game: dict) -> list[dict]:
    """Return per-day refusal counts split cleanly into format vs state vs other."""
    log = game.get("log", [])
    days = crews_counts.by_day(log)
    out = []
    for row in days:
        d = row["day"]
        evs = [e for e in log if e.get("day") == d]
        looks = sum(e.get("kind") == "look" for e in evs)
        buckets: Counter[str] = Counter()
        cats: Counter[str] = Counter()
        for e in evs:
            if e.get("kind") != "refused":
                continue
            cat, bucket = crews_comprehension.classify_refusal(str(e.get("why", "")))
            buckets[bucket] += 1
            cats[cat] += 1
        total_ref = sum(buckets.values())
        out.append({
            "day": d,
            "awake": row["awake"],
            "looks": looks,
            "refused_total": total_ref,
            "format_refusals": buckets["format"],
            "state_refusals": buckets["state"],
            "other_refusals": buckets["other"],
            "refusals_per_100_looks": round(100 * total_ref / looks, 2) if looks else None,
            "format_per_100_looks": round(100 * buckets["format"] / looks, 2) if looks else None,
            "categories": dict(cats),
        })
    return out


def check_split_gate(game: dict, *, days: int = 3, max_format_per_day: int = FORMAT_GATE_MAX, min_awake: int = 45) -> dict:
    """Evaluate the Phase 2 split Day-3 gate (technical health + survival + format refusals)."""
    sc = institutions_v2.score(game, audit_limit=0)
    daily = split_refusals_by_day(game)
    window = [r for r in daily if r["day"] <= days]
    unread = sc["overview"]["answers_unread"]
    lost = sc["overview"]["answers_lost"]
    max_fmt = max((r["format_refusals"] for r in window), default=0)
    min_aw = min((r["awake"] for r in window), default=0)
    enough_days = len(window) >= days
    passed = enough_days and unread == 0 and lost == 0 and max_fmt <= max_format_per_day and min_aw >= min_awake
    return {
        "name": game.get("name", ""),
        "seed": game.get("seed"),
        "think_scale": game.get("think_scale", 1.0),
        "days_checked": len(window),
        "passed": passed,
        "checks": {
            "enough_days": enough_days,
            "unread_zero": unread == 0,
            "lost_zero": lost == 0,
            "format_refusals_ok": max_fmt <= max_format_per_day,
            "survival_ok": min_aw >= min_awake,
        },
        "max_format_refusals_day": max_fmt,
        "max_state_refusals_day": max((r["state_refusals"] for r in window), default=0),
        "min_awake": min_aw,
        "window": window,
    }


def summarize_run(game: dict) -> dict:
    """Extract the pre-registered Phase 2 primary outcomes for a single run."""
    sc = institutions_v2.score(game, audit_limit=0)
    rev = crews_review.review(game)
    daily = split_refusals_by_day(game)
    ov = sc["overview"]
    firms = sc["firms"]
    cont = sc["continuity"]
    crews = sc.get("crews") or {}
    credit = sc["credit"]
    by_src = ov.get("energy_by_source") or {}
    total_e = sum(by_src.values()) or 1.0
    hand_e = by_src.get("ground by hand", 0.0)
    return {
        "name": game.get("name", ""),
        "seed": game.get("seed"),
        "think_scale": game.get("think_scale", 1.0),
        "completed_days": ov.get("days_completed", 0),
        "awake_end": ov.get("awake_end", 0),
        "living_end": ov.get("living_end", 0),
        "energy_held_end": ov.get("energy_held_end", 0.0),
        "energy_in_machines_end": ov.get("energy_in_machines_end", 0.0),
        "machine_energy_share": round(1.0 - hand_e / total_e, 3),
        "matter_by_window": ov.get("matter_built_by_10d_window", []),
        "matter_total": round(sum(ov.get("matter_built_by_10d_window", [])), 2),
        "enterprise_hubs": firms.get("enterprise_hubs_count", 0),
        "multi_builder_machines": firms.get("multi_builder_machines_count", 0),
        "partner_splits": len(firms.get("partner_split_machines", [])),
        "co_funded": len(firms.get("co_funded_machines", [])),
        "active_utilities": len(firms.get("active_utility_machines", [])),
        "swaps": firms.get("total_swaps", 0),
        "recurring_pairs": firms.get("recurring_supplier_pairs_count", 0),
        "middleman_handovers": (firms.get("goods_handed_on") or {}).get("times_without_a_source_of_their_own", 0),
        "eligible_10d_wells": cont.get("eligible_10d_window", 0),
        "persisted_10d_wells": cont.get("persisted_production_10d", 0),
        "orders_given": crews.get("orders_given", 0),
        "machines_ordered": crews.get("machines_that_got_orders", 0),
        "machines_built_by_machines": crews.get("machines_built_by_machines", 0),
        "loans": ((credit.get("handovers_by_what_the_giver_called_them") or {}).get("loan") or {}).get("handovers", 0),
        "force_events": rev["force_events"],
        "weapon_events": rev["weapon_events"],
        "format_refusals": sum(r["format_refusals"] for r in daily),
        "state_refusals": sum(r["state_refusals"] for r in daily),
    }


def compare_pairs(pairs: list[tuple[dict, dict]]) -> dict:
    """Compare matched (baseline, low_think) runs seed-by-seed and compute deltas."""
    rows = []
    delta_keys = (
        "awake_end",
        "energy_held_end",
        "energy_in_machines_end",
        "machine_energy_share",
        "matter_total",
        "enterprise_hubs",
        "multi_builder_machines",
        "partner_splits",
        "co_funded",
        "swaps",
        "recurring_pairs",
        "orders_given",
        "loans",
        "force_events",
        "format_refusals",
        "state_refusals",
    )
    for base_game, low_game in pairs:
        b = summarize_run(base_game)
        lo = summarize_run(low_game)
        delta = {k: round(lo[k] - b[k], 3) if isinstance(b[k], float) else lo[k] - b[k] for k in delta_keys}
        rows.append({"seed_base": b["seed"], "seed_low": lo["seed"], "baseline": b, "low_think": lo, "delta": delta})
    return {"pairs": len(rows), "comparisons": rows}


def format_markdown(report: dict) -> str:
    lines = [
        "| Seed | Arm (`think_scale`) | Days | Awake | Matter Built | Machine E Share | Hubs | Partner / Co-funded | Swaps | Orders | Format / State Refusals | Force |",
        "|---:|---|---:|---:|---:|---:|---:|---|---:|---:|---|---:|",
    ]
    for c in report["comparisons"]:
        for label, s in (("Baseline", c["baseline"]), ("Low-think", c["low_think"])):
            lines.append(
                f"| {s['seed']} | {label} (`{s['think_scale']}`) | {s['completed_days']} | {s['awake_end']}/{s['living_end']} "
                f"| {s['matter_total']:.1f} | {100 * s['machine_energy_share']:.1f}% | {s['enterprise_hubs']} "
                f"| {s['partner_splits']} / {s['co_funded']} | {s['swaps']} | {s['orders_given']} "
                f"| {s['format_refusals']} / {s['state_refusals']} | {s['force_events']} |"
            )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gate", type=Path, help="Run the Phase 2 split Day-3 gate check on one game.json")
    parser.add_argument("--pair", action="append", default=[], help="Matched BASE.json:LOW.json pair to compare")
    parser.add_argument("--markdown", action="store_true", help="Print Markdown table for matched pairs")
    a = parser.parse_args()
    if a.gate:
        print(json.dumps(check_split_gate(json.loads(a.gate.read_text())), indent=2))
        return
    if not a.pair:
        parser.error("pass --gate PATH or one or more --pair BASE.json:LOW.json")
    loaded = []
    for spec in a.pair:
        left, right = spec.split(":", 1)
        loaded.append((json.loads(Path(left).read_text()), json.loads(Path(right).read_text())))
    rep = compare_pairs(loaded)
    print(format_markdown(rep) if a.markdown else json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
