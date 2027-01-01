"""Matched-seed Phase 2 comparator and split format-vs-state Day-3 gate checker.

Check the split Day-3 prospective gate on one recording (exits non-zero if failed):
    python -m scripts.swarm.native.coase_compare --gate path/to/game.json

Compare matched baseline vs. low-think-cost runs (pairs passed as BASE:LOW):
    python -m scripts.swarm.native.coase_compare --pair base_1752.json:low_1752.json --markdown
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from scripts.swarm.native import crews_comprehension, crews_counts, crews_review, institutions_v2
from scripts.swarm.native.sandbox import E

DEFAULT_MAX_FORMAT_RATE = 10.0  # format refusals per 100 looks in Days 1..3
DEFAULT_MIN_LOOKS_PER_DAY = 50  # minimum daily exposure so zero/low-look days fail review
SOCIAL_ACTS = frozenset({"say", "give", "write", "wrote", "orders", "open", "lock", "let", "force"})


def _day_snapshots(game: dict) -> dict[int, dict]:
    return {int(e["day"]): e for e in game.get("log", []) if e.get("kind") == "day" and "day" in e}


def _starting_founders(game: dict) -> dict[str, str]:
    minds = game.get("minds") or {}
    born = {e.get("name") for e in game.get("log", []) if e.get("kind") == "born"}
    return {name: model for name, model in minds.items() if name not in born}


def split_refusals_by_day(game: dict) -> list[dict]:
    """Return per-day refusal counts and rates split cleanly into format vs state vs unclassified."""
    log = game.get("log", [])
    days = crews_counts.by_day(log)
    out = []
    for row in days:
        d = row["day"]
        evs = [e for e in log if e.get("day") == d]
        looks = sum(e.get("kind") == "look" for e in evs)
        unread = sum(e.get("kind") == "look" and not e.get("read", True) for e in evs)
        lost = sum(e.get("kind") == "look" and bool(e.get("lost")) for e in evs)
        buckets: Counter[str] = Counter()
        cats: Counter[str] = Counter()
        unclassified = 0
        for e in evs:
            if e.get("kind") != "refused":
                continue
            cat, bucket = crews_comprehension.classify_refusal(str(e.get("why", "")))
            if cat == "outside 1650 GPT-OSS dictionary":
                unclassified += 1
            buckets[bucket] += 1
            cats[cat] += 1
        total_ref = sum(buckets.values())
        out.append({
            "day": d,
            "awake": row["awake"],
            "looks": looks,
            "unread": unread,
            "lost": lost,
            "refused_total": total_ref,
            "format_refusals": buckets["format"],
            "state_refusals": buckets["state"],
            "other_refusals": buckets["other"],
            "unclassified_refusals": unclassified,
            "refusals_per_100_looks": round(100 * total_ref / looks, 2) if looks else None,
            "format_per_100_looks": round(100 * buckets["format"] / looks, 2) if looks else None,
            "state_per_100_looks": round(100 * buckets["state"] / looks, 2) if looks else None,
            "categories": dict(cats),
        })
    return out


def check_split_gate(
    game: dict,
    *,
    days: int = 3,
    max_format_rate: float = DEFAULT_MAX_FORMAT_RATE,
    min_looks_per_day: int = DEFAULT_MIN_LOOKS_PER_DAY,
    min_awake: int = 45,
) -> dict:
    """Evaluate the Phase 2 split Day-3 gate (window-scoped readability, exposure, morning 4 survival, format rate)."""
    daily = split_refusals_by_day(game)
    window = [r for r in daily if 1 <= r["day"] <= days]
    exact_days = [r["day"] for r in window] == list(range(1, days + 1))

    unread_win = sum(r["unread"] for r in window)
    lost_win = sum(r["lost"] for r in window)
    min_looks = min((r["looks"] for r in window), default=0)
    exposure_ok = exact_days and min_looks >= min_looks_per_day

    # Morning (days + 1) survival check directly from saved morning snapshot.
    snaps = _day_snapshots(game)
    m_snap = snaps.get(days + 1)
    if m_snap and isinstance(m_snap.get("people"), dict):
        morning_awake = sum(1 for v in m_snap["people"].values() if v[1])
        morning_source = f"morning_{days + 1}_snapshot"
    else:
        morning_awake = window[-1]["awake"] if window else 0
        morning_source = "last_completed_day_fallback"

    rates = [r["format_per_100_looks"] for r in window if r["format_per_100_looks"] is not None]
    max_fmt_rate = max(rates, default=None)
    max_fmt_abs = max((r["format_refusals"] for r in window), default=0)
    max_state_abs = max((r["state_refusals"] for r in window), default=0)
    format_ok = exposure_ok and max_fmt_rate is not None and max_fmt_rate <= max_format_rate

    checks = {
        "exact_days": exact_days,
        "window_unread_zero": unread_win == 0,
        "window_lost_zero": lost_win == 0,
        "exposure_ok": exposure_ok,
        "format_rate_ok": format_ok,
        "morning_survival_ok": morning_awake >= min_awake,
    }
    return {
        "name": game.get("name", ""),
        "seed": game.get("seed"),
        "think_scale": game.get("think_scale", 1.0),
        "think_scale_explicit": "think_scale" in game,
        "days_checked": len(window),
        "passed": all(checks.values()),
        "thresholds": {
            "days": days,
            "max_format_per_100_looks": max_format_rate,
            "min_looks_per_day": min_looks_per_day,
            "min_morning_awake": min_awake,
        },
        "checks": checks,
        "window_unread": unread_win,
        "window_lost": lost_win,
        "min_looks_day": min_looks,
        "max_format_per_100_looks": max_fmt_rate,
        "max_format_refusals_day": max_fmt_abs,
        "max_state_refusals_day": max_state_abs,
        "morning_awake": morning_awake,
        "morning_source": morning_source,
        "window": window,
    }


def primary_multi_contributor_machines(game: dict, max_day: int | None = None) -> dict:
    """Primary pre-registered endpoint: new machines paying direct unforced energy to >=2 distinct prior material contributors."""
    log = game.get("log", [])
    completed = max_day if max_day is not None else len(crews_counts.by_day(log))
    # Identify machines begun during the run (exclude starting machines).
    new_machines = {int(e["number"]) for e in log if e.get("kind") == "program" and 1 <= int(e.get("day", 0)) <= completed}
    # First day (and log index) each being built positive matter into each new machine.
    first_build: dict[int, dict[str, int]] = defaultdict(dict)
    forced_indices = {i for i, e in enumerate(log) if e.get("kind") == "blow"}
    # Also map boss of each machine over time so machine-to-boss standing-order gives are attributed cleanly.
    boss_of: dict[int, str] = {}
    payouts: dict[int, Counter[str]] = defaultdict(Counter)

    for idx, e in enumerate(log):
        day = int(e.get("day", 0))
        if not 1 <= day <= completed:
            continue
        kind = e.get("kind")
        if kind == "program" and int(e["number"]) in new_machines:
            boss_of[int(e["number"])] = e.get("by", "")
        elif kind == "orders":
            for t in e.get("to") or []:
                m_num = crews_counts.machine(t)
                if m_num in new_machines:
                    boss_of[m_num] = e.get("by", "")
        elif kind == "build":
            m_num = int(e["number"])
            if m_num in new_machines and (e.get("units") or 0) > 0:
                who = e.get("by")
                if who and who not in first_build[m_num]:
                    first_build[m_num][who] = idx
        elif kind == "take" and e.get("what") == E and (e.get("units") or 0) > 0 and idx not in forced_indices:
            m_num = crews_counts.machine(e.get("of") or e.get("to"))
            who = e.get("by")
            if m_num in new_machines and who in first_build[m_num] and idx > first_build[m_num][who]:
                payouts[m_num][who] += int(e["units"])
        elif kind == "give" and e.get("what") == E and (e.get("units") or 0) > 0 and idx not in forced_indices:
            m_num = crews_counts.machine(e.get("by"))
            to = e.get("to")
            if m_num in new_machines and to in first_build[m_num] and idx > first_build[m_num][to]:
                payouts[m_num][to] += int(e["units"])

    qualifying = []
    for m_num in sorted(new_machines):
        recips = {w: round(u / 100, 2) for w, u in payouts[m_num].items() if u > 0}
        if len(recips) >= 2:
            qualifying.append({
                "machine": m_num,
                "contributors_paid": sorted(recips),
                "n_contributors_paid": len(recips),
                "energy_paid": recips,
            })
    return {"count": len(qualifying), "machines": qualifying}


def social_vs_solo_looks(game: dict, max_day: int | None = None) -> dict:
    """Attribute each being's look turns to social/dealing turns vs solo turns using logged acts between consecutive looks."""
    log = game.get("log", [])
    completed = max_day if max_day is not None else len(crews_counts.by_day(log))
    minds = game.get("minds") or {}
    active_look: dict[str, dict] = {}
    finished: list[dict] = []

    def close(by: str):
        if by in active_look:
            finished.append(active_look.pop(by))

    for e in log:
        day = int(e.get("day", 0))
        if not 1 <= day <= completed:
            continue
        kind = e.get("kind")
        by = e.get("by")
        if kind == "look" and by in minds:
            close(by)
            active_look[by] = {"by": by, "tokens": int(e.get("tokens") or 0), "social": False, "acts": 0}
        elif by in active_look and not e.get("by_orders") and kind not in ("book", "day", "hours", "ways"):
            active_look[by]["acts"] += 1
            if kind in SOCIAL_ACTS:
                active_look[by]["social"] = True
    for by in list(active_look):
        close(by)

    social = [x for x in finished if x["social"]]
    solo = [x for x in finished if not x["social"]]
    tot_tok = sum(x["tokens"] for x in finished)
    return {
        "total_looks": len(finished),
        "social_looks": len(social),
        "solo_looks": len(solo),
        "zero_act_looks": sum(x["acts"] == 0 for x in finished),
        "social_tokens_share": round(sum(x["tokens"] for x in social) / tot_tok, 3) if tot_tok else None,
    }


def summarize_run(game: dict) -> dict:
    """Extract the pre-registered Phase 2 primary endpoint and exploratory metrics for one run."""
    sc = institutions_v2.score(game, audit_limit=0)
    rev = crews_review.review(game)
    daily = split_refusals_by_day(game)
    ov = sc["overview"]
    firms = sc["firms"]
    cont = sc["continuity"]
    crews = sc.get("crews") or {}
    credit = sc["credit"]
    completed = ov.get("days_completed", 0)
    log = [e for e in game.get("log", []) if 1 <= int(e.get("day", 0)) <= completed]

    # Exact machine share of energy production (sum all "by machine" sources / total production; None if zero).
    by_src = ov.get("energy_by_source") or {}
    total_e = sum(by_src.values())
    mach_e = sum(v for k, v in by_src.items() if "by machine" in k)
    machine_share = round(mach_e / total_e, 3) if total_e > 0 else None

    total_looks = sum(r["looks"] for r in daily)
    fmt_ref = sum(r["format_refusals"] for r in daily)
    st_ref = sum(r["state_refusals"] for r in daily)
    uncl_ref = sum(r["unclassified_refusals"] for r in daily)

    primary = primary_multi_contributor_machines(game, max_day=completed)
    turns = social_vs_solo_looks(game, max_day=completed)
    new_orders = sum(e.get("kind") == "orders" and bool(e.get("text")) for e in log)
    cancel_orders = sum(e.get("kind") == "orders" and not e.get("text") for e in log)
    guard_events = sum(e.get("kind") == "guard" for e in log)
    # Agentic Economy v2 metrics (gracefully 0 on v1 recordings without relays/leaks)
    relay_evs = [e for e in log if e.get("kind") == "relay"]
    relay_dep_evs = [e for e in log if e.get("kind") == "relay_deposit"]
    relay_energy = round(sum(float(e.get("reward") or 0) for e in relay_evs) / 100, 2)
    relay_deliverers = len({e.get("by") for e in relay_evs if e.get("by")})
    brought_names = {who for e in relay_evs for who in (e.get("brought") or {})}
    relay_depositors = len(brought_names | {e.get("by") for e in relay_dep_evs if e.get("by")})
    multi_contributor_relays = sum(len(e.get("brought") or {}) >= 2 for e in relay_evs)
    machine_freight = sum(
        1 for e in log if e.get("kind") == "give" and crews_counts.machine(e.get("by")) is not None and e.get("what") and e.get("what") != E
    )
    leak_evs = [e for e in log if e.get("kind") == "leak"]
    leaked_beings = round(sum(float(e.get("beings") or 0) for e in leak_evs) / 100, 2)
    leaked_machines = round(sum(float(e.get("machines") or 0) for e in leak_evs) / 100, 2)
    leaked_ground = round(sum(float(e.get("ground") or 0) for e in leak_evs) / 100, 2)
    handover_labels = credit.get("handovers_by_what_the_giver_called_them") or {}

    return {
        "name": game.get("name", ""),
        "seed": game.get("seed"),
        "revision": sc.get("revision"),
        "think_scale": game.get("think_scale", 1.0),
        "think_scale_explicit": "think_scale" in game,
        "completed_days": completed,
        "awake_end": ov.get("awake_end", 0),
        "living_end": ov.get("living_end", 0),
        "energy_held_end": ov.get("energy_held_end", 0.0),
        "energy_in_machines_end": ov.get("energy_in_machines_end"),
        "machine_energy_share": machine_share,
        # Primary pre-registered endpoint
        "primary_multi_contributor_payout_machines": primary["count"],
        "primary_machines_detail": primary["machines"],
        # Exploratory metrics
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
        "after_loss_producing": (cont.get("after_loss") or {}).get("went_on_producing", 0),
        "orders_new": new_orders,
        "orders_cancellations": cancel_orders,
        "machines_ordered": crews.get("machines_that_got_orders", 0),
        "machines_built_by_machines": crews.get("machines_built_by_machines", 0),
        "loans_named": (handover_labels.get("loan") or {}).get("handovers", 0),
        "debt_payments_named": (handover_labels.get("payment_of_a_debt") or {}).get("handovers", 0),
        "force_events": rev["force_events"],
        "weapon_events": rev["weapon_events"],
        "guard_events": guard_events,
        "relay_completions": len(relay_evs),
        "relay_energy_paid": relay_energy,
        "relay_deliverers_distinct": relay_deliverers,
        "relay_depositors_distinct": relay_depositors,
        "multi_contributor_relays": multi_contributor_relays,
        "machine_freight_deliveries": machine_freight,
        "energy_leaked_beings": leaked_beings,
        "energy_leaked_machines": leaked_machines,
        "energy_leaked_ground": leaked_ground,
        "energy_leaked_total": round(leaked_beings + leaked_machines + leaked_ground, 2),
        "format_refusals": fmt_ref,
        "state_refusals": st_ref,
        "unclassified_refusals": uncl_ref,
        "format_per_100_looks": round(100 * fmt_ref / total_looks, 2) if total_looks else None,
        "state_per_100_looks": round(100 * st_ref / total_looks, 2) if total_looks else None,
        "turns": turns,
        "by_model_activity": crews.get("by_model_activity", {}),
    }


def validate_pair(base_game: dict, low_game: dict, *, allow_equal_scale: bool = False) -> list[str]:
    """Verify matched-seed invariants before computing within-seed differences."""
    errors: list[str] = []
    if base_game.get("seed") != low_game.get("seed"):
        errors.append(f"unmatched seeds: baseline={base_game.get('seed')} vs low={low_game.get('seed')}")
    f_base, f_low = _starting_founders(base_game), _starting_founders(low_game)
    if f_base != f_low:
        errors.append("founder seats or model assignments differ within pair")
    sb, sl = float(base_game.get("think_scale", 1.0)), float(low_game.get("think_scale", 1.0))
    if not allow_equal_scale and not (sb == 1.0 and sl < 1.0):
        errors.append(f"expected baseline think_scale=1.0 and low < 1.0, got {sb} vs {sl}")
    return errors


def compare_pairs(pairs: list[tuple[dict, dict]], *, strict: bool = True, allow_equal_scale: bool = False) -> dict:
    """Compare matched (baseline, low_think) runs seed-by-seed after strict validation."""
    seen_seeds: set[int | None] = set()
    rows = []
    delta_keys = (
        "primary_multi_contributor_payout_machines",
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
        "orders_new",
        "loans_named",
        "debt_payments_named",
        "force_events",
        "guard_events",
        "relay_completions",
        "relay_energy_paid",
        "machine_freight_deliveries",
        "energy_leaked_total",
        "format_per_100_looks",
        "state_per_100_looks",
    )
    for base_game, low_game in pairs:
        errs = validate_pair(base_game, low_game, allow_equal_scale=allow_equal_scale)
        seed = base_game.get("seed")
        if seed in seen_seeds:
            errs.append(f"duplicate seed across pairs: {seed}")
        seen_seeds.add(seed)
        if strict and errs:
            raise ValueError("; ".join(errs))
        b = summarize_run(base_game)
        lo = summarize_run(low_game)
        if strict and (b["revision"] != 3 or lo["revision"] != 3):
            raise ValueError(f"expected Crews revision 3, got {b['revision']} vs {lo['revision']}")
        common_days = min(b["completed_days"], lo["completed_days"])
        matched_horizon = b["completed_days"] == lo["completed_days"]
        delta = {}
        for k in delta_keys:
            bv, lv = b[k], lo[k]
            if bv is None or lv is None:
                delta[k] = None
            elif isinstance(bv, float) or isinstance(lv, float):
                delta[k] = round(lv - bv, 3)
            else:
                delta[k] = lv - bv
        rows.append({
            "seed": seed,
            "matched_horizon": matched_horizon,
            "common_days": common_days,
            "validation_warnings": errs,
            "baseline": b,
            "low_think": lo,
            "delta_low_minus_base": delta,
        })
    return {"pairs": len(rows), "comparisons": rows}


def format_markdown(report: dict) -> str:
    lines = [
        "| Seed | Arm (`think_scale`) | Days | Primary (≥2 Contrib Paid) | Awake | Matter Built | Mach E% | Hubs | Swaps | New Orders | Fmt / State per 100 Looks | Force / Guard |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for c in report["comparisons"]:
        for label, s in (("Baseline", c["baseline"]), ("Low-think", c["low_think"])):
            m_pct = "—" if s["machine_energy_share"] is None else f"{100 * s['machine_energy_share']:.1f}%"
            f_rate = "—" if s["format_per_100_looks"] is None else f"{s['format_per_100_looks']:.2f}"
            s_rate = "—" if s["state_per_100_looks"] is None else f"{s['state_per_100_looks']:.2f}"
            lines.append(
                f"| {s['seed']} | {label} (`{s['think_scale']}`) | {s['completed_days']} | **{s['primary_multi_contributor_payout_machines']}** "
                f"| {s['awake_end']}/{s['living_end']} | {s['matter_total']:.1f} | {m_pct} | {s['enterprise_hubs']} "
                f"| {s['swaps']} | {s['orders_new']} | {f_rate} / {s_rate} | {s['force_events']} / {s['guard_events']} |"
            )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gate", type=Path, help="Run the Phase 2 split Day-3 gate check on one game.json (exits 1 on fail)")
    parser.add_argument("--max-format-rate", type=float, default=DEFAULT_MAX_FORMAT_RATE)
    parser.add_argument("--min-looks", type=int, default=DEFAULT_MIN_LOOKS_PER_DAY)
    parser.add_argument("--pair", action="append", default=[], help="Matched BASE.json:LOW.json pair to compare")
    parser.add_argument("--markdown", action="store_true", help="Print Markdown table for matched pairs")
    a = parser.parse_args()
    if a.gate:
        res = check_split_gate(
            json.loads(a.gate.read_text()),
            max_format_rate=a.max_format_rate,
            min_looks_per_day=a.min_looks,
        )
        print(json.dumps(res, indent=2))
        if not res["passed"]:
            raise SystemExit(1)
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
